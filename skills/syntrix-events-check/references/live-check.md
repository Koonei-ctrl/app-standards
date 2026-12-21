# Live check in Syntrix (MCP)

The code says what *should* fire. Syntrix says what *does*. Run this part whenever a Syntrix MCP
connector is available. It catches what no code reading can: tracking switched off in production,
a store with no destinations, server events never arriving, ids that don't dedup.

## Contents

1. Find the store
2. Which events arrive (and which never have)
3. Sale events: ids, both copies, dedup
4. Forwarding to Meta / GA4 / Klaviyo
5. Optional: the funnel, to see where people vanish
6. Rules

---

## 1. Find the store

Two Syntrix connectors may be connected. Their tool names start with `mcp__claude_ai_Syntrix-SaaS_-MCP__`
and `mcp__claude_ai_Syntrix_Aff__`. Load the tools with ToolSearch (`select:<name>,…`) before calling.
The Koonei product stores (unbooze, Tonilia, mysharpmind, radiceo, Fated Cards, biblova,
dailystronger…) are on **Syntrix-SaaS**. Use the other connector only if the store isn't there.

`list_stores` → match the product by name (repo folder, `koonei.json` → `appName`, or the domain).
Note each store's `destinationCount` / `activeDestinationCount` and `pixelIds`. If no store matches,
say so and stop the live part; don't guess.

## 2. Which events arrive

`list_event_types(storeId)` → every type the store has ever received, with counts. Custom events
show as `custom:<name>` (e.g. `custom:quiz_step`).

**It is cached (`"cached": true`) and can be days behind.** Before you report an event as "not seen
live", confirm with `list_events(storeId, eventType: "<name>", limit: 2)`. Use the plain name, also
for custom events: they come back as `eventType: "custom"`, `eventName: "quiz_step"`. (Tested on
unbooze: `list_event_types` showed no `quiz_step` while `list_events` returned quiz steps from that
same day.)

**Counts are all-time and all-domain.** Before trusting a number, check that the events come from
this product's domain (`pageUrl`). Another product can send into this store by reusing its key: on
mysharpmind, the only `quiz_step`s came from tonilia.com. For the matrix's Live column, use **the last
30 days, this product's domain only** (filter on `page_url`), and say so in the report. Internal test
traffic (team emails, a handful of sessions) is not proof either way.

**Which number to trust.** The tools count differently: `list_event_types` is cached and all-time;
`get_stats` counts sessions and page views its own way (it showed 0 page views on a day with live
events); funnel reports count visitors per step over the dates you give. Use the funnel report for
the matrix's Live column, `list_events` to prove one event exists, and don't compare numbers across
tools.

**Per-page questions are cheapest with `run_funnel_report`.** For example, "does `view_item` fire on
`/checkout`?" becomes a step with a `page_url` filter. It returns counts only: no payload, no
customer data. Use `list_events` only when you need ids or payload fields, with `limit` ≤ 5. Reading
funnel results:
- Read the per-step subject counts (visitors with `groupBy: "visitor"`). The `revenue.conversions`
  figure on non-sale steps is not a visitor count.
- Steps are **not** strictly sequential: a step can exceed the one before it (`fromPreviousPct` of
  182% was seen on Tonilia). Treat each step as "visitors who sent this event", not as a drop-off.
- **`contains` over-matches.** `page_url contains "/checkout"` also matches `/appstore-landing/checkout`.
  Use `starts_with "https://<domain>/checkout"`, once per language prefix (`/it/checkout`…), or
  `contains "<domain>/checkout"`.
- `page_url contains "<domain>"` also matches subdomains (`app.<domain>`, the member area). Use
  `starts_with "https://<domain>/"` when that matters.
- Say the unit in the matrix: "✅ 18 visitors" (funnel report) or "✅ 3 events" (`list_events`).

Put each expected event from the code check next to its live count:

