import sqlite3
import pytest
from auth_transactions import lock_parent, lock_current_credentials, invalidate_credentials


def sql(c, query, args=()):
    return c.execute(query, args)


def database(path):
    with sqlite3.connect(path) as c:
        c.executescript("""
        CREATE TABLE parents(id TEXT PRIMARY KEY,password_hash TEXT);
        CREATE TABLE sessions(id TEXT PRIMARY KEY,owner_id TEXT,revoked INTEGER);
        CREATE TABLE email_action_tokens(owner_id TEXT,purpose TEXT);
        INSERT INTO parents VALUES('a','old'),('b','other');
        INSERT INTO sessions VALUES('s1','a',0),('s2','b',0);
        INSERT INTO email_action_tokens VALUES('a','recover'),('a','verify'),('b','recover');
        """)


def test_stale_login_denied_after_password_reset(tmp_path):
    path=tmp_path/'auth.db'
    database(path)
    with sqlite3.connect(path) as login:
        checked=login.execute("SELECT password_hash FROM parents WHERE id='a'").fetchone()[0]
        with sqlite3.connect(path) as reset:
            assert lock_parent(reset,sql,False,'a')==('old',)
            invalidate_credentials(reset,sql,'a','new')
        assert not lock_current_credentials(login,sql,False,'a',checked)
    with sqlite3.connect(path) as c:
        assert c.execute('SELECT id,revoked FROM sessions ORDER BY id').fetchall()==[('s1',1),('s2',0)]
        assert c.execute('SELECT owner_id,purpose FROM email_action_tokens ORDER BY owner_id').fetchall()==[('a','verify'),('b','recover')]


def test_login_before_reset_is_revoked(tmp_path):
    path=tmp_path/'auth.db'
    database(path)
    with sqlite3.connect(path) as c:
        assert lock_current_credentials(c,sql,False,'a','old')
        c.execute("INSERT INTO sessions VALUES('fresh','a',0)")
    with sqlite3.connect(path) as c:
        lock_parent(c,sql,False,'a')
        invalidate_credentials(c,sql,'a','new')
    with sqlite3.connect(path) as c:
        assert c.execute("SELECT revoked FROM sessions WHERE id='fresh'").fetchone()==(1,)


def test_rollback_preserves_credentials_and_sessions(tmp_path):
    path=tmp_path/'auth.db'
    database(path)
    with pytest.raises(RuntimeError):
        with sqlite3.connect(path) as c:
            lock_parent(c,sql,False,'a')
            invalidate_credentials(c,sql,'a','new')
            raise RuntimeError('abort')
    with sqlite3.connect(path) as c:
        assert c.execute("SELECT password_hash FROM parents WHERE id='a'").fetchone()==('old',)
        assert c.execute("SELECT revoked FROM sessions WHERE id='s1'").fetchone()==(0,)
        assert c.execute("SELECT COUNT(*) FROM email_action_tokens").fetchone()==(3,)


def test_postgres_lock_contract():
    calls=[]
    class Cursor:
        def fetchone(self):
            return ('hash',)
    def fake_sql(c,q,args):
        calls.append((q,args))
        return Cursor()
    assert lock_current_credentials(object(),fake_sql,True,'a','hash')
    assert calls==[("SELECT password_hash FROM parents WHERE id=? FOR UPDATE",('a',))]
