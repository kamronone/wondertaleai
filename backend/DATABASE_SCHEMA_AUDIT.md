# Backend database audit: schema initialization and reading ownership

Scope: branch-only change. No live migration has been applied.

## Findings and changes
- Runtime schema creation and manual PostgreSQL migrations were separate.
  The generation_quota table was initialized after the main schema transaction.
  Move it inside init_schema so the complete runtime bootstrap can roll back.
- Serialize runtime bootstrap using a transaction-scoped PostgreSQL advisory
  lock (15 second lock timeout), or SQLite BEGIN IMMEDIATE. The manual new
  migration uses the same PostgreSQL lock. Historical migrations do not yet
  share it; do not run them concurrently with API startup.
- SQLite transaction context managers do not close connections. Explicitly
  close them after commit/rollback and use a bounded 15 second lock wait.
- Favorites and reading progress had separate parent and book references.
  The new optional integrity check enforces the owner/book pair at database
  level via PostgreSQL composite foreign keys or SQLite triggers. Existing
  mismatches cause an error, not destructive automatic repair.

## Isolated verification
Run from backend:
  python -m pytest -q test_schema_integrity.py

Four local tests passed against the same helper/test source: three real
SQLite tests and one mocked PostgreSQL lock contract. No live PostgreSQL
connection, complete secure_main startup, or full integration suite was run.

## Migration order
Do not apply all SQL files in lexical order: billing migrations have duplicate
numeric prefixes and depend on the private foundation. Track applied files by
full filename, not numeric prefix; billing files are manual and some are not
idempotent. Existing deployments require inventory before replay.

Private foundation track: 001_private_foundation, 002_family_reading,
003_verified_email, 004_ai_request_idempotency, 005_ai_completion_tombstones,
006_durable_ai_jobs, 007_private_illustration_jobs through
013_illustration_parent_consent, then 014_reading_owner_integrity.
This is not yet a complete migration manifest for all experimental runtime
tables. Never apply billing migrations implicitly.

Enable ENABLE_READING_OWNER_INTEGRITY=true only in a dedicated development or
preview DB after checking legacy ownership; default false. Alternatively apply
014_reading_owner_integrity.sql explicitly to the isolated PostgreSQL DB.
The new migration is deliberately separate from existing migration files.
No production migration or data cleanup has been approved.

Remaining audit: all other media/job ownership pairs, runtime-only schema
coverage, PostgreSQL integration, epoch INTEGER/BIGINT consistency,
billing migration ledger, and retention/cascade verification.
