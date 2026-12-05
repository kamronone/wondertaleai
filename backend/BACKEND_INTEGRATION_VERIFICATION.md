# Backend integration verification

Base revision: c6eb58ee20b554485d39b50b47ed7a1e3247bfd6.

## Executed locally
Two pytest integration cases passed (2 passed in 0.07s) on a temporary
SQLite database, combining actual source files from the branch:
api_query_optimization.py (blob c5741ee07bea2b3d95d25b98878050fd92e03c77),
auth_transactions.py (blob 7b6b23cd634b387fd5ac1a232e04f2c156f4af60),
login_attempt_budget.py (blob 68866b57e73cd7dbd11f578f65f68e07cb9f6161).
Local blob hashes matched the repository exactly.
The new helper-level integration test covers password rotation, session
revocation, recovery-token invalidation, account isolation and rollback.
It does not start secure_main or exercise the real HTTP routes.

## Prepared, not executed
Run in a fresh backend directory with requirements installed:
    python -m pytest -q test_auth_lifecycle_integration.py
    python -m pytest -q test_release_family_smoke.py

The second test runs secure_main in a clean child process, with a synthetic
SQLite database under pytest's temporary path. It exercises registration,
book creation, owner isolation, PIN setup/lock/unlock, time policy, lease,
password change and logout. It deliberately supplies no live provider or
billing credentials and does not import the app in the parent process.

## Blockers
The local sandbox cannot resolve github.com, so the complete repository could
not be cloned for a real application startup. PostgreSQL/psycopg was absent
in the local runtime. GitHub Actions workflow status could not be retrieved
through the available connector. No workflow dispatch was requested and the
existing CI workflow was not modified. Its push trigger may run independently.
Do not treat unexecuted tests or previous documentation claims as proof of
a green full-suite run. Full SQLite/API, PostgreSQL, frontend, and device
verification remain required before release.

No Neon, production data, real payments, provider calls or deployment.
