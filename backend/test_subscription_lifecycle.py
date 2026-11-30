"""Local SQL-contract tests; SQLite adapter is not a PostgreSQL integration test."""
import sqlite3
from datetime import datetime, timedelta, timezone
import pytest
from billing_subscriptions import cancel_subscription, expire_subscription, preview_period, subscription_status


class LocalConnection:
    def __init__(self):
        self.db = sqlite3.connect(':memory:')
        self.db.executescript('''
        CREATE TABLE parents(id TEXT PRIMARY KEY);
        CREATE TABLE subscriptions(id TEXT PRIMARY KEY, owner_id TEXT, plan_id TEXT,
        plan_version INTEGER, period_start TEXT, period_end TEXT, status TEXT,
        cancel_at_period_end BOOLEAN NOT NULL DEFAULT FALSE);
        INSERT INTO parents VALUES('a'),('b');
        INSERT INTO subscriptions VALUES('sub','a','plus',1,'2028-01-31T00:00:00+00:00','2028-02-29T00:00:00+00:00','active',FALSE);
        ''')
    def execute(self, query, params=()):
        cursor = self.db.execute(query.replace(' FOR UPDATE','').replace('%s','?'),
            tuple(v.isoformat() if isinstance(v,datetime) else v for v in params))
        return LocalCursor(cursor)


class LocalCursor:
    def __init__(self, cursor):
        self.cursor = cursor
        self.rowcount = cursor.rowcount
    def fetchone(self):
        row = self.cursor.fetchone()
        if row and len(row)==6:
            row = (*row[:3], datetime.fromisoformat(row[3]),datetime.fromisoformat(row[4]),bool(row[5]))
        return row


@pytest.fixture
def conn():
    connection = LocalConnection()
    try:
        yield connection
    finally:
        connection.db.close()


END = datetime(2028,2,29,tzinfo=timezone.utc)
BEFORE = END-timedelta(seconds=1)


def test_cancel_is_idempotent_and_keeps_paid_period(conn):
    assert cancel_subscription(conn,'a',BEFORE)
    assert not cancel_subscription(conn,'a',BEFORE)
    status = subscription_status(conn,'a',BEFORE)
    assert status['subscription_status']=='active' and status['cancel_at_period_end']
    assert status['period_end']==END
    assert not cancel_subscription(conn,'b',BEFORE)


def test_renewal_estimate_is_not_checkout(conn):
    quote = preview_period(conn,'a','plus',BEFORE)
    assert quote['period_start']==END
    assert quote['period_end']==datetime(2028,3,29,tzinfo=timezone.utc)
    assert not quote['renewal_eligible_now'] and not quote['payments_enabled']
    assert not quote['auto_renew_enabled'] and quote['estimate_only']
    assert quote['story_limit']==20 and quote['price_minor']==3900000
    with pytest.raises(ValueError):
        preview_period(conn,'a','family',BEFORE)


def test_expiry_boundary_and_plan_switch(conn):
    assert expire_subscription(conn,'a',BEFORE)==0
    assert subscription_status(conn,'a',END)['plan']=='free'
    assert expire_subscription(conn,'a',END)==1
    assert expire_subscription(conn,'a',END)==0
    quote = preview_period(conn,'a','family',END)
    assert quote['renewal_eligible_now'] and quote['story_limit']==60
    assert quote['period_start']==END and not quote['payments_enabled']
    assert subscription_status(conn,'a',END)['subscription_status']=='inactive'


def test_owner_scope_and_invalid_free_quote(conn):
    assert subscription_status(conn,'b',BEFORE)['plan']=='free'
    quote = preview_period(conn,'b','plus',BEFORE)
    assert quote['renewal_eligible_now']
    assert conn.db.execute('SELECT COUNT(*) FROM subscriptions').fetchone()==(1,)
    with pytest.raises(ValueError):
        preview_period(conn,'b','free',BEFORE)
