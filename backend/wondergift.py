"""Curated free greeting cards, one recipient per expiring invitation."""
import os
import re
import secrets
import time
import uuid
from typing import Literal
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from auth_transactions import lock_active_parent_session

KINDS=("dragon","castle","star")
TTL=7*86400
SCHEMA=(
    """CREATE TABLE IF NOT EXISTS wondergift_cards (
        code TEXT PRIMARY KEY, owner_id TEXT NOT NULL REFERENCES parents(id) ON DELETE CASCADE,
        request_id TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('dragon','castle','star')),
        created_at BIGINT NOT NULL, expires_at BIGINT NOT NULL,
        revoked INTEGER NOT NULL DEFAULT 0 CHECK(revoked IN (0,1)),
        recipient_id TEXT REFERENCES parents(id) ON DELETE CASCADE, claimed_at BIGINT,
        UNIQUE(owner_id,request_id),
        CHECK((recipient_id IS NULL AND claimed_at IS NULL) OR (recipient_id IS NOT NULL AND claimed_at IS NOT NULL))
    )""",
    "CREATE INDEX IF NOT EXISTS wondergift_owner_idx ON wondergift_cards(owner_id,created_at)",
    "CREATE INDEX IF NOT EXISTS wondergift_recipient_idx ON wondergift_cards(recipient_id,claimed_at)",
)
def code_valid(code):
    return isinstance(code,str) and re.fullmatch(r"[A-Za-z0-9_-]{32}",code) is not None

def gift_link(username,code):
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{4,31}",username) or not code_valid(code):
        raise ValueError("Invalid gift link")
    return f"https://t.me/{username}?startapp=g_{code}"

def claim(c,sql,is_pg,owner,code,now):
    if not code_valid(code):raise HTTPException(404,"Gift unavailable")
    suffix=" FOR UPDATE" if is_pg else ""
    row=sql(c,"SELECT owner_id,kind,expires_at,revoked,recipient_id FROM wondergift_cards WHERE code=?"+suffix,(code,)).fetchone()
    if not row or row[3] or row[0]==owner:raise HTTPException(404,"Gift unavailable")
    if row[4]==owner:return {"kind":row[1],"claimed":True}
    if row[4] or row[2]<=now:raise HTTPException(404,"Gift unavailable")
    updated=sql(c,"UPDATE wondergift_cards SET recipient_id=?,claimed_at=? WHERE code=? AND recipient_id IS NULL AND revoked=0",(owner,now,code))
    if updated.rowcount!=1:raise HTTPException(409,"Gift unavailable")
    return {"kind":row[1],"claimed":True}

class CreateGift(BaseModel):
    kind:Literal["dragon","castle","star"]
    request_id:uuid.UUID
    confirm_share:Literal[True]

class ClaimGift(BaseModel):
    confirm_receive:Literal[True]

