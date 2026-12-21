"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { useLocale, useTranslations } from "next-intl";
import type { PaymentRequest } from "@stripe/stripe-js";
import { useOffer, useStripeKit, type Offer } from "@koonei/stripe/react";
import { useTracking } from "@koonei/tracking/next";
// ↓ The project's locale-aware Link/router (next-intl createNavigation); next/link + next/navigation if it has none.
import { Link, useRouter } from "@/i18n/navigation";
// ↓ The wrapper `koonei add stripe` created around StripeKitProvider.
import { KooneiStripeProvider } from "@/components/koonei-stripe-provider";
import { canMakePaymentWithin, detectPlatform, deviceWallet, merchantCountry, type Wallet } from "@/lib/stripe-wallet";
import { useAfterPayment } from "./after-payment";
import { APPSTORE_ITEM, CHECKOUT_HREF, LEAD_SOURCE, WALLET_LABEL } from "./constants";

/*
 * The App Store landing's buy button pays first. On a phone with a wallet set up, the tap opens
 * Apple Pay (iPhone) or Google Pay (Android) right over the listing. Without one (none set up, an
 * in-app browser from an ad, a domain Stripe hasn't registered for Apple Pay) the button is a
 * plain link to the checkout page (email, then card / wallet on the page). A closed or failed
 * sheet goes there too.
 *
 * Flow: sheet → card + email from the wallet → inlineStart (opens the intent at Stripe) →
 * confirm with that card → inlineConfirm (marks it paid, starts the membership) → thank-you.
 */

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

/** Money in the visitor's language and the offer's currency: "$14.99", "14,99 €"; whole amounts without cents ("$1"). */
export function formatMoney(minor: number, currency: string, locale: string) {
  return new Intl.NumberFormat(locale, {
    style: "currency",
    currency: currency.toUpperCase(),
    ...(minor % 100 === 0 ? { minimumFractionDigits: 0, maximumFractionDigits: 0 } : {}),
  }).format(minor / 100);
}

/**
 * The offer's price texts, in its own currency: `today` (what the tap charges), `price` (the
 * renewal), `per` ("/month") and `plan`, the whole deal in one phrase: "$1 for 7 days, then
 * $14.99/month" (paid trial), "7 days free, then …" (free trial), "$14.99/month" (no trial).
 */
export type PlanTerms = { today: string; price: string; per: string; plan: string };

export function usePlanTerms(offer: Offer | null): PlanTerms | null {
  const t = useTranslations("appstorePayment");
  const locale = useLocale();
  if (!offer) return null;
  const today = formatMoney(offer.today, offer.currency, locale);
  if (offer.recurring == null || !offer.interval) return { today, price: today, per: "", plan: today };
  const price = formatMoney(offer.recurring, offer.currency, locale);
  const per = t(`per.${offer.interval}`, { count: offer.intervalCount ?? 1 });
  const args = { today, price, per, days: offer.trialDays };
  const plan =
    offer.trialDays > 0
      ? t(offer.today > 0 ? "trial.paid" : "trial.free", args)
      : offer.today !== offer.recurring
        ? t("trial.intro", args)
        : `${price}${per}`;
  return { today, price, per, plan };
}

type Ctx = {
  /** The button's tap: the wallet sheet when ready, else the checkout page. */
  startCheckout: () => void;
  offer: Offer | null;
  /** The wallet the tap opens on this device (Apple Pay on iPhone, Google Pay on Android), once ready. */
  wallet: Wallet | null;
};
const CheckoutContext = createContext<Ctx | null>(null);

