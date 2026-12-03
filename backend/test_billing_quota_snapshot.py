import sqlite3
from datetime import datetime, timezone
import pytest
from billing_quota_snapshot import quota_snapshot

NOW = datetime(2026,11,30,tzinfo=timezone.utc).isoformat()
END = '2026-12-01T00:00:00+00:00'


class LocalConnection:
    def __init__(self):
        self.db = sqlite3.connect(':memory:')
        self.db.executescript('''
        CREATE TABLE billing_plans(id TEXT,version INTEGER,story_limit INTEGER);
        CREATE TABLE subscriptions(id TEXT,owner_id TEXT,plan_id TEXT,plan_version INTEGER,period_start TEXT,period_end TEXT,status TEXT);
        CREATE TABLE quota_reservations(subscription_id TEXT,owner_id TEXT,period_start TEXT,state TEXT);
        CREATE TABLE billing_order_entitlements(subscription_id TEXT,order_id TEXT);
        CREATE TABLE payment_orders(id TEXT,amount_minor INTEGER,state TEXT);
        CREATE TABLE refunds(order_id TEXT,amount_minor INTEGER,state TEXT);
        INSERT INTO billing_plans VALUES ('plus',1,20),('plus',2,25),('family',1,60);
        INSERT INTO subscriptions VALUES ('a','alice','plus',1,'2026-11-01T00:00:00+00:00','2026-12-01T00:00:00+00:00','active'),('b','bob','family',1,'2026-11-01T00:00:00+00:00','2026-12-01T00:00:00+00:00','active');
        INSERT INTO quota_reservations VALUES ('a','alice','2026-11-01T00:00:00+00:00','committed'),('a','alice','2026-11-01T00:00:00+00:00','reserved'),('a','alice','2026-11-01T00:00:00+00:00','released'),('a','alice','2026-10-01T00:00:00+00:00','committed'),('b','bob','2026-11-01T00:00:00+00:00','committed');
        INSERT INTO billing_order_entitlements VALUES ('a','order-a');
        INSERT INTO payment_orders VALUES ('order-a',3900000,'paid');
        ''')
        self.calls = []

    def execute(self, query, args=()):
        self.calls.append(query)
        return self.db.execute(query.replace(' FOR UPDATE OF s','').replace('%s','?'), args)


@pytest.fixture
def conn():
    c = LocalConnection()
    try:
        yield c
    finally:
        c.db.close()


def test_version_period_and_owner_scope(conn):
    a = quota_snapshot(conn,'alice',NOW)
    assert (a['story_limit'],a['used'],a['reserved'],a['remaining']) == (20,1,1,18)
    assert quota_snapshot(conn,'bob',NOW)['remaining'] == 59
    assert quota_snapshot(conn,'missing',NOW) is None
    assert quota_snapshot(conn,'alice',END) is None
    assert all(q.startswith('SELECT') for q in conn.calls)


@pytest.mark.parametrize('state,amount,blocked', [('pending',3900000,True),('completed',3900000,True),('failed',3900000,False),('pending',1000000,False)])
def test_refund_balance(conn,state,amount,blocked):
    conn.db.execute('INSERT INTO refunds VALUES (?,?,?)',('order-a',amount,state))
    a = quota_snapshot(conn,'alice',NOW,lock=True)
    assert a['refund_blocked'] is blocked
    assert a['remaining'] == (0 if blocked else 18)
    assert conn.calls[-1].endswith('FOR UPDATE OF s')
    assert quota_snapshot(conn,'bob',NOW)['remaining'] == 59


def test_combined_refunds_and_exhaustion(conn):
    conn.db.executemany('INSERT INTO refunds VALUES (?,?,?)',[('order-a',1000000,'completed'),('order-a',2900000,'pending')])
    assert quota_snapshot(conn,'alice',NOW)['remaining'] == 0
    conn.db.execute("UPDATE refunds SET state='failed'")
    conn.db.execute("UPDATE billing_plans SET story_limit=1 WHERE id='plus' AND version=1")
    assert quota_snapshot(conn,'alice',NOW)['remaining'] == 0


def test_refunded_order_blocks_quota_even_if_refund_ledger_is_incomplete(conn):
    # A fully refunded order must never authorize fresh generation merely
    # because its refund ledger or subscription state is stale.
    conn.db.execute("UPDATE payment_orders SET state='refunded' WHERE id='order-a'")
    a = quota_snapshot(conn,'alice',NOW,lock=True)
    assert a['refund_blocked'] is True
    assert a['remaining'] == 0
    assert quota_snapshot(conn,'bob',NOW)['remaining'] == 59


def test_partial_order_refund_still_respects_reserved_story_allowance(conn):
    conn.db.execute("UPDATE payment_orders SET state='partially_refunded' WHERE id='order-a'")
    conn.db.execute("INSERT INTO refunds VALUES ('order-a',1000000,'completed')")
    a=quota_snapshot(conn,'alice',NOW)
    assert a['refund_blocked'] is False
    assert a['remaining'] == 18
