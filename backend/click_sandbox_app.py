"""Standalone local Click test application; never mount in production."""
import os
from datetime import datetime, timezone
from urllib.parse import urlparse
from fastapi import FastAPI, Request, HTTPException
from starlette.concurrency import run_in_threadpool
from billing_click import prepare, complete, verify_callback
from click_sandbox_input import parse_click_form, MAX_REQUEST_BYTES

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

def config():
    if os.getenv("ENABLE_CLICK_LOCAL_SANDBOX") != "true":
        raise HTTPException(503,"Sandbox disabled")
    dsn=os.getenv("BILLING_LOCAL_TEST_DSN","")
    p=urlparse(dsn)
    if p.scheme not in ("postgres","postgresql") or p.hostname not in ("localhost","127.0.0.1","::1") or p.path!="/wondertale_billing_test" or p.query or p.fragment:
        raise HTTPException(503,"Local test database required")
    service=os.getenv("CLICK_SANDBOX_SERVICE_ID","")
    secret=os.getenv("CLICK_SANDBOX_SECRET","")
    if not service or not secret:
        raise HTTPException(503,"Sandbox credentials missing")
    return dsn,service,secret

@app.post("/api/billing/click/sandbox/{operation}")
async def callback(operation: str, request: Request):
    if operation not in ("prepare","complete"):
        raise HTTPException(404)
    dsn,service,secret=config()
    if request.headers.get("content-type","").split(";")[0].strip().lower()!="application/x-www-form-urlencoded":
        raise HTTPException(415)
    data=bytearray()
    async for chunk in request.stream():
        if len(data)+len(chunk)>MAX_REQUEST_BYTES:
            raise HTTPException(413)
        data.extend(chunk)
    try:
        params=parse_click_form(data)
    except ValueError:
        raise HTTPException(400,"Invalid form") from None
    action=0 if operation=="prepare" else 1
    # Preserve the existing RPC response and reject invalid signatures before DB I/O.
    if not verify_callback(params,service,secret,action):
        id_key="merchant_prepare_id" if action==0 else "merchant_confirm_id"
        return {"click_trans_id":params.get("click_trans_id"),
                "merchant_trans_id":params.get("merchant_trans_id"),
                id_key:None,"error":-1,"error_note":"Invalid signature"}
    def execute():
        import psycopg
        try:
            with psycopg.connect(dsn,connect_timeout=5) as conn:
                conn.execute("SET LOCAL statement_timeout = '5s'")
                if operation=="prepare":
                    return prepare(conn,params,service,secret)
                return complete(conn,params,service,secret,datetime.now(timezone.utc))
        except Exception:
            return {"click_trans_id":params.get("click_trans_id"),"merchant_trans_id":params.get("merchant_trans_id"),"error":-7,"error_note":"Internal error"}
    return await run_in_threadpool(execute)
