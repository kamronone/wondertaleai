"""Metadata-only operational review queue; never an approval or retry mechanism."""
from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Response

QUERIES = {
    "text": """SELECT id, created_at, completed_at FROM ai_jobs
               WHERE status='needs_review' AND id > %s ORDER BY id LIMIT %s""",
    "illustrations": """SELECT id, created_at, completed_at FROM illustration_jobs
                        WHERE status='needs_review' AND id > %s ORDER BY id LIMIT %s""",
}

def build_admin_review_router(admin_dependency, connection_factory):
    router = APIRouter(prefix="/api/admin/review", tags=["admin-preview"])

    @router.get("/jobs")
    def review_jobs(response: Response, kind: Literal["text", "illustrations"]="text",
                    limit: int=Query(20, ge=1, le=50), after: UUID | None=None,
                    admin=Depends(admin_dependency)):
        if admin is not True:
            raise HTTPException(403, "Admin access required")
        response.headers["Cache-Control"] = "private, no-store"
        with connection_factory() as conn:
            with conn.transaction():
                conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                conn.execute("SET LOCAL statement_timeout = '5000ms'")
                rows = conn.execute(QUERIES[kind], (str(after) if after else "", limit+1)).fetchall()
        items = [{"id": row[0], "created_at": row[1], "completed_at": row[2],
                  "status": "needs_review"} for row in rows[:limit]]
        return {"kind": kind, "items": items,
                "next_cursor": items[-1]["id"] if len(rows)>limit else None,
                "scope": "operational_review", "approval_enabled": False}

    return router
