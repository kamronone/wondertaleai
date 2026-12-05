"""Local SQLite SQL-contract tests, not real PostgreSQL/provider verification."""
import sqlite3
import re
from contextlib import contextmanager
import pytest
from billing_refunds import reconcile_refund


class LocalConnection:
    def __init__(self):
        self.db = sqlite3.connect(':memory:')
        self.db.executescript('''
        CREATE TABLE parents(id TEXT PRIMARY KEY);
        CREATE TABLE payment_orders(id TEXT PRIMARY KEY,owner_id TEXT,plan_id TEXT,plan_version INTEGER,amount_minor INTEGER,state TEXT);
        CREATE TABLE subscriptions(id TEXT PRIMARY KEY,owner_id TEXT,plan_id TEXT,plan_version INTEGER,status TEXT);
        CREATE TABLE billing_order_entitlements(order_id TEXT PRIMARY KEY,subscription_id TEXT);
        CREATE TABLE refunds(id TEXT PRIMARY KEY,order_id TEXT,amount_minor INTEGER,state TEXT);
        INSERT INTO parents VALUES ('a'),('b');
        INSERT INTO payment_orders VALUES ('order','a','plus',1,3900000,'paid');
        INSERT INTO subscriptions VALUES ('sub','a','plus',1,'active'),('other','b','plus',1,'active'),('wrong-plan','a','family',1,'active');
        INSERT INTO billing_order_entitlements VALUES ('order','sub');
        INSERT INTO refunds VALUES ('first','order',1000000,'pending'),('second','order',2900000,'pending');
        ''')

    def execute(self, query, args=()):
        return self.db.execute(re.sub(r' FOR UPDATE(?: OF s)?', '', query).replace('%s','?'), args)

    @contextmanager
    def transaction(self):
        self.db.execute('SAVEPOINT reconcile')
        try:
            yield
        except BaseException:
            self.db.execute('ROLLBACK TO reconcile')
            raise
        finally:
            self.db.execute('RELEASE reconcile')


@pytest.fixture
def conn():
    c=LocalConnection()
    try:
        yield c
    finally:
        c.db.close()


def state(conn):
    return (conn.execute('SELECT state FROM payment_orders').fetchone()[0],
            conn.execute('SELECT state FROM refunds ORDER BY id').fetchall(),
            conn.execute('SELECT id,status FROM subscriptions ORDER BY id').fetchall())


def test_partial_then_full_refund_and_replay(conn):
    assert reconcile_refund(conn,'first',succeeded=True)['order_state']=='partially_refunded'
    assert conn.execute("SELECT status FROM subscriptions WHERE id='sub'").fetchone()==('active',)
    assert not reconcile_refund(conn,'first',succeeded=True)['changed']
    assert reconcile_refund(conn,'second',succeeded=True)['order_state']=='refunded'
    assert not reconcile_refund(conn,'second',succeeded=True)['changed']
    assert state(conn)==('refunded',[('completed',),('completed',)],[('other','active'),('sub','canceled'),('wrong-plan','active')])


@pytest.mark.parametrize('invalid_link',[None,'other','wrong-plan'])
def test_full_refund_rolls_back_when_entitlement_invalid(conn,invalid_link):
    reconcile_refund(conn,'first',succeeded=True)
    if invalid_link is None:
        conn.execute('DELETE FROM billing_order_entitlements')
    else:
        conn.execute('UPDATE billing_order_entitlements SET subscription_id=%s',(invalid_link,))
    before=state(conn)
    with pytest.raises(LookupError):
        reconcile_refund(conn,'second',succeeded=True)
    assert state(conn)==before


def test_over_refund_rolls_back(conn):
    reconcile_refund(conn,'first',succeeded=True)
    conn.execute("UPDATE refunds SET amount_minor=2900001 WHERE id='second'")
    before=state(conn)
    with pytest.raises(RuntimeError):
        reconcile_refund(conn,'second',succeeded=True)
    assert state(conn)==before


def test_failed_refund_and_conflicting_replay(conn):
    assert reconcile_refund(conn,'first',succeeded=False)['order_state']=='paid'
    assert not reconcile_refund(conn,'first',succeeded=False)['changed']
    before=state(conn)
    with pytest.raises(ValueError):
        reconcile_refund(conn,'first',succeeded=True)
    assert state(conn)==before
