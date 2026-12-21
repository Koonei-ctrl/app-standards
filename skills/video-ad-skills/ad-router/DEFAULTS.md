# Defaults for every ad

Read this file first on every ad request, before the brief. Precedence when two rules disagree: **the pasted brief > this file (process rules) > the client's memory (client facts: brand, claims, pricing, naming, glossary) > the individual skill's instructions.** A client memory never overrides a process rule in this file; if an older memory contradicts a line here, the line here wins and the memory is to be corrected, not followed. A client memory may only add a stricter client-specific value (for example a resolution) when the default leaves it open.

To change a rule: edit this file, put the date and the incident beside the line, commit and push. Every editor gets it at the next `git pull`; every session after that follows it. Items 1 to 4 were set by Muhammad Ali on 9 Dec 2026; item 5 on 16 Dec 2026. Every other line comes from a real incident on the Radiceo or MySharpMind ads (24 Nov to 9 Dec 2026); the incident is named so the rule can be challenged. "Checked by" says whether a script enforces it or a person has to.

## Your five

1. **Seedance resolution:** ask 720p or 480p before the first batch and quote the cost at that resolution. Radiceo silent screen clips are 720p. Checked by: person.
2. **Device screens are never empty, green or composited.** Every phone or laptop screen is generated into the frame with image gen, using the original Figma PNG as a second reference, and the clip is made from that frame. Incident: tracked WhatsApp chat on the HeyGen phone, "false again", Farina 4 Dec. Checked by: person at the frames sheet.
3. **Talking head means HeyGen, best available model,** driven by the ElevenLabs line. Non-speaking shots: see item 5. Incident: Farina brief, 3 Dec. This replaces any earlier memory that says "Seedance native audio plus a HeyGen lip-sync pass" for talking heads; that was the method before 3 Dec. Checked by: person.
4. **One caption style per video, always on,** same font, size, colour, highlight and background on A-roll and B-roll. Captioned file is the main deliverable plus a clean copy. Incident: client caption notes on Pixar storytime, 2 to 3 Dec. Checked by: captions script, single style flag.
5. **Video models (16 Dec 2026): lip-sync = HeyGen; b-roll and other non-speaking shots = MAGI-2, Kling or Wan (Happy Wan); Seedance only when really needed.** "Really needed" means the shot can't be done by those three (it failed on them, or it needs Seedance-only features such as omni-reference with several identity references), and the user has said yes after seeing the reason and the quote. Pick between MAGI-2, Kling and Wan per shot with a cheap test when unsure; model ids, credits per second and limits are in `video-ad/scripts/models.py` (`magi_2`, `kling_4_5_preview`, `happy_wan`; quoted 16 Dec 2026), and `build_clips.py` refuses Seedance without `--allow-seedance`. Replaces item 3's "Seedance only for non-speaking shots" and item 11. Checked by: person, in the plan line and the cost quote.

## Voice and lip-sync

5. **The speaking clip's own audio, always.** Never overlay an ElevenLabs track on a Seedance or HeyGen clip. Incident: about 80% of clips drifted across 3 MySharpMind videos, about 77 min lost. Checked by: the edit builder, sync shots take clip audio.
6. **Voice padded to exactly the clip length,** 0.6 s lead silence on short lines. Incident: a 2 s line in a 4 s clip came out 1.7 to 1.9 times slower, 27 Nov. Checked by: clip builder, refuses a shot whose speech does not fit.
7. **Cuts land on phrase starts; a sync shot may hold several sentences.** Splitting a sentence across two clips is allowed only at a sound tag or a comma, and the chain test reports it. Incident: "la vigilia di Natale" cut mid-phrase, storytime 3 Dec. Checked by: storyboard warning, not a fail.
8. **Pauses get small motion, big actions only on spoken words.** Never prompt "hold still". Incident: Seedance froze frames and re-timed pauses by up to 1.16 s, 2 Dec. Checked by: person writing the direction.
9. **Fix lip-sync in generation, never in post.** Word warping, phrase warping, video retiming, voice swap and VEED were all rejected by the client on 27 Nov. Two takes up front on risky lines, re-roll only failures above about 150 ms. Checked by: take checker.
10. **Never change the provided voice.** One wrong word is spliced, not re-voiced. Incident: client could hear a re-voiced line. Checked by: person.
11. **Lip-sync is HeyGen (item 5); never MAGI-2 via image references for speech.** Incident: MAGI-2 failed lip-sync on almost every clip, 2 Dec. MAGI-2 is fine for non-speaking b-roll. Checked by: person picking the model.

