# Telegram preview setup

A dedicated bot is required. Create via @BotFather /newbot; keep its token in the host secret manager, never in Git or Vite. Bot username availability is not assumed. Configure Main Mini App using BotFather and the isolated HTTPS frontend URL.

Backend: preview only, enable ENABLE_TELEGRAM_BOT=true, set TELEGRAM_BOT_USERNAME, TELEGRAM_MINIAPP_URL, TELEGRAM_WEBHOOK_SECRET (random URL-safe 32+ characters). Set APP_ENV=preview. The CLI additionally requires TELEGRAM_BOT_TOKEN and TELEGRAM_WEBHOOK_URL ending /api/telegram/webhook. Use an isolated deployed backend, not production. The webhook router is registered in backend/app.py (Vercel entrypoint); do not register twice.

Run python telegram_setup.py from backend with env configured to verify bot identity. Only after preview deployment and checking the bot identity, run python telegram_setup.py --apply to configure /start, menu and webhook. CLI is not an automated deployment hook. Check private chat /start on a real Telegram client. The current webhook responds only to private /start; duplicates may repeat the welcome and no persistent state is changed. Account linking, durable webhook dedup, quests, outbound notifications and data migration remain unimplemented.

Frontend: set VITE_ENABLE_TELEGRAM=true only in preview. The native SDK loads only for a Telegram launch and calls ready/expand, exposing content-safe-area CSS variables for future layout work. No automatic sign-in. Browser/PWA fallback is unchanged. CSS consumption, desktop web framing (current X-Frame-Options DENY), fullscreen and actual client verification are separate release gates.

Tests: python -m unittest test_telegram_miniapp test_telegram_webhook from backend with existing dependencies. Use frontend npm test and build before preview. No production or main updates, no live Telegram calls were made during code preparation.

Official docs: https://core.telegram.org/bots/webapps and https://core.telegram.org/bots/api
