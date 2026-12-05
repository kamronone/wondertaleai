"""Preview-only adult announcements. Separate consent, bounded campaigns, explicit queue."""
import hmac
import os
import time
import uuid
from typing import Literal
from fastapi import APIRouter,Depends,Header,HTTPException
from pydantic import BaseModel,Field,StrictInt
from auth_transactions import lock_active_parent_session
from telegram_accounts import identity_key,credential_tag,verified
from telegram_miniapp import validate_init_data,TelegramValidationError

MAX_RECIPIENTS=100
TTL=86400
SCHEMA=(
    """CREATE TABLE IF NOT EXISTS telegram_news_prefs (
        owner_id TEXT PRIMARY KEY REFERENCES telegram_parent_links(owner_id) ON DELETE CASCADE,
        chat_id BIGINT NOT NULL, language TEXT NOT NULL CHECK(language IN ('uz','ru','en')),
        consent_id TEXT NOT NULL, credential_tag TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS telegram_news_campaigns (
        id TEXT PRIMARY KEY, actor_id TEXT NOT NULL REFERENCES parents(id) ON DELETE CASCADE,
        text TEXT NOT NULL, audience TEXT NOT NULL, created_at BIGINT NOT NULL,
        cancelled INTEGER NOT NULL DEFAULT 0 CHECK(cancelled IN (0,1))
    )""",
    """CREATE TABLE IF NOT EXISTS telegram_news_deliveries (
        campaign_id TEXT NOT NULL REFERENCES telegram_news_campaigns(id) ON DELETE CASCADE,
        owner_id TEXT NOT NULL REFERENCES parents(id) ON DELETE CASCADE,
        consent_id TEXT NOT NULL, state TEXT NOT NULL CHECK(state IN ('queued','claimed','sent','uncertain','cancelled')),
        PRIMARY KEY(campaign_id,owner_id)
    )""",
    "CREATE INDEX IF NOT EXISTS telegram_news_queue_idx ON telegram_news_deliveries(state,campaign_id)",
)

def cancel_queued_deliveries(c,sql,owner):
    """Cancel only unsent work; a claimed event may already be in flight."""
    return sql(c,"UPDATE telegram_news_deliveries SET state='cancelled' WHERE owner_id=? AND state='queued'",(owner,)).rowcount

class EnableRequest(BaseModel):
    init_data:str=Field(min_length=1,max_length=16384)
    password:str=Field(min_length=12,max_length=128)
    language:Literal["uz","ru","en"]="uz"
    consent:Literal[True]

def build_news_consent_router(*,connection,sql,is_pg,secret,current_parent,session_id,password_matches,reserve_login):
    router=APIRouter(prefix="/api/telegram-news")

    def enabled():
        if os.getenv("ENABLE_TELEGRAM_BROADCASTS")!="true" or os.getenv("APP_ENV") not in ("preview",):
            raise HTTPException(404,"Not found")

    @router.get("")
    def status(owner:str=Depends(current_parent)):
        enabled()
        with connection() as c:
            row=sql(c,"""SELECT n.credential_tag,p.password_hash FROM telegram_news_prefs n
                JOIN parents p ON p.id=n.owner_id WHERE n.owner_id=?""",(owner,)).fetchone()
        return {"enabled":bool(row and hmac.compare_digest(row[0],credential_tag(secret,owner,row[1])))}

    @router.post("")
    def enable(body:EnableRequest,owner:str=Depends(current_parent),authorization:str|None=Header(default=None)):
        enabled()
        try:
            proof=validate_init_data(body.init_data,os.getenv("TELEGRAM_BOT_TOKEN",""))
        except TelegramValidationError:
            raise HTTPException(401,"Invalid Telegram session") from None
        sid=session_id(authorization)
        with connection() as c:
            row=sql(c,"SELECT email,password_hash FROM parents WHERE id=?",(owner,)).fetchone()
        if not row:raise HTTPException(401,"Invalid account")
        if reserve_login(row[0]) is None:raise HTTPException(429,"Too many attempts")
        if not password_matches(body.password,row[1]):raise HTTPException(403,"Invalid password")
        with connection() as c:
            if not lock_active_parent_session(c,sql,is_pg,owner,sid,int(time.time())):
                raise HTTPException(401,"Invalid session")
            parent=sql(c,"SELECT password_hash FROM parents WHERE id=?",(owner,)).fetchone()
            tag=credential_tag(secret,owner,row[1])
            link=sql(c,"SELECT telegram_key,credential_tag FROM telegram_parent_links WHERE owner_id=?",(owner,)).fetchone()
            if (not parent or not hmac.compare_digest(parent[0],row[1]) or not verified(c,sql,owner)
                or not link or not hmac.compare_digest(link[0],identity_key(secret,proof.user_id))
                or not hmac.compare_digest(link[1],tag) or proof.auth_date<int(time.time())-300):
                raise HTTPException(403,"Active Telegram link required")
            # Separate explicit announcement consent; old queued recipients fail the consent check.
            cancel_queued_deliveries(c,sql,owner)
            sql(c,"DELETE FROM telegram_news_prefs WHERE owner_id=?",(owner,))
            sql(c,"INSERT INTO telegram_news_prefs(owner_id,chat_id,language,consent_id,credential_tag) VALUES(?,?,?,?,?)",
                (owner,proof.user_id,body.language,str(uuid.uuid4()),tag))
            c.commit()
        return {"enabled":True}

    @router.delete("")
    def disable(owner:str=Depends(current_parent),authorization:str|None=Header(default=None)):
        enabled()
        sid=session_id(authorization)
        with connection() as c:
            if not lock_active_parent_session(c,sql,is_pg,owner,sid,int(time.time())):
                raise HTTPException(401,"Invalid session")
            cancel_queued_deliveries(c,sql,owner)
            sql(c,"DELETE FROM telegram_news_prefs WHERE owner_id=?",(owner,))
            c.commit()
        return {"enabled":False}
    return router