## Frames

12. **Storyboard and animatic before any frame; frames from one master per scene.** Incident: 484 credits spent on frames generated from the brief, the film "read as random clips", 30 Nov. Checked by: pipeline gate, storyboard before frames.
13. **Real product screens over blurred or turned-away screens whenever the client can supply them.** Incident: both Radiceo talking heads got a 4 Dec fix round for real screens. Checked by: person at the brief.
14. **Speaker framed mid-height when effects are planned.** Incident: above-head effects hid behind the hair, 29 Nov test. Checked by: person at the frames sheet.

## Edit

15. **Every b-roll shot is real video, 0.8 to 2.2 s, nothing static over 2 s.** Incident: 5 of 8 b-roll shots were stills, cut judged "very poor", 28 Nov. Checked by: edit QA, static-stretch fail.
16. **Faces fully in frame on every crop and split.** Incident: a split-screen crop cut the head off, 28 Nov. Checked by: face-safe script exists but has never been run; run it.
17. **Graphics come from the real screens and the brand file.** Incident: invented dark-theme graphics "did not match the app", 28 Nov. Checked by: person at the EDL approval.
18. **Music only in the outro on voiceover and talking-head ads.** Incident: client removed music from the body on two ads, 27 Nov. Checked by: person.
19. **No jump cuts inside one shot.** Incident: Pixar storytime fix5, 3 Dec. Checked by: person.
20. **Readable elements inside Meta's safe middle** (y 285 to 1248 px, x 65 to 1015 px): captions at y 0.60, hook text, cards, prices, logo, CTA. When an element would cover the face, move it inside the safe middle first, then shrink it, and only then let it enter a band (Feed over Reels) and say so in the delivery note. Outros we make keep logo and CTA inside the safe middle. Frames keep readable screens inside the safe middle and the speaker's mouth above y 1050 so captions never cover it. Incident: 0.70 sat in the Reels CTA band, Jira 9 Dec. Checked by: captions default, `safe_zone.py` box/pos/diff; person for the face trade-off.
21. **Hard cuts by default, zoom-through or whip into full-screen UI, crossfade only into the outro.** From the EDLs of 8 edited ads, no incident. Checked by: person.
22. **Effects only when the brief asks,** on face shots, 2 to 4 per 30 s, our text, real numbers. Tested once, never shipped. Checked by: the placer script.

## QA and delivery

