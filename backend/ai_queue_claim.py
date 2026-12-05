"""Atomic one-shot AI queue claim. Caller owns transaction and commit."""

def claim_next_job(c, sql, is_pg, now):
    if not is_pg:
        c.execute("BEGIN IMMEDIATE")
    query = "SELECT id,owner_id,request_key,payload FROM ai_jobs WHERE status='queued' ORDER BY created_at,id LIMIT 1"
    if is_pg:
        query += " FOR UPDATE SKIP LOCKED"
    row = sql(c, query).fetchone()
    if not row:
        return None
    job_id = row[0]
    changed = sql(c, "UPDATE ai_jobs SET status='processing',started_at=?,payload='' WHERE id=? AND status='queued'", (now, job_id))
    if changed.rowcount != 1:
        raise RuntimeError("AI queue claim conflict")
    return row
