"""Aggregate-only Telegram operations panel; no individual child or chat records."""
import os
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Response

# Fixed allowlisted SQL. Disabled modules are not queried and are never shown as zero.
METRICS = {
    "accounts": ("ENABLE_TELEGRAM_AUTH", {
        "linked": "SELECT COUNT(*) FROM telegram_parent_links",
    }),
    "quests": ("ENABLE_STORY_QUESTS", {
        "created": "SELECT COUNT(*) FROM story_friend_quests",
        "active": "SELECT COUNT(*) FROM story_friend_quests WHERE revoked=0 AND expires_at>EXTRACT(EPOCH FROM CURRENT_TIMESTAMP)",
        "attempts": "SELECT COUNT(*) FROM story_friend_attempts",
        "perfect": "SELECT COUNT(*) FROM story_friend_attempts WHERE score=10",
    }),
    "kingdom": ("ENABLE_MAGIC_KINGDOM", {
        "wallets": "SELECT COUNT(*) FROM kingdom_wallets",
        "unlocks": "SELECT COUNT(*) FROM kingdom_items",
    }),
    "pet": ("ENABLE_WONDERPET", {
        "players": "SELECT COUNT(DISTINCT owner_id) FROM wonderpet_actions",
        "actions": "SELECT COUNT(*) FROM wonderpet_actions",
    }),
    "gifts": ("ENABLE_WONDERGIFT", {
        "created": "SELECT COUNT(*) FROM wondergift_cards",
        "received": "SELECT COUNT(*) FROM wondergift_cards WHERE recipient_id IS NOT NULL",
    }),
    "tasks": ("ENABLE_WONDERTASKS", {
        "attempts": "SELECT COUNT(*) FROM wondertask_attempts",
        "badges": "SELECT COUNT(*) FROM wondertask_badges",
    }),
    "notifications": ("ENABLE_QUEST_NOTIFICATIONS", {
        "subscriptions": "SELECT COUNT(*) FROM quest_notification_prefs",
        "queued": "SELECT COUNT(*) FROM quest_notification_outbox WHERE state='queued'",
        "claimed": "SELECT COUNT(*) FROM quest_notification_outbox WHERE state='claimed'",
        "sent": "SELECT COUNT(*) FROM quest_notification_outbox WHERE state='sent'",
        "uncertain": "SELECT COUNT(*) FROM quest_notification_outbox WHERE state='uncertain'",
        "cancelled": "SELECT COUNT(*) FROM quest_notification_outbox WHERE state='cancelled'",
    }),
}

def read_metrics(conn, flags):
    groups={}
    for key,(flag,queries) in METRICS.items():
        groups[key]={
            "enabled":flags.get(flag)=="true",
            "counts":{name:int(conn.execute(query).fetchone()[0]) for name,query in queries.items()}
            if flags.get(flag)=="true" else None,
        }
    return groups

def build_telegram_admin_router(admin_dependency,connection_factory):
    router=APIRouter(prefix="/api/admin/telegram",tags=["admin-preview"])
    @router.get("/overview")
    def overview(response:Response,admin=Depends(admin_dependency)):
        if admin is not True:raise HTTPException(403,"Admin access required")
        if os.getenv("APP_ENV")!="preview" or os.getenv("ENABLE_TELEGRAM_ADMIN")!="true":
            raise HTTPException(404,"Not found")
        response.headers["Cache-Control"]="private, no-store"
        with connection_factory() as conn:
            with conn.transaction():
                conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                conn.execute("SET LOCAL statement_timeout = '5000ms'")
                groups=read_metrics(conn,os.environ)
        return {"mode":"preview","checked_at":datetime.now(timezone.utc).isoformat(),
                "bot_configured":bool(os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_BOT_USERNAME")),
                "webhook_enabled":os.getenv("ENABLE_TELEGRAM_BOT")=="true",
                "worker_health":"unknown","broadcast_available":False,"groups":groups}
    return router