def audience_rows(c,sql,secret,audience):
    query="""SELECT n.owner_id,n.consent_id,n.credential_tag,l.credential_tag,p.password_hash,n.chat_id,l.telegram_key
        FROM telegram_news_prefs n JOIN telegram_parent_links l ON l.owner_id=n.owner_id
        JOIN parents p ON p.id=n.owner_id JOIN parent_email_status v ON v.owner_id=n.owner_id
        WHERE v.verified_at IS NOT NULL"""
    params=()
    if audience!="all":query+=" AND n.language=?";params=(audience,)
    rows=sql(c,query+" ORDER BY n.owner_id LIMIT 1001",params).fetchall()
    if len(rows)>1000:raise HTTPException(409,"Audience exceeds preview scan limit")
    eligible=[]
    for owner,consent,tag,linked_tag,password,chat_id,telegram_key in rows:
        expected=credential_tag(secret,owner,password)
        if hmac.compare_digest(tag,expected) and hmac.compare_digest(linked_tag,expected) and hmac.compare_digest(telegram_key,identity_key(secret,chat_id)):
            eligible.append((owner,consent))
    return eligible

class Campaign(BaseModel):
    request_id:uuid.UUID
    text:str=Field(min_length=1,max_length=1000)
    audience:Literal["all","uz","ru","en"]
    expected_count:StrictInt=Field(ge=1,le=MAX_RECIPIENTS)
    confirm:Literal[True]

