import sqlite3
import unittest
from unittest.mock import patch
from telegram_admin_policy import admin_parent_ids,telegram_login_allowed,has_telegram_link

class AdminPolicyTests(unittest.TestCase):
    def test_allowlist_is_server_side(self):
        with patch.dict("os.environ",{"BILLING_ADMIN_PARENT_IDS":" admin-a, admin-b ,, "}):
            self.assertEqual(admin_parent_ids(),{"admin-a","admin-b"})
            self.assertFalse(telegram_login_allowed("admin-a"))
            self.assertTrue(telegram_login_allowed("ordinary-parent"))
    def test_existing_link_blocks_admin_even_if_flag_disabled(self):
        with sqlite3.connect(":memory:") as c:
            def sql(c,q,args=()):return c.execute(q,args)
            self.assertFalse(has_telegram_link(c,sql,"admin",False))
            c.execute("CREATE TABLE telegram_parent_links(owner_id TEXT PRIMARY KEY)")
            c.execute("INSERT INTO telegram_parent_links VALUES('admin')")
            self.assertTrue(has_telegram_link(c,sql,"admin",False))
            self.assertFalse(has_telegram_link(c,sql,"other",False))
            c.execute("DELETE FROM telegram_parent_links WHERE owner_id='admin'")
            self.assertFalse(has_telegram_link(c,sql,"admin",False))
if __name__=="__main__":unittest.main()
