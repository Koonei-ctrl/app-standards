/**
 * Apple Pay / Google Pay helpers for the App Store landing's one-tap buy button
 * (components/appstore-landing/wallet.tsx). Browser only. Same as tonilia, mysharpmind, radiceo.
 */

export type Wallet = "applePay" | "googlePay";

export function detectPlatform(): "ios" | "android" | "other" {
  const ua = window.navigator.userAgent;
  if (/iPhone|iPad|iPod/i.test(ua)) return "ios";
  if (/Macintosh/i.test(ua) && window.navigator.maxTouchPoints > 1) return "ios"; // iPadOS reports as a Mac
  if (/Android/i.test(ua)) return "android";
  return "other";
}

/**
 * The device's own wallet from a `canMakePayment()` result: iPhone → Apple Pay, Android →
 * Google Pay, a desktop → whichever its browser has. Null when that wallet isn't set up, so the
 * button never shows a wallet mark the tap can't open.
 */
export function deviceWallet(can: { applePay?: boolean; googlePay?: boolean } | null): Wallet | null {
  const platform = detectPlatform();
  if (can?.applePay && platform !== "android") return "applePay";
  if (can?.googlePay && platform !== "ios") return "googlePay";
  return null;
}

/**
 * `canMakePayment()`, but giving up after `ms`. Some in-app browsers (Instagram, Facebook,
 * TikTok webviews) never answer it; without a limit the button would wait forever for a wallet
 * that can't open there, instead of falling back to the checkout page.
 */
export function canMakePaymentWithin<T>(check: Promise<T | null>, ms = 3000): Promise<T | null> {
  return Promise.race([check.catch(() => null), new Promise<null>((resolve) => setTimeout(() => resolve(null), ms))]);
}

// ↓ The API base the web app already uses for the Stripe routes (same as KooneiStripeProvider's basePath).
const API = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:4000").replace(/\/+$/, "");

let merchantCountryRequest: Promise<string | null> | null = null;
/**
 * The Stripe account's country, which the wallet sheet needs: GET /api/v1/stripe/merchant, asked
 * once per page load. It must be the MERCHANT's country (Stripe account), never the visitor's.
 * A failure isn't kept, so the next mount asks again.
 */
export function merchantCountry(): Promise<string | null> {
  merchantCountryRequest ??= fetch(`${API}/api/v1/stripe/merchant`)
    .then((r) => (r.ok ? (r.json() as Promise<{ country?: string | null }>) : null))
    .then((d) => d?.country ?? null)
    .catch(() => {
      merchantCountryRequest = null;
      return null;
    });
  return merchantCountryRequest;
}
