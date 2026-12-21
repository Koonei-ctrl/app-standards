"use client";

import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { useLocale, useTranslations } from "next-intl";
import { loadStripe, type Appearance, type Stripe, type StripeElementsOptions } from "@stripe/stripe-js";
import { Elements, PaymentElement, useElements, useStripe } from "@stripe/react-stripe-js";
import { useOffer, useStripeKit, type Offer } from "@koonei/stripe/react";
import { formatMoney } from "./wallet";

/**
 * The checkout page's payment form: @koonei/stripe's <InlinePayment> flow (inlineStart → confirm
 * in the browser → inlineConfirm), as tonilia runs it, with two differences from the kit's own
 * component:
 *  - The Payment Element gets `wallets: { link: "never" }`. The kit's bare <PaymentElement />
 *    adds Link's "Save my information for faster checkout" block (email, phone, name, Link's
 *    terms) inside the card form. Card still includes Apple Pay / Google Pay where available.
 *  - Its texts come from the app's messages (appstorePayment.payment).
 * If the project already has its own copy of this (search for `wallets: { link: "never" }` or an
 * `InlinePayment` under components/), use that one instead.
 */

/** Set on the return URL when a payment comes back from a redirect (some 3-D Secure). */
export const RETURN_PARAM = "koonei_payment";

const stripeByKey = new Map<string, Promise<Stripe | null>>();
function stripeFor(publishableKey: string) {
  let s = stripeByKey.get(publishableKey);
  if (!s) stripeByKey.set(publishableKey, (s = loadStripe(publishableKey)));
  return s;
}

export type PaidInfo = { paymentId: string; item: string | null; clientSecret?: string };

type Props = {
  item: string;
  /** The buyer's email (guest checkout): from the email step. */
  email?: string;
  name?: string;
  /** Pay button text. Default: "Pay $1" / "Start free trial". */
  submitLabel?: ReactNode;
  onPaid?: (r: PaidInfo) => void;
  /** Stripe's Appearance API, in the landing's look. */
  appearance?: Appearance;
  returnUrl?: string;
  className?: string;
};

export function InlinePayment(props: Props) {
  const t = useTranslations("appstorePayment.payment");
  const kit = useStripeKit();
  const offer = useOffer(props.item);
  const [testKey, setTestKey] = useState<string | null>(null);
  const stripe = testKey ? stripeFor(testKey) : kit.stripe;

  if (!stripe) return <p role="alert">{t("notReady")}</p>;
  if (offer.loading && !offer.data) return <p role="status">{t("loading")}</p>;
  if (!offer.data) return <p role="alert">{t("unavailable")}</p>;

  const o = offer.data;
  const setup = o.mode === "subscription" && o.trialDays > 0 && o.today === 0;
  const types = o.paymentMethodTypes ? { paymentMethodTypes: o.paymentMethodTypes } : {};
  // Deferred intent: nothing exists at Stripe until the buyer presses Pay.
  const options = (
    setup
      ? { mode: "setup", currency: o.currency, setupFutureUsage: "off_session", ...types }
      : { mode: "payment", amount: o.today, currency: o.currency, setupFutureUsage: "off_session", ...types }
  ) as StripeElementsOptions;

  return (
    <div className={props.className}>
      {testKey && <p role="note">{t("testBuyer")}</p>}
      <Elements key={testKey ?? "default"} stripe={stripe} options={{ ...options, ...(props.appearance ? { appearance: props.appearance } : {}) }}>
        <InlinePaymentForm {...props} offer={o} setup={setup} testKey={testKey} onTestMode={setTestKey} />
      </Elements>
    </div>
  );
}

