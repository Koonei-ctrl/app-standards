# Checking a @koonei/tracking app (and hand-rolled ones)

Most Koonei products (Unbooze, Tonilia, MySharpMind, Radiceo, Biblova, Daily Stronger, Hallow Vest)
use the `@koonei/tracking` plugin (0.3.x) on `@koonei/stripe` + `@koonei/plans`. fated-cards has its own
code (see the end). This file says, per stage, where to look, what "done" looks like, and the
one-line fix.

## Contents

1. Where things live
2. What the plugin does with no app code
3. Stage by stage: what to look for, and the fix
4. Config settings that change the model
5. Hand-rolled apps (fated-cards)

---

## 1. Where things live

`koonei.json` → `plugins.tracking` names the files:

| File | Role |
|---|---|
| `packages/shared/src/tracking.ts` (`configFile`) | `defineTracking({ pages, metaKeys, … })` + `trackingContext`. Shared by web and API |
| `apps/api/src/lib/koonei-tracking.ts` (`setupFile`) | `createTracking({ syntrix: { enabled, apiKey, url }, context, trackTestPayments, testEmails, start })` |
| `apps/api/src/lib/koonei-stripe.ts` | `createKooneiStripe({ plugins: [plans.stripe, tracking.stripe, …] })`. **`tracking.stripe` here is what sends every server sale event** |
| `apps/web/components/koonei-tracking.tsx` (`webComponent`) | `<KooneiTracking config api syntrix context />`, rendered as the first child of `<body>` in `app/[locale]/layout.tsx` |
| `apps/app/components/koonei-tracking.tsx` | same, for the member area (when it's a separate app) |
| `apps/web/components/koonei-upsells.tsx` | `<UpsellOffers onShow onPaid>` wired to `view_upsell` / the `purchase_upsell` relay |
| `apps/api/src/lib/koonei-plans.ts` | what is sold (items, trials, intro prices, upsells in code) |

Hooks in components: `const { track, lead, purchase, hasPurchased } = useTracking()` from
`@koonei/tracking/next`. Components: `<TrackOnLoad event=… once=… trackKey=…/>`, `<TrackPurchase paymentId=…/>`.

**How often an event repeats (0.3.0, checked in the package source):** `track()` and
`<TrackOnLoad>` with no `once` send **on every call, for every event** (`once` defaults to
`"visit"`). Only **page rules** pick a default per event: views (`view_item`, `view_upsell`,
`view_content`, `quiz_step`) on every load, everything else once per session. So a code comment
saying "sent once per session" over a `track("begin_checkout", …)` with no `once` is wrong (seen
in MySharpMind). `lead()` is always once per session per email; `purchase()` once per payment.

## 2. What the plugin does with no app code

Only when `tracking.stripe` is in the Stripe kit's `plugins` and the API's `SYNTRIX_ENABLED` /
`SYNTRIX_API_KEY` / `SYNTRIX_URL` (or `_BASE_URL`) are set:

- `start_trial` (trial items), `purchase_main` + `purchase` (sales paid today), `purchase_upsell`
  (one-click offer charges), each with the ids in event-model.md §3.
- `purchase` + `subscribe` `{order}_N` on every paid invoice (`subscribeOnRenewal`, on by default).
- the server twin of `begin_checkout` (`serverTwins`, on by default).
- `refund` only with `refunds: true`.
- skips test payments, simulated buyers and QA emails.

The browser side automatically loads the tracker (`beforeInteractive`, first in `<body>`),
sends page rules on load, strips `?recover=`, and skips `add_to_cart` / `begin_checkout` / `view_item`
for a visitor who already paid in this browser (`skipAfterPurchase`).

Everything else is app code, and that's where the gaps are.

## 3. Stage by stage

For each stage: **Look** (how to find it), **Done when**, **Fix** (the usual one-liner).

### Tracker mounted
- **Look:** scan §2; open each app's `app/[locale]/layout.tsx`.
- **Done when:** `<Tracking />` renders inside `<body>` on every funnel page. Check each separate
  Next app (web, and `app` if the funnel crosses into it). A funnel page outside the `[locale]`
  layout tree has no tracker.
- **Fix:** render `<Tracking locale={locale} />` as the first child of `<body>`.

### Server wiring
- **Look:** scan §2 "Stripe kit" line; `koonei-tracking.ts`.
- **Done when:** `tracking.stripe` is in `plugins`, and `createTracking` reads the `SYNTRIX_*` env.
- **Fix:** add `tracking.stripe` to `plugins` (re-running `npx koonei add tracking` writes it).
- Without it: **Critical**. No server sale events, and the browser relay has nothing to relay (it asks the API for the server's payload).

### quiz_step
- **Look:** the quiz component; scan §5 `quiz_step`.
- **Done when:** `track("quiz_step", { quiz_step_id, quiz_step_number, … })` fires once per screen
  reached (`track()` repeats by default, see above, so it needs `once: "session"` + a per-step
  `key`, or a guard). It's in the step-change effect, not only on "Next" clicks, so the first screen counts too.
- **Fix:** in the step effect: `track("quiz_step", { quiz_step_id: step.id, quiz_step_number: index }, { once: "session", key: step.id })`.

### add_to_cart (lead)
- **Look:** every email input before payment (quiz email step, checkout email step, sales-page
  form, listicle form, newsletter) and the wallet's `paymentmethod` handler (payer email). Scan §5 `lead()`.
- **Done when:** each calls `lead({ email, firstName? }, { lead_source })` once the email is valid.
  When the handler navigates right after, it passes `{ nextPage: true }` as the third argument.
- **Fix:** `void lead({ email }, { lead_source: "<form>" })` in the submit / valid-blur handler.

### view_item
- **Look:** scan §4 page rules with an `item`, plus `track("view_item", …, { item })` in panels that
  show a price without their own page (sales-page offer box, listicle payment section, wallet button).
- **Done when:** every page that first shows a price has one, priced with the item that page sells
  (`item: "plan_3m"`). A rule without `item` sends no value.
- **Why a priced event can still arrive with no value:** with `item`, the tracker asks the API for
  the visitor's price (`GET …/offer`, 6-second limit, in `@koonei/tracking` 0.3.0) and sends the event
  **without** a value when that answer is empty, fails or is late. So value-less `view_item` /
  `begin_checkout` events seen live with an `item` in code point to a slow or failing offer endpoint
  (check the API logs at those times), not to a missing `item`. Where the price is already on screen,
  passing `value` + `currency` in the call avoids the round trip.
- **Fix:** page rule `"/<path>": { event: "view_item", item: "<item>" }`.
- **One page, several items:** a page rule prices one item. If the page switches what it sells
  without a new URL (a timer that swaps the plans for a one-time offer, a plan picker whose default
  changes, a returning visitor who only sees the offer), the scan can't see it. Read the page
  component for state that changes the plan shown. Each item shown needs its own `view_item`
  (`track("view_item", {}, { item: "<offer>", once: "session", key: "<offer>" })` when it appears),
  and `begin_checkout` should be priced with the item actually on screen. Seen on Tonilia's
  `/checkout`: the timer's `plan_offer` was shown with no `view_item` of its own.

### begin_checkout
- **Look:** checkout pages, in-page pay forms (the moment the card form appears), the wallet button
  tap. Scan §5.
- **Done when:** each path sends `track("begin_checkout", {}, { item, once: "session", key: item })`.
  It is either a page rule on the checkout page or fired when the pay step renders. If the code
  redirects to Stripe's hosted page right after, the call needs `{ nextPage: true }`.
- **Fix:** add the call where the pay step mounts, or page rule
  `"/checkout": { event: "begin_checkout", item: "<item>" }` when the page always sells one item.
- **One per checkout, not one per plan:** `key: <plan>` lets a visitor who switches plan send a
  second `begin_checkout`. Syntrix drops the second browser copy (`duplicate_checkout_in_session`)
  but keeps its server copy (live-check.md §3), so InitiateCheckout is counted again. A single key
  per checkout (`key: "checkout"`) avoids it. Note it as Low unless the live check shows it.
- **Is an email known when it fires?** Its server twin is deduplicated only when the browser copy
  carries an email (live-check.md §3). So check, per path, that `lead()` (or `identify`) has run
  before `begin_checkout`: the quiz email step before the paywall rule, the panel's email step
  before the card form. A wallet tap, a direct `/checkout` visit, a "change email" link or a
  member-area renew link fire it with no email. Note those as the source of a double
  InitiateCheckout, and prefer firing `begin_checkout` once the email is valid, or next to `lead()`
  in the wallet's `paymentmethod` handler.

### The sale: start_trial / purchase_main + purchase (browser relay)
- **Look:** every place a payment can **complete**. List them first: in-page Payment Element
  `onPaid`, wallet `paymentmethod` → confirm, 3-D Secure return, hosted checkout success URL, the
  "pending" fallback. `<InlinePayment>` from `@koonei/stripe/react` has only `onPaid`, no callback
  for a payment left "pending" at Stripe: a page built on it shows "processing" and never reaches
  the thank-you page on that path (Medium: few buyers, and the server copy still arrives). Then find the relay on each path: `purchase({ paymentId })`,
  `purchase({ sessionId })`, `<TrackPurchase>`, or a page rule `{ event: "purchase" }` on the success
  page. Scan §5 "purchase relay".
- **Done when:** every completion path either calls the relay or lands on a page that does. Code
  that navigates away right after (thank-you → member area) awaits it first. One relay call covers
  `start_trial` **and** `purchase_main` + `purchase`: the server decides which from the payment.
  The app never builds these itself.
- **Fix:** `void purchase({ paymentId })` in the paid handler, or on the page the path lands on.
- A path with no relay is **Partial** while server tracking is on. It turns **Critical** if the
  live check shows the server copies aren't arriving either.

### view_upsell / purchase_upsell
- **Look:** `koonei-upsells.tsx` (`onShow`, `onPaid`) and **where `<KooneiUpsells>` is rendered**.
  It has to be on the page **every** paid path lands on (in-page checkout, wallet, hosted success,
  App Store landing). If nothing renders it (scan §5: "file not imported anywhere"), find the real
  offers screen instead: a custom flow on `useUpsells` from `@koonei/plans/react` (MySharpMind's
  `welcome-flow.tsx`). Check its step effect for `view_upsell` and its paid handler for `purchase({ paymentId })`.
- A path whose post-payment page shows **no offers at all** is a product question, not a tracking
  gap (event-model.md §2).
- **Done when:** `onShow` → `track("view_upsell", { value, currency, upsell_step, upsell_phase }, { item: step.offer, key: offer:stage })`
  and `onPaid` → `purchase({ paymentId })`. Then whether offers exist: items' `upsells` in
  `koonei-plans.ts`, or admin-configured (check the live data or ask).
- **Fix:** render `<KooneiUpsells paymentId clientSecret>` around the thank-you content on that path's post-payment page.

### view_thank_you
- **Look:** the thank-you / welcome / done page: `<TrackOnLoad event="view_thank_you" once="ever" trackKey={paymentId} />`
  or a page rule.
- **Done when:** it fires once per payment, after the offers (if any), on every path's final page.
- **Fix:** add the `<TrackOnLoad …/>` line to the thank-you component.

### Membership charges `{order}_N`
- No app code. Present when `tracking.stripe` is wired and the item is a subscription. The live check
  confirms ids and `billing_cycle`.
- **Wrong** if the config overrides `ids.renewal` away from `{order}_{period}`, or sets
  `subscribeOnRenewal: false` while the team expects `subscribe`.

### Recovery
- Only if abandoned-cart emails exist (look for `recover` in emails / API). Then check for
  `cart_recovery_opened` with `ifQuery: "recover"` on the landing page, and `begin_recovery_checkout`.
  No recovery emails: ➖ Not needed.

## 4. Config settings that change the model

Scan §4 lists any of these set in the config. Check each against event-model.md:

| Setting | Default | Breaks the model when |
|---|---|---|
| `ids` | `{order}`, `{order}-{item}`, `{order}_{period}`, trial `{order}`, `syntrix_evt_st_{order}` | changed: ids stop matching fated-cards and older reports |
| `purchaseMain` | true | false: no `purchase_main` (reports built on it go empty) |
| `subscribeOnRenewal` | true | false: no `subscribe` on charges |
| `leadEvent` | `add_to_cart` | changed: lead counts move to another event |
| `skipAfterPurchase` | add_to_cart, begin_checkout, view_item | emptied: paid buyers re-counted as leads |
| `serverTwins` | true | — (fine either way) |
| `consent: "required"` | off | on without a banner calling `consent(true)`: **nothing** is sent |
| `context` (web) vs `context` (API) | — | the keys differ: fields only on server-only sales |

## 5. Hand-rolled apps (fated-cards)

fated-cards has no plugin: `apps/web/lib/syntrix.ts` (transport), `apps/web/lib/syntrixEvents.ts`
(the browser catalog, one function per event), `apps/api/src/lib/syntrix.ts` (S2S client),
`apps/api/src/services/syntrix.service.ts` (server catalog), called from `payment.service.ts` /
`pipeline/worker.ts`. Its `syntrix-tracking.md` documents every event, path and deliberate exception:
**read it first** and check the code against it.

- Scan "Tracking functions and where they are called" maps each catalog function to its callers. A
  function with no callers is an event that never fires. A paywall/checkout component missing from
  a function's callers is a path without that event.
- Its sale timing differs from Koonei: `purchase_main` + `purchase` go out at **/thank-you or 30 min
  after payment** (`claimPurchaseReport`), not at payment. Trials send `start_trial` at payment.
  Renewals use `{orderId}_{cycle}` (`membershipBillingCycle`).
- Any other hand-rolled app: find its catalog (scan §1 "own Syntrix code") and apply the same
  stage-by-stage check. The ids must still follow event-model.md §3.
