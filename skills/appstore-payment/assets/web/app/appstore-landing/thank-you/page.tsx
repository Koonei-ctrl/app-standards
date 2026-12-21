// app/[locale]/appstore-landing/thank-you/page.tsx: ONLY for a project with no post-payment
// page of its own. If it has one (/thank-you, /welcome, /success…), point THANK_YOU_PATH there
// instead and don't add this. Restyle to the landing's look.
import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Link } from "@/i18n/navigation";

export async function generateMetadata({ params }: { params: Promise<{ locale: string }> }): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "appstorePayment.thankYou" });
  return { title: t("title"), robots: { index: false } };
}

/**
 * After paying from the landing (wallet sheet or checkout page). It shows; it grants nothing.
 * Access comes from the payment being confirmed with Stripe (the kit's /inline/confirm and the
 * webhook), never from someone opening this URL.
 */
export default async function AppstoreThankYouPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations({ locale, namespace: "appstorePayment.thankYou" });
  return (
    <main className="mx-auto max-w-[500px] px-5 pt-14 pb-16 text-center">
      <h1 className="text-3xl font-bold">{t("title")}</h1>
      <p className="mx-auto mt-3 max-w-[420px] text-base opacity-80">{t("body")}</p>
      {/* ↓ Where a buyer goes next in this project: sign-in, the member area, the app download… */}
      <Link href="/login" className="mt-8 block w-full rounded-2xl bg-black px-4 py-4 text-lg font-bold text-white">
        {t("cta")}
      </Link>
    </main>
  );
}
