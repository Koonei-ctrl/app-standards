# Projects without @koonei/stripe

The skill's client code talks to five routes that `@koonei/stripe` provides. A project without
the kit needs those first. There are two cases.

## A Koonei app (koonei.json at the root) without the kit

The kit has an installer that reads the app and adds the setup, routes, webhook, database
tables, env names and two pages, showing every change before writing:

```bash
npx koonei add stripe
```

It changes the database and the API, so **ask the user before running it**. After it, run the
survey again: the main path of SKILL.md applies. Also check that the item the landing sells
exists in the plans (`apps/api/src/lib/koonei-plans.ts` / admin → Pricing).

## A project with its own Stripe server (like fated-cards)

Don't install the kit next to an existing payment server: two systems would create customers,
handle webhooks and grant access. Instead, keep the client flow from the assets and point it at
the project's own endpoints. The project needs these five, under any paths:

| Route | Does | Notes |
|---|---|---|
| `GET offer?item&locale` | today's amount, renewal, interval, trial days, currency, for this buyer | same rules as the charge, so the page can't promise something checkout won't charge |
| `GET merchant` | `{ country }` = `stripe.accounts.retrieveCurrent().country` | cache it in the process; don't cache a failure |
| `POST start { item, locale, email, name?, expectedToday }` | find-or-create the customer by email; create a PaymentIntent (`setup_future_usage: "off_session"`) or, when today is 0, a SetupIntent (`usage: "off_session"`); answer `{ ok, intentType: "payment"\|"setup", clientSecret, paymentId }` | refuse with `price_changed` if `expectedToday` differs; reuse an open intent for the same email and item instead of creating a second; rate-limit guests by IP and email |
| `POST confirm { paymentId }` | retrieve the intent from Stripe; if succeeded, mark paid and start the subscription on the saved card (`default_payment_method`, `trial_period_days`, `off_session: true`) idempotently; answer `{ status: "paid"\|"pending"\|"failed" }` | never trust the browser's word: read the intent from Stripe |
| `POST webhook` | the same "mark paid + start subscription" from `payment_intent.succeeded` / `setup_intent.succeeded` | verify the signature on the raw body; process each event once |

fated-cards is the reference for this shape: `apps/api/src/services/appstore.service.ts`
(`startAppstorePurchase`), `apps/api/src/routes/payments.ts` (`/payments/appstore-offer`,
`/payments/appstore-purchase`, `/payments/webhook`) and `apps/web/components/appstore-landing/purchase/HeroWalletCta.tsx`
(its wallet button, the same sheet logic as `wallet.tsx`).

In the client assets, replace `useOffer`, `client.inlineStart` and `client.inlineConfirm` with
calls to those routes, and `useStripeKit().stripe` with the project's `loadStripe` singleton.
Everything else in `wallet.tsx` stays: the sheet options, `canMakePayment` on mount, `show()` in
the tap, `handleActions: false` → `complete()` → 3-D Secure, and the fallback to the checkout page.

## Rules both cases must keep (the company payment standard)

- Access is granted only from a payment confirmed with Stripe on the server (the webhook, or a
  server-side retrieve of the intent), never from the thank-you URL or a browser callback.
- The webhook verifies the signature on the raw body, and each event is processed once even if
  delivered twice.
- Nothing is created at Stripe until every refusal check has passed (already a member, price
  changed, item not sold in that market).
- Card, Apple Pay and Google Pay offered; the wallet uses the merchant's country, asks for no
  billing address, and wallet errors can't break the card form.
- The charge is in the quoted currency (no adaptive pricing).
- The client branches on what the server returns (`intentType` payment vs setup), never on the
  plan's name.
- Free trial: the saved card becomes the subscription's default payment method.
- Stripe secret and webhook secret never reach the browser bundle or the logs.
