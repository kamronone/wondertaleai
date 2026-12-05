import unittest
import sqlite3
from story_friend_quest_catalog import CATALOG, QUESTIONS, public_questions, score_answers
from story_friend_quests import SCHEMA

class QuestTests(unittest.TestCase):
    def test_catalog(self):
        keys = [row[3] for row in QUESTIONS]
        self.assertEqual(len(keys), 10)
        self.assertEqual(score_answers(keys), 10)
        self.assertEqual(score_answers([(a+1)%3 for a in keys]), 0)
        for lang in ("uz","ru","en"):
            q = public_questions(lang)
            self.assertEqual(len(q), 10)
            self.assertTrue(all(set(item)=={"id","text","options"} and len(item["options"])==3 for item in q))

    def test_versioned_catalogs(self):
        self.assertEqual(len(CATALOG),4)
        for catalog_id, item in CATALOG.items():
            answers=[row[3] for row in item["rows"]]
            self.assertEqual(len(answers),10)
            self.assertEqual(score_answers(answers,catalog_id),10)
            for lang in ("uz","ru","en"):
                questions=public_questions(lang,catalog_id)
                self.assertEqual(len(questions),10)
                self.assertTrue(all(len(q["options"])==3 and "answer" not in q for q in questions))

    def test_invalid_answers(self):
        for values in ([0]*9, [3]*10, [True]*10, ["0"]*10, [0]*11):
            with self.assertRaises(ValueError):
                score_answers(values)

    def test_schema_isolation_and_cascade(self):
        c = sqlite3.connect(":memory:")
        try:
            c.execute("PRAGMA foreign_keys=ON")
            c.execute("CREATE TABLE parents(id TEXT PRIMARY KEY)")
            for sql in SCHEMA:
                c.execute(sql)
            c.executemany("INSERT INTO parents VALUES(?)", [("owner",),("friend",)])
            c.execute("INSERT INTO story_friend_quests VALUES('quest','owner','three-pigs-v1',1,2,0)")
            c.execute("INSERT INTO story_friend_attempts VALUES('quest','friend','attempt',10,'[]',0,1)")
            with self.assertRaises(sqlite3.IntegrityError):
                c.execute("INSERT INTO story_friend_attempts VALUES('quest','friend','attempt',10,'[]',0,1)")
            c.execute("DELETE FROM parents WHERE id='friend'")
            self.assertEqual(c.execute("SELECT count(*) FROM story_friend_attempts").fetchone()[0],0)
            c.execute("DELETE FROM parents WHERE id='owner'")
            self.assertEqual(c.execute("SELECT count(*) FROM story_friend_quests").fetchone()[0],0)
        finally:
            c.close()

if __name__ == "__main__":
    unittest.main()
