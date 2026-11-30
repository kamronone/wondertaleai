# PWA final local verification

Base revision: ed74d47803b26d82f59febfabe474fc2b7e9357d
Date: 2026-11-30.

## Executed checks

Node.js 22.16.0: two combined runs of the same six test files, each
50 passed, zero failures, zero skipped. The second run used the exact
new npm test:pwa command in a temporary fixture directory (0.84s).
All ten source/test files below were compared against current Git blob
hashes. Strict TypeScript 5.8.3 noEmit ES2022/DOM compilation of the
offline reader module also passed.

| Suite | Passed |
| --- | ---: |
| Runtime cache | 13 |
| Offline film ranges | 17 |
| Update lifecycle and build stamping | 5 |
| Installation metadata | 4 |
| Offline reader transactions | 9 |
| Image size audit | 2 |
| Total distinct tests | 50 |

Exact verified blobs:

- public/sw.js: 5fd71b52fbe6841733a448f3fcd2ebb63ef8bc8c
- scripts/stamp-sw.mjs: c2242fa4df5f4c61853f34b6aa93cf34c5e42925
- tests/pwa_runtime_cache.test.mjs: 2a8a010a9199a43d50cdbb3d871e0181727f41bc
- tests/pwa_film_range.test.mjs: e6ca4e16b539de6acb09dfad328b1e36cc0542bb
- tests/pwa_update_lifecycle.test.mjs: 296bc03f49a47591f6a6f73df1d3de5da7a2436b
- tests/pwa_install_metadata.test.mjs: fa2d73bb89ff89702b2194e3b3941fd2de8d2ac6
- src/reader_offline_art.ts: fab557decf66562a37b21a811a04e01c1d63f408
- tests/reader_offline_transactions.test.mjs: 33864ccefa85aeb7c510501bdedbe8dff346ea9e
- scripts/audit-image-sizes.mjs: d19c36661e01ae87a3e1f6126ddf67e01542fb98
- tests/image_size_audit.test.mjs: 33dc1ca657c7041245ced71396b52c95f2abff9d

The browser/Cache API/Web Locks are simulated. Tests of the TS reader
used a temporary TypeScript transpileModule adapter in place of unavailable
esbuild; that adapter is not part of the repository. The rest used Node
directly. No real provider or private user data was used.

## Reproducible commands

From the frontend directory after installing the project's dependencies:

    npm run test:pwa
    npm run verify:pwa

The first command is the focused six-suite regression check, not the
complete frontend suite. The second runs the full existing npm test,
production build with cache stamping, dist checks including PNG icon
headers and dimensions, and strict classic artwork verification. It stops
at a failing command; it does not certify device behavior or reject every
possible skipped test. The second command was not executed. No automatic
deployment or CI dispatch was added. Dependency versions are unchanged.

## Release blockers and device checklist

Full Git checkout failed in the local runtime because github.com could
not be resolved. Vite and the complete project dependencies are absent.
Full frontend tests/build, real emitted bundle inspection, and hosting
response headers have not been verified.

- [ ] Full build and all frontend tests, including new deferred-admin tests.
- [ ] Validate actual installation PNGs and stamped worker in dist.
- [ ] iPhone Safari: add to home screen, launch, check icon, standalone
  layout, safe areas, orientation and hidden installation instructions.
- [ ] Android Chrome: install and launch, maskable icon and navigation.
- [ ] Download a public classic, disable network, reopen and turn all pages.
- [ ] Play saved public film offline, seek, switch subtitle language.
- [ ] Interrupt downloads; ensure prior valid files survive and removal works.
- [ ] Update with multiple tabs open; confirm new build waits and saved
  story/film downloads survive.
- [ ] Confirm private/auth/admin/API responses never enter public caches.
- [ ] Verify offline shell installation MIME/freshness; audit remaining
  special PNG/GIF handlers and cartoon download/write atomicity.
- [ ] Measure actual JS chunks and startup time. Physical image compression
  and removal of 3,892,630 duplicate tracked bytes remain unimplemented.
- [ ] Run desktop and mobile network/low-storage regression checks.

Stage 42 local code audit and the focused checks are complete, but the
PWA release gate is not passed. The project can advance to staged AI work
without enabling providers or publishing production. No deployment,
database, payment, or main branch change.
