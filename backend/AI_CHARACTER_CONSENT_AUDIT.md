# Private character continuity permission audit

Base revision: e1f7196d5935e1911c08d989e10f0d2352f0f7c2.

Existing continuity design creates one approved illustrated reference and
uses that reference rather than the original photo for each page edit.
Its plan version, fingerprint, image digest, ownership, expiry, quota and
attempt reservation rules are unchanged.

The new review guard rechecks current permission immediately before and
after each source, prompt and output moderation callback in the shared
character-sheet edit adapter (both sheet and page paths). It also wraps
the second image moderation callback used by the sheet worker before
storage. Only an explicit True moderation result approves; a denied
permission or exception prevents further processing. The guard is a
trusted raising callback, not a proof of consent in itself. It cannot
undo a transfer already underway, remove data retained externally, or
eliminate races between a check and the next external call. Existing
post-call checks and transaction snapshots remain necessary. No new
provider calls, retry, refund or budget policy is introduced.

Actual execution: Python 3.13.5, pytest 9.0.2, 8 passed in 0.04s.
Standalone guard and synthetic callback tests only. Exact blobs:
character_review_guard.py acaa7f26162f19579c8e94a0f4d60443a39b47e4;
test_character_review_guard.py 2f8d474cdf641538e5818e4ad7dd95d45fca81aa.
Two adapter regressions added, not run; complete worker, database and
provider integration remain unverified. The injected provider client must
still be configured without retries by the trusted operator. Actual
illustration consistency and human safety review remain outstanding.
Local development-only feature gates unchanged. No external image or
moderation request, real child image, deployment, database or main change.


## Character reference SDK transport candidate (2026-12-01)

The new synthetic multipart test uses the installed OpenAI Python SDK
with httpx.MockTransport, a synthetic key and a .invalid host. It verifies
the first edit carries a normalized JPEG without original metadata, then
two different page prompts upload only the same approved PNG character
reference. It checks reserved attempts, output metadata removal, reference
SHA-256 and revoked permission blocking another request. The test never
uses a real portrait or external provider. Actual visual continuity is
not demonstrated by synthetic colored squares. Local-only feature gates
are unchanged; real consent and paid activation remain blocked.
New test pending CI. Previous revision ca71edb94bb1306c577478f58c0001eddbcb1461
passed frontend and backend workflows including six Images SDK transport cases.
