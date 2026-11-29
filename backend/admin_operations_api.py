"""Authenticated, read-only operations diagnostics for isolated Preview."""
import os
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, Response

def build_admin_operations_router(admin_dependency, connection_factory):
    router = APIRouter(prefix="/api/admin/operations", tags=["admin-preview"])

    @router.get("/status")
    def status(response: Response, admin=Depends(admin_dependency)):
        if admin is not True:
            raise HTTPException(403, "Admin access required")
        response.headers["Cache-Control"] = "private, no-store"
        with connection_factory() as conn:
            with conn.transaction():
                conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                conn.execute("SET LOCAL statement_timeout = '5000ms'")
                if conn.execute("SELECT 1").fetchone()[0] != 1:
                    raise HTTPException(503, "Database unavailable")
                pause = conn.execute("SELECT paused FROM illustration_runtime_control WHERE singleton=1").fetchone()
        return {
            "mode": "preview", "checked_at": datetime.now(timezone.utc).isoformat(),
            "api": "reachable", "database": "reachable",
            "text_enabled_in_config": os.getenv("ENABLE_TEXT_AI", "").lower() == "true",
            "image_worker_enabled_in_config": os.getenv("ENABLE_AI_ILLUSTRATIONS_WORKER", "").lower() == "true",
            "illustrations_paused": None if pause is None else bool(pause[0]) or os.getenv("ILLUSTRATION_EMERGENCY_STOP", "").lower() == "true",
            "worker_health": "unknown", "provider_health": "unknown",
        }

    @router.get("/events")
    def events(response: Response, limit: int=Query(20, ge=1, le=50),
               before: int | None=Query(None, ge=1, le=9223372036854775807),
               admin=Depends(admin_dependency)):
        if admin is not True:
            raise HTTPException(403, "Admin access required")
        response.headers["Cache-Control"] = "private, no-store"
        with connection_factory() as conn:
            with conn.transaction():
                conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                conn.execute("SET LOCAL statement_timeout = '5000ms'")
                available = conn.execute("SELECT to_regclass('admin_account_events') IS NOT NULL").fetchone()[0]
                if not available:
                    return {"available": False, "items": [], "next_cursor": None}
                query = "SELECT id, actor_id, target_id, action, affected, created_at FROM admin_account_events"
                if before is None:
                    rows = conn.execute(query+" ORDER BY id DESC LIMIT %s", (limit+1,)).fetchall()
                else:
                    rows = conn.execute(query+" WHERE id < %s ORDER BY id DESC LIMIT %s", (before,limit+1)).fetchall()
        items = [{"id": str(r[0]), "actor_id": r[1], "target_id": r[2], "action": r[3],
                  "affected": int(r[4]), "created_at": r[5]} for r in rows[:limit]]
        return {"available": True, "items": items,
                "next_cursor": items[-1]["id"] if len(rows)>limit else None}
    return router
