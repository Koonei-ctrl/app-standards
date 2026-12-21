---
name: appstore-payment
description: Wire Stripe payment with one-tap Apple Pay (iPhone) and Google Pay (Android) into an App Store-style landing page (/appstore-landing), the way fated-cards, MySharpMind, Tonilia and Radiceo do it. The landing's buy button opens the phone's own wallet sheet right over the page. Without a wallet it falls back to a checkout page (email, then card), and a paid buyer lands on the thank-you page. Built for Koonei apps where the landing and @koonei/stripe already exist; it adds the wallet button, the merchant-country route, the fallback checkout page, the Apple Pay domain file, translations, and the Stripe dashboard steps. Use this whenever someone wants payment, checkout, Apple Pay, Google Pay, a wallet button, "pay first" or a one-tap CTA on an appstore-landing or app-store-style page, or wants a landing to "take payments like fated-cards / mysharpmind / tonilia / radiceo", even if they don't say Stripe or name the page.
---

# App Store landing payment

An App Store-style landing sells one plan. Its buy button should pay in one tap: on an iPhone
the tap opens Apple Pay, on an Android phone Google Pay, right over the listing, with the email
taken from the wallet. Anyone else (no card in the wallet, an Instagram in-app browser, a
desktop without a wallet) gets a link to a short checkout page: email, then card (or the wallet
again), then the thank-you page.

Four Koonei sites run this, and this skill packages their shared version:
- **Tonilia** (the newest version, which the bundled code follows), **MySharpMind** and **Radiceo**
  all run on `@koonei/stripe`.
- **fated-cards** runs the same flow on its own Stripe server.

Usually the landing page and `@koonei/stripe` are already in the project. The job is to wire
the payment into that page without redesigning it.

## How it works

```
landing (server fetches the offer, so the price is in the first HTML)
  └─ BuyButton
       ├─ wallet ready → tap → pr.show() ─ sheet ─ paymentmethod event:
       │      inlineStart(email from wallet) → confirmCard{Payment|Setup}(handleActions:false)
       │      → complete("success") → 3-D Secure if asked → inlineConfirm → thank-you
       │      (cancelled / any error → complete("fail") → checkout page)
       └─ no wallet → link → /appstore-landing/checkout
                              email step (EmailField) → Payment Element (card + wallets) → thank-you
```

The server side is the kit's routes under `/api/v1/stripe`:
- `GET /offer`, `POST /inline/start` and `POST /inline/confirm` come with `koonei add stripe`.
- `GET /merchant` doesn't; this skill adds it.
- The webhook finishes anything the browser didn't: a closed tab or a pending payment.

## Bundled files (`assets/`)

| Asset | Goes to (web app unless noted) | Role |
|---|---|---|
| `web/lib/stripe-wallet.ts` | `lib/stripe-wallet.ts` | platform detection, one wallet per device, `canMakePayment` with a timeout, merchant country |
| `web/components/appstore-landing/constants.ts` | next to the landing's components | the item sold, routes, wallet label |
| `web/components/appstore-landing/wallet.tsx` | same folder | `AppstoreCheckoutProvider`, `BuyButton`, `PlanTermsLine`, `usePlanTerms`, `WalletMark` |
| `web/components/appstore-landing/after-payment.ts` | same folder | what both paths do once paid (purchase event + thank-you) |
| `web/components/appstore-landing/inline-payment.tsx` | same folder | the checkout page's Payment Element form (Link block off) |
| `web/components/appstore-landing/appstore-checkout.tsx` | same folder | the checkout page: email step, then payment |
| `web/app/appstore-landing/page.tsx` | merged into the existing landing page | `loadOffer` + provider (a diff, not a replacement) |
| `web/app/appstore-landing/checkout/page.tsx` | `app/[locale]/appstore-landing/checkout/page.tsx` | the checkout route |
| `web/app/appstore-landing/thank-you/page.tsx` | only if the project has no post-payment page | minimal thank-you |
| `web/app/well-known-apple-pay/{route,association}.ts` | `app/.well-known/apple-developer-merchantid-domain-association/` | Apple Pay domain file (outside `[locale]`) |
| `api/merchant-route.hono.ts` | into the API's `koonei-stripe.routes.ts` | `GET /merchant` |
| `messages/appstore-payment.json` | every locale's messages, namespace `appstorePayment` | en, it, fr, de, es |

