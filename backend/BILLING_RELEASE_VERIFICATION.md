# Billing verification and release gates

Base revision: dbf3cdc9e72fd523984c6a1a1c088db6e8045a00.

## Actual local verification (2026-11-30)

Eight contract test files were collected in one temporary directory with
their complete dependency modules. Git blob hashes for all 18 Python files
matched the base revision, including the full refund and entitlement modules.
No application credentials, external provider or remote database was used.
The final combined run using the revised script returned 63 passed in 0.12s.

| Suite | Passed |
| --- | ---: |
| Migration manifest | 5 |
| Subscription lifecycle | 4 |
| Payme form/JSON input (JSON decoder only) | 14 |
| Click form input | 16 |
| Refund reconciliation atomicity | 6 |
| Promotion atomicity | 4 |
| Gift transaction helpers | 8 |
| Quota snapshot | 6 |
| Total | 63 |

The pricing CSS static Chromium fixture was also rerun: nine layout checks
passed across three widths and three themes. Not a full React application
build or device test. These are unit/SQL contract and static layout tests,
not real PostgreSQL concurrency or payment integration certification.

## Runner
`bash scripts/test-billing-local.sh --contracts` runs only the eight
audited contract suites, without Docker.
`bash scripts/test-billing-local.sh` requires Docker Compose, creates a
separate project and uses the existing local-only test database at port
55432. The port must be unused; do not reuse a database or remote tunnel.
The full runner fails if any collected test is skipped. A unique project
name prevents cleanup from deleting an unrelated run's containers.
Connection-related inherited PostgreSQL variables are cleared before tests.
The existing local compose file and migration files are unchanged.

The script passed bash syntax checking and its contract mode ran all 63
tests. Full mode correctly returned exit code 2 because Docker was absent
in this runtime. Script blob: 7f3f54daf63f71900b17ea199042d7be38ac83cf.
The Docker branch and JUnit no-skip check have not been executed.

## Release blockers

- Full billing lifecycle, PostgreSQL row locks/concurrency and migrations
  must pass on a disposable local PostgreSQL instance.
- Real HTTP sandbox endpoints and current provider requirements must be
  verified with approved test credentials, separately from the local adapter.
- The main API still reports proposed prices and separate pilot AI quotas;
  paid subscription/AI job integration is not enabled.
- Full frontend build, real browser/device checks and approved legal/refund
  policy are outstanding. No automatic renewal.
- No real payment credentials, billing migration against Neon, payment
  activation, main change or deployment has been authorized or performed.

All nine earlier audit work items have code changes. The tenth work item,
full integration verification, remains blocked. Do not represent this
report as a production-ready billing system.

## CI extension (2026-12-01)

The private backend workflow now defines a separate PostgreSQL 16 billing
service on port 55432. The runner's `--ci-service` mode requires the exact
disposable CI DSN and GitHub Actions context, clears inherited connection
settings, runs the contract and full billing suites, and fails for skipped
tests. The refund entitlement-link tests are included in both local and CI
runs. This does not enable payment routes or use external credentials.
Results must be confirmed from the workflow run; the configuration alone
is not evidence of a successful integration test.