function Inner({ initialOffer, children }: { initialOffer: Offer | null; children: ReactNode }) {
  const locale = useLocale();
  const router = useRouter();
  const { client, stripe } = useStripeKit();
  const { track, lead } = useTracking();
  const afterPayment = useAfterPayment();
  // The server's offer puts the prices in the first HTML; the browser's (same call) takes over.
  const offer = useOffer(APPSTORE_ITEM).data ?? initialOffer;
  const request = useRef<PaymentRequest | null>(null);
  const [wallet, setWallet] = useState<Wallet | null>(null);
  // Rebuild the sheet only when what it charges changes, not when the server's offer object is
  // swapped for the browser's identical one.
  const amount = offer?.today;
  const currency = offer?.currency;
  // The sheet's line item: the renewal terms, not only today's charge.
  const planLine = usePlanTerms(offer)?.plan;

  const goCheckout = useCallback(() => router.push(CHECKOUT_HREF), [router]);

  // Get the wallet ready before any tap, so the tap itself can open it.
  useEffect(() => {
    if (!stripe || amount === undefined || !currency) return;
    let cancelled = false;
    let pr: PaymentRequest | null = null;
    void (async () => {
      const [s, country] = await Promise.all([stripe, merchantCountry()]);
      if (!s || !country || cancelled) return;
      pr = s.paymentRequest({
        country, // the Stripe account's country, never the visitor's
        currency: currency.toLowerCase(),
        total: { label: WALLET_LABEL, amount }, // 0 is a real total on a free trial: the card is saved, nothing charged
        ...(planLine ? { displayItems: [{ label: planLine, amount }] } : {}),
        requestPayerEmail: true, // the only identity this flow gets: no form in front of the sheet
        // Not on Apple Pay: asking for the name there adds a billing-address step before the pay button.
        requestPayerName: detectPlatform() !== "ios",
        // Only the device's own wallets: no Link, no card saved in the browser.
        disableWallets: ["link", "browserCard"],
      });

      pr.on("paymentmethod", async (ev) => {
        // The sheet spins until complete() is called, once.
        let open = true;
        const close = (status: "success" | "fail") => {
          if (!open) return;
          open = false;
          ev.complete(status);
        };
        const email = ev.payerEmail?.trim() ?? "";
        const name = ev.payerName?.trim() || undefined;
        try {
          if (!EMAIL.test(email)) throw new Error("no email from the wallet");
          const r = await client.inlineStart({ item: APPSTORE_ITEM, locale, email, name, expectedToday: amount });
          if (!r.ok) {
            if (r.error === "already_paid" && r.paymentId) {
              close("success");
              await client.inlineConfirm(r.paymentId);
              return afterPayment(r.paymentId);
            }
            // price_changed, already_subscribed and the rest: the checkout page shows the real terms.
            throw new Error(r.message);
          }
          // Test buyers pay with the test key, which this sheet wasn't built with: the checkout
          // page's form switches keys. (If the project has its own test mode, e.g. a `testRun`
          // answer for admin test emails, handle it here the way its main checkout does.)
          if (r.testMode) throw new Error("test buyer");

          // The lead (add_to_cart): on the wallet the contact only arrives with the
          // authorization, so this is its earliest honest moment.
          const firstName = name?.split(/\s+/)[0];
          void lead({ email, ...(firstName ? { firstName } : {}) }, { source: LEAD_SOURCE });

          // handleActions: false: a 3-D Secure challenge can't show over the sheet. Close the
          // sheet first, then run it. Branch on what the server answered, never on the plan.
          const data = { payment_method: ev.paymentMethod.id };
          let needsAction: boolean;
          if (r.intentType === "setup") {
            const res = await s.confirmCardSetup(r.clientSecret, data, { handleActions: false });
            if (res.error) throw new Error(res.error.message);
            needsAction = res.setupIntent.status === "requires_action";
          } else {
            const res = await s.confirmCardPayment(r.clientSecret, data, { handleActions: false });
            if (res.error) throw new Error(res.error.message);
            needsAction = res.paymentIntent.status === "requires_action";
          }
          close("success");
          if (needsAction) {
            const res = r.intentType === "setup" ? await s.confirmCardSetup(r.clientSecret) : await s.confirmCardPayment(r.clientSecret);
            if (res.error) return goCheckout();
          }
          const c = await client.inlineConfirm(r.paymentId);
          if (c.status === "failed") return goCheckout();
          // "pending" too: the webhook finishes it, and the thank-you page can wait for it.
          afterPayment(r.paymentId);
        } catch {
          close("fail");
          goCheckout();
        }
      });
      // Closed the sheet: the checkout page, with the card form and the price spelled out.
      pr.on("cancel", goCheckout);

      const found = deviceWallet(await canMakePaymentWithin(pr.canMakePayment()));
      if (cancelled || !found) return;
      request.current = pr;
      setWallet(found);
      // view_item: the listing is now a priced product with a working buy button. Without the
      // wallet, the checkout page reports its own view_item.
      void track("view_item", {}, { item: APPSTORE_ITEM });
    })();
    return () => {
      cancelled = true;
      pr?.off("paymentmethod");
      pr?.off("cancel");
      request.current = null;
      setWallet(null);
    };
  }, [stripe, amount, currency, planLine, client, locale, goCheckout, afterPayment, track, lead]);

  const startCheckout = useCallback(() => {
    const pr = request.current;
    if (!pr) return goCheckout();
    // begin_checkout on the tap: the sheet opens over the page, nothing unloads.
    void track("begin_checkout", {}, { item: APPSTORE_ITEM });
    try {
      pr.show(); // synchronously inside the tap: browsers only open a payment sheet for a user gesture
    } catch {
      goCheckout();
    }
  }, [goCheckout, track]);

  const value = useMemo(() => ({ startCheckout, offer, wallet }), [startCheckout, offer, wallet]);
  return <CheckoutContext.Provider value={value}>{children}</CheckoutContext.Provider>;
}

/**
 * Wrap the landing page in this. `initialOffer` is the offer the page fetched on the server
 * (null when it couldn't).
 */
export function AppstoreCheckoutProvider({ initialOffer, children }: { initialOffer: Offer | null; children: ReactNode }) {
  const locale = useLocale();
  return (
    <KooneiStripeProvider locale={locale}>
      <Inner initialOffer={initialOffer}>{children}</Inner>
    </KooneiStripeProvider>
  );
}

