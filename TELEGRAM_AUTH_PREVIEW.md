# Parent-confirmed Telegram sign-in (isolated preview)

The feature is off by default. ENABLE_TELEGRAM_AUTH=true in APP_ENV=preview/development registers four endpoints and adds two tables at secure API initialization. Do not enable against the working Neon database without approval. Existing verified parent account and current password are required to link. No automatic registration or username matching. Telegram ID and assertions are keyed digests, not raw profile data. Every successful link or login consumes one signed initData assertion for its acceptance window; reopening the Mini App provides a new assertion. Password changes invalidate sign-in until the same account is re-linked. Unlink requires password and revokes all sessions. Account deletion cascades to the link.

Endpoints: GET /api/auth/telegram/status (bearer); POST /link (bearer, init_data, password); POST /login (init_data); POST /unlink (bearer, password). All under /api/auth/telegram. Uses the existing token format and verified parent account; does not bypass family content guards.

Pending: frontend parent-facing explicit link/unlink/login UI, consent UX, full integration tests on isolated PostgreSQL including concurrent linking/replay and password-reset behavior, request throttling for invalid public assertions, real client smoke tests, production approval. Successful assertions are one-use, but failed attempts may be retried; do not enable public traffic before rate limiting review. The fresh signed assertion plus password confirmation is the initial linking boundary; no separate challenge is implemented. No new bot token or production database changes were made.

Tests: python -m unittest test_telegram_miniapp test_telegram_webhook test_telegram_accounts from backend.
