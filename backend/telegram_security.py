"""Bounded request bodies and process-local preauthentication rate budget.

Only opt-in Telegram/game JSON routes are affected, never book/photo uploads.
A deployment-wide edge limit is still needed across independent workers.
"""
from collections import deque
from threading import Lock
from time import monotonic
from fastapi import HTTPException
from starlette.responses import JSONResponse

PREFIXES=("/api/auth/telegram","/api/story-quests","/api/quest-notifications",
          "/api/telegram-news","/api/admin/telegram","/api/kingdom","/api/wonderpet",
          "/api/wondergift","/api/wondercollection","/api/wondertasks","/api/telegram/webhook")
MAX_JSON_BYTES=32768

def protected_path(path):
    return any(path==prefix or path.startswith(prefix+"/") for prefix in PREFIXES)

class TelegramBodyLimit:
    def __init__(self,app):
        self.app=app
    async def __call__(self,scope,receive,send):
        if scope["type"]!="http" or scope.get("method") not in ("POST","PUT","DELETE") or not protected_path(scope.get("path","")):
            return await self.app(scope,receive,send)
        limit=65536 if scope["path"]=="/api/telegram/webhook" else MAX_JSON_BYTES
        async def reject(status):
            await JSONResponse({"detail":"Invalid request"},status_code=status,
                headers={"Cache-Control":"private, no-store","X-Content-Type-Options":"nosniff"})(scope,receive,send)
        lengths=[v for k,v in scope.get("headers",[]) if k.lower()==b"content-length"]
        if len(lengths)>1:return await reject(400)
        if lengths:
            value=lengths[0]
            if not value.isdigit() or len(value)>12:return await reject(400)
            if int(value)>limit:return await reject(413)
        body=bytearray()
        while True:
            message=await receive()
            if message["type"]=="http.disconnect":return
            if message["type"]!="http.request":return await reject(400)
            chunk=message.get("body",b"")
            if len(body)+len(chunk)>limit:return await reject(413)
            body.extend(chunk)
            if not message.get("more_body",False):break
        if lengths and int(lengths[0])!=len(body):return await reject(400)
        delivered=False
        async def replay():
            nonlocal delivered
            if delivered:return await receive()
            delivered=True
            return {"type":"http.request","body":bytes(body),"more_body":False}
        return await self.app(scope,replay,send)

class LoginBudget:
    """Bound per-process work before HMAC parsing or database lookup."""
    def __init__(self,limit=120,window=60,clock=monotonic):
        self.limit,self.window,self.clock=limit,window,clock
        self.lock=Lock()
        self.attempts=deque()
    def check(self):
        with self.lock:
            now=self.clock()
            while self.attempts and self.attempts[0]<=now-self.window:self.attempts.popleft()
            if len(self.attempts)>=self.limit:
                raise HTTPException(429,"Too many Telegram authentication requests",
                    headers={"Retry-After":str(self.window)})
            self.attempts.append(now)
