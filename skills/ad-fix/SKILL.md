---
name: ad-fix
description: Fix a delivered or client-flagged ad without remaking it - a mispronounced word or brand name, a swapped word, burned-in captions to remove or move, a hook/overlay text to replace, an outro to swap to another language. Use when the user or the client points at a problem in an existing video ("she says card instead of cards", "fix pronunciation", "remove these captions", "change the outro to Italian").
---

# Ad fix: patch only what's wrong

**Rule:** change the smallest thing possible, keep the original in `_rejected/`, and never re-render a lip-synced clip or the whole ad for a one-word problem. The user can hear the difference between a whole re-voiced line and the original, so splice single words.

## 1. One word sounds wrong (stress, brand, name)
1. Find the word's time: `~/.claude/skills/video-ad/scripts/scribe.sh <clip_or_final> <dir>`. Use the midpoints of the gaps around the word as the slot.
2. Make 2–3 TTS takes of the word in a short carrier sentence, with the SAME voice id (project.json `voice`).
   - Italian stress: write the accent with the right vowel quality. "impazzéndo" (closed é) fixed it; "impazzèndo" did not.
   - Brands and names: follow the client glossary in project.json (`glossary`): exact brand spelling, plurals, names.
3. Pick the take with the user. You can't hear audio, so send 2–3 labelled takes.
4. Run `scripts/patch_word.py <clip.mp4> <slot_a> <slot_b> <take.mp3> <take_a> <take_b>`. It time-stretches the word into the slot (x0.5–2.0), level-matches it and crossfades for 12 ms. The video is untouched.
5. **Problem only on an ending** (a missing plural "s"): splice just the missing sound ("-ds") from a real source of the same speaker. If the slot is tight, shift the word slightly earlier into the preceding pause. Fixing the whole word sounded like a different voice to the user.
6. Re-transcribe and send the result with the timestamps changed.

## 2. One word swapped in a lip-synced clip (Seedance changed its own audio)
`~/.claude/skills/video-ad/scripts/master_swap.py <clip> <master.mp3> <clip.json> <master.json>`. It refuses above 0.15 s drift; then keep the clip's own audio or re-roll that one clip.

## 3. Burned-in caption text
- **Remove** captions outside the band the user keeps:
  - Process by exact frame ranges (trim + concat). Overlay `enable=` by time was off by one frame.
  - Use a soft-masked gblur box per range, e.g. `((start_f,end_f),(x1,y1,x2,y2))`.
  - Check edges for leftovers (widen the mask) and thin line artefacts.
  - Two-pass rendering: single-pass graphs with looped images plus concat leaked source frames.
- **Replace text** (hook boxes, top labels) in the target language:
  - Blur the old text with a soft mask.
  - Draw the new text with PIL in the same style (Inter / JetBrains Mono weights, same box).
  - Apple emoji: Linux has no Apple font, so cut the emoji out of the source frame and paste it.
- **Fix caption letters** (a missing letter on screen, e.g. a plural "s"): inpaint the background, alpha-matte the word, shift it, and add the glyph in the same font (Inter Bold).

## 4. Outro swap
- **Find the cut:** detect the outro start with `select='gt(scene,0.3)'`.
- **Swap:** hard-cut there and append the target-language outro (the client's end card in that language: project.json `outro`, or the files the user gives you).
- **Length:** trim the new outro to the original end-screen length so the total stays the same.
- **Name:** keep the EXACT original file name so the user can upload it as a new Drive version.

## 5. Report
Report:
- what changed (timestamps);
- what stayed;
- where the original is kept;
- any cost, logged with `cost_log.py log <project> --attempt regen ...` (DEFAULTS rule 29); if the row is already Approved and synced, tell the user the Notion amount is now short.

## Pipeline contract
Follows `~/.claude/skills/ad-router/PIPELINE.md` (stages, exact file names, gates, hand-off notes). `P=~/.claude/skills/ad-router/scripts/pipeline.py`.
- Starts from a delivered project: `py -3 $P status <project>`. Find the shot ids the comment touches by time in `_build/storyboard_timed.tsv`; change only those rows/clips/lines.
- Leave a note for what was changed (`--from ad-fix --for ad-edit --shot <id> "..."`), then re-run from stage edit (EDL -> captions) and update `deliverables`.
