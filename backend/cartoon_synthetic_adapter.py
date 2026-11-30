"""Local synthetic-only provider boundary. No concrete network client.

A durable attempt is committed before invoking the injected adapter. Any
uncertain outcome remains needs_review. Never retry or refund automatically.
The adapter must not retry internally. The callable is trusted operator code,
not supplied through HTTP. This module is not authorization to use live AI.
"""
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Protocol
import json
import os
import re
import uuid

import secure_main as db
from private_cartoon_plan import plan_cartoon
from cartoon_budget import cartoon_budget
from cartoon_safety import emergency_stop_released

class CartoonSubmissionDenied(RuntimeError):
    pass

@dataclass(frozen=True)
class SyntheticClip:
    prompt: str
    seconds: int
    request_id: str

class SyntheticVideoAdapter(Protocol):
    def submit(self, clip: SyntheticClip) -> str:
        """Return an opaque synthetic receipt; no retries or network."""

def _gate():
    if (db.APP_ENV!="development" or os.getenv("APP_ENV","").lower()!="development"
            or any(os.getenv(flag,"").lower()!="true" for flag in (
                "ENABLE_DEV_CARTOON_PLAN","ENABLE_DEV_CARTOON_REVIEW",
                "ENABLE_DEV_CARTOON_RESERVATIONS","ENABLE_DEV_CARTOON_SYNTHETIC_ADAPTER"))
            or not emergency_stop_released()):
        raise CartoonSubmissionDenied("Synthetic video adapter disabled")

def _scene(c,owner,job_id,page):
    query="SELECT book_id,fingerprint,style,clip_seconds,scene_count,status FROM cartoon_review_jobs WHERE id=? AND owner_id=?"
    if db.IS_PG:
        query+=" FOR UPDATE"
    job=db.sql(c,query,(job_id,owner)).fetchone()
    if not job or job[5]!="pending_review" or page>job[4]:
        raise CartoonSubmissionDenied("Review unavailable")
    book,fingerprint,style,seconds,count,_=job
    row=db.sql(c,"SELECT story FROM books WHERE id=? AND owner_id=?",(book,owner)).fetchone()
    try:
        pages=json.loads(row[0])["pages"]
        if not isinstance(pages,list) or any(not isinstance(p,dict) or type(p.get("number")) is not int or p["number"]!=i for i,p in enumerate(pages,1)):
            raise ValueError
        plan=plan_cartoon(book,[p["text"] for p in pages],style,seconds)
        if plan["fingerprint"]!=fingerprint or plan["scene_count"]!=count:
            raise ValueError
    except (ValueError,TypeError,KeyError,IndexError):
        raise CartoonSubmissionDenied("Plan unavailable") from None
    quote=cartoon_budget(plan["duration_seconds"])
    reservation=db.sql(c,"SELECT day,reserved_micro_usd FROM cartoon_review_reservations WHERE job_id=?",(job_id,)).fetchone()
    today=datetime.now(timezone.utc).date().isoformat()
    if (not reservation or reservation[0]!=today or quote["estimate_state"]!="within_limit"
            or reservation[1]<quote["estimated_micro_usd"]):
        raise CartoonSubmissionDenied("Current budget reservation required")
    return plan["scenes"][page-1]

def _lock(c,owner):
    if db.IS_PG:
        if not db.sql(c,"SELECT id FROM parents WHERE id=? FOR UPDATE",(owner,)).fetchone():
            raise CartoonSubmissionDenied("Review unavailable")
    else:
        c.execute("BEGIN IMMEDIATE")

def submit_synthetic_scene(owner: str, job_id: str, page: int, *,
                           adapter: SyntheticVideoAdapter,
                           prompt_moderator: Callable[[str],bool]) -> dict:
    _gate()
    if type(page) is not int or not 1<=page<=20 or not callable(prompt_moderator) or not callable(getattr(adapter,"submit",None)):
        raise CartoonSubmissionDenied("Invalid synthetic request")
    try:
        owner,job_id=str(uuid.UUID(owner)),str(uuid.UUID(job_id))
    except (ValueError,TypeError,AttributeError):
        raise CartoonSubmissionDenied("Invalid review") from None
    with db.connection() as c:
        _lock(c,owner)
        scene=_scene(c,owner,job_id,page)
        if db.sql(c,"SELECT 1 FROM cartoon_scene_attempts WHERE job_id=? AND page_number=?",(job_id,page)).fetchone():
            raise CartoonSubmissionDenied("Attempt already recorded")
    if prompt_moderator(scene["prompt"]) is not True:
        raise CartoonSubmissionDenied("Prompt moderation denied")
    _gate()
    with db.connection() as c:
        _lock(c,owner)
        if _scene(c,owner,job_id,page)!=scene:
            raise CartoonSubmissionDenied("Review changed")
        # A random opaque ID, not a book or account identifier.
        attempt=str(uuid.uuid4())
        claimed=db.sql(c,"INSERT INTO cartoon_scene_attempts(job_id,page_number,attempt_id,state,created_at) VALUES(?,?,?,'needs_review',?) ON CONFLICT(job_id,page_number) DO NOTHING RETURNING attempt_id",
            (job_id,page,attempt,datetime.now(timezone.utc).isoformat())).fetchone()
        if not claimed:
            raise CartoonSubmissionDenied("Attempt already recorded")
        c.commit()
    _gate()
    # No raw story, child photo, name, owner or book ID goes to the adapter.
    receipt=adapter.submit(SyntheticClip(scene["prompt"],scene["duration_seconds"],attempt))
    if not isinstance(receipt,str) or not re.fullmatch(r"synthetic-[A-Za-z0-9_-]{1,100}",receipt):
        raise CartoonSubmissionDenied("Unverified synthetic receipt")
    with db.connection() as c:
        _lock(c,owner)
        _scene(c,owner,job_id,page)
        updated=db.sql(c,"UPDATE cartoon_scene_attempts SET state='submitted',provider_ref=? WHERE job_id=? AND page_number=? AND attempt_id=? AND state='needs_review' RETURNING attempt_id",
            (receipt,job_id,page,attempt)).fetchone()
        if not updated:
            raise CartoonSubmissionDenied("Attempt unavailable")
        c.commit()
    return {"state":"submitted","page_number":page,"synthetic":True,"video_available":False}
