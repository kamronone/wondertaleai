"""Experimental one-shot private illustration worker; never starts itself.

The operator must explicitly inject the content gates and renderer.
The optional OpenAI adapter is not started by this module. A reservation is never
automatically refunded or retried after the renderer can have been called.
"""
import os
import json
import uuid
from datetime import datetime, timezone
from typing import Callable

from illustration_planning import illustration_brief,plan_story_illustrations
import secure_main as db

def _cap(name:str)->int:
    try:
        return max(0,min(10,int(os.getenv(name,"0"))))
    except (TypeError,ValueError):
        return 0

def _now()->str:
    return datetime.now(timezone.utc).isoformat()

def _finish(job_id:str,state:str)->None:
    with db.connection() as c:
        now=_now()
        changed=db.sql(c,"UPDATE illustration_jobs SET status=?,completed_at=? WHERE id=? AND status='processing'",
               (state,now,job_id))
        if changed.rowcount==1:
            db.sql(c,"INSERT INTO illustration_job_events(id,job_id,event,created_at) VALUES(?,?,?,?)",
                   (uuid.uuid4().hex,job_id,state,now))
        c.commit()

def illustration_emergency_paused(connection=None)->bool:
    """Persistent operator kill switch; unreadable control fails closed."""
    if os.getenv("ILLUSTRATION_EMERGENCY_STOP","false").lower()=="true":
        return True
    try:
        if connection is not None:
            row=db.sql(connection,"SELECT paused FROM illustration_runtime_control WHERE singleton=1").fetchone()
        else:
            with db.connection() as c:
                row=db.sql(c,"SELECT paused FROM illustration_runtime_control WHERE singleton=1").fetchone()
        return row is None or row[0]!=0
    except Exception:
        return True


def illustration_attempt_snapshot()->dict:
    """Internal-only operational counters, never actual provider charges.

    Returns no parent emails, child text, prompts, book IDs or image bytes.
    """
    day=datetime.now(timezone.utc).date().isoformat()
    with db.connection() as c:
        global_row=db.sql(c,"SELECT used FROM illustration_daily_quota WHERE day=?",(day,)).fetchone()
        jobs=db.sql(c,"SELECT status,COUNT(*) FROM illustration_jobs GROUP BY status").fetchall()
    return {"day":day,"paused":illustration_emergency_paused(),
            "reserved_attempts_today":int(global_row[0]) if global_row else 0,
            "job_counts":{str(status):int(count) for status,count in jobs}}


def private_storyboard_prompt(book_id:str,owner:str,page_number:int,style:str)->str:
    """Read only the authenticated owner's book and select a curated prompt.

    Private chapters are used in-process only. Never forward their text, names,
    emails or account identifiers to the renderer or image moderator.
    """
    with db.connection() as c:
        row=db.sql(c,"SELECT story FROM books WHERE id=? AND owner_id=?",(book_id,owner)).fetchone()
    if not row:
        raise ValueError("Private book is unavailable")
    try:
        story=json.loads(row[0])
        pages=story["pages"]
        if not isinstance(pages,list) or not 1<=page_number<=len(pages)<=20:
            raise ValueError("Invalid private story pages")
        if len(pages) not in (8,12,20):
            # Legacy book formats retain their original safe generic illustration.
            return illustration_brief(book_id,page_number,style).prompt
        if any(not isinstance(page,dict) or page.get("number")!=index+1
               or not isinstance(page.get("text"),str)
               for index,page in enumerate(pages)):
            raise ValueError("Untrusted chapter format")
        chapters=[page["text"] for page in pages]
        planned=plan_story_illustrations(book_id,chapters,style)
        return planned[page_number-1].prompt
    except (ValueError,TypeError,KeyError,IndexError) as exc:
        raise ValueError("Invalid private story format") from exc



