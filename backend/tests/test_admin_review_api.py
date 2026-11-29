from contextlib import contextmanager
import sqlite3
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from admin_review_api import build_admin_review_router

ID1 = "11111111-1111-4111-8111-111111111111"
ID2 = "22222222-2222-4222-8222-222222222222"
ID3 = "33333333-3333-4333-8333-333333333333"

@pytest.mark.parametrize("identity", [None, False, 1, "true", {"admin": True}])
def test_review_rejects_non_admin(identity):
    app = FastAPI()
    def db():
        pytest.fail("unauthorized request reached database")
    app.include_router(build_admin_review_router(lambda: identity, db))
    assert TestClient(app).get("/api/admin/review/jobs").status_code == 403

def test_review_returns_only_pending_metadata_and_no_approval():
    @contextmanager
    def db():
        connection = sqlite3.connect(":memory:")
        try:
            for table in ("ai_jobs", "illustration_jobs"):
                connection.execute(f"CREATE TABLE {table}(id TEXT,status TEXT,created_at TEXT,completed_at TEXT,payload TEXT)")
                connection.executemany(f"INSERT INTO {table} VALUES(?,?,?,?,?)", [
                    (ID1,"needs_review","2026-11-29",None,"private prompt"),
                    (ID2,"completed","2026-11-29",None,"private story"),
                    (ID3,"needs_review","2026-11-29",None,"private photo"),
                ])
            class Adapter:
                @contextmanager
                def transaction(self):
                    yield
                def execute(self, query, args=()):
                    if query.startswith("SET "):
                        return None
                    return connection.execute(query.replace("%s","?"),args)
            yield Adapter()
        finally:
            connection.close()
    app = FastAPI()
    app.include_router(build_admin_review_router(lambda: True, db))
    client = TestClient(app)
    for kind in ("text","illustrations"):
        response=client.get("/api/admin/review/jobs",params={"kind":kind,"limit":1})
        assert response.status_code == 200
        assert response.headers["cache-control"] == "private, no-store"
        value=response.json()
        assert value["items"] == [{"id":ID1,"created_at":"2026-11-29","completed_at":None,"status":"needs_review"}]
        assert value["next_cursor"] == ID1
        assert value["approval_enabled"] is False
        assert "private" not in response.text
        second=client.get("/api/admin/review/jobs",params={"kind":kind,"limit":1,"after":ID1}).json()
        assert second["items"][0]["id"] == ID3
        assert second["next_cursor"] is None
    assert client.get("/api/admin/review/jobs?kind=invalid").status_code == 422
    assert client.post("/api/admin/review/jobs").status_code == 405
