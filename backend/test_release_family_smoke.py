"""Run independently in a fresh pytest process; temporary SQLite, no providers."""
import json
import os
import subprocess
import sys
from pathlib import Path


def test_secure_api_family_lifecycle(tmp_path):
    # Fresh process avoids imported secure_main globals from unrelated tests.
    # Inherit no application credentials, URLs, provider keys or feature flags.
    env = {k: v for k, v in os.environ.items() if k in (
        "PATH", "SYSTEMROOT", "WINDIR", "HOME", "TMPDIR", "TMP", "TEMP",
        "LANG", "LC_ALL", "LD_LIBRARY_PATH"
    )}
    env.update({
        "APP_ENV": "development",
        "AUTH_SECRET": "isolated-release-smoke-" + "x" * 48,
        "DATABASE_URL": "sqlite:///" + str(tmp_path / "release.sqlite"),
        "ENABLE_REGISTRATION": "true",
        "REQUIRE_EMAIL_VERIFICATION": "false",
        "ENABLE_TEXT_AI": "false",
        "ENABLE_AI_JOBS": "false",
        "ENABLE_AI_ILLUSTRATIONS": "false",
        "ENABLE_PARENT_PIN": "true",
        "ENABLE_FAMILY_TIME_LIMIT": "true",
        "ENABLE_FAMILY_CONTENT_GUARD": "true",
        "ENABLE_READING_OWNER_INTEGRITY": "true",
        "ENABLE_API_QUERY_INDEXES": "true",
        "CARTOON_EMERGENCY_STOP": "true",
    })
    code = r'''
import json
import secure_main as db
from fastapi.testclient import TestClient

assert not db.IS_PG and db.APP_ENV == "development"
with TestClient(db.app) as client:
    assert client.get("/api/ready").status_code == 200
    password = "synthetic-smoke-password-2026"
    def register(email):
        response = client.post("/api/auth/register", json={"email":email,"password":password})
        assert response.status_code == 201, response.text
        return {"Authorization":"Bearer "+response.json()["access_token"]}
    first = register("synthetic-a@example.com")
    foreign = register("synthetic-b@example.com")
    book = client.post("/api/books", headers=first, json={
        "title":"Synthetic story","child_name":"Fictional hero","age":7,
        "story":json.dumps({"language":"en","pages":[{"number":1,"text":"A fox walks.","image_url":""},{"number":2,"text":"The fox rests.","image_url":""}]})
    })
    assert book.status_code == 201, book.text
    book_id = book.json()["id"]
    assert client.get("/api/books/"+book_id, headers=foreign).status_code == 404
    assert client.get("/api/books", headers=first).headers["Cache-Control"] == "private, no-store"
    pin = "/api/parent-pin"
    assert client.put(pin+"/setup", headers=first, json={"password":password,"pin":"123456"}).status_code == 200
    assert client.put(pin+"/time/policy", headers=first, json={"daily_minutes":15}).status_code == 403
    assert client.post(pin+"/unlock", headers=first, json={"pin":"123456"}).status_code == 200
    assert client.put(pin+"/time/policy", headers=first, json={"daily_minutes":15}).status_code == 200
    assert client.post(pin+"/lock", headers=first).status_code == 204
    denied = client.get("/api/books", headers=first)
    assert denied.status_code == 403
    assert denied.json()["detail"]["code"] == "family_time_required"
    assert client.get("/api/me", headers=first).status_code == 200
    lease = client.post(pin+"/time/lease", headers=first)
    assert lease.status_code == 200 and lease.json()["lease_seconds"] > 0
    assert client.get("/api/books", headers=first).status_code == 200
    assert client.get("/api/books/"+book_id, headers=foreign).status_code == 404
    changed = client.post("/api/auth/change-password", headers=first, json={
        "current_password":password,"new_password":"new-synthetic-password-2026"
    })
    assert changed.status_code == 200, changed.text
    assert client.get("/api/me", headers=first).status_code == 401
    replacement = {"Authorization":"Bearer "+changed.json()["access_token"]}
    assert client.get("/api/me", headers=replacement).status_code == 200
    assert client.get("/api/books", headers=replacement).status_code == 403
    assert client.post(pin+"/unlock", headers=replacement, json={"pin":"123456"}).status_code == 200
    assert client.get("/api/books/"+book_id, headers=replacement).status_code == 200
    assert client.post("/api/auth/logout-all", headers=replacement).status_code == 204
    assert client.get("/api/me", headers=replacement).status_code == 401
    assert client.get("/api/me", headers=foreign).status_code == 200
'''
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=Path(__file__).resolve().parent,
        env=env, capture_output=True, text=True, timeout=90,
    )
    assert result.returncode == 0, result.stderr + result.stdout