def build_news_admin_router(*,connection,sql,secret,current_parent,admin_dependency,session_id):
    router=APIRouter(prefix="/api/admin/telegram/broadcasts")
    def gate(admin):
        if admin is not True:raise HTTPException(403,"Admin access required")
        if os.getenv("APP_ENV")!="preview" or os.getenv("ENABLE_TELEGRAM_BROADCASTS")!="true":
            raise HTTPException(404,"Not found")
    @router.get("/audience")
    def audience(audience:Literal["all","uz","ru","en"]="all",admin=Depends(admin_dependency)):
        gate(admin)
        with connection() as c:
            rows=audience_rows(c,sql,secret,audience)
        return {"count":len(rows),"limit":MAX_RECIPIENTS}

    @router.get("")
    def history(admin=Depends(admin_dependency)):
        gate(admin)
        with connection() as c:
            rows=sql(c,"""SELECT b.id,b.audience,b.created_at,b.cancelled,
                COUNT(d.owner_id),COALESCE(SUM(CASE WHEN d.state='sent' THEN 1 ELSE 0 END),0),
                COALESCE(SUM(CASE WHEN d.state='queued' THEN 1 ELSE 0 END),0),
                COALESCE(SUM(CASE WHEN d.state='uncertain' THEN 1 ELSE 0 END),0),
                COALESCE(SUM(CASE WHEN d.state='claimed' THEN 1 ELSE 0 END),0)
                FROM telegram_news_campaigns b LEFT JOIN telegram_news_deliveries d ON d.campaign_id=b.id
                GROUP BY b.id,b.audience,b.created_at,b.cancelled ORDER BY b.created_at DESC LIMIT 20""").fetchall()
        return [{"id":r[0],"audience":r[1],"created_at":r[2],"cancelled":bool(r[3]),"total":r[4],"sent":r[5],"queued":r[6],"uncertain":r[7],"claimed":r[8]} for r in rows]

    @router.post("",status_code=201)
    def create(body:Campaign,owner:str=Depends(current_parent),admin=Depends(admin_dependency),authorization:str|None=Header(default=None)):
        gate(admin)
        text=body.text.strip()
        if not text:raise HTTPException(422,"Empty message")
        now=int(time.time())
        cid=str(body.request_id)
        sid=session_id(authorization)
        with connection() as c:
            if not lock_active_parent_session(c,sql,True,owner,sid,now):raise HTTPException(401,"Invalid session")
            # Global campaign serialization, independent of which admin submits.
            sql(c,"SELECT pg_advisory_xact_lock(781953214)")
            row=sql(c,"SELECT actor_id,text,audience FROM telegram_news_campaigns WHERE id=?",(cid,)).fetchone()
            if row:
                if tuple(row)!=(owner,text,body.audience):raise HTTPException(409,"Request identifier already used")
                return {"id":cid}
            if sql(c,"SELECT 1 FROM telegram_news_campaigns WHERE created_at>? LIMIT 1",(now-TTL,)).fetchone():
                raise HTTPException(429,"One preview campaign per day")
            rows=audience_rows(c,sql,secret,body.audience)
            if len(rows)!=body.expected_count or not 1<=len(rows)<=MAX_RECIPIENTS:
                raise HTTPException(409,"Audience changed; confirm again")
            sql(c,"INSERT INTO telegram_news_campaigns(id,actor_id,text,audience,created_at) VALUES(?,?,?,?,?)",(cid,owner,text,body.audience,now))
            for recipient,consent in rows:
                sql(c,"INSERT INTO telegram_news_deliveries(campaign_id,owner_id,consent_id,state) VALUES(?,?,?,'queued')",(cid,recipient,consent))
            c.commit()
        return {"id":cid}

    @router.post("/{campaign_id}/cancel")
    def cancel(campaign_id:uuid.UUID,owner:str=Depends(current_parent),admin=Depends(admin_dependency),authorization:str|None=Header(default=None)):
        gate(admin)
        with connection() as c:
            if not lock_active_parent_session(c,sql,True,owner,session_id(authorization),int(time.time())):raise HTTPException(401,"Invalid session")
            if sql(c,"UPDATE telegram_news_campaigns SET cancelled=1 WHERE id=?",(str(campaign_id),)).rowcount!=1:
                raise HTTPException(404,"Campaign unavailable")
            sql(c,"UPDATE telegram_news_deliveries SET state='cancelled' WHERE campaign_id=? AND state='queued'",(str(campaign_id),))
            c.commit()
        return {"cancelled":True}
    return router

def claim_delivery(c,sql,now):
    sql(c,"""UPDATE telegram_news_deliveries SET state='cancelled' WHERE state='queued'
        AND campaign_id IN (SELECT id FROM telegram_news_campaigns WHERE cancelled=1 OR created_at<?)""",(now-TTL,))
    row=sql(c,"""SELECT d.campaign_id,d.owner_id FROM telegram_news_deliveries d
        JOIN telegram_news_campaigns b ON b.id=d.campaign_id
        WHERE d.state='queued' AND b.cancelled=0 AND b.created_at>=?
        ORDER BY b.created_at,d.owner_id LIMIT 1 FOR UPDATE OF d SKIP LOCKED""",(now-TTL,)).fetchone()
    if row:
        sql(c,"UPDATE telegram_news_deliveries SET state='claimed' WHERE campaign_id=? AND owner_id=?",tuple(row))
    return tuple(row) if row else None

def delivery_payload(c,sql,secret,event,now):
    row=sql(c,"""SELECT n.chat_id,b.text,n.credential_tag,l.credential_tag,p.password_hash,n.language,l.telegram_key
        FROM telegram_news_deliveries d JOIN telegram_news_campaigns b ON b.id=d.campaign_id
        JOIN telegram_news_prefs n ON n.owner_id=d.owner_id AND n.consent_id=d.consent_id
        JOIN telegram_parent_links l ON l.owner_id=d.owner_id JOIN parents p ON p.id=d.owner_id
        JOIN parent_email_status v ON v.owner_id=d.owner_id
        WHERE d.campaign_id=? AND d.owner_id=? AND d.state='claimed' AND b.cancelled=0
        AND b.created_at>=? AND v.verified_at IS NOT NULL""",(*event,now-TTL)).fetchone()
    if not row:return None
    expected=credential_tag(secret,event[1],row[4])
    if not hmac.compare_digest(row[2],expected) or not hmac.compare_digest(row[3],expected) or not hmac.compare_digest(row[6],identity_key(secret,row[0])):return None
    footer={"ru":"Отписка: Профиль → Новости Telegram.","uz":"Obunani bekor qiliş: Profil → Telegram yangiliklari.","en":"Unsubscribe: Profile → Telegram news."}[row[5]]
    return {"chat_id":row[0],"text":row[1]+"\n\n"+footer,"link_preview_options":{"is_disabled":True}}
