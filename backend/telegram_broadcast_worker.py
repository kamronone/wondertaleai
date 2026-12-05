"""Explicit preview-only worker; never retries ambiguous deliveries."""
import argparse
import json
import os
import re
import time
from quest_notification_worker import send
from telegram_broadcasts import claim_delivery,delivery_payload

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--apply",action="store_true")
    args=parser.parse_args()
    if not args.apply or os.getenv("APP_ENV")!="preview" or any(os.getenv(k)!="true" for k in ("ENABLE_TELEGRAM_BROADCASTS","ENABLE_TELEGRAM_BROADCAST_DELIVERY")):
        raise SystemExit("Explicit isolated preview delivery permission required")
    token=os.getenv("TELEGRAM_BOT_TOKEN","")
    if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]{20,}",token):raise SystemExit("Missing bot configuration")
    from secure_main import connection,sql,IS_PG,SECRET
    if not IS_PG:raise SystemExit("PostgreSQL required")
    counts={"sent":0,"uncertain":0,"cancelled":0}
    for _ in range(20):
        with connection() as c:
            event=claim_delivery(c,sql,int(time.time()))
            c.commit()
        if not event:break
        with connection() as c:payload=delivery_payload(c,sql,SECRET,event,int(time.time()))
        state=send(token,payload) if payload else "cancelled"
        with connection() as c:
            sql(c,"UPDATE telegram_news_deliveries SET state=? WHERE campaign_id=? AND owner_id=? AND state='claimed'",(state,*event))
            c.commit()
        counts[state]+=1
        time.sleep(0.1)
    print(json.dumps(counts))
if __name__=="__main__":main()
