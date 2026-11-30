"""Transaction helpers for account authentication. Caller commits or rolls back."""


def lock_parent(c, sql, is_pg, owner):
    if not is_pg:
        c.execute("BEGIN IMMEDIATE")
    suffix = " FOR UPDATE" if is_pg else ""
    return sql(c, "SELECT password_hash FROM parents WHERE id=?" + suffix, (owner,)).fetchone()


def lock_current_credentials(c, sql, is_pg, owner, expected_hash):
    row = lock_parent(c, sql, is_pg, owner)
    return bool(row and row[0] == expected_hash)


def invalidate_credentials(c, sql, owner, new_hash):
    sql(c, "UPDATE parents SET password_hash=? WHERE id=?", (new_hash, owner))
    sql(c, "UPDATE sessions SET revoked=1 WHERE owner_id=?", (owner,))
    sql(c, "DELETE FROM email_action_tokens WHERE owner_id=? AND purpose='recover'", (owner,))


def lock_active_parent_session(c, sql, is_pg, owner, sid, now):
    """Serialize protected writes with credential changes and session revocation."""
    if not lock_parent(c, sql, is_pg, owner):
        return False
    suffix = " FOR UPDATE" if is_pg else ""
    return bool(sql(c, "SELECT id FROM sessions WHERE id=? AND owner_id=? AND revoked=0 AND expires_at>?" + suffix,
                    (sid, owner, now)).fetchone())
