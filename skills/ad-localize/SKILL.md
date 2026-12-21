---
name: ad-localize
description: Translate a finished ad into other languages (IT, ES, FR, DE, NL, PL, PT-BR, PT-PT...). Picks the method from the video - HeyGen Precision lip-sync for talking heads, ElevenLabs voiceover dubbing for b-roll and narration, text-only for song or trending-sound videos - then localises the on-screen parts (hook text, overlays, outro end card, captions) per language. Use when the user asks to translate, dub or localize a video or a batch, or to turn English UGC into Italian.
---

# Ad localize: same ad, other languages

## 1. Classify each video first (it decides the tool)
Transcribe it with `~/.claude/skills/video-ad/scripts/scribe.sh` and look at 3 frames:
- **Talking head with visible lip movement:** HeyGen Precision lip-sync, via the **heygen-lipsync** skill (`heygen_lipsync.sh <video> "<languages>" precision`).
- **Voiceover only** (B-roll, Pixar storytime VO): ElevenLabs Dubbing. Upload the AUDIO only, mux the dub onto the original video and raise it about 3.5 dB.
- **Two voices:** `SPEAKERS=2` for HeyGen; for dubbing, check speaker separation in the result.
- **Song / trending sound / no speech:** translate only the on-screen text. Never send it for dubbing; HeyGen would translate the lyrics.

## 2. Settings that matter
- **HeyGen:**
  - Mode `precision` (~$1.5/min, the user's choice), key `~/.config/heygen/api_key_2`.
  - Always pass the client's HeyGen brand glossary (project.json `glossary.heygen_glossary_id`) so brand and names stay right. None yet: ask the user.
  - Upload with the real container type (QuickTime files as `video/quicktime`).
  - Strip HeyGen's embedded subtitle track: `-map 0:v -map 0:a -c copy -sn`. The user sees it as unwanted captions.
- **ElevenLabs Dubbing** (key needs `dubbing_write`):
  - Language code `pt` only. `target_accent=european` still comes out Brazilian, so PT-PT goes through HeyGen.
  - Large parallel uploads return empty: upload audio only, one at a time.
- **Cost check:** HeyGen wallet before and after (`/v3/users/me`). Plan credits are often 0; avatar videos need plan credits. Log each language's spend with `cost_log.py log <project> --tool HeyGen|ElevenLabs --lang <xx> ...` (DEFAULTS rule 29), so it lands on that language's Notion row.

## 3. On-screen localization (after the voice)
Use the **ad-fix** skill's methods:
- hook/box text replaced in the target language, same style;
- outro swapped to the target-language end card (same cut, same length);
- old captions blurred if the user captions;
- the hook/overlay text translated even when the voice isn't (song videos).

## 4. QA and delivery
- **Check:** transcribe each output; confirm the language and that brand and names are right (project.json `glossary.terms`). If the brand is wrong, patch the word (ad-fix §1).
- **Name:** `<ORIGINAL_NAME>_<LANG>.mp4` with tags IT ES FR DE NL PL PT-BR PT-PT. Keep original names when the user re-uploads versions to Drive.
- **Report:** per language, the file, length, cost, and anything that failed (e.g. "Insufficient credit": the user tops up; don't retry in a loop).
- **Record:** if the project has a project.json, add the files to `deliverables`.

## Pipeline contract
Follows `~/.claude/skills/ad-router/PIPELINE.md` (stages, exact file names, gates, hand-off notes). `P=~/.claude/skills/ad-router/scripts/pipeline.py`.
- Starts from a delivered project: `py -3 $P status <project>`. Always translate project.json `clean_master` (never the captioned file); names and brand spelling from `glossary`; voices from `voice`/`voices`.
- Per language: captions through the `captions` skill on the translated clean file; list every output in `deliverables`.
