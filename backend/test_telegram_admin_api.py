import unittest
from telegram_admin_api import METRICS,read_metrics

class FakeConnection:
    def __init__(self):self.queries=[]
    def execute(self,query):
        self.queries.append(query)
        return self
    def fetchone(self):return (3,)

class TelegramAdminTests(unittest.TestCase):
    def test_disabled_groups_never_query_missing_tables(self):
        conn=FakeConnection()
        result=read_metrics(conn,{})
        self.assertEqual(conn.queries,[])
        self.assertTrue(all(not g["enabled"] and g["counts"] is None for g in result.values()))
    def test_only_enabled_metrics(self):
        conn=FakeConnection()
        result=read_metrics(conn,{"ENABLE_STORY_QUESTS":"true"})
        self.assertEqual(result["quests"]["counts"],dict(created=3,active=3,attempts=3,perfect=3))
        self.assertEqual(len(conn.queries),4)
        self.assertIsNone(result["accounts"]["counts"])
    def test_no_row_level_identifiers(self):
        conn=FakeConnection()
        result=read_metrics(conn,{flag:"true" for flag,_ in METRICS.values()})
        self.assertTrue(all(isinstance(n,int) for group in result.values() for n in group["counts"].values()))
        self.assertTrue(all(q.startswith("SELECT COUNT") for q in conn.queries))
if __name__=="__main__":unittest.main()
