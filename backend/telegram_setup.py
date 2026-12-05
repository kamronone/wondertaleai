"""Explicit operator CLI: inspect or configure an isolated bot, never prints its token."""
import argparse
import json
import os
import re
import urllib.request
from urllib.parse import urlsplit
from telegram_miniapp import valid_webhook_secret, welcome_message

def api(token: str, method: str, payload: dict) -> dict:
    req = urllib.request.Request("https://api.telegram.org/bot" + token + "/" + method,
        data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            result = json.load(resp)
        if result.get("ok") is not True:
            raise RuntimeError
        return result["result"]
    except Exception:
        raise SystemExit("Telegram request failed: " + method) from None

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="Explicitly set commands, menu, webhook")
    args = parser.parse_args()
    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    expected = os.getenv("TELEGRAM_BOT_USERNAME", "")
    if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]{20,}", token) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{4,31}", expected):
        raise SystemExit("Missing dedicated bot configuration")
    me = api(token, "getMe", {})
    if me.get("username", "").lower() != expected.lower():
        raise SystemExit("Bot identity mismatch; refusing configuration")
    print("Verified bot @" + expected)
    if not args.apply:
        return
    if os.getenv("APP_ENV", "").lower() not in ("preview", "staging", "development"):
        raise SystemExit("Preview configuration only")
    if os.getenv("ENABLE_TELEGRAM_BOT") != "true":
        raise SystemExit("Webhook must be enabled on preview API")
    app_url = os.getenv("TELEGRAM_MINIAPP_URL", "")
    hook = os.getenv("TELEGRAM_WEBHOOK_URL", "")
    secret = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")
    parsed = urlsplit(hook)
    try:
        welcome_message(1, app_url)
    except ValueError:
        raise SystemExit("Invalid Mini App URL") from None
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.path != "/api/telegram/webhook" or parsed.query or parsed.fragment
            or not valid_webhook_secret(secret, secret)):
        raise SystemExit("Invalid webhook configuration")
    api(token, "setMyCommands", {"commands": [{"command": "start", "description": "WonderTale"}]})
    api(token, "setChatMenuButton", {"menu_button": {"type": "web_app", "text": "WonderTale",
                                                    "web_app": {"url": app_url}}})
    api(token, "setWebhook", {"url": hook, "secret_token": secret, "allowed_updates": ["message"],
                             "drop_pending_updates": False})
    print("Preview commands, menu and webhook configured")

if __name__ == "__main__":
    main()
