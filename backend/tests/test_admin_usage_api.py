import sqlite3
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from admin_usage_api import build_admin_usage_router, usage_snapshot

@pytest.mark.parametrize("identity", [None, False, 1, "true"])
def test_usage_requires_admin(identity):
    app = FastAPI()
    def db():
        pytest.fail("unauthorized request reached database")
    app.include_router(build_admin_usage_router(lambda: identity, db))
    assert TestClient(app).get("/api/admin/ai-usage").status_code == 403

def test_reservations_are_not_charges(monkeypatch):
    for name, value in {"MAX_AI_STORIES_PER_DAY":"10","MAX_AI_PROVIDER_ATTEMPTS_PER_DAY":"8","MAX_ILLUSTRATIONS_PER_DAY":"4","PHOTO_EDIT_DAILY_GLOBAL_MICRO_USD":"2000000"}.items():
        monkeypatch.setenv(name,value)
    day="2026-11-29"
    with sqlite3.connect(":memory:") as db:
        db.executescript("""
          CREATE TABLE generation_global_quota(day TEXT,used INT);
          CREATE TABLE generation_provider_attempts(day TEXT,used INT);
          CREATE TABLE illustration_daily_quota(day TEXT,used INT);
          CREATE TABLE photo_ai_daily_budget(day TEXT,reserved_micro_usd INT);
          CREATE TABLE illustration_jobs(id TEXT,status TEXT);
          CREATE TABLE illustration_billing_reviews(job_id TEXT,charge_status TEXT,amount_micro_usd INT);
          INSERT INTO generation_global_quota VALUES('2026-11-29',3);
          INSERT INTO generation_provider_attempts VALUES('2026-11-29',5);
          INSERT INTO photo_ai_daily_budget VALUES('2026-11-29',900000);
          INSERT INTO illustration_jobs VALUES('a','completed'),('b','needs_review'),('c','failed'),('d','queued');
          INSERT INTO illustration_billing_reviews VALUES('a','charged',120000),('b','unknown',NULL);
        """)
        class Adapter:
            def execute(self, query, args=()):
                return db.execute(query.replace("%s","?"), args)
        result=usage_snapshot(Adapter(),day)
        assert result["stories"] == {"used":3,"configured_cap":10}
        assert result["text_attempts"] == {"used":5,"configured_cap":8}
        assert result["illustrations"] == {"used":0,"configured_cap":4}
        assert result["photo_budget"]["reserved_micro_usd"] == 900000
        assert result["image_charge_reviews"]["confirmed_micro_usd"] == 120000
        assert result["image_charge_reviews"]["unknown"] == 1
        assert result["image_charge_reviews"]["unreviewed_terminal"] == 1
        assert result["provider_total_micro_usd"] is None
        monkeypatch.setenv("MAX_AI_PROVIDER_ATTEMPTS_PER_DAY","bad")
        monkeypatch.setenv("PHOTO_EDIT_DAILY_GLOBAL_MICRO_USD","999999999")
        invalid=usage_snapshot(Adapter(),day)
        assert invalid["stories"]["configured_cap"] == 0
        assert invalid["text_attempts"]["configured_cap"] == 0
        assert invalid["photo_budget"]["configured_cap_micro_usd"] == 0
