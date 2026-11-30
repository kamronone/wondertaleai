from contextlib import contextmanager
import pytest
from photo_retention_pg import sweep

DB = 'wondertale_retention_test_synthetic'


class Cursor:
    def __init__(self, rows=()):
        self.rows = list(rows)
    def fetchone(self):
        return self.rows[0] if self.rows else None
    def fetchall(self):
        return self.rows


class FakePG:
    autocommit = True
    def __init__(self, identity=(DB, '127.0.0.1')):
        self.calls = []
        self.identity = identity
        self.transactions = 0
        self.active = False
    @contextmanager
    def transaction(self):
        assert not self.active
        self.active = True
        self.transactions += 1
        try:
            yield
        finally:
            self.active = False
    def execute(self, query, args=()):
        assert self.active
        self.calls.append((query,args))
        if query.startswith('SELECT current_database'):
            return Cursor([self.identity])
        if query.startswith('SELECT id FROM parents WHERE id>'):
            return Cursor([('a',),('b',)])
        if query.endswith('FOR UPDATE'):
            return Cursor([(args[0],)])
        return Cursor()


def test_dry_run_read_only_and_bounded():
    c = FakePG()
    assert sweep(c, DB, limit=1, now=100) == {'scanned_accounts':1,'applied':False,'processed_accounts':0,'next_after':'a'}
    assert c.transactions == 1
    assert c.calls[0][0] == 'SET TRANSACTION READ ONLY'
    assert not any(q.startswith(('DELETE','UPDATE')) for q,_ in c.calls)


def test_apply_locks_owner_and_only_scopes_cleanup_to_batch():
    c = FakePG()
    result = sweep(c, DB, apply=True, limit=1, now=100)
    assert result['processed_accounts'] == 1 and c.transactions == 2
    lock = next(i for i,(q,_) in enumerate(c.calls) if q.endswith('FOR UPDATE'))
    changes = [(i,q,a) for i,(q,a) in enumerate(c.calls) if q.startswith(('DELETE','UPDATE'))]
    assert len(changes) == 5
    assert all(i>lock and args[0]=='a' and '?' not in q for i,q,args in changes)


def test_rejects_wrong_database_and_remote_server():
    for identity in [('other','127.0.0.1'),(DB,'10.0.0.1')]:
        c = FakePG(identity)
        with pytest.raises(ValueError):
            sweep(c, DB, apply=True)
        assert not any(q.startswith(('DELETE','UPDATE')) for q,_ in c.calls)
    c = FakePG()
    with pytest.raises(ValueError):
        sweep(c, 'production', apply=True)
    assert c.calls == []
    with pytest.raises(ValueError):
        sweep(c, DB, limit=101)
