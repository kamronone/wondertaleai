"""Development-only SQLite narration attempt ledger; no provider or live DB.

Use a dedicated, persistent local SQLite connection and trusted owner/book
identity plus immutable chapter content version. Never expose as a public API.
"""
from datetime import datetime, timezone
import os
import re
import sqlite3
from uuid import UUID


class NarrationBudgetDenied(RuntimeError):
    pass


def _gate():
    if (os.getenv("APP_ENV", "") != "development"
            or os.getenv("ENABLE_AI_NARRATION", "false") != "true"
            or os.getenv("AI_NARRATION_EMERGENCY_STOP", "true") != "false"
            or os.getenv("ENABLE_DEV_NARRATION_LEDGER", "false") != "true"):
        raise NarrationBudgetDenied("Local narration ledger disabled")


def _limit(name, ceiling):
    value = os.getenv(name, "")
    if not re.fullmatch(r"[1-9][0-9]{0,7}", value) or int(value) > ceiling:
        raise NarrationBudgetDenied("Narration budget not configured")
    return int(value)


def _limits():
    amount = _limit("NARRATION_ESTIMATE_MICRO_USD", 1_000_000)
    global_cap = _limit("NARRATION_DAILY_GLOBAL_MICRO_USD", 20_000_000)
    owner_cap = _limit("NARRATION_DAILY_PARENT_MICRO_USD", 5_000_000)
    if amount > min(global_cap, owner_cap):
        raise NarrationBudgetDenied("Estimate exceeds configured budget")
    return amount, global_cap, owner_cap


def _connection(conn):
    _gate()
    if not isinstance(conn, sqlite3.Connection) or conn.in_transaction:
        raise NarrationBudgetDenied("Dedicated idle SQLite connection required")


def initialize_narration_ledger(conn):
    """Explicit setup of a separate local ledger, never automatic on import."""
    _connection(conn)
    conn.execute("""CREATE TABLE IF NOT EXISTS narration_attempts (
        owner TEXT NOT NULL, book TEXT NOT NULL, page INTEGER NOT NULL,
        version TEXT NOT NULL, language TEXT NOT NULL, voice TEXT NOT NULL,
        day TEXT NOT NULL, reserved_micro_usd INTEGER NOT NULL CHECK(reserved_micro_usd > 0),
        PRIMARY KEY(owner,book,page,version,language,voice)
    )""")
    conn.execute("CREATE INDEX IF NOT EXISTS narration_attempts_day_owner ON narration_attempts(day,owner)")


def _uuid(value):
    try:
        return str(UUID(value))
    except (ValueError, TypeError, AttributeError):
        raise NarrationBudgetDenied("Invalid trusted narration identity") from None


def reserve_narration_attempt(conn, *, owner, book, page, version, language, voice):
    """Commit one irreversible estimate before calling the renderer.

    False means this exact variant was already attempted, even on another day.
    A trusted caller must verify ownership, permission and immutable version
    against the actual page. Estimates are not actual charges or provider caps.
    """
    _connection(conn)
    owner, book = _uuid(owner), _uuid(book)
    if (type(page) is not int or not 1 <= page <= 20
            or not isinstance(version, str) or not re.fullmatch(r"[a-f0-9]{64}", version)
            or language not in ("ru", "uz", "en") or voice not in ("gentle", "clear")):
        raise NarrationBudgetDenied("Invalid narration variant")
    identity = (owner, book, page, version, language, voice)
    conn.execute("BEGIN IMMEDIATE")
    try:
        _gate()
        amount, global_cap, owner_cap = _limits()
        if conn.execute("SELECT 1 FROM narration_attempts WHERE owner=? AND book=? AND page=? AND version=? AND language=? AND voice=?", identity).fetchone():
            conn.execute("COMMIT")
            return False
        day = datetime.now(timezone.utc).date().isoformat()
        global_used, owner_used = conn.execute(
            "SELECT COALESCE(SUM(reserved_micro_usd),0), "
            "COALESCE(SUM(CASE WHEN owner=? THEN reserved_micro_usd ELSE 0 END),0) "
            "FROM narration_attempts WHERE day=?", (owner, day)).fetchone()
        if global_used + amount > global_cap or owner_used + amount > owner_cap:
            raise NarrationBudgetDenied("Narration budget exhausted")
        conn.execute("INSERT INTO narration_attempts VALUES(?,?,?,?,?,?,?,?)", (*identity, day, amount))
        conn.execute("COMMIT")
        return True
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
