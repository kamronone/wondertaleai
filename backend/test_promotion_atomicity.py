"""SQLite contract tests for promotion transactions, not PostgreSQL locking tests."""
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from uuid import UUID
import pytest
from billing_promotions import create_promotional_order, cancel_promotional_order, expire_promotional_order, quote_promotion

NOW = datetime(2026, 11, 30, tzinfo=timezone.utc)


class LocalConnection:
    def __init__(self):
        self.db = sqlite3.connect(':memory:')
        self.db.executescript('''
        CREATE TABLE parents(id TEXT PRIMARY KEY);
        CREATE TABLE billing_promotions(code TEXT PRIMARY KEY, discount_kind TEXT, discount_value INTEGER, plan_id TEXT, starts_at TEXT, ends_at TEXT, max_uses INTEGER, enabled BOOLEAN);
        CREATE TABLE payment_orders(id TEXT PRIMARY KEY, owner_id TEXT, plan_id TEXT, plan_version INTEGER, amount_minor INTEGER, currency TEXT, provider TEXT, state TEXT, idempotency_key TEXT, created_at TEXT DEFAULT '2026-11-30T00:00:00+00:00', UNIQUE(owner_id,idempotency_key));
        CREATE TABLE billing_promotion_redemptions(order_id TEXT PRIMARY KEY, code TEXT, owner_id TEXT, discount_minor INTEGER, state TEXT);
        INSERT INTO parents VALUES ('a'),('b');
        INSERT INTO billing_promotions VALUES ('SAVE20','percent',20,'plus','2026-11-29T00:00:00+00:00','2026-12-01T00:00:00+00:00',1,TRUE);
        ''')
        self.fail_prefix = None

    def execute(self, query, args=()):
        if self.fail_prefix and query.startswith(self.fail_prefix):
            raise RuntimeError('injected persistence failure')
        cursor = self.db.execute(re.sub(r' FOR UPDATE(?: OF o)?', '', query).replace('%s','?'), tuple(str(v) if isinstance(v, UUID) else v for v in args))
        return LocalCursor(cursor)

    @contextmanager
    def transaction(self):
        self.db.execute('SAVEPOINT promotion')
        try:
            yield
        except BaseException:
            self.db.execute('ROLLBACK TO promotion')
            raise
        finally:
            self.db.execute('RELEASE promotion')


class LocalCursor:
    def __init__(self, cursor):
        self.cursor = cursor

    def fetchone(self):
        row = self.cursor.fetchone()
        if row and len(row) == 7:
            row = (*row[:3], datetime.fromisoformat(row[3]), datetime.fromisoformat(row[4]), *row[5:])
        elif row and len(row) == 2:
            row = (row[0], datetime.fromisoformat(row[1]))
        return row


@pytest.fixture
def conn():
    c = LocalConnection()
    try:
        yield c
    finally:
        c.db.close()


def create(conn, owner='a', key='first'):
    return create_promotional_order(conn, owner, 'plus', 'save20', key, NOW)


def states(conn):
    return (conn.db.execute('SELECT state FROM payment_orders').fetchall(), conn.db.execute('SELECT state FROM billing_promotion_redemptions').fetchall())


def test_creation_rolls_back_if_reservation_fails(conn):
    conn.fail_prefix = 'INSERT INTO billing_promotion_redemptions'
    with pytest.raises(RuntimeError):
        create(conn)
    assert states(conn) == ([], [])
    conn.fail_prefix = None
    assert create(conn)['total_minor'] == 3120000


@pytest.mark.parametrize('operation', ['cancel','expire'])
def test_release_failure_rolls_back_order(conn, operation):
    order = create(conn)['order_id']
    conn.fail_prefix = 'UPDATE billing_promotion_redemptions'
    action = (lambda: cancel_promotional_order(conn,'a',order)) if operation == 'cancel' else (lambda: expire_promotional_order(conn,'a',order,NOW+timedelta(minutes=30)))
    with pytest.raises(RuntimeError):
        action()
    assert states(conn) == ([('pending',)], [('reserved',)])
    conn.fail_prefix = None
    action()
    action()
    assert states(conn) == ([('failed' if operation == 'cancel' else 'expired',)], [('released',)])
    assert create(conn,'b','next')['created']


def test_replay_owner_scope_and_expiry_boundary(conn):
    first = create(conn)
    assert not create(conn)['created']
    with pytest.raises(ValueError, match='Promotion exhausted'):
        create(conn,'b','second')
    with pytest.raises(LookupError):
        cancel_promotional_order(conn,'b',first['order_id'])
    assert not expire_promotional_order(conn,'a',first['order_id'],NOW+timedelta(minutes=30,seconds=-1))
    assert expire_promotional_order(conn,'a',first['order_id'],NOW+timedelta(minutes=30))
    assert quote_promotion(conn,'b','plus','SAVE20',NOW)['total_minor'] == 3120000
    with pytest.raises(ValueError):
        quote_promotion(conn,'b','plus','SAVE20',NOW+timedelta(days=1))
