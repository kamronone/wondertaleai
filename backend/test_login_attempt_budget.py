import sqlite3
from concurrent.futures import ThreadPoolExecutor
from login_attempt_budget import reserve_login_attempt, clear_confirmed_login


def sql(c, query, args=()):
    return c.execute(query,args)


def setup(path):
    with sqlite3.connect(path) as c:
        c.execute("CREATE TABLE login_attempts(email_key TEXT PRIMARY KEY,window_started INTEGER NOT NULL,failures INTEGER NOT NULL)")


def test_parallel_admission_never_exceeds_budget(tmp_path):
    path=tmp_path/'login.db'
    setup(path)
    def attempt(_):
        with sqlite3.connect(path,timeout=15) as c:
            return reserve_login_attempt(c,sql,'same-key',1000,900,5)
    with ThreadPoolExecutor(max_workers=12) as pool:
        results=list(pool.map(attempt,range(24)))
    assert sorted(ticket[1] for ticket in results if ticket)==[1,2,3,4,5]
    assert results.count(None)==19


def test_success_preserves_newer_attempts(tmp_path):
    path=tmp_path/'login.db'
    setup(path)
    with sqlite3.connect(path) as c:
        first=reserve_login_attempt(c,sql,'a',1000,900,5)
        second=reserve_login_attempt(c,sql,'a',1001,900,5)
        clear_confirmed_login(c,sql,'a',first)
        assert c.execute("SELECT failures FROM login_attempts WHERE email_key='a'").fetchone()==(2,)
        clear_confirmed_login(c,sql,'a',second)
        assert reserve_login_attempt(c,sql,'a',1002,900,5)==(1002,1)


def test_expiry_and_separate_keys(tmp_path):
    path=tmp_path/'login.db'
    setup(path)
    with sqlite3.connect(path) as c:
        for n in range(5):
            assert reserve_login_attempt(c,sql,'a',1000,900,5)==(1000,n+1)
        assert reserve_login_attempt(c,sql,'a',1899,900,5) is None
        assert reserve_login_attempt(c,sql,'a',999,900,5) is None
        assert reserve_login_attempt(c,sql,'b',1899,900,5)==(1899,1)
        assert reserve_login_attempt(c,sql,'a',1900,900,5)==(1900,1)
        assert reserve_login_attempt(c,sql,'a',1900,0,5)==(1900,1)
