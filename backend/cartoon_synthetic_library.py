"""Local synthetic film library. Never accepts externally uploaded films."""
import hashlib
import hmac
import json
import os
import time

import secure_main as db
import cartoon_synthetic_assembly as assembly
from cartoon_synthetic_storage import SyntheticAssetDenied, _ids
from cartoon_synthetic_adapter import _lock
from cartoon_safety import purge_owner_expired_video

MAX_FILM_BYTES=16*1024*1024
MAX_OWNER_FILM_BYTES=32*1024*1024

def _gate():
    assembly._gate()
    if os.getenv("ENABLE_DEV_CARTOON_FILM_LIBRARY","").lower()!="true":
        raise SyntheticAssetDenied("Local film library disabled")

def _digest(snapshot):
    return hashlib.sha256(json.dumps(snapshot,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()

def assemble_and_store_film(owner,job_id,*,film_moderator):
    _gate()
    owner,job_id=_ids(owner,job_id,1)
    if not callable(film_moderator):
        raise SyntheticAssetDenied("Full film review required")
    before,clips,seconds=assembly._snapshot(owner,job_id)
    data=assembly._assemble(clips,seconds)
    if type(data) is not bytes or not 12<=len(data)<=MAX_FILM_BYTES or data[4:8]!=b"ftyp":
        raise SyntheticAssetDenied("Library film size or format invalid")
    if film_moderator(data) is not True:
        raise SyntheticAssetDenied("Full film review denied")
    digest=hashlib.sha256(data).hexdigest()
    _gate()
    with db.connection() as c:
        _lock(c,owner)
        after,_,_=assembly._snapshot_locked(c,owner,job_id)
        if after!=before:
            raise SyntheticAssetDenied("Scene set changed")
        now=int(time.time())
        expiry=min(item[3] for item in before[1])
        if expiry<=now:
            raise SyntheticAssetDenied("Scene set expired")
        purge_owner_expired_video(c,db.sql,owner,now)
        existing=db.sql(c,"SELECT sha256,source_digest,expires_at FROM cartoon_synthetic_films WHERE job_id=?",(job_id,)).fetchone()
        if existing:
            if existing[0]!=digest or existing[1]!=_digest(before):
                raise SyntheticAssetDenied("Existing film cannot be overwritten")
            return {"stored":False,"expires_at":int(existing[2]),"synthetic":True}
        total=db.sql(c,"SELECT COALESCE(SUM(f.byte_count),0) FROM cartoon_synthetic_films f JOIN cartoon_review_jobs j ON j.id=f.job_id WHERE j.owner_id=?",(owner,)).fetchone()[0]
        if int(total)+len(data)>MAX_OWNER_FILM_BYTES:
            raise SyntheticAssetDenied("Film library limit reached")
        db.sql(c,"INSERT INTO cartoon_synthetic_films(job_id,video_bytes,sha256,source_digest,byte_count,expires_at) VALUES(?,?,?,?,?,?)",(job_id,data,digest,_digest(before),len(data),expiry))
        c.commit()
    return {"stored":True,"expires_at":expiry,"synthetic":True}

def list_films(owner):
    _gate()
    now=int(time.time())
    with db.connection() as c:
        rows=db.sql(c,"SELECT j.id,j.book_id,j.scene_count,j.clip_seconds,f.byte_count,f.expires_at FROM cartoon_synthetic_films f JOIN cartoon_review_jobs j ON j.id=f.job_id WHERE j.owner_id=? AND j.status='pending_review' AND f.expires_at>? ORDER BY j.created_at DESC,j.id DESC LIMIT 20",(owner,now)).fetchall()
    # Metadata only. Full source integrity is checked again before every read.
    return [{"id":r[0],"book_id":r[1],"duration_seconds":r[2]*r[3],"byte_count":r[4],"expires_at":int(r[5]),"synthetic":True} for r in rows]

def read_film(owner,job_id):
    _gate()
    owner,job_id=_ids(owner,job_id,1)
    with db.connection() as c:
        _lock(c,owner)
        snapshot,_,_=assembly._snapshot_locked(c,owner,job_id)
        row=db.sql(c,"SELECT video_bytes,sha256,source_digest,byte_count FROM cartoon_synthetic_films WHERE job_id=? AND expires_at>?",(job_id,int(time.time()))).fetchone()
        if not row or row[2]!=_digest(snapshot):
            raise SyntheticAssetDenied("Film unavailable")
        data=bytes(row[0])
        if not 12<=len(data)==row[3]<=MAX_FILM_BYTES or data[4:8]!=b"ftyp" or not hmac.compare_digest(hashlib.sha256(data).hexdigest(),row[1]):
            raise SyntheticAssetDenied("Film integrity mismatch")
        return data

def purge_expired_films():
    _gate()
    with db.connection() as c:
        result=db.sql(c,"DELETE FROM cartoon_synthetic_films WHERE expires_at<=?",(int(time.time()),))
        count=result.rowcount
        c.commit()
        return count