The code is copied from production and has been tested on real phones. Copy it and adapt the
imports, the styling and the item. Don't rewrite the flow: each line in `wallet.tsx` that looks
odd (the timeout, `handleActions: false`, no name on iOS, `show()` with nothing awaited before it)
is there because a real buyer hit the problem it fixes. `references/wallets.md` explains each one.

## Workflow

### 1. Survey

```bash
node <skill-dir>/scripts/find-appstore-setup.mjs <project-root>
```

It prints the apps and packages, the landing page and its candidate CTAs, wallet code that's
already there, the kit wiring (`/merchant`, `GUEST_OK`, plans items), the post-payment pages
and what existing checkouts do once paid, the email field, tracking, i18n layout, the Apple Pay
file and the middleware matcher.

Then read the landing's page and components yourself. The script is a heuristic and it can't
tell a buy button from a "Read more" link.

- **No `@koonei/stripe`?** Stop and read `references/without-kit.md`. Installing the kit changes
  the database, so it needs the user's go-ahead. A project with its own Stripe server keeps that
  server.
- **Some of this already exists** (a `stripe-wallet.ts`, a `paymentRequest`, an `InlinePayment`
  copy)? Reuse it and fill in only what's missing. Never run two wallet buttons on one page.
  Mention any differences from the bundled version in the report.

### 2. Settle the three facts the code needs

Find these in the code. Ask the user only when the code can't tell you:

1. **The item sold.** This is the plans key the landing sells (`membership`, `monthly`, …), set as `APPSTORE_ITEM`.
   - Look at what the landing's CTA links to now, any `useOffer(`/`item=` calls, and the plans file.
   - If several items fit and nothing points to one, ask.
   - The item must have a price for every market the landing serves, otherwise the offer is empty there.
2. **Where a paid buyer lands**, set as `THANK_YOU_PATH`. Use the post-payment page the project's other checkouts already go to (`/thank-you`, `/welcome`, `/billing/success`…). Note what those checkouts do on the way:
   - Saving the payment for an upsell or welcome page (`savePaid`, `rememberPurchase`) goes into `after-payment.ts` too.
   - Look for where the browser `purchase` is reported.
   - Only when there's no such page, add the bundled thank-you page.
3. **The brand name** for the wallet sheet (`WALLET_LABEL`). Buyers see it on their bank statement.

### 3. API: the merchant route

The wallet sheet needs the Stripe account's country. In the API's `koonei-stripe.routes.ts`:
1. Add `assets/api/merchant-route.hono.ts`'s route **before** the `all("*")` catch-all.
2. Add `"/merchant"` to `GUEST_OK`.

Landing visitors aren't signed in: without step 2 they get a 401 and the button never turns into "Pay".

### 4. Client helpers

Copy `stripe-wallet.ts`, `constants.ts` and `after-payment.ts`, then adapt them:
- **Imports.**
  - `@/i18n/navigation` is next-intl's `createNavigation`. Use the project's own; if it has none, use `next/link` and `next/navigation`.
  - `@/components/koonei-stripe-provider` is the wrapper `koonei add stripe` made.
- **API base URL** in `stripe-wallet.ts`: the same env var the provider's `basePath` uses.
- **Tracking.**
  - Keep `track`/`lead`/`purchase` if the project uses `@koonei/tracking`.
  - If the project has a different tracker, map the calls to it.
  - If it has none, remove them.
- **The browser `purchase` fires exactly once per payment.** If the thank-you page already reports it (`purchase(` / `<TrackPurchase`), delete the call in `after-payment.ts`.

### 5. The landing

