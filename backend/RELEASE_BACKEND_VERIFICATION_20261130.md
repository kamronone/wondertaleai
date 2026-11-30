# Backend release verification — 2026-11-30

Audited base: c526ad31d0bab8cb72311d8c85654514138b447d.

Existing GitHub Actions run 46417544441 (not manually triggered here):
- PostgreSQL 16 integration: 9 passed, 1 warning (job 141843981415).
- Python compilation: passed.
- Secure API first test batch: 212 passed, 3 failed, 1 warning (job 141843981799).
- Subsequent secure API batches skipped after the failure.

This change updates two stale test call sites (login attempt reservation and
authenticated book deletion during sequel generation) and distinguishes
specific multiword scene signals from generic object signals. The legacy
personal-character planner remains unchanged.

Independent local rerun at the audited base: 12 passed in 0.06 s, Python
3.13.5, pytest 9.0.2. Exact Git blob hashes verified for all six files:
- auth_transactions.py c65d3b05429d5d424d00ce17fe0a18c57b896041
- test_child_session_guard.py 8abea981f97bddd79cec56b84c3b50a2c32b2a30
- billing_refunds.py e9a9a6ca2b5d3fdc09ae03b2cb5348c951ef41ba
- test_refund_request_link.py ab58149835f899d51ab32b640a50467b4ff1c7f3
- billing_subscriptions.py 568404c8ca2ece9fbc36c3ccd220bee63ee3a2c3
- billing_domain.py 71f3edd9a9fc2d74394380fb0b61f0ca64cdfd2c

The local tests use SQLite and mocked PostgreSQL lock queries, not a live
PostgreSQL server. Local repository clone failed due to DNS resolution.
The existing frontend workflow (run 46417544430) also failed; production
build was skipped. New revision requires fresh full CI results before
release. No live payment, paid AI call, working database migration or
production deployment was performed.
