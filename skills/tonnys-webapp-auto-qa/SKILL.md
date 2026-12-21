---
name: "tonnys-webapp-auto-qa"
description: "Automatic risk-based QA of a web app MVP (landing pages, funnel, quiz, paywall, checkout, account, member area, AI feature) after step 5 (prototype, Mode A) or step 6 (integrated, Mode B). Finds blockers before manual QA, writes separate Mode A and Mode B reports (Markdown + PDF, with screenshots), collects the owner's decision for every finding, re-tests fixes, re-checks the project before each new report and, after confirmation, logs Jira bugs. Use when asked to QA, test, audit or re-check a web app or funnel before manual QA or launch, or to update an existing auto-QA report."
---

# Web app automatic QA

## Purpose

This skill is a **filter before manual QA**. It catches big problems early so the QA owner and UAT don't waste time on a product that isn't ready. It works on any web app: landing pages, funnel, quiz, paywall, checkout, account, member area, AI feature.

It never replaces manual QA and never says a product is ready to launch.

Think like a senior SaaS QA engineer: **test by risk, not by page**. The order of importance is:

1. **Money**: price, trial, renewal, checkout, subscription, cancellation
2. **Access and data**: who can see what, secrets, personal data, stored files
3. **Compliance**: EU consumer rules, cookie consent, legal pages, honest claims
4. **Core value**: the main feature works end to end
5. **Attribution**: pixel, UTM, CRM, so CPA can be measured
6. **Experience**: funnel, mobile, copy, speed

## The cycle

One run of this skill is not the end. The full cycle is:

1. **Stage and inputs** (steps 1–2), then **test** (Mode A, and Mode B when integrated).
2. **Report**: two files, one for Mode A and one for Mode B, each as Markdown and PDF.
3. **Owner decisions**: for every finding, the owner chooses Fix, Skip or "I'll provide the input".
4. **Fix plan, then wait for an explicit go-ahead** before changing code, settings or dashboards.
5. **Fix and re-test** each finding, with after-fix screenshots.
6. **Re-check the current project** before every new report (code changed by others, new pages, the live site), then update both reports.
7. **Jira**, only after the person confirms.

## Step 1: ask the stage, then verify it

Ask one question: **"Which steps are done?"**

- **Up to step 5 (prototype):** build done, not integrated yet. Run **Mode A**.
- **Step 6 done too (integrated):** domain, accounts, database, Stripe, CRM, pixel, emails. Run **Mode B**. Mode B always runs all of Mode A first.
- **Only up to step 4:** stop. The output is the design, reviewed by the CRO; this skill adds little. Say so.

Then **verify the stage yourself** before testing. Look at the page source, scripts and network:

- Stripe present? `js.stripe.com` or a `pk_` key. `pk_test_` means test mode, `pk_live_` means live mode
- Back-end calls? `fetch` or XHR to an API, Supabase, Firebase
- Meta pixel or a tracker? `fbq`, requests to `facebook.com/tr`, or a tracking script (e.g. Syntrix `stxq.min.js`)
- Real login? A session or token after sign-up, not a fake screen
- **Is it already deployed?** Even when you test locally, check the production domain. If it is live, add read-only checks on it (B7, plus the "live site" checks in B1 and B4) and record its Stripe mode.

If what you see doesn't match the answer (e.g. "step 6 done" but no Stripe and no back-end), **say so at the top of the report** and test in the mode that matches reality.

## Step 2: inputs

Ask for these. Only the URL is required; for anything missing, go on and list it as **Not tested** with the reason.

1. **URL** (local and, if it exists, production)
2. **Product document / MVP list**: features at launch, pricing (trial, price, renewal, any later price change), markets and languages, main ad claims. It is the **test oracle**. Without it, use the code's price configuration as the oracle and say so in the header.
3. **Competitor name and domain**, to find clone leftovers
4. **Sample input for the core feature** (e.g. a document or photo to upload)
5. **Mode B only:** permission to create test accounts and pay with Stripe test cards. Naming: `qa+<product>+<yyyymmdd>@<test-domain>`
6. **Mode B only, once real emails are sent:** a **real test inbox you can read** (or the owner checks it). Never send real emails to made-up addresses
7. **Target market**, if not in the document (currency, language, legal rules)
8. **Company details** (legal name, address, VAT) and who reviews legal texts, if legal pages are in scope

