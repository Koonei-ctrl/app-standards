// Add to the API's Stripe routes file (apps/api/src/routes/koonei-stripe.routes.ts, created by
// `koonei add stripe`), BEFORE the final `kooneiStripeRoutes.all("*", …)` catch-all:
//
//   1. this route;
//   2. "/merchant" in the GUEST_OK list at the top of that file (the landing calls it signed out).
//
// The wallet sheet needs the MERCHANT's country (the Stripe account's), not the visitor's.
// `inline.merchantCountry()` asks Stripe once (accounts.retrieveCurrent) and caches it.

// The Stripe account's country: the Apple Pay / Google Pay sheet needs it (stripe.paymentRequest),
// e.g. the App Store landing's buy button (web components/appstore-landing/wallet.tsx).
kooneiStripeRoutes.get("/merchant", async (c) => {
  try {
    const stripe = await getStripeKit();
    return c.json({ country: await stripe.inline.merchantCountry() });
  } catch (err) {
    console.error("[stripe] merchant country:", err);
    // null: the button stays a link to the checkout page, which still takes cards and wallets.
    return c.json({ country: null });
  }
});