def _processing_job_authorized(job_id:str,owner:str,book_id:str)->bool:
    """Recheck the exact claimed job, not only the current consent flag.

    Revocation may mark a processing job needs_review even if the parent
    grants consent again. A deleted book, removed pilot permission or stopped
    worker must not initiate a new provider request. This check narrows, but
    cannot eliminate, the race with a concurrent change after the transaction.
    Never hold a database lock across an external provider request.
    """
    if (os.getenv("ENABLE_AI_ILLUSTRATIONS","false").lower()!="true"
            or os.getenv("ENABLE_AI_ILLUSTRATIONS_WORKER","false").lower()!="true"):
        return False
    try:
        with db.connection() as c:
            if illustration_emergency_paused(c):
                return False
            row=db.sql(c,(
                "SELECT p.email FROM illustration_jobs j "
                "JOIN parents p ON p.id=j.owner_id "
                "JOIN books b ON b.id=j.book_id AND b.owner_id=j.owner_id "
                "WHERE j.id=? AND j.owner_id=? AND j.book_id=? AND j.status='processing'"
            ),(job_id,owner,book_id)).fetchone()
            allowed={e.strip().lower() for e in os.getenv("AI_ALLOWED_EMAILS","").split(",") if e.strip()}
            return bool(row and row[0].lower() in allowed and db.illustration_consent_active(owner,c))
    except Exception:
        return False


