"""SQLite contract checks; PostgreSQL row locking is not simulated."""
import sqlite3
from contextlib import contextmanager
import pytest
from gift_transactions import atomic_gift_operation, locked_paid_gift


class LocalConnection:
    def __init__(self):
        self.db = sqlite3.connect(':memory:')
        self.db.executescript('''
        CREATE TABLE billing_gift_codes(id TEXT PRIMARY KEY,purchaser_id TEXT,plan_id TEXT,plan_version INTEGER,code_digest TEXT,state TEXT,expires_at TEXT,redeemed_by TEXT,subscription_id TEXT);
        CREATE TABLE billing_gift_orders(gift_id TEXT PRIMARY KEY,order_id TEXT UNIQUE);
        CREATE TABLE payment_orders(id TEXT PRIMARY KEY,owner_id TEXT,plan_id TEXT,plan_version INTEGER,state TEXT);
        INSERT INTO billing_gift_codes VALUES('g','a','plus',1,'digest','available','2027-01-01',NULL,NULL);
        INSERT INTO billing_gift_orders VALUES('g','o');
        INSERT INTO payment_orders VALUES('o','a','plus',1,'paid');
        ''')

    def execute(self, query, args=()):
        return self.db.execute(query.replace(' FOR UPDATE OF g','').replace('%s','?'), args)

    @contextmanager
    def transaction(self):
        self.db.execute('SAVEPOINT gift')
        try:
            yield
        except BaseException:
            self.db.execute('ROLLBACK TO gift')
            raise
        finally:
            self.db.execute('RELEASE gift')


@pytest.fixture
def conn():
    c = LocalConnection()
    try:
        yield c
    finally:
        c.db.close()


def test_paid_matching_order_required(conn):
    assert locked_paid_gift(conn,'digest')[0] == 'g'
    assert locked_paid_gift(conn,'unknown') is None


@pytest.mark.parametrize('change', [
    "UPDATE payment_orders SET state='pending'",
    "UPDATE payment_orders SET state='refunded'",
    "UPDATE payment_orders SET owner_id='b'",
    "UPDATE payment_orders SET plan_id='family'",
    "UPDATE payment_orders SET plan_version=2",
    "DELETE FROM billing_gift_orders",
])
def test_inconsistent_or_unpaid_gift_denied(conn, change):
    conn.execute(change)
    assert locked_paid_gift(conn,'digest') is None


def test_atomic_failure_and_success(conn):
    @atomic_gift_operation
    def operation(c, fail):
        c.execute("UPDATE billing_gift_codes SET state='revoked'")
        if fail:
            raise RuntimeError('injected failure')
        c.execute("UPDATE payment_orders SET state='refunded'")
        return 'ok'
    with pytest.raises(RuntimeError):
        operation(conn, True)
    assert locked_paid_gift(conn,'digest')[3] == 'available'
    assert operation(conn, False) == 'ok'
    assert conn.execute('SELECT state FROM billing_gift_codes').fetchone() == ('revoked',)
    assert locked_paid_gift(conn,'digest') is None
