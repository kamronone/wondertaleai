# JavaScript load audit

Base revision: d88d4a481cbc3e1cbfe42433b84a51c09b790e11.

AdminOverviewPanel, BillingDashboard (the standalone preview demo), and
BillingSandboxPanel now use React.lazy. Each render path has a local
Suspense and error boundary. The existing hostname-based demo guard,
authenticated overview flag, development sandbox flag and account key
are unchanged. Main story reader, legal documents and demo generation
remain synchronous. Administrative chunks are online-only; no change
to the service worker's precache rules. A failed import displays a
localized message instead of reloading or silently losing app state.

Six static source checks passed during patch preparation. Added four
Node source-regression tests and updated the existing admin gate
assertion; the Node test suite has not been run in a full checkout.
React rendering, TypeScript project compilation, Vite production
chunk graph, compressed byte sizes and actual startup latency remain
unverified. No claim of measured speedup. Build and device checks are
required before preview or release. No dependency, payment, backend,
database, main or deployment changes.
