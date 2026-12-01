# WonderTale automated browser release evidence — 1 December 2026

Verified baseline: c021969141f0cddab60f1cb97ba354836fb8f75d.
Frontend workflow 46579013332: 898 tests, zero failures/skips; TypeScript,
orthography, Vite build, assets, PWA distribution and browser smoke passed.
Browser job 142408580911: WebKit 390x844, WebKit 320x568,
Chromium 360x800 and Chromium 1440x900 each reported PASS.
Backend workflow 46579013270: all four jobs passed (secure-api, disposable
PostgreSQL, Billing Sandbox and dependency security).
Both Netlify previews and four Vercel Git statuses reported success.

The next revision extends the browser smoke with an explicitly saved
fictional demo story, two distinct consent controls, page navigation, reader
settings, persisted reading position after reload, and confirmed deletion.
This extended scenario is not yet verified by CI.

Limits: the browser contexts block Service Workers and non-local/API
requests. This is not an offline cold-start test, real iOS/Android hardware
test, production penetration test, or verification of live AI or payment
providers. No real accounts or provider calls are needed for these scenarios.
Public release remains subject to the legal, data protection and real-device
gates; the working branch must not be promoted automatically.
