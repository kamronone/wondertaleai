import sqlite3
import pytest
from photo_retention import expire_owner_photo_data, purge_owner_photo_data


def sql(c, q, args=()):
    return c.execute(q, args)


def setup():
    c = sqlite3.connect(':memory:')
    c.execute('PRAGMA foreign_keys=ON')
    c.executescript('''
    CREATE TABLE photo_reference_temp(owner_id TEXT PRIMARY KEY,sha256 TEXT,expires_at INTEGER);
    CREATE TABLE photo_illustration_requests(id TEXT PRIMARY KEY,owner_id TEXT,reference_sha256 TEXT,status TEXT,expires_at INTEGER);
    CREATE TABLE photo_mock_assets(request_id TEXT PRIMARY KEY,owner_id TEXT,expires_at INTEGER);
    CREATE TABLE photo_character_sheets(source_request_id TEXT PRIMARY KEY,owner_id TEXT REFERENCES photo_reference_temp(owner_id) ON DELETE CASCADE,expires_at INTEGER);
    CREATE TABLE photo_character_pages(request_id TEXT PRIMARY KEY,sheet_request_id TEXT REFERENCES photo_character_sheets(source_request_id) ON DELETE CASCADE,owner_id TEXT,expires_at INTEGER);
    ''')
    for owner, expiry in [('a', 100), ('b', 100), ('c', 200)]:
        c.execute('INSERT INTO photo_reference_temp VALUES(?,?,?)',(owner,'digest',expiry))
        c.execute('INSERT INTO photo_illustration_requests VALUES(?,?,?,?,?)',(owner,owner,'digest','pending_review',200))
        c.execute('INSERT INTO photo_mock_assets VALUES(?,?,?)',(owner,owner,200))
        c.execute('INSERT INTO photo_character_sheets VALUES(?,?,?)',(owner,owner,200))
        c.execute('INSERT INTO photo_character_pages VALUES(?,?,?,?)',(owner,owner,owner,200))
    c.commit()
    return c


def test_expired_reference_cancels_requests_and_removes_assets():
    c=setup()
    with c:
        expire_owner_photo_data(c,sql,'a',100)
        assert c.execute("SELECT status FROM photo_illustration_requests WHERE id='a'").fetchone()==('cancelled',)
        for table in ('photo_reference_temp','photo_mock_assets','photo_character_sheets','photo_character_pages'):
            assert c.execute(f"SELECT owner_id FROM {table} ORDER BY owner_id").fetchall()==[('b',),('c',)]
    c.close()


def test_independent_asset_expiry_and_replaced_reference():
    c=setup()
    with c:
        c.execute("UPDATE photo_mock_assets SET expires_at=100 WHERE owner_id='c'")
        expire_owner_photo_data(c,sql,'c',100)
        assert c.execute("SELECT 1 FROM photo_character_sheets WHERE owner_id='c'").fetchone()
        assert not c.execute("SELECT 1 FROM photo_mock_assets WHERE owner_id='c'").fetchone()
        c.execute("UPDATE photo_reference_temp SET sha256='replacement' WHERE owner_id='c'")
        expire_owner_photo_data(c,sql,'c',101)
        assert c.execute("SELECT status FROM photo_illustration_requests WHERE id='c'").fetchone()==('cancelled',)
        assert not c.execute("SELECT 1 FROM photo_character_pages WHERE owner_id='c'").fetchone()
    c.close()


def test_valid_data_and_rollback():
    c=setup()
    with c:
        expire_owner_photo_data(c,sql,'c',100)
        assert c.execute("SELECT 1 FROM photo_mock_assets WHERE owner_id='c'").fetchone()
    with pytest.raises(RuntimeError):
        with c:
            expire_owner_photo_data(c,sql,'a',100)
            raise RuntimeError('abort')
    assert c.execute("SELECT 1 FROM photo_mock_assets WHERE owner_id='a'").fetchone()
    assert c.execute("SELECT status FROM photo_illustration_requests WHERE id='a'").fetchone()==('pending_review',)
    c.close()


def test_explicit_purge_removes_all_derivatives_only_for_owner():
    c=setup()
    with c:
        purge_owner_photo_data(c,sql,'a')
        purge_owner_photo_data(c,sql,'a')
    for table in ('photo_reference_temp','photo_mock_assets','photo_character_sheets','photo_character_pages'):
        assert c.execute(f"SELECT owner_id FROM {table} ORDER BY owner_id").fetchall()==[('b',),('c',)]
    assert c.execute("SELECT status FROM photo_illustration_requests WHERE id='a'").fetchone()==('cancelled',)
    c.close()
