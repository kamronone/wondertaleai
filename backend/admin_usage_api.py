"""Read-only preview usage accounting. Not a provider invoice."""
from datetime import datetime, timezone
import os
from fastapi import APIRouter, Depends, HTTPException, Response

def cap(name, default, maximum):
    try:
        return max(0, min(maximum, int(os.getenv(name, str(default)))))
    except ValueError:
        return 0

def usage_snapshot(conn, day):
    def used(query):
        row = conn.execute(query, (day,)).fetchone()
        return int(row[0]) if row else 0
    story_limit = cap("MAX_AI_STORIES_PER_DAY", 10, 200)
    attempt_limit = cap("MAX_AI_PROVIDER_ATTEMPTS_PER_DAY", story_limit, 200)
    # The generation path disables both caps if either config is malformed.
    try:
        int(os.getenv("MAX_AI_STORIES_PER_DAY", "10"))
        int(os.getenv("MAX_AI_PROVIDER_ATTEMPTS_PER_DAY", str(story_limit)))
    except ValueError:
        story_limit = attempt_limit = 0
    image_limit = cap("MAX_ILLUSTRATIONS_PER_DAY", 0, 10)
    photo_limit = cap("PHOTO_EDIT_DAILY_GLOBAL_MICRO_USD", 0, 20_000_000)
    # Invalid photo budgets are denied, not clamped, by the reservation worker.
    raw = os.getenv("PHOTO_EDIT_DAILY_GLOBAL_MICRO_USD", "")
    if not raw.isascii() or not raw.isdecimal() or int(raw) != photo_limit:
        photo_limit = 0
    review = conn.execute("""
        SELECT COUNT(*),
               COUNT(*) FILTER (WHERE charge_status='charged'),
               COUNT(*) FILTER (WHERE charge_status='not_charged'),
               COUNT(*) FILTER (WHERE charge_status='unknown'),
               COALESCE(SUM(amount_micro_usd) FILTER (WHERE charge_status='charged'),0)
        FROM illustration_billing_reviews
    """).fetchone()
    unreviewed = conn.execute("""
        SELECT COUNT(*) FROM illustration_jobs j
        WHERE j.status NOT IN ('queued','processing')
          AND NOT EXISTS (SELECT 1 FROM illustration_billing_reviews r WHERE r.job_id=j.id)
    """).fetchone()[0]
    total, charged, not_charged, unknown, amount = map(int, review)
    return {
        "mode": "preview", "day_utc": day, "currency": "USD", "unit": "micro_usd",
        "stories": {"used": used("SELECT used FROM generation_global_quota WHERE day=%s"), "configured_cap": story_limit},
        "text_attempts": {"used": used("SELECT used FROM generation_provider_attempts WHERE day=%s"), "configured_cap": attempt_limit},
        "illustrations": {"used": used("SELECT used FROM illustration_daily_quota WHERE day=%s"), "configured_cap": image_limit},
        "photo_budget": {"reserved_micro_usd": used("SELECT reserved_micro_usd FROM photo_ai_daily_budget WHERE day=%s"), "configured_cap_micro_usd": photo_limit},
        "image_charge_reviews": {"scope": "retained_records_all_time", "total": total, "charged": charged,
                                 "not_charged": not_charged, "unknown": unknown, "unreviewed_terminal": int(unreviewed),
                                 "confirmed_micro_usd": amount},
        "provider_total_micro_usd": None,
    }

def build_admin_usage_router(admin_dependency, connection_factory):
    router = APIRouter(prefix="/api/admin", tags=["admin-preview"])
    @router.get("/ai-usage")
    def usage(response: Response, admin=Depends(admin_dependency)):
        if admin is not True:
            raise HTTPException(403, "Admin access required")
        response.headers["Cache-Control"] = "private, no-store"
        day = datetime.now(timezone.utc).date().isoformat()
        with connection_factory() as conn:
            with conn.transaction():
                conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                conn.execute("SET LOCAL statement_timeout = '5000ms'")
                return usage_snapshot(conn, day)
    return router
