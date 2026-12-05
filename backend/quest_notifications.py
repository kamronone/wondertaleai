"""Opt-in, anonymous result outbox. No child data or selected answer text in Telegram."""
import hmac
import os
import time
import uuid
from typing import Literal
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from auth_transactions import lock_active_parent_session
from telegram_accounts import identity_key, credential_tag, verified
from telegram_miniapp import validate_init_data, TelegramValidationError
from story_friend_quest_catalog import QUEST_ID, CATALOG_IDS, title_for

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS quest_notification_prefs (
        owner_id TEXT PRIMARY KEY REFERENCES telegram_parent_links(owner_id) ON DELETE CASCADE,
        chat_id BIGINT NOT NULL, language TEXT NOT NULL,
        consent_id TEXT NOT NULL, credential_tag TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS quest_notification_outbox (
        id TEXT PRIMARY KEY,
        owner_id TEXT NOT NULL REFERENCES quest_notification_prefs(owner_id) ON DELETE CASCADE,
        quest_code TEXT NOT NULL, participant_id TEXT NOT NULL, attempt_id TEXT NOT NULL,
        consent_id TEXT NOT NULL, score INTEGER NOT NULL CHECK(score BETWEEN 0 AND 10),
        created_at BIGINT NOT NULL, state TEXT NOT NULL CHECK(state IN ('queued','claimed','sent','uncertain','cancelled')),
        FOREIGN KEY(quest_code,participant_id,attempt_id) REFERENCES story_friend_attempts(quest_code,participant_id,attempt_id) ON DELETE CASCADE,
        UNIQUE(quest_code,participant_id,attempt_id)
    )""",
    "CREATE INDEX IF NOT EXISTS quest_notification_queue_idx ON quest_notification_outbox(state,created_at)",
)
MAX_DAILY = 20
TTL = 86400

def enqueue_result(c,sql,owner,code,participant,attempt,score,now):
    pref=sql(c,"SELECT consent_id FROM quest_notification_prefs WHERE owner_id=?",(owner,)).fetchone()
    if not pref:return False
    count=sql(c,"SELECT count(*) FROM quest_notification_outbox WHERE owner_id=? AND created_at>?",
              (owner,now-TTL)).fetchone()[0]
    if count>=MAX_DAILY:return False
    cursor=sql(c,"""INSERT INTO quest_notification_outbox
        (id,owner_id,quest_code,participant_id,attempt_id,consent_id,score,created_at,state)
        SELECT ?,owner_id,?,?,?,?,?,?,'queued' FROM quest_notification_prefs
        WHERE owner_id=? AND consent_id=?
        ON CONFLICT(quest_code,participant_id,attempt_id) DO NOTHING""",
        (str(uuid.uuid4()),code,participant,attempt,pref[0],score,now,owner,pref[0]))
    return cursor.rowcount==1

def format_message(score,language,catalog_id=QUEST_ID):
    if type(score) is not int or not 0<=score<=10:raise ValueError("Invalid score")
    title=title_for(catalog_id,language)
    if language=="ru":return f"✨ Новый результат квеста «{title}»!\n⭐ {score}/10\nПодробности в WonderTale."
    if language=="en":return f"✨ New result for {title}!\n⭐ {score}/10\nSee details in WonderTale."
    return f"✨ {title}: yangi natija!\n⭐ {score}/10\nTafsilotlar WonderTale’da."

class EnableRequest(BaseModel):
    init_data:str=Field(min_length=1,max_length=16384)
    password:str=Field(min_length=12,max_length=128)
    language:Literal["uz","ru","en"]="uz"
    consent:Literal[True]

def build_notification_router(*,connection,sql,is_pg,secret,current_parent,session_id,password_matches,reserve_login):
    router=APIRouter(prefix="/api/quest-notifications")

    def enabled():
        if os.getenv("ENABLE_QUEST_NOTIFICATIONS")!="true" or os.getenv("APP_ENV") not in ("development","preview"):
            raise HTTPException(404,"Not found")

    @router.get("")
    def status(owner:str=Depends(current_parent)):
        enabled()
        with connection() as c:
            row=sql(c,"""SELECT n.credential_tag,p.password_hash FROM quest_notification_prefs n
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
            # Replace consent and clear old unsent events; signed identity is not used to mint a session.
            sql(c,"DELETE FROM quest_notification_prefs WHERE owner_id=?",(owner,))
            sql(c,"INSERT INTO quest_notification_prefs(owner_id,chat_id,language,consent_id,credential_tag) VALUES(?,?,?,?,?)",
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
            sql(c,"DELETE FROM quest_notification_prefs WHERE owner_id=?",(owner,))
            c.commit()
        return {"enabled":False}
    return router

def claim_one(c,sql,is_pg,now):
    if not is_pg:c.execute("BEGIN IMMEDIATE")
    sql(c,"UPDATE quest_notification_outbox SET state='cancelled' WHERE state='queued' AND created_at<?",(now-TTL,))
    suffix=" FOR UPDATE SKIP LOCKED" if is_pg else ""
    row=sql(c,"SELECT id FROM quest_notification_outbox WHERE state='queued' ORDER BY created_at,id LIMIT 1"+suffix).fetchone()
    if not row:return None
    sql(c,"UPDATE quest_notification_outbox SET state='claimed' WHERE id=? AND state='queued'",(row[0],))
    return row[0]

def delivery(c,sql,secret,event_id,now):
    row=sql(c,"""SELECT n.chat_id,n.language,o.score,o.owner_id,p.password_hash,n.credential_tag,l.credential_tag,q.catalog_id,l.telegram_key
       FROM quest_notification_outbox o JOIN quest_notification_prefs n ON n.owner_id=o.owner_id
       JOIN telegram_parent_links l ON l.owner_id=o.owner_id JOIN parents p ON p.id=o.owner_id
       JOIN story_friend_quests q ON q.code=o.quest_code
       WHERE o.id=? AND o.state='claimed' AND o.consent_id=n.consent_id
       AND q.owner_id=o.owner_id AND q.revoked=0 AND q.expires_at>? AND o.created_at>=?""",(event_id,now,now-TTL)).fetchone()
    if not row:return None
    tag=credential_tag(secret,row[3],row[4])
    if not hmac.compare_digest(tag,row[5]) or not hmac.compare_digest(tag,row[6]) or not verified(c,sql,row[3]):
        return None
    if not hmac.compare_digest(row[8],identity_key(secret,row[0])):return None
    if row[7] not in CATALOG_IDS:return None
    return {"chat_id":row[0],"text":format_message(row[2],row[1],row[7])}
