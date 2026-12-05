"""Offline, non-secret diagnostic for a disabled text-AI preview pilot.

Never import the API (schema initialization), load dotenv, or contact providers.
The check validates configuration shape, not ownership or real credentials.
"""
import json
import os
import re
from urllib.parse import urlsplit, parse_qs


def https_origin(value):
    try:
        url = urlsplit(value)
        return (url.scheme == "https" and bool(url.hostname)
                and url.username is None and url.password is None
                and url.path in ("", "/") and not url.query and not url.fragment
                and not any(c.isspace() for c in value)
                and url.port in (None, 443))
    except ValueError:
        return False


def preview_database(value):
    try:
        url = urlsplit(value)
        tls = parse_qs(url.query, keep_blank_values=True).get("sslmode", [])
        return (url.scheme in ("postgresql", "postgres")
                and bool(url.hostname) and bool(url.username)
                and bool(url.password) and bool(url.path.strip("/"))
                and not url.fragment and not any(c.isspace() for c in value)
                and tls in (["require"], ["verify-ca"], ["verify-full"]))
    except ValueError:
        return False


def check_config(env):
    issues = []
    def require(ok, code):
        if not ok:
            issues.append(code)
    require(env.get("APP_ENV") == "preview", "PREVIEW_ENV_REQUIRED")
    require(preview_database(env.get("DATABASE_URL", "")), "POSTGRES_TLS_REQUIRED")
    require(len(env.get("AUTH_SECRET", "").strip()) >= 32, "AUTH_SECRET_REQUIRED")
    require(bool(env.get("OPENAI_API_KEY", "").strip()), "PROVIDER_KEY_REQUIRED")
    require(env.get("REQUIRE_EMAIL_VERIFICATION", "").lower() == "true",
            "EMAIL_VERIFICATION_REQUIRED")
    origin = env.get("PUBLIC_APP_ORIGIN", "")
    cors = [x.strip() for x in env.get("CORS_ORIGINS", "").split(",") if x.strip()]
    require(https_origin(origin), "PUBLIC_HTTPS_ORIGIN_REQUIRED")
    require(bool(cors) and all(https_origin(x) for x in cors)
            and origin.rstrip("/") in {x.rstrip("/") for x in cors},
            "EXPLICIT_HTTPS_CORS_REQUIRED")
    emails = [x.strip().lower() for x in env.get("AI_ALLOWED_EMAILS", "").split(",") if x.strip()]
    require(1 <= len(set(emails)) <= 2 and len(emails) == len(set(emails))
            and all(re.fullmatch(r"[^\s@*,]+@[^\s@*,]+\.[^\s@*,]+", x) for x in emails),
            "EXPLICIT_PILOT_EMAILS_REQUIRED")
    for name in ("MAX_AI_STORIES_PER_DAY", "MAX_AI_PROVIDER_ATTEMPTS_PER_DAY"):
        require(env.get(name) in ("1", "2"), name + "_PILOT_LIMIT_REQUIRED")
    for name in ("ENABLE_TEXT_AI", "ENABLE_AI_JOBS", "ENABLE_BILLING_AI_PREVIEW",
                 "ENABLE_AI_ILLUSTRATIONS", "ENABLE_DEV_VEO_PAID_PILOT"):
        require(env.get(name, "false").lower() == "false", name + "_MUST_BE_OFF")
    return {"configuration_shape_ok": not issues, "issues": issues,
            "provider_called": False, "database_contacted": False,
            "activation_authorized": False}


def main():
    result = check_config(os.environ)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["configuration_shape_ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
