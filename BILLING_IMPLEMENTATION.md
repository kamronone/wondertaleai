# WonderTale Billing v1 — implementation specification (not active)

## Plans
Currency UZS, integer minor units (tiyin). Free: 0, no paid AI quota; Plus: 3,900,000 tiyin / 20 text stories; Family: 7,900,000 tiyin / 60 text stories. One calendar-month subscription period from activation, UTC, clamp end-of-month dates. No automatic renewal until explicitly consented and provider supports it. Images and video excluded. Pilot quota remains independent until migration is authorized.

## PostgreSQL model
- billing_plans: id, version, price_minor, currency, story_limit, enabled; unique(id,version).
- subscriptions: id, owner_id FK parents, plan/version FK, status, period_start, period_end, cancel_at_period_end; partial unique index on owner for active subscriptions.
- payment_orders: id, owner_id, plan/version, amount_minor, currency, provider, state, idempotency_key, created_at; unique(owner_id,idempotency_key).
- payment_events: provider, event_id, order_id, payload_digest, received_at, processed_at; unique(provider,event_id).
- quota_reservations: owner_id, subscription_id, period_start, request_id, state, created_at; unique(owner_id,request_id).
- refunds: id, order_id, amount_minor, provider_ref, state; unique(provider_ref).
All timestamps timezone-aware; amount and quota nonnegative; foreign keys and transaction locking mandatory. No card numbers, CVV or child data in billing records.

## API contract (future)
GET /api/billing/plans — published versioned plans.
GET /api/billing/status — authenticated owner, subscription state, period and remaining quota, explicit payments_enabled.
POST /api/billing/orders — authenticated parent, plan ID, idempotency key; server resolves price, returns provider-hosted checkout only if enabled.
GET /api/billing/orders — owner-scoped paginated history.
POST /api/billing/subscription/cancel — owner-scoped cancellation at period end.
Provider-specific authenticated callbacks — verify signatures/authentication, merchant, amount, currency, order and provider transaction identity; persist event and transition atomically. Never activate from browser redirect.
Refunds restricted to authorized operators and reconciled against provider settlement.

## State and quota
Order: pending -> paid | failed | expired; paid -> partially_refunded | refunded. Reject invalid or duplicate transitions without granting duplicate entitlement. Activation and event recording in one transaction. A renewal starts at max(now, existing period end); upgrades require explicit proration policy before enabling. Expired subscriptions deny new paid generations. Reserve quota atomically with AI job creation, commit on success, release only on confirmed eligible failure; keep separate provider spend counters and global budget even on failures. Reconcile abandoned reservations. Never trust frontend limits.

## Release gates
Feature flag BILLING_ENABLED defaults false. No real payment credentials or migrations until separately authorized. Choose Payme or Click after merchant onboarding and review of current official provider protocol; use sandbox first. Verify duplicate callbacks, amount mismatch, forged callbacks, concurrent quota requests, cross-account access, expiry, cancellation, refunds, crash recovery, reconciliation and privacy. Publish approved legal operator, terms and refund policy before collecting money. No live charges in this phase.

## Scope
Documentation only. Existing backend, database, main and production unchanged. This specification is not a deployed billing system.

## Sandbox migration audit
The billing PostgreSQL lifecycle and concurrency suites previously selected all migrations with prefixes 001–008. The private and billing tracks share these numeric prefixes, so that selection now includes unrelated files and fails the eight-file assertion. Both suites now use an explicit manifest of the eight billing filenames, in dependency order. The loader reads the entire manifest before executing its SQL, removes the current files' outer transaction envelope so the test fixture owns the transaction, and rejects malformed envelopes. It is a test helper for these trusted static migrations, not a general SQL parser or production migrator. The existing Docker test script includes its regression tests. No migration files, plan prices or live payment switches were modified.

Verification: 5 actual local pytest cases passed (0.04s), against synthetic files: exact ordering, exclusion of unrelated private files, missing-file failure, and three malformed envelopes. PostgreSQL, payment callbacks, actual migration execution and full billing tests have not yet been run. Main, Production and Neon were not modified.

## Subscription lifecycle audit
Cancellation now records intent once and preserves current paid access until the
exclusive period-end boundary. Renewal quotes explicitly distinguish estimates
from checkout, state that automatic renewal is disabled, and include the
proposed plan story limit. Existing policy is preserved: no early activation
or mid-period plan change; renewals after expiry start a new calendar month
from the activation time (UTC, clamp to last day of target month). This does
not preserve an original end-of-month anniversary across renewals.

Four local pytest tests passed (rerun: 4 passed in 0.03s) with the actual
modified subscription module and billing domain, using an SQLite adapter
that removes PostgreSQL row-lock syntax. These are SQL-contract tests, not
PostgreSQL concurrency verification. A new PostgreSQL integration test
covers expiry, rollback on early activation, replay, and a new quota
period on switching Plus to Family. It was added but not executed.
No live API, prices, migrations, provider credentials, payments or database
settings were changed. Real PostgreSQL verification remains required.

## Payme local sandbox input audit
Strict UTF-8 JSON parsing rejects duplicate object members at every depth,
non-finite numbers, invalid encoding, bodies over 64 KiB and nesting deeper
than 16. Bad Basic credentials are rejected before the database connection;
the dispatcher retains its own authentication check. The auth header is
limited to 4096 characters. An existing pending CreateTransaction reservation
cannot be replayed against a non-pending order or a provider timestamp beyond
the existing future-time tolerance. No payment activation policy or prices
were changed. This is internal sandbox hardening, not certification of the
current external Payme protocol.