## Safety rules (always)

- **Never pay with a real card.** Pay only when Stripe is in **test mode** (`pk_test_`), with Stripe test cards. In **live mode** stop on the checkout page, check what is shown, and leave the real payment to the QA owner.
- Create accounts only with the test email you were given, and only after the person confirms. Never type real personal data or passwords of other services.
- No load tests, no brute force, no scanning of other domains. The technical checks of step 6a (traffic, database indexes) belong to the technical owner.
- Don't call the AI feature in a loop: one valid run, one or two invalid inputs, nothing more. Note what each run costs.
- Don't change or delete data other than the test account's.
- **The live site is read-only:** open pages, read headers, cookies, storage and network requests. No purchases, no sign-ins with real accounts, no forms that send emails.
- **Real emails:** once an email provider (SendGrid, Postmark…) is connected, never trigger emails to made-up addresses such as `@example.com`. They bounce and hurt the sender's reputation, often on an account shared with other brands. Before emails are switched on, retire any test emails still waiting in the queue.
- **Don't get around protections.** Never fake a browser identity or bypass bot checks to read a third-party site (e.g. a disposable inbox). Ask the person to look, or use the provider's own delivery log.
- **Storage probes** use a dedicated test file only, deleted straight after.
- **Never print a secret.** Report only the count and the file. If someone pastes a key or secret in the chat, recommend rotating it.
- **Servers belong to the person.** Ask before stopping or restarting servers they started, prefer checks you run and finish in the foreground, and leave nothing running in the background when you are done.
- Never mark as Pass something you could not verify: use **Not tested** and say why.
- Before reporting a Fail, **reproduce it once more**. If it doesn't happen again, report it as **Suspected (not reproduced)**.
- **Rule out your own tools first.** A 500 or "missing message" on a dev server that started before recent code changes is often a stale cache: restart it (with permission) and test again before reporting. Console errors like "Failed to fetch" on tracking requests during a fast crawl are often requests cut off by the next navigation: re-check that page with a normal wait (about 3 s).

## Test setup

- Record the environment: URL, date and time with timezone, browser, viewports, Stripe mode, the deploy ID or commit, and whether a live site was checked.
- Viewports: **desktop 1440×900** and **mobile 375×812**. If you can't change the viewport without resizing the person's own browser window, ask first or mark mobile as Not tested.
- Open the console and the network panel before loading the first page. Start from a clean session: no cookies, logged out.
- Test every language the product offers, not just the default.
- A scripted browser (e.g. Playwright with the installed Chrome) is the reliable way to crawl, click through funnels and collect screenshots. Keep scripts outside the repository.
- **Screenshots** go to `docs/qa/evidence-<YYYY-MM-DD>/` (one folder per test day), at 2× scale, with development overlays hidden. Crop them to what matters.
- Time box: about **30 minutes for Mode A**, **45 minutes for Mode B** per run. If a Blocker stops one flow, note it and go on with the other passes.

## Mode A: after step 5 (prototype)

Expected to be missing at this stage. List these as **Expected at step 6**, not as defects: real checkout, real login and session, pixel and CRM, emails, legal pages hosted on the final domain.

**A1. Smoke and navigation**

- Open the home page, collect every internal link and route (header, footer, CTAs, hash routes in single-page apps) and open each one. **Include every landing page**: paid-traffic pages are often added later by someone else.
- Record: errors in the console, 404s, blank screens, endless loaders, broken images, links to other domains
- Legal and support links (footer, checkout, consent texts) open real pages
- Deep links: open a middle step of the funnel directly. It must work or send the user back to a sensible start, never a broken screen. Post-payment pages opened without a payment must never claim success ("Payment confirmed", "Your report is ready")
- An unknown address shows a real "page not found" page: HTTP 404, the site's look, the visitor's language, a way back

**A2. Content and clone leftovers**

