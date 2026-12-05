import sqlite3
import pytest
from cartoon_safety import emergency_stop_released, purge_owner_expired_video


@pytest.mark.parametrize("value,expected", [(None, False), ("true", False), ("", False), ("typo", False), ("false", True)])
def test_emergency_stop_defaults_closed(monkeypatch, value, expected):
    if value is None:
        monkeypatch.delenv("CARTOON_EMERGENCY_STOP", raising=False)
    else:
        monkeypatch.setenv("CARTOON_EMERGENCY_STOP", value)
    assert emergency_stop_released() is expected


def test_owner_cleanup_and_expiry_boundary():
    with sqlite3.connect(":memory:") as c:
        c.executescript("""
        CREATE TABLE cartoon_review_jobs(id TEXT PRIMARY KEY, owner_id TEXT);
        INSERT INTO cartoon_review_jobs VALUES ('a1','a'),('a2','a'),('b1','b');
        CREATE TABLE cartoon_synthetic_films(job_id TEXT, expires_at INTEGER);
        CREATE TABLE cartoon_synthetic_assets(job_id TEXT, expires_at INTEGER);
        INSERT INTO cartoon_synthetic_films VALUES ('a1',100),('a2',101),('b1',99);
        INSERT INTO cartoon_synthetic_assets VALUES ('a1',100),('a2',101),('b1',99);
        """)
        sql = lambda db, query, args: db.execute(query, args)
        for _ in range(2):
            purge_owner_expired_video(c, sql, 'a', 100)
        for table in ('cartoon_synthetic_films','cartoon_synthetic_assets'):
            assert c.execute(f'SELECT job_id FROM {table} ORDER BY job_id').fetchall() == [('a2',),('b1',)]
