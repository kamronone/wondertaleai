import sqlite3
from datetime import datetime, timezone
from ai_job_recovery import JOB_SELECT, job_status, reconcile_committed_jobs

NOW = '2026-01-01T00:10:00+00:00'
OLD = '2026-01-01T00:00:00+00:00'


def sql(c, query, args=()):
    return c.execute(query, args)


def database():
    c = sqlite3.connect(':memory:')
    c.executescript('''CREATE TABLE books(id TEXT PRIMARY KEY,owner_id TEXT);
    CREATE TABLE ai_idempotency(owner_id TEXT,request_key TEXT,payload_digest TEXT,state TEXT,book_id TEXT,PRIMARY KEY(owner_id,request_key));
    CREATE TABLE ai_jobs(id TEXT PRIMARY KEY,owner_id TEXT,request_key TEXT,payload_digest TEXT,status TEXT,created_at TEXT,started_at TEXT,book_id TEXT,payload TEXT,completed_at TEXT);
    INSERT INTO books VALUES('book','a'),('foreign','b');''')
    return c


def add(c, name, state='processing', ledger='completed', book='book', digest='digest', owner='a', started=OLD):
    c.execute('INSERT INTO ai_jobs VALUES(?,?,?,?,?,?,?,?,?,NULL)',(name,owner,name,'digest',state,OLD,started,None,'old payload'))
    c.execute('INSERT INTO ai_idempotency VALUES(?,?,?,?,?)',(owner,name,digest,ledger,book))


def status(c, name):
    return job_status(c.execute(JOB_SELECT+' WHERE j.id=?',(name,)).fetchone(),datetime.fromisoformat(NOW))


def test_saved_book_recovers_without_provider():
    with database() as c:
        add(c,'job')
        assert status(c,'job')=={'id':'job','status':'completed','book_id':'book'}
        assert reconcile_committed_jobs(c,sql,'a',NOW)==1
        assert c.execute('SELECT status,payload,book_id FROM ai_jobs').fetchone()==('completed','','book')
        assert reconcile_committed_jobs(c,sql,'a',NOW)==0


def test_tombstone_and_foreign_book_never_leak():
    with database() as c:
        add(c,'deleted',book=None)
        add(c,'foreign',book='foreign')
        for name in ('deleted','foreign'):
            assert status(c,name)['status']=='unavailable'
            assert status(c,name)['book_id'] is None
        assert reconcile_committed_jobs(c,sql,'a',NOW)==2
        assert c.execute('SELECT COUNT(*) FROM ai_jobs WHERE book_id IS NOT NULL').fetchone()[0]==0


def test_unconfirmed_and_other_owner_not_changed():
    with database() as c:
        add(c,'unknown',ledger='pending')
        add(c,'mismatch',digest='other')
        add(c,'other',owner='b',book='foreign')
        add(c,'queued',state='queued')
        assert reconcile_committed_jobs(c,sql,'a',NOW)==0
        assert status(c,'unknown')['status']=='needs_review'
        assert status(c,'mismatch')['status']=='needs_review'
        assert status(c,'queued')['status']=='queued'
        assert c.execute('SELECT status FROM ai_jobs WHERE id=\'other\'').fetchone()[0]=='processing'


def test_invalid_and_missing_timestamps():
    with database() as c:
        add(c,'bad',ledger='pending',started='2026-01-01T00:00:00')
        add(c,'missing',ledger='pending',started=None)
        add(c,'recent',ledger='pending',started=NOW)
        assert status(c,'bad')['status']=='needs_review'
        assert status(c,'missing')['status']=='needs_review'
        assert status(c,'recent')['status']=='processing'
