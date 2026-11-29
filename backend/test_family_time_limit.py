import base64,json,sqlite3,time,uuid
from contextlib import contextmanager
from fastapi import FastAPI,Header,HTTPException
from fastapi.testclient import TestClient
from family_time_limit import SCHEMA,build_family_time_router

def test_server_lease_and_pin_guard(tmp_path,monkeypatch):
    owner,sid,other=[str(uuid.uuid4()) for _ in range(3)]
    now=1800000000
    monkeypatch.setattr("family_time_limit.time.time",lambda:now)
    @contextmanager
    def connection():
        with sqlite3.connect(tmp_path/"time.db") as c:
            c.execute("PRAGMA foreign_keys=ON")
            yield c
    def sql(c,q,args=()):return c.execute(q,args)
    def token(s):return "Bearer "+base64.urlsafe_b64encode(json.dumps({"sub":owner,"sid":s}).encode()).decode()+".mock"
    with connection() as c:
        c.execute("CREATE TABLE parents(id TEXT PRIMARY KEY)")
        c.execute("CREATE TABLE sessions(id TEXT PRIMARY KEY,owner_id TEXT,revoked INTEGER,expires_at INTEGER)")
        c.execute("CREATE TABLE parent_pin_state(owner_id TEXT PRIMARY KEY,pin_hash TEXT,unlocked_sid TEXT,unlocked_until INTEGER)")
        c.execute("INSERT INTO parents VALUES(?)",(owner,))
        for s in (sid,other):c.execute("INSERT INTO sessions VALUES(?,?,0,?)",(s,owner,now+100000))
        c.execute("INSERT INTO parent_pin_state VALUES(?,?,?,?)",(owner,"hash",sid,now+300))
        for q in SCHEMA:c.execute(q)
    app=FastAPI()
    app.include_router(build_family_time_router(lambda:owner,lambda:owner,connection,sql,False,base64.urlsafe_b64decode))
    client=TestClient(app,headers={"Authorization":token(sid)})
    url="/api/parent-pin/time"
    assert client.post(url+"/lease").json()["daily_minutes"]==0
    assert client.put(url+"/policy",json={"daily_minutes":15},headers={"Authorization":token(other)}).status_code==403
    assert client.put(url+"/policy",json={"daily_minutes":15}).status_code==200
    first=client.post(url+"/lease").json()
    assert first["used_seconds"]==30 and first["lease_seconds"]==30
    assert client.post(url+"/lease").json()==first
    assert client.post(url+"/lease",headers={"Authorization":token(other)}).json()["lease_seconds"]==0
    now+=30
    assert client.post(url+"/lease").json()["used_seconds"]==60
    with connection() as c:c.execute("UPDATE family_time_usage SET used_seconds=900,lease_until=0")
    assert client.post(url+"/lease").json()["remaining_seconds"]==0
    assert client.put(url+"/policy",json={"daily_minutes":0}).status_code==200
    assert client.post(url+"/lease").json()["daily_minutes"]==0