1. **The page** (`app/[locale]/appstore-landing/page.tsx`): add `loadOffer` and wrap what it renders in `<AppstoreCheckoutProvider initialOffer={offer}>`. See `assets/web/app/appstore-landing/page.tsx`. Keep everything else on the page.
2. **`wallet.tsx`**: copy it into the landing's components folder.
3. **Every buy button → `<BuyButton placement="…" className={…the button's current classes…}>{current text}</BuyButton>`.**
   - Buy buttons include the hero CTA, a sticky bar and a bottom CTA.
   - Keep the button's look (pass its `className`) and its current text as `children`. That text shows when there's no offer.
   - Leave navigation, "read more" and legal links alone.
   - `BuyButton` is a client component. It works inside server components as long as it's under the provider.
4. **Show the terms next to the main button**: `<PlanTermsLine className="…" />` ("$1 for 7 days, then $14.99/month. Cancel anytime."). On the wallet path it's the only place the renewal price is stated before the buyer authorizes, so it isn't optional.
5. **Prices typed into the landing's copy** ("Only $1!", "$29.90/month"): replace them with values from the offer (`usePlanTerms(useAppstoreCheckout().offer)`) so the page can't promise something checkout won't charge. If that would mean rewriting a lot of copy, list them in the report instead.

### 6. The checkout page

- Copy `inline-payment.tsx` and `appstore-checkout.tsx`, and add the route page (`checkout/page.tsx`, `noindex`). If the project already has a placeholder `/appstore-landing/checkout`, replace its body and keep its look.
- **The project already has a full checkout for the same item** (e.g. `/checkout` with email, card and consent): still add `/appstore-landing/checkout`, styled like the landing, because the wallet fallback should stay in the landing's look. But reuse that checkout's post-payment page, its consent rules and its way of saving the payment, and say in the report that the two pages now share one flow.
- **Style.**
  - Restyle the markup to the landing: fonts, colours, the header with the logo, the primary button.
  - Set the Payment Element's `appearance` from the brand's colours and radius.
- **Email field.**
  - `appstore-checkout.tsx` uses `EmailField` + `useEmailCheck` (provider autocomplete, typo fix, mail-server check), as all four sites do.
  - If the survey says they're missing and the `/email-autocomplete` skill is available, run it first, but only to add the field and its API check. That skill converts every email input in the project by default: tell it to leave the project's other forms alone, and list them in the report as a possible follow-up. Converting sign-in or the main checkout is a separate change the user didn't ask for.
  - Otherwise, replace them with a plain `<input type="email" autoComplete="email">`, check it against `/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/` on submit, and note it in the report.
- **Consent.** If the project's main checkout asks for something before payment (an EU withdrawal-consent checkbox, for example), ask the user whether this page needs it too. Don't silently skip it, and don't add it uninvited.
  - Also check what the receipt and welcome emails say about it. If they tell every buyer "you gave up your right of withdrawal", landing buyers who never ticked the box would be told so too: put that at the top of the report as a decision, with the two fixes (the same checkbox on the new checkout plus a consent line under the wallet button, or make the email line depend on recorded consent).

### 7. Translations

Add `assets/messages/appstore-payment.json` to every locale the web app serves, under the
namespace `appstorePayment`:
- **Follow the project's layout.** It may be one file per locale, or one file per namespace (e.g. `messages/funnel/<ns>/<locale>.json`). If the project registers its namespaces in a list, add `appstorePayment` to it.
- **Locales the file doesn't bundle:** translate from `en`.
- **Tone:** adjust the wording to the landing's voice if it's clearly different. Keep the placeholders (`{plan}`, `{price}`, `<terms>`).

### 8. Apple Pay domain file

- Copy `assets/web/app/well-known-apple-pay/route.ts` and `association.ts` to `app/.well-known/apple-developer-merchantid-domain-association/`. That's outside `app/[locale]`, so the URL isn't locale-prefixed.
- Check the middleware matcher:
  - next-intl's usual `/((?!api|_next|_vercel|.*\\..*).*)` already skips it, because `.well-known` contains a dot.
  - Any other matcher needs an explicit exclusion.
