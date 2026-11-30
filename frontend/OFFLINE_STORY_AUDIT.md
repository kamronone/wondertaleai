# Offline classic story download audit

Per-book queue serializes status, downloads and removal in one JS context.
Web Locks are additionally requested when available, for cooperating tabs.
A failed operation releases the local queue. A required page with unknown
cache state fails without writing to or deleting that entry. New PNG/GIF
responses and existing entries must have status 200, exact expected media
type (excluding parameters), no redirect, no Content-Range, and no private
or no-store cache directives. Requests omit credentials and reject redirects.
Previously saved valid art is preserved when the network fails; rollback
removes only newly added entries where deletion succeeds.

Verification: 9 actual Node.js 22.16 tests passed, 0 skipped, using the
exact new test file with a temporary TypeScript 5.8 transpileModule adapter
in place of unavailable esbuild (not committed). Strict tsc --noEmit with
ES2022/DOM passed. Original module blob 4c48b146f3ed6c65ccf47579b41f857500413b5b
was checked before modification; edited module blob
fab557decf66562a37b21a811a04e01c1d63f408 and test blob
33864ccefa85aeb7c510501bdedbe8dff346ea9e. Cache and Web Locks are mocked.
Updated obsolete source assertions in three older test files; those suites
were not executed. Existing four public classic IDs and optional GIFs remain.
MIME checks do not verify image bytes. Cross-tab exclusion requires actual
Web Locks support; rollback is best effort if storage itself fails.
Service worker special PNG/GIF handlers remain a separate audit item;
no actual browser offline run, full build or real iPhone test performed.
No private library, backend, deployment or database changes.
