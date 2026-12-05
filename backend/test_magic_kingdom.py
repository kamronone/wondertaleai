import sqlite3
import unittest
from fastapi import HTTPException
from magic_kingdom import SCHEMA,credit_best_score,state,unlock

class KingdomTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(":memory:")
        self.c.execute("PRAGMA foreign_keys=ON")
        self.c.execute("CREATE TABLE parents(id TEXT PRIMARY KEY)")
        self.c.executemany("INSERT INTO parents VALUES(?)",[("a",),("b",)])
        for q in SCHEMA:self.c.execute(q)
    def tearDown(self):self.c.close()
    @staticmethod
    def sql(c,q,args=()):return c.execute(q,args)
    def test_best_score_only(self):
        for score,delta in [(3,3),(3,0),(2,0),(8,5),(10,2),(10,0)]:
            self.assertEqual(credit_best_score(self.c,self.sql,"a","three-pigs-v1",score),delta)
        self.assertEqual(state(self.c,self.sql,"a")["balance"],10)
        self.assertEqual(state(self.c,self.sql,"b")["balance"],0)
        with self.assertRaises(ValueError):credit_best_score(self.c,self.sql,"a","invalid",10)
    def test_unlock(self):
        credit_best_score(self.c,self.sql,"a","three-pigs-v1",10)
        for item,remaining in [("garden",8),("garden",8),("fountain",5),("dragon",0)]:
            self.assertEqual(unlock(self.c,self.sql,"a",item)["balance"],remaining)
        self.assertTrue(all(x["unlocked"] for x in state(self.c,self.sql,"a")["items"]))
        with self.assertRaises(HTTPException) as e:unlock(self.c,self.sql,"b","dragon")
        self.assertEqual(e.exception.status_code,409)
        self.c.execute("DELETE FROM parents WHERE id='a'")
        for table in ("kingdom_wallets","kingdom_best_scores","kingdom_items"):
            self.assertEqual(self.c.execute("SELECT count(*) FROM "+table).fetchone()[0],0)
if __name__=="__main__":unittest.main()
