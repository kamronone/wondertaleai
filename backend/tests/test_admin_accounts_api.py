import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from admin_accounts_api import build_admin_accounts_router

ADMIN = "11111111-1111-4111-8111-111111111111"
OTHER = "22222222-2222-4222-8222-222222222222"

@pytest.mark.parametrize("identity", [None, True, OTHER, {"id": ADMIN}])
def test_admin_accounts_denies_unapproved_identity(identity):
    app = FastAPI()
    def db():
        pytest.fail("unauthorized access reached database")
    app.include_router(build_admin_accounts_router(lambda: identity, db, lambda: {ADMIN}))
    client = TestClient(app)
    assert client.get("/api/admin/accounts").status_code == 403
    assert client.post(f"/api/admin/accounts/{OTHER}/revoke-sessions").status_code == 403

def test_administrator_cannot_revoke_protected_accounts():
    app = FastAPI()
    def db():
        pytest.fail("protected account reached database")
    app.include_router(build_admin_accounts_router(lambda: ADMIN, db, lambda: {ADMIN, OTHER}))
    client = TestClient(app)
    assert client.post(f"/api/admin/accounts/{ADMIN}/revoke-sessions").status_code == 403
    assert client.post(f"/api/admin/accounts/{OTHER}/revoke-sessions").status_code == 403
    assert client.get("/api/admin/accounts?limit=51").status_code == 422
    assert client.get("/api/admin/accounts?after=invalid").status_code == 422
