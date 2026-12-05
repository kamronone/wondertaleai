import sqlite3
import unittest
from fastapi import HTTPException
from wondergift import SCHEMA,claim,gift_link

class GiftTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(":memory:")
        self.c.execute("PRAGMA foreign_keys=ON")
        self.c.execute("CREATE TABLE parents(id TEXT PRIMARY KEY)")
        self.c.executemany("INSERT INTO parents VALUES(?)",[("a",),("b",),("c",)])
        for q in SCHEMA:self.c.execute(q)
        self.code="a"*32
        self.c.execute("INSERT INTO wondergift_cards(code,owner_id,request_id,kind,created_at,expires_at) VALUES(?,?,?,?,?,?)",(self.code,"a","r","dragon",10,100))
    def tearDown(self):self.c.close()
    @staticmethod
    def sql(c,q,args=()):return c.execute(q,args)
    def test_claim_and_replay(self):
        with self.assertRaises(HTTPException):claim(self.c,self.sql,False,"a",self.code,20)
        result=claim(self.c,self.sql,False,"b",self.code,20)
        self.assertEqual(result,{"kind":"dragon","claimed":True})
        self.assertEqual(claim(self.c,self.sql,False,"b",self.code,200),result)
        with self.assertRaises(HTTPException):claim(self.c,self.sql,False,"c",self.code,20)
        self.c.execute("DELETE FROM parents WHERE id='b'")
        self.assertEqual(self.c.execute("SELECT count(*) FROM wondergift_cards").fetchone()[0],0)
    def test_expiry_and_revoke(self):
        with self.assertRaises(HTTPException):claim(self.c,self.sql,False,"b",self.code,100)
        self.c.execute("UPDATE wondergift_cards SET revoked=1")
        with self.assertRaises(HTTPException):claim(self.c,self.sql,False,"b",self.code,20)
    def test_link(self):
        self.assertEqual(gift_link("WonderTestBot",self.code),"https://t.me/WonderTestBot?startapp=g_"+self.code)
        with self.assertRaises(ValueError):gift_link("WonderTestBot","private/book")

if __name__=="__main__":unittest.main()
