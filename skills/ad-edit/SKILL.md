---
name: ad-edit
description: Expert editor for paid 9:16 video ads - turns approved clips, voice and product screens into a fast, premium edit. Plans the edit (EDL), builds a scroll-stopping first 3 seconds, copies the pace of a reference/winning ad, keeps every shot moving, frames faces safely, builds motion graphics that look like the real product UI from a template library (text hooks, counters, before/after, comments, notifications, charts, emoji bursts), adds transitions, sound design and captions, and QA-checks the result. Use after video-ad has produced voice + clips, for any re-edit ("edit looks poor", "doesn't match the app", "make it look like a real ad", "match this reference"), and for every b-roll/voiceover/motion-graphics format.
---

# Ad edit: assets -> premium 9:16 edit

video-ad (and hook-variant) make the ASSETS: voice, frames, clips. **This skill owns the EDIT.** Don't assemble ads with ad-hoc scripts inside video-ad.

Learned on CO#-B#-H# (2026-11-28), first cut judged "very poor": 5 of 8 b-roll shots were Ken Burns stills (slideshow), a split-screen crop cut the head off, graphics used an invented dark theme instead of the product's real UI, shots held 3-7 s with no transitions.

## How this skill is organised
This file is the map. **Before each step, Read its part file** (only that one); never work a step from this summary.

| Step | What happens | Check before moving on | Read |
|---|---|---|---|
| 1 | Reference ad given? Measure its rhythm with `rhythm_match.py` | rhythm.json + shot sheet looked at | `parts/06-reference-rhythm.md` |
| 1b | The storyboard is the edit plan: use `_build/storyboard_timed.tsv` (start, length, link) as the EDL; `time` links get their named transition; do not add, split or re-time shots here. No storyboard -> run **shot-planner** first | EDL = storyboard; frozen-tail check passes | `shot-planner` skill |
| 2 | Inputs, brand file (`sample_palette.py` if none), EDL from real voice timings, shots 0.8-2.2 s, every b-roll shot real video | User said go on the EDL table + sheet | `parts/01-inputs-and-edl.md` |
| 3 | Hook: first 3 s - moving + loud on frame 1, 3-4 cuts, `hook_text.html`, strongest visual first | Hook rows tagged in EDL | `parts/04-hook.md` |
| 4 | Framing: `face_safe.py` on every crop, split screens, caption bands; Meta safe areas (`safe_zone.py pos`) for every readable element | No FAIL from face_safe or safe_zone | `parts/02-framing.md` |
| 5 | Graphics: real product UI in HTML/CSS from the template catalog, rendered frame-exact | Looks like the app, nothing static > 1 s | `parts/03-graphics.md` |
| 5b | Face-shot effects (talking head / selfie / storytime): run the **effects-picker** skill - 2-4 effects on the right words, never over b-roll/UI/outro/text hook | Plan table approved, still frames checked | `effects-picker` skill |
| 6 | Transitions, SFX, music (outro only by default), `build_edit.py`, captions, `qa_edit.py` | qa_edit PASS + sheet looked at | `parts/05-sound-build-qa.md` |

## Hard rules
Edit plan before render. Hook moves and sounds from frame 1. Every b-roll shot moving. Faces fully in frame. Readable text inside the Meta safe middle (y 285–1248 px): `safe_zone.py diff` PASS on the captioned file. Graphics look like the product. No static stretch > 2 s. SFX on every transition and UI pop; music only in the outro unless the user asks for it under the voice (house rule, CO#-B# rework). Apple emoji only. Copy a reference's pace, never its content. Clean master + captioned copy. Never deliver without the QA sheet and a real-time watch of the final (metrics cannot tell if a shot belongs); then run `ad-router/scripts/chain_test.py` on the project.

## Pipeline contract
Follows `~/.claude/skills/ad-router/PIPELINE.md` (stages, exact file names, gates, hand-off notes). `P=~/.claude/skills/ad-router/scripts/pipeline.py`.
- **Stage:** edit. **Start:** `py -3 $P check <project> edit`, then `py -3 $P notes <project> --for ad-edit` and act on every note (usable ranges, framing, transitions).
- **Reads:** `_build/storyboard_timed.tsv`, `_build/voice_starts.tsv`, clips, `00_REF/screens`, notes. **Writes:** `_build/edl.tsv` + `_build/_vo.wav` via `py -3 scripts/edl_from_storyboard.py <project>` (never a one-off script), `_build/sfx.tsv`, `<name>_NOCAPTIONS.mp4`, `clean_master` in project.json.
- A shot that needs another length or order is a storyboard change: fix `_build/storyboard.tsv`, re-run `storyboard.py`, rebuild the EDL.
- **Notes to leave:** `--for captions` time ranges where the caption must move (UI inserts, low faces). **Gate:** `gate <project> edit "qa_edit PASS, watched in real time"`.
