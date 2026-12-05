import sqlite3
import pytest
from photo_retention_sweep import sweep


def setup(path):
    with sqlite3.connect(path) as c:
        c.executescript('''
        CREATE TABLE parents(id TEXT PRIMARY KEY);
        CREATE TABLE photo_reference_temp(owner_id TEXT PRIMARY KEY,sha256 TEXT,expires_at INTEGER);
        CREATE TABLE photo_illustration_requests(id TEXT PRIMARY KEY,owner_id TEXT,reference_sha256 TEXT,status TEXT,expires_at INTEGER);
        CREATE TABLE photo_mock_assets(request_id TEXT PRIMARY KEY,owner_id TEXT,expires_at INTEGER);
        CREATE TABLE photo_character_sheets(source_request_id TEXT PRIMARY KEY,owner_id TEXT REFERENCES photo_reference_temp(owner_id) ON DELETE CASCADE,expires_at INTEGER);
        CREATE TABLE photo_character_pages(request_id TEXT PRIMARY KEY,sheet_request_id TEXT REFERENCES photo_character_sheets(source_request_id) ON DELETE CASCADE,owner_id TEXT,expires_at INTEGER);
        ''')
        for owner,expiry in [('a',100),('b',100),('c',200)]:
            c.execute('INSERT INTO parents VALUES(?)',(owner,))
            c.execute('INSERT INTO photo_reference_temp VALUES(?,?,?)',(owner,'digest',expiry))
            c.execute('INSERT INTO photo_illustration_requests VALUES(?,?,?,?,?)',(owner,owner,'digest','pending_review',200))
            c.execute('INSERT INTO photo_mock_assets VALUES(?,?,?)',(owner,owner,200))
            c.execute('INSERT INTO photo_character_sheets VALUES(?,?,?)',(owner,owner,200))
            c.execute('INSERT INTO photo_character_pages VALUES(?,?,?,?)',(owner,owner,owner,200))


def test_dry_run_does_not_change_database(tmp_path):
    path=tmp_path/'synthetic.db'
    setup(path)
    before=path.read_bytes()
    assert sweep(path,limit=1,now=100)=={'scanned_accounts':1,'applied':False,'changed_rows':None,'next_after':'a'}
    assert path.read_bytes()==before


def test_paged_expiry_and_cascade(tmp_path):
    path=tmp_path/'synthetic.db'
    setup(path)
    a=sweep(path,apply=True,limit=1,now=100)
    assert a['changed_rows']==5 and a['next_after']=='a'
    b=sweep(path,apply=True,limit=1,after=a['next_after'],now=100)
    assert b['changed_rows']==5 and b['next_after']=='b'
    c=sweep(path,apply=True,limit=1,after=b['next_after'],now=100)
    assert c['changed_rows']==0 and c['next_after'] is None
    with sqlite3.connect(path) as db:
        assert db.execute('SELECT owner_id FROM photo_character_pages').fetchall()==[('c',)]
        assert db.execute('SELECT id,status FROM photo_illustration_requests ORDER BY id').fetchall()==[('a','cancelled'),('b','cancelled'),('c','pending_review')]
    assert sweep(path,apply=True,now=100)['changed_rows']==0


def test_invalid_batch_or_missing_file_does_not_create_database(tmp_path):
    path=tmp_path/'missing.db'
    with pytest.raises(FileNotFoundError):
        sweep(path,apply=True)
    assert not path.exists()
    with pytest.raises(ValueError):
        sweep(path,limit=101)
