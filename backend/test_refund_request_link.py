"""Isolated SQL-contract tests; SQLite does not reproduce PostgreSQL locks."""
import sqlite3
import re
from uuid import UUID

import pytest
from billing_refunds import request_refund

ORDER = UUID("12345678-1234-4234-8234-123456789abc")


class LocalConnection:
    def __init__(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript("""
            CREATE TABLE parents(id TEXT PRIMARY KEY);
            CREATE TABLE payment_orders(id TEXT PRIMARY KEY, owner_id TEXT, amount_minor INTEGER,
                state TEXT, plan_id TEXT, plan_version INTEGER);
            CREATE TABLE subscriptions(id TEXT PRIMARY KEY, owner_id TEXT, plan_id TEXT, plan_version INTEGER);
            CREATE TABLE billing_order_entitlements(order_id TEXT, subscription_id TEXT);
            CREATE TABLE quota_reservations(subscription_id TEXT, state TEXT);
            CREATE TABLE refunds(id TEXT, order_id TEXT, amount_minor INTEGER, provider_ref TEXT, state TEXT);
            INSERT INTO parents VALUES ('alice'),('bob');
            INSERT INTO subscriptions VALUES ('sub','alice','plus',1);
        """)
        self.db.execute("INSERT INTO payment_orders VALUES (?,?,?,?,?,?)",
                        (str(ORDER), "alice", 3900000, "paid", "plus", 1))
        self.db.execute("INSERT INTO billing_order_entitlements VALUES (?,?)", (str(ORDER), "sub"))

    def execute(self, query, args=()):
        query = re.sub(r" FOR UPDATE(?: OF s)?", "", query).replace("%s", "?")
        return self.db.execute(query, tuple(str(x) if isinstance(x, UUID) else x for x in args))


@pytest.fixture
def conn():
    c = LocalConnection()
    try:
        yield c
    finally:
        c.db.close()


@pytest.mark.parametrize("column,value", [
    ("owner_id", "bob"), ("plan_id", "family"), ("plan_version", 2)
])
def test_inconsistent_entitlement_blocks_refund(conn, column, value):
    conn.db.execute("UPDATE subscriptions SET " + column + "=?", (value,))
    with pytest.raises(ValueError, match="Manual review required"):
        request_refund(conn, "alice", ORDER, 100000, "test-key")
    assert conn.db.execute("SELECT COUNT(*) FROM refunds").fetchone()[0] == 0


def test_valid_link_and_idempotent_replay(conn):
    first = request_refund(conn, "alice", ORDER, 100000, "test-key")
    assert first["created"] is True
    second = request_refund(conn, "alice", ORDER, 100000, "test-key")
    assert second["id"] == first["id"] and second["created"] is False
    assert conn.db.execute("SELECT COUNT(*) FROM refunds").fetchone()[0] == 1


def test_full_refund_with_consumed_quota_requires_review(conn):
    conn.db.execute("INSERT INTO quota_reservations VALUES ('sub','committed')")
    with pytest.raises(ValueError, match="service used or reserved"):
        request_refund(conn, "alice", ORDER, 3900000, "test-key")
    assert conn.db.execute("SELECT COUNT(*) FROM refunds").fetchone()[0] == 0
