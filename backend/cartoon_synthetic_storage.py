"""Local synthetic video assets only. No HTTP route, uploads or provider calls.

Trusted operator supplies synthetic bytes and independent content moderation.
ffprobe metadata validation is a format check, not content moderation.
Expired assets are inaccessible and purged by the explicit maintenance helper.
"""
import hashlib
import hmac
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import uuid
from typing import Callable

import secure_main as db
from cartoon_synthetic_adapter import _lock
from cartoon_safety import emergency_stop_released, purge_owner_expired_video
from private_cartoon_plan import plan_cartoon

MAX_BYTES=8*1024*1024
MAX_OWNER_BYTES=64*1024*1024
TTL_SECONDS=24*60*60

class SyntheticAssetDenied(RuntimeError):
    pass

def _gate():
    if (db.APP_ENV!="development" or os.getenv("APP_ENV","").lower()!="development"
            or os.getenv("ENABLE_DEV_CARTOON_SYNTHETIC_STORAGE","").lower()!="true"
            or os.getenv("ENABLE_DEV_CARTOON_SYNTHETIC_ADAPTER","").lower()!="true"
            or not emergency_stop_released()):
        raise SyntheticAssetDenied("Synthetic storage disabled")

def _ids(owner,job_id,page):
    if type(page) is not int or not 1<=page<=20:
        raise SyntheticAssetDenied("Invalid scene")
    try:
        return str(uuid.UUID(owner)),str(uuid.UUID(job_id))
    except (ValueError,TypeError,AttributeError):
        raise SyntheticAssetDenied("Invalid scene") from None

def _context(c,owner,job_id,page):
    query=("SELECT j.book_id,j.fingerprint,j.style,j.clip_seconds,j.scene_count,a.attempt_id "
           "FROM cartoon_review_jobs j JOIN cartoon_scene_attempts a ON a.job_id=j.id "
           "WHERE j.id=? AND j.owner_id=? AND j.status='pending_review' "
           "AND a.page_number=? AND a.state='submitted' AND a.provider_ref LIKE 'synthetic-%'")
    if db.IS_PG:
        query+=" FOR UPDATE OF j,a"
    row=db.sql(c,query,(job_id,owner,page)).fetchone()
    if not row or page>row[4]:
        raise SyntheticAssetDenied("Scene unavailable")
    book=db.sql(c,"SELECT story FROM books WHERE id=? AND owner_id=?",(row[0],owner)).fetchone()
    try:
        pages=json.loads(book[0])["pages"]
        if not isinstance(pages,list) or any(not isinstance(p,dict) or type(p.get("number")) is not int or p["number"]!=i for i,p in enumerate(pages,1)):
            raise ValueError
        plan=plan_cartoon(row[0],[p["text"] for p in pages],row[2],row[3])
        if plan["fingerprint"]!=row[1] or plan["scene_count"]!=row[4]:
            raise ValueError
    except (ValueError,TypeError,KeyError,IndexError):
        raise SyntheticAssetDenied("Scene unavailable") from None
    return tuple(row)

def validate_mp4_metadata(metadata,seconds):
    try:
        streams=metadata["streams"]
        if not isinstance(streams,list) or len(streams)!=1:
            raise ValueError
        v=streams[0]
        if v["codec_type"]!="video" or v["codec_name"]!="h264" or v["pix_fmt"]!="yuv420p":
            raise ValueError
        width,height=int(v["width"]),int(v["height"])
        if not (1<=min(width,height)<=720 and max(width,height)<=1280):
            raise ValueError
        fmt=metadata["format"]
        if "mp4" not in fmt["format_name"].split(","):
            raise ValueError
        duration=float(fmt["duration"])
        if not math.isfinite(duration) or abs(duration-seconds)>0.5:
            raise ValueError
    except (ValueError,TypeError,KeyError,IndexError,OverflowError):
        raise SyntheticAssetDenied("Unsupported silent MP4") from None

