# Local cartoon provider boundary

Only metadata planning, review, and an explicit operator budget reservation are implemented.
The reservation is not permission to call an AI provider. Before a concrete adapter is implemented, verify a provider's supported durations, pricing, moderation, data processing and retention. Use synthetic fictional prompts only for the initial pilot. No child photo, real name, private narration or account identifier may be transmitted. A later adapter must enforce unique durable scene attempts and upstream idempotency, no automatic retries after uncertain results, provider job reconciliation, approved private storage and moderation before playback. No live API credentials or calls are required for the reservation tests.

## Backend safety audit
Budget reservation, synthetic submission/storage and the isolated Veo pilot now use the same fail-closed emergency stop predicate. A missing, empty or malformed setting denies these operations; only the explicit value false releases the stop. The reservation test fixture explicitly releases it. No environment flags were changed.

Clip and assembled-film writes now remove expired synthetic media only for the parent whose row is locked, using the shared owner-scoped retention helper. Other owners' rows remain unchanged. Existing explicit global maintenance functions are unchanged; they still require their feature gates and are not scheduled. No real clips, provider requests, billing changes or deployed database mutations were performed.

Verification: the exact cartoon_safety.py and test_cartoon_safety.py source was run locally with pytest: six tests passed (five stop-config cases plus SQLite expiry/owner isolation and idempotent cleanup). The modified integration modules and full API suite were not executed. Actual PostgreSQL, ffmpeg assembly and provider reconciliation still need isolated integration tests.