function InlinePaymentForm(props: Props & { offer: Offer; setup: boolean; testKey: string | null; onTestMode: (key: string) => void }) {
  const t = useTranslations("appstorePayment.payment");
  const locale = useLocale();
  const { client } = useStripeKit();
  const stripe = useStripe();
  const elements = useElements();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState<"paid" | "pending" | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [quote, setQuote] = useState({ today: props.offer.today, setup: props.setup });
  const reported = useRef(false);
  const onPaid = useRef(props.onPaid);
  onPaid.current = props.onPaid;

  const finish = useCallback(
    async (paymentId: string, clientSecret?: string) => {
      const c = await client.inlineConfirm(paymentId);
      if (c.status === "paid") {
        setDone("paid");
        if (!reported.current) {
          reported.current = true;
          onPaid.current?.({ paymentId, item: c.item, ...(clientSecret ? { clientSecret } : {}) });
        }
      } else if (c.status === "failed") setError(t("failed"));
      else setDone("pending");
    },
    [client, t],
  );

  // Back from a redirect (some 3-D Secure): finish the payment on this page.
  useEffect(() => {
    const q = new URLSearchParams(window.location.search);
    const id = q.get(RETURN_PARAM);
    if (id) {
      const secret = q.get("payment_intent_client_secret") ?? q.get("setup_intent_client_secret") ?? undefined;
      void finish(id, secret).catch((e: Error) => setError(e.message));
    }
  }, [finish]);

  const pay = async () => {
    if (!stripe || !elements || busy) return;
    setBusy(true);
    setError(null);
    try {
      const submitted = await elements.submit();
      if (submitted.error) throw new Error(submitted.error.message ?? t("checkDetails"));
      setNotice(null);
      const r = await client.inlineStart({ item: props.item, locale, email: props.email, name: props.name, expectedToday: quote.today });
      if (!r.ok) {
        if (r.error === "already_paid" && r.paymentId) return await finish(r.paymentId);
        if (r.error === "price_changed" && r.today !== undefined) {
          const setup = r.today === 0 && (r.trialDays ?? 0) > 0;
          elements.update(setup ? { mode: "setup" } : { mode: "payment", amount: r.today });
          setQuote({ today: r.today, setup });
          setNotice(t("priceChanged", { price: setup ? t("freeTrial") : formatMoney(r.today, r.currency ?? props.offer.currency, locale) }));
          return;
        }
        throw new Error(r.message);
      }
      // A test buyer (the kit's `test.buyers`): pay again with the test key and Stripe's test card.
      if (r.testMode && r.publishableKey && r.publishableKey !== props.testKey) {
        props.onTestMode(r.publishableKey);
        return;
      }
      const url = new URL(props.returnUrl ?? window.location.href, window.location.href);
      url.searchParams.set(RETURN_PARAM, r.paymentId);
      const confirmParams = { return_url: url.toString() };
      const res =
        r.intentType === "setup"
          ? await stripe.confirmSetup({ elements, clientSecret: r.clientSecret, confirmParams, redirect: "if_required" })
          : await stripe.confirmPayment({ elements, clientSecret: r.clientSecret, confirmParams, redirect: "if_required" });
      if (res.error) throw new Error(res.error.message ?? t("failed"));
      await finish(r.paymentId, r.clientSecret);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  if (done === "paid") return <p role="status">{t("paid")}</p>;
  if (done === "pending") return <p role="status">{t("pending")}</p>;

  const label = props.submitLabel ?? (quote.setup ? t("startTrial") : t("pay", { price: formatMoney(quote.today, props.offer.currency, locale) }));

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        void pay();
      }}
    >
      <PaymentElement options={{ wallets: { link: "never" } }} />
      {notice && (
        <p role="status" className="mt-3 text-sm">
          {notice}
        </p>
      )}
      {/* ↓ Restyle to the landing's primary button. */}
      <button type="submit" disabled={busy || !stripe || !elements} className="mt-4 w-full rounded-2xl bg-black px-4 py-4 text-lg font-bold text-white disabled:opacity-60">
        {busy ? t("processing") : label}
      </button>
      {error && (
        <p role="alert" className="mt-3 text-sm text-red-700">
          {error}
        </p>
      )}
    </form>
  );
}
