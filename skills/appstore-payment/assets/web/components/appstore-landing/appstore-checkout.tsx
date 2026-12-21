"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useTranslations } from "next-intl";
import { useOffer } from "@koonei/stripe/react";
import { useTracking } from "@koonei/tracking/next";
import { Link } from "@/i18n/navigation";
import { KooneiStripeProvider } from "@/components/koonei-stripe-provider";
// ↓ The email field with provider autocomplete, "Did you mean …?" and the mail-server check (the
//   /email-autocomplete skill; all four reference sites use it). If the project doesn't have it,
//   run that skill first, or swap in a plain <input type="email"> (see SKILL.md, step 6).
import { EmailField } from "@/components/email-field";
import { useEmailCheck } from "@/lib/use-email-check";
import { InlinePayment, RETURN_PARAM } from "./inline-payment";
import { useAfterPayment } from "./after-payment";
import { usePlanTerms } from "./wallet";
import { APPSTORE_ITEM, LEAD_SOURCE } from "./constants";

/**
 * /appstore-landing/checkout: where the landing's button leads when the wallet sheet can't open
 * from it (no wallet set up, an in-app browser) or was closed. The email first, then the payment
 * on this page: Stripe's Payment Element (card, and Apple Pay / Google Pay where the device has
 * them). Paid → the thank-you page (after-payment.ts).
 *
 * ↓ Restyle the markup to the landing's look (colours, fonts, header with the logo, back link).
 */
export function AppstoreCheckout({ locale }: { locale: string }) {
  return (
    <KooneiStripeProvider locale={locale}>
      <Checkout />
    </KooneiStripeProvider>
  );
}

function Checkout() {
  const t = useTranslations("appstorePayment.checkout");
  const { track, lead } = useTracking();
  const afterPayment = useAfterPayment();
  const offer = useOffer(APPSTORE_ITEM);
  const o = offer.data;
  const terms = usePlanTerms(o);
  const [email, setEmail] = useState("");
  const [step, setStep] = useState<"email" | "pay">("email");
  const [paid, setPaid] = useState(false);
  const check = useEmailCheck(email);
  const [checking, setChecking] = useState(false);
  const ready = Boolean(process.env.NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY);

  // Back from a redirect-based payment (some 3-D Secure): show the payment step so it can finish.
  useEffect(() => {
    if (new URLSearchParams(window.location.search).has(RETURN_PARAM)) setStep("pay");
  }, []);

  // view_item: a priced offer is on screen. Not on the return from a redirect (that buyer paid).
  const hasOffer = o != null;
  useEffect(() => {
    if (!hasOffer || new URLSearchParams(window.location.search).has(RETURN_PARAM)) return;
    void track("view_item", {}, { item: APPSTORE_ITEM });
  }, [hasOffer, track]);

  // The lead (add_to_cart) and begin_checkout together, when the payment form opens: the email
  // is submitted, the payment is about to be requested. Each once per session (the tracker dedups).
  const payEmail = step === "pay" ? email.trim() : "";
  useEffect(() => {
    if (!payEmail) return;
    void lead({ email: payEmail }, { source: LEAD_SOURCE });
    void track("begin_checkout", {}, { item: APPSTORE_ITEM });
  }, [payEmail, lead, track]);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (!check.isValid || checking) {
      check.onBlur(); // shows why the address won't do
      return;
    }
    // A domain that can't receive mail stops here, with the reason under the field.
    setChecking(true);
    const ok = await check.confirm();
    setChecking(false);
    if (ok) setStep("pay");
  }

  return (
    <main className="mx-auto min-h-dvh w-[441px] max-w-full bg-white px-5 pt-8 pb-12">
      <Link href="/appstore-landing" className="text-sm underline">
        {t("back")}
      </Link>
      <h1 className="mt-6 text-center text-3xl font-bold">{t("title")}</h1>
      {terms && <p className="mt-3 text-center text-base opacity-80">{t("terms", terms)}</p>}

      <div className="mt-8 rounded-3xl border p-5">
        {!ready ? (
          <p role="alert">{t("notReady")}</p>
        ) : !o ? (
          <p role="status" className="py-4 text-center">
            {offer.loading ? t("loading") : t("unavailable")}
          </p>
        ) : step === "email" ? (
          <form onSubmit={onSubmit} noValidate>
            <label htmlFor="appstore-email" className="block text-lg font-bold">
              {t("emailTitle")}
            </label>
            <p id="appstore-email-help" className="mt-1 text-base opacity-70">
              {t("emailHelp")}
            </p>
            <div className="mt-4">
              <EmailField
                id="appstore-email"
                required
                value={email}
                onValueChange={setEmail}
                check={check}
                placeholder={t("placeholder")}
                aria-invalid={check.hint === "invalid" || check.hint === "noMail"}
                aria-describedby="appstore-email-help"
                hintClassName="mt-2"
                className="w-full rounded-2xl border px-4 py-4 text-lg outline-none"
              />
            </div>
            <button type="submit" aria-busy={checking} className="mt-4 w-full rounded-2xl bg-black px-4 py-4 text-lg font-bold text-white">
              {t("submit")}
            </button>
          </form>
        ) : paid ? (
          <p role="status">{t("paidRedirect")}</p>
        ) : (
          <div>
            <div className="mb-4 flex items-center justify-between gap-3 text-base">
              <span className="truncate">{email.trim()}</span>
              <button type="button" onClick={() => setStep("email")} className="shrink-0 font-bold underline">
                {t("change")}
              </button>
            </div>
            <InlinePayment
              item={APPSTORE_ITEM}
              email={email.trim() || undefined}
              // ↓ The landing's look: https://docs.stripe.com/elements/appearance-api
              appearance={{ theme: "stripe", variables: { borderRadius: "12px" } }}
              submitLabel={terms ? t("pay", { price: terms.today }) : undefined}
              onPaid={({ paymentId }) => {
                setPaid(true);
                afterPayment(paymentId);
              }}
            />
          </div>
        )}
      </div>

      {/* What the buyer agrees to, next to the button. ↓ Point the links at the project's pages. */}
      <p className="mt-6 text-center text-sm opacity-70">
        {t.rich("accept", {
          terms: (chunks) => (
            <Link className="underline" href="/terms" target="_blank">
              {chunks}
            </Link>
          ),
          privacy: (chunks) => (
            <Link className="underline" href="/privacy" target="_blank">
              {chunks}
            </Link>
          ),
        })}
      </p>
    </main>
  );
}