def build_gift_router(*,connection,sql,is_pg,content_dependency,session_id):
    router=APIRouter(prefix="/api/wondergift")
    suffix=" FOR UPDATE" if is_pg else ""
    def enabled():
        if os.getenv("ENABLE_WONDERGIFT")!="true" or os.getenv("APP_ENV") not in ("development","preview"):
            raise HTTPException(404,"Not found")
    def username():
        name=os.getenv("TELEGRAM_BOT_USERNAME","")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{4,31}",name):
            raise HTTPException(503,"Gift sharing unavailable")
        return name
    def verified(c,owner):
        if not sql(c,"SELECT 1 FROM parent_email_status WHERE owner_id=? AND verified_at IS NOT NULL",(owner,)).fetchone():
            raise HTTPException(403,"Verified parent required")
    def lock(c,owner,authorization):
        if not lock_active_parent_session(c,sql,is_pg,owner,session_id(authorization),int(time.time())):
            raise HTTPException(401,"Invalid session")
        verified(c,owner)
    def item(row,name):
        return {"code":row[0],"kind":row[1],"expires_at":row[2],"received":bool(row[3]),
                "share_url":None if row[3] else gift_link(name,row[0])}

    @router.get("/mine")
    def mine(owner:str=Depends(content_dependency)):
        enabled()
        name=username()
        with connection() as c:
            verified(c,owner)
            rows=sql(c,"""SELECT code,kind,expires_at,recipient_id FROM wondergift_cards
                WHERE owner_id=? AND revoked=0 AND (recipient_id IS NOT NULL OR expires_at>?)
                ORDER BY created_at DESC LIMIT 50""",(owner,int(time.time()))).fetchall()
        return [item(row,name) for row in rows]

    @router.get("/inbox")
    def inbox(owner:str=Depends(content_dependency)):
        enabled()
        with connection() as c:
            verified(c,owner)
            rows=sql(c,"SELECT kind,claimed_at FROM wondergift_cards WHERE recipient_id=? ORDER BY claimed_at DESC LIMIT 50",(owner,)).fetchall()
        return [{"kind":row[0],"received_at":row[1]} for row in rows]

    @router.post("",status_code=201)
    def create(body:CreateGift,owner:str=Depends(content_dependency),authorization:str|None=Header(default=None)):
        enabled()
        name=username()
        now=int(time.time())
        with connection() as c:
            lock(c,owner,authorization)
            existing=sql(c,"SELECT code,kind,expires_at,recipient_id,revoked FROM wondergift_cards WHERE owner_id=? AND request_id=?",(owner,str(body.request_id))).fetchone()
            if existing:
                if existing[1]!=body.kind or existing[4] or (not existing[3] and existing[2]<=now):
                    raise HTTPException(409,"Gift request unavailable")
                return item(existing,name)
            daily=sql(c,"SELECT count(*) FROM wondergift_cards WHERE owner_id=? AND created_at>?",(owner,now-86400)).fetchone()[0]
            lifetime=sql(c,"SELECT count(*) FROM wondergift_cards WHERE owner_id=?",(owner,)).fetchone()[0]
            if daily>=10 or lifetime>=500:raise HTTPException(429,"Gift limit reached")
            code=secrets.token_urlsafe(24)
            sql(c,"INSERT INTO wondergift_cards(code,owner_id,request_id,kind,created_at,expires_at) VALUES(?,?,?,?,?,?)",
                (code,owner,str(body.request_id),body.kind,now,now+TTL))
            c.commit()
        return item((code,body.kind,now+TTL,None),name)

    @router.get("/{code}")
    def preview(code:str,owner:str=Depends(content_dependency)):
        enabled()
        if not code_valid(code):raise HTTPException(404,"Gift unavailable")
        with connection() as c:
            verified(c,owner)
            row=sql(c,"SELECT owner_id,kind,expires_at,revoked,recipient_id FROM wondergift_cards WHERE code=?",(code,)).fetchone()
        if not row or row[3] or row[0]==owner or (row[4] and row[4]!=owner) or (not row[4] and row[2]<=int(time.time())):
            raise HTTPException(404,"Gift unavailable")
        return {"kind":row[1],"claimed":row[4]==owner}

    @router.post("/{code}/claim")
    def receive(code:str,body:ClaimGift,owner:str=Depends(content_dependency),authorization:str|None=Header(default=None)):
        enabled()
        with connection() as c:
            lock(c,owner,authorization)
            result=claim(c,sql,is_pg,owner,code,int(time.time()))
            c.commit()
        return result

    @router.delete("/{code}",status_code=204)
    def revoke(code:str,owner:str=Depends(content_dependency),authorization:str|None=Header(default=None)):
        enabled()
        if not code_valid(code):raise HTTPException(404,"Gift unavailable")
        with connection() as c:
            lock(c,owner,authorization)
            row=sql(c,"SELECT owner_id,recipient_id FROM wondergift_cards WHERE code=?"+suffix,(code,)).fetchone()
            if not row or row[0]!=owner:raise HTTPException(404,"Gift unavailable")
            if row[1]:raise HTTPException(409,"Gift already received")
            sql(c,"UPDATE wondergift_cards SET revoked=1 WHERE code=?",(code,))
            c.commit()
    return router
