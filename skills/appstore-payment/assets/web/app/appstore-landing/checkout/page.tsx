// app/[locale]/appstore-landing/checkout/page.tsx
import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { AppstoreCheckout } from "@/components/appstore-landing/appstore-checkout";

export async function generateMetadata({ params }: { params: Promise<{ locale: string }> }): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "appstorePayment.checkout" });
  // A step of the purchase, not a page to find: keep it out of search.
  return { title: t("metaTitle"), robots: { index: false } };
}

/**
 * Where the landing's button leads when the Apple Pay / Google Pay sheet can't open from it (or
 * was closed): the email, then the payment on the page.
 */
export default async function AppstoreCheckoutPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <AppstoreCheckout locale={locale} />;
}
