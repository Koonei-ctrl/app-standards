---
name: "koonei-product-factory-v2"
description: "Koonei Product Factory v2 (adds a 'zip of steps 1-2?' question at the end of step 2; steps numbered as in Jira). Use instead of koonei-product-factory for cloning a competitor's web app/funnel, or when a project has 00_status.md and someone continues a product."
---

# Koonei Product Factory

Rebuild a competitor's web app under a new brand. (Formerly called clone-webapp-funnel.)

Goal: competitor link → live product (acquisition funnel + post-payment flow + member area + AI back-end) on its own domain in about 6 hours of work, leaving devs only accounts/database, Stripe and emails (~2 days). Benchmark: Radiceo (Vestigee clone, Nov 2026) took ~8 h without this skill.

This is a standardized process. Every run follows the same steps in the same order, asks the same questions once at the start, and produces the same files with the same names. Do not improvise extra questions or optional offers along the way. Never ask "do you want help with X" for anything listed in a step: just do it.

## Ground rules

- **Language:** this skill is written in English so anyone can read and improve it. Talk to the user in the language they write in. The design pages and design copy (step 4) are always in English; product copy in the launch languages is produced in step 5a from the intake.
- **Roles:**
  - Product Builder (PB): runs the skill, answers the intake, pays the competitor and the domain with the company card, runs the ChatGPT hand-off (logo + design) with the one zip and one prompt Claude gives, checks the build.
  - Product team: Ale (CEO), Tony (delivery manager), Ish (product manager), Desai (technical development manager). They decide the MVP (step 2) and go / no-go after launch. Desai confirms feasibility. No other approvals.
  - Devs: step 6. Marketing: launch test.
- **Requirements:** Claude Team with Claude in Chrome (also used for domain checks in step 3a), GitHub and Figma connected; ChatGPT Pro; Figma Pro; company GitHub organisation.
- **Hard limits:** never enter card or payment data, never pay, never accept an upsell, never type passwords or verification codes, never solve CAPTCHAs, never ask for or paste API keys in chat. A person does those.
- **Any password the competitor asks for (no asking, always the same):** Claude immediately generates a strong random password (18+ chars), writes it to `00_test_account.md` in the project (site, email, password, plan paid, payment date, cancellation date), and gives it to the PB directly in chat as a code block in the same message, with the instruction "paste it in both fields, click save, write done". The PB types it; Claude never does. Then Claude continues in the logged-in session. Same for any later login or password prompt: give the password from `00_test_account.md` directly.
- **Decide, don't ask:** after the intake, the only stops are the ones marked ⏸ in the steps below. Everything else, decide and say what you decided.
- **Every question is a click, never free typing.** Whenever Claude needs an answer (intake and every ⏸ stop), it uses the multiple-choice question tool (AskUserQuestion / ask_user_input): 2-4 options per question, the recommended one first and marked "(Recommended)", each option with a one-line description; free text only through the tool's own "Something else" field. Max 4 questions per card; more questions go in consecutive cards. Examples of ⏸ stops as clicks: "Design ready. How do we continue?" (Approve, go to build / I want changes / Redo with another art direction); "Did you pay the cheapest plan?" (Paid / Not yet); "Which name?" (the 5 names, recommended first) + "Art direction?" (the 2-3 directions that fit, recommended first); "MVP decision?" (Approved as proposed / Approved with changes → Something else / Not yet); "Do you want a zip of everything so far?" (Yes, zip it / No, continue); "Domain registered?" (Registered / Not yet); "Back from ChatGPT?" (Logo + HTML ready / Only the logo / Problem).

## Hand-off between people (00_status.md)

Several people work on the same product, one after another, and nobody can see anyone else's chat. The only shared memory is the project files. So one file, `00_status.md`, always says exactly where the product stands and what the next person does. Anyone can open a new chat in the project and continue from where the last person stopped, without asking anybody.

**Every new chat starts here, whatever the first message is** ("hi", "continue", "where are we", a competitor link, anything):
1. Read `00_status.md` first, then the other project files it lists. If it doesn't exist, this is a new product: go to step 1a.
2. If it exists, never start a new intake and never re-ask what the files already answer. Show a short "Where we are" block:
   ```
   📍 <Brand or competitor> — Step <N>: <name> (<status>)
   👤 Last worked on by <name>, <date>
   ✅ Done: <steps done, one line>
   ⏳ Waiting for: <who, what> (or "nothing")
   ▶️ Next action: <one line>
   ```
