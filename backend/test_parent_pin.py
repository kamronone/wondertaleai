"""Isolated PIN API contract tests, fictional SQLite accounts only."""
import base64,json,sqlite3,time,uuid
from contextlib import contextmanager
from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from parent_pin import SCHEMA,build_parent_pin_router

def test_pin_setup_unlock_lock_and_rate_limit(tmp_path):
    owner=str(uuid.uuid4())
    sid,second=str(uuid.uuid4()),str(uuid.uuid4())
    @contextmanager
    def connection():
        with sqlite3.connect(tmp_path/"pin.db") as c:
            c.execute("PRAGMA foreign_keys=ON")
            yield c
    def sql(c,q,args=()):return c.execute(q,args)
    def token(id):
        return "Bearer "+base64.urlsafe_b64encode(json.dumps({"sub":owner,"sid":id}).encode()).decode()+".mock"
    with connection() as c:
        c.execute("CREATE TABLE parents(id TEXT PRIMARY KEY,password_hash TEXT)")
        c.execute("CREATE TABLE sessions(id TEXT PRIMARY KEY,owner_id TEXT,revoked INTEGER,expires_at INTEGER)")
        c.execute("INSERT INTO parents VALUES(?,?)",(owner,"password"))
        for id in (sid,second):c.execute("INSERT INTO sessions VALUES(?,?,0,?)",(id,owner,int(time.time())+3600))
        for statement in SCHEMA:c.execute(statement)
    app=FastAPI()
    router,guard=build_parent_pin_router(lambda:owner,connection,sql,False,base64.urlsafe_b64decode,lambda value:"hashed:"+value,lambda value,hashed:hashed in (value,"hashed:"+value),"local-test-secret")
    app.include_router(router)
    from fastapi import Depends
    @app.get("/guard")
    def guarded(parent=Depends(guard)):return {"ok":True}
    client=TestClient(app,headers={"Authorization":token(sid)})
    assert client.get("/guard").status_code==403
    assert client.put("/api/parent-pin/setup",json={"password":"password","pin":"123456"}).status_code==200
    assert client.get("/guard").status_code==403
    assert client.post("/api/parent-pin/unlock",json={"pin":"123456"}).status_code==200
    assert client.get("/guard").status_code==200
    assert client.get("/guard",headers={"Authorization":token(second)}).status_code==403
    assert client.post("/api/parent-pin/lock").status_code==204
    assert client.get("/guard").status_code==403
    for _ in range(5):
        assert client.post("/api/parent-pin/unlock",json={"pin":"999999"}).status_code==403
    assert client.post("/api/parent-pin/unlock",json={"pin":"123456"}).status_code==429
    assert client.get("/api/parent-pin/status").json()["retry_after"]>0
