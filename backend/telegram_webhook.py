"""Opt-in preview webhook for the WonderTale bot; no account or content access."""
import json
import os
import re
from fastapi import APIRouter, Request, HTTPException
from telegram_miniapp import valid_webhook_secret, welcome_message

router = APIRouter()
MAX_UPDATE_BYTES = 65536

def start_reply(update: object, url: str, username: str) -> dict:
    if not isinstance(update, dict) or type(update.get("update_id")) is not int:
        return {}
    msg = update.get("message")
    if not isinstance(msg, dict):
        return {}
    chat, sender = msg.get("chat"), msg.get("from")
    if not isinstance(chat, dict) or not isinstance(sender, dict):
        return {}
    cid = chat.get("id")
    if (chat.get("type") != "private" or type(cid) is not int or cid <= 0
            or type(sender.get("id")) is not int or sender["id"] != cid
            or sender.get("is_bot") is not False):
        return {}
    value = msg.get("text")
    if not isinstance(value, str) or not value.strip():
        return {}
    cmd = value.split(None, 1)[0].lower()
    if cmd not in ("/start", "/start@" + username.lower()):
        return {}
    lang = sender.get("language_code")
    lang = lang.lower().split("-")[0] if isinstance(lang, str) else "uz"
    return {"method": "sendMessage", **welcome_message(cid, url, lang)}

@router.post("/api/telegram/webhook")
async def telegram_webhook(request: Request):
    if (os.getenv("ENABLE_TELEGRAM_BOT") != "true"
            or os.getenv("APP_ENV", "").lower() not in ("preview", "development", "staging")):
        raise HTTPException(404, "Not found")
    secret = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")
    if not valid_webhook_secret(request.headers.get("X-Telegram-Bot-Api-Secret-Token"), secret):
        raise HTTPException(403, "Forbidden")
    url = os.getenv("TELEGRAM_MINIAPP_URL", "")
    username = os.getenv("TELEGRAM_BOT_USERNAME", "")
    try:
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{4,31}", username):
            raise ValueError
        welcome_message(1, url)
    except ValueError:
        raise HTTPException(503, "Bot configuration unavailable") from None
    raw = bytearray()
    async for chunk in request.stream():
        if len(raw) + len(chunk) > MAX_UPDATE_BYTES:
            raise HTTPException(413, "Update too large")
        raw.extend(chunk)
    try:
        update = json.loads(raw)
    except (ValueError, UnicodeError, RecursionError):
        raise HTTPException(400, "Invalid update") from None
    # Telegram can execute a Bot API method directly from the webhook response.
    # No outbound network, personal data storage or automatic account creation here.
    # Retries may repeat this harmless welcome; durable dedup is required before
    # adding stateful actions or notifications.
    return start_reply(update, url, username)
