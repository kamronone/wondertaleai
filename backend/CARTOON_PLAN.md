# Private cartoon planning (local development only)

The existing studio plays bundled films and exports illustrated montages on-device.
The new local storyboard preflight is **not** an AI video generator.

- GET /api/books/{book_id}/cartoon-plan?style=storybook&clip_seconds=6
- Requires development environment, ENABLE_DEV_CARTOON_PLAN=true and an authenticated owner.
- Supports 8, 12 or 20 chapters and internal 4, 6 or 8 second clip targets.
- Uses locally matched, curated fictional character and scene prompts. No raw chapter text, child photo, name, account identifier or narration is sent to a provider.
- Fingerprint is a deterministic plan identifier, not proof of consent or moderation.
- No worker, external requests, budget reservations, actual video or automatic retries.

Release gates: choose and verify a supported video provider, establish processing and retention rules, explicit parental consent for any personal data transfer, budget reservation and idempotency, input/output moderation, private storage, deletion and expiry, actual video validation, isolated Preview and end-to-end tests. Keep all provider calls disabled until those gates are met.
