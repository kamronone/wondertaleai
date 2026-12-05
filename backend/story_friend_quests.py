"""Private, adult-account friend quest pilot. No child names, photos, or free text."""
import json
import os
import re
import secrets
import time
import uuid
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field, StrictInt
from typing import Literal
from auth_transactions import lock_active_parent_session
from telegram_miniapp import quest_deep_link
from story_friend_quest_catalog import CATALOG, CATALOG_IDS, title_for, public_questions, score_answers

QUEST_TTL = 7 * 86400
MAX_ACTIVE = 10
MAX_ATTEMPTS = 5
MAX_QUEST_ATTEMPTS = 500
SCHEMA = (
    """CREATE TABLE IF NOT EXISTS story_friend_quests (
        code TEXT PRIMARY KEY, owner_id TEXT NOT NULL REFERENCES parents(id) ON DELETE CASCADE,
        catalog_id TEXT NOT NULL, created_at BIGINT NOT NULL, expires_at BIGINT NOT NULL,
        revoked INTEGER NOT NULL DEFAULT 0 CHECK(revoked IN (0,1))
    )""",
    "CREATE INDEX IF NOT EXISTS story_friend_quests_owner_idx ON story_friend_quests(owner_id,expires_at)",
    """CREATE TABLE IF NOT EXISTS story_friend_attempts (
        quest_code TEXT NOT NULL REFERENCES story_friend_quests(code) ON DELETE CASCADE,
        participant_id TEXT NOT NULL REFERENCES parents(id) ON DELETE CASCADE,
        attempt_id TEXT NOT NULL, score INTEGER NOT NULL CHECK(score BETWEEN 0 AND 10),
        answer_json TEXT NOT NULL, share_answers INTEGER NOT NULL CHECK(share_answers IN (0,1)),
        created_at BIGINT NOT NULL,
        PRIMARY KEY(quest_code,participant_id,attempt_id)
    )""",
)

class CreateQuest(BaseModel):
    catalog_id: Literal["three-pigs-v1","red-hood-v1","cinderella-v1","kolobok-v1"]
    confirm_share: Literal[True]

class SubmitAttempt(BaseModel):
    attempt_id: uuid.UUID
    answers: list[StrictInt] = Field(min_length=10, max_length=10)
    share_answers: bool = False
    confirm_participation: Literal[True]

