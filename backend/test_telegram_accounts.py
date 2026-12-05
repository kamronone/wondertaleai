import sqlite3
import unittest
from types import SimpleNamespace
from fastapi import HTTPException
from telegram_accounts import SCHEMA, consume_assertion, credential_tag, identity_key, verified

class TelegramStorageTest(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.execute("PRAGMA foreign_keys=ON")
        self.c.execute("CREATE TABLE parents(id TEXT PRIMARY KEY)")
        self.c.execute("CREATE TABLE parent_email_status(owner_id TEXT PRIMARY KEY, verified_at TEXT)")
        for statement in SCHEMA:
            self.c.execute(statement)
        self.c.executemany("INSERT INTO parents VALUES(?)", [("a",), ("b",)])
        self.c.commit()

    def tearDown(self):
        self.c.close()

    @staticmethod
    def sql(c, query, args=()):
        return c.execute(query, args)

    def test_unique_identity_and_cascade(self):
        key = identity_key("secret", 12345)
        self.assertNotIn("12345", key)
        self.c.execute("INSERT INTO telegram_parent_links VALUES(?,?,?)", ("a", key, "tag"))
        with self.assertRaises(sqlite3.IntegrityError):
            self.c.execute("INSERT INTO telegram_parent_links VALUES(?,?,?)", ("b", key, "tag"))
        self.c.execute("DELETE FROM parents WHERE id='a'")
        self.assertEqual(self.c.execute("SELECT count(*) FROM telegram_parent_links").fetchone()[0], 0)

    def test_replay_and_expiry(self):
        proof = SimpleNamespace(assertion_hash="a"*64, auth_date=1000)
        consume_assertion(self.c, self.sql, "secret", proof, 1000)
        self.c.commit()
        with self.assertRaises(HTTPException) as e:
            consume_assertion(self.c, self.sql, "secret", proof, 1300)
        self.assertEqual(e.exception.status_code, 401)
        self.c.rollback()
        fresh = SimpleNamespace(assertion_hash="b"*64, auth_date=1331)
        consume_assertion(self.c, self.sql, "secret", fresh, 1331)
        self.assertEqual(self.c.execute("SELECT count(*) FROM telegram_assertions").fetchone()[0], 1)

    def test_credential_binding(self):
        a = credential_tag("secret", "a", "old")
        self.assertNotEqual(a, credential_tag("secret", "a", "new"))
        self.assertNotEqual(a, credential_tag("secret", "b", "old"))

    def test_verified_required(self):
        self.assertFalse(verified(self.c, self.sql, "a"))
        self.c.execute("INSERT INTO parent_email_status VALUES('a',NULL)")
        self.assertFalse(verified(self.c, self.sql, "a"))
        self.c.execute("UPDATE parent_email_status SET verified_at='now'")
        self.assertTrue(verified(self.c, self.sql, "a"))

if __name__ == "__main__":
    unittest.main()
