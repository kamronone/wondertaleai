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


## Extended browser verification

Revision 69539f97ed6d6ef43796649de8895ad41f7800ad passed frontend run
46579392347 (898 tests plus all four expanded browser scenarios) and all
four backend jobs in run 46579392389. Fictional story creation, consent,
storage, page progress, reader settings, reload and deletion passed.
The new Chromium PWA test allows Service Workers, verifies the stamped
cache and controlled document, closes the first page, disables the network,
opens a fresh page, checks the saved demo story and turns a page offline.
It also rejects private and cross-origin cache entries and checks that an
offline API request cannot receive a cached shell. Its result is pending.
This is not a physical-device installation or a browser-process restart.


## Offline navigation regression

Revision b0d5b29d41fd791f953668ba486f2bd255ef015b: backend workflow
46579702207 succeeded; all four ordinary browser scenarios passed in
frontend workflow 46579702215. The new offline navigation failed with
ERR_INTERNET_DISCONNECTED at the fresh page.goto, despite the previous
controlled document and cache inventory checks. Netlify previews succeeded;
Vercel reported build-rate-limit. The worker previously bypassed reload
before checking navigation mode. The candidate fix keeps public root
navigation network-first with a preinstalled-shell fallback on network
failure (including reload); explicit no-store, queries, authenticated and
non-shell routes remain excluded. The browser test no longer intercepts
same-origin requests. Three regressions cover the changed boundary.
These changes are not yet verified by CI; root cause of the observed
browser error is not confirmed until the real-browser test passes.


## Offline shell resource regression

Revision 93630098f763b5ff2e9fe478c01f27dc9f6123a5: backend CI passed,
all four online browser scenarios passed. Frontend run 46580491861
passed the offline navigation response-from-worker, offline state and
controller assertions, but timed out waiting for the rendered hero.
A separate code defect was found: install precaches public hashed
JS/CSS even when the host sends no-cache; runtime reads rejected those
responses, requiring a network connection to execute the installed app.
The new candidate allows revalidation-only cached hashed JS/CSS reads
without relaxing runtime writes or private/no-store/MIME restrictions.
Two new regression tests cover that boundary. Browser diagnostics now
report public build resource headers and failed build requests.
The actual offline root cause and successful rendering remain subject to CI.


## Installed asset lookup regression

Revision c02dc678021de308356aeb67b0d12579336e7c21: backend green,
903 frontend tests and four ordinary browser scenarios passed.
Offline HTML came from the worker, but three cached JS/CSS files failed
with ERR_INTERNET_DISCONNECTED. Inventory confirmed no-cache headers.
The new candidate treats hashed public JS/CSS as installed resources
even on browser reload, with a canonical Cache Storage lookup for
Origin/Accept-Encoding-only Vary mismatches. No-store, query, Range,
Authorization and private routes remain excluded. The browser test
removes routing after disabling the network and reports Vary and
response type. Two regression tests added. CI confirmation pending.


## Verified offline launch and explicit classic download candidate

Revision 36bcddd360106132b0a453ec34ded59987f86e53:
frontend workflow 46581423500 passed 905 tests with no failures or skips,
all four online browser configurations, and the real Chromium offline
launch and reading scenario. Backend workflow 46581423532 passed.
Cached build resources reported Vary: Origin and no-cache, consistent
with the asset lookup failure; the combined fixes passed the actual
offline test. Netlify previews succeeded; three Vercel builds were limited.

The next revision tests explicit Red Riding Hood artwork download through
the reader UI, eight valid PNG entries, SHA-256 before and after offline
navigation, and removal of duplicate runtime-cache images in the isolated
browser only. No live API or real user storage is used. The extended art
scenario remains pending CI. GIF playback and film downloads, actual worker
update across two versions, and real device installation are not verified.


## Verified classic PNG download and offline film candidate

Revision c6a3bdad60fea7f268646d2805bce19db7835b80 passed frontend
workflow 46581837902 (905 tests, all four online browser configurations,
offline shell and eight explicitly downloaded Red Riding Hood PNGs with
matching SHA-256). Backend workflow 46581837953 passed. Both Netlify
previews succeeded; Vercel reported build-rate-limit.

The new candidate uses the public Three Little Pigs English MP4, saves it
through the studio UI, verifies three VTT subtitle tracks, reopens the lazy
studio offline, compares the complete file SHA-256, checks HTTP 206 range
bytes, and verifies real video playback and seeking. No external provider
is called. These additional browser assertions have not yet run in CI.
Physical device playback and actual worker updates remain separate gates.
