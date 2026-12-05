import sqlite3
import unittest
from datetime import datetime, timezone
from fastapi import HTTPException
from wondertasks import SCHEMA,day_number,task,snapshot,submit
from story_friend_quest_catalog import CATALOG

class TasksTests(unittest.TestCase):
    def setUp(self):
        self.c=sqlite3.connect(":memory:")
        self.c.execute("PRAGMA foreign_keys=ON")
        self.c.execute("CREATE TABLE parents(id TEXT PRIMARY KEY)")
        self.c.executemany("INSERT INTO parents VALUES(?)",[("a",),("b",)])
        for q in SCHEMA:self.c.execute(q)
        self.day=739955
    def tearDown(self):self.c.close()
    @staticmethod
    def sql(c,q,args=()):return c.execute(q,args)
    def answers(self,day):
        catalog,indices,_=task(day,"uz")
        return [CATALOG[catalog]["rows"][i][3] for i in indices]
    def test_rotation_and_timezone(self):
        self.assertEqual(len({task(self.day+i,"ru")[0] for i in range(4)}),4)
        before=datetime(2026,12,5,18,59,tzinfo=timezone.utc).timestamp()
        self.assertEqual(day_number(before+60),day_number(before)+1)
        for lang in ("uz","ru","en"):
            self.assertTrue(all(set(q)=={"id","text","options"} for q in task(self.day,lang)[2]))
    def test_success_idempotency_and_badge(self):
        answers=self.answers(self.day)
        result=submit(self.c,self.sql,"a",self.day,"one",answers,"uz")
        self.assertEqual(result["score"],3)
        self.assertTrue(result["task"]["completed"])
        self.assertEqual(submit(self.c,self.sql,"a",self.day,"one",answers,"uz"),result)
        with self.assertRaises(HTTPException):submit(self.c,self.sql,"a",self.day,"two",answers,"uz")
        self.assertEqual(sum(x["earned"] for x in snapshot(self.c,self.sql,"a",self.day+10,"ru")["badges"]),1)
        self.assertEqual(sum(x["earned"] for x in snapshot(self.c,self.sql,"b",self.day,"ru")["badges"]),0)
    def test_retry_limit(self):
        wrong=[(a+1)%3 for a in self.answers(self.day)]
        for i in range(3):self.assertEqual(submit(self.c,self.sql,"a",self.day,str(i),wrong,"en")["score"],0)
        with self.assertRaises(HTTPException):submit(self.c,self.sql,"a",self.day,"four",self.answers(self.day),"en")
        self.assertEqual(snapshot(self.c,self.sql,"a",self.day+1,"en")["attempts_remaining"],3)
    def test_delete_cascade(self):
        submit(self.c,self.sql,"a",self.day,"one",self.answers(self.day),"uz")
        self.c.execute("DELETE FROM parents WHERE id='a'")
        for table in ("wondertask_attempts","wondertask_badges"):
            self.assertEqual(self.c.execute("SELECT count(*) FROM "+table).fetchone()[0],0)

if __name__=="__main__":unittest.main()
