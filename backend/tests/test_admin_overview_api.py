from contextlib import contextmanager
import sqlite3

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from admin_overview_api import build_admin_overview_router


@pytest.mark.parametrize("identity", [False, None, 1, "true", {"admin": True}])
def test_overview_denies_non_admin_without_database(identity):
    app = FastAPI()
    def database():
        pytest.fail("unauthorized request reached database")
    app.include_router(build_admin_overview_router(lambda: identity, database))
    assert TestClient(app).get("/api/admin/overview").status_code == 403


def test_overview_returns_aggregate_counts_and_never_private_fields():
    # SQLite supports the aggregate SQL; PostgreSQL transaction settings are
    # exercised by the preview integration gate, not this adapter.
    @contextmanager
    def database():
        db = sqlite3.connect(":memory:")
        try:
            db.executescript("""
                CREATE TABLE parents(id TEXT, email TEXT);
                CREATE TABLE parent_email_status(verified_at TEXT);
                CREATE TABLE books(title TEXT);
                CREATE TABLE ai_jobs(status TEXT, payload TEXT);
                CREATE TABLE illustration_jobs(status TEXT);
                INSERT INTO parents VALUES('a','private@example.test'),('b','other@example.test');
                INSERT INTO parent_email_status VALUES('2026-01-01'),(NULL);
                INSERT INTO books VALUES('private title');
                INSERT INTO ai_jobs VALUES('queued','private prompt'),('completed',''),('failed','');
                INSERT INTO illustration_jobs VALUES('needs_review'),('processing');
            """)
            class Adapter:
                @contextmanager
                def transaction(self):
                    yield
                def execute(self, query):
                    if query.startswith("SET "):
                        return None
                    return db.execute(query)
            yield Adapter()
        finally:
            db.close()
    app = FastAPI()
    app.include_router(build_admin_overview_router(lambda: True, database))
    client = TestClient(app)
    result = client.get("/api/admin/overview")
    assert result.status_code == 200
    assert result.headers["cache-control"] == "private, no-store"
    assert result.json() == {
        "mode": "preview", "scope": "current_database",
        "accounts": {"total": 2, "verified": 1}, "books": {"total": 1},
        "jobs": {
            "text": {"total": 3, "queued": 1, "processing": 0, "completed": 1, "needs_review": 0, "other": 1},
            "illustrations": {"total": 2, "queued": 0, "processing": 1, "completed": 0, "needs_review": 1, "other": 0},
        },
    }
    assert "private" not in result.text
    for _ in range(11):
        assert client.get("/api/admin/overview").status_code == 200
    assert client.get("/api/admin/overview").status_code == 429
