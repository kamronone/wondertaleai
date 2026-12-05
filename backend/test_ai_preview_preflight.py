import json
import pytest
from ai_preview_preflight import check_config


def good():
    return {
        "APP_ENV":"preview",
        "DATABASE_URL":"postgresql://synthetic:fake-password@db.example.invalid/test?sslmode=require",
        "AUTH_SECRET":"a" * 48,
        "OPENAI_API_KEY":"synthetic-no-network-key",
        "REQUIRE_EMAIL_VERIFICATION":"true",
        "PUBLIC_APP_ORIGIN":"https://preview.example.invalid",
        "CORS_ORIGINS":"https://preview.example.invalid",
        "AI_ALLOWED_EMAILS":"synthetic@example.invalid",
        "MAX_AI_STORIES_PER_DAY":"1",
        "MAX_AI_PROVIDER_ATTEMPTS_PER_DAY":"1",
    }


def test_valid_shape_does_not_authorize_or_contact_services():
    result = check_config(good())
    assert result == {"configuration_shape_ok":True, "issues":[],
                      "provider_called":False, "database_contacted":False,
                      "activation_authorized":False}


@pytest.mark.parametrize("name,value,issue", [
    ("APP_ENV","production","PREVIEW_ENV_REQUIRED"),
    ("DATABASE_URL","sqlite:///local.db","POSTGRES_TLS_REQUIRED"),
    ("DATABASE_URL","postgresql://user:secret@db.invalid/test?sslmode=disable","POSTGRES_TLS_REQUIRED"),
    ("AUTH_SECRET","short","AUTH_SECRET_REQUIRED"),
    ("OPENAI_API_KEY","","PROVIDER_KEY_REQUIRED"),
    ("REQUIRE_EMAIL_VERIFICATION","false","EMAIL_VERIFICATION_REQUIRED"),
    ("PUBLIC_APP_ORIGIN","https://user:secret@preview.example.invalid","PUBLIC_HTTPS_ORIGIN_REQUIRED"),
    ("CORS_ORIGINS","*","EXPLICIT_HTTPS_CORS_REQUIRED"),
    ("AI_ALLOWED_EMAILS","*","EXPLICIT_PILOT_EMAILS_REQUIRED"),
    ("MAX_AI_PROVIDER_ATTEMPTS_PER_DAY","999","MAX_AI_PROVIDER_ATTEMPTS_PER_DAY_PILOT_LIMIT_REQUIRED"),
    ("ENABLE_TEXT_AI","true","ENABLE_TEXT_AI_MUST_BE_OFF"),
    ("ENABLE_AI_JOBS","true","ENABLE_AI_JOBS_MUST_BE_OFF"),
    ("ENABLE_DEV_VEO_PAID_PILOT","true","ENABLE_DEV_VEO_PAID_PILOT_MUST_BE_OFF"),
])
def test_invalid_configuration_blocks_pilot(name, value, issue):
    env = good()
    env[name] = value
    result = check_config(env)
    assert not result["configuration_shape_ok"]
    assert issue in result["issues"]
    assert not result["activation_authorized"]


def test_report_never_contains_environment_values():
    env = good()
    env["MAX_AI_STORIES_PER_DAY"] = "private-sentinel-123"
    report = json.dumps(check_config(env))
    for value in (env["DATABASE_URL"], env["AUTH_SECRET"], env["OPENAI_API_KEY"],
                  env["AI_ALLOWED_EMAILS"], env["MAX_AI_STORIES_PER_DAY"]):
        assert value not in report
