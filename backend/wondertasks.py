"""Optional daily story practice. No streaks, penalties, cash or repeatable currency."""
import os
import time
import uuid
import json
from datetime import datetime, timezone, timedelta
from typing import Literal
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field, StrictInt
from auth_transactions import lock_active_parent_session
from story_friend_quest_catalog import CATALOG, public_questions, title_for

CATALOG_IDS=("three-pigs-v1","red-hood-v1","cinderella-v1","kolobok-v1")
TASK_TZ=timezone(timedelta(hours=5))
MAX_ATTEMPTS=3
PASS_SCORE=2
SCHEMA=(
    """CREATE TABLE IF NOT EXISTS wondertask_attempts (
        owner_id TEXT NOT NULL REFERENCES parents(id) ON DELETE CASCADE,
        day INTEGER NOT NULL, attempt_id TEXT NOT NULL,
        answers TEXT NOT NULL, score INTEGER NOT NULL CHECK(score BETWEEN 0 AND 3),
        PRIMARY KEY(owner_id,day,attempt_id)
    )""",
    """CREATE TABLE IF NOT EXISTS wondertask_badges (
        owner_id TEXT NOT NULL REFERENCES parents(id) ON DELETE CASCADE,
        catalog_id TEXT NOT NULL, earned_day INTEGER NOT NULL,
        PRIMARY KEY(owner_id,catalog_id)
    )""",
)

def day_number(now):
    return datetime.fromtimestamp(now,TASK_TZ).date().toordinal()

def task(day,lang):
    catalog_id=CATALOG_IDS[day%len(CATALOG_IDS)]
    start=(day//len(CATALOG_IDS)*3)%10
    indices=[(start+i)%10 for i in range(3)]
    questions=public_questions(lang,catalog_id)
    return catalog_id,indices,[questions[i] for i in indices]

def snapshot(c,sql,owner,day,lang):
    catalog_id,_,questions=task(day,lang)
    rows=sql(c,"SELECT score FROM wondertask_attempts WHERE owner_id=? AND day=?",(owner,day)).fetchall()
    best=max((row[0] for row in rows),default=0)
    badges={row[0] for row in sql(c,"SELECT catalog_id FROM wondertask_badges WHERE owner_id=?",(owner,)).fetchall()}
    return {"day":day,"catalog_id":catalog_id,"title":title_for(catalog_id,lang),
            "questions":questions,"best":best,"completed":best>=PASS_SCORE,
            "attempts_remaining":max(0,MAX_ATTEMPTS-len(rows)),
            "badges":[{"id":key,"title":title_for(key,lang),"earned":key in badges} for key in CATALOG_IDS]}

def submit(c,sql,owner,day,attempt_id,answers,lang):
    """Caller holds parent lock; award and attempt commit together."""
    if len(answers)!=3 or any(type(a) is not int or not 0<=a<=2 for a in answers):
        raise HTTPException(422,"Invalid answers")
    canonical=json.dumps(answers,separators=(",",":"))
    existing=sql(c,"SELECT answers,score FROM wondertask_attempts WHERE owner_id=? AND day=? AND attempt_id=?",
        (owner,day,attempt_id)).fetchone()
    if existing:
        if existing[0]!=canonical:raise HTTPException(409,"Attempt identifier already used")
        return {"score":existing[1],"task":snapshot(c,sql,owner,day,lang)}
    current=snapshot(c,sql,owner,day,lang)
    if current["completed"] or not current["attempts_remaining"]:
        raise HTTPException(409,"Practice completed or attempt limit reached")
    catalog_id,indices,_=task(day,lang)
    score=sum(a==CATALOG[catalog_id]["rows"][i][3] for a,i in zip(answers,indices))
    sql(c,"INSERT INTO wondertask_attempts(owner_id,day,attempt_id,answers,score) VALUES(?,?,?,?,?)",
        (owner,day,attempt_id,canonical,score))
    if score>=PASS_SCORE:
        sql(c,"INSERT INTO wondertask_badges(owner_id,catalog_id,earned_day) VALUES(?,?,?) ON CONFLICT(owner_id,catalog_id) DO NOTHING",
            (owner,catalog_id,day))
    # Bound per-account attempt history; permanent badges do not depend on attempts.
    sql(c,"DELETE FROM wondertask_attempts WHERE owner_id=? AND day<?",(owner,day-30))
    return {"score":score,"task":snapshot(c,sql,owner,day,lang)}

class Attempt(BaseModel):
    day:StrictInt
    attempt_id:uuid.UUID
    answers:list[StrictInt]=Field(min_length=3,max_length=3)
    language:Literal["ru","uz","en"]="uz"

def build_tasks_router(*,connection,sql,is_pg,content_dependency,session_id):
    router=APIRouter(prefix="/api/wondertasks")
    def enabled():
        if os.getenv("ENABLE_WONDERTASKS")!="true" or os.getenv("APP_ENV") not in ("development","preview"):
            raise HTTPException(404,"Not found")
    def verified(c,owner):
        if not sql(c,"SELECT 1 FROM parent_email_status WHERE owner_id=? AND verified_at IS NOT NULL",(owner,)).fetchone():
            raise HTTPException(403,"Verified parent account required")

    @router.get("")
    def get(language:Literal["ru","uz","en"]="uz",owner:str=Depends(content_dependency)):
        enabled()
        with connection() as c:
            verified(c,owner)
            return snapshot(c,sql,owner,day_number(time.time()),language)

    @router.post("/attempts")
    def practice(body:Attempt,owner:str=Depends(content_dependency),authorization:str|None=Header(default=None)):
        enabled()
        with connection() as c:
            if not lock_active_parent_session(c,sql,is_pg,owner,session_id(authorization),int(time.time())):
                raise HTTPException(401,"Invalid session")
            verified(c,owner)
            day=day_number(time.time())
            if body.day!=day:raise HTTPException(409,"Practice has changed; reload")
            result=submit(c,sql,owner,day,str(body.attempt_id),body.answers,body.language)
            c.commit()
        return result
    return router
