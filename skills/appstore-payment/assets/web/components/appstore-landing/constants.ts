/** Shared by the App Store landing's server and client components (plain module: no "use client"). */

/**
 * What the landing sells: the plans item key. It must exist in the plans (apps/api/src/lib/
 * koonei-plans.ts and admin → Pricing, same key), or GET /stripe/offer returns nothing and the
 * button stays a plain link. ↓ Set it to the project's item ("membership", "monthly", …).
 */
export const APPSTORE_ITEM = "membership";

/** Where the button goes when the wallet sheet can't open (no wallet, in-app browser) or was closed. */
export const CHECKOUT_HREF = "/appstore-landing/checkout";

/**
 * Where a paid buyer lands. ↓ Point it at the project's existing post-payment page (e.g.
 * "/thank-you", "/welcome") when there is one; "/appstore-landing/thank-you" is the skill's
 * minimal page for projects without one. It gets `?payment=<paymentId>`.
 */
export const THANK_YOU_PATH = "/appstore-landing/thank-you";

/** What the payment's `lead` reports as its origin. */
export const LEAD_SOURCE = "appstore_landing";

/**
 * The line on the wallet sheet, and what the buyer looks for on their bank statement: the
 * business, not the product. ↓ The brand name.
 */
export const WALLET_LABEL = "Brand";
