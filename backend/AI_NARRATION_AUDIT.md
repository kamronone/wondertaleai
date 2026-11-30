# AI page narration foundation

Base revision: 9d1cecaa1664fcd26e6c480b0a397033705ebf24.

The frontend already supports browser speech synthesis and local microphone
recording. This adds a separate development-only, provider-neutral callable
for generating one page of narration. No HTTP route, default renderer,
background worker, persistent audio cache, owner lookup or database ledger
is introduced. An operator must provide trusted owner-bound permission,
text review, fresh atomic reservation, renderer, and audio review callbacks.
Existing private-text screening rejects obvious contacts and links, but is
not comprehensive PII detection. Provider SDK retries must be disabled
separately. The function never retries a renderer call or refunds a
reservation. Rechecks cannot undo transfers already started.

Allowed language codes ru/uz/en and abstract preset IDs gentle/clear are
local contract choices, not a claim of provider voice support. No voice
cloning is implemented. The renderer receives text, language and preset,
returns WAV bytes. The local policy caps page text at 1200 characters and
audio at 180 seconds, 9,000,000 bytes, mono 24 kHz PCM16. The validator
checks container length, format, frame count and truncated frame data,
then rewrites only decoded PCM, dropping extra chunks. It does not judge
speech intelligibility, age suitability, speaker identity, audio transcript
accuracy, silence or language correctness. Those require a real audio
review and language-specific evaluation before release.

Actual local test run: Python 3.13.5, pytest 9.0.2, 19 passed in 0.05s.
The new helper and tests had Git blobs
5d642132c4d1b6e1eb808dcdd52ca6f610c6869a and
dc80a1b55fdce7a3b6a90089ec5b4bb1829887ce.
The existing story_moderation.py dependency was reconstructed and verified
against Git blob 303e3a8b1981d42362e4e586d163dffece4e7d93.
Tests use synthetic PCM silence and fake callbacks, not synthesized speech.
Run from backend: python -m pytest -q test_ai_page_narration.py

Next steps: reviewed provider adapter with bounded response handling and
deadlines; durable owner/book/page/content-version idempotency and budgets;
private audio storage and retention; authenticated media delivery; reader
integration with clear AI voice disclosure; pronunciation/quality review
in all three languages; full integration tests. Both new flags default
fail-closed. No real synthesis, network request, paid call, data migration,
Neon change, main or deployment.