3. Ask one click card: "Who's working now?" → the names already in the hand-off log, then "Someone new" (the name is typed in the tool's "Something else" field; this is the only typed answer the skill allows). If the status says someone else is **working now** and their last update is less than 2 hours old, add a second question: "<name> is marked as working on this. Take over / Just looking, change nothing". "Just looking" means read and answer questions only, no edits to files, repo or Figma.
4. Check the real state before resuming, because a chat can end before the status was updated: latest commit on the GitHub repo, the files in the project, the Figma file. If something is ahead of the status, trust the real state, fix the status and say so in one line.
5. Resume at the first unfinished action, inside the step if needed (not from the start of the step).

**The status is always current, so every chat ends with it up to date.** Claude can't know when a chat ends: people close the app, switch chats or run out of time without saying so. So Claude never waits for "the end": as the last action of every reply in which anything changed (a file, a decision, an answer, a payment, a commit, a stop), it updates `00_status.md` and saves it to the project, before writing its final message. Whoever opens the project next, at any moment, finds the real state. Replies that change nothing (a question answered, a clarification) don't need an update.

**On top of that, Claude updates `00_status.md` itself, without asking**, at every one of these moments:
- the end of every step;
- every ⏸ stop, before asking (the person may leave while waiting, so the status must already say what is awaited and from whom);
- the checkpoints inside long steps: step 1b after the public funnel, after payment and post-payment, after the member area, after cancellation; step 4 when the zip is handed over and when the HTML is back; step 5a after each part (funnel, checkout and post-payment, member area, AI back-end), each pushed to GitHub before updating the status;
- whenever the person says they are stopping, leaving, or handing over.

**`00_status.md` always has these sections, in this order:**
```
# <Brand or competitor> — status
Last updated: <date time> by <name>

## Where the project is (plain words, 3-5 lines, rewritten every update)
<What exists so far, what is happening right now, what is blocking, what happens next. Written so anyone on the team, including people who never used the skill, understands it in 30 seconds.>

Current step: <N. name> — <sub-step>
Status: In progress / Waiting / Done
Working now: <name> (since <date time>) — or "nobody"
Waiting for: <who> to <what exactly> — or "nothing"
Next action: <exact first thing the next person does>
Resume prompt: Use the koonei-product-factory-v2 skill: continue <Brand or competitor>

## Steps
- [x] 1 Intake  - [x] 2 Mapping  - [ ] 3 MVP … (all 10, ticked as done)

## Where everything is
Project files: <list> · Screenshots page: <link> · Test account: 00_test_account.md
Test inbox: <address>, readable only by <name> (the next person asks them for new emails)
Steps 1-2 zip: <Drive link, or "in chat of <name>, <date>", or "not requested"> · Design kit zip: <Drive link or "in chat of <name>, <date>"> · Logo + HTML from ChatGPT: <Drive link>
Figma: <link> (also in resources.md) · GitHub repo: <link>, last commit <hash, date> · Domain: <domain, registered by>

## Open points
- <decisions pending, problems found, things promised but not done>

## Hand-off log (newest first, never deleted)
- <date time> · <name> · Step <N> · <what was done> · <what is left for the next person>
```

**Things that don't travel between people, and how the skill handles them:**
- The competitor's logged-in browser session belongs to one person's Chrome. The next person logs in with `00_test_account.md` (Claude gives them the password in chat as usual; they type it).
- The test inbox belongs to whoever owns it. The status names that person; if emails are still expected, "Waiting for" says to forward them.
- Files in a chat's workspace (zips, screenshots, code not pushed) are lost when the chat ends. Before any stop, Claude pushes code, uploads binaries to Drive when possible, and writes their location in "Where everything is". If a file could only be attached in chat, the status says in whose chat and on which date.
- ChatGPT work happens in one person's ChatGPT account. If someone else takes over step 4, the status says whose ChatGPT chat holds the logo and design, and the zip is re-sent from Drive.

## Step report (end of every step, always this format)

Close every step with exactly this block, short:

```
✅ Done: <one line, what was produced>
🧾 Jira: <Product> <Jira step> · <Jira task name>: log the step's total time (AI waiting + human work) on this task
📁 Add to project: <file name(s)>, or "nothing"
➡️ Next: <step number and name, one line>
📥 Need from you: <what exactly, or "nothing, I continue">
🔁 Status saved. Someone else can continue with: Use the koonei-product-factory-v2 skill: continue <Brand or competitor>
```

The 🔁 line is only shown when the step ends at a ⏸ stop or at the end of a phase (when someone might leave). The status file is updated at every step regardless.

The 🧾 line names the Jira sprint task of the step just finished, from the table in "Steps": 1a and 1b → `<Product> 1 · Start the skill + Claude project`; 2 → `<Product> 2 · MVP + product document`; 3a and 3b → `<Product> 3 · Name and domain`; 4 → `<Product> 4 · Design + design review`; 5a, 5b and 5c → `<Product> 5 · Build in Claude Code + test + handover pack`. `<Product>` is the product's name as in its Jira epic. The line is in every step report, including sub-steps and checkpoints, so time is always logged on the right task.

If "Need from you" is "nothing", continue straight to the next step in the same turn.

**Every hand-off comes with everything ready.** Whenever the PB has to do something outside Claude (ChatGPT, a registrar, Vercel...), the same message contains every file and text needed, so the PB never has to ask or assemble anything. Always exactly **one zip + one prompt**: ONE zip named `<Brand>_<what>_kit.zip` (e.g. `Swoonella_design_kit.zip`) with every file inside, prompt file included, attached in chat; and the same prompt pasted in full OUTSIDE the zip in one copyable code block, written so it refers to that zip by name. Then 2-3 numbered steps ("1. Attach the zip in ChatGPT, 2. paste the prompt, 3. bring back..."). Never several zips, never files to collect from different messages. (The steps 1-2 zip offered at the end of step 2 is not a ChatGPT hand-off, so it needs no prompt.)

**One download per message, nothing else.** A hand-off message shows exactly ONE file card: the zip. No other file is sent, attached or saved to the project in that same turn (no .md copies, no previews, no images), so the PB never wonders which file to use. The message says it explicitly: "Download only `<zip name>`". Project copies of the same text files are saved in the turn before the hand-off or right after the PB comes back. The goal of this skill is that anyone in the team can follow it without mistakes: one linear path, one action at a time.

## Project files (what goes into the project context, and when)

Chats in a Claude project don't share memory with each other; only files added to the project knowledge are shared. **Claude adds every file itself, automatically, without asking**: every text file (.md, .json, .svg, .html) goes into the project with the Projects tool (`project_write`) the moment it is created or updated, and old drafts are removed by Claude too. The project accepts only text, so binary files (zip, images) are attached in chat and, when a connector allows it, uploaded to the product's Google Drive folder ("Product N – <competitor> clone"), with the link written into the matching .md file. The PB is asked to upload by hand only a binary file that could not be uploaded automatically, and the 📁 line says which one and why. Use exactly these names:

| File | Created in | Contains | Used by |
|---|---|---|---|
| `00_status.md` | Step 1a, updated at every step, stop and checkpoint | Where the product stands, who's working, what's awaited, where everything is, hand-off log | Every person who opens a new chat; read first, always |
| `00_intake.md` | Step 1a | All intake answers | Every later step |
| `00_test_account.md` | Step 1b | Competitor test account: email, generated password, plan paid, payment and cancellation dates | Mapping, member area re-login, cancellation check |
| `01_competitor_map.md` + screenshots page | Step 1b | Ordered screen map of funnel, checkout, post-payment, member area, emails; link to the screenshots page | MVP, design, build |
| `02_mvp.md` | Step 2 | Launch / Later / Drop table with the team decision | Design, build, devs |
| `02_product_document.md` | Step 2 (v1), updated in step 5c (final) | A-to-Z product document | Jira epic (Ish), devs and Desai, marketing and ads chats, support, Alessandro and Orlando for keep / scale / kill |
| `resources.md` | Step 4, as soon as the Figma file exists; updated if the link changes | The product's Figma link (file name "<Brand> – web app"), with the date it was created or last changed | Every later chat, build, devs, ads chats |
| `03_brand.md` + `tokens.json` + `LOGO_PROMPT.md` + `03_photo_brief.md` | Step 3 | Name, domain, tone, art direction, signature element, palette, fonts, references, full design tokens (type, spacing, radius, elevation, motion), logo prompt; logo files once the PB brings them from ChatGPT | Design, build, ads chats |
| `04_copy_and_screens_en.md` + `04_design_prompt.md` + `<Brand>_design_kit.zip` | Step 4 | English copy and screen list, the ChatGPT prompt, the Figma link, and the one zip for ChatGPT (brand, logo prompt, copy, MVP, competitor map, screenshots) | ChatGPT, build |

When a later file replaces an earlier one, Claude removes the old one from the project itself.

## Chats: one chat per phase

One product = one Claude project. Inside it, one new chat per phase, so each chat stays short and fast and never runs out of context. Chats don't share memory: they share the project files, which Claude always saves (see above). This works the same in Cowork.

| Chat | Steps | Ends when |
|---|---|---|
| 1 · Map + MVP | 1a Intake · 1b Competitor mapping · 2 MVP + product document | `02_mvp.md` approved, `02_product_document.md` v1 saved and the zip question answered |
| 2 · Brand + design | 3a Name and domain · 3b Brand file · 4 Design | Logo + HTML back from ChatGPT and saved in Figma |
| 3 · Build + test | 5a Build · 5b Test · 5c Handover pack | Tested, pushed to GitHub, product document final |
| 4 · Ads | Creatives and angles for the launch test (other skills) | Launch test running |

- At the end of each phase Claude's step report says, in the ➡️ Next line: "Open a new chat in this project and paste:" followed by the exact prompt in a code block: `Use the koonei-product-factory-v2 skill: continue <Brand>`. The same prompt works for anyone, at any point, not only between phases: `00_status.md` knows the step.
- Any new chat, by anyone, resumes as described in "Hand-off between people": read `00_status.md`, show where we are, ask who's working, check the real state, continue. A different person can pick up in the middle of a phase.
- Files that only live in a chat's workspace (screenshots, zips, code) are lost when the chat ends: before closing a phase Claude makes sure everything needed later is in the project, on the screenshots page, in Figma or in the GitHub repo.

## Steps (always in this order, numbered as in Jira)

Step numbers are the official workflow's and match the sprint tasks in Jira ("<Product> 4 · Design + design review" and so on), so everyone logs time on the right task. Letters split one Jira step into the skill's parts; the Jira task is the number alone. Always use these numbers: in the step report, in `00_status.md` and when talking to the team.

| Jira step | Skill steps | Who |
|---|---|---|
| 0 · Choose the product | before the skill: Alessandro picks the competitor and creates the Jira epic | Alessandro |
| 1 · Start the skill + Claude project | 1a Kick-off and intake · 1b Competitor mapping | Ish |
| 2 · MVP + product document | 2 MVP + product document | Ish |
| 3 · Name and domain | 3a Name and domain · 3b Brand file | Ish |
| 4 · Design + design review | 4 Design | Full-stack owner · review Amit · feasibility Desai |
| 5 · Build in Claude Code + test + handover pack | 5a Build · 5b Test · 5c Handover pack | Full-stack owner |
| 6a–6e · Integrations, QA, content, landing pages, go / no-go | 6 Devs integrate, then launch | Full-stack owner, QA, marketing |
| 7 · Keep, scale or kill | after the skill | Alessandro · Orlando |

1a. Kick-off and intake (5 min)
1b. Competitor mapping, including post-payment (~30 min)
2. MVP + product document v1 ⏸ team decision, then zip question (~20 min)
3a. Name and domain ⏸ PB buys (10 min)
3b. Brand file (~10 min, no stop: continue straight to step 4)
4. Design ⏸ ONE ChatGPT hand-off: logo + whole web app design in English, then Figma (~1 h)
5a. Build (~3 h)
5b. Test (~30 min)
5c. Handover pack (~15 min)
6. Devs integrate, then launch (Jira 6a–6e, ~4 days, devs)

### 1a. Kick-off and intake

The PB starts chat 1 (a new chat inside the product's project) with:
"Use the koonei-product-factory-v2 skill: [competitor name], [URL]."

Reply with the full intake right away, every time, as clickable cards only (3 cards, consecutive), even if some answers seem obvious:

Card 1
1. Competitor: "Is this the competitor? <name> – <URL>" → Yes, that's it / Something else.
2. Markets and languages → Italy first, then Europe – IT, EN, ES, FR, DE (Recommended) / Europe from day 1 – same 5 languages / US / UK only – EN / Something else.
3. Test email (an inbox the PB can read, used in every form so post-payment emails are captured) → My work email (Recommended) / Something else.
4. Test persona typed in the funnel → Claude invents a realistic one (Recommended) / Something else.

Card 2
5. Chrome + company card ready to pay the cheapest plan at checkout → Ready (Recommended) / Not yet (Claude stops until it is ready).
6. Name ideas or words to avoid → None, Claude proposes (Recommended) / Something else.
7. Style references → None, Claude proposes 3-5 (Recommended) / Something else.
8. ANTHROPIC_API_KEY and REPLICATE_API_TOKEN available for the build (local .env, never pasted in chat) → Already set / Desai or the devs add them before step 5a (Recommended) / I'll add them before step 5a.

Card 3
9. Project shared with Alessandro, Tony, Ish and Desai (they decide the MVP in step 2) → Yes, shared (Recommended) / Not yet (Claude stops until it is shared).
10. Your name, for the hand-off log → typed in "Something else" (the only typed answer in the skill).

Write the answers to `00_intake.md`, and create `00_status.md` (structure in "Hand-off between people") with the PB as "Working now" and the first log entry. Don't ask anything else later that this list already covers. Demo content is never asked: the first version always includes it (see step 2).

### 1b. Competitor mapping (Claude in Chrome)

- Open a new tab and walk the public funnel with the test email and persona: landing → quiz/onboarding → every result/loading screen → email capture → signup → plan selection → checkout. Screenshot every screen; note copy, prices, trial, renewal terms, payment methods, languages and how the language selector works.
- ⏸ At checkout, stop. The PB pays the cheapest plan on the company card.
- **After payment, capture everything** (this is the part competitors make most money on and is easy to miss):
  - every upsell, downsell and order bump, with price and copy (screenshot, then decline or skip; never accept, the PB decides if one is worth buying to see inside);
  - thank-you / confirmation page and any post-payment onboarding or extra quiz;
  - account creation and password setup (Claude generates the password, writes `00_test_account.md` and gives the password to the PB in chat; the PB types it), app download prompts;
  - every email that arrives in the test inbox (receipt, welcome, onboarding sequence, upsell emails), with subject and timing; ask the PB to forward or screenshot them if the inbox isn't reachable.
- Member area through the logged-in session: every section, each tool (upload → result), account, billing, plan change, limits/credits. Walk the cancellation flow, including retention offers, and stop before the final confirm.
- ⏸ When the mapping is complete, the PB confirms the cancellation (and turns off any auto-renewal), so no renewal is charged to the company card. Note the cancellation date in `01_competitor_map.md` and `00_test_account.md`.
- Output: `01_competitor_map.md` (ordered list: screen, purpose, data collected, price/offer, next screen; sections Funnel, Checkout, Post-payment, Emails, Member area, Cancellation) + **screenshots page**:
  - number every screenshot in the order taken (001, 002…) and drop duplicates and loading spinners;
  - before publishing, blur the test email, passwords and any inbox/browser chrome (crop email screenshots to the email body), otherwise publishing is blocked;
  - publish them as one private gallery page (Artifact tool, files published from disk: `index.html` grid + `img/001.jpg`…), titled "<Competitor> – competitor screenshots"; click an image to open it full size;
  - write the page link at the top of `01_competitor_map.md` and tell the PB to share the page with the team from its Share button (Claude can't share it).
  - The project only accepts text, so screenshots never go into the project as files.

### 2. MVP + product document v1 ⏸ team decision

- Table of every feature and screen: Launch / Later / Drop, one line of reason each (conversion/retention impact, AI cost per user, build effort).
- Fixed rules: the funnel, checkout and full post-payment flow (upsells, downsells, thank-you, onboarding) are always Launch, cloned in full, because that is what sells. "In full" means structure, steps, offers and logic. Demo content is standard and always built in the first version, never asked: every review, rating, user counter, countdown timer, promo code, scarcity badge and live-buyer pop-up the competitor has is cloned as demo content, listed in the MVP table as "demo, remove before paid traffic", and replaced with a compliant version or removed before launch. Member area cut to the core loop + account, billing and 2-click cancellation. Multi-language with a selector is always Launch. Physical products → digital alternative or Drop.
- Pricing: competitor's structure, adapted to the launch markets; flag anything that conflicts with EU rules (withdrawal button from 19 Jun 2026, German §312k cancellation button, OSS VAT, GDPR, no fake scarcity or fake reviews in paid traffic).
- ⏸ Present it for Ale, Tony, Ish and Desai. Desai confirms feasibility. Write their decision into `02_mvp.md`. Only Launch items get designed and built.
- Right after the decision, with no further stop, Claude writes **`02_product_document.md` v1** and saves it to the project, so Ish can copy it into the Jira epic and devs, marketing and support can start in parallel. Written so anyone in the team understands it: what the product is and for whom; the competitor; the user journey screen by screen (funnel → checkout → post-payment → member area → cancellation); every Launch feature; prices, intro offers, renewals, upsells and downsells; launch markets and languages; unit economics (revenue per customer, AI cost per user, break-even cost per customer); legal points; demo content to remove before paid traffic; what devs integrate in step 6 (accounts, database, Stripe offers, emails); open questions. Name, domain and brand are marked "to be filled in step 3" and added there.
- **Zip of steps 1-2 (last action of step 2, before step 3a).** After `02_mvp.md` and `02_product_document.md` v1 are saved, Claude updates `00_status.md` (this is a ⏸ stop, so the status says an answer is awaited), then asks one click card in English: "Do you want a zip of everything so far?" → Yes, zip it (Recommended) – one download with steps 1-2 (intake, competitor map, MVP, product document v1) / No, continue – go straight to step 3a.
  - **No:** continue straight to step 3a in the same turn.
  - **Yes:** build `<Competitor>_steps_1-2.zip` (e.g. `Vestigee_steps_1-2.zip`; the brand name doesn't exist yet) containing `00_status.md`, `00_intake.md`, `01_competitor_map.md`, the screenshots numbered 001, 002… in an `img/` folder (already blurred as in step 1b), `02_mvp.md` and `02_product_document.md` v1. **Never include `00_test_account.md`** (generated password, card payment and cancellation dates). Send it in a message with only that one file card, saying "Download only `<zip name>`"; continue to step 3a in the next message. No prompt is needed with this zip.
  - The zip is binary, so it is not added to the project. Upload it to the product's Drive folder if a connector allows it and write the link (or "in the chat of <name>, <date>") under "Where everything is" in `00_status.md`.
  - For this step only, the step report's "Need from you" says "your answer on the zip".

### 3a. Name and domain ⏸ PB buys

Always do this without asking:
- Generate candidates that are, first of all, easy to pronounce and remember in English (an English speaker reads it right the first time and can spell it after hearing it once), then easy to say in the launch languages, unique, brandable, clearly tied to the niche. Short, no hyphens or numbers. Prefer real English words or roots over invented foreign-sounding names.
- Check every candidate's .com via RDAP (https://rdap.verisign.com/com/v1/domain/<name>.com: 404 means available). Use Claude in Chrome for this by default, because the chat shell usually can't reach that domain; use the shell only if it can. Show only available ones: 5 options in a table (name, why it works, .com status), with one recommended.
- Pick the art direction from `references/design-standard.md` (B1) using audience and niche.
- ⏸ The PB picks in ONE click card with two questions: the name (5 options) and the art direction (the 2-3 directions that fit, recommended first, each with a one-line reason). Then the PB registers the .com.

### 3b. Brand file (no stop)

- Read `references/design-standard.md` first; it is the design spec for steps 3b and 4.
- Write `03_brand.md`: name, domain, one-line positioning, tone of voice with do/don't examples, **art direction** (the one picked in step 3a, with its reason), the product's **signature element**, palette (hex, with roles), font pairing (Google Fonts, with the reason), 3 live reference sites with the chosen mood (from the intake, or proposed by Claude; never the competitor).
- Claude does not design the logo: the PB generates it in ChatGPT during step 4. Claude writes `tokens.json` with every group in A1 of the design standard (type scale, spacing, radius, borders, elevation, colour, motion), fonts taken from the chosen toolkit, a palette swatch PNG and `LOGO_PROMPT.md` (what the brand is, the feeling, palette hex, font mood, what to deliver: wordmark + symbol, light and dark, app icon/favicon, transparent PNG, 4 options first then refine; what to avoid: the competitor's mark, well-known logos, clichés, AI-looking gloss). These go inside the step 4 zip; nothing is handed over here.
- Write `03_photo_brief.md`: one recurring character matched to the audience (age, look, wardrobe in a brand colour), one home or location, one light, one film style, and a shot list with aspect ratios (hero desktop 3:2 with empty space for the headline, hero mobile 4:5, one image per feature or practice, 1-2 details, one closing wide shot), each with a ready-to-paste prompt. Prompt 0 creates the character reference; every later prompt says "same woman/man, same home, same style and light". The shot list covers every section of the landing (usually 12-14 images: hero desktop and mobile, one per feature or practice, 3-4 for the mosaic, 1-2 details, one closing wide shot), so no photo appears twice on the page. The hero desktop shot leaves empty wall or sky for the headline; the mobile shot puts the person in the lower half, because on mobile the text sits above the photo, never on the person.
- No stop here: the logo prompt goes into the single design hand-off of step 4, so the PB does logo and web app design in ONE ChatGPT chat.

### 4. Design kit ⏸ ONE ChatGPT hand-off (logo + whole web app)

- Rewrite all competitor copy screen by screen in **English**, whatever the launch markets are: same concepts and funnel logic, more emotional and persuasive, never copied verbatim. The launch languages are produced in step 5a, where the English copy is translated into the language files.
- Build the zip contents and a PROMPT.md that says:
  - design in this order: funnel → checkout → post-payment (upsells, thank-you, onboarding) → member area;
  - **every page, label, button, error and empty state is written in English; do not generate any other language.** The language selector in the header is shown with EN active, and the layout leaves room for longer text in IT, ES, FR and DE;
  - structure, flows and texts are fixed; the look follows the brand file, the art direction and the references, and must not look like the competitor;
  - use only the values in `tokens.json`; follow Part A of `references/design-standard.md` (mandatory standards) and the toolkit of the chosen direction from Part B, plus the AI-looking patterns to avoid (copy Part A, B2 composition, the chosen toolkit and B4 into PROMPT.md; put the file itself in the zip);
  - the signature element from `03_brand.md` appears on every page; language selector in the header;
  - deliver HTML+CSS(+JS), not images; desktop 1440 and mobile 390; every state of each AI tool (empty, upload, progress, result, error); cancellation stays 2 clicks;
  - 2 sample screens first, then the rest in the same style.
- ⏸ ONE hand-off for logo + design: Claude attaches a single `<Brand>_design_kit.zip` (brand file, tokens, palette, LOGO_PROMPT.md, English copy and screens, MVP, competitor map, reference screenshots, PROMPT.md) and pastes ONE prompt in a code block that asks ChatGPT, in order: (1) the logo (4 options → PB picks → final set), (2) the photos from `03_photo_brief.md`, in order, in the same chat so the character stays the same, (3) 2 sample screens for approval using those photos, (4) every screen of funnel, checkout, post-payment and member area as HTML/CSS/JS, delivered as a ZIP. The pasted prompt repeats the English-only rule: all pages and text in English. The PB brings back the logo files and the HTML ZIP.
- When the HTML is back: run "Quality gate and approval" from `references/design-standard.md`. Claude checks every screen (plus broken parts, missing screens, changed copy) and fixes every Part A fail itself, then ⏸ shows screenshots and video with the approval card: Approve / I want changes / Redo with another art direction. Small changes Claude makes in the HTML; only a redo goes back to the design tool. Maximum 2 rounds; on the third card: go to build with open changes as enrichment items, or send to Amit. Write the gate results, the video link and "Design rounds: N" into `04_copy_and_screens_en.md` and `00_status.md`.
- Figma shows static frames only: the motion lives in the HTML and in the video, so the Figma file gets a "Motion" note on each page with the video link.
- Then Claude recreates every screen in Figma itself, with the Figma connector (code-to-design from the HTML), in ONE file per product named "<Brand> – web app", pages: Logo & brand, Funnel, Checkout & post-payment, Member area; mobile 390 and desktop 1440 frames, in screen order. Right after the Figma file is created, Claude writes its link into `resources.md` and saves it to the project automatically (no asking, no action from the PB); if the link ever changes, Claude updates `resources.md` and removes the old link. The Figma link is written into `04_copy_and_screens_en.md`. No action from the PB.

### 5a. Build (agreed MVP only)

Stack: Next.js (App Router, TypeScript), GitHub (company organisation), flat ESLint config, Next/React on the latest patched version.
- Multi-language from the first line: all texts in language files, one per launch language; selector in the header with flags; language detected from the browser and remembered; AI prompts receive the user's language. The English design copy is the source: translate all of it into the launch languages here.
- Funnel: if the design is a static prototype, serve it from public/ (rewrite / to /index.html) and move texts into language files.
- Checkout and post-payment: the pay button runs the full post-payment flow (upsells, downsells, thank-you, onboarding) before /app, exactly as mapped, so devs only plug Stripe into each offer.
- Member area under /app: only MVP sections, account, billing, 2-click cancellation with the retention offer.
- Data: client store (localStorage + IndexedDB) shaped like the future database tables.
- AI back-end as API routes: Claude (claude-sonnet-5-5) for text with JSON-only prompts that never invent facts; Replicate for images/video (create prediction + polling); file proxy; origin check + per-IP rate limit; monthly limits in the UI; clear "missing key" state; model ids overridable by env vars; "Try an example" button on every tool. If keys are set, run every tool once with a real example and check output quality.
- noindex everywhere until launch.

### 5b. Test

- Playwright: every route, desktop + mobile, every language; page errors; key flows end to end (funnel → checkout → every upsell → thank-you → app, a tool example → result, full cancellation); screenshots.
- Commit with attribution and push to GitHub. Done means tested and pushed; this skill does no deployment.

### 5c. Handover pack

- Update **`02_product_document.md` to its final version** (same file, not a new one): name, domain and brand, Figma link, screenshots of the real screens, final limits and real AI cost per user, anything that changed during design and build, and the full list of demo content to remove. Claude saves it to the project itself; `02_mvp.md` stays as the decision record.
- All screens: Figma link, plus Drive if connected.
- One-page summary: time spent, done, left with estimates.
- README in the repo for devs.

### 6. Devs integrate, then launch (Jira 6a–6e)

In Jira this step is split into 6a Integrations (hosting, domain, DB/auth, Stripe, CRM, emails) · 6b QA before launch · 6c Content: video + image ads · 6d Additional landing pages (from step 4) · 6e Go / no-go and campaign launch. The skill covers none of them directly; the handover pack from step 5c is what 6a starts from.

- Left intentionally: hosting (deploy to Vercel or equivalent and connect the domain, half day), Supabase accounts + database + server-side limits (1 day), Stripe trial/subscription/each upsell/portal/webhooks (half day), Resend emails matching the competitor's sequence in every launch language (half day). Accounts in the company's name.
- README lists env vars, routes, languages and their files, every post-payment offer and where Stripe plugs in, demo content to remove (every item marked "demo" in `02_mvp.md`), launch checklist.
- Before any paid traffic: all demo content removed or replaced, competitor subscription confirmed cancelled, noindex removed.
- Launch test: small paid budget in one country; compare cost per customer with revenue per customer; the product team decides scale or kill.

## Updating this skill (always saved to GitHub)

This section applies only when someone asks Claude to change this skill itself, not when running it for a product. Every version of the skill is stored in https://github.com/Koonei-ctrl/app-standards, folder `skills/koonei-product-factory-v2/`, so a change is not finished until it is there too. Do this in the same turn as proposing the change, without asking:

1. **Pick the version number.** Read `skills/koonei-product-factory-v2/CHANGELOG.md` for the current version, then use semver: patch (2.2.3) for wording fixes, minor (2.3.0) for a new step, question, file or rule, and major (3.0.0) for a renamed skill or a changed flow.
2. **Keep the old version.** Attach the repo with push access and clone it. Copy the current `SKILL.md` to `history/SKILL-v<current version>.md` before changing anything. Never edit a file in `history/`, and never name one `SKILL.md`: tools would install it as a second skill.
3. **Write the new version** to `skills/koonei-product-factory-v2/SKILL.md`, with its other files if any, inside the same folder.
4. **Record the change.** Add an entry at the top of the skill's `CHANGELOG.md` with the version, the date and who asked: what was added, changed or removed, in plain words. Bump the patch number of `version` in `.claude-plugin/plugin.json`, as the repo's README asks for every change.
5. **Commit and push.** Use the message `koonei-product-factory-v2 vX.Y.Z: <short summary>` and push to `main`, as the repo's README describes. If `main` refuses the push, push a branch with the same name and open a pull request.
6. **Report it.** In the reply, give the version number and the commit or pull request link, and say that the repo is updated whether or not the skill card is saved. If the person doesn't save the card, offer to revert that commit.

If GitHub can't be reached (no access or a push refused), still propose the skill change. Say in one line that it isn't in GitHub yet and why, and attach the new skill folder as a zip so someone can add it later.
