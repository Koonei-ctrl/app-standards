---
name: video-ad
description: Make a paid video ad end to end, for any client, from a script plus a format reference - casting, identity-locked frames, ElevenLabs voice, Seedance lip-sync on Higgsfield, QA, assembly, delivery. Use for a NEW ad or a full new body. For a new hook on an existing ad use hook-variant; for fixing a delivered ad use ad-fix; for translations use ad-localize.
---

# Video ad: script + format reference -> finished 9:16 ad

Everything below was learned on real talking-head ad projects (Pixar GRWM, Pixar Storytime, AI-UGC Storytime). Each step has a check; never skip the checks to save time, they are cheaper than re-rolls.

**Tools:**
- Higgsfield MCP: `generate_image*`, `generate_video*`, `media_upload`/`media_confirm`, `jobs_wait`, `balance`, `transactions`.
- ElevenLabs API: key in `~/.config/elevenlabs/api_key`. Never print it; read it with `K=$(tr -d '[:space:]' < file)` and unset it after.
- ffmpeg, and the scripts in `~/.claude/skills/video-ad/scripts/`. On this Windows machine run Python as `py -3` (`python3` is only a Store alias).

**Models (DEFAULTS item 5, 16 Dec 2026):** lip-sync is HeyGen; b-roll is MAGI-2, Kling or Wan; Seedance (part 04) only when really needed and the user agreed. Where part 04 says Seedance, use those models unless that exception applies.

**Speed (measured 2026-11-27):** on the Pixar ad, lip-sync re-roll rounds were ~80% of 5.5 h; each round is a 10-15 min wait + checking. The fast path below cuts the rounds: voice 1 take/line, risky lines get 2 Seedance takes up front, prompts are built by script, and takes are checked and picked by script. Target: a talking-head ad in 45-60 min.

**Shared record:** every project folder has a `project.json` (template in `templates/`, fields in `templates/README_fields.md`). Fill it as you go. Hook variants, fixes and translations months later depend on it, especially `voice.id`, `master_frame` and `clean_master`.

## How this skill is organised
This file is the map. Each step's full instructions live in `parts/`. **Before doing a step, Read its part file** (only that one). Never work a step from this summary alone.

| Step | What happens | Check before moving on | Read |
|---|---|---|---|
| 0-2 | Time log, balance + quote, house style; read brief, ask everything missing in ONE message, length check; folder layout + project.json | User answered; cost quoted | `parts/01-brief-and-setup.md` |
| 3 | ElevenLabs connector voice, 1 take/line, `check_voice.py --pick`, redo only REDO lines | All lines OK in picks.tsv | `parts/02-voice.md` |
| 3b | **shot-planner** (director step): storyboard with a reason + cue words per shot, scene masters list, then the free **animatic** | `storyboard.py` has no FIX; user said go on `_build/animatic.mp4` | `shot-planner` skill |
| 4 | Frames AFTER the storyboard: one master per scene (`ensemble-master` / one approved frame), every shot a crop or re-angle of its master (`free-coverage`, `camera-angle`); rebuild the animatic with the real frames | Contact sheet clean; ONE approval message (animatic + voice + video quote) -> "go" | `parts/03-frames.md` |
| 5 | Clips per storyboard shot: `build_clips.py prep` (sync shots get their slice of the voice, acting shots no audio), upload, optional `direction.json` per shot, `batch`, `check_takes.py`, re-roll only failures (recipe A, no post-fix), notes for the edit | Sync shots within ~150 ms; every clip does what its row says | `parts/04-lipsync.md` |
| 6-8 | `qa_clips.py` + fix table; hand off to `ad-edit` (or legacy `assemble.py`); final QA; deliver + credit report | Final transcript matches script; loudness OK | `parts/05-qa-edit-deliver.md` |

Frames (4) wait for the storyboard (3b); only the cast lineup and empty locations can start while the voice renders.

**Order is fixed: brief saved -> voice -> storyboard -> frames -> animatic approved -> video -> edit.** Never generate frames from the brief directly (CO#-B#, 2026-11-30: 484 credits spent, the film read as random clips; see shot-planner). Save the brief text as `00_REF/brief.md` in step 1: every later skill reads the intent from it. Clip durations for step 5 come from `_build/storyboard_timed.tsv` (`clip_s`). Quote video at 3.6 credits/s (measured), not 3.

## Hard rules (from the user)
Quote before spending. Show frames before video. Eyes on the lens. Face identical: always edit from the master, never regenerate from text. 480p drafts are final. No readable phone screens, text, logos or extra people. Short replies; deliver files.

## Pipeline contract
Follows `~/.claude/skills/ad-router/PIPELINE.md` (stages, exact file names, gates, hand-off notes). `P=~/.claude/skills/ad-router/scripts/pipeline.py`.
- **Stages:** brief, voice, frames, clips, deliver (storyboard = `shot-planner`, masters = micro skills, edit = `ad-edit`, captions = `captions`).
- **Start / resume:** `py -3 $P status <project>` and do the NEXT stage it names. Before each step: `py -3 $P check <project> <stage>`.
- **Writes:** see the contract table. Step 1 saves the brief verbatim to `00_REF/brief.md`. script.tsv is always `slug<TAB>speaker<TAB>text`.
- **Notes to leave:** after clip QA, one note per clip with a usable-range or framing problem (`--for ad-edit --shot <id> "use 1.6-4.0 s: opens on her legs"`); voice quirks for captions (`--for captions`).
- **Gates:** `gate <project> brief|frames|clips|deliver "<what the user approved>"` right after each approval.
