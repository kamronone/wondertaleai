import sqlite3
import pytest
from ai_queue_claim import claim_next_job


def create_db(path):
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE ai_jobs(id TEXT PRIMARY KEY,owner_id TEXT,request_key TEXT,payload TEXT,status TEXT,created_at TEXT,started_at TEXT)")
    c.executemany("INSERT INTO ai_jobs VALUES(?,?,?,?,?,?,NULL)", [
        ("first","owner","key-one","fictional story", "queued","2026-01-01"),
        ("second","owner","key-two","another fictional story", "queued","2026-01-02"),
    ])
    c.commit()
    return c


def sql(c, query, args=()):
    return c.execute(query, args)


def test_claim_erases_payload_without_requeue(tmp_path):
    path = tmp_path / "queue.db"
    with create_db(path) as c:
        row = claim_next_job(c, sql, False, "2026-01-03")
        assert row == ("first","owner","key-one","fictional story")
    with sqlite3.connect(path) as c:
        assert c.execute("SELECT status,payload FROM ai_jobs WHERE id='first'").fetchone() == ("processing", "")
        assert claim_next_job(c, sql, False, "2026-01-04")[0] == "second"
    with sqlite3.connect(path) as c:
        assert claim_next_job(c, sql, False, "2026-01-05") is None


def test_rollback_preserves_unclaimed_payload(tmp_path):
    with create_db(tmp_path / "queue.db") as c:
        with pytest.raises(RuntimeError):
            try:
                claim_next_job(c, sql, False, "2026-01-03")
                raise RuntimeError("simulated failure before commit")
            except RuntimeError:
                c.rollback()
                raise
        assert c.execute("SELECT status,payload FROM ai_jobs WHERE id='first'").fetchone() == ("queued", "fictional story")
        assert claim_next_job(c, sql, False, "2026-01-04")[0] == "first"


def test_postgres_claim_uses_skip_locked_and_scrubs_payload():
    calls = []
    class Cursor:
        rowcount = 1
        def fetchone(self):
            return ("id","owner","key","fictional story")
    def fake_sql(c, query, args=()):
        calls.append((query,args))
        return Cursor()
    assert claim_next_job(object(),fake_sql,True,"now")[0] == "id"
    assert calls[0][0].endswith("FOR UPDATE SKIP LOCKED")
    assert "payload=''" in calls[1][0]
    assert calls[1][1] == ("now","id")
