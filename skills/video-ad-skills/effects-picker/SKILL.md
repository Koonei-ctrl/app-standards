---
name: effects-picker
description: Choose which video effects (from the 51 in the effects skill - spotlight, backdrop-word, liquid-glass-graph, huge-strike, todo, swipe, messages, lean-in...) fit an ad brief and script, and exactly where each goes - on which word, for how long, only on shots with a face, never over b-roll, UI or the outro, spaced so the ad doesn't feel cluttered. Writes the effects plan, checks still frames, then renders with the effects skill. Use when a brief or the user asks for effects, "make it more dynamic", "add some effects", "what effects fit this ad", or during ad-edit on talking-head / selfie / storytime formats.
---

# Effects picker: brief + script -> which effects, where

The `effects` skill knows HOW to draw 51 effects. This skill decides WHICH ones and WHERE, from the brief. Effects serve the message: each one must make the line it sits on land harder. If an effect doesn't, leave it out. A clean ad beats a busy one.

**Files:** `catalog.md` (effects grouped by ad purpose, brand fit, durations, angle defaults for any brand); `scripts/place_effects.py` (finds candidate moments, places picks on words, enforces spacing). Renderer: `~/.claude/skills/effects/scripts/fx.py` (run its setup once: `bash scripts/setup.sh` in the effects folder; on Windows the Python is `.venv\Scripts\python.exe`).

## 1. Read the brief
Note: the format (talking head, selfie/LO-FI, storytime, podcast clip, b-roll voiceover), the angle and the test variable, the brand look, and anything the brief says about effects, text or style. Then:
- **Which shots have a face?** Effects only work there. b-roll voiceover formats get effects only on the talking/selfie moments, if there are any.
- **Busy ranges:** take the ad-edit EDL (b-roll, full-screen UI graphics, screen recording, outro, text-hook overlay). Effects may not touch them.
- **Brand fit:** from `catalog.md`. SOCIAL effects only for social-native formats; SET TEXT effects always get our own text; NO effects never.

## 2. Find the moments
Get word times: the project's Scribe/Whisper JSON, or `effects/scripts/words.py <video>`. Then:
`py -3 scripts/place_effects.py suggest words.json`
It lists candidate words (numbers, before/after, lists, timers, myths, secrets, the topic word, CTA, questions) with context. Pick moments with the script's meaning in mind, not just keywords.

## 3. Pick: how many, which ones
- **Count:** 2-4 effects in a 30 s ad (the script caps it at 4 per 30 s). One in the hook (0-3 s), one or two on proof/turning points, an optional lean-in on the CTA word.
- **Choose from the angle table** at the bottom of `catalog.md`, then check the purpose groups for a better fit. Prefer variety: never the same effect twice in one ad, except `lean-in`.
- **Hook:** if ad-edit already puts a text hook (`hook_text.html`) on the first shot, use a picture effect there (`locked-on`, `spotlight`, `lean-in`), not another word effect.
- **Numbers must be real:** graphs and counters only show numbers from the script or the brief. Never invent stats or results.
- **Hook variants:** keep the body's effects identical across H1/H2/H3; only the hook block changes.

Write `_build/effects_picks.json`, one entry per effect, with `word` (the trigger word or phrase in the voice), optional `nth`/`dur`/`lead`, `why` (one line), and the effect options (`text`, `to`, `from`, `ticks_words`, `color` from the brand file...).

## 4. Place (timing + spacing)
`py -3 scripts/place_effects.py place words.json _build/effects_picks.json _build/effects.json --total <s> --busy "<a>-<b>:broll,<a>-<b>:outro"`
- Each effect starts 0.1 s before its word (`lead`), 0.8-6 s long.
- Overlays keep 2 s of clean picture between them; a camera effect (lean-in, locked-on, spotlight, slow-push) may sit under one overlay.
- Any `FIX:` line means a pick was dropped: move it to another word, shorten it, or remove it. Run again until there are no FIX lines.

## 5. Show the plan, then check frames
Show a short table (time, word, effect, why) and get a go. Then render check stills in the middle of each effect:
`<effects>/.venv/Scripts/python.exe <effects>/scripts/fx.py --plan _build/effects.json <video> _build/fx_check.png --still t1,t2,...`
Look at every PNG: face fully visible, text readable and spelled right, nothing cut off at the edges, clear of the caption band, colours fit the brand. Fix the options and check again.

## 6. Render and hand back
`... fx.py --plan _build/effects.json <video> <name>_fx.mp4` (keeps the audio). Render on the **clean talking-head track before captions and the outro**, then ad-edit continues: SFX on each effect (whoosh/impact/pop, the effects skill adds none), captions, outro, `qa_edit.py`.

## Learned on PIXAR-STORYTIME CO#-B#-H# (first test, 2026-11-29)
- **Setup on Windows:** mediapipe needs Python 3.12, not 3.14: `py -3.12 -m venv .venv` then `.venv\Scripts\python.exe -m pip install -r requirements.txt faster-whisper` (the effects `setup.sh` assumes `.venv/bin`).
- **words.py crashes on Windows** (`av.open ... metadata_errors`). Decode with ffmpeg to 16 kHz mono PCM and call faster-whisper on the numpy array (`language='it'`, model `small`). Whisper drops muttered lines; find them from the audio energy and place with `"at"`.
- **Head high in frame -> no above-head effects** (`select-resize`, `backdrop-word`, `the-bill`): the item hides behind the hair. Use an under-the-chin card (`liquid-glass-graph`) instead. Above-head effects work when the head sits in the middle (a speaker framed mid-height).
- **Italian labels:** `todo` and `checklist` take `"of": "di"` (local patch in effects/fx.py) -> "3 di 3". Uppercase accented letters in titles (À) render with a flat accent; avoid them in titles (write the title without the accented word, or in lowercase).
- **Under-chin cards sit in the caption band:** when captions are added later, move them up for that window (`captions --y-at`), or keep that line without captions.
- Result: 6 effects in 71.6 s (spotlight hook, score graph, word strike, checklist, number backdrop, CTA lean-in), all checked on stills, one fix round.

## Any brand
This skill is brand-neutral. The client comes from `project.json` (`client`, `glossary`); words on screen come from that ad's script; colours passed to an effect (`color=`) come from the client's brand file `ad-edit/assets/brands/<client>.css` (make one with `ad-edit/scripts/sample_palette.py` if it doesn't exist). Topic words for `suggest` come from the brief: `place_effects.py suggest words.json --topic "word1,word2"`. Project-specific effect scripts (e.g. a client's own fx file) are not part of this skill.

## Hard rules
Effects only on face shots. Never over b-roll, UI, the outro or the text hook. 2-4 per 30 s, no repeats. Our text, never "Claude"/"EFFECTS"; no "Edited by Claude" badge. Real numbers only. Plan table + still check before rendering. The face is never covered.

## Pipeline contract
Follows `~/.claude/skills/ad-router/PIPELINE.md` (stages, exact file names, gates, hand-off notes). `P=~/.claude/skills/ad-router/scripts/pipeline.py`.
- Runs inside stage **edit** (after `check <project> edit`), on the clean track before captions.
- **Reads:** `_build/storyboard_timed.tsv`: face shots are rows whose size is not `INS`; busy ranges for `--busy` come from the `INS` rows, `still` rows and the outro, not from guesses. Effects go only where a row's `why` is served by one.
- **Writes:** `_build/effects_picks.json`, `_build/effects.json`. **Note to leave:** `--for captions` each effect window that sits in the caption band.