- Search all text and scripts for: `lorem ipsum`, `TODO`, `FIXME`, `[PRODUCT]`, `{{`, `}}`, `undefined`, `NaN`, `null`, `example.com`, `XXX`, `YYYY`
- Search for the **competitor's name, logo, domain, email, support links**. Any leftover is a **Blocker**
- Starter-template leftovers: default pages ("This page is yours to design"), unstyled sign-in pages, a second generic pricing page
- One language per market: open every page in every language and look for untranslated text, including error messages, buttons, alt text and emails. Prices in each market's format
- Brand name, product name and prices are identical on every page

**A3. Funnel**

- Walk the main path from every landing page to the checkout with valid answers
- Empty and invalid answers show a clear message
- Back button and refresh don't break the flow
- The preview or result screens use the data entered
- Social login buttons (Google, Apple) work, or are hidden. A button that does nothing is a **Major**
- **Pay-first funnels** (landing → checkout directly): after paying, the buyer must still be able to create what the funnel normally collects (e.g. the quiz after payment). Check it.

**A4. Pricing transparency (money)**

The price must be clear **before** payment, in the checkout summary itself, not only in small print:

- Today's price, trial length, **first renewal amount and period**
- Any **later price change** (e.g. "34.90 every 4 weeks for 2 payments, then 43.65"). If it appears only in small print or only on the landing page, it is a **Major**
- The same numbers on landing pages, checkout, FAQ, terms, emails and product document. Any mismatch is a **Major**
- The same period wording everywhere: not "4 weeks" on one page, "28 days" or "2 months" on another (**Minor**)
- **Crossed-out prices** ("was 2.93, now 1.95"): in the EU the reference price must be the lowest price actually charged in the previous 30 days. A new product has none, so a crossed-out price is a **Major**. Crossing out the regular period price next to a trial price (e.g. "~~29.90~~ 1.95") is the same problem
- Promises about reminders ("we'll email you on day 4") match when the email really goes out (Stripe's trial-ending event fires 3 days before the end)
- Currency and number format right for the market (e.g. "1,95 €" in Italy)

**A5. Honest claims and social proof (compliance)**

- Reviews, ratings, "4.9/5", review counts, customer counts, "Verified purchase", testimonials, awards ("Editor's Choice"), surveys, press logos or "as seen on" on a product that has never sold: **Blocker before launch**. Fake or unverifiable reviews and endorsements are banned in the EU. Check code comments too: `DEMO` markers often say "remove before paid traffic"
- Numeric claims (accuracy percentages, "billions of records", "in 5 languages", number of countries) need a source in the product document or must match the product. Without one: **Major**
- Every feature promised on the landing page exists in the product or is clearly marked "coming soon"

**A6. Core feature**

- If the AI or core feature is already wired: one valid run with the sample input, one invalid input (wrong type, empty, too large). Check that the result makes sense, errors are clear, and record how long it took
- If it is mocked at this stage, say so and mark it as Expected at step 6

**A7. Static security**

- Scan the page source and every first-party script for secrets: `sk_live_`, `sk_test_`, `rk_live_`, `whsec_`, `service_role`, private keys, `sk-` followed by a long string, `SG.` (SendGrid), hard-coded `Bearer` tokens, database URLs with passwords. Public keys are fine: Stripe `pk_`, Supabase anon key, an OAuth client ID, a tracker's store key. **Report only the count and the file, never print a secret.** Any secret is a **Blocker**
- Public source maps (`.js.map`) on a production URL: **Minor**
- Before launch: `noindex` and a `robots.txt` that blocks crawlers; a real meta description, Open Graph tags and a favicon (**Minor** each)

**A8. Mobile (375×812)**

- Repeat A1, A3 and A4 on mobile, in every language
- No horizontal scroll (`scrollWidth` not larger than the viewport); no cut or overlapping text; buttons easy to tap; sticky CTAs don't cover the form; popups can be closed

**A9. Basics of speed and accessibility** (Minor unless severe)

- Images above 500 KB, a page that takes more than about 3 seconds to show content
- Images without `alt`, form fields without a label, focus not visible on the main CTA

**Mode A verdict:** **Ready for step 6** or **Fix before step 6**. If the product is already integrated, write the same verdict and explain that it means "fix before paid traffic".

## Mode B: after step 6 (integrated)

Run all of Mode A again, then:

**B1. Checkout and subscription (money)**

- Stripe mode recorded (`pk_test_` or `pk_live_`), locally and on the live site
- Test mode only:
  - successful payment: `4242 4242 4242 4242`
  - declined card: `4000 0000 0000 0002`, which must show a clear error
  - 3-D Secure: `4000 0025 0000 3155`, which must complete the authentication
- After payment: success page, subscription active in the member area, the amount charged equals the amount shown, the renewal date is right
- Paying twice by double-clicking doesn't create two subscriptions; buying again with the same email (other capitals too) shows a clear message with a way to sign in
- The merchant name the payment form shows is the product's, not a sandbox name (**Minor**)
- **EU, digital service that starts at once:** a withdrawal notice and a required "start now, I lose my 14-day right" checkbox before Pay, and the consent stored with the order. Missing: **Major (before launch)**
- Live mode: stop on the checkout page and leave the payment to the QA owner
- **Live site:** the browser must call the production API, never `localhost` or a development address. Watch the network on the live checkout: if the card form can't load, it is a **Blocker**

**B2. Account and access control**

- Sign up or email-link sign-in; the same email in different capitals; wrong password; log out
- The sign-in page never reveals whether an email has an account
- Password reset can be requested; check the email only if you have the test inbox
- Social login works end to end, or is hidden. The server must accept only a token issued to this app with a verified email: send a fake token and expect a refusal (401). If the provider shows "origin mismatch" or similar, the provider's settings are missing (owner action)
- Member-area URLs opened **while logged out** must redirect to login. Private content visible is a **Blocker**
- After logout, the back button doesn't show private pages
- Only if you have **two** test accounts: changing an ID in a URL or request must not show or change the other user's data. Any leak is a **Blocker**. New API endpoints refuse requests that aren't signed in

**B3. Cancellation and EU subscription rules**

- A **cancel subscription** path in the member area, reachable in a few clicks, with a confirmation. Missing or hidden: **Blocker**
- After cancelling, the status and the end date of access are shown, and a cancellation email confirms it (**Minor** if missing)
- The 14-day right of withdrawal and the refund policy in the terms match what checkout says
- Legal pages complete and reachable from footer and checkout: terms, privacy, cookie policy, refund and cancellation, company details (name, address, VAT or registration number). Short summaries or placeholders: **Blocker**
- A support contact is shown in the account area

**B4. Consent and tracking (attribution)**

- The cookie banner appears before any non-essential tracking and has a **reject** option
- **Before consent nothing non-essential may run.** On a first visit, before any click, list the cookies, localStorage keys and requests: tracking cookies, analytics IDs, fingerprints or pixel requests (`facebook.com/tr`) are a **Blocker** on a live site. Check again after accepting
- After consent, record the events and check they fire **once**, with no duplicates: `PageView`; `Lead` or `CompleteRegistration`; `InitiateCheckout`; `Purchase`, with value and currency matching the charge. Browser and server copies of the same event must be deduplicated
- Events carry which landing page or funnel the visitor came from, if the product reports funnels separately
- **UTM parameters**: open a landing page with `?utm_source=qa&utm_campaign=auto-qa` and check they survive the funnel up to checkout and reach the order (e.g. Stripe metadata) or the CRM. Lost UTMs mean CPA can't be read: **Major**
- The scripts the product document requires (e.g. Syntrix, CRM) load without errors

**B5. Emails** (with a readable test inbox, or the provider's delivery log)

- Sign-in link, welcome, receipt, renewal, trial ending, payment failed, cancellation and reset arrive within a few minutes, from the product's domain, with the right brand and links, in the buyer's language
- **Purchase emails restate the terms** on a durable medium: trial end, next charge (amount and date), any later price change, how to cancel, withdrawal information and company details. Missing: **Major**
- Links in emails go to the real account page, not a starter page

**B6. Core feature, integrated**

- One full run with the sample input, logged in, and the result saved in the account
- Invalid input and a slow response show a clear message; no stuck spinner
- The feature is unavailable or limited without an active subscription, if the product says so
- **Stored files are private:** they load through expiring signed links only. Probe with a test file: an unsigned request to the bucket's public address must fail. A 200 is a **Blocker**

**B7. Technical surface** (non-invasive, own products only)

- HTTPS everywhere, no mixed content, a `Strict-Transport-Security` header **on every domain** (main site, API, admin)
- `/.env`, `/.git/config` and `/.env.local` return 404; no public source maps
- Session cookies set as `Secure` and `HttpOnly` where visible
- Before launch: the live site is not indexed and payments run on the intended Stripe mode

**Mode B verdict:** **Pass to manual QA** or **Back to dev**.

## Severity and verdict

| Severity | Meaning | Examples |
|---|---|---|
| **Blocker** | Stops the next step | Can't sign up, log in or pay; the live site calls a development API; core feature broken; private data or files visible; a secret exposed; competitor leftovers; fake reviews or endorsements; no cancellation path; legal pages missing; tracking before consent on a live site |
| **Major** | Wrong but the flow works | Price change only in small print; crossed-out price without history; mismatched prices; claims without a source; lost UTMs; a social login that does nothing; no withdrawal consent; purchase emails without the terms; an untranslated market |
| **Minor** | Cosmetic or small | Typos, alignment, "4 weeks" vs "28 days", missing meta description, heavy images, source maps, no HSTS on one domain, sandbox merchant name |

The verdict is decided by Blockers only:

- **Mode A:** 0 Blockers → **Ready for step 6**; otherwise **Fix before step 6**
- **Mode B:** 0 Blockers → **Pass to manual QA**; otherwise **Back to dev**

Blockers that are "before launch" (e.g. fake reviews in Mode A) don't stop step 6, but must be listed at the top as **Must fix before launch**.

**Re-rate when things change.** A finding the owner skipped is re-rated when its risk grows. For example, missing consent is a Major on localhost but a **Blocker** once tracking runs on the live site. Say so in its status line.

## After the report: owner decisions

Present every finding with a short fix plan, then ask the owner to decide, finding by finding:

- **Fix**: you plan it and wait for the go-ahead.
- **Skip for now**: the owner accepts the risk. It stays in the report as Skipped and keeps its severity.
- **I'll provide the input**: the fix needs something only the owner has (legal text, company details, a source for a claim, a dashboard setting, a key).

Recommend an option for each decision and ask only what changes your plan. Then:

- **Show the plan and wait for an explicit "go" before changing code.** A short "fix it" is not permission to change settings files, databases or third-party dashboards: confirm those separately.
- **Keep a decision log** (who decided what, and when) and add it to the reports. Don't re-propose skipped findings unless the owner asks. Do re-rate them if their risk grows.
- **List owner actions clearly** under "What you need to do": dashboard settings (payment provider, DNS/CDN, storage, OAuth consoles), production settings, legal review, native-speaker review, company details.

Decisions that come up in most products, with the recommended default:

| Decision | Options | Recommended |
|---|---|---|
| A market's funnel is in the wrong language | Translate everything (texts per section and language, local price format) · hide the language | Translate, with a native-speaker review before launch |
| Legal pages missing | Draft them from what the code really does (services used, cookies, prices, cancellation) for a lawyer to review · empty pages | Draft; never invent company details: keep them in one config file and hide empty fields |
| Withdrawal consent missing | Notice + required checkbox + consent stored with the order · nothing | Add it; the wording goes to the lawyer |
| Social login does nothing | Wire it (client ID only, server-side check of the token, the site's addresses registered with the provider) · hide it | Wire it if it's in the design, otherwise hide it |
| Demo reviews, ratings, counts | Remove · replace with real or neutral copy | Remove before any paid traffic |
| Tracking before consent | Banner with "consent required" · tracking off until the banner exists · accept the risk | Banner; until then tracking off on the live site |
| Public file storage | Turn off the public address and use signed links only · leave it | Turn it off (owner's dashboard action) |
| Cost of AI features | Keep the strongest models · switch to cheaper ones after a side-by-side test | Test first on 10 real inputs; record real cost per run |

## Fix, re-test and re-check

- **Status of each finding:** **Fixed**, **Fixed, needs you** (works, but an owner action is still needed), **Skipped** (owner decision), **Open**. A fix that breaks something else is a **Regression** (Major or higher).
- **Re-test every fix** the way the finding was found, and keep an after-fix screenshot.
- **Re-check before every new report.** Never copy an old status:
  - what changed since the last run (new pages, commits by others, settings);
  - whether the product is now deployed;
  - every finding, again, against the current project.
- **Numbering never changes.** New findings get the next free number (QA-21, QA-22…), even when they belong to the other mode. Note where they were found ("Found in the re-check").

## Output: two reports

Always write **two reports**, one per mode, even after a Mode B run:

- **Mode A report:** checks A1–A9 and the findings they produced (navigation, content, funnel, prices, claims, core feature, static security, mobile, speed).
- **Mode B report:** checks B1–B7 and the findings they produced (checkout, accounts, cancellation and EU rules, consent and tracking, emails, integrated core feature, technical surface).

A finding belongs to the report of the check that found it. The QA numbers are shared by both reports, and each report names the other in its header.

Each report, in English, in this order:

1. **Header**: product, URLs (local and live), mode, the stage declared vs detected, the runs (first run, fixes re-tested, re-check, with date and time zone), scope ("the other checks are in the Mode B report"), environment, test data created, inputs received and missing, what changed since the last run.
2. **Verdict**: the first run (`**<verdict>**: N Blockers, N Majors, N Minors.`) and, after fixes, now (`**<verdict>**: N Fixed, N Skipped, N Open.`), then **Still blocking** / **Must fix before launch** in one sentence.
3. **Fix status** table: finding, severity, status, what changed and what's left. Then **What you need to do** (owner actions, grouped).
4. **Top 3 risks**, one line each, for the person who decides the launch.
5. **Checklist** table: every pass with **First run** and **Now** columns (Pass / Fail / Not tested / Expected at step 6 / Pass, with Minors) and a one-line note.
6. **Findings**, Blockers first. For each one:
   - heading: `QA-NN · Severity · Risk area · Confirmed/Suspected/Found <date>: title`
   - **Status:** first line, with what was re-tested and when
   - Steps to reproduce, Expected (with the source: product document, EU rule or best practice), Actual (dated if it changed), Evidence, Fix plan
7. **Jira bug drafts** for every Blocker and Major: title `[PRODUCT] Auto-QA: <short problem>`, status, acceptance criteria (the exact check that must pass on the re-run).
8. **Left to manual QA**: real-card payment, webhooks and renewals, emails in real inboxes, tracking dashboards, technical checks of step 6a, copy and UAT, plus everything Not tested.
9. **Appendix: evidence screenshots**, grouped by run (first run · after fixes · re-check), numbered, each with a one-line caption naming the finding.

Don't describe the passes that went well: show them only as Pass in the table. Cite screenshots in the text as `` `evidence-<YYYY-MM-DD>/<file>.png` ``; in the PDF they become "Figure N".

**Files**, in `docs/qa/`:

- `<Product>_AutoQA_ModeA_<YYYY-MM-DD>.md` and `.pdf`
- `<Product>_AutoQA_ModeB_<YYYY-MM-DD>.md` and `.pdf`
- `evidence-<YYYY-MM-DD>/` with the screenshots of that day

For a new run, use the new date (or add `_rerun<N>`) and keep the older reports as the record.

## Making the PDF

Build each PDF from its Markdown with a real browser, so it looks the same everywhere:

1. Convert the Markdown to HTML with a small converter: headings, tables, nested lists, `**bold**`, `~~struck~~`, `` `code` ``, evidence references → "Figure N".
2. Style it for print (A4, about 15 mm margins):
   - **Verdicts** as cards: the first run in red, "now" in amber, with count chips (Blockers / Majors / Minors, or Fixed / Skipped / Open).
   - **Statuses** as pills: Fixed green, "Fixed, needs you" amber, Skipped grey, Open red. Severity chips in red, orange and grey.
   - **Findings** as cards with a left border in the severity's colour and the status pill in the card's header row.
   - **Checklist** with Pass/Fail pills in both result columns.
   - **Appendix figures** in a two-column grid with captions; tall phone screenshots are limited in height.
3. Print with headless Chrome (e.g. Playwright `page.pdf`, A4, backgrounds on) with a footer: "<Product> · Auto-QA Mode A · <date>" and the page number.
4. **Check the result before delivering.** Render every page to an image and look at it:
   - no heading left alone at the bottom of a page;
   - no near-empty pages;
   - no empty status lines;
   - screenshots readable (crop full-page shots to the part that matters);
   - every "Figure N" exists.

## Prompt: write the two reports

Paste this, with the brackets filled in, after a test run, after fixes, or to re-check:

```text
Using the webapp-auto-qa skill, write the QA results as two separate reports in docs/qa/:
- [Product]_AutoQA_ModeA_[YYYY-MM-DD].md: checks A1–A9 and their findings.
- [Product]_AutoQA_ModeB_[YYYY-MM-DD].md: checks B1–B7 and their findings.

Before writing, re-check the current project: what changed since the last report
(commits by others, new pages, settings), whether the product is deployed (then add
read-only checks on [live URL]), and every finding again. Never copy an old status.

Rules:
- Keep the existing QA numbers; new findings get the next free numbers.
- Each finding gets a status line first: Fixed / Fixed, needs you / Skipped / Open, with what
  was re-tested and when. Re-rate skipped findings whose risk grew (e.g. now live).
- Each report: Header, Verdict (first run and now), Fix status + What you need to do,
  Top 3 risks, Checklist (First run / Now), Findings, Jira drafts, Left to manual QA,
  Appendix with screenshots grouped by run.
- Save new screenshots in docs/qa/evidence-[YYYY-MM-DD]/ and cite them as
  `evidence-[YYYY-MM-DD]/<file>.png`.
- Respect the owner decisions recorded so far: [decision log or "see the last report"].
- Then build a PDF of each report next to its Markdown, render the pages and fix any
  layout problem before you finish.
- In the chat: the most urgent problem first, both verdicts with their counts, the new
  findings, what I need to do, and links to the four files. Don't commit.
```

## Deliver the reports

- Save the four files (two `.md`, two `.pdf`) and the evidence folder in `docs/qa/`. Don't commit unless asked.
- In Jira, find the product's auto-QA Sub-tasks: "Run automatic QA (webapp-auto-qa skill, Mode A)" under step 5 and "… Mode B" under step 6b, inside the product Epic. If you can't find them, ask for the keys.
- Attach each report to its Sub-task. If attachments aren't available with the tools you have, add the full report as a comment instead. Say which one you did.
- In the chat, give the most urgent problem first, then the verdicts, the counts and the top risks in a few lines, in the person's language. The reports themselves stay in English.

## Log bugs in Jira (only after confirmation)

After delivering the reports, ask once: **"Create the N Blockers and Majors in Jira?"** Create nothing without an explicit yes. Minors are created only if the person asks.

When confirmed:

1. Before creating, search the product Epic for open Bugs with the same title (a re-run may find the same problem). Don't duplicate: add a comment with the new evidence to the existing Bug instead.
2. Create each Bug with:
   - project SF, issue type **Bug**, parent = the **product Epic** (bugs live under the epic)
   - title and description from the Jira bug draft, including steps to reproduce, expected, actual and evidence
   - acceptance criteria: the exact check that must pass on the re-run
   - label `auto-qa`
   - the same sprint as the product's Sprint Tasks
   - assignee: the product's full-stack owner (owner of steps 4–6) when known; otherwise leave it unassigned and say so
   - a "relates to" link to the step 5 or step 6b Sprint Task, matching the mode
3. List the created keys in the chat and add them to the Jira section of the report files (send the updated files again).
4. If a create fails, report which Bugs were created and which weren't; don't retry blindly.

On a re-run, don't change the status of existing Bugs: report them as Fixed, Open or Regression in the reports, and leave the transitions to their owners.