- If the project serves a file at `public/.well-known/…` instead, keep that.
- TypeScript's `include` globs skip folders that start with a dot, so `tsc` won't check the new route. Add `"app/.well-known/**/*.ts"` to the web tsconfig's `include` so the check in step 9 covers it.

### 9. Verify

- Typecheck and lint the web app and the API (`check-types` / `typecheck` / `tsc --noEmit`). Fix what your changes broke.
- Re-run the survey. Every ✗ that this skill covers should now be ✓.
- If you can run the app:
  - Open the landing in a desktop browser. The button should be "Try for {price}" and lead to the checkout page, and the price should be in the HTML.
  - On the checkout page, the email step should lead to the Payment Element.
  - `GET /api/v1/stripe/merchant` should answer `{ "country": "…" }` signed out.
  - `/.well-known/apple-developer-merchantid-domain-association` should return plain text, not a redirect.
  - The wallet itself needs a real phone over HTTPS (`references/wallets.md` §3). Don't block on it.

### 10. Report

End with:

```
## App Store landing payment

Sells: <item> (<today> today, then <renewal>) · Wallet label: <brand>
Landing: <files> — buttons converted: <list, with placement>
Checkout page: /appstore-landing/checkout (<files>) · Email field: EmailField | plain input
After payment: <THANK_YOU_PATH> · purchase reported in: <file>
API: GET /merchant added to <file>, "/merchant" in GUEST_OK
Apple Pay file: <path> · Translations: <locales> (<translated from en: …>)
Checks: typecheck ✓/✗, lint ✓/✗, survey ✓/✗
Left for you in Stripe:
  1. Payment method domains → add <domain> (live; and test if you test there) — after deploying
  2. Payment methods → Apple Pay and Google Pay on
  3. Test on an iPhone (Safari) and an Android phone (Chrome) — see the checklist
Follow-ups: <hard-coded prices left, consent question, anything unusual>
```

## Principles

These come from the four live sites and the company payment standard:

- **The wallet is a shortcut, never the only door.** Every failure on the wallet path (no email,
  a declined card, a changed price, an existing member, a closed sheet) completes the sheet with
  "fail" and goes to the checkout page. A buyer always has a way to pay.
- **`show()` runs synchronously in the tap.** Browsers only open a payment sheet for a user
  gesture. Build the request and resolve `canMakePayment` on mount, and don't `await` anything
  between the tap and `show()`.
- **One wallet per device, and only if it's really there.** Apple Pay on iPhone, Google Pay on
  Android, chosen by `canMakePayment` and the platform. The button carries that wallet's mark, so
  it must not claim a wallet that won't open.
- **The merchant's country, no billing address.** The sheet's `country` is the Stripe account's.
  Don't ask for the name on iOS, because that adds a billing-address step to Apple Pay.
- **Close the sheet before 3-D Secure.** Confirm with `handleActions: false`, `complete()`, then
  confirm again if the intent needs action. A challenge can't show over the sheet.
- **Branch on what the server returns.** `intentType` "setup" means a free trial (save the card,
  charge nothing). "payment" means charge today. Never branch on the plan's name.
- **The page states what the tap charges.** The price comes from the live offer, and the
  renewal terms sit next to the button.
- **Access comes from Stripe, never from the browser.** The thank-you page shows. The kit's
  `/inline/confirm` (which reads the intent from Stripe) and the webhook are what mark a payment
  paid and start the membership. Don't add anything that grants access from a URL or a callback.
- **Change only the landing's payment.** Don't rewrite shared funnel code, post-payment
  routing or other forms to fit the landing. Don't keep the buyer's email in `localStorage`
  after the payment. If something shared seems to need a change, put it in the report.
- **Keep the landing's look.** The button keeps its classes. The checkout page and the Payment
  Element take the landing's colours, fonts and radius.
