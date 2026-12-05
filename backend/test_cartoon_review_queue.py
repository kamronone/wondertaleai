"""Local SQLite metadata review tests, no provider or child photos."""
import importlib
import json
import uuid
import pytest
from fastapi.testclient import TestClient

def test_cartoon_review_owner_replay_cancel_and_delete(monkeypatch,tmp_path):
    for key,value in {"APP_ENV":"development","AUTH_SECRET":"local-test-"+"x"*48,
                      "DATABASE_URL":"sqlite:///"+str(tmp_path/"cartoon-review.sqlite"),
                      "ENABLE_REGISTRATION":"true","REQUIRE_EMAIL_VERIFICATION":"false",
                      "ENABLE_DEV_CARTOON_PLAN":"true","ENABLE_DEV_CARTOON_REVIEW":"true"}.items():
        monkeypatch.setenv(key,value)
    import secure_main
    db=importlib.reload(secure_main)
    client=TestClient(db.app)
    def register():
        r=client.post("/api/auth/register",json={"email":uuid.uuid4().hex+"@example.com","password":"local-test-password-123"})
        assert r.status_code==201,r.text
        token=r.json()["access_token"]
        return db.current_parent("Bearer "+token),{"Authorization":"Bearer "+token}
    owner,auth=register()
    other,foreign=register()
    book=str(uuid.uuid4())
    with db.connection() as c:
        story=json.dumps({"pages":[{"number":i,"text":"A kind fox follows a path."} for i in range(1,9)]})
        db.sql(c,"INSERT INTO books(id,owner_id,title,child_name,age,story,created_at) VALUES(?,?,?,?,?,?,?)",(book,owner,"Story","Alex",7,story,"2026-11-29T00:00:00Z"))
        c.commit()
    endpoint="/api/books/cartoon-review"
    body={"book_id":book,"style":"storybook","clip_seconds":6}
    assert client.post(endpoint,headers=foreign,json=body).status_code==404
    assert client.post(endpoint,json=body).status_code==401
    r=client.post(endpoint,headers=auth,json=body)
    assert r.status_code==202,r.text
    job=r.json()
    assert job["duration_seconds"]==48
    assert job["generation_started"] is False and job["budget_reserved"] is False
    assert job["video_available"] is False and job["estimated_micro_usd"] is None
    assert client.post(endpoint,headers=auth,json=body).json()==job
    assert client.get(endpoint,headers=auth).json()==[job]
    assert client.get(endpoint,headers=foreign).json()==[]
    assert client.post(endpoint,headers=auth,json={**body,"clip_seconds":4}).status_code==202
    assert client.post(endpoint,headers=auth,json={**body,"clip_seconds":8}).status_code==429
    assert client.delete(endpoint+"/"+job["id"],headers=foreign).status_code==404
    assert client.delete(endpoint+"/"+job["id"],headers=auth).status_code==204
    assert client.post(endpoint,headers=auth,json=body).json()["status"]=="cancelled"
    assert client.post(endpoint,headers=auth,json={**body,"clip_seconds":8}).status_code==202
    with db.connection() as c:
        db.sql(c,"DELETE FROM books WHERE id=?",(book,))
        c.commit()
    assert client.get(endpoint,headers=auth).json()==[]
    monkeypatch.setenv("ENABLE_DEV_CARTOON_REVIEW","false")
    assert client.get(endpoint,headers=auth).status_code==404

def test_budget_estimates_are_not_charges(monkeypatch):
    from cartoon_budget import cartoon_budget
    monkeypatch.delenv("CARTOON_ESTIMATE_MICRO_USD_PER_SECOND",raising=False)
    monkeypatch.delenv("CARTOON_ESTIMATE_MAX_JOB_MICRO_USD",raising=False)
    assert cartoon_budget(48)["estimate_state"]=="unconfigured"
    monkeypatch.setenv("CARTOON_ESTIMATE_MICRO_USD_PER_SECOND","10000")
    monkeypatch.setenv("CARTOON_ESTIMATE_MAX_JOB_MICRO_USD","500000")
    assert cartoon_budget(48)=={"estimated_micro_usd":480000,"estimate_limit_micro_usd":500000,"estimate_state":"within_limit"}
    assert cartoon_budget(64)["estimate_state"]=="exceeds_limit"
    monkeypatch.setenv("CARTOON_ESTIMATE_MICRO_USD_PER_SECOND","invalid")
    assert cartoon_budget(48)["estimated_micro_usd"] is None
