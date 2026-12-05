# PWA update lifecycle audit

Base revision: cbce7cbffb6afd412338af62728ea67ba199498c.

Remove forced skipWaiting and clients.claim. The new worker follows the
browser lifecycle: an installed update waits until the old controlled
clients are gone. There is no forced reload, immediate-update button or
automatic session restart. Cache cleanup only targets recognized versioned
public shell names, not explicit story/film downloads or unknown caches.
Failed install does not run activation cleanup.

The normal npm build now stamps dist/sw.js after Vite using a SHA-256
digest of the entire emitted directory (worker cache marker normalized).
A changed build gets its own cache; identical content yields the same
name. The source worker remains v24. Deploy only the stamped dist output;
direct vite build bypasses stamping. No new dependencies.

Actual local checks: Node 22.16.0, 35 passed, 0 failed, 0 skipped.
Five lifecycle/stamp tests, thirteen runtime cache tests and seventeen
film range tests. The complete modified worker, stamp script and new
tests had local Git blobs cbbacb19b499a6ae925d428382231c2bf12154b4,
c2242fa4df5f4c61853f34b6aa93cf34c5e42925 and
c75fc315ac37034fc5e41dda84663c1816a12118. Runtime test blob
acd1332862114e7a560bd7ad33a7df7ffcd45545; film test blob
e6ca4e16b539de6acb09dfad328b1e36cc0542bb.
Other legacy version assertions updated but not rerun. Tests use mocked
worker lifecycle and temporary build directories, not actual browser
registration. Full Vite build, Netlify integration, multi-tab/device
update behavior and install-time response MIME/freshness validation
remain unverified. Old navigation can still load current online HTML
while a new worker waits; this does not guarantee atomic online deploys.
No release, database, main or live payment changes.
