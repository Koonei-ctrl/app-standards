# The event model (every Koonei app)

What a Koonei funnel must send to Syntrix, taken from fated-cards (`fated-cards/syntrix-tracking.md`,
the reference implementation) and `@koonei/tracking` (which packages the same model for every other
product). Syntrix forwards to Meta, GA4, TikTok and Klaviyo. The app only talks to Syntrix.

**An app needs a stage only if it has the feature behind it** (a quiz, an email field, a trial, a
membership, offers after payment, a thank-you page). Most new apps sell one product with no offers
after payment: they need `view_item` → `begin_checkout` → `purchase_main` + `purchase`, and, for a
membership, `purchase` + `subscribe` on each renewal. Fated-cards also has flows other apps don't
(mini-reading, the "add the membership" checkbox, recovery emails, a consent box): never expect those
unless the app has the same feature (§2, "Fated-cards-only").

## Contents

1. Step 1: decide the sales model per item
2. The expected events, stage by stage
3. Ids, numbering and dedup (`{order}`, `_1`, `_2`…)
4. Who sends what: browser, server or both
5. Payload must-haves
6. Moments: when an event must fire
7. Never, and deliberately not tracked

---

## 1. Step 1: decide the sales model per item

The events after payment depend on what is sold. Decide it **per item** (and so per page that sells
it), not per product: one product often sells several models at once. For example, Tonilia sells
memberships paid today on its sales page and a paid trial on its App Store landing.

