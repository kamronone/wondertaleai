"""Experimental daily account-wide time allowance.

Server issues short leases and charges time upfront. No client-reported
elapsed time, no refund, no background scheduler. This is a cooperative
application UI gate, not enforcement on all content endpoints or devices.
"""
import json
import re
import time
from fastapi import APIRouter,Depends,Header,HTTPException
from pydantic import BaseModel,Field

LEASE_SECONDS=30
SCHEMA=(
    """CREATE TABLE IF NOT EXISTS family_time_policy (
        owner_id TEXT PRIMARY KEY REFERENCES parents(id) ON DELETE CASCADE,
        daily_minutes INTEGER NOT NULL CHECK(daily_minutes IN (0,15,30,45,60,90,120))
    )""",
    """CREATE TABLE IF NOT EXISTS family_time_usage (
        owner_id TEXT PRIMARY KEY REFERENCES parents(id) ON DELETE CASCADE,
        day BIGINT NOT NULL, used_seconds INTEGER NOT NULL CHECK(used_seconds>=0),
        lease_sid TEXT, lease_until BIGINT NOT NULL DEFAULT 0
    )""",
)
class Policy(BaseModel):
    daily_minutes:int=Field(strict=True)
def build_family_time_router(parent,require_pin,connection,sql,is_pg,decode):
    router=APIRouter(prefix="/api/parent-pin/time")
    def sid_for(owner,authorization):
        try:
            data=json.loads(decode(authorization[7:].split(".")[0]))
            if data["sub"]!=owner or not re.fullmatch(r"[0-9a-f-]{36}",data["sid"]):
                raise ValueError
            return data["sid"]
        except (ValueError,TypeError,KeyError,IndexError,AttributeError):
            raise HTTPException(401,"Invalid session") from None
    def lock(c,owner,sid):
        if not is_pg:c.execute("BEGIN IMMEDIATE")
        suffix=" FOR UPDATE" if is_pg else ""
        if not sql(c,"SELECT id FROM parents WHERE id=?"+suffix,(owner,)).fetchone():
            raise HTTPException(401,"Invalid account")
        if not sql(c,"SELECT id FROM sessions WHERE owner_id=? AND id=? AND revoked=0 AND expires_at>?"+suffix,(owner,sid,int(time.time()))).fetchone():
            raise HTTPException(401,"Invalid session")
    def snapshot(c,owner,now):
        policy=sql(c,"SELECT daily_minutes FROM family_time_policy WHERE owner_id=?",(owner,)).fetchone()
        limit=policy[0] if policy else 0
        usage=sql(c,"SELECT day,used_seconds,lease_sid,lease_until FROM family_time_usage WHERE owner_id=?",(owner,)).fetchone()
        day=now//86400
        if not usage or usage[0]!=day:usage=(day,0,None,0)
        return limit,usage
    def result(limit,usage,now,sid):
        return {"daily_minutes":limit,"used_seconds":usage[1],"remaining_seconds":max(0,limit*60-usage[1]) if limit else None,
                "lease_seconds":max(0,min(LEASE_SECONDS,usage[3]-now)) if usage[2]==sid and limit else 0,
                "day_resets_in":86400-now%86400}
    @router.get("/status")
    def status(owner:str=Depends(parent),authorization:str|None=Header(default=None)):
        sid=sid_for(owner,authorization)
        with connection() as c:
            lock(c,owner,sid)
            now=int(time.time())
            limit,usage=snapshot(c,owner,now)
            return result(limit,usage,now,sid)
    @router.put("/policy")
    def update(body:Policy,owner:str=Depends(require_pin),authorization:str|None=Header(default=None)):
        if body.daily_minutes not in (0,15,30,45,60,90,120):
            raise HTTPException(422,"Unsupported daily allowance")
        sid=sid_for(owner,authorization)
        with connection() as c:
            lock(c,owner,sid)
            now=int(time.time())
            pin=sql(c,"SELECT pin_hash,unlocked_sid,unlocked_until FROM parent_pin_state WHERE owner_id=?",(owner,)).fetchone()
            if not pin or not pin[0] or pin[1]!=sid or pin[2]<=now:
                raise HTTPException(403,"Parent PIN unlock required")
            sql(c,"INSERT INTO family_time_policy(owner_id,daily_minutes) VALUES(?,?) ON CONFLICT(owner_id) DO UPDATE SET daily_minutes=excluded.daily_minutes",(owner,body.daily_minutes))
            # Never refund time already issued. Revoke the outstanding lease.
            sql(c,"UPDATE family_time_usage SET lease_sid=NULL,lease_until=0 WHERE owner_id=?",(owner,))
            limit,usage=snapshot(c,owner,now)
            c.commit()
            return result(limit,usage,now,sid)
    @router.post("/lease")
    def lease(owner:str=Depends(parent),authorization:str|None=Header(default=None)):
        sid=sid_for(owner,authorization)
        with connection() as c:
            lock(c,owner,sid)
            now=int(time.time())
            limit,usage=snapshot(c,owner,now)
            day,used,holder,until=usage
            if not limit or until>now or used>=limit*60:
                return result(limit,usage,now,sid)
            grant=min(LEASE_SECONDS,limit*60-used,86400-now%86400)
            usage=(day,used+grant,sid,now+grant)
            sql(c,"""INSERT INTO family_time_usage(owner_id,day,used_seconds,lease_sid,lease_until)
                VALUES(?,?,?,?,?) ON CONFLICT(owner_id) DO UPDATE SET day=excluded.day,
                used_seconds=excluded.used_seconds,lease_sid=excluded.lease_sid,lease_until=excluded.lease_until""",(owner,*usage))
            c.commit()
            return result(limit,usage,now,sid)
    return router

