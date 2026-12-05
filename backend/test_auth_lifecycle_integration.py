"""SQLite integration of the real login, credential and session helpers."""
import sqlite3
from contextlib import closing

from api_query_optimization import active_session_owner
from auth_transactions import lock_current_credentials, invalidate_credentials
from login_attempt_budget import reserve_login_attempt, clear_confirmed_login


def sql(c, query, args=()):
    return c.execute(query, args)


def database(path):
    with closing(sqlite3.connect(path)) as c, c:
        c.executescript('''
        CREATE TABLE parents(id TEXT PRIMARY KEY,password_hash TEXT NOT NULL);
        CREATE TABLE sessions(id TEXT PRIMARY KEY,owner_id TEXT,revoked INTEGER,expires_at INTEGER);
        CREATE TABLE parent_email_status(owner_id TEXT PRIMARY KEY,verified_at TEXT);
        CREATE TABLE email_action_tokens(token_digest TEXT PRIMARY KEY,owner_id TEXT,purpose TEXT);
        CREATE TABLE login_attempts(email_key TEXT PRIMARY KEY,window_started INTEGER,failures INTEGER);
        INSERT INTO parents VALUES('a','old'),('b','other');
        INSERT INTO parent_email_status VALUES('a','verified'),('b','verified');
        INSERT INTO sessions VALUES('a-old','a',0,5000),('b-old','b',0,5000);
        INSERT INTO email_action_tokens VALUES('recover-a','a','recover'),('verify-a','a','verify'),('recover-b','b','recover');
        ''')


def test_password_rotation_and_login_admission(tmp_path):
    path = tmp_path / 'auth.db'
    database(path)
    with closing(sqlite3.connect(path)) as c, c:
        assert active_session_owner(c, sql, 'a', 'a-old', 1000, True) == 'a'
        ticket = reserve_login_attempt(c, sql, 'a-key', 1000, 900, 5)
        c.commit()
        assert ticket == (1000, 1)
    with closing(sqlite3.connect(path)) as c, c:
        assert lock_current_credentials(c, sql, False, 'a', 'old')
        invalidate_credentials(c, sql, 'a', 'new')
        c.execute("INSERT INTO sessions VALUES('a-new','a',0,5000)")
        clear_confirmed_login(c, sql, 'a-key', ticket)
    with closing(sqlite3.connect(path)) as c, c:
        assert active_session_owner(c, sql, 'a', 'a-old', 1001, True) is None
        assert active_session_owner(c, sql, 'a', 'a-new', 1001, True) == 'a'
        assert active_session_owner(c, sql, 'b', 'b-old', 1001, True) == 'b'
        assert active_session_owner(c, sql, 'b', 'a-new', 1001, True) is None
        assert c.execute('SELECT token_digest FROM email_action_tokens ORDER BY token_digest').fetchall() == [('recover-b',), ('verify-a',)]
        assert not lock_current_credentials(c, sql, False, 'a', 'old')
        assert lock_current_credentials_after_commit(c)


def lock_current_credentials_after_commit(c):
    c.commit()
    return lock_current_credentials(c, sql, False, 'a', 'new')


def test_failed_rotation_rolls_back_all_credentials(tmp_path):
    path = tmp_path / 'auth.db'
    database(path)
    with closing(sqlite3.connect(path)) as c:
        assert lock_current_credentials(c, sql, False, 'a', 'old')
        invalidate_credentials(c, sql, 'a', 'new')
        c.rollback()
    with closing(sqlite3.connect(path)) as c, c:
        assert active_session_owner(c, sql, 'a', 'a-old', 1000, True) == 'a'
        assert c.execute("SELECT token_digest FROM email_action_tokens WHERE token_digest='recover-a'").fetchone() == ('recover-a',)
        assert lock_current_credentials(c, sql, False, 'a', 'old')
