/** Read only the signed launch assertion. Never cache or log it. */
export function telegramAssertion(): string | null {
  if (import.meta.env.VITE_ENABLE_TELEGRAM !== "true") return null;
  const value = (window as Window & {Telegram?: {WebApp?: {initData?: unknown}}}).Telegram?.WebApp?.initData;
  return typeof value === "string" && value.length > 0 && value.length <= 16384 ? value : null;
}

export type TelegramLinkState = {linked: boolean; active: boolean};
export function readTelegramLinkState(value: unknown): TelegramLinkState | null {
  if (!value || typeof value !== "object" || !("linked" in value) || !("active" in value)
      || typeof value.linked !== "boolean" || typeof value.active !== "boolean"
      || (value.active && !value.linked)) return null;
  return {linked: value.linked, active: value.active};
}

export function telegramAuthPayload(action: "login"|"link"|"unlink", assertion: string|null, password: string) {
  if (action !== "unlink" && (!assertion || assertion.length > 16384)) throw new Error("Missing assertion");
  if (action !== "login" && (password.length < 12 || password.length > 128)) throw new Error("Invalid password");
  if (action === "login") return {init_data: assertion};
  if (action === "link") return {init_data: assertion, password};
  return {password};
}
