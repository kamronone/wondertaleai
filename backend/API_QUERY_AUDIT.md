# API query audit

Session authentication now checks active owner-bound sessions and optional
email verification in one SQL statement and one connection, rather than two
when verification is required. It does not cache authorization, remove token
signature validation or alter response formats.

Four additive indexes support owner-scoped lists of books, AI jobs,
favorites and reading progress. The books index already exists in the
private foundation migration, so use its existing name. Runtime creation
is opt-in for development/preview only (ENABLE_API_QUERY_INDEXES=false by
default); migration 015 is manual and requires existing private tables.
No historical migrations or application environment settings changed.

Verification: 10 actual pytest cases passed on the isolated SQLite helper
and synthetic schema. EXPLAIN QUERY PLAN used each of the four indexes
without a temporary sorting B-tree for the corresponding simple list query.
These checks use empty content tables and are query-plan checks, not latency
or throughput benchmarks. AI job joins, PostgreSQL execution plans, full API
startup and load tests remain unverified. Indexes add write/storage overhead;
review the production migration strategy and measure before deployment.

No remote database, provider calls or deployments were used.
