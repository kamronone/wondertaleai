"""Staged quota repository. PostgreSQL only; caller owns transaction.
Not connected to live AI generation. All mutations serialize on parent row.
"""
from uuid import UUID
from billing_domain import utc
from billing_subscriptions import _lock_owner
from billing_quota_snapshot import quota_snapshot

def reserve_story(conn, owner_id: str, request_id: UUID, now):
    now = utc(now)
    _lock_owner(conn, owner_id)
    previous = conn.execute(
        "SELECT state FROM quota_reservations WHERE owner_id=%s AND request_id=%s",
        (owner_id, request_id)).fetchone()
    if previous:
        return {"created": False, "state": previous[0]}
    snapshot = quota_snapshot(conn, owner_id, now, lock=True)
    if snapshot is None:
        raise PermissionError("Active subscription required")
    if snapshot["refund_blocked"]:
        raise PermissionError("Full refund pending or completed")
    if snapshot["remaining"] <= 0:
        raise PermissionError("Story quota exhausted")
    subscription_id, start = snapshot["subscription_id"], snapshot["period_start"]
    conn.execute("""INSERT INTO quota_reservations
        (owner_id,subscription_id,period_start,request_id,state)
        VALUES (%s,%s,%s,%s,'reserved')""",(owner_id,subscription_id,start,request_id))
    return {"created": True, "state": "reserved", "remaining": snapshot["remaining"]-1}

def settle_story(conn, owner_id: str, request_id: UUID, *, succeeded: bool):
    """Trusted worker only. Release only after confirmed eligible failure."""
    if type(succeeded) is not bool:
        raise ValueError("Boolean outcome required")
    _lock_owner(conn, owner_id)
    target = "committed" if succeeded else "released"
    row = conn.execute("""SELECT state FROM quota_reservations
        WHERE owner_id=%s AND request_id=%s FOR UPDATE""",
        (owner_id,request_id)).fetchone()
    if not row:
        raise LookupError("Reservation not found")
    if row[0] == target:
        return False
    if row[0] != "reserved":
        raise ValueError("Conflicting terminal outcome")
    conn.execute("""UPDATE quota_reservations SET state=%s
        WHERE owner_id=%s AND request_id=%s AND state='reserved'""",
        (target,owner_id,request_id))
    return True
