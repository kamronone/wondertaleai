import sqlite3
import pytest
from schema_integrity import begin_schema, ensure_reading_owner_integrity, SCHEMA_LOCK


def sql(c, query, args=()):
    return c.execute(query,args)


def database():
    c=sqlite3.connect(":memory:")
    c.execute("PRAGMA foreign_keys=ON")
    c.executescript("""
    CREATE TABLE parents(id TEXT PRIMARY KEY);
    CREATE TABLE books(id TEXT PRIMARY KEY,owner_id TEXT NOT NULL REFERENCES parents(id) ON DELETE CASCADE);
    CREATE TABLE book_favorites(owner_id TEXT REFERENCES parents(id) ON DELETE CASCADE,book_id TEXT REFERENCES books(id) ON DELETE CASCADE,PRIMARY KEY(owner_id,book_id));
    CREATE TABLE reading_progress(owner_id TEXT REFERENCES parents(id) ON DELETE CASCADE,book_id TEXT REFERENCES books(id) ON DELETE CASCADE,page INTEGER,PRIMARY KEY(owner_id,book_id));
    INSERT INTO parents VALUES('a'),('b'); INSERT INTO books VALUES('book','a');
    """)
    return c


def test_owner_constraints_and_cascades():
    c=database()
    with c:
        begin_schema(c,sql,False)
        ensure_reading_owner_integrity(c,sql,False)
        ensure_reading_owner_integrity(c,sql,False)
        c.execute("INSERT INTO book_favorites VALUES('a','book')")
        c.execute("INSERT INTO reading_progress VALUES('a','book',1)")
        with pytest.raises(sqlite3.IntegrityError):
            c.execute("INSERT INTO book_favorites VALUES('b','book')")
        with pytest.raises(sqlite3.IntegrityError):
            c.execute("UPDATE reading_progress SET owner_id='b'")
        with pytest.raises(sqlite3.IntegrityError):
            c.execute("UPDATE books SET owner_id='b'")
        c.execute("DELETE FROM books WHERE id='book'")
        assert c.execute("SELECT COUNT(*) FROM book_favorites").fetchone()[0]==0
        assert c.execute("SELECT COUNT(*) FROM reading_progress").fetchone()[0]==0
    c.close()


def test_legacy_mismatch_is_not_silently_removed():
    c=database()
    with c:
        c.execute("INSERT INTO book_favorites VALUES('b','book')")
    with pytest.raises(RuntimeError,match="manual reconciliation"):
        with c:
            begin_schema(c,sql,False)
            ensure_reading_owner_integrity(c,sql,False)
    assert c.execute("SELECT * FROM book_favorites").fetchall()==[('b','book')]
    c.close()


def test_bootstrap_is_transactional():
    c=sqlite3.connect(":memory:")
    with pytest.raises(RuntimeError):
        with c:
            begin_schema(c,sql,False)
            c.execute("CREATE TABLE partial(id TEXT)")
            raise RuntimeError("simulated migration failure")
    assert c.execute("SELECT name FROM sqlite_master WHERE name='partial'").fetchone() is None
    c.close()


def test_postgres_lock_contract():
    calls=[]
    begin_schema(object(),lambda c,q,args=():calls.append((q,args)),True)
    assert calls==[("SET LOCAL lock_timeout = '15s'",()),("SELECT pg_advisory_xact_lock(?)",(SCHEMA_LOCK,))]
