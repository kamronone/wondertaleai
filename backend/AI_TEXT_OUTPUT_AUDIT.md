# AI text output boundary audit

Base revision: 4901e424b678cedffd1fde6c4ef9ef6a96de2b12.

The existing generate_story flow retains its provider settings, explicit opt-in,
moderation, Pydantic validation, requested language, exact page count, chapter
length and duplicate checks. Before trimming or parsing a response, the new
helper bounds the raw UTF-8 text at 160,000 bytes. The JSON decoder rejects
duplicate properties, non-finite constants, recursion failures, unexpected
keys, nested/non-string chapters, invalid Unicode surrogates and disallowed
C0 controls. This is a structural safeguard, not a moderation replacement or
a guarantee of literary quality. JSON fences remain supported by the existing
outer validator. The byte budget is a local conservative policy choice and
does not limit HTTP response buffering by the provider SDK.

Actual local execution: 12 passed in 0.05s with Python pytest using the
standalone new helper and its exact tests. Git blobs:
story_json.py 178f69731916ef97d0d9b59972b9a3e92415e427;
test_story_json.py eff6ae34d65a16ce16d576be9d990cda10270709.
The full ai_generation.py integration and legacy tests were not executed.
No provider calls, model discovery, changes to provider selection, job
queue/idempotency behavior, credentials, paid quota, migrations, Neon,
production or deployment. Existing output quality and moderation policies
still require full integration and provider verification.
