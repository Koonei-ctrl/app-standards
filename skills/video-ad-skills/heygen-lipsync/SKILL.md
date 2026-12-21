---
name: heygen-lipsync
description: Send a video to HeyGen for a lip-synced translation and get the translated video back. Use when the user shares a video and asks for HeyGen lip-sync / translation / dubbing into one or more languages (e.g. "use heygen lipsync", "translate this to Italian", "do the 7 languages"), and nothing else (no caption, hook or outro edits).
---

# HeyGen lip-sync translation

The only job here: upload the video, request the translation, wait, and hand back the file. Do not edit
captions, hooks or outros unless the user asks for that separately.

## Run

```bash
~/.claude/skills/heygen-lipsync/heygen_lipsync.sh "<video path>" "<languages>" [precision|speed|audio]
```

- **Languages:** comma-separated HeyGen names. Default `Italian`. The usual full set:
  `Spanish,Polish,French,German,Dutch,Portuguese (Brazil),Portuguese (Portugal)`.
- **Mode:** `precision` is the default and what the user wants (best lip-sync, ~$1.5/min).
  - `speed` is ~$0.8/min.
  - `audio` translates the voice only, with no lip-sync; use it for voiceover-only videos.
- **Optional env vars:**
  - `SPEAKERS=2` when two voices are on screen and in voiceover.
  - `OUT_DIR=...` to save elsewhere; by default files go next to the input.
  - `GLOSSARY_ID=none` to skip the brand glossary.
- **Long jobs:** precision takes a few minutes per language. Run it in the background and wait for the
  completion notification.

## What the script does

1. **Upload** with the key from `~/.config/heygen/api_key_2` (one line, the key only; set `HEYGEN_KEY_FILE` to use another path). Keys are never stored in the skills repo; a `.env` next to the script is git-ignored and only for a local override. Never print the key. Some ".mp4" files are
   QuickTime; the script picks the right content type.
2. **Submit** with the Fated Cards brand glossary (`b22b11ff26ed490badfcb9966758b58d`). It forces
   "Fate Card / Fated Card / Faded Card(s)" to "Fated Cards" and "Deborah" to "Debora". Several creators
   say "Fate Card" in English, and without the glossary HeyGen copies it.
3. **Wait** for each language.
4. **Download** each language as `<name>_<TAG>.mp4` (IT, ES, FR, DE, NL, PL, PT-BR, PT-PT). HeyGen's
   embedded subtitle track is removed with `-sn`: players show it automatically, and the user sees it
   as unwanted captions.
5. **Print the wallet** balance before and after, so the cost is known.

## After it finishes

Report to the user: file path(s), length, the cost (wallet before minus after) and anything that failed.
- **Quick check (optional):** transcribe the result with ElevenLabs Scribe to confirm the language and
  that "Fated Cards" is said correctly.
- **Out of credit:** if a language fails with "Insufficient credit", say so. The user tops up the HeyGen
  API wallet; don't retry in a loop.
- **No lip-sync in the source:** if the video has no real speech (music, a trending sound, or only text),
  tell the user instead of sending it. Nothing is gained, and HeyGen would translate song lyrics.
