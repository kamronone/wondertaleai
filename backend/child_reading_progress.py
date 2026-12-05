"""Explicit parent-entered child reading progress, not automatic tracking."""
import json
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

MAX_BOOKS_PER_CHILD=100

SCHEMA=(
    "CREATE UNIQUE INDEX IF NOT EXISTS children_owner_id_unique ON children(owner_id,id)",
    "CREATE UNIQUE INDEX IF NOT EXISTS books_owner_id_unique ON books(owner_id,id)",
    """CREATE TABLE IF NOT EXISTS child_reading_progress (
        owner_id TEXT NOT NULL, child_id TEXT NOT NULL, book_id TEXT NOT NULL,
        page INTEGER NOT NULL CHECK(page BETWEEN 1 AND 30),
        updated_at TEXT NOT NULL,
        PRIMARY KEY(owner_id,child_id,book_id),
        FOREIGN KEY(owner_id,child_id) REFERENCES children(owner_id,id) ON DELETE CASCADE,
        FOREIGN KEY(owner_id,book_id) REFERENCES books(owner_id,id) ON DELETE CASCADE
    )""",
)

class ChildProgressIn(BaseModel):
    page: int=Field(strict=True,ge=1,le=30)

def _id(value):
    try:
        return str(uuid.UUID(value))
    except (ValueError,TypeError,AttributeError):
        raise HTTPException(404,"Profile or book not found") from None

def _page_count(raw):
    try:
        pages=json.loads(raw)["pages"]
        if not isinstance(pages,list) or not 1<=len(pages)<=30:
            return None
        if any(not isinstance(p,dict) or not isinstance(p.get("text"),str) or not p["text"].strip() for p in pages):
            return None
        return len(pages)
    except (ValueError,TypeError,KeyError):
        return None

def build_child_progress_router(parent_dependency,connection,sql,is_pg):
    router=APIRouter(prefix="/api/children")

    @router.get("/reading-progress")
    def overview(owner:str=Depends(parent_dependency)):
        with connection() as c:
            if is_pg:
                sql(c,"SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
                sql(c,"SET LOCAL statement_timeout = '5000ms'")
            else:
                c.execute("BEGIN")
            children=sql(c,"SELECT id,nickname FROM children WHERE owner_id=? ORDER BY created_at,id",(owner,)).fetchall()
            rows=sql(c,"""SELECT p.child_id,p.book_id,p.page,b.story FROM child_reading_progress p
                JOIN books b ON b.id=p.book_id AND b.owner_id=p.owner_id
                JOIN children ch ON ch.id=p.child_id AND ch.owner_id=p.owner_id
                WHERE p.owner_id=? ORDER BY p.child_id,p.book_id LIMIT 501""",(owner,)).fetchall()
        if len(children)>5 or len(rows)>500:
            raise HTTPException(409,"Reading records exceed supported limit")
        result={r[0]:{"id":r[0],"nickname":r[1],"books":[]} for r in children}
        for child,book,page,story in rows:
            count=_page_count(story)
            if count is not None and type(page) is int and 1<=page<=count:
                result[child]["books"].append({"book_id":book,"page":page,"page_count":count})
                if len(result[child]["books"])>MAX_BOOKS_PER_CHILD:
                    raise HTTPException(409,"Reading records exceed supported limit")
        return {"children":list(result.values()),"source":"parent_entered"}

    @router.put("/{child_id}/reading-progress/{book_id}")
    def save(child_id:str,book_id:str,body:ChildProgressIn,owner:str=Depends(parent_dependency)):
        child_id,book_id=_id(child_id),_id(book_id)
        with connection() as c:
            if not is_pg:
                c.execute("BEGIN IMMEDIATE")
            lock=" FOR UPDATE" if is_pg else ""
            child=sql(c,"SELECT id FROM children WHERE owner_id=? AND id=?"+lock,(owner,child_id)).fetchone()
            book=sql(c,"SELECT story FROM books WHERE owner_id=? AND id=?"+lock,(owner,book_id)).fetchone()
            if not child or not book:
                raise HTTPException(404,"Profile or book not found")
            count=_page_count(book[0])
            if count is None or body.page>count:
                raise HTTPException(422,"Page outside valid book")
            # The child row lock serializes concurrent inserts for this child.
            # Updates remain possible at the limit; deletion frees a slot.
            existing=sql(c,"SELECT 1 FROM child_reading_progress WHERE owner_id=? AND child_id=? AND book_id=?",
                         (owner,child_id,book_id)).fetchone()
            if not existing:
                total=sql(c,"SELECT COUNT(*) FROM child_reading_progress WHERE owner_id=? AND child_id=?",
                          (owner,child_id)).fetchone()[0]
                if total>=MAX_BOOKS_PER_CHILD:
                    raise HTTPException(409,"Reading records exceed supported limit")
            now=datetime.now(timezone.utc).isoformat()
            sql(c,"""INSERT INTO child_reading_progress(owner_id,child_id,book_id,page,updated_at)
                VALUES(?,?,?,?,?) ON CONFLICT(owner_id,child_id,book_id)
                DO UPDATE SET page=excluded.page,updated_at=excluded.updated_at""",(owner,child_id,book_id,body.page,now))
            c.commit()
        return {"book_id":book_id,"page":body.page,"page_count":count}

    @router.delete("/{child_id}/reading-progress/{book_id}",status_code=204)
    def remove(child_id:str,book_id:str,owner:str=Depends(parent_dependency)):
        child_id,book_id=_id(child_id),_id(book_id)
        with connection() as c:
            sql(c,"DELETE FROM child_reading_progress WHERE owner_id=? AND child_id=? AND book_id=?",(owner,child_id,book_id))
            c.commit()
    return router
