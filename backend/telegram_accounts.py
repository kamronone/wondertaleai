"""Parent-confirmed Telegram account link and one-use sign-in. Preview only."""
import hashlib
import hmac
import os
import time
from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, Field
from auth_transactions import lock_parent, lock_active_parent_session
from telegram_security import LoginBudget
from telegram_admin_policy import telegram_login_allowed
from telegram_miniapp import validate_init_data, TelegramValidationError

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS telegram_parent_links (
        owner_id TEXT PRIMARY KEY REFERENCES parents(id) ON DELETE CASCADE,
        telegram_key TEXT NOT NULL UNIQUE,
        credential_tag TEXT NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS telegram_assertions (
        assertion_key TEXT PRIMARY KEY,
        expires_at BIGINT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS telegram_assertions_exp_idx ON telegram_assertions(expires_at)",
)
MAX_AGE = 300

def keyed(secret, purpose, value):
    return hmac.new(secret.encode(), (purpose + ":" + value).encode(), hashlib.sha256).hexdigest()

def identity_key(secret, uid):
    return keyed(secret, "telegram-user-v1", str(uid))

def credential_tag(secret, owner, password_hash):
    return keyed(secret, "telegram-credential-v1", owner + ":" + password_hash)

def consume_assertion(c, sql, secret, assertion, now):
    # Keep used assertions through the full acceptance window, including clock skew.
    sql(c, "DELETE FROM telegram_assertions WHERE expires_at<?", (now,))
    cursor = sql(c, """INSERT INTO telegram_assertions(assertion_key,expires_at)
        VALUES(?,?) ON CONFLICT(assertion_key) DO NOTHING""",
        (keyed(secret, "telegram-assertion-v1", assertion.assertion_hash),
         assertion.auth_date + MAX_AGE + 30))
    if cursor.rowcount != 1:
        raise HTTPException(401, "Telegram session already used; reopen Mini App")

def verified(c, sql, owner):
    row = sql(c, "SELECT verified_at FROM parent_email_status WHERE owner_id=?", (owner,)).fetchone()
    return bool(row and row[0])

class Assertion(BaseModel):
    init_data: str = Field(min_length=1, max_length=16384)

class LinkRequest(Assertion):
    password: str = Field(min_length=12, max_length=128)

class UnlinkRequest(BaseModel):
    password: str = Field(min_length=12, max_length=128)

def build_telegram_accounts_router(*, connection, sql, is_pg, secret, current_parent,
                                   session_id, password_matches, reserve_login, make_token):
    router = APIRouter(prefix="/api/auth/telegram")
    login_budget = LoginBudget()

    def check_enabled():
        if os.getenv("ENABLE_TELEGRAM_AUTH") != "true" or os.getenv("APP_ENV") not in ("development", "preview"):
            raise HTTPException(404, "Not found")
        token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        if not token:
            raise HTTPException(503, "Telegram is not configured")
        return token

    def assertion(raw):
        try:
            return validate_init_data(raw, check_enabled(), max_age=MAX_AGE)
        except TelegramValidationError:
            raise HTTPException(401, "Invalid or expired Telegram session") from None

    def confirm_password(owner, password):
        check_enabled()
        with connection() as c:
            row = sql(c, "SELECT email,password_hash FROM parents WHERE id=?", (owner,)).fetchone()
        if not row:
            raise HTTPException(401, "Invalid account")
        if reserve_login(row[0]) is None:
            raise HTTPException(429, "Too many attempts")
        if not password_matches(password, row[1]):
            raise HTTPException(403, "Invalid current password")
        return row[1]

    def lock_confirmed(c, owner, sid, expected_hash):
        if not lock_active_parent_session(c, sql, is_pg, owner, sid, int(time.time())):
            raise HTTPException(401, "Invalid session")
        row = sql(c, "SELECT password_hash FROM parents WHERE id=?", (owner,)).fetchone()
        if not row or not hmac.compare_digest(row[0], expected_hash):
            raise HTTPException(401, "Credentials changed")
        if not verified(c, sql, owner):
            raise HTTPException(403, "Email confirmation required")

    @router.get("/config")
    def config():
        check_enabled()
        return {"enabled": True}

    @router.get("/status")
    def status(owner: str = Depends(current_parent)):
        check_enabled()
        with connection() as c:
            row = sql(c, """SELECT l.credential_tag,p.password_hash FROM telegram_parent_links l
                JOIN parents p ON p.id=l.owner_id WHERE l.owner_id=?""", (owner,)).fetchone()
        active = bool(telegram_login_allowed(owner) and row and hmac.compare_digest(row[0], credential_tag(secret, owner, row[1])))
        return {"linked": bool(row), "active": active}

    @router.post("/link")
    def link(body: LinkRequest, owner: str = Depends(current_parent),
             authorization: str | None = Header(default=None)):
        if not telegram_login_allowed(owner):
            raise HTTPException(403, "Administrative accounts use password sign-in only")
        proof = assertion(body.init_data)
        sid = session_id(authorization)
        expected_hash = confirm_password(owner, body.password)
        tg_key = identity_key(secret, proof.user_id)
        with connection() as c:
            lock_confirmed(c, owner, sid, expected_hash)
            now = int(time.time())
            if proof.auth_date < now - MAX_AGE:
                raise HTTPException(401, "Expired Telegram session")
            consume_assertion(c, sql, secret, proof, now)
            existing = sql(c, "SELECT telegram_key FROM telegram_parent_links WHERE owner_id=?", (owner,)).fetchone()
            if existing and not hmac.compare_digest(existing[0], tg_key):
                raise HTTPException(409, "Unlink existing Telegram account first")
            tag = credential_tag(secret, owner, expected_hash)
            if existing:
                sql(c, "UPDATE telegram_parent_links SET credential_tag=? WHERE owner_id=?", (tag, owner))
            else:
                result = sql(c, """INSERT INTO telegram_parent_links(owner_id,telegram_key,credential_tag)
                    VALUES(?,?,?) ON CONFLICT DO NOTHING""", (owner, tg_key, tag))
                if result.rowcount != 1:
                    raise HTTPException(409, "Telegram link unavailable")
            c.commit()
        return {"linked": True, "active": True}

    @router.post("/login")
    def login(body: Assertion):
        login_budget.check()
        proof = assertion(body.init_data)
        tg_key = identity_key(secret, proof.user_id)
        with connection() as c:
            candidate = sql(c, "SELECT owner_id FROM telegram_parent_links WHERE telegram_key=?", (tg_key,)).fetchone()
        if not candidate:
            raise HTTPException(401, "Telegram sign-in unavailable; link account first")
        owner = candidate[0]
        if not telegram_login_allowed(owner):
            raise HTTPException(401, "Telegram sign-in unavailable; link account first")
        with connection() as c:
            parent = lock_parent(c, sql, is_pg, owner)
            link_row = sql(c, "SELECT credential_tag FROM telegram_parent_links WHERE owner_id=? AND telegram_key=?",
                           (owner, tg_key)).fetchone()
            if (not parent or not link_row or not verified(c, sql, owner)
                    or not hmac.compare_digest(link_row[0], credential_tag(secret, owner, parent[0]))):
                raise HTTPException(401, "Telegram sign-in unavailable; link account first")
            now = int(time.time())
            if proof.auth_date < now - MAX_AGE:
                raise HTTPException(401, "Expired Telegram session")
            consume_assertion(c, sql, secret, proof, now)
            token = make_token(owner, c)
            c.commit()
        return {"access_token": token, "token_type": "bearer"}

    @router.post("/unlink")
    def unlink(body: UnlinkRequest, owner: str = Depends(current_parent),
               authorization: str | None = Header(default=None)):
        sid = session_id(authorization)
        expected_hash = confirm_password(owner, body.password)
        with connection() as c:
            lock_confirmed(c, owner, sid, expected_hash)
            sql(c, "DELETE FROM telegram_parent_links WHERE owner_id=?", (owner,))
            # Revoke all existing sessions, including previously minted Telegram sessions.
            sql(c, "UPDATE sessions SET revoked=1 WHERE owner_id=?", (owner,))
            c.commit()
        return {"linked": False, "reauthentication_required": True}

    return router
