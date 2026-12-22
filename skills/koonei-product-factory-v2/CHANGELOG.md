# Changelog: koonei-product-factory-v2

Every earlier version is kept in [`history/`](history/) as `SKILL-vX.Y.Z.md` (v1.0.0 was named `koonei-product-factory`). Until 2.2.1 the skill lived in koonei-yuvraj/SaaS-konnei-claude-skill.

## 2.3.0 (2026-12-21, requested by Tony)
- **Added:** `references/design-standard.md`. Part A: mandatory standards for every product (design tokens, WCAG 2.2 AA readability, performance budget, motion safety, motion by screen type, conversion components, mobile first). Part B: five art directions with a style toolkit each (Calm premium, Bold product, Warm playful, Clinical trust, Editorial), a signature element per product, AI-looking patterns to avoid.
- **Changed:** step 3a's name card also asks the art direction (no new stop). Step 3b writes direction, signature element and the full token set. Step 4's PROMPT.md uses Part A + the chosen toolkit instead of "tasteful animations".
- **Added:** quality gate and approval loop in step 4: Claude fixes every Part A fail itself, then a click card (Approve / I want changes / Redo with another direction), at most 2 rounds, then build or Amit decides. Design rounds are recorded in `00_status.md`.
- **Added:** composition rules from Daily Stronger (B2: scale contrast, photography first, a different layout per section, no identical card grids, overlays only for real product UI, no 4-icon strip) and a photo brief in step 3b (`03_photo_brief.md`, one recurring character, one light, shot list with prompts), generated in the step 4 hand-off before the screens.
- **Tested** on Slow Chi (21 Dec 2026) with 9 photos generated from the photo brief: the test added the rules on a full shot list (no photo twice), mobile hero layout, contrast on gradient buttons and 14px minimum for widget labels.
- **Why:** designs from the workflow came back clean but flat and template-like (e.g. Slow Chi).

## 2.2.2 (2026-12-18, requested by koonei-yuvraj)
- **Moved:** the skill now lives in Koonei-ctrl/app-standards, `skills/koonei-product-factory-v2/`, with its old versions in `history/` and this changelog.
- **Changed:** "Updating this skill" now saves each new version to this repo: the old version goes to `history/`, a changelog entry is added here, the plugin version is bumped and the change is pushed to `main` (or a pull request if `main` refuses).

## 2.2.1 (2026-12-18, requested by koonei-yuvraj)
- **Added:** a 🧾 Jira line in every step report, naming the Jira sprint task of the step just finished (sub-steps point to their parent task, e.g. 5a/5b/5c → "<Product> 5 · Build in Claude Code + test + handover pack") and reminding to log the step's total time there. Closes the tracker item "Add a mapping table to the skill and show the Jira step in each step report" together with 2.2.0.

## 2.2.0 (2026-12-18, requested by koonei-yuvraj)
- **Changed:** steps renumbered to match the official workflow and the Jira sprint tasks (New MVP Workflow v3, SaaS space): 1a Intake · 1b Competitor mapping · 2 MVP + product document · 3a Name and domain · 3b Brand file · 4 Design · 5a Build · 5b Test · 5c Handover pack · 6 Devs integrate, then launch (Jira 6a–6e). Old step N maps to: 1→1a, 2→1b, 3→2, 4→3a, 5→3b, 6→4, 7→5a, 8→5b, 9→5c, 10→6.
- **Added:** a table mapping each Jira step (0–7) to the skill's steps and owners, and a rule to always use Jira step numbers in step reports, `00_status.md` and team messages.
- **Changed:** the optional zip at the end of step 2 is now `<Competitor>_steps_1-2.zip` ("Steps 1-2 zip" in the status).
- No change to what the steps do. Projects already in progress: an old `00_status.md` that says "step 6" means the new step 4 (use the mapping above).

## 2.1.0 (2026-12-18, requested by koonei-yuvraj)
- **Added:** an "Updating this skill (always saved to GitHub)" section. Whenever Claude changes this skill, it also commits the new version to this repo: a new `versions/` folder, the plugin pointed at it, a changelog entry, a push to `main` and a `release/vX.Y.Z` branch.

## 2.0.0
Skill renamed to `koonei-product-factory-v2`.
- **Added:** a "Do you want a zip of everything so far?" question at the end of step 3. It builds `<Competitor>_steps_1-3.zip` with steps 1-3 and never includes `00_test_account.md`.
- **Added:** `resources.md`, which holds the Figma link and is saved automatically in step 6.
- **Changed:** the design copy and pages in step 6 are always written in English; launch-language translations move to step 7.
- **Removed:** Vercel deployment and connecting the domain. Step 8 is now "Test" (tested and pushed to GitHub), and hosting moves to the developers' hand-off list. Vercel Pro is no longer a requirement.
- **Changed:** API keys go in a local `.env` instead of Vercel.
- The resume prompts now name `koonei-product-factory-v2`.

## 1.0.0
- First version: `koonei-product-factory` (9 steps from competitor link to a live product on its own domain, deployed on Vercel).
