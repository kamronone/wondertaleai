"""Keep password-only administrative accounts separate from Telegram identity."""
import os

def admin_parent_ids():
    return {value.strip() for value in os.getenv("BILLING_ADMIN_PARENT_IDS","").split(",") if value.strip()}

def telegram_login_allowed(owner):
    return owner not in admin_parent_ids()

def has_telegram_link(c,sql,owner,is_pg):
    if is_pg:
        exists=sql(c,"SELECT to_regclass('telegram_parent_links')").fetchone()
    else:
        exists=sql(c,"SELECT name FROM sqlite_master WHERE type='table' AND name='telegram_parent_links'").fetchone()
    if not exists or not exists[0]:
        return False
    return bool(sql(c,"SELECT 1 FROM telegram_parent_links WHERE owner_id=?",(owner,)).fetchone())
