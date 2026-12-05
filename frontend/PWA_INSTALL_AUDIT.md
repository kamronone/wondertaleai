# PWA installation metadata audit

Canonical manifest and icon URLs in HTML now match the precache. The worker
v25 includes Apple touch and Android maskable icons in core installation,
and serves the public manifest through the MIME-checked runtime cache.
Existing manifest ID, launch scope, orientation, theme, icon artwork and
download cache names remain unchanged. The home installation guide is hidden
in standalone/fullscreen display modes and for legacy iOS navigator.standalone.

The four PNG icons exist in the Git tree. The connector refused binary blob
retrieval, so actual PNG dimensions/quality were not verified. Added header
and dimension checks to the existing npm run check:dist script (180, 192,
512 and 512 pixels). This script is not automatically executed by npm build.

Actual local Node 22.16.0 run: 39 passed, 0 failed, 0 skipped (four new
metadata tests plus 35 existing lifecycle/runtime/range tests). Worker
blob 5fd71b52fbe6841733a448f3fcd2ebb63ef8bc8c; new test blob
fa2d73bb89ff89702b2194e3b3941fd2de8d2ac6. Runtime and lifecycle tests updated.
Mock Cache API only; no actual Android installation, Safari standalone,
icon decode, splash screen, safe-area rendering, CSS cascade, full TypeScript
build or check:dist execution. Manifest caching depends on hosting MIME and
cache-control headers. Other version assertion suites not rerun.
No new native install prompt, no deployment or live data changes.
