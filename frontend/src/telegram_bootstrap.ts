/** Optional native Telegram bridge; never authorizes a user or transmits initData. */
type TelegramWebApp = {
  initData?: string;
  ready?: () => void;
  expand?: () => void;
  isVersionAtLeast?: (version: string) => boolean;
  safeAreaInset?: { top: number; bottom: number; left: number; right: number };
  viewportStableHeight?: number;
  contentSafeAreaInset?: { top: number; bottom: number; left: number; right: number };
  onEvent?: (event: string, callback: () => void) => void;
};
const tg = () => (window as Window & { Telegram?: { WebApp?: TelegramWebApp } }).Telegram?.WebApp;
function activate(): void {
  const app = tg();
  if (!app?.initData) return;
  document.documentElement.dataset.telegram = "true";
  window.dispatchEvent(new Event("wondertale:telegram-ready"));
  try { app.ready?.(); app.expand?.(); } catch { /* Browser fallback remains usable. */ }
  const sync = () => {
    const content = app.contentSafeAreaInset;
    const safe = app.safeAreaInset;
    for (const side of ["top", "bottom", "left", "right"] as const) {
      const value = Math.max(0, Number.isFinite(content?.[side])?content![side]:0, Number.isFinite(safe?.[side])?safe![side]:0);
      if (Number.isFinite(value)) document.documentElement.style.setProperty(
        "--wt-tg-safe-" + side, Math.max(0, Math.min(160, value)) + "px");
    }
  };
  if (app.isVersionAtLeast?.("8.0")) {
    sync();
    app.onEvent?.("contentSafeAreaChanged", sync);
    app.onEvent?.("safeAreaChanged", sync);
    app.onEvent?.("fullscreenChanged", sync);
  }
}

if (import.meta.env.VITE_ENABLE_TELEGRAM === "true") {
  // Load the official SDK only in a Telegram launch context, never on ordinary
  // website visits or email verification/recovery links.
  const params = new URLSearchParams(location.hash.slice(1));
  if (tg()?.initData) activate();
  else if (params.has("tgWebAppData") && params.has("tgWebAppVersion")) {
    const script = document.createElement("script");
    script.src = "https://telegram.org/js/telegram-web-app.js";
    script.referrerPolicy = "no-referrer";
    script.onload = activate;
    document.head.append(script);
  }
}