export function useAppstoreCheckout() {
  const ctx = useContext(CheckoutContext);
  if (!ctx) throw new Error("useAppstoreCheckout must be used within an AppstoreCheckoutProvider");
  return ctx;
}

/**
 * The landing's buy button. Keep the landing's own CTA styling (`className`).
 *  - Wallet ready: "$1  Pay" on iPhone, "$1 (G) Pay" on Android (today's charge), and the tap
 *    opens the sheet.
 *  - Otherwise (no wallet, an in-app browser, the server's HTML): a link to the checkout page,
 *    "Try for $1" with the live offer, the CTA's own text (`children`) without one.
 */
export function BuyButton({ placement, className, children }: { placement: string; className: string; children: ReactNode }) {
  const t = useTranslations("appstorePayment");
  const { track } = useTracking();
  const { startCheckout, offer, wallet } = useAppstoreCheckout();
  const terms = usePlanTerms(offer);
  const click = () => void track("cta_click", { cta_placement: placement });

  if (wallet && terms) {
    const name = wallet === "applePay" ? "Apple Pay" : "Google Pay";
    return (
      <button
        type="button"
        aria-label={t("wallet.label", { price: terms.today, wallet: name })}
        onClick={() => {
          click();
          startCheckout();
        }}
        className={`cursor-pointer ${className}`}
      >
        <span className="inline-flex items-center justify-center gap-2 normal-case">
          {terms.today}
          <WalletMark wallet={wallet} className="h-[1.15em] w-[1.15em]" />
          <span className="-ml-1">Pay</span>
        </span>
      </button>
    );
  }
  return (
    <Link href={CHECKOUT_HREF} onClick={click} className={className}>
      {terms ? t("tryFor", { price: terms.today }) : children}
    </Link>
  );
}

/**
 * The terms, filled from the live offer so they always match what the button charges: put one
 * right under the button. On the wallet path nothing else states the renewal before the buyer
 * authorizes. Renders nothing until there's an offer.
 */
export function PlanTermsLine({ className }: { className?: string }) {
  const t = useTranslations("appstorePayment");
  const terms = usePlanTerms(useAppstoreCheckout().offer);
  if (!terms) return null;
  return <p className={className}>{t("buttonTerms", terms)}</p>;
}

/** Apple's glyph (Apple Pay) in the text colour, or Google's four-colour G (Google Pay) on a white disc. */
export function WalletMark({ wallet, className }: { wallet: Wallet; className?: string }) {
  if (wallet === "applePay")
    return (
      <svg viewBox="0 0 384 512" fill="currentColor" className={`-translate-y-px ${className ?? ""}`} aria-hidden="true">
        <path d="M318.7 268.7c-.2-36.7 16.4-64.4 50-84.8-18.8-26.9-47-41.7-84.7-44.6-35.5-2.8-74.3 20.7-88.5 20.7-15 0-49.4-19.7-76-19.7C63.3 141.2 4 184.8 4 273.5q0 39.3 14.4 81.2c12.8 36.7 59 126.7 107.2 125.2 25.2-.6 43-17.9 75.8-17.9 31.8 0 48.3 17.9 76.4 17.9 48.6-.7 90.4-82.5 102.6-119.3-65.2-30.7-61.7-90-61.7-91.9zm-56.6-164.2c27.3-32.4 24.8-61.9 24-72.5-24.1 1.4-52 16.4-67.9 34.9-17.5 19.8-27.8 44.3-25.6 71.9 26.1 2 49.9-11.4 69.5-34.3z" />
      </svg>
    );
  return (
    <span className={`grid shrink-0 place-items-center rounded-full bg-white p-[0.14em] ${className ?? ""}`} aria-hidden="true">
      <svg viewBox="0 0 48 48" className="h-full w-full">
        <path fill="#4285F4" d="M45.12 24.5c0-1.56-.14-3.06-.4-4.5H24v8.51h11.84c-.51 2.75-2.06 5.08-4.39 6.64v5.52h7.11c4.16-3.83 6.56-9.47 6.56-16.17z" />
        <path fill="#34A853" d="M24 46c5.94 0 10.92-1.97 14.56-5.33l-7.11-5.52c-1.97 1.32-4.49 2.1-7.45 2.1-5.73 0-10.58-3.87-12.31-9.07H4.34v5.7C7.96 41.07 15.4 46 24 46z" />
        <path fill="#FBBC05" d="M11.69 28.18C11.25 26.86 11 25.45 11 24s.25-2.86.69-4.18v-5.7H4.34C2.85 17.09 2 20.45 2 24s.85 6.91 2.34 9.88l7.35-5.7z" />
        <path fill="#EA4335" d="M24 10.75c3.23 0 6.13 1.11 8.41 3.29l6.31-6.31C34.91 4.18 29.93 2 24 2 15.4 2 7.96 6.93 4.34 14.12l7.35 5.7c1.73-5.2 6.58-9.07 12.31-9.07z" />
      </svg>
    </span>
  );
}
