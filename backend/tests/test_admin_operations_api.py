from contextlib import contextmanager
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from admin_operations_api import build_admin_operations_router

@pytest.mark.parametrize("identity", [False, None, 1, "true", {"admin": True}])
def test_operations_reject_non_admin(identity):
    app=FastAPI()
    def db():
        pytest.fail("unauthorized database access")
    app.include_router(build_admin_operations_router(lambda: identity, db))
    client=TestClient(app)
    for path in ("status","events"):
        assert client.get("/api/admin/operations/"+path).status_code == 403

def test_diagnostics_do_not_invent_health_and_events_are_paginated(monkeypatch):
    monkeypatch.setenv("ILLUSTRATION_EMERGENCY_STOP","true")
    rows=[(3,None,None,"revoke_sessions",2,"2026-11-29T00:00:00Z"),
          (2,None,None,"revoke_sessions",1,"2026-11-28T00:00:00Z")]
    class Result:
        def __init__(self, data): self.data=data
        def fetchone(self): return self.data[0]
        def fetchall(self): return self.data
    class DB:
        @contextmanager
        def transaction(self): yield
        def execute(self, query, args=()):
            if query.startswith("SET "): return Result([])
            if query=="SELECT 1": return Result([(1,)])
            if "illustration_runtime_control" in query: return Result([(0,)])
            if "to_regclass" in query: return Result([(True,)])
            if "FROM admin_account_events" in query:
                result=rows if len(args)==1 else [r for r in rows if r[0]<args[0]]
                return Result(result[:args[-1]])
            raise AssertionError(query)
    @contextmanager
    def db(): yield DB()
    app=FastAPI()
    app.include_router(build_admin_operations_router(lambda: True, db))
    client=TestClient(app)
    response=client.get("/api/admin/operations/status")
    assert response.headers["cache-control"]=="private, no-store"
    status=response.json()
    assert status["database"]=="reachable"
    assert status["worker_health"]==status["provider_health"]=="unknown"
    assert status["illustrations_paused"] is True
    page=client.get("/api/admin/operations/events?limit=1").json()
    assert page["items"][0]["id"]==page["next_cursor"]=="3"
    page=client.get("/api/admin/operations/events?limit=1&before=3").json()
    assert page["items"][0]["id"]=="2" and page["next_cursor"] is None
    assert client.get("/api/admin/operations/events?before=-1").status_code==422
    assert client.post("/api/admin/operations/events").status_code==405
