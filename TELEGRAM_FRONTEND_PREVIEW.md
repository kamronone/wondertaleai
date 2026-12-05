# Telegram parent account UI

The existing profile page now shows the Telegram account panel only with VITE_ENABLE_TELEGRAM=true and a reachable enabled preview backend. The guest sign-in requires signed launch data from Telegram; linking requires an existing session and current password. The adult declaration is explicit before login/link. Unlink is available in the browser for a linked account when the preview build flag is on; it revokes all sessions and returns to ordinary login.

Only Telegram initData is sent to the existing backend, never initDataUnsafe. The panel reuses onLogin/onLogout, stores no bearer or launch data in browser persistence, and hides itself when the backend is disabled. No auto-login, no automatic account creation. Reopen Mini App after expired or consumed assertion. The SDK bootstrap emits a readiness event.

Tests are included for payload separation, link state and frontend opt-in. Real Telegram, PostgreSQL race tests, rate limits, frontend build, browser framing/safe-area behavior, bot registration and preview deployment remain release gates. No production config or database changes.
