# Apple Pay and Google Pay: setup, testing, troubleshooting

Read this for step 9 (Stripe setup the user does), for testing on phones, and whenever a wallet
"doesn't show".

## Contents
1. What has to be true for each wallet to show
2. Registering the domain (Apple Pay)
3. Testing on real phones
4. Why the Payment Request API and a custom button
5. Decisions already made, and their trade-offs
6. Troubleshooting

## 1. What has to be true for each wallet to show

`canMakePayment()` answers for the device, browser, domain and account together. The button only
turns into "$1  Pay" when all of these hold; otherwise it stays a link to the checkout page,
which is the designed fallback, not a bug.

| | Apple Pay | Google Pay |
|---|---|---|
| Device / browser | Safari on iPhone/iPad (and Mac with Touch ID or a paired iPhone); Chrome on iOS 16+ also works | Chrome on Android (also desktop Chrome with a card in the Google account) |
| A card in the wallet | in Apple Wallet | in Google Pay / the Google account |
| HTTPS | yes (localhost doesn't count; use a tunnel) | yes |
| Domain | **registered in Stripe** under Payment method domains, and serving the association file | nothing to register |
| Stripe account | Apple Pay and Google Pay turned on (Settings → Payments → Payment methods); both are on by default | same |
| In-app browsers | Instagram, Facebook and TikTok webviews usually report no wallet | same |

## 2. Registering the domain (Apple Pay)

The user does this in Stripe; the code can't:

1. Deploy the site first: Stripe fetches `https://<domain>/.well-known/apple-developer-merchantid-domain-association`
   while registering, so the route from this skill must already be live. Check it in a browser:
   it should show a long hex string as plain text, not the site's 404 page or a redirect to `/en/…`.
2. Stripe Dashboard → Settings → Payments → **Payment method domains** → Add a new domain →
   the exact host buyers use (`example.com`; add `www.example.com` too if the site serves it).
   Do it in **live mode** for production. Test mode has its own list: add the domain there as well
   if you test with test keys on that domain.
3. The domain's row should show Apple Pay as active. If it shows an error, open the file URL from
   step 1 and fix what's served there first.

Alternatively, from the API (same result): `stripe.paymentMethodDomains.create({ domain_name: "example.com" })`,
then `stripe.paymentMethodDomains.validate(id)` after fixing the file.

Every domain the landing runs on needs this: production, `www`, and any preview or staging host
where wallets should work. A Vercel preview URL changes per deploy, so wallets are tested on a
stable host instead.

## 3. Testing on real phones

- Wallets only open on HTTPS. For a local build use a tunnel (`cloudflared tunnel --url http://localhost:3000`
  or ngrok) and register the tunnel's host in Stripe's **test mode** Payment method domains.
- With **test** keys, a real card in Apple Wallet or Google Pay is fine: Stripe recognises test mode
  and returns a test card instead, so nothing is charged. Stripe's test card numbers can't be added
  to a wallet.
- Test both phones:
  - iPhone, Safari: the button reads "$1  Pay" with the Apple mark, the sheet shows the brand
    and the plan line, and there's **no billing-address step**. Pay → the thank-you page.
  - Android, Chrome: the button shows the Google G. Pay → the thank-you page.
  - Close the sheet without paying → the checkout page.
  - A phone with no card in the wallet, and the Instagram in-app browser → the button is
    "Try for $1" and goes to the checkout page.
  - The checkout page: email → card `4242 4242 4242 4242` → thank-you; `4000 0027 6000 3184`
    → 3-D Secure → approve → thank-you.
- Then in Stripe (test mode): one customer with the email from the wallet, a succeeded
  PaymentIntent (or SetupIntent for a free trial), and the subscription with its trial.

## 4. Why the Payment Request API and a custom button

All four reference sites use `stripe.paymentRequest()` behind their own CTA rather than
Stripe's `ExpressCheckoutElement`:

- The listing's own button opens the sheet, styled like the store's buy button with the price on
  it ("$1  Pay"). The Express Checkout Element renders Stripe's own buttons in its own iframe, so
  the CTA can't be the trigger.
- `show()` has to run synchronously inside the tap (browsers only open a payment sheet for a user
  gesture). That's why the request is built and `canMakePayment()` resolved on mount, before any
  tap, and why nothing `await`s before `show()`.
- The checkout page uses the Payment Element, which shows Apple Pay / Google Pay tabs by itself
  where available, so a buyer whose sheet failed still gets a wallet there.

If the project already uses `ExpressCheckoutElement` on the landing (fated-cards' checkout page
does), keep it; don't run two wallet buttons on one page.

## 5. Decisions already made, and their trade-offs

- **No `applePay.recurringPaymentRequest`.** None of the four sites sends it (fated-cards removed
  it on purpose). The sheet shows the plan in `displayItems` instead ("$1 for 7 days, then
  $14.99/month"), and the terms line under the button states it on the page. The cost, per
  fated-cards: Apple issues a device token rather than a merchant token, which can fail later when
  the phone or card is replaced. If month-2 renewals on Apple Pay look weak, that's the first
  suspect. Adding it back is a project decision, so ask before adding it.
- **No name on iPhone** (`requestPayerName: false` on iOS): on Apple Pay, asking for the name adds a
  billing-address step in front of the pay button. The email is enough: the kit creates or finds
  the customer by email.
- **The merchant's country**, never the visitor's: the sheet's `country` is the Stripe account's
  (`GET /merchant`). A visitor-based country breaks wallets for foreign visitors.
- **Wallets off for Link and browser cards** (`disableWallets: ["link","browserCard"]`): the
  button shows an Apple or Google mark, so it only appears when that wallet is really there.
- **The custom button carries Apple's and Google's marks.** That matches the house style of all
  four sites. Apple's guidelines prefer its official button. If a store review or a brand check
  ever objects, Stripe's `ExpressCheckoutElement` (official buttons) is the alternative.

## 6. Troubleshooting

| Symptom | Likely cause |
|---|---|
| Button never turns into "Pay" anywhere | `GET /api/v1/stripe/merchant` failing or 401 (missing from GUEST_OK); no offer (wrong `APPSTORE_ITEM`, or no price for this market); `NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY` missing |
| Works on Android, not on iPhone | domain not registered for Apple Pay, or the association URL redirects (locale middleware) or 404s |
| Works on the real domain, not on `www` or a preview | each host needs its own registration |
| Sheet opens, then "Payment not completed" | `inlineStart` refused (price changed, already a member, rate limit), so it goes to the checkout page by design; check the API log for the error code |
| Sheet asks for a billing address on iPhone | `requestPayerName` is true on iOS |
| Nothing happens on tap | something `await`s before `pr.show()`, so the browser dropped the gesture |
| Paid, but stuck on "pending" | the webhook isn't reaching the API (`/api/v1/stripe/webhooks/stripe` registered in Stripe, `STRIPE_WEBHOOK_SECRET` set) |
