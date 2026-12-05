"""Private family kingdom: deterministic stars and permanent cosmetic unlocks."""
import os
import time
from fastapi import APIRouter, Depends, Header, HTTPException
from auth_transactions import lock_active_parent_session

ITEMS={"garden":2,"fountain":3,"dragon":5}
from story_friend_quest_catalog import CATALOG_IDS
SCHEMA=(
    """CREATE TABLE IF NOT EXISTS kingdom_wallets (
        owner_id TEXT PRIMARY KEY REFERENCES parents(id) ON DELETE CASCADE,
        earned INTEGER NOT NULL DEFAULT 0 CHECK(earned>=0),
        spent INTEGER NOT NULL DEFAULT 0 CHECK(spent>=0 AND spent<=earned)
    )""",
    """CREATE TABLE IF NOT EXISTS kingdom_best_scores (
        owner_id TEXT NOT NULL REFERENCES parents(id) ON DELETE CASCADE,
        catalog_id TEXT NOT NULL, score INTEGER NOT NULL CHECK(score BETWEEN 0 AND 10),
        PRIMARY KEY(owner_id,catalog_id)
    )""",
    """CREATE TABLE IF NOT EXISTS kingdom_items (
        owner_id TEXT NOT NULL REFERENCES parents(id) ON DELETE CASCADE,
        item_id TEXT NOT NULL, PRIMARY KEY(owner_id,item_id)
    )""",
)

def credit_best_score(c,sql,owner,catalog_id,score):
    """Caller holds parent lock and commits with the server-scored attempt."""
    if catalog_id not in CATALOG_IDS or type(score) is not int or not 0<=score<=10:
        raise ValueError("Invalid kingdom award")
    row=sql(c,"SELECT score FROM kingdom_best_scores WHERE owner_id=? AND catalog_id=?",(owner,catalog_id)).fetchone()
    old=row[0] if row else 0
    delta=max(0,score-old)
    if not delta:return 0
    sql(c,"""INSERT INTO kingdom_best_scores(owner_id,catalog_id,score) VALUES(?,?,?)
        ON CONFLICT(owner_id,catalog_id) DO UPDATE SET score=excluded.score""",(owner,catalog_id,score))
    sql(c,"""INSERT INTO kingdom_wallets(owner_id,earned,spent) VALUES(?,?,0)
        ON CONFLICT(owner_id) DO UPDATE SET earned=kingdom_wallets.earned+excluded.earned""",(owner,delta))
    return delta

def state(c,sql,owner):
    row=sql(c,"SELECT earned,spent FROM kingdom_wallets WHERE owner_id=?",(owner,)).fetchone()
    earned,spent=row if row else (0,0)
    owned={r[0] for r in sql(c,"SELECT item_id FROM kingdom_items WHERE owner_id=?",(owner,)).fetchall()}
    return {"earned":earned,"balance":earned-spent,"items":[
        {"id":item,"cost":cost,"unlocked":item in owned} for item,cost in ITEMS.items()]}

def unlock(c,sql,owner,item):
    """Caller holds parent lock; repeat requests never spend twice."""
    if item not in ITEMS:raise HTTPException(404,"Item unavailable")
    if sql(c,"SELECT 1 FROM kingdom_items WHERE owner_id=? AND item_id=?",(owner,item)).fetchone():
        return state(c,sql,owner)
    price=ITEMS[item]
    cursor=sql(c,"UPDATE kingdom_wallets SET spent=spent+? WHERE owner_id=? AND earned-spent>=?",(price,owner,price))
    if cursor.rowcount!=1:raise HTTPException(409,"Not enough stars")
    sql(c,"INSERT INTO kingdom_items(owner_id,item_id) VALUES(?,?)",(owner,item))
    return state(c,sql,owner)

def build_kingdom_router(*,connection,sql,is_pg,content_dependency,session_id):
    router=APIRouter(prefix="/api/kingdom")
    def enabled():
        if os.getenv("ENABLE_MAGIC_KINGDOM")!="true" or os.getenv("APP_ENV") not in ("development","preview"):
            raise HTTPException(404,"Not found")
    def verified(c,owner):
        row=sql(c,"SELECT verified_at FROM parent_email_status WHERE owner_id=?",(owner,)).fetchone()
        if not row or not row[0]:raise HTTPException(403,"Verified parent account required")

    @router.get("")
    def get(owner:str=Depends(content_dependency)):
        enabled()
        with connection() as c:
            verified(c,owner)
            return state(c,sql,owner)

    @router.post("/items/{item_id}")
    def buy(item_id:str,owner:str=Depends(content_dependency),authorization:str|None=Header(default=None)):
        enabled()
        sid=session_id(authorization)
        with connection() as c:
            if not lock_active_parent_session(c,sql,is_pg,owner,sid,int(time.time())):
                raise HTTPException(401,"Invalid session")
            verified(c,owner)
            result=unlock(c,sql,owner,item_id)
            c.commit()
        return result
    return router
