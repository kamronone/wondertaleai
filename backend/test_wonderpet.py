import sqlite3
import unittest
from fastapi import HTTPException
from wonderpet import SCHEMA,interact,equip,state,require_dragon

class WonderPetTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(":memory:")
        self.c.execute("PRAGMA foreign_keys=ON")
        self.c.execute("CREATE TABLE parents(id TEXT PRIMARY KEY)")
        self.c.execute("CREATE TABLE parent_email_status(owner_id TEXT PRIMARY KEY,verified_at TEXT)")
        self.c.execute("CREATE TABLE kingdom_items(owner_id TEXT,item_id TEXT)")
        self.c.executemany("INSERT INTO parents VALUES(?)",[("a",),("b",)])
        self.c.execute("INSERT INTO parent_email_status VALUES('a','verified')")
        self.c.execute("INSERT INTO kingdom_items VALUES('a','dragon')")
        for q in SCHEMA:self.c.execute(q)
    def tearDown(self):self.c.close()
    @staticmethod
    def sql(c,q,args=()):return c.execute(q,args)
    def test_gate(self):
        require_dragon(self.c,self.sql,"a")
        with self.assertRaises(HTTPException):require_dragon(self.c,self.sql,"b")
    def test_replay_and_cap(self):
        self.assertEqual(interact(self.c,self.sql,"a","feed","1")["xp"],1)
        self.assertEqual(interact(self.c,self.sql,"a","feed","1")["xp"],1)
        with self.assertRaises(HTTPException):interact(self.c,self.sql,"a","pet","1")
        for kind in ("feed","pet","play"):
            for i in range(10):interact(self.c,self.sql,"a",kind,kind+str(i))
        snapshot=state(self.c,self.sql,"a")
        self.assertEqual(snapshot["xp"],15)
        self.assertEqual(snapshot["level"],4)
        self.assertEqual(state(self.c,self.sql,"b")["xp"],0)
    def test_cosmetics(self):
        with self.assertRaises(HTTPException):equip(self.c,self.sql,"a","crown")
        for i in range(5):interact(self.c,self.sql,"a","pet",str(i))
        self.assertEqual(equip(self.c,self.sql,"a","scarf")["accessory"],"scarf")
        self.assertEqual(equip(self.c,self.sql,"a","none")["accessory"],"none")
        self.c.execute("DELETE FROM parents WHERE id='a'")
        self.assertEqual(self.c.execute("SELECT count(*) FROM wonderpet_actions").fetchone()[0],0)
        self.assertEqual(self.c.execute("SELECT count(*) FROM wonderpet_style").fetchone()[0],0)

if __name__=="__main__":unittest.main()
