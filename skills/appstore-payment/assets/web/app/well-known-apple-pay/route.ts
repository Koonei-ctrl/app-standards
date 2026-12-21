// app/.well-known/apple-developer-merchantid-domain-association/route.ts (with association.ts
// next to it). OUTSIDE app/[locale]: it must answer at exactly this URL, unprefixed.
//
// Apple Pay domain verification. Stripe fetches this URL when the domain is registered under
// Settings → Payments → Payment method domains, and again from time to time. If it doesn't
// return Stripe's payload, Apple Pay silently doesn't show: no error, just no wallet. Google Pay
// needs no file.
//
// The payload (association.ts) is Stripe's own: it holds Stripe's Apple Pay pspId, the same for
// every merchant on Stripe, so it is checked in and needs no configuration. The env variable
// APPLE_PAY_DOMAIN_ASSOCIATION overrides it, in case Stripe's dashboard ever offers a different
// file: then it's an env change, not a deploy.
//
// Routing: the locale middleware must not rewrite this path (/.well-known/… → /en/.well-known/…).
// next-intl's usual matcher skips paths with a dot, and ".well-known" has one. If the project's
// matcher is different, exclude ".well-known" from it explicitly.
import { APPLE_PAY_DOMAIN_ASSOCIATION_DEFAULT } from "./association";

// Per request, so an env override supplied at runtime (containers) is read.
export const dynamic = "force-dynamic";

export function GET(): Response {
  const association = process.env.APPLE_PAY_DOMAIN_ASSOCIATION?.trim() || APPLE_PAY_DOMAIN_ASSOCIATION_DEFAULT;
  return new Response(association, {
    status: 200,
    // Stripe compares the body verbatim: plain text, nothing re-encoded, no trailing newline.
    headers: { "Content-Type": "text/plain; charset=utf-8", "Cache-Control": "public, max-age=3600" },
  });
}
