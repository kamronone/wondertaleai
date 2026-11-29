"""Read-only aggregate metrics for the isolated admin preview."""
from collections import deque
from threading import Lock
from time import monotonic

from fastapi import APIRouter, Depends, HTTPException, Response

COUNTS_SQL = """
SELECT (SELECT COUNT(*) FROM parents),
       (SELECT COUNT(*) FROM parent_email_status WHERE verified_at IS NOT NULL),
       (SELECT COUNT(*) FROM books)
"""
TEXT_JOBS_SQL = """
SELECT COUNT(*),
       COUNT(*) FILTER (WHERE status='queued'),
       COUNT(*) FILTER (WHERE status='processing'),
       COUNT(*) FILTER (WHERE status='completed'),
       COUNT(*) FILTER (WHERE status='needs_review')
FROM ai_jobs
"""
IMAGE_JOBS_SQL = """
SELECT COUNT(*),
       COUNT(*) FILTER (WHERE status='queued'),
       COUNT(*) FILTER (WHERE status='processing'),
       COUNT(*) FILTER (WHERE status='completed'),
       COUNT(*) FILTER (WHERE status='needs_review')
FROM illustration_jobs
"""


def job_counts(row):
    total, queued, processing, completed, needs_review = map(int, row)
    return dict(total=total, queued=queued, processing=processing,
                completed=completed, needs_review=needs_review,
                other=total-queued-processing-completed-needs_review)


def build_admin_overview_router(admin_dependency, connection_factory):
    router = APIRouter(prefix="/api/admin", tags=["admin-preview"])
    attempts = deque()
    lock = Lock()

    @router.get("/overview")
    def overview(response: Response, admin=Depends(admin_dependency)):
        if admin is not True:
            raise HTTPException(403, "Admin access required")
        with lock:
            now = monotonic()
            while attempts and attempts[0] <= now-60:
                attempts.popleft()
            if len(attempts) >= 12:
                raise HTTPException(429, "Too many requests",
                                    headers={"Retry-After": "60", "Cache-Control": "no-store"})
            attempts.append(now)
        response.headers["Cache-Control"] = "private, no-store"
        with connection_factory() as conn:
            with conn.transaction():
                conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                conn.execute("SET LOCAL statement_timeout = '5000ms'")
                parents, verified, books = map(int, conn.execute(COUNTS_SQL).fetchone())
                text = job_counts(conn.execute(TEXT_JOBS_SQL).fetchone())
                images = job_counts(conn.execute(IMAGE_JOBS_SQL).fetchone())
        return {"mode": "preview", "scope": "current_database",
                "accounts": {"total": parents, "verified": verified},
                "books": {"total": books},
                "jobs": {"text": text, "illustrations": images}}

    return router
