"""Shared fail-closed gates and owner-scoped synthetic video retention."""
import os


def emergency_stop_released():
    return os.getenv("CARTOON_EMERGENCY_STOP", "true").lower() == "false"


def purge_owner_expired_video(c, sql, owner, now):
    """Caller holds the parent lock; never touch another owner's rows."""
    for table in ("cartoon_synthetic_films", "cartoon_synthetic_assets"):
        sql(c, f"DELETE FROM {table} WHERE expires_at<=? AND job_id IN "
               "(SELECT id FROM cartoon_review_jobs WHERE owner_id=?)", (now, owner))