Actual local verification: 14 pytest cases passed in 0.04s for the input
helper (initial depth test exposed a Python 3.13 behavior difference; explicit
depth validation fixed it). Blob hashes were recorded for comparison.
The HTTP handler, authentication change, transaction replay change, real
PostgreSQL and actual provider callback lifecycle were not executed.
No live payment credentials, database writes, provider calls or deployments.

## Click local sandbox input audit
The local callback now bounds the body before copying chunks and rejects
malformed percent escapes, invalid UTF-8, duplicate decoded keys, empty
forms, control characters, overly long fields and more than 32 fields.
Original decoded strings are preserved for signature verification. Invalid
signatures are rejected before opening PostgreSQL, preserving the existing
prepare/complete error shape. Internal handlers retain signature checks.

Verification: 16 actual local pytest cases passed (0.05s) for the decoder.
The HTTP adapter and real PostgreSQL payment lifecycle were not executed.
The provider-specific signature and state transition protocol were not changed
or certified against current external Click documentation. In particular the
existing Complete signature does not bind the error field; independently
verify provider outcome and authenticated transport requirements before any
live payment activation. Sandbox-only, no external payment requests or live
credentials, no real database changes.

## Refund reconciliation audit
The trusted internal reconciliation handler now uses a nested transaction
(savepoint with an existing psycopg transaction) to roll back all changes
on error, even if an outer caller catches that error and continues.
Full-refund revocation verifies the linked subscription's owner, plan ID
and plan version against its payment order before changing the subscription.
The refund must still be independently verified with the provider; this is
not a refund API or authorization to transfer money. Inconsistent historical
links require manual investigation, not automatic repair.

Local verification: six actual pytest cases passed in 0.06s using the updated
reconciliation and revocation function excerpts, real subscription locking
helper, and a synthetic SQLite adapter that strips PostgreSQL row locks.
Covered partial/full reconciliation, duplicate and conflicting outcomes,
over-refunds, and rollback on missing, foreign-owner or wrong-plan links.
Full PostgreSQL locking/concurrency, real provider settlement and the
request_refund entry point were not executed. No migration, price, payment
setting, remote database or deployment was changed.

## Promotion transaction audit
Promotional order creation, cancellation and explicit sandbox expiry now
use conn.transaction() to preserve atomicity even when an outer caller
catches an exception. Existing owner and promotion row locks, pricing,
idempotency and 30-minute explicit expiry policy are unchanged. Payme/Click
orders cannot be expired by this sandbox-only function. No automatic expiry
scheduler, live checkout or promotion creation was activated.

Local verification: 4 pytest cases passed in 0.05s using the modified
billing_promotions module, subscription helper and domain with a synthetic
SQLite adapter (PostgreSQL row-lock clauses removed). Injected failures
verify rollback when order insertion precedes reservation failure or an
order transition precedes release failure. Replay, owner scope, usage cap,
expiry boundary and discount arithmetic were checked. Real PostgreSQL
concurrency, HTTP routes and provider reconciliation remain untested.
No remote database, migration, payment or environment settings changed.

## Gift subscription audit
Redeeming a gift now requires an explicitly linked paid order with matching
purchaser, plan and plan version. The query locks only the gift row; refund
paths lock the order first and must recheck gift state. Gift order creation,
redemption and sandbox gift refund reconciliation use a nested transaction
so partial changes roll back on exceptions. Existing code hashing, expiry
and same-owner replay rules remain unchanged. A historical standalone gift
without a matching paid order cannot be redeemed; investigate manually.
No real payment activation or existing data repair was performed.

Verification: 8 local pytest cases passed (0.04s) for the exact new
gift_transactions module and its test file, using synthetic SQLite and
savepoints. The tests exercise the paid-order query, six inconsistent-link
cases and decorator rollback on injected failure. The modified billing_gifts
integration, PostgreSQL locking and concurrent redemption/refund, HTTP
routes and provider settlement were not executed. No migrations, production
database, credentials, live payment or deployment changes.

## Paid story quota audit
The staged quota repository now shares a single read model for subscription
period/version, committed and reserved stories, remaining allowance and full
refund exposure. The write path still locks the parent first and requests a
subscription row lock. Full pending/completed refunds block new reservations,
including an inconsistent active subscription with a completed full refund.
Partial refunds retain the existing quota policy; failed refunds do not
count. Released reservations and earlier periods are excluded. A duplicate
request still cannot start another generation. A snapshot alone never grants
permission to call a provider. Use timezone-aware UTC datetimes in PostgreSQL.

Verification: six actual local pytest cases passed in 0.04s for the new
snapshot helper on synthetic SQLite, with PostgreSQL lock syntax stripped.
Checked owner/period/version scope, usage, reserved/committed/refund states
and quota exhaustion. The modified reserve_story integration and PostgreSQL
locking were not executed. No main API wiring or actual AI generation,
payment activation, migrations, remote DB or environment changes. Free has
no paid quota; Plus/Family proposed limits remain 20/60. The existing pilot
daily limits remain separate. Before wiring live AI, verify job/idempotency
atomicity, provider spend caps, refund reconciliation, and full PostgreSQL
tests. This is an internal staged integration, not a paid feature release.
