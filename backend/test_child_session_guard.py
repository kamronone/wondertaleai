import sqlite3
import pytest
from auth_transactions import lock_active_parent_session


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    c.executescript("""
        CREATE TABLE parents(id TEXT PRIMARY KEY,password_hash TEXT);
        CREATE TABLE sessions(id TEXT PRIMARY KEY,owner_id TEXT,revoked INTEGER,expires_at INTEGER);
        INSERT INTO parents VALUES ('alice','hash'),('bob','hash');
        INSERT INTO sessions VALUES ('valid','alice',0,200),('revoked','alice',1,200),
          ('expired','alice',0,100),('foreign','bob',0,200);
    """)
    try:
        yield c
    finally:
        c.close()


@pytest.mark.parametrize("owner,sid,expected",[
    ("alice","valid",True),("alice","revoked",False),("alice","expired",False),
    ("alice","foreign",False),("alice","missing",False),("missing","valid",False),
])
def test_transaction_session_guard(conn,owner,sid,expected):
    assert lock_active_parent_session(conn,lambda c,q,p:c.execute(q,p),False,owner,sid,100) is expected
    assert conn.in_transaction
    conn.rollback()


def test_postgres_lock_order():
    calls=[]
    class Cursor:
        def fetchone(self):
            return ("row",)
    def sql(c,q,p):
        calls.append((q,p))
        return Cursor()
    assert lock_active_parent_session(object(),sql,True,"alice","valid",100)
    assert calls[0][0].endswith("FOR UPDATE")
    assert "FROM parents" in calls[0][0]
    assert "FROM sessions" in calls[1][0]
    assert calls[1][0].endswith("FOR UPDATE")
    assert calls[1][1]==("valid","alice",100)
