---
name: syntrix-events-check
description: Check a product's Syntrix events and report in plain words which are placed right, which are missing or wrong, and which the app doesn't need. It first works out what the app has (quiz, email fields, trial / membership / one-time items, offers after payment, thank-you page) and so which events it needs - quiz_step, add_to_cart at email capture, view_item, begin_checkout, start_trial (trials), purchase_main + purchase (sales paid today), purchase + subscribe on every recurring charge ({order}_2, _3… or _1… after a trial), view_upsell / purchase_upsell (offers), view_thank_you. It reads Koonei apps (@koonei/tracking, or hand-rolled like fated-cards), walks every funnel and payment path, then checks the live Syntrix store over MCP. Use it when someone asks to check, audit or verify Syntrix / tracking / pixel / conversion events, asks which events are missing or right, wants tracking like fated-cards, or is about to run ads or add a funnel page, even without saying Syntrix. Read-only.
---

# Syntrix events check

Checks one product's Syntrix events and tells the team, in plain words, **which events are placed
right, which are missing or wrong, and which this app doesn't need**. Every problem comes with
file:line evidence and a one-line fix.

**This skill is read-only.** It reads code and Syntrix, and reports. It never edits, creates or
deletes files in the product's repo, never runs git commands that change anything (commit, push,
checkout, stash), and never changes anything in Syntrix. The only file it writes is the scan output,
in the scratchpad. The "Fix:" lines in the report are for whoever makes the change.

## The events every Koonei app is checked for

The standard comes from fated-cards (the reference app) and `@koonei/tracking`. An app needs an
event **only if it has the feature behind it**, so work out what the app has first (step 2). An
event the app doesn't need is never a gap.

| Event | In plain words | Needed when |
|---|---|---|
| `page_view` | a page was opened (the tracker sends it by itself) | always |
| `quiz_step` | a quiz screen was reached | the app has a quiz |
| `add_to_cart` | the visitor gave their email (and name) | the app asks for an email before payment: quiz email step, checkout email field, sales-page form, wallet sheet |
| `view_item` | a price was shown | always: every page or panel that first shows a price |
| `begin_checkout` | the visitor started paying | always: every checkout path (checkout page, in-page card form, wallet tap) |
| `start_trial` | a trial started | an item has a trial (free or paid) |
| `purchase_main` + `purchase` `{order}` | a sale paid today | an item is paid today: a membership with no trial, or a one-time product. Also a returning member on a trial offer, who pays full price today |
| `purchase` + `subscribe` `{order}_2`, `_3`… (`{order}_1`, `_2`… after a trial) | each recurring membership charge | an item is a membership. Sent by the server only |
| `view_upsell` + `purchase_upsell` | an offer after payment was shown / bought | the app has offers after payment (in code or switched on in the admin). An offer screen with no offers yet: ➖ Not needed today (ready), but its events must already be wired |
| `view_thank_you` | the buyer reached the end page | the app has a thank-you / welcome page |

