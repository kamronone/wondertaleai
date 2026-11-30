# PWA runtime cache audit

Runtime public cache v22 now checks full 200 basic responses, rejects
redirected responses and private/no-store/no-cache directives, and matches
the extension to an explicit MIME allowlist. Invalid cache entries are
ignored. Runtime cache read/write errors do not suppress a successful
network response. Query variants and partial range requests bypass the
generic public cache. Explicit story and film download caches are preserved.

Scope: only the generic public asset runtime path; special network-first
PNG/GIF handlers, install precaching, navigation fallback and explicit
download routines are unchanged. They need separate verification. The
conservative MIME and cache-control rules may reduce offline runtime coverage
for assets served with no-cache or uncommon MIME types. Verify actual
hosting headers before release.

Executed locally with Node 22.16.0: 13 tests passed, no skips, against the
complete edited worker (original Git blob 0882fedb9b9ebf555985e263ab5ee6799aa3c92d).
Edited worker blob fd6d6fb617bb7ae7b35181cd9124d8a9d7f13693; test blob
095582a1b43c69c30cb2e81aebedcd658e8d37cf. Node VM with simulated Cache API,
not a real browser/service worker lifecycle. Updated stale v20 assertions
and the legacy public-response mock; those existing suites have not been
rerun. Full frontend build, browser offline tests and device verification
remain required. No deployment, backend, Neon or production changes.
