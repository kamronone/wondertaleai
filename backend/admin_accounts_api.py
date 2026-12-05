"""Preview-only account administration. No child data or credentials exposed."""
from datetime import datetime, timezone
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Response

def build_admin_accounts_router(admin_dependency, connection_factory, protected_ids):
    router = APIRouter(prefix="/api/admin/accounts", tags=["admin-preview"])

    @router.get("")
    def accounts(response: Response, limit: int=Query(20, ge=1, le=50),
                 after: UUID | None=None, actor=Depends(admin_dependency)):
        if not isinstance(actor, str) or actor not in protected_ids():
            raise HTTPException(403, "Admin access required")
        response.headers["Cache-Control"] = "private, no-store"
        with connection_factory() as conn:
            with conn.transaction():
                conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
                conn.execute("SET LOCAL statement_timeout = '5000ms'")
                rows = conn.execute("""
                    SELECT p.id, p.created_at, v.verified_at IS NOT NULL
                    FROM parents p LEFT JOIN parent_email_status v ON p.id=v.owner_id
                    WHERE p.id > %s ORDER BY p.id LIMIT %s
                """, (str(after) if after else "", limit+1)).fetchall()
        items = [{"id": row[0], "created_at": row[1], "verified": bool(row[2]),
                  "protected": row[0] in protected_ids()} for row in rows[:limit]]
        return {"items": items, "next_cursor": items[-1]["id"] if len(rows)>limit else None}

    @router.post("/{account_id}/revoke-sessions")
    def revoke_sessions(account_id: UUID, response: Response, actor=Depends(admin_dependency)):
        protected = protected_ids()
        if not isinstance(actor, str) or actor not in protected:
            raise HTTPException(403, "Admin access required")
        target = str(account_id)
        if target in protected:
            raise HTTPException(403, "Protected administrator account")
        response.headers["Cache-Control"] = "private, no-store"
        with connection_factory() as conn:
            with conn.transaction():
                conn.execute("SET LOCAL statement_timeout = '5000ms'")
                row = conn.execute("SELECT id FROM parents WHERE id=%s FOR UPDATE", (target,)).fetchone()
                if row is None:
                    raise HTTPException(404, "Account not found")
                result = conn.execute("UPDATE sessions SET revoked=1 WHERE owner_id=%s AND revoked=0 AND expires_at>%s",
                                      (target, int(datetime.now(timezone.utc).timestamp())))
                count = result.rowcount
                if count:
                    conn.execute("""
                        INSERT INTO admin_account_events(actor_id,target_id,action,affected,created_at)
                        VALUES(%s,%s,'revoke_sessions',%s,%s)
                    """, (actor,target,count,datetime.now(timezone.utc).isoformat()))
        return {"revoked_sessions": count, "account_blocked": False}
    return router