def process_one_illustration_job(
    *,renderer:Callable[[str],bytes],moderator:Callable[[str],bool],
    image_moderator:Callable[[bytes],bool],
)->str|None:
    """Claim at most one job and produce a moderated, private PNG.

    Pass only trusted functions; neither is called while transactions are held.
    All failures after reservation are terminal needs_review, because a
    provider might have charged before the process crashed.
    """
    if os.getenv("ENABLE_AI_ILLUSTRATIONS","false").lower()!="true":
        raise RuntimeError("Illustrations disabled")
    if os.getenv("ENABLE_AI_ILLUSTRATIONS_WORKER","false").lower()!="true":
        raise RuntimeError("Illustration worker disabled")
    if illustration_emergency_paused():
        raise RuntimeError("Illustration emergency stop is active")
    if not callable(renderer) or not callable(moderator) or not callable(image_moderator):
        raise ValueError("Independent prompt and image moderators and renderer required")
    global_cap=_cap("MAX_ILLUSTRATIONS_PER_DAY")
    owner_cap=_cap("MAX_PARENT_ILLUSTRATIONS_PER_DAY")
    if global_cap==0 or owner_cap==0:
        raise RuntimeError("Illustration daily quota is disabled")

    day=datetime.now(timezone.utc).date().isoformat()
    with db.connection() as c:
        if not db.IS_PG:
            c.execute("BEGIN IMMEDIATE")
        query=("SELECT id,owner_id,book_id,page_number,style FROM illustration_jobs "
               "WHERE status='queued' ORDER BY created_at,id LIMIT 1")
        if db.IS_PG:
            query+=" FOR UPDATE SKIP LOCKED"
        row=db.sql(c,query).fetchone()
        if not row:
            return None
        if illustration_emergency_paused(c):
            raise RuntimeError("Illustration emergency stop is active")
        job_id,owner,book_id,page_number,style=row
        # Check the book and pilot allowlist again at execution time.
        parent=db.sql(c,"SELECT email FROM parents WHERE id=?",(owner,)).fetchone()
        allowed={e.strip().lower() for e in os.getenv("AI_ALLOWED_EMAILS","").split(",") if e.strip()}
        book=db.sql(c,"SELECT id FROM books WHERE id=? AND owner_id=?",(book_id,owner)).fetchone()
        if not parent or parent[0].lower() not in allowed or not book or not db.illustration_consent_active(owner,c):
            now=_now()
            db.sql(c,"UPDATE illustration_jobs SET status='failed',completed_at=? WHERE id=?",
                   (now,job_id))
            db.sql(c,"INSERT INTO illustration_job_events(id,job_id,event,created_at) VALUES(?,?,?,?)",
                   (uuid.uuid4().hex,job_id,"failed",now))
            c.commit()
            return job_id
        # The two conditional upserts must commit with the claim, so workers
        # cannot oversubscribe a quota. No refunds after a paid call is possible.
        reserved_global=db.sql(c,(
            "INSERT INTO illustration_daily_quota(day,used) VALUES(?,1) "
            "ON CONFLICT(day) DO UPDATE SET used=illustration_daily_quota.used+1 "
            "WHERE illustration_daily_quota.used<? RETURNING used"
        ),(day,global_cap)).fetchone()
        if not reserved_global:
            now=_now()
            db.sql(c,"UPDATE illustration_jobs SET status='failed',completed_at=? WHERE id=?",
                   (now,job_id))
            db.sql(c,"INSERT INTO illustration_job_events(id,job_id,event,created_at) VALUES(?,?,?,?)",
                   (uuid.uuid4().hex,job_id,"failed",now))
            c.commit()
            return job_id
        reserved_parent=db.sql(c,(
            "INSERT INTO illustration_parent_quota(owner_id,day,used) VALUES(?,?,1) "
            "ON CONFLICT(owner_id,day) DO UPDATE SET used=illustration_parent_quota.used+1 "
            "WHERE illustration_parent_quota.used<? RETURNING used"
        ),(owner,day,owner_cap)).fetchone()
        if not reserved_parent:
            # This call has NOT reached the renderer; roll back reservation
            # changes by restoring its prior value in the same transaction.
            db.sql(c,"UPDATE illustration_daily_quota SET used=used-1 WHERE day=?",(day,))
            now=_now()
            db.sql(c,"UPDATE illustration_jobs SET status='failed',completed_at=? WHERE id=?",
                   (now,job_id))
            db.sql(c,"INSERT INTO illustration_job_events(id,job_id,event,created_at) VALUES(?,?,?,?)",
                   (uuid.uuid4().hex,job_id,"failed",now))
            c.commit()
            return job_id
        started=_now()
        db.sql(c,"UPDATE illustration_jobs SET status='processing',started_at=? "
                 "WHERE id=? AND status='queued'",(started,job_id))
        db.sql(c,"INSERT INTO illustration_job_events(id,job_id,event,created_at) VALUES(?,?,?,?)",
               (uuid.uuid4().hex,job_id,"processing",started))
        c.commit()

    # Read the private story for local selection of a generic fictional scene.
    # Only the pre-reviewed prompt reaches the renderer, not the story itself.
    try:
        prompt=private_storyboard_prompt(book_id,owner,page_number,style)
        if moderator(prompt) is not True:
            _finish(job_id,"failed")
            return job_id
        # Persistent stop can change while text moderation is in flight.
        if not _processing_job_authorized(job_id,owner,book_id):
            _finish(job_id,"needs_review")
            return job_id
        image=renderer(prompt)
        if not isinstance(image,bytes):
            raise ValueError("Renderer returned invalid media")
        if image_moderator(image) is not True:
            _finish(job_id,"failed")
            return job_id
        if not _processing_job_authorized(job_id,owner,book_id):
            _finish(job_id,"needs_review")
            return job_id
        db.save_private_illustration_asset(job_id,image)
    except Exception:
        # No automatic retry or refund; the provider may have charged.
        _finish(job_id,"needs_review")
    return job_id


def process_one_openai_illustration_job(*,client,model:str,independent_image_review:Callable[[bytes],bool])->str|None:
    """Explicit one-shot pilot integration, never an API route or scheduler.

    The operator must supply an independently reviewed, zero-retry client
    and a separate image review gate. No default client or model is created.
    """
    if db.APP_ENV!="preview" or os.getenv("ENABLE_OPENAI_ILLUSTRATION_ADAPTER","false").lower()!="true":
        raise RuntimeError("OpenAI illustration pilot disabled")
    if not callable(independent_image_review):
        raise ValueError("Independent image review required")
    if type(getattr(client,"max_retries",None)) is not int or client.max_retries!=0:
        raise ValueError("Provider retries must be disabled")
    from openai_illustration_adapter import OpenAIIllustrationAdapter
    adapter=OpenAIIllustrationAdapter(client,model=model)

    def review(payload:bytes)->bool:
        return adapter.moderate_image(payload) is True and independent_image_review(payload) is True

    return process_one_illustration_job(
        renderer=adapter.render,moderator=adapter.moderate_prompt,image_moderator=review)
