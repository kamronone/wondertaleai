"""Explicit local operator budget reservation; no video generation or network.

A reservation is a conservative configured estimate, not a payment, invoice,
permission to use a provider, or a guarantee that the estimate is sufficient.
Never automatically refund a reservation. The global daily aggregate survives
book/account deletion. No HTTP endpoint invokes this module.
"""
import json
import os
import uuid
from datetime import datetime, timezone
import secure_main as db
from cartoon_budget import cartoon_budget
from cartoon_safety import emergency_stop_released
from private_cartoon_plan import plan_cartoon

class CartoonReservationDenied(RuntimeError):
    pass

def _limit(name):
    raw=os.getenv(name,"")
    if not raw.isascii() or not raw.isdecimal() or len(raw)>12:
        raise CartoonReservationDenied("Budget not configured")
    value=int(raw)
    if not 0<value<=1_600_000_000:
        raise CartoonReservationDenied("Invalid budget limit")
    return value

def reserve_cartoon_review(owner: str, job_id: str) -> dict:
    if (db.APP_ENV!="development" or os.getenv("APP_ENV","").lower()!="development"
            or any(os.getenv(flag,"").lower()!="true" for flag in (
                "ENABLE_DEV_CARTOON_PLAN","ENABLE_DEV_CARTOON_REVIEW","ENABLE_DEV_CARTOON_RESERVATIONS"))
            or not emergency_stop_released()):
        raise CartoonReservationDenied("Local reservation disabled")
    try:
        job_id=str(uuid.UUID(job_id))
        owner=str(uuid.UUID(owner))
    except (ValueError,TypeError,AttributeError):
        raise CartoonReservationDenied("Invalid review") from None
    with db.connection() as c:
        if db.IS_PG:
            if not db.sql(c,"SELECT id FROM parents WHERE id=? FOR UPDATE",(owner,)).fetchone():
                raise CartoonReservationDenied("Review unavailable")
        else:
            c.execute("BEGIN IMMEDIATE")
        query=("SELECT book_id,fingerprint,style,clip_seconds,scene_count,status FROM cartoon_review_jobs "
               "WHERE id=? AND owner_id=?")
        if db.IS_PG:
            query+=" FOR UPDATE"
        job=db.sql(c,query,(job_id,owner)).fetchone()
        if not job or job[5]!="pending_review":
            raise CartoonReservationDenied("Review unavailable")
        book,fingerprint,style,seconds,count,_=job
        query="SELECT story FROM books WHERE id=? AND owner_id=?"
        if db.IS_PG:
            query+=" FOR UPDATE"
        row=db.sql(c,query,(book,owner)).fetchone()
        try:
            pages=json.loads(row[0])["pages"]
            if not isinstance(pages,list) or any(not isinstance(p,dict) or type(p.get("number")) is not int or p["number"]!=i for i,p in enumerate(pages,1)):
                raise ValueError("Invalid pages")
            plan=plan_cartoon(book,[p["text"] for p in pages],style,seconds)
            if plan["fingerprint"]!=fingerprint or plan["scene_count"]!=count:
                raise ValueError("Plan changed")
        except (ValueError,TypeError,KeyError,IndexError):
            raise CartoonReservationDenied("Review plan unavailable") from None
        existing=db.sql(c,"SELECT day,reserved_micro_usd FROM cartoon_review_reservations WHERE job_id=?",(job_id,)).fetchone()
        if existing:
            return {"created":False,"day":existing[0],"reserved_micro_usd":int(existing[1]),"provider_called":False}
        quote=cartoon_budget(plan["duration_seconds"])
        if quote["estimate_state"]!="within_limit":
            raise CartoonReservationDenied("Job estimate unavailable or above limit")
        amount=quote["estimated_micro_usd"]
        global_cap=_limit("CARTOON_DAILY_GLOBAL_MICRO_USD")
        parent_cap=_limit("CARTOON_DAILY_PARENT_MICRO_USD")
        if amount>min(global_cap,parent_cap):
            raise CartoonReservationDenied("Daily budget exhausted")
        day=datetime.now(timezone.utc).date().isoformat()
        for table,keys,values,cap in (
            ("cartoon_daily_reserved","day",(day,amount),global_cap),
            ("cartoon_parent_reserved","owner_id,day",(owner,day,amount),parent_cap),
        ):
            placeholders=",".join("?" for _ in values)
            result=db.sql(c,f"INSERT INTO {table}({keys},reserved_micro_usd) VALUES({placeholders}) "
                f"ON CONFLICT({keys}) DO UPDATE SET reserved_micro_usd={table}.reserved_micro_usd+excluded.reserved_micro_usd "
                f"WHERE {table}.reserved_micro_usd<=? RETURNING reserved_micro_usd",(*values,cap-amount)).fetchone()
            if not result:
                raise CartoonReservationDenied("Daily budget exhausted")
        db.sql(c,"INSERT INTO cartoon_review_reservations(job_id,day,reserved_micro_usd) VALUES(?,?,?)",(job_id,day,amount))
        c.commit()
        return {"created":True,"day":day,"reserved_micro_usd":amount,"provider_called":False}
