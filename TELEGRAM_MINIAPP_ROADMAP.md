# WonderTale Telegram integration

Development branch: fix/private-book-access. Preserve existing site, private book ownership, parent PIN, consent and existing sessions. Do not enable live payments, migrate production, or register a webhook in this foundation step.

## Phase 1 — secure identity and bot
- Foundation: backend/telegram_miniapp.py validates signed initData and age, rejects duplicates, builds private /start payload, verifies webhook secret and formats opaque quest links. Unit tests included; no live credentials or routes.
- Next: transactional Telegram identity link to existing adult account (verified parent session + single-use challenge; no automatic match by username). Unique Telegram user ID, atomic assertion consumption, rate limit, account unlink and revocation. Never trust initDataUnsafe or unsigned start_param for identity.
- Register feature-flagged FastAPI auth and webhook endpoints, deduplicate update_id, queue notifications and retry safely. Use dedicated BotFather bot and server-only token, separate preview configuration. Never log initData, tokens or children's details.
- Frontend: official SDK, safe areas, theme, BackButton, ready/expand, supported-version fallbacks, existing parent/child boundary. Default Uzbek, Russian and English available. Preserve browser/PWA behavior.

## Phase 2 — shareable story quests (YangiYil-inspired)
- Parents select public, curated story quiz and generate random revocable expiring quest link. Never publish private book IDs, child names, photos, generated personal stories or answer keys.
- Friend opens quest in Mini App, gets 10 questions with server-side scoring, stars and treasure chest celebration. Retry and independent attempt history; only explicitly shared adult participant display labels and aggregate results.
- Optional parent-approved result notifications with score and selected answers; no unsolicited delivery. Recipient consent and opt-out, no child profile details.
- Share prepared inline message via supported SDK; fallback to explicit deep link sharing. No dependency on experimental HTML widgets. Bot previews show generic artwork and invite CTA.

## Phase 3 — story world
- Collect stars from reading and curated games; decorate magical kingdom and unlock pet cosmetics without paid random rewards, public child leaderboards or pressure to return daily.
- Cooperative curated quests, gift a public story, read/listen in full screen, optional bedtime reminder controlled by parents.
- Reuse existing cartoon studio and AI illustration safety/consent gates. No real provider requests without enabled budget and explicit configuration.
- Admin: aggregate metrics, consent-aware adult announcements, audience preview and rate limits. No child-targeted marketing.
- Telegram Stars for future digital goods only after separate approval and billing review.

## Release gates
- Backend auth tampering/expiry/replay, cross-account isolation, webhook deduplication, retry and opt-out tests.
- Verify iOS/Android/Desktop Telegram plus normal browser, old client fallback, safe areas, Russian/Uzbek/English, quiz retry and privacy.
- Review production deployment and actual bot ownership separately. HTML widgets are optional experimental private-chat feature; do not advertise in-chat friend widgets until real supported behavior verified.

Official docs: https://core.telegram.org/bots/webapps and https://core.telegram.org/bots/api

Foundation tests: from backend run python -m unittest test_telegram_miniapp. Full integration and real Telegram smoke tests remain pending.
