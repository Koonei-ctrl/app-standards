# video-ad part: Steps 0-2: before anything, brief, folder layout

Part of the video-ad skill. Scripts are in `~/.claude/skills/video-ad/scripts/`.

## 0. Before anything
- **Time:** note the start time of every step; at its end log the minutes with `cost_log.py time <project> --step <step> --minutes <n>` (`--revision` for rework after feedback). DEFAULTS rule 29.
- **Balance:** `balance` before every batch, then `cost_log.py balance --tool Higgsfield --credits <n>`: on LOW BALANCE tell the user and the top-up owner before generating. The Higgsfield account is SHARED and was drained mid-job twice. Quote the cost first:
  - images ~2 credits each;
  - Seedance 480p 3 credits per second;
  - ElevenLabs is separate (characters).
- **Cost log:** after every paid call, add one line with `cost_log.py log` (DEFAULTS rule 29). project.json must have `code`, `lang` and `client` so the lines match the Notion row.
- **House styles:** check the team's saved house styles and reuse its master frame instead of casting again.

## 1. Read the brief, ask once
**No locked script in the brief?** Stop after the one-message questions and run `ad-script` (it asks the awareness stage and the angle, writes `02_AUDIO/script.tsv` and waits for approval); voice starts only from an approved script.

**Save the brief verbatim as `00_REF/brief.md` first.** Every later skill reads the intent from that file, not from the chat.
Read the script and the reference ad. Then ask **everything missing in ONE message**, with defaults:
- brand, and its glossary (exact brand spelling, names) for project.json `glossary`
- brief code and delivery file name
- outro in the script's language
- voice (default: your house voice, set in project.json)
- music (default: none for talking heads)
- captions (default: OFF, the editor captions)
- credit limit

**Length check:** estimate speech length at ~2.6 words/s. Briefs often say 45–55 s while the script runs 70–90 s; say so now and let the user choose to keep the script or speed it up.

**Fix obvious typos in the brief** (e.g. "lo so cosa che sembra") and tell the user. Names and brand spellings follow the client glossary in project.json (`glossary`).

## 2. Folder layout
```
<CLIENT>/<FORMAT>_<CODE>/
  project.json
  00_REF/   (outro, screen recording, face card, reference stills)
  01_FRAMES/   (MASTER.png, NN.png, frames_jobs.tsv, _SHEET.jpg)
  02_AUDIO/   (script.tsv, NN_slug.mp3, _takes/)
  03_CLIPS_SEEDANCE_480p/   (NN_slug.mp4, _rejected/, hookN/)
  TRANSCRIPTS/clips/   (Scribe JSON per clip)
  COST_LOG.csv  seedance_jobs.tsv  <NAME>_FINAL.mp4  <NAME>_EDIT_LIST.txt
```
**Shots:** one script line = one shot = one clip = one beauty action. Split long sentences only at a comma.