| Code says | Live count | Read it as |
|---|---|---|
| wired | > 0 | Fires. Check §3 for the sale events |
| wired | 0, and the step before it has real volume | **Broken in production**: env off on that side, a path not covered, or wrong name. Investigate |
| wired | 0, and the step before it is also ~0 | Not enough traffic yet. Say "Not seen live (no traffic reached it)" |
| missing | > 0 | Fires from somewhere the scan didn't find: find it before calling it missing |
| missing | 0 | Confirms the gap |

Signals worth calling out:

- **Is the API sending at all?** `list_events(storeId, eventSource: "server", limit: 3)`. In a Koonei
  app the server twin of `begin_checkout` arrives long before the first sale, so server events present
  = the API's Syntrix env is on in production. None at all, while browser `begin_checkout`s exist =
  the API's env is off or wrong (Critical: no sale will ever be reported server-side).
- **No sale events yet** with only internal/test traffic (test emails, a handful of sessions, Stripe
  test keys) is expected: test payments are skipped. Mark the sale rows "not proven live" and say how
  to prove them: one real live-mode purchase, or `SYNTRIX_TRACK_TEST_PAYMENTS=true` against a
  **test** Syntrix store.
- **`begin_checkout` in the tens or more and zero `purchase` / `start_trial`** → either no sales, or
  the sale events are broken. Ask the user whether there were real (live-mode) sales in that period,
  or check the admin's Payments page. Don't conclude on your own.
- **`purchase` but no `purchase_main`** on a Koonei app → `purchaseMain: false`, or an old build.
- **`start_trial` count ≫ `purchase` with `_1` ids after the trial length has passed** → trials
  aren't converting, or the renewal events are missing. Check §3.

## 3. Sale events: ids, both copies, dedup

`list_events(storeId, eventType, limit: 5)` for `purchase`, `start_trial`, `purchase_upsell`,
`subscribe`. Payloads are large, so keep `limit` at 5 or less. Per event, read only: `eventSource`
(client / server), `transactionId`, `isDuplicate`, `duplicateOf`, `value`, `currency`,
`customData.billing_cycle`, `customData.billing_reason`, `deliveredTo`.

Check:

- **Id shapes** (event-model.md §3): sale `{order}`; renewals `{order}_N` with `billing_cycle` = N;
  upsells `{order}-{item}`; `start_trial` `{order}` with `event_id` `syntrix_evt_st_{order}`.
  For a membership paid today, the smallest renewal suffix is `_2`. For a trial item it's `_1`.
- **Both copies:** `list_events(storeId, transactionId: "<one id>")` (or `trace_event`). Healthy:
  one `client` + one `server`, one of them `isDuplicate: true`. Then:
  - server only → the browser relay is missing on that path (find which page the buyer paid on: `pageUrl`);
  - client only → server tracking off (Critical for renewals, which have no browser copy);
  - two copies, **neither** a duplicate → ids differ in some byte, so revenue is double-counted (Critical).
- **Value:** sale value = what was charged (trial fee or 0 for `start_trial`, intro price for the
  first period). A `value` of 0 or null on a paid sale is Wrong.
- **`begin_checkout` twin (Koonei server copy):** fetch one recent pair, the browser copy and the
  server copy for the same page and session, both carrying `customData.event_id` `syntrix_evt_bc_…`.
  Healthy: the server copy is `isDuplicate: true`. On mysharpmind (2026-12-18), twins for visitors
  **with no email yet** (a paywall reached before any `lead()`) were **not** deduped and both
  reached Meta, so InitiateCheckout was counted twice. Twins carrying an email were deduped. Report
  undeduped twins as 🚫 Wrong, **High** (InitiateCheckout inflated in Meta). The usual root cause is
  a missing `lead()` before the paywall; if it still happens with an email, raise it with Syntrix.
  Confirmed on Tonilia (2026-12-18), with two more cases:
  - a `begin_checkout` fired **before any email can exist** (the wallet button tap, a direct
    `/checkout` visit, a "change email" link) can never carry one, so its twin is never deduped.
    The fix there is to fire it once the email is known, or accept it and tell Syntrix;
  - a second `begin_checkout` in one session: Syntrix suppressed the **browser** copy
    (`duplicate_checkout_in_session`) but not its **server** copy, even with an email, and that one
    reached Meta. Seen again on Unbooze for the **same** plan: Syntrix's session lasts hours and
    spans browser tabs, while the app's `once: "session"` guard is per tab (sessionStorage). So a
    visitor who comes back in a new tab sends a second one that Syntrix treats as in-session.
  `trace_event` does not search `customData.event_id`: find the pair with `list_events(eventType: "begin_checkout", sessionId)`.
  Server copies marked as duplicates have `sessionId: null`, so a `sessionId` filter finds only the
  non-duplicate copy. Match the `event_id` across a short page of recent `begin_checkout`s instead.
  `startDate` / `endDate` on `list_events` did not reliably narrow results (Unbooze, 2026-12-18:
  a 5-minute window returned events from hours later), so don't rely on them to pair events.