23. **Transcript against script with the glossary spelling,** and listen for brand names and numbers. Flag a mispronunciation for a human fix, not a regenerate loop. Incident: "ottantasei", "Piegata", "Radicheo", 2 to 3 Dec. Checked by: compare script.
24. **Watch the final in real time and look at the contact sheet.** Metrics passed on an ad that still felt like random clips, 30 Nov. Checked by: person, recorded in the edit gate note.
25. **Hook variants change only the hook block; H1 is never re-rendered.** An MD5 of H1 is stored before H2 is built. Skipped H-numbers are deliberate (Meta already had an "H2" name once). Checked by: MD5 file.
26. **Fixes change the smallest thing possible,** old version kept in `_rejected/`. Checked by: person.
27. **Quote before every batch at 3.6 credits per second** and check the balance. Incident: the shared account was drained mid-job twice; Seedance is 75 to 85% of every project's spend. Checked by: person.
28. **Report every video:** name, hands-on time per step, revisions on their own line, credits used and balance. Incident: rework was about half again on top of first builds, almost all on Pixar and podcast ads. Checked by: person.
29. **Cost and time per video (v1.1, Tonny's proposal, 16 Dec 2026).** All generation goes through the skills; browser use isn't tracked (the monthly check finds it). With `cost_log.py` in `ad-router/scripts/`:
    - after every paid call, first try or regeneration, any tool: `log <project> --tool <Higgsfield|HeyGen|ElevenLabs> --model <m> --credits <n> [--resolution --seconds] [--attempt regen] [--job <id>]`;
    - at the end of every step: `time <project> --step <step> --minutes <n> [--revision]` (rework after feedback is its own number);
    - a hook variant, fix or translation logs into its parent's files under its own `--code`/`--lang`;
    - nothing goes to Notion during production. `sync` writes AI Cost (all) in € and AI Credits (all) once to rows whose Status is Approved and AI Cost is still empty (key: Creative + Lang); Regenerations, Time (min), Revision (min) and Cost synced only if the database has those columns; rows with no log are left empty;
    - report in € per approved video: € per credit = plan price ÷ included credits, top-ups counted separately; subscriptions such as Claude Code are a fixed monthly line;
    - monthly check (Valentina, ~15 min): `month [YYYY-MM]` credits per tool vs each dashboard; a gap above ~10-15% is untracked use;
    - forecast: `forecast --videos N --extra-eur <Affiliate>` = N × average € per approved video + extra + 20%; re-run if the default resolution moves to 720p (about double the credits);
    - balance: `balance --tool <t> --credits <n>` before each batch; LOW BALANCE goes to the user and the top-up owner (credits ran out on 15 Dec during production).
    Token, database ids, € rates, fixed costs, thresholds and the top-up owner live in `~/.config/video-ads/notion.json`, never in this repo. Checked by: person; `cost_log.py total <project>`.

## Written but not yet proven

- "One clip per spoken sentence" is not what the scripts do; see item 7 for the real rule.
- The seven ad-edit graphic templates and the face-safe check have never run in production.
- No translation has been requested yet, so the localisation defaults are untested.


# Production checklist (run at the start of every ad, after ad-router picks the skills)

Set by Muhammad Ali on 3 Dec 2026. The brief overrules this list and any project context file.

## 1. Setup
- [ ] `cd ~/.claude/skills && git pull`, then read this file again. Every editor works from the latest rules (9 Dec 2026).
- [ ] New client folder: run `/context-saver context.md` once so the client facts are in memory and the Figma links are known.
- [ ] Read the brief first. Order of priority: brief > project context file > this checklist.
- [ ] Create or update the project context file for the content-production use case.
- [ ] Start a time log and record the start and end time of every step.
- [ ] Track AI time and human time separately. Human time (reviewing outputs, writing prompts) is reported by the operator, not estimated from gaps in the chat.

## 2. Voice and tools by format
- [ ] **Talking head / podcast:** use HeyGen and ElevenLabs for the voice and Higgsfield for video generation. HeyGen output is already lip-synced, so it needs no extra lip-sync step.
- [ ] **Voice-over / b-roll:** no lip-sync is needed.
- [ ] **Seedance clips:** keep the clip's own audio. Do not place a separate voice track over Seedance clips. That also means no lip-sync checker and no speech-model download for lip QA.
- [ ] Listen actively for pronunciation and wording errors (brand names, numbers, key words). Flag each one for a quick manual fix (about 1–2 minutes) instead of starting an AI regeneration loop.

## 3. Screens
- [ ] Build app and phone screens in Figma.
- [ ] Place the Figma screens directly in the frames from the start, instead of using a green screen and compositing later.
- [ ] Use the same Figma screens for screen-recording shots.

## 4. Production
- [ ] Storyboard cuts on phrase starts; every clip's voice is padded to exactly the clip length (see item 6 and 7 above).
- [ ] Generate the frames.
- [ ] Generate the clips.
- [ ] Edit: captions, labels, music.
- [ ] QA: compare the final transcript against the script, and review a sheet of frames.
- [ ] Deliver the final video.
- [ ] Check the credit balance before generating, and share a cost estimate if the balance is low.

## 5. Reporting (after each video)
- [ ] Video name and total hands-on time, end to end: generation, editing, QA and delivery.
- [ ] Time for every step, with no step missing.
- [ ] Revisions on their own line. Revisions are always counted.
- [ ] Credits used and remaining balance.

## Why these rules exist
- Placing a separate voice track over clips that were already lip-synced made the audio drift out of sync in most clips. That led to extra lip-sync rounds, revisions and a one-time speech-model download, which roughly doubled production time.
- **Baseline:** about 55 minutes of AI time per video with the old method.
- **Target:** about 30 minutes of AI time per video with this checklist.
- The baseline will be confirmed after the next 3 videos, with AI time, human time and revisions logged separately.
