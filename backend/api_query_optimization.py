"""Bounded query improvements shared by SQLite and PostgreSQL."""

INDEXES = (
    "CREATE INDEX IF NOT EXISTS wondertale_books_owner_created_idx ON books(owner_id, created_at DESC)",
    "CREATE INDEX IF NOT EXISTS wt_ai_jobs_owner_created_idx ON ai_jobs(owner_id, created_at DESC, id DESC)",
    "CREATE INDEX IF NOT EXISTS wt_favorites_owner_created_idx ON book_favorites(owner_id, created_at DESC)",
    "CREATE INDEX IF NOT EXISTS wt_progress_owner_updated_idx ON reading_progress(owner_id, updated_at DESC)",
)


def ensure_query_indexes(c, sql):
    for statement in INDEXES:
        sql(c, statement)


def active_session_owner(c, sql, owner, sid, now, require_verified):
    query = "SELECT s.owner_id FROM sessions s WHERE s.id=? AND s.owner_id=? AND s.revoked=0 AND s.expires_at>?"
    if require_verified:
        query += " AND EXISTS (SELECT 1 FROM parent_email_status p WHERE p.owner_id=s.owner_id AND p.verified_at IS NOT NULL AND p.verified_at<>'')"
    row = sql(c, query, (sid, owner, now)).fetchone()
    return row[0] if row else None
