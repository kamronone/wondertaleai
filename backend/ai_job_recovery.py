"""Read and reconcile committed AI results without calling a provider."""
from datetime import datetime, timezone

JOB_SELECT = """SELECT j.id,j.status,j.created_at,j.started_at,j.book_id,j.payload_digest,
    l.state,lb.id,jb.id FROM ai_jobs j
    LEFT JOIN ai_idempotency l ON l.owner_id=j.owner_id AND l.request_key=j.request_key AND l.payload_digest=j.payload_digest
    LEFT JOIN books lb ON lb.id=l.book_id AND lb.owner_id=j.owner_id
    LEFT JOIN books jb ON jb.id=j.book_id AND jb.owner_id=j.owner_id"""


def job_status(row, now=None):
    job_id, state, created, started, _, _, ledger_state, ledger_book, job_book = row
    book = None
    if state == "completed":
        state, book = ("completed", job_book) if job_book else ("unavailable", None)
    elif state in ("processing", "needs_review", "failed") and ledger_state == "completed":
        state, book = ("completed", ledger_book) if ledger_book else ("unavailable", None)
    elif state == "processing":
        try:
            timestamp = datetime.fromisoformat(started or created)
            if timestamp.tzinfo is None:
                raise ValueError("Timezone required")
            age = ((now or datetime.now(timezone.utc)) - timestamp).total_seconds()
        except (TypeError, ValueError, OverflowError):
            age = 181
        if age < 0 or age > 180:
            state = "needs_review"
    return {"id": job_id, "status": state, "book_id": book}


def reconcile_committed_jobs(c, sql, owner, now):
    """Free slots only when an exact owner/key/digest ledger proves completion.

    Caller holds the account lock. No unknown jobs are retried or released.
    """
    return sql(c, """UPDATE ai_jobs SET status='completed',completed_at=?,payload='',
        book_id=(SELECT b.id FROM ai_idempotency l JOIN books b ON b.id=l.book_id AND b.owner_id=l.owner_id
        WHERE l.owner_id=ai_jobs.owner_id AND l.request_key=ai_jobs.request_key
        AND l.payload_digest=ai_jobs.payload_digest AND l.state='completed')
        WHERE owner_id=? AND status IN ('processing','needs_review','failed')
        AND EXISTS (SELECT 1 FROM ai_idempotency l WHERE l.owner_id=ai_jobs.owner_id
        AND l.request_key=ai_jobs.request_key AND l.payload_digest=ai_jobs.payload_digest AND l.state='completed')""", (now, owner)).rowcount
