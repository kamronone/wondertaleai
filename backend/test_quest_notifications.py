import sqlite3
import unittest
from quest_notifications import SCHEMA,enqueue_result,claim_one,format_message,delivery
from telegram_accounts import SCHEMA as AUTH_SCHEMA,identity_key,credential_tag
from story_friend_quests import SCHEMA as QUEST_SCHEMA

class NotificationsTest(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(":memory:")
        self.c.execute("PRAGMA foreign_keys=ON")
        self.c.execute("CREATE TABLE parents(id TEXT PRIMARY KEY,password_hash TEXT DEFAULT 'test-hash')")
        self.c.execute("CREATE TABLE parent_email_status(owner_id TEXT PRIMARY KEY,verified_at TEXT)")
        for q in (*AUTH_SCHEMA,*QUEST_SCHEMA,*SCHEMA):self.c.execute(q)
        self.c.executemany("INSERT INTO parents(id) VALUES(?)",[("a",),("b",)])
        self.c.execute("INSERT INTO telegram_parent_links VALUES('a','hash','tag')")
        self.c.execute("INSERT INTO story_friend_quests VALUES('q','a','three-pigs-v1',1,999999,0)")
        self.c.execute("INSERT INTO story_friend_attempts VALUES('q','b','attempt',8,'[]',0,1)")
        self.c.commit()

    def tearDown(self):self.c.close()

    def sql(self,c,q,args=()):return c.execute(q,args)

    def test_consent_and_dedup(self):
        args=(self.c,self.sql,"a","q","b","attempt",8,100)
        self.assertFalse(enqueue_result(*args))
        self.c.execute("INSERT INTO quest_notification_prefs VALUES('a',42,'uz','consent','tag')")
        self.assertTrue(enqueue_result(*args))
        self.assertFalse(enqueue_result(*args))
        self.c.commit()
        self.assertIsNotNone(claim_one(self.c,self.sql,False,100))
        self.c.commit()
        self.assertIsNone(claim_one(self.c,self.sql,False,100))
        self.c.commit()
        self.c.execute("DELETE FROM telegram_parent_links WHERE owner_id='a'")
        self.assertEqual(self.c.execute("SELECT count(*) FROM quest_notification_outbox").fetchone()[0],0)

    def test_delivery_rechecks_chat_and_owner(self):
        secret="test-secret"
        tag=credential_tag(secret,"a","test-hash")
        self.c.execute("UPDATE telegram_parent_links SET telegram_key=?,credential_tag=? WHERE owner_id='a'",(identity_key(secret,42),tag))
        self.c.execute("INSERT INTO parent_email_status VALUES('a','verified')")
        self.c.execute("INSERT INTO quest_notification_prefs VALUES('a',42,'uz','consent',?)",(tag,))
        self.assertTrue(enqueue_result(self.c,self.sql,"a","q","b","attempt",8,100))
        self.c.commit()
        event=claim_one(self.c,self.sql,False,100)
        self.c.commit()
        self.assertEqual(delivery(self.c,self.sql,secret,event,100)["chat_id"],42)
        self.c.execute("UPDATE quest_notification_prefs SET chat_id=43 WHERE owner_id='a'")
        self.assertIsNone(delivery(self.c,self.sql,secret,event,100))
        self.c.execute("UPDATE quest_notification_prefs SET chat_id=42 WHERE owner_id='a'")
        self.c.execute("UPDATE story_friend_quests SET owner_id='b' WHERE code='q'")
        self.assertIsNone(delivery(self.c,self.sql,secret,event,100))

    def test_message(self):
        for lang in ("ru","uz","en"):self.assertIn("8/10",format_message(8,lang))
        with self.assertRaises(ValueError):format_message(11,"ru")

if __name__=="__main__":unittest.main()