- **Renewals exist for subscriptions old enough to renew:** `list_events(eventType: "subscribe", eventSource: "server", limit: 5)`.
  None at all on a product selling memberships for longer than one billing period means renewals
  aren't reported.

## 4. Forwarding

- `list_stores` showed `destinationCount: 0` → events arrive but go **nowhere**: no Meta, GA4 or
  Klaviyo. For a product running ads, that's the top finding, whatever the code looks like.
- In a sale event, `deliveredTo` empty and `forwardingResults` showing it skipped (other than
  `duplicate_transaction`, which is the healthy twin) → a destination is missing, paused, or has
  event mappings that don't include this event. Custom events (`quiz_step`, app-specific) reach a
  destination only through a Custom Event Mapping.
- **Compare with fated-cards' store** (Fated Cards, Syntrix-SaaS), the reference setup: Meta, GA4,
  Klaviyo and Clarity. On Meta it maps the standard events, including `purchase` → `Purchase`, and
  leaves `purchase_main` unmapped (Event not mapped). On Klaviyo it maps `purchase_main` ("Placed Main
  Order"), `view_upsell`, `purchase_upsell` and `view_thank_you`. A store with Meta only is not broken,
  but those events reach no destination. Report it as Medium, with the list of unforwarded events,
  so the team can decide.
- **`purchase_main` must never reach Meta as `Purchase`.** In a sale event, check that the Facebook
  forwarding result for `purchase_main` is skipped ("Event not mapped") or a custom name. If it is
  sent as `Purchase`, every new sale counts twice in Meta: 🚫 Wrong, Critical.
- `list_destinations` / `list_firing_rules` give detail if needed. Read them, don't change them:
  this skill never creates or edits destinations, rules or flows.
- **Out of scope:** lifecycle events that Syntrix builds from Stripe itself (`subscription_ended`,
  `subscription_cancel_requested`, `payment_failed`, `chargeback_opened`…, with `stripe_evt_…` ids).
  Note them if present, but don't judge them.

## 5. Optional: the funnel

`run_funnel_report` over the last 30 days, `groupBy: "visitor"`, steps in the product's order. For
example: `page_view` → `custom:quiz_step` → `add_to_cart` → `view_item` → `begin_checkout` →
`purchase` (or `start_trial`). A step that drops to **0** from a healthy previous step marks a
broken event. A slow decline is normal conversion. Use `interval: "day"` to see the day a step
broke (often a deploy).

## 6. Rules

- **Read-only.** Never call create_* / update_* / publish_* / set_*_paused tools in this skill.
- **No customer data in the report.** Events carry emails, names, IPs and click ids. Quote only
  event ids, transaction ids, counts, event types and page paths. Never quote an email, name or IP.
- **Fetch as little of it as you can.** `list_events` returns that data even at `limit: 1`. So
  answer counts with `run_funnel_report` / `get_stats` first, and one id with `trace_event` /
  `list_events(transactionId)`. Use a narrow `list_events` (event type + time window, `limit` ≤ 5)
  only to read ids or dedup fields. If one sale is from a team address, say "an internal test
  sale", without quoting the address.
- Event counts include everything since the store was created: compare recent windows
  (`get_stats` with dates, or `startDate` on `list_events`) when the code changed recently.
- A store with test traffic only is normal before launch. Say what is unproven instead of calling it broken.