| Model | How to recognise it (@koonei/plans item / Stripe) | Sale events at checkout | After checkout |
|---|---|---|---|
| **Trial, free** | `type: "subscription"`, `trialDays`, no `intro` / `initialPriceId` (a SetupIntent: the card is saved and nothing is charged) | `start_trial`, value 0 | `purchase` + `subscribe` `{order}_1` at the first charge, then `_2`, `_3`… |
| **Trial, paid** | `trialDays` + `intro` (or `initialPriceId`): a small fee today | `start_trial`, value = the fee | same as above |
| **Membership paid today** | `type: "subscription"`, no `trialDays` (an `intro` here is just a lower first-period price) | `purchase_main` + `purchase` `{order}`, value = what was charged today | renewals `purchase` + `subscribe` `{order}_2`, `_3`… (**there is no `_1`**, see §3) |
| **One-time** | `type: "one_time"` (or Stripe `mode: "payment"`) | `purchase_main` + `purchase` `{order}` | nothing |
| **Upsell after payment** | an item's `upsells: […]` in code, **or set in the admin** (Pricing → "Offers after payment") | `view_upsell` per offer and per downsell shown, `purchase_upsell` `{order}-{item}` per accepted offer | nothing |
| **Add-on started after the plan** | a second subscription started on the same card | through the kit (its own payment): its own `start_trial` / `purchase` on its own order. **Created directly in Stripe** (`stripe.subscriptions.create`, as Tonilia's `academy` add-on, switched off in Dec 2026): **no `start_trial` at all**, since the plugin only sees the kit's payments. Report it (Critical once the add-on is sold) | its own renewals, from `invoice.paid` |

**The model can change without a code change.** In @koonei/plans apps, `koonei-plans.ts` holds only
the *starting* prices. The admin (Pricing) can add or remove a trial, change the intro fee, or switch
upsells on. Confirm the model live: a `start_trial`'s `value` and `trial_days`, or a sale's `value`.
Or ask whoever runs the admin. Say in the report which source you used.

Special cases the server handles without app code. Know them so you don't report them as bugs:

- **Returning member on a trial offer** (`firstTimeOnly`, one trial per email): they are charged the
  full price today, so they send `purchase_main` + `purchase`, not `start_trial`. A trial funnel
  therefore shows *both* `start_trial` and a few order `purchase`s.
- **Test payments** (Stripe test keys, simulated buyers, `TRACKING_TEST_EMAILS`, Stripe `test.buyers`)
  are never reported, unless the API has `SYNTRIX_TRACK_TEST_PAYMENTS=true`. "I paid on staging and
  nothing showed up" is normal.
- **A trial that never converts** has a `start_trial` and no `_1`. That is a cancellation, not a gap.

## 2. The expected events, stage by stage

Walk each funnel in order. A product can have several funnels: quiz → paywall, sales page with its
own checkout, listicle, App Store landing (wallet + fallback checkout page), recovery link. Every
funnel must cover every stage it actually has.

| # | Stage | Event | Sent by | Required when |
|---|---|---|---|---|
| 0 | Every page | `page_view` | the Syntrix tracker, automatically | always. The tracker must be mounted on every funnel page. **Never** sent from app code |
| 1 | Each quiz screen | `quiz_step` (custom) | browser | the funnel has a quiz. Once per screen per session, with `quiz_step_id` + `quiz_step_number` |
| 2 | Email captured (quiz email step, checkout email field, wallet sheet's payer email, newsletter form) | `add_to_cart` (the "lead event": `lead()` in Koonei) | browser | at **every** place an email is first taken before payment. Once per email per session. `generate_lead` is an old name (fated-cards no longer sends it): one product should use one name |
| 3 | Price or offer shown (paywall, plan picker, sales-page offer box, App Store landing, listicle, discount page) | `view_item` with value | browser | every page or panel that shows a price for the first time in that funnel |
| 4 | Checkout starts (checkout page, in-page pay form shown, wallet sheet opened) | `begin_checkout` with value | browser (Koonei adds a server twin) | every checkout path, once per session |
| 5a | Trial starts | `start_trial` | server + browser relay on the success/thank-you screen | the item has `trialDays` |
| 5b | Paid today | `purchase_main` + `purchase` | server + browser relay | the item has no trial (membership or one-time) |
| 6 | Upsell offer shown | `view_upsell` | browser | the product shows offers after payment: **each offer and each downsell** |
| 7 | Upsell accepted | `purchase_upsell` | server + browser relay | as above |
| 8 | Thank-you reached (end of the post-payment flow) | `view_thank_you` | browser | there is a thank-you / welcome / done page. Once per payment |
| 9 | Each paid membership charge after signup | `purchase` + `subscribe` with `{order}_N`, `billing_cycle`, `billing_reason` | **server only** (Stripe `invoice.paid`) | the item is a subscription |
| R1 | Recovery link opened | `cart_recovery_opened` | browser | only if abandoned-cart emails link back to the paywall/checkout |
| R2 | Recovered visitor reaches checkout | `begin_recovery_checkout` (alongside `begin_checkout`) | browser | as above |
| X | Refund | `refund` | server | optional (`refunds: true` in the Koonei config). Off by default: not a gap |

A stage the funnel doesn't have is **➖ Not needed** (say why), not Missing. A product with no upsells
configured anywhere doesn't need upsell events. But if the upsell *component* is wired and the admin
can switch offers on, the events must already be wired.

**Typical new app, one product, no offers after payment:** `page_view`, `quiz_step` (if it has a
quiz), `add_to_cart` at each email field, `view_item`, `begin_checkout`, then:
- membership paid today → `purchase_main` + `purchase` `{order}`; each renewal `purchase` +
  `subscribe` `{order}_2`, `_3`…;
- trial → `start_trial` `{order}`; each charge `purchase` + `subscribe` `{order}_1`, `_2`…;
- one-time → `purchase_main` + `purchase` `{order}`, nothing after;
- and `view_thank_you` on the end page.

`view_upsell` / `purchase_upsell`, `cart_recovery_opened` / `begin_recovery_checkout` and the opt-in
`subscribe` are ➖ Not needed there.

**Fated-cards-only (don't expect them elsewhere unless the app has the same feature):**

| Fated-cards feature | Its events | Expect in another app only if |
|---|---|---|
| Mini-reading funnel (pay before the quiz) | `add_to_cart` on its form, `subscribe` when its consent box is ticked | the app has a marketing consent box |
| "Add the membership" checkbox on the paywall | a membership `start_trial` / charges next to the reading sale | the app sells a second item from a checkbox |
| Abandoned-cart emails with `?recover=` links | `cart_recovery_opened`, `begin_recovery_checkout` | the app sends recovery emails that link back |
| `generate_lead` | old lead name, no longer sent | never: use `add_to_cart` |
| Sale sent at /thank-you or 30 min after payment, `purchase` = base + upsells + tips | timing and value of `purchase` | never: Koonei apps send the sale at payment, offers as their own `purchase_upsell` |

Clarifications:

- **`view_item` on an App Store-style landing:** fated-cards sends it when the priced **wallet button**
  is shown, or, on a device without a wallet, on the checkout page when its offer loads. Not on the
  listing's first paint. That pattern is ✅, not a gap.
- **A path that skips the offers after payment** (e.g. sales-page buyers sent straight to a thank-you
  page with no upsells, while the quiz path shows them) is a product decision, not a tracking gap.
  Upsell events there are ➖ Not needed, with a ❓ To confirm line ("offers are not shown on this path: intended?").
  The tracking gap is only when offers **are** shown and their events don't fire.
- **Upsells built without the installed component:** some apps render offers with `useUpsells`
  (`@koonei/plans/react`) in their own screens, instead of `<KooneiUpsells>`. Check those screens'
  `onShow`/step effect for `view_upsell` and their paid handler for the relay. An installed
  `koonei-upsells.tsx` that nothing renders proves nothing.

## 3. Ids, numbering and dedup

`{order}` is the order id: in Koonei apps the payment's `ref` (the order id passed to checkout),
otherwise the payment id (`@koonei/tracking`: `orderOf = p.ref ?? p.id`). In fated-cards it's the
`orders.id` UUID.

**A `ref` must be unique per order.** A constant (Tonilia's `ref: "academy"` whenever the add-on is
ticked) gives every such sale the same `transaction_id`. Syntrix keeps the first and silently drops
the rest, renewals included (`academy_2`…). That is 🚫 Critical whenever the path can sell. The scan
lists every `ref` / `refId` passed to the Stripe kit (§3 "Order refs").

| Event | `transaction_id` | Notes |
|---|---|---|
| `purchase_main`, `purchase` (the sale) | `{order}` | Browser relay and server copy carry the same id, so Syntrix keeps one |
| `purchase_upsell` | `{order}-{item}` | `upsell_id` = the item, `upsell_step`, `upsell_phase` (`main` / `downsell`) |
| `start_trial` | `{order}` + `event_id` `syntrix_evt_st_{order}` | Same `event_id` on both halves. Syntrix links the later charges to it by stripping their `_N` |
| Membership charges | `{order}_{N}` | `billing_cycle` = N, `billing_reason` (`subscription_cycle` / `subscription_create`), `stripe_invoice_id`, `order_id` = `{order}` |
| `begin_checkout` (Koonei server twin) | — | `event_id` `syntrix_evt_bc_{checkout}` on both copies. Syntrix dedups the server copy against the browser one by **email** (within 30 min). Seen live: a twin with no email (the visitor hadn't given one yet) was **not** deduped, and both copies reached Meta. So a paywall reached before any `lead()` double-counts InitiateCheckout. live-check.md §3 tests it |

**The numbering, the part people get wrong:**

- **Trial item:** `start_trial` `{order}` at signup. The first real charge when the trial ends is
  `{order}_1`, then `{order}_2`, `{order}_3`…
- **Membership paid today:** the first month **is** the order's sale: `purchase_main` + `purchase`
  with the bare `{order}`. The first renewal is `{order}_2`, then `_3`… **No `_1` exists**, and its
  absence is correct. (Stripe's first invoice, `subscription_create`, is skipped because the order
  already reported it. The kit counts the prepaid month, so the next invoice is period 2.)
- A `purchase` `{order}_1` on a membership paid today, or a `purchase` `{order}` at a trial's
  signup, is **Wrong**. So is a trial signup reported as `purchase_main`.

Syntrix holds every server (S2S) event for ~5 minutes. For the purchase family it dedups on
`transaction_id` + event type, and the first copy stored wins. So the browser copy wins when it
arrives within the hold. That is the point of the relay: the browser copy carries the ad click,
`fbp`/`fbc`, IP and user agent. **Both copies must carry byte-identical ids.** Different ids mean
double-counted revenue.

## 4. Who sends what

| Event | Browser | Server | If the browser copy is missing | If the server copy is missing |
|---|---|---|---|---|
| `quiz_step`, `add_to_cart`, `view_item`, `view_upsell`, `view_thank_you`, recovery events | yes | no | the event is lost | — |
| `begin_checkout` | yes | Koonei: twin (same event id); fated-cards: also server | Koonei: server twin still counts | fine |
| `start_trial`, `purchase_main`, `purchase` (sale), `purchase_upsell` | relay (same payload, built by the server) | yes | **Partial:** still counted, but the ad match is weaker (no fbp/fbc/IP from the browser) | **Critical** if the browser relay is missing too; otherwise Partial (ad-blocked or closed-tab buyers are lost) |
| Membership charges `_N`, `subscribe` | never (no browser exists) | yes | — | **Critical:** renewals and trial conversions are invisible |

## 5. Payload must-haves

- **Value events** (`view_item`, `begin_checkout`, every sale, `view_upsell`): `value` + `currency`
  = what **this** visitor is charged today (their market and currency, the intro or trial fee, a
  returning member's full price). In Koonei a page rule or `track(…, { item })` prices it from the
  server's offer. A value-less `view_item` happens when the rule has no `item`.
- **Sales:** `transaction_id`, `items` / `content_ids` (the item key), `email` (browser relay and
  server both).
- **Upsells:** `upsell_id`, `upsell_step`, `upsell_phase`.
- **Every event:** the same app fields (`funnel`, plus the product's subject such as `card_key`) on
  browser and server. Koonei: the web `<Tracking context>` and the API's `createTracking({ context })`
  must return the same keys. Otherwise the field appears only on sales without a browser twin.
  `meta` mirrors the descriptive fields (`metaKeys`).
- **Identity:** plain `email` (+ `firstName`), never pre-hashed (Syntrix hashes per destination).
  No `externalId` = Stripe customer id (guest checkout makes one per order).

## 6. Moments: when an event must fire

- **Before a navigation** (redirect to Stripe, full page load): an event fired in the click handler is
  lost when the tracker is still loading. Fire it on the next page's load, or Koonei
  `{ nextPage: true }`. fated-cards moved `add_to_cart` and `begin_checkout` to page loads for this
  reason.
- **The page after payment that moves on by itself** (thank-you that redirects to the member
  area): it must wait for the purchase relay to settle before leaving (unbooze `Welcome.tsx` waits
  up to 5 s).
- **Value events wait for the price.** Firing on mount before the price loads sends no value. A
  sale's once-per-order guard then blocks the valued retry.
- **In-page payment** (Payment Element, wallet sheet): the relay fires when the payment confirms
  (or on the page it routes to), on **every** path, including 3-D Secure returns and the "pending"
  case the webhook finishes.
- **Hosted Stripe checkout:** the success URL page relays (Koonei page rule
  `"/billing/success": { event: "purchase" }`, or `purchase({ sessionId })`).

## 7. Never, and deliberately not tracked

- `page_view` from app code: it double-counts every route change.
- Renaming canonical events (`Purchase`, `lead`, `checkout_started`…): they stop mapping to Meta/GA4/Klaviyo.
- A token from a recovery link (`?recover=`) inside event data or the page URL: Koonei strips it
  before the tracker loads.
- Not tracked on purpose: `add_payment_info`, `add_to_wishlist`, `search`, `select_item`, `sign_up`.
  Member-area custom events (`view_today`, `workout_start`…) are outside this check.

Custom (non-canonical) names need a **Custom Event Mapping** in Syntrix (Destinations) to reach Meta
or Klaviyo: `quiz_step` and any app-specific name. `start_trial` and `purchase_main` are built in
now; older stores may still list them as `custom:start_trial` / `custom:purchase_main`.
