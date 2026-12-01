"""Explicit read-only retrieval of one isolated fictional Veo result.

Never starts generation, joins user books, stores a public object, or exposes
an HTTP route. Returned bytes require independent frame and full-clip review.
"""
import base64
import hashlib
import hmac
import os
import re
import time
from urllib.parse import quote
import uuid
import httpx

import cartoon_veo_pilot as pilot
from cartoon_provider_json import decode_provider_metadata
from cartoon_synthetic_storage import validate_mp4, SyntheticAssetDenied, MAX_BYTES
from cartoon_frame_screening import screen_synthetic_frames, FrameScreeningDenied

def _gate():
    config=pilot._config()
    if os.getenv("ENABLE_DEV_VEO_RESULT_IMPORT","").lower()!="true":
        raise pilot.VeoPilotDenied("Result import disabled")
    return config

def _claim(project):
    with pilot.db.connection() as c:
        row=pilot.db.sql(c,"SELECT attempt_id,state,operation_name FROM cartoon_veo_pilot WHERE project_id=?",(project,)).fetchone()
    if not row or row[1]!="submitted" or not pilot._operation(row[2],project):
        raise pilot.VeoPilotDenied("Verified pilot operation required")
    try:
        attempt=str(uuid.UUID(row[0]))
    except (ValueError,TypeError,AttributeError):
        raise pilot.VeoPilotDenied("Invalid pilot attempt") from None
    if attempt!=row[0]:
        raise pilot.VeoPilotDenied("Invalid pilot attempt")
    return attempt,row[2]

def _object_name(result,operation,bucket,attempt):
    if not isinstance(result,dict) or result.get("name")!=operation or result.get("done") is not True or "error" in result:
        raise pilot.VeoPilotDenied("Operation not confirmed successful")
    response=result.get("response")
    if not isinstance(response,dict) or response.get("@type")!="type.googleapis.com/cloud.ai.large_models.vision.GenerateVideoResponse":
        raise pilot.VeoPilotDenied("Unexpected response type")
    count=response.get("raiMediaFilteredCount")
    if type(count) is not int or count!=0:
        raise pilot.VeoPilotDenied("Provider filtered output or status unknown")
    videos=response.get("videos")
    if not isinstance(videos,list) or len(videos)!=1 or not isinstance(videos[0],dict):
        raise pilot.VeoPilotDenied("Exactly one video required")
    video=videos[0]
    uri=video.get("gcsUri")
    prefix=f"gs://{bucket}/wondertale-fictional-pilot/{attempt}/"
    if video.get("mimeType")!="video/mp4" or not isinstance(uri,str) or not uri.startswith(prefix):
        raise pilot.VeoPilotDenied("Unexpected video location")
    suffix=uri[len(prefix):]
    if len(suffix)>300 or not re.fullmatch(r"(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.mp4",suffix):
        raise pilot.VeoPilotDenied("Invalid video object")
    return f"wondertale-fictional-pilot/{attempt}/{suffix}"

def _get(bucket,name,token,params,limit):
    url=f"https://storage.googleapis.com/storage/v1/b/{quote(bucket,safe='')}/o/{quote(name,safe='')}"
    deadline=time.monotonic()+45
    try:
        with httpx.Client(timeout=15,follow_redirects=False,trust_env=False,transport=httpx.HTTPTransport(retries=0)) as client:
            with client.stream("GET",url,params=params,headers={"Authorization":"Bearer "+token,"Accept-Encoding":"identity"}) as response:
                if response.status_code!=200:
                    raise pilot.VeoPilotDenied("Private object unavailable")
                length=response.headers.get("content-length")
                if length is not None and (not length.isdecimal() or len(length)>10 or int(length)>limit):
                    raise pilot.VeoPilotDenied("Object too large")
                data=bytearray()
                for chunk in response.iter_bytes(chunk_size=65536):
                    if time.monotonic()>deadline or len(data)+len(chunk)>limit:
                        raise pilot.VeoPilotDenied("Object download limit exceeded")
                    data.extend(chunk)
                return bytes(data)
    except httpx.HTTPError:
        raise pilot.VeoPilotDenied("Private object retrieval failed") from None

def _metadata(raw,bucket,name):
    try:
        meta=decode_provider_metadata(raw,limit=65536)
        if not isinstance(meta,dict) or meta.get("bucket")!=bucket or meta.get("name")!=name or meta.get("contentType")!="video/mp4" or meta.get("contentEncoding") not in (None,"identity"):
            raise ValueError
        size,generation=meta["size"],meta["generation"]
        if not isinstance(size,str) or not re.fullmatch(r"[0-9]{1,8}",size) or not 12<=int(size)<=MAX_BYTES:
            raise ValueError
        if not isinstance(generation,str) or not re.fullmatch(r"[1-9][0-9]{0,19}",generation):
            raise ValueError
        md5=base64.b64decode(meta["md5Hash"],validate=True)
        if len(md5)!=16:
            raise ValueError
        return int(size),generation,md5
    except (ValueError,TypeError,KeyError):
        raise pilot.VeoPilotDenied("Unverified object metadata") from None

def retrieve_reviewed_clip(*,frame_moderator,clip_moderator):
    """Explicit operator action; no automatic import or account association."""
    project,bucket,token,amount=_gate()
    if not callable(frame_moderator) or not callable(clip_moderator):
        raise pilot.VeoPilotDenied("Independent review required")
    attempt,operation=_claim(project)

    def guard():
        if _gate()!=(project,bucket,token,amount) or _claim(project)!=(attempt,operation):
            raise pilot.VeoPilotDenied("Pilot changed during retrieval or review")

    def guarded_frame(frame):
        guard()
        approved=frame_moderator(frame)
        guard()
        return approved is True

    guard()
    result=pilot._post(project,token,"fetchPredictOperation",{"operationName":operation})
    name=_object_name(result,operation,bucket,attempt)
    guard()
    raw=_get(bucket,name,token,{"alt":"json"},65536)
    size,generation,md5=_metadata(raw,bucket,name)
    guard()
    data=_get(bucket,name,token,{"alt":"media","generation":generation,"ifGenerationMatch":generation},size)
    if len(data)!=size or not hmac.compare_digest(hashlib.md5(data,usedforsecurity=False).digest(),md5):
        raise pilot.VeoPilotDenied("Object integrity mismatch")
    guard()
    try:
        validate_mp4(data,pilot.SECONDS)
        guard()
        screen_synthetic_frames(data,pilot.SECONDS,frame_moderator=guarded_frame)
        guard()
        if clip_moderator(data) is not True:
            raise pilot.VeoPilotDenied("Full clip review denied")
    except (SyntheticAssetDenied,FrameScreeningDenied):
        raise pilot.VeoPilotDenied("Video validation or screening failed") from None
    guard()
    # Do not persist or publish; operator receives reviewed bytes only.
    return data