def build_story_quests_router(*, connection, sql, is_pg, current_parent, session_id, content_dependency=None):
    require_content = content_dependency or current_parent
    router = APIRouter(prefix="/api/story-quests")
    suffix = " FOR UPDATE" if is_pg else ""

    def enabled():
        if os.getenv("ENABLE_STORY_QUESTS") != "true" or os.getenv("APP_ENV") not in ("development","preview"):
            raise HTTPException(404, "Not found")

    def bot_name():
        username = os.getenv("TELEGRAM_BOT_USERNAME", "")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{4,31}", username):
            raise HTTPException(503, "Quest sharing not configured")
        return username

    def verified(c, owner):
        row = sql(c, "SELECT verified_at FROM parent_email_status WHERE owner_id=?", (owner,)).fetchone()
        if not row or not row[0]:
            raise HTTPException(403, "Verified parent account required")

    def lock_actor(c, owner, sid):
        if not lock_active_parent_session(c, sql, is_pg, owner, sid, int(time.time())):
            raise HTTPException(401, "Invalid session")
        verified(c, owner)

    def quest(c, code, *, lock=False, active=True):
        if not re.fullmatch(r"[A-Za-z0-9_-]{32}", code):
            raise HTTPException(404, "Quest unavailable")
        row = sql(c, "SELECT owner_id,catalog_id,created_at,expires_at,revoked FROM story_friend_quests WHERE code=?" +
                  (suffix if lock else ""), (code,)).fetchone()
        if not row or row[1] not in CATALOG_IDS or (active and (row[4] or row[3] <= int(time.time()))):
            raise HTTPException(404, "Quest unavailable")
        return row

    def result(score, used):
        return {"score": score, "total": 10, "stars": score, "treasure_unlocked": score == 10,
                "attempts_remaining": max(0, MAX_ATTEMPTS - used)}

    @router.get("/catalog")
    def catalog(language: Literal["ru","uz","en"]="uz", owner: str=Depends(current_parent)):
        enabled()
        with connection() as c:
            verified(c, owner)
        return [{"id": item, "title": title_for(item,language), "question_count": 10} for item in CATALOG]

    @router.post("", status_code=201)
    def create(body: CreateQuest, owner: str=Depends(require_content), authorization: str|None=Header(default=None)):
        enabled()
        username = bot_name()
        sid = session_id(authorization)
        now = int(time.time())
        code = secrets.token_urlsafe(24)
        with connection() as c:
            lock_actor(c, owner, sid)
            count = sql(c, "SELECT count(*) FROM story_friend_quests WHERE owner_id=? AND revoked=0 AND expires_at>?",
                        (owner, now)).fetchone()[0]
            # Bound creation even if the account repeatedly revokes links.
            recent = sql(c, "SELECT count(*) FROM story_friend_quests WHERE owner_id=? AND created_at>?",
                         (owner, now-86400)).fetchone()[0]
            if count >= MAX_ACTIVE or recent >= 20:
                raise HTTPException(429, "Quest limit reached")
            sql(c, "INSERT INTO story_friend_quests(code,owner_id,catalog_id,created_at,expires_at) VALUES(?,?,?,?,?)",
                (code, owner, body.catalog_id, now, now+QUEST_TTL))
            c.commit()
        return {"code": code, "catalog_id": body.catalog_id, "expires_at": now+QUEST_TTL,
                "share_url": quest_deep_link(username, code)}

    @router.get("/mine")
    def mine(owner: str=Depends(current_parent)):
        enabled()
        username = bot_name()
        with connection() as c:
            verified(c, owner)
            rows = sql(c, """SELECT q.code,q.catalog_id,q.expires_at,
                (SELECT count(*) FROM story_friend_attempts a WHERE a.quest_code=q.code)
                FROM story_friend_quests q WHERE q.owner_id=? AND q.revoked=0 AND q.expires_at>?
                ORDER BY q.created_at DESC LIMIT 10""", (owner,int(time.time()))).fetchall()
        return [{"code": r[0], "catalog_id":r[1], "expires_at":r[2], "attempt_count":r[3],
                 "share_url":quest_deep_link(username,r[0])} for r in rows]

    @router.get("/{code}")
    def get_quest(code: str, language: Literal["ru","uz","en"]="uz", owner: str=Depends(require_content)):
        enabled()
        with connection() as c:
            verified(c, owner)
            row = quest(c, code)
            used = sql(c, "SELECT count(*) FROM story_friend_attempts WHERE quest_code=? AND participant_id=?",
                       (code, owner)).fetchone()[0]
        return {"title":title_for(row[1],language), "questions":public_questions(language,row[1]),
                "attempts_remaining":max(0,MAX_ATTEMPTS-used)}

    @router.post("/{code}/attempts")
    def submit(code: str, body: SubmitAttempt, owner: str=Depends(require_content),
               authorization: str|None=Header(default=None)):
        enabled()
        sid = session_id(authorization)
        attempt_id = str(body.attempt_id)
        canonical = json.dumps(body.answers, separators=(",",":"))
        share = int(body.share_answers)
        with connection() as c:
            lock_actor(c, owner, sid)
            quest_row = quest(c, code, lock=True)
            try:
                score = score_answers(body.answers,quest_row[1])
            except ValueError:
                raise HTTPException(422, "Invalid answers") from None
            existing = sql(c, """SELECT score,answer_json,share_answers FROM story_friend_attempts
                WHERE quest_code=? AND participant_id=? AND attempt_id=?""", (code,owner,attempt_id)).fetchone()
            used = sql(c, "SELECT count(*) FROM story_friend_attempts WHERE quest_code=? AND participant_id=?",
                       (code,owner)).fetchone()[0]
            if existing:
                if existing[1] != canonical or existing[2] != share:
                    raise HTTPException(409, "Attempt identifier already used")
                return result(existing[0], used)
            total = sql(c, "SELECT count(*) FROM story_friend_attempts WHERE quest_code=?", (code,)).fetchone()[0]
            if used >= MAX_ATTEMPTS or total >= MAX_QUEST_ATTEMPTS:
                raise HTTPException(429, "Attempt limit reached")
            sql(c, """INSERT INTO story_friend_attempts
                (quest_code,participant_id,attempt_id,score,answer_json,share_answers,created_at)
                VALUES(?,?,?,?,?,?,?)""", (code,owner,attempt_id,score,canonical,share,int(time.time())))
            if os.getenv("ENABLE_MAGIC_KINGDOM")=="true":
                from magic_kingdom import credit_best_score
                credit_best_score(c,sql,owner,quest_row[1],score)
            if os.getenv("ENABLE_QUEST_NOTIFICATIONS")=="true" and quest_row[0]!=owner:
                from quest_notifications import enqueue_result
                enqueue_result(c,sql,quest_row[0],code,owner,attempt_id,score,int(time.time()))
            c.commit()
        return result(score, used+1)

    @router.get("/{code}/results")
    def results(code: str, owner: str=Depends(current_parent)):
        enabled()
        with connection() as c:
            verified(c, owner)
            row = quest(c, code)
            if row[0] != owner:
                raise HTTPException(404, "Quest unavailable")
            attempts = sql(c, """SELECT score,answer_json,share_answers FROM story_friend_attempts
                WHERE quest_code=? ORDER BY created_at,attempt_id LIMIT 500""", (code,)).fetchall()
        # Participants remain unnamed. Exact selected options are shown only with opt-in.
        return {"attempt_count":len(attempts), "attempts":[
            {"score":r[0],"total":10,"selected_options":json.loads(r[1]) if r[2] else None}
            for r in attempts]}

    @router.delete("/{code}", status_code=204)
    def revoke(code: str, owner: str=Depends(current_parent), authorization: str|None=Header(default=None)):
        enabled()
        sid = session_id(authorization)
        with connection() as c:
            lock_actor(c, owner, sid)
            row = quest(c, code, lock=True, active=False)
            if row[0] != owner:
                raise HTTPException(404, "Quest unavailable")
            sql(c, "UPDATE story_friend_quests SET revoked=1 WHERE code=?", (code,))
            sql(c, "DELETE FROM story_friend_attempts WHERE quest_code=?", (code,))
            c.commit()

    return router
