import sqlite3
import unittest
from wondercollection import collection

class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(":memory:")
        for statement in (
            "CREATE TABLE kingdom_best_scores(owner_id TEXT,score INTEGER)",
            "CREATE TABLE story_friend_attempts(participant_id TEXT)",
            "CREATE TABLE kingdom_items(owner_id TEXT,item_id TEXT)",
            "CREATE TABLE wondergift_cards(recipient_id TEXT,claimed_at INTEGER)",
            "CREATE TABLE wonderpet_actions(owner_id TEXT)"
        ):self.c.execute(statement)
    def tearDown(self):self.c.close()
    @staticmethod
    def sql(c,q,args=()):return c.execute(q,args)
    def test_empty_and_isolation(self):
        self.c.execute("INSERT INTO kingdom_best_scores VALUES('other',10)")
        self.c.execute("INSERT INTO wondergift_cards VALUES('other',1)")
        self.assertEqual(collection(self.c,self.sql,"parent")["unlocked"],0)
    def test_milestones(self):
        self.c.execute("INSERT INTO story_friend_attempts VALUES('parent')")
        self.assertEqual(collection(self.c,self.sql,"parent")["unlocked"],1)
        self.c.execute("INSERT INTO kingdom_best_scores VALUES('parent',5)")
        self.assertEqual(collection(self.c,self.sql,"parent")["unlocked"],2)
        self.c.execute("INSERT INTO kingdom_best_scores VALUES('parent',10)")
        self.c.execute("INSERT INTO kingdom_items VALUES('parent','dragon')")
        self.c.execute("INSERT INTO wondergift_cards VALUES('parent',1)")
        self.c.executemany("INSERT INTO wonderpet_actions VALUES(?)",[("parent",)]*15)
        result=collection(self.c,self.sql,"parent")
        self.assertEqual(result["unlocked"],6)
        self.assertEqual(result["total"],6)
        self.assertTrue(all(card["unlocked"] for card in result["cards"]))
    def test_progress_capped(self):
        self.c.executemany("INSERT INTO wonderpet_actions VALUES(?)",[("parent",)]*20)
        pet=collection(self.c,self.sql,"parent")["cards"][-1]
        self.assertEqual(pet["progress"],15)

if __name__=="__main__":unittest.main()
