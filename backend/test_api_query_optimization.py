import sqlite3
import pytest
from api_query_optimization import ensure_query_indexes, active_session_owner


def sql(c, query, args=()):
    return c.execute(query, args)


@pytest.fixture
def db():
    c = sqlite3.connect(':memory:')
    c.executescript('''
    CREATE TABLE sessions(id TEXT PRIMARY KEY, owner_id TEXT, revoked INTEGER, expires_at INTEGER);
    CREATE TABLE parent_email_status(owner_id TEXT PRIMARY KEY, verified_at TEXT);
    CREATE TABLE books(id TEXT PRIMARY KEY, owner_id TEXT, created_at TEXT);
    CREATE TABLE ai_jobs(id TEXT PRIMARY KEY, owner_id TEXT, created_at TEXT);
    CREATE TABLE book_favorites(owner_id TEXT, book_id TEXT, created_at TEXT, PRIMARY KEY(owner_id,book_id));
    CREATE TABLE reading_progress(owner_id TEXT, book_id TEXT, updated_at TEXT, PRIMARY KEY(owner_id,book_id));
    INSERT INTO sessions VALUES ('live','a',0,200),('revoked','a',1,200),('expired','a',0,100),('other','b',0,200);
    INSERT INTO parent_email_status VALUES ('a','verified');
    ''')
    try:
        yield c
    finally:
        c.close()


def test_session_verification_one_query(db):
    calls = []
    def counted(c, query, args=()):
        calls.append(query)
        return sql(c, query, args)
    assert active_session_owner(db, counted, 'a', 'live', 100, True) == 'a'
    assert len(calls) == 1


@pytest.mark.parametrize('sid,owner', [('revoked','a'),('expired','a'),('live','b'),('missing','a')])
def test_session_denial(db, sid, owner):
    assert active_session_owner(db, sql, owner, sid, 100, True) is None
    assert active_session_owner(db, sql, owner, sid, 100, False) is None


def test_optional_email_verification(db):
    assert active_session_owner(db, sql, 'b', 'other', 100, False) == 'b'
    assert active_session_owner(db, sql, 'b', 'other', 100, True) is None
    for value in (None, ''):
        db.execute('UPDATE parent_email_status SET verified_at=? WHERE owner_id=?', (value,'a'))
        assert active_session_owner(db, sql, 'a', 'live', 100, True) is None


@pytest.mark.parametrize('query,index', [
    ('SELECT id FROM books WHERE owner_id=? ORDER BY created_at DESC LIMIT 100','wondertale_books_owner_created_idx'),
    ('SELECT id FROM ai_jobs WHERE owner_id=? ORDER BY created_at DESC,id DESC LIMIT 20','wt_ai_jobs_owner_created_idx'),
    ('SELECT book_id FROM book_favorites WHERE owner_id=? ORDER BY created_at DESC','wt_favorites_owner_created_idx'),
    ('SELECT book_id FROM reading_progress WHERE owner_id=? ORDER BY updated_at DESC','wt_progress_owner_updated_idx'),
])
def test_index_plan_and_idempotence(db, query, index):
    before = db.execute(query, ('a',)).fetchall()
    ensure_query_indexes(db, sql)
    ensure_query_indexes(db, sql)
    plan = ' '.join(row[3] for row in db.execute('EXPLAIN QUERY PLAN '+query, ('a',)))
    assert index in plan
    assert 'TEMP B-TREE' not in plan
    assert db.execute(query, ('a',)).fetchall() == before