def validate_mp4(data,seconds):
    if type(data) is not bytes or not 12<=len(data)<=MAX_BYTES or data[4:8]!=b"ftyp":
        raise SyntheticAssetDenied("Unsupported MP4")
    probe=shutil.which("ffprobe")
    if not probe:
        raise SyntheticAssetDenied("Local ffprobe unavailable")
    try:
        with tempfile.TemporaryDirectory(prefix="wondertale-synthetic-") as directory:
            path=Path(directory)/"clip.mp4"
            path.write_bytes(data)
            result=subprocess.run([probe,"-v","error","-protocol_whitelist","file","-f","mov",
                "-show_entries","stream=codec_type,codec_name,pix_fmt,width,height:format=format_name,duration",
                "-of","json",str(path)],capture_output=True,timeout=10,check=True)
            if len(result.stdout)>65536:
                raise ValueError
            validate_mp4_metadata(json.loads(result.stdout),seconds)
    except (OSError,subprocess.SubprocessError,ValueError):
        raise SyntheticAssetDenied("MP4 validation failed") from None

def purge_expired_synthetic_assets():
    _gate()
    with db.connection() as c:
        result=db.sql(c,"DELETE FROM cartoon_synthetic_assets WHERE expires_at<=?",(int(time.time()),))
        count=result.rowcount
        c.commit()
        return count

def store_synthetic_clip(owner,job_id,page,data,*,content_moderator:Callable[[bytes],bool],
                         frame_moderator:Callable[[bytes],bool]):
    _gate()
    owner,job_id=_ids(owner,job_id,page)
    with db.connection() as c:
        _lock(c,owner)
        expected=_context(c,owner,job_id,page)
    validate_mp4(data,expected[3])
    from cartoon_frame_screening import screen_synthetic_frames, FrameScreeningDenied
    try:
        screen_synthetic_frames(data,expected[3],frame_moderator=frame_moderator)
    except FrameScreeningDenied:
        raise SyntheticAssetDenied("Frame screening denied") from None
    # Sampling cannot detect every event. Independently review the full clip.
    if not callable(content_moderator) or content_moderator(data) is not True:
        raise SyntheticAssetDenied("Content moderation denied")
    digest=hashlib.sha256(data).hexdigest()
    _gate()
    with db.connection() as c:
        _lock(c,owner)
        if _context(c,owner,job_id,page)!=expected:
            raise SyntheticAssetDenied("Scene changed")
        now=int(time.time())
        purge_owner_expired_video(c,db.sql,owner,now)
        existing=db.sql(c,"SELECT sha256,expires_at FROM cartoon_synthetic_assets WHERE job_id=? AND page_number=?",(job_id,page)).fetchone()
        if existing:
            if not hmac.compare_digest(existing[0],digest):
                raise SyntheticAssetDenied("Existing clip cannot be overwritten")
            return {"stored":False,"synthetic":True,"expires_at":int(existing[1])}
        used=db.sql(c,"SELECT COALESCE(SUM(s.byte_count),0) FROM cartoon_synthetic_assets s JOIN cartoon_review_jobs j ON j.id=s.job_id WHERE j.owner_id=?",(owner,)).fetchone()[0]
        if int(used)+len(data)>MAX_OWNER_BYTES:
            raise SyntheticAssetDenied("Storage limit reached")
        expires=now+TTL_SECONDS
        db.sql(c,"INSERT INTO cartoon_synthetic_assets(job_id,page_number,video_bytes,sha256,byte_count,expires_at) VALUES(?,?,?,?,?,?)",(job_id,page,data,digest,len(data),expires))
        c.commit()
    return {"stored":True,"synthetic":True,"expires_at":expires}

def read_synthetic_clip(owner,job_id,page):
    """Internal owner-scoped read. No public URL or browser playback."""
    _gate()
    owner,job_id=_ids(owner,job_id,page)
    with db.connection() as c:
        _lock(c,owner)
        _context(c,owner,job_id,page)
        row=db.sql(c,"SELECT video_bytes,sha256,byte_count FROM cartoon_synthetic_assets WHERE job_id=? AND page_number=? AND expires_at>?",(job_id,page,int(time.time()))).fetchone()
        if not row:
            return None
        data=bytes(row[0])
        if len(data)!=row[2] or len(data)>MAX_BYTES or not hmac.compare_digest(hashlib.sha256(data).hexdigest(),row[1]):
            raise SyntheticAssetDenied("Clip integrity mismatch")
        return data
