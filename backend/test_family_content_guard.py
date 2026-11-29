"""Guard checks an existing server lease and never reserves time itself."""
import base64,json,sqlite3,uuid
from contextlib import contextmanager
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from family_time_limit import SCHEMA,build_family_content_guard

def test_content_guard_boundaries(tmp_path,monkeypatch):
    owner,sid,other=[str(uuid.uuid4()) for _ in range(3)]
    now=1800000000
    monkeypatch.setattr("family_time_limit.time.time",lambda:now)
    @contextmanager
    def connection():
        with sqlite3.connect(tmp_path/"guard.db") as c:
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
        for q in SCHEMA:c.execute(q)
    app=FastAPI()
    guard=build_family_content_guard(lambda:owner,connection,sql,False,base64.urlsafe_b64decode)
    @app.get("/content")
    def content(parent=Depends(guard)):return {"ok":True}
    client=TestClient(app,headers={"Authorization":token(sid)})
    assert client.get("/content").status_code==200
    with connection() as c:
        c.execute("INSERT INTO family_time_policy VALUES(?,15)",(owner,))
    assert client.get("/content").status_code==403
    with connection() as c:
        assert c.execute("SELECT COUNT(*) FROM family_time_usage").fetchone()[0]==0
        c.execute("INSERT INTO family_time_usage VALUES(?,?,?,?,?)",(owner,now//86400,900,sid,now+30))
    assert client.get("/content").status_code==200
    assert client.get("/content",headers={"Authorization":token(other)}).status_code==403
    now+=30
    assert client.get("/content").status_code==403
    with connection() as c:
        c.execute("INSERT INTO parent_pin_state VALUES(?,?,?,?)",(owner,"hash",sid,now+300))
    assert client.get("/content").status_code==200
    assert client.get("/content",headers={"Authorization":token(other)}).status_code==403
    with connection() as c:c.execute("UPDATE sessions SET revoked=1 WHERE id=?",(sid,))
    assert client.get("/content").status_code==401
