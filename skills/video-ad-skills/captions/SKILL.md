---
name: captions
description: Burn house-style word-by-word captions onto a finished ad (Inter Bold, max 3 words, current word in the highlight colour, lower third inside Meta's safe area, dark pill over light app screens). Use after video-ad/hook-variant/ad-fix delivers a clean master, or whenever the user says "add captions", "caption skill", "subtitles".
---

# Captions: finished clean video -> captioned copy

House rule: every dialogue/voiceover ad ships **captioned** as the main file, plus a `_NOCAPTIONS` copy.

## Run
```
py -3 ~/.claude/skills/captions/scripts/burn_captions.py <CLEAN>_NOCAPTIONS.mp4 --script 02_AUDIO/script.tsv --end <outro_start_s> --out <DELIVERY_NAME>.mp4
```
- Rename the clean master to `..._NOCAPTIONS.mp4` first; the captioned file takes the delivery name.
- `--end` = start of the outro (total length minus outro length) so the outro stays clean.
- `--script` fixes Whisper mis-hearings to the script's spelling; numbers stay as digits (e.g. 120, 91%).
- Free: local faster-whisper, no credits.

## Check (always)
- Read the printed phrase list against the script: wording, numbers, accents.
- Look at `<out>_CAPTIONS_CHECK.jpg` and one frame over each app-screen insert (pill must be on).
- Duration must equal the clean master.
- `py -3 ~/.claude/skills/ad-edit/scripts/safe_zone.py diff <NOCAPTIONS> <out> --end <outro_start>` must PASS (captions outside Meta's Reels/Feed clear bands). A `--y-at` range on a divider is fine; a FAIL means move `--y` up.

## Style knobs
`--size 66` (px at 1920 tall), `--y 0.60` (caption centre; default since 9 Dec 2026 so captions clear Meta's Reels CTA band, which starts at y 0.65; 0.70 was the old lower-third and is NOT Reels-safe), `--y-at 14.36-17.54=0.5` (per time range: on a top/bottom split screen put captions ON the divider line, never over a face), `--no-pill`. Phrases break at pauses > 0.45 s and after , : . ? ! …

## Pipeline contract
Follows `~/.claude/skills/ad-router/PIPELINE.md` (stages, exact file names, gates, hand-off notes). `P=~/.claude/skills/ad-router/scripts/pipeline.py`.
- **Stage:** captions. **Start:** `py -3 $P check <project> captions`, then `py -3 $P notes <project> --for captions` (ranges that need `--y-at`).
- **Reads:** project.json `clean_master`, `glossary`, `outro` (its length gives `--end`), `02_AUDIO/script.tsv`. **Writes:** the delivery file named in project.json `delivery_name`.

**Captions over the face:** if 0.60 would cover the mouth on a range, use `--y-at START-END=0.55` (or 0.50) for that range; never go below 0.62. Captions move inside the safe middle before anything else moves.