Only with the matching feature (most new apps don't have them): `cart_recovery_opened` /
`begin_recovery_checkout` (recovery emails that link back to checkout), and `subscribe` at a
marketing opt-in checkbox. Never expected in other apps: fated-cards-only flows such as the
mini-reading funnel, the "add the membership" checkbox, or the old `generate_lead` name.

## Read first

- `references/event-model.md`: the model in detail. It covers which events each stage needs, trial vs.
  membership vs. one-time, the ids (`{order}`, `{order}_1`, `{order}_2`…), and who sends what. Read it
  in full before judging anything.
- `references/koonei-tracking.md`: how each stage is wired in a `@koonei/tracking` app, what the
  plugin does by itself, the usual fix, and how to read a hand-rolled app such as fated-cards.
- `references/live-check.md`: the Syntrix MCP part.

## Steps

### 1. Scan

Run the inventory from the product's repo root (or pass its path):

```bash
node ~/.claude/skills/syntrix-events-check/scripts/scan.mjs <repo-root> > <scratchpad>/syntrix-scan.md
```

Section 0 is a first guess at what the app has and which of the events above it needs, with where
each is found in code. The rest lists the stack, tracker mounts, server wiring, what is sold (items,
trials, intro prices, order refs), the page rules, every event call with file:line, email fields,
catalog functions (hand-rolled apps) and the pages with the rules that cover them. It is a map, not
a verdict: confirm everything by reading the code. If the repo has its own tracking doc (scan §1,
e.g. fated-cards' `syntrix-tracking.md`), read it. It records deliberate exceptions that are not
gaps, but it can be out of date: the code wins.

### 2. Work out what the app has, and so which events it needs

Start from scan §0 and confirm each line in the code:

- **Quiz?** A quiz page and its step component.
- **Email asked before payment?** Every place: quiz email step, checkout email field, sales-page
  form, listicle form, the wallet sheet's payer email. Leave out help, contact, account and
  sign-in forms.
- **What is sold, per item** (event-model.md §1): trial (free or paid), membership paid today,
  one-time, add-on. Find which item each page sells (page-rule `item`, `track(…, { item })`,
  constants such as `APPSTORE_ITEM`). The admin can change prices and trials without code, so
  confirm the model live when you can.
- **Offers after payment?** `upsells` in code, an offer screen (`useUpsells`, `<KooneiUpsells>`,
  an `/upsell` page), or offers switched on in the admin.
- **Thank-you / welcome page?** And which paths reach it.
- **Recovery emails or a marketing opt-in checkbox?** Only then do their events apply.
- **Cookie consent?** With `consent: "required"` in the tracking config (scan §4), nothing is sent
  until a banner calls `consent(true)`: check that the banner exists and calls it. If the repo's own
  docs say tracking waits for a banner that isn't built yet, put it under "To confirm".

Then the **funnels**: every way in (home, quiz, sales page, listicle, App Store landing, discount
page, recovery link) → where the price shows → **every checkout path** (checkout page, in-page panel,
wallet sheet, hosted Stripe) → every page a paid buyer lands on (offers, thank-you, member area).
Write them down as short arrows. Missing events hide in the paths nobody listed: the wallet path,
the fallback checkout page, the second landing.

Write the list **"Events this app needs"**: each event from the table above with yes / no and a
short reason ("no: no item has a trial"). Only the "yes" events are checked in step 3.

### 3. Check every needed event on every path

For each funnel, go through the needed events in funnel order (event-model.md §2) and give each one
a status:

| Status | Meaning |
|---|---|
| ✅ Correct | Fires at the right moment with the right data, on every path of this funnel. Evidence: file:line you read |
| ⚠️ Partial | Fires on some paths but not others, or fires without key data (no value, no item, no email) |
| ❌ Missing | Should fire here and doesn't |
| 🚫 Wrong | Fires but breaks the model: wrong name, wrong id shape, `purchase` at a trial start, `_1` on a membership paid today, a manual `page_view`, a sale with no value |
| ➖ Not needed | The app or this funnel doesn't have the feature. Say why: "no trial items", "no offers after payment". When the code is already wired for a feature that is switched off (an offer screen with no offers yet), write **➖ Not needed today (ready)** and say where it is wired |
| ❓ To confirm | Depends on something outside the repo (production env, offers set in the admin, Syntrix mappings): say what to check and where |

Rules:

- **Evidence is a file:line you actually opened**, except for ➖ and ❓, which need a reason.
- **Every path, not the first one found.** A sale that can complete in four places needs the browser
  copy in four places. The offer screen must be on the page every paid path lands on.
- **Read the call, not just its name:** `item` (value), `once` / `key`, `nextPage` before a redirect,
  value events waiting for the price, `lead` on every email capture.
- Server-built events (Koonei: the sale events, offer charges, renewals) need no app code. Check
  their wiring (`tracking.stripe`) and the browser copy, then let the live check confirm them.
- Don't report deliberate behaviour as a gap. Examples: no `_1` on a membership paid today, `refund`
  off by default, `add_to_cart` skipped for buyers who already paid, test payments not reported, a
  path that shows no offers after payment by design (➖ + a ❓ line).
- Scan flags are leads, not findings. A "no lead in the same file" email field may get its lead
  from the parent's handler. A "file not imported anywhere" means look for the code that really runs.

### 4. Live check

If a Syntrix MCP connector is available, follow `references/live-check.md`. Find the store, compare
the live event types with what the app needs, check the sale ids and both copies, and check that the
store forwards to destinations. Never put customer emails, names or IPs in the report. Without a
connector, mark the live column "not checked" and say so once.

### 5. Report

Give the report in the reply, in this shape. Write it for someone who knows the product but not
the tracking code:

- Say what happens in the funnel ("when the card form opens on /checkout"), then put the file:line
  after it as evidence.
- Name each event with a few plain words the first time: `begin_checkout` (started paying).
- Explain a term the first time it appears: "browser copy" (sent from the buyer's page), "server
  copy" (sent by the API), "merged" (Syntrix keeps one of the two).
- Short sentences. One line per correct event.

```markdown
# Syntrix events check: <product> (<YYYY-MM-DD>)

**In short:** <2–3 plain sentences, e.g. "8 of the 9 events this app needs are in place. The
checkout's email field sends no add_to_cart, and the store only forwards to Meta.">

## What this app has
- **Sells:** <per item, plain words: "plan_1m / plan_3m / plan_6m: a membership paid today, no trial">
- **Quiz:** yes · **Email asked:** quiz step, checkout field, wallet sheet · **Offers after payment:**
  none · **Thank-you page:** /welcome
- **Funnels:** <one arrow line each>

## Events this app needs
| Event | What it means | Needed? | Status |
|---|---|---|---|
| quiz_step | a quiz screen reached | Yes: it has a quiz | ✅ Correct |
| add_to_cart | email given | Yes: email asked in 3 places | ⚠️ Missing on the checkout field |
| start_trial | a trial started | No: no item has a trial | ➖ Not needed |
| … | | | |

## ✅ Placed right
- **quiz_step** (quiz screen reached): sent on every quiz screen, once per visit. `Quiz.tsx:134`
- **begin_checkout** (started paying): sent when the card form opens on /checkout and when the
  wallet sheet opens. `plan-checkout.tsx:160`, `wallet-pay.tsx:236`
- …

## ❌ Missing or wrong: fix these
1. **[High] <what is missing/wrong, in one plain sentence>.** Where: `file:line` or page. Why it
   matters: <what it breaks: Meta optimisation, Klaviyo flows, revenue reports>. Fix: <one line>.
2. …

## ➖ Not needed in this app
- **start_trial**: no item has a trial (`koonei-plans.ts`), and the live sales confirm it.
- **view_upsell / purchase_upsell**: no offers after payment, in code or in the admin.

## Evidence: event matrix
Live = last 30 days, <product domain> only; counts are visitors (funnel report) unless they say events.
### <Funnel name>: <arrow line>
| Stage | Event | Code | Live | Evidence / note |
|---|---|---|---|---|
| Quiz screens | quiz_step | ✅ | ✅ 129 visitors | `Quiz.tsx:134`, once per step |
| … | | | | |

## Live check (<store name>)
<event types and counts that matter, id shapes seen, merged pairs, destinations. No customer data.>

## To confirm
- <each ❓ with what to check and where>
```

When there is nothing wrong, say so plainly under "Missing or wrong" ("Nothing: every event this app
needs is in place"), and keep the other sections.

Severity:

- **Critical:** no sale event on a payment path (neither server nor browser copy), server sale events
  not wired or not arriving, renewals not reported, ids that double-count or collide (a constant
  `ref`), a trial signup reported as a purchase, or a store with no destinations while ads run.
- **High:** a missing `view_item` / `begin_checkout` / `add_to_cart` on a funnel path, a missing
  browser copy (server copy only) on a main path, offers shown without `view_upsell`, a sale or
  value event with no value, a `begin_checkout` server copy that isn't merged (InitiateCheckout
  counted twice in Meta).
- **Medium:** a missing `quiz_step` or `view_thank_you`, offer events without `upsell_step` /
  `upsell_phase`, a mismatched `context` between web and API.
- **Low:** naming or consistency issues (`generate_lead` on one form, `add_to_cart` on the others),
  unmapped custom events.

Weigh how often the path happens. A gap on a path only a few buyers take (a payment left "pending"
at Stripe, a 3-D Secure return after an email typed on the page) drops one level. A gap in a
feature that is switched off keeps its full level, labelled "once <feature> is on: nothing breaks
today".

### 6. After the report

Stop at the report. Don't offer to apply the fixes and don't apply them: the skill is read-only (see
the top). If the user then asks for code changes in their own words, that is a separate task outside
this skill.

When someone re-runs the check after their own fixes: a new scan shows the code side straight away,
but the live side only changes after a deploy, since `NEXT_PUBLIC_` values and new code reach
production only with a rebuild. Say so instead of reporting the old live numbers as still broken.
