import sqlite3
import unittest
from telegram_broadcasts import SCHEMA,audience_rows
from telegram_accounts import SCHEMA as AUTH_SCHEMA,credential_tag,identity_key

class BroadcastTests(unittest.TestCase):
    def test_separate_consent_and_valid_link(self):
        c=sqlite3.connect(":memory:")
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("CREATE TABLE parents(id TEXT PRIMARY KEY,password_hash TEXT)")
        c.execute("CREATE TABLE parent_email_status(owner_id TEXT,verified_at TEXT)")
        for q in (*AUTH_SCHEMA,*SCHEMA):c.execute(q)
        secret="secret-for-tests"
        for owner,chat,lang in [("a",11,"uz"),("b",12,"ru")]:
            c.execute("INSERT INTO parents VALUES(?,?)",(owner,"hash"))
            c.execute("INSERT INTO parent_email_status VALUES(?,'yes')",(owner,))
            tag=credential_tag(secret,owner,"hash")
            c.execute("INSERT INTO telegram_parent_links VALUES(?,?,?)",(owner,identity_key(secret,chat),tag))
            if owner=="a":c.execute("INSERT INTO telegram_news_prefs VALUES(?,?,?,?,?)",(owner,chat,lang,"consent",tag))
        def sql(conn,q,args=()):return conn.execute(q,args)
        self.assertEqual(audience_rows(c,sql,secret,"all"),[("a","consent")])
        self.assertEqual(audience_rows(c,sql,secret,"ru"),[])
        c.execute("UPDATE parents SET password_hash='changed' WHERE id='a'")
        self.assertEqual(audience_rows(c,sql,secret,"all"),[])
        c.close()
if __name__=="__main__":unittest.main()
