---
name: ad-router
description: START HERE for any ad-video request, for any client - a pasted brief, a video or Drive link, a reference video to copy the style of, a client comment, a translation ask, or several at once. Reads the request, decides which skill(s) apply - style-reference, video-ad, hook-variant, ad-fix, ad-localize, heygen-lipsync, and for group scenes or extra camera angles the micro skills cast-lineup, location-plate, ensemble-master, camera-angle, free-coverage - and runs them in the right order, so the user never has to pick a skill. Use whenever the user shares a brief (FORMAT // CO#-B#-H#, "Test variable", "NEW SCENE 1"), a finished ad to change or translate, or says "next video", "do the same job", "fix this", "translate these".
---

# Ad router: one entry point, the right skills in the right order

Job: turn whatever the user pasted into a short plan of skill runs, say the plan in ONE line, then execute it by invoking each skill with the Skill tool, in order, passing what you learned. Don't ask the user which skill to use; only ask what the skills themselves need (choices, approvals, missing files).

## 0. Defaults first
Read `DEFAULTS.md` in this folder before anything else: it holds the editing defaults, the production checklist and the precedence order (brief > DEFAULTS.md > client memory > the skill; memory holds client facts only and never overrides a process rule). Client memories hold client facts only (brand, claims, pricing); process rules live in DEFAULTS.md and nowhere else.

## 1. Read the request: collect the signals
From the text, files, links and screenshots, note:
- **Brief header:** `Format <FORMAT> // CO#-B#-H#`, `ANGLE n - <name>` (A1, A2... plus the angle name), `Test variable:`, `Note:`, `Naming:`, a `NEW SCENE 1` block, "From here on: continue with H1 from ...".
- **Media:** a video file or link (finished ad? source to translate? reference format? a style reference "make it like this"?), screenshots with comments, a context.md (run `/context-saver` first if the client is new).
- **Verbs:** make, translate/dub/lipsync, fix/change/remove/replace, "same job as before".
- **Languages named:** IT, ES, FR, DE, NL, PL, PT-BR, PT-PT.
- **Several videos in one message:** plan each one, then run them one after another.

## 2. Look up what already exists
Run `python3 ~/.claude/skills/ad-router/scripts/find_project.py <code words>`, e.g. `CO#-B#` plus the format word (`GRWM`, `STORYTIME`).
- **Codes repeat across angles and formats.** The same code can exist under two angles or formats. Match angle + format + code, not the code alone.
- **Any existing project:** `py -3 ~/.claude/skills/ad-router/scripts/pipeline.py status <project>` first: it shows the stage reached, open hand-off notes and the NEXT skill. The contract every skill follows is `PIPELINE.md` in this folder.
- **PROJECT with project.json:** reuse its voice, master frame, hooks and clean master.
- **FOLDER only, or no match:** an older or outside ad. The skills will need the clean master and the voice (hook-variant section 1 covers finding them).

## 3. Decide: decision table (first match wins; combine rows when several apply)

| Signals | Skill(s), in order |
|---|---|
| A reference video or link "in this style", "make it look like this", "same editing as this ad", or a context.md that names a reference, plus a script or brief | **style-reference** first (writes `00_REF/style-card.md`, free) → then the row below that fits the brief (usually **video-ad** → **ad-edit**). shot-planner and ad-edit read the card; ad-edit also runs `rhythm_match.py` for the pace |
| A brief, a reference-only request or a context.md WITHOUT locked wording ("write the script", "write the vocals", a new angle or awareness stage) | **ad-script** after the brief (and after style-reference if there is a reference): awareness stage + angle asked in the one message, script.tsv with key words, three hooks, compliance check, user approves the script → then **video-ad** from part 02 |
| Brief with a full script, new character/story, `Test variable: ANGLE`/`CONCEPT`, or "Note: H1 ... not produced yet" | **video-ad** (assets: voice, frames, clips) → **ad-edit** (the edit) |
| "the edit looks poor", "doesn't match the app", re-cut, pacing, transitions, graphics of an existing ad | **ad-edit** |
| `Test variable: HOOK`, `NEW SCENE 1`, "only the opening changes", H-number ≥ 2 | **hook-variant**. If H1 doesn't exist yet: **video-ad** for H1 first, then **hook-variant** |
| Brief says "Produce H1 first, then this hook" | **video-ad** (H1), then **hook-variant** (H2/H3...) |
| Client or user comment on a delivered video: a word/name/brand said wrong, "card instead of cards", stress, captions to remove or move, hook text, outro language | **ad-fix** |
| "translate", "dub", "lipsync to <lang>", a list of languages, English UGC to make Italian, "do the 7 languages" | **ad-localize** (it calls heygen-lipsync / ElevenLabs dubbing itself) |
| Only "send this to HeyGen and give it back", with no text, hook or outro edits | **heygen-lipsync** directly |
| Translation AND on-screen changes (hook text, outro, caption blur) | **ad-localize**, then **ad-fix** steps per language (ad-localize section 3 already points there) |
| New ad AND translations requested together | **video-ad**, then **ad-localize** on the finished master |
| Any of the above with a group scene (3+ people on screen, a table/meeting/class, or one location from several angles) | same skills; **video-ad section 4** switches to the micro skills `cast-lineup` → `location-plate` → `ensemble-master` → `free-coverage` / `camera-angle`. Say so in the plan line |
| Only "more shots / another angle / a vertical version" of a scene that already has a master frame | **free-coverage** (free crops, push-ins); **camera-angle** only if the camera must face another way |
| "add effects", "make it more dynamic", "what effects fit", a brief naming effects (spotlight, glass graph, stamp...) on a talking-head/selfie/storytime ad | **effects-picker** (picks + places effects, renders with the `effects` skill) inside **ad-edit**, before captions and the outro |
| "wrong angles", "random clips", "no reason behind the shots", "shots too long", storyboard / animatic to plan or audit | **shot-planner** (video-ad step 3b; storyboard + animatic before any video) |
| "test the chain", "why do the skills not fit", audit finished ads without spending | `py -3 scripts/chain_test.py <project>...` (free dry run: stage files, handoffs, cuts on the voice) |
| "Which model should I use", or a new visual style not done before | **image-model-picker** (run a cheap bake-off if two models are close) |
| "Save this style for upcoming videos" | write/update the house-style memory; no skill run |
| Cost, credits, "how much did the last 4 videos cost" | answer from `cost_log.py total <project>` (COST_LOG.csv; older projects: CREDITS_LOG.csv) / `transactions`; for the month `cost_log.py month`, for planning `cost_log.py forecast --videos N`; no skill run |

## 4. Say the plan in one line, then run it
Examples:
- "Plan: video-ad for A5 PIXAR GRWM CO#-B#-H# → then hook-variant H2 (brief says produce H1 first)."
- "Plan: hook-variant H3 on A2 Pixar Storytime CO#-B# (H1 made outside: needs the clean master + voice) → ad-fix caption blur on the body."
- "Plan: ad-localize ES FR DE NL PL PT-BR PT-PT for 6 videos → ad-fix outro swap per language."
- "Plan: style-reference on the TikTok link (style card, no credits) → video-ad for CO#-B#-H1 with the script → ad-edit to the card."
- "Plan: style-reference on the client's reel → ad-script (problem-aware, angle: the box of photos) → video-ad → ad-edit to the card."

Then:
0. **Costs:** run `python3 ~/.claude/skills/ad-router/scripts/cost_log.py sync` once at the start: it sends the totals of videos that became Approved in Notion since the last run. If it says Notion isn't set up, say so in one line and carry on.
1. **Code and language:** every paid call and every step's minutes are logged under the video's own code and language (a hook variant or translation has its own; DEFAULTS rule 29). Check the balance with `cost_log.py balance` before the first paid step.
2. **Run** each skill with the Skill tool, passing a short args summary: code, angle, format, project path, languages, and what the brief changes.
3. **Between skills,** carry results forward: the project.json path, the clean master file, the voice id. Don't re-derive them.
4. **The user's approval gates stay inside each skill:** frames before video, cost quotes before batches. The router never skips them.
5. **When a step is blocked** (no clean master, unknown voice, credits out), finish what doesn't depend on it, then report the block in one line with the exact question.

## 5. Close
Give one short report for the whole plan:
- what was delivered, per video;
- what is still waiting, and on what;
- the total credits across the steps.
