"""Isolated paid Veo REST pilot: one fixed fictional clip per local project.

Never called by HTTP handlers or by the synthetic pipeline. No personal
story, image, voice, user ID or book data is accepted. No automatic retries.
A committed claim is retained even when the provider response is ambiguous.
A separate GCP project/bucket with a provider-side budget and retention policy
is required. The local reservation is an estimate, not a hard provider cap.
"""
from datetime import datetime, timezone
import os
import re
import uuid
import httpx
import secure_main as db
from cartoon_safety import emergency_stop_released
from cartoon_provider_json import decode_provider_metadata, MAX_METADATA_BYTES

MODEL="veo-3.1-fast-generate-001"
REGION="us-central1"
SECONDS=4
REFERENCE_MICRO_USD_PER_SECOND=80_000
MAX_PILOT_MICRO_USD=1_000_000
PROMPT=("A gentle hand-painted storybook animation of two small woodland foxes "
        "watching autumn leaves float over a sunny meadow. Soft watercolor colors, "
        "slow calm camera, no people, no text, no logos, no speech.")
APPROVAL="AUTHORIZE_ONE_PAID_FICTIONAL_VEO_CLIP"

class VeoPilotDenied(RuntimeError):
    pass

def _config():
    if (db.APP_ENV!="development" or os.getenv("APP_ENV","").lower()!="development"
        or os.getenv("ENABLE_DEV_VEO_PAID_PILOT","").lower()!="true"
        or not emergency_stop_released()
        or os.getenv("VEO_PRIVATE_BUCKET_VERIFIED","").lower()!="true"):
        raise VeoPilotDenied("Paid pilot disabled")
    project=os.getenv("VEO_PILOT_PROJECT","")
    bucket=os.getenv("VEO_PILOT_PRIVATE_BUCKET","")
    token=os.getenv("VEO_PILOT_ACCESS_TOKEN","")
    if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]",project) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]",bucket) or not token or any(ch.isspace() for ch in token):
        raise VeoPilotDenied("Invalid isolated provider configuration")
    rate=os.getenv("VEO_PILOT_APPROVED_MICRO_USD_PER_SECOND","")
    cap=os.getenv("VEO_PILOT_MAX_MICRO_USD","")
    if not all(v.isascii() and v.isdecimal() and len(v)<=7 for v in (rate,cap)):
        raise VeoPilotDenied("Explicit reviewed rate and cap required")
    amount=int(rate)*SECONDS
    if int(rate)<REFERENCE_MICRO_USD_PER_SECOND or not amount<=int(cap)<=MAX_PILOT_MICRO_USD:
        raise VeoPilotDenied("Pilot budget unavailable")
    return project,bucket,token,amount

def _resource(project):
    return f"projects/{project}/locations/{REGION}/publishers/google/models/{MODEL}"

def _body(bucket,attempt):
    return {"instances":[{"prompt":PROMPT}],"parameters":{
        "sampleCount":1,"durationSeconds":SECONDS,"aspectRatio":"16:9",
        "resolution":"720p","generateAudio":False,"personGeneration":"disallow",
        "storageUri":f"gs://{bucket}/wondertale-fictional-pilot/{attempt}/"}}

def _operation(name,project):
    return isinstance(name,str) and re.fullmatch(re.escape(_resource(project))+r"/operations/[A-Za-z0-9_-]{1,128}",name) is not None

def _post(project,token,method,payload):
    url=f"https://{REGION}-aiplatform.googleapis.com/v1/{_resource(project)}:{method}"
    try:
        with httpx.Client(timeout=30,follow_redirects=False,trust_env=False,transport=httpx.HTTPTransport(retries=0)) as client:
            with client.stream("POST",url,headers={"Authorization":"Bearer "+token},json=payload) as response:
                if response.status_code!=200:
                    raise VeoPilotDenied("Provider response requires reconciliation")
                chunks=bytearray()
                for chunk in response.iter_bytes():
                    chunks.extend(chunk)
                    if len(chunks)>MAX_METADATA_BYTES:
                        raise VeoPilotDenied("Provider response exceeds metadata limit")
                result=decode_provider_metadata(chunks)
    except (httpx.HTTPError,ValueError):
        raise VeoPilotDenied("Provider response requires reconciliation") from None
    if not isinstance(result,dict):
        raise VeoPilotDenied("Invalid provider metadata")
    return result

def submit_once(*,approval:str):
    if approval!=APPROVAL:
        raise VeoPilotDenied("Explicit paid pilot approval required")
    project,bucket,token,amount=_config()
    attempt=str(uuid.uuid4())
    with db.connection() as c:
        if not db.IS_PG:
            c.execute("BEGIN IMMEDIATE")
        claimed=db.sql(c,"INSERT INTO cartoon_veo_pilot(project_id,attempt_id,state,created_at,reserved_micro_usd) VALUES(?,?,'needs_review',?,?) ON CONFLICT(project_id) DO NOTHING RETURNING attempt_id",
            (project,attempt,datetime.now(timezone.utc).isoformat(),amount)).fetchone()
        if not claimed:
            raise VeoPilotDenied("Pilot already attempted; never resubmit")
        c.commit()
    # Recheck configuration and emergency stop after persisting the claim.
    if _config()!=(project,bucket,token,amount):
        raise VeoPilotDenied("Configuration changed")
    result=_post(project,token,"predictLongRunning",_body(bucket,attempt))
    name=result.get("name")
    if not _operation(name,project):
        raise VeoPilotDenied("Unverified operation; do not resubmit")
    with db.connection() as c:
        updated=db.sql(c,"UPDATE cartoon_veo_pilot SET state='submitted',operation_name=? WHERE project_id=? AND attempt_id=? AND state='needs_review' RETURNING attempt_id",(name,project,attempt)).fetchone()
        if not updated:
            raise VeoPilotDenied("Claim unavailable")
        c.commit()
    return {"state":"submitted","duration_seconds":SECONDS,"reserved_micro_usd":amount,"video_available":False}

def check_once():
    """Explicit status query only; no generation or download."""
    project,_,token,_=_config()
    with db.connection() as c:
        row=db.sql(c,"SELECT state,operation_name FROM cartoon_veo_pilot WHERE project_id=?",(project,)).fetchone()
    if not row or row[0]!="submitted" or not _operation(row[1],project):
        raise VeoPilotDenied("No verified operation")
    result=_post(project,token,"fetchPredictOperation",{"operationName":row[1]})
    if result.get("name")!=row[1]:
        raise VeoPilotDenied("Operation mismatch")
    done=result.get("done",False)
    if type(done) is not bool:
        raise VeoPilotDenied("Invalid operation status")
    if not done:
        return {"state":"processing","video_available":False}
    # Do not publish or ingest even a successful response. Full independent
    # moderation, private retrieval and reconciliation are separate gates.
    return {"state":"needs_review","video_available":False}
