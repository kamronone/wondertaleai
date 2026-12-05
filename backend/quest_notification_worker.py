"""Explicit isolated-preview batch worker. Never blindly retry ambiguous Telegram delivery."""
import argparse
import json
import os
import re
import time
import urllib.request
from quest_notifications import claim_one,delivery

def send(token,payload):
    req=urllib.request.Request("https://api.telegram.org/bot"+token+"/sendMessage",
        data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=10) as response:
            return "sent" if json.load(response).get("ok") is True else "uncertain"
    except Exception:
        return "uncertain"

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--apply",action="store_true")
    args=parser.parse_args()
    if not args.apply:raise SystemExit("Explicit --apply required")
    if os.getenv("APP_ENV") not in ("preview","development") or os.getenv("ENABLE_QUEST_NOTIFICATIONS")!="true":
        raise SystemExit("Isolated preview only")
    token=os.getenv("TELEGRAM_BOT_TOKEN","")
    if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]{20,}",token):raise SystemExit("Missing bot configuration")
    from secure_main import connection,sql,IS_PG,SECRET
    counts={"sent":0,"cancelled":0,"uncertain":0}
    for _ in range(20):
        with connection() as c:
            event=claim_one(c,sql,IS_PG,int(time.time()))
            c.commit()
        if not event:break
        with connection() as c:
            payload=delivery(c,sql,SECRET,event,int(time.time()))
        state=send(token,payload) if payload else "cancelled"
        with connection() as c:
            sql(c,"UPDATE quest_notification_outbox SET state=? WHERE id=? AND state='claimed'",(state,event))
            c.commit()
        counts[state]+=1
    print(json.dumps(counts))

if __name__=="__main__":main()