def build_family_content_guard(parent,connection,sql,is_pg,decode):
    """Check an existing server-issued allowance, without issuing or charging one.

    Applies only to explicitly selected content routes. A live parent PIN
    unlock for this session permits parent operations outside the child timer.
    Authorization is checked at request admission, not throughout streaming.
    """
    def require_content(owner:str=Depends(parent),authorization:str|None=Header(default=None)):
        try:
            data=json.loads(decode(authorization[7:].split(".")[0]))
            sid=data["sid"]
            if data["sub"]!=owner or not re.fullmatch(r"[0-9a-f-]{36}",sid):
                raise ValueError
        except (ValueError,TypeError,KeyError,IndexError,AttributeError):
            raise HTTPException(401,"Invalid session") from None
        with connection() as c:
            # Serialize against policy changes and lease issuance for the same
            # account. Release before executing the content handler.
            if not is_pg:
                c.execute("BEGIN IMMEDIATE")
            suffix=" FOR UPDATE" if is_pg else ""
            if not sql(c,"SELECT id FROM parents WHERE id=?"+suffix,(owner,)).fetchone():
                raise HTTPException(401,"Invalid account")
            now=int(time.time())
            if not sql(c,"SELECT id FROM sessions WHERE owner_id=? AND id=? AND revoked=0 AND expires_at>?"+suffix,(owner,sid,now)).fetchone():
                raise HTTPException(401,"Invalid session")
            policy=sql(c,"SELECT daily_minutes FROM family_time_policy WHERE owner_id=?",(owner,)).fetchone()
            if not policy or policy[0]==0:
                return owner
            if policy[0] not in (15,30,45,60,90,120):
                raise HTTPException(503,"Invalid family time policy")
            pin=sql(c,"SELECT pin_hash,unlocked_sid,unlocked_until FROM parent_pin_state WHERE owner_id=?",(owner,)).fetchone()
            if pin and pin[0] and pin[1]==sid and pin[2]>now:
                return owner
            lease=sql(c,"SELECT day,used_seconds,lease_sid,lease_until FROM family_time_usage WHERE owner_id=?",(owner,)).fetchone()
            if (lease and lease[0]==now//86400 and 0<lease[1]<=policy[0]*60
                    and lease[2]==sid and now<lease[3]<=now+LEASE_SECONDS):
                return owner
            raise HTTPException(403,detail={"code":"family_time_required","message":"Active family time allowance required"})
    return require_content
