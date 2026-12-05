"""Telegram trust boundary. Not registered as an HTTP route until account linking is ready."""
import hashlib
import hmac
import json
import re
import time
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlsplit

class TelegramValidationError(ValueError):
    pass

@dataclass(frozen=True)
class TelegramIdentity:
    user_id: int
    auth_date: int
    start_param: str | None
    assertion_hash: str

def validate_init_data(raw: str, bot_token: str, *, now: int | None = None,
                       max_age: int = 300) -> TelegramIdentity:
    """Validate Telegram HMAC; callers must consume assertion_hash once, atomically."""
    if not bot_token or not isinstance(raw, str) or not 0 < len(raw) <= 16384:
        raise TelegramValidationError("Invalid Telegram assertion")
    try:
        pairs = parse_qsl(raw, keep_blank_values=True, strict_parsing=True,
                          max_num_fields=32, encoding="utf-8", errors="strict")
        fields = dict(pairs)
        if len(fields) != len(pairs) or any(not re.fullmatch(r"[A-Za-z0-9_]{1,64}", key) or "\n" in value or "\r" in value for key, value in fields.items()):
            raise ValueError
        supplied = fields.pop("hash")
        if not re.fullmatch(r"[0-9a-f]{64}", supplied):
            raise ValueError
        check = "\n".join(f"{key}={fields[key]}" for key in sorted(fields))
        key = hmac.digest(b"WebAppData", bot_token.encode(), "sha256")
        expected = hmac.new(key, check.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, supplied):
            raise ValueError
        stamp_text = fields["auth_date"]
        if not re.fullmatch(r"[0-9]{1,12}", stamp_text):
            raise ValueError
        stamp = int(stamp_text)
        current = int(time.time()) if now is None else now
        if max_age <= 0 or stamp < current - max_age or stamp > current + 30:
            raise ValueError
        user = json.loads(fields["user"])
        uid = user["id"]
        if type(uid) is not int or not 0 < uid < 2**52 or user.get("is_bot") is True:
            raise ValueError
        start = fields.get("start_param")
        if start is not None and not re.fullmatch(r"[A-Za-z0-9_-]{1,512}", start):
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError, UnicodeError, RecursionError):
        raise TelegramValidationError("Invalid Telegram assertion") from None
    return TelegramIdentity(uid, stamp, start, supplied)

def valid_webhook_secret(received: str | None, expected: str) -> bool:
    """Fail closed if webhook secret is not provisioned."""
    if not isinstance(received, str) or not isinstance(expected, str):
        return False
    if not re.fullmatch(r"[A-Za-z0-9_-]{32,256}", expected):
        return False
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,256}", received):
        return False
    return hmac.compare_digest(received, expected)

def quest_deep_link(bot_username: str, public_code: str) -> str:
    """Only an opaque, revocable public quest capability; never a private book ID."""
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{4,31}", bot_username):
        raise ValueError("Invalid bot username")
    if not re.fullmatch(r"[A-Za-z0-9_-]{22,128}", public_code):
        raise ValueError("Invalid quest code")
    return f"https://t.me/{bot_username}?startapp=q_{public_code}"

def welcome_message(chat_id: int, miniapp_url: str, language: str = "uz") -> dict:
    """Build sendMessage payload for /start in a private chat only."""
    url = urlsplit(miniapp_url)
    if url.scheme != "https" or not url.hostname or url.username or url.password or url.fragment:
        raise ValueError("HTTPS Mini App URL required")
    if type(chat_id) is not int or chat_id <= 0:
        raise ValueError("Private chat required")
    copy = {
        "uz": ("✨ WonderTale! Ertaklar va sehrli sarguzashtlar olamiga xush kelibsiz!", "Ertaklar olamini ochish"),
        "ru": ("✨ Добро пожаловать в мир сказок и волшебных приключений WonderTale!", "Открыть WonderTale"),
        "en": ("✨ Welcome to WonderTale, a world of stories and magical adventures!", "Open WonderTale"),
    }
    message, button = copy.get(language, copy["uz"])
    return {"chat_id": chat_id, "text": message, "reply_markup": {
        "inline_keyboard": [[{"text": button, "web_app": {"url": miniapp_url}}]]
    }}
