"""Opt-in parent PIN. Account-wide attempt limits, session-bound short unlock.

Only explicitly guarded routes gain PIN protection; this is not a device lock.
"""
import hashlib
import hmac
import os
import re
import time
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field

from pin_attempt_budget import pin_budget, next_failure
UNLOCK_SECONDS=300
SCHEMA=(
    """CREATE TABLE IF NOT EXISTS parent_pin_state (
        owner_id TEXT PRIMARY KEY REFERENCES parents(id) ON DELETE CASCADE,
        pin_hash TEXT, failures INTEGER NOT NULL DEFAULT 0 CHECK(failures>=0),
        window_started BIGINT NOT NULL DEFAULT 0,
        unlocked_sid TEXT, unlocked_until BIGINT NOT NULL DEFAULT 0
    )""",
)

class PinSetup(BaseModel):
    password: str=Field(min_length=1,max_length=128)
    pin: str=Field(min_length=6,max_length=6,pattern=r"^[0-9]{6}$")

class PinUnlock(BaseModel):
    pin: str=Field(min_length=6,max_length=6,pattern=r"^[0-9]{6}$")

def build_parent_pin_router(parent_dependency,connection,sql,is_pg,decode,password_hash,password_matches,secret):
    router=APIRouter(prefix="/api/parent-pin")

    def session_id(owner,authorization):
        # Called only AFTER current_parent validates the signed bearer token.
        try:
            import json
            data=json.loads(decode(authorization[7:].split(".")[0]))
            sid=data["sid"]
            if data["sub"]!=owner or not re.fullmatch(r"[0-9a-f-]{36}",sid):
                raise ValueError
            return sid
        except (AttributeError,TypeError,ValueError,KeyError,IndexError):
            raise HTTPException(401,"Invalid session") from None

    def lock_account(c,owner,sid):
        if not is_pg:
            c.execute("BEGIN IMMEDIATE")
        suffix=" FOR UPDATE" if is_pg else ""
        parent=sql(c,"SELECT password_hash FROM parents WHERE id=?"+suffix,(owner,)).fetchone()
        active=sql(c,"SELECT id FROM sessions WHERE id=? AND owner_id=? AND revoked=0 AND expires_at>?"+suffix,(sid,owner,int(time.time()))).fetchone()
        if not parent or not active:
            raise HTTPException(401,"Invalid session")
        return parent[0]

    def peppered(owner,pin):
        return hmac.new(secret.encode(),("parent-pin-v1:"+owner+":"+pin).encode(),hashlib.sha256).hexdigest()

    def state(c,owner):
        return sql(c,"SELECT pin_hash,failures,window_started,unlocked_sid,unlocked_until FROM parent_pin_state WHERE owner_id=?",(owner,)).fetchone()

    def budget(row,now):
        failures,start=(row[1],row[2]) if row else (0,now)
        failures,start,retry=pin_budget(failures,start,now)
        if retry:
            raise HTTPException(429,"Too many attempts",headers={"Retry-After":str(retry)})
        return failures,start

    def failed(c,owner,failures,start):
        count,started=next_failure(failures,start,int(time.time()))
        sql(c,"""INSERT INTO parent_pin_state(owner_id,failures,window_started)
            VALUES(?,?,?) ON CONFLICT(owner_id) DO UPDATE SET
            failures=excluded.failures,window_started=excluded.window_started,
            unlocked_sid=NULL,unlocked_until=0""",(owner,count,started))
        c.commit()
        raise HTTPException(403,"Invalid parent credentials")

    @router.get("/status")
    def pin_status(owner:str=Depends(parent_dependency),authorization:str|None=Header(default=None)):
        sid=session_id(owner,authorization)
        with connection() as c:
            row=state(c,owner)
        now=int(time.time())
        configured=bool(row and row[0])
        remaining=pin_budget(row[1],row[2],now)[2] if row else 0
        until=int(row[4]) if configured and row[3]==sid and row[4]>now and not remaining else 0
        return {"configured":configured,"unlocked_until":until,"retry_after":remaining}

    @router.put("/setup")
    def setup(body:PinSetup,owner:str=Depends(parent_dependency),authorization:str|None=Header(default=None)):
        sid=session_id(owner,authorization)
        with connection() as c:
            hashed=lock_account(c,owner,sid)
            now=int(time.time())
            failures,start=budget(state(c,owner),now)
            if not password_matches(body.password,hashed):
                failed(c,owner,failures,start)
            value=password_hash(peppered(owner,body.pin))
            sql(c,"""INSERT INTO parent_pin_state(owner_id,pin_hash,failures,window_started)
                VALUES(?,?,0,?) ON CONFLICT(owner_id) DO UPDATE SET
                pin_hash=excluded.pin_hash,failures=0,window_started=excluded.window_started,
                unlocked_sid=NULL,unlocked_until=0""",(owner,value,now))
            c.commit()
        return {"configured":True,"unlocked_until":0,"retry_after":0}

    @router.post("/unlock")
    def unlock(body:PinUnlock,owner:str=Depends(parent_dependency),authorization:str|None=Header(default=None)):
        sid=session_id(owner,authorization)
        with connection() as c:
            lock_account(c,owner,sid)
            row=state(c,owner)
            now=int(time.time())
            failures,start=budget(row,now)
            if not row or not row[0]:
                raise HTTPException(409,"PIN not configured")
            if not password_matches(peppered(owner,body.pin),row[0]):
                failed(c,owner,failures,start)
            until=now+UNLOCK_SECONDS
            sql(c,"UPDATE parent_pin_state SET failures=0,window_started=?,unlocked_sid=?,unlocked_until=? WHERE owner_id=?",(now,sid,until,owner))
            c.commit()
        return {"configured":True,"unlocked_until":until,"retry_after":0}

    @router.post("/lock",status_code=204)
    def lock(owner:str=Depends(parent_dependency),authorization:str|None=Header(default=None)):
        sid=session_id(owner,authorization)
        with connection() as c:
            lock_account(c,owner,sid)
            sql(c,"UPDATE parent_pin_state SET unlocked_sid=NULL,unlocked_until=0 WHERE owner_id=? AND unlocked_sid=?",(owner,sid))
            c.commit()

    def require_pin(owner:str=Depends(parent_dependency),authorization:str|None=Header(default=None)):
        sid=session_id(owner,authorization)
        with connection() as c:
            lock_account(c,owner,sid)
            row=state(c,owner)
        if not row or not row[0] or row[3]!=sid or row[4]<=int(time.time()):
            raise HTTPException(403,"Parent PIN unlock required")
        return owner

    return router,require_pin
