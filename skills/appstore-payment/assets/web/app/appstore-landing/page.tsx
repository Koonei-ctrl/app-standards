// app/[locale]/appstore-landing/page.tsx: the changes this skill makes to the EXISTING landing
// page. Don't replace the page: keep its metadata, sections and layout, and add (1) loadOffer,
// (2) the provider around what it renders. Then swap the CTA(s) inside for <BuyButton> (SKILL.md step 5).
import { setRequestLocale } from "next-intl/server";
import type { Offer } from "@koonei/stripe/react";
import { APPSTORE_ITEM } from "@/components/appstore-landing/constants";
import { AppstoreCheckoutProvider } from "@/components/appstore-landing/wallet";
import { AppstoreLanding } from "@/components/appstore-landing/appstore-landing"; // ← the page's existing view

/**
 * The offer (price today, renewal, trial), fetched on the server so the price is in the first
 * HTML. The same call the browser makes (GET /stripe/offer works signed out). Gives up after
 * 2.5 s: the browser then asks for itself.
 */
async function loadOffer(locale: string): Promise<Offer | null> {
  const api = (process.env.API_URL ?? process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:4000").replace(/\/+$/, "");
  try {
    const res = await fetch(`${api}/api/v1/stripe/offer?${new URLSearchParams({ item: APPSTORE_ITEM, locale })}`, {
      signal: AbortSignal.timeout(2500),
      cache: "no-store",
    });
    return res.ok ? ((await res.json()) as Offer | null) : null;
  } catch {
    return null;
  }
}

export default async function AppstoreLandingPage({ params }: { params: Promise<{ locale: string }> }) {
  const { locale } = await params;
  setRequestLocale(locale);
  const offer = await loadOffer(locale);
  return (
    <AppstoreCheckoutProvider initialOffer={offer}>
      <AppstoreLanding />
    </AppstoreCheckoutProvider>
  );
}
