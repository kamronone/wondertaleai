-- Manual migration: dedicated WonderTale database only.
-- Review lock duration and existing indexes on isolated PostgreSQL before use.
BEGIN;
SET LOCAL lock_timeout = '15s';
SELECT pg_advisory_xact_lock(628846304910137821::bigint);
CREATE INDEX IF NOT EXISTS wondertale_books_owner_created_idx ON books(owner_id, created_at DESC);
CREATE INDEX IF NOT EXISTS wt_ai_jobs_owner_created_idx ON ai_jobs(owner_id, created_at DESC, id DESC);
CREATE INDEX IF NOT EXISTS wt_favorites_owner_created_idx ON book_favorites(owner_id, created_at DESC);
CREATE INDEX IF NOT EXISTS wt_progress_owner_updated_idx ON reading_progress(owner_id, updated_at DESC);
COMMIT;
