"""Read-only character collection from verified private achievements."""
import os
from fastapi import APIRouter,Depends,HTTPException

CARDS=(
    ("fox","begin",1),
    ("knight","score",5),
    ("princess","score",10),
    ("dragon","dragon",1),
    ("fairy","gift",1),
    ("unicorn","pet",15),
)

def collection(c,sql,owner):
    best=sql(c,"SELECT COALESCE(MAX(score),0) FROM kingdom_best_scores WHERE owner_id=?",(owner,)).fetchone()[0]
    completed=sql(c,"SELECT 1 FROM story_friend_attempts WHERE participant_id=? LIMIT 1",(owner,)).fetchone()
    dragon=sql(c,"SELECT 1 FROM kingdom_items WHERE owner_id=? AND item_id='dragon'",(owner,)).fetchone()
    gift=sql(c,"SELECT 1 FROM wondergift_cards WHERE recipient_id=? AND claimed_at IS NOT NULL LIMIT 1",(owner,)).fetchone()
    pet=sql(c,"SELECT count(*) FROM wonderpet_actions WHERE owner_id=?",(owner,)).fetchone()[0]
    values={"begin":int(bool(completed) or best>0),"score":int(best),"dragon":int(bool(dragon)),
            "gift":int(bool(gift)),"pet":int(pet)}
    cards=[{"id":card,"progress":min(required,values[key]),"required":required,
            "unlocked":values[key]>=required} for card,key,required in CARDS]
    return {"cards":cards,"unlocked":sum(card["unlocked"] for card in cards),"total":len(cards)}

def build_collection_router(*,connection,sql,content_dependency):
    router=APIRouter(prefix="/api/wondercollection")
    @router.get("")
    def get(owner:str=Depends(content_dependency)):
        if os.getenv("ENABLE_WONDERCOLLECTION")!="true" or os.getenv("APP_ENV") not in ("development","preview"):
            raise HTTPException(404,"Not found")
        with connection() as c:
            if not sql(c,"SELECT 1 FROM parent_email_status WHERE owner_id=? AND verified_at IS NOT NULL",(owner,)).fetchone():
                raise HTTPException(403,"Verified parent account required")
            return collection(c,sql,owner)
    return router
