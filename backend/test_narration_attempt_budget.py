import hashlib
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from uuid import UUID

import pytest
from narration_attempt_budget import initialize_narration_ledger, reserve_narration_attempt, NarrationBudgetDenied
from ai_page_narration import generate_page_narration
from test_ai_page_narration import sample

OWNER = str(UUID(int=1))
OTHER = str(UUID(int=2))
BOOK = str(UUID(int=3))
TEXT = "The fox went home."
VERSION = hashlib.sha256(TEXT.encode()).hexdigest()


@pytest.fixture
def ledger(tmp_path, monkeypatch):
    for key, value in {
        "APP_ENV": "development", "ENABLE_AI_NARRATION": "true",
        "AI_NARRATION_EMERGENCY_STOP": "false", "ENABLE_DEV_NARRATION_LEDGER": "true",
        "NARRATION_ESTIMATE_MICRO_USD": "100", "NARRATION_DAILY_GLOBAL_MICRO_USD": "300",
        "NARRATION_DAILY_PARENT_MICRO_USD": "200",
    }.items():
        monkeypatch.setenv(key, value)
    path = tmp_path / "narration.sqlite"
    with sqlite3.connect(path) as conn:
        initialize_narration_ledger(conn)
    return path


def attempt(path, **changes):
    values = dict(owner=OWNER, book=BOOK, page=1, version=VERSION, language="en", voice="gentle")
    values.update(changes)
    with sqlite3.connect(path, timeout=10) as conn:
        return reserve_narration_attempt(conn, **values)


def totals(path):
    with sqlite3.connect(path) as conn:
        return conn.execute("SELECT COUNT(*), COALESCE(SUM(reserved_micro_usd),0) FROM narration_attempts").fetchone()


def test_duplicate_persists_across_connections(ledger):
    assert attempt(ledger) is True
    assert attempt(ledger) is False
    assert totals(ledger) == (1, 100)


def test_parent_and_global_limits_rollback(ledger):
    assert attempt(ledger)
    assert attempt(ledger, page=2)
    with pytest.raises(NarrationBudgetDenied, match="exhausted"):
        attempt(ledger, page=3)
    assert totals(ledger) == (2, 200)
    assert attempt(ledger, owner=OTHER)
    with pytest.raises(NarrationBudgetDenied, match="exhausted"):
        attempt(ledger, owner=OTHER, page=2)
    assert totals(ledger) == (3, 300)


def test_concurrent_duplicates_get_one_reservation(ledger):
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: attempt(ledger), range(12)))
    assert results.count(True) == 1
    assert totals(ledger) == (1, 100)


@pytest.mark.parametrize("field,value", [("page", True), ("page", 21), ("version", "bad"), ("owner", "bad"), ("voice", "custom")])
def test_invalid_variant(ledger, field, value):
    with pytest.raises(NarrationBudgetDenied):
        attempt(ledger, **{field: value})
    assert totals(ledger) == (0, 0)


@pytest.mark.parametrize("field,value", [("APP_ENV", "production"), ("ENABLE_DEV_NARRATION_LEDGER", "false"), ("AI_NARRATION_EMERGENCY_STOP", "true"), ("NARRATION_ESTIMATE_MICRO_USD", "9"*5000), ("NARRATION_DAILY_PARENT_MICRO_USD", "99")])
def test_fail_closed_configuration(ledger, monkeypatch, field, value):
    monkeypatch.setenv(field, value)
    with pytest.raises(NarrationBudgetDenied):
        attempt(ledger)
    assert totals(ledger) == (0, 0)


def test_failed_renderer_does_not_allow_second_paid_attempt(ledger):
    calls = []
    def render(**request):
        calls.append(request)
        raise TimeoutError("synthetic timeout")
    kwargs = dict(renderer=render, permission=lambda: True,
                  text_moderator=lambda _: True, audio_moderator=lambda _: True,
                  reserve_attempt=partial(attempt, ledger))
    with pytest.raises(TimeoutError):
        generate_page_narration(TEXT, "en", "gentle", **kwargs)
    with pytest.raises(PermissionError, match="fresh narration reservation"):
        generate_page_narration(TEXT, "en", "gentle", **kwargs)
    assert len(calls) == 1
    assert totals(ledger) == (1, 100)


def test_successful_renderer_uses_committed_reservation(ledger):
    def render(**_):
        assert totals(ledger) == (1, 100)
        return sample()
    assert generate_page_narration(TEXT, "en", "gentle", renderer=render,
        permission=lambda: True, text_moderator=lambda _: True, audio_moderator=lambda _: True,
        reserve_attempt=partial(attempt, ledger)) == sample()


def test_does_not_commit_unrelated_transaction(ledger):
    with sqlite3.connect(ledger) as conn:
        conn.execute("BEGIN")
        with pytest.raises(NarrationBudgetDenied, match="idle"):
            reserve_narration_attempt(conn, owner=OWNER, book=BOOK, page=1,
                version=VERSION, language="en", voice="gentle")
        assert conn.in_transaction
        conn.rollback()
