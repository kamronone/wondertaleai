"""Optional private dragon: finite milestones, no hunger, decay, streaks or payments."""
import os
import time
import uuid
from typing import Literal
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from auth_transactions import lock_active_parent_session

ACTIONS=("feed","pet","play")
ACCESSORIES={"none":0,"scarf":5,"crown":10,"star":15}
MAX_PER_ACTION=5
SCHEMA=(
    """CREATE TABLE IF NOT EXISTS wonderpet_actions (
        owner_id TEXT NOT NULL REFERENCES parents(id) ON DELETE CASCADE,
        action_id TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('feed','pet','play')),
        PRIMARY KEY(owner_id,action_id)
    )""",
    """CREATE TABLE IF NOT EXISTS wonderpet_style (
        owner_id TEXT PRIMARY KEY REFERENCES parents(id) ON DELETE CASCADE,
        accessory TEXT NOT NULL CHECK(accessory IN ('none','scarf','crown','star'))
    )""",
)

def require_dragon(c,sql,owner):
    if not sql(c,"SELECT 1 FROM kingdom_items WHERE owner_id=? AND item_id='dragon'",(owner,)).fetchone():
        raise HTTPException(403,"Unlock the dragon first")
    if not sql(c,"SELECT 1 FROM parent_email_status WHERE owner_id=? AND verified_at IS NOT NULL",(owner,)).fetchone():
        raise HTTPException(403,"Verified account required")

def state(c,sql,owner):
    counts={kind:0 for kind in ACTIONS}
    for kind,count in sql(c,"SELECT kind,count(*) FROM wonderpet_actions WHERE owner_id=? GROUP BY kind",(owner,)).fetchall():
        counts[kind]=count
    xp=sum(counts.values())
    row=sql(c,"SELECT accessory FROM wonderpet_style WHERE owner_id=?",(owner,)).fetchone()
    accessory=row[0] if row and ACCESSORIES.get(row[0],16)<=xp else "none"
    return {"xp":xp,"level":1+xp//5,"counts":counts,"accessory":accessory,
            "accessories":[{"id":key,"required_xp":value,"unlocked":xp>=value} for key,value in ACCESSORIES.items()]}

def interact(c,sql,owner,kind,action_id):
    """Caller holds parent lock. Replay or exhausted milestone never adds XP."""
    if kind not in ACTIONS:raise HTTPException(422,"Unknown action")
    existing=sql(c,"SELECT kind FROM wonderpet_actions WHERE owner_id=? AND action_id=?",(owner,action_id)).fetchone()
    if existing:
        if existing[0]!=kind:raise HTTPException(409,"Action identifier already used")
        return state(c,sql,owner)
    count=sql(c,"SELECT count(*) FROM wonderpet_actions WHERE owner_id=? AND kind=?",(owner,kind)).fetchone()[0]
    if count<MAX_PER_ACTION:
        sql(c,"INSERT INTO wonderpet_actions(owner_id,action_id,kind) VALUES(?,?,?)",(owner,action_id,kind))
    return state(c,sql,owner)

def equip(c,sql,owner,accessory):
    snapshot=state(c,sql,owner)
    if accessory not in ACCESSORIES or ACCESSORIES[accessory]>snapshot["xp"]:
        raise HTTPException(409,"Accessory locked")
    sql(c,"""INSERT INTO wonderpet_style(owner_id,accessory) VALUES(?,?)
        ON CONFLICT(owner_id) DO UPDATE SET accessory=excluded.accessory""",(owner,accessory))
    return state(c,sql,owner)

class Interact(BaseModel):
    action_id:uuid.UUID
    kind:Literal["feed","pet","play"]

class Equip(BaseModel):
    accessory:Literal["none","scarf","crown","star"]

def build_pet_router(*,connection,sql,is_pg,content_dependency,session_id):
    router=APIRouter(prefix="/api/wonderpet")
    def enabled():
        if os.getenv("ENABLE_WONDERPET")!="true" or os.getenv("APP_ENV") not in ("development","preview"):
            raise HTTPException(404,"Not found")
    def lock(c,owner,authorization):
        if not lock_active_parent_session(c,sql,is_pg,owner,session_id(authorization),int(time.time())):
            raise HTTPException(401,"Invalid session")
        require_dragon(c,sql,owner)

    @router.get("")
    def get(owner:str=Depends(content_dependency)):
        enabled()
        with connection() as c:
            require_dragon(c,sql,owner)
            return state(c,sql,owner)

    @router.post("/interact")
    def action(body:Interact,owner:str=Depends(content_dependency),authorization:str|None=Header(default=None)):
        enabled()
        with connection() as c:
            lock(c,owner,authorization)
            result=interact(c,sql,owner,body.kind,str(body.action_id))
            c.commit()
            return result

    @router.put("/accessory")
    def style(body:Equip,owner:str=Depends(content_dependency),authorization:str|None=Header(default=None)):
        enabled()
        with connection() as c:
            lock(c,owner,authorization)
            result=equip(c,sql,owner,body.accessory)
            c.commit()
            return result
    return router
