"""Owner-scoped cleanup of expired photo data. Caller owns transaction."""


def expire_owner_photo_data(c, sql, owner, now):
    sql(c, "DELETE FROM photo_reference_temp WHERE owner_id=? AND expires_at<=?", (owner, now))
    sql(c, """UPDATE photo_illustration_requests SET status='cancelled'
        WHERE owner_id=? AND status='pending_review' AND (expires_at<=? OR NOT EXISTS
        (SELECT 1 FROM photo_reference_temp p WHERE p.owner_id=photo_illustration_requests.owner_id
         AND p.sha256=photo_illustration_requests.reference_sha256 AND p.expires_at>?))""", (owner, now, now))
    for table, request_column in (("photo_mock_assets", "request_id"), ("photo_character_sheets", "source_request_id"), ("photo_character_pages", "request_id")):
        sql(c, f"""DELETE FROM {table} WHERE owner_id=? AND (expires_at<=? OR NOT EXISTS
            (SELECT 1 FROM photo_illustration_requests r WHERE r.id={table}.{request_column}
             AND r.owner_id={table}.owner_id AND r.status='pending_review' AND r.expires_at>?))""", (owner, now, now))


def purge_owner_photo_data(c,sql,owner):
    """Explicitly remove temporary photo derivatives; caller holds account lock."""
    for table in ("photo_character_pages","photo_character_sheets","photo_mock_assets","photo_reference_temp"):
        sql(c,f"DELETE FROM {table} WHERE owner_id=?",(owner,))
    sql(c,"UPDATE photo_illustration_requests SET status='cancelled' WHERE owner_id=? AND status='pending_review'",(owner,))
