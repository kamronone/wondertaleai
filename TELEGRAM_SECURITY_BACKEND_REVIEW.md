# Backend privacy and administrative isolation

Source review: photo upload remains development-only and sanitized, with explicit consent; preview images and private illustration media use owner-scoped queries and no-store responses. Existing schema already cascades reference -> character sheets -> character pages. Added explicit owner-scoped removal of all four temporary photo tables on photo deletion and both consent revocations, preserving existing cascades.

Administrative accounts cannot link or sign in through Telegram. Existing linked admins cannot enter admin endpoints even if the Telegram feature flag is disabled, until password-confirmed unlink (revokes sessions), then password sign-in. This is conservative separation, not MFA. Existing admission-time authorization remains.

Quest delivery rechecks chat ID against linked identity and quest owner against outbox owner. Existing consent and credential checks remain. No messages sent. No production data, schema migration, deployment or main change. Tests added, not yet executed against repository or PostgreSQL. Previously created linked admin sessions require review before activation. Full security sign-off pending.
