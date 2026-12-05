"""SQLite API test with isolated fictional accounts and books."""
import json,sqlite3,uuid
from contextlib import contextmanager
from fastapi import FastAPI
from fastapi.testclient import TestClient
from child_reading_progress import SCHEMA,build_child_progress_router

def test_independent_progress_and_owner_boundary(tmp_path):
    path=tmp_path/"children.db"
    @contextmanager
    def connection():
        with sqlite3.connect(path) as c:
            c.execute("PRAGMA foreign_keys=ON")
            yield c
    def sql(c,q,args=()):
        return c.execute(q,args)
    owner,other,child,second,foreign,book,other_book=[str(uuid.uuid4()) for _ in range(7)]
    with connection() as c:
        c.execute("CREATE TABLE children(id TEXT PRIMARY KEY,owner_id TEXT,nickname TEXT,created_at TEXT)")
        c.execute("CREATE TABLE books(id TEXT PRIMARY KEY,owner_id TEXT,story TEXT)")
        for id,parent in [(child,owner),(second,owner),(foreign,other)]:
            c.execute("INSERT INTO children VALUES(?,?,?,?)",(id,parent,"fictional","2026"))
        for id,parent in [(book,owner),(other_book,other)]:
            c.execute("INSERT INTO books VALUES(?,?,?)",(id,parent,json.dumps({"pages":[{"text":"One"},{"text":"Two"}]})))
        for statement in SCHEMA:c.execute(statement)
    app=FastAPI()
    app.include_router(build_child_progress_router(lambda:owner,connection,sql,False))
    client=TestClient(app)
    def url(ch,b):return f"/api/children/{ch}/reading-progress/{b}"
    assert client.put(url(child,book),json={"page":2}).status_code==200
    assert client.put(url(second,book),json={"page":1}).status_code==200
    assert client.put(url(foreign,book),json={"page":1}).status_code==404
    assert client.put(url(child,other_book),json={"page":1}).status_code==404
    assert client.put(url(child,book),json={"page":3}).status_code==422
    assert client.put(url(child,book),json={"page":True}).status_code==422
    rows=client.get("/api/children/reading-progress").json()
    assert rows["source"]=="parent_entered"
    assert {r["id"]:r["books"][0]["page"] for r in rows["children"]}=={child:2,second:1}
    # Fill one child's capacity with fictional books. A second child keeps
    # an independent allowance, and existing entries remain editable.
    extra=[str(uuid.uuid4()) for _ in range(100)]
    with connection() as c:
        for bid in extra:
            c.execute("INSERT INTO books VALUES(?,?,?)",(bid,owner,json.dumps({"pages":[{"text":"One"},{"text":"Two"}]})))
        for bid in extra[:-1]:
            c.execute("INSERT INTO child_reading_progress(owner_id,child_id,book_id,page,updated_at) VALUES(?,?,?,?,?)",(owner,child,bid,1,"2026"))
    assert client.put(url(child,extra[-1]),json={"page":1}).status_code==409
    assert client.put(url(child,book),json={"page":1}).status_code==200
    assert client.put(url(second,extra[-1]),json={"page":2}).status_code==200
    assert client.get("/api/children/reading-progress").status_code==200
    assert client.delete(url(child,extra[0])).status_code==204
    assert client.put(url(child,extra[-1]),json={"page":1}).status_code==200
    assert client.delete(url(second,extra[-1])).status_code==204
    with connection() as c:c.execute("DELETE FROM children WHERE id=?",(child,))
    assert all(r["id"]!=child for r in client.get("/api/children/reading-progress").json()["children"])
    assert client.delete(url(second,book)).status_code==204
    assert client.get("/api/children/reading-progress").json()["children"][0]["books"]==[]
