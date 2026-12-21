---
name: hook-variant
description: Make a new hook (H2, H3...) for an ad that already exists - only the opening changes, the body stays identical. Use when a brief says "Test variable: HOOK", "only the opening changes", "replaces SCENE 1 of H1", or names a new H-number of an existing CO#-B# code.
---

# Hook variant: new opening, same body

A hook test only works if everything after the hook is byte-identical to H1. So: new voice lines + new clips for the hook only, assembled from the H1 project. H1 itself is never re-rendered or changed.

Uses the tools and scripts of the **video-ad** skill (`~/.claude/skills/video-ad/scripts/`).

## 1. Find H1 and its record
- **Local project:** look in `<CLIENT>/<FORMAT>_<CODE>/project.json`. If it exists, it has the voice id, master frame, clip folder and edit settings.
- **H1 not made here (only a finished mp4):**
  - **Captions:** check whether they're burned in (extract 3 frames). If they are, ask for the caption-free master. Fallback the user accepted: soft-blur the caption band in the body (see ad-fix).
  - **Voice:** find it. Make the same short line in 3–5 candidate voices (account list: `GET /v2/voices`), run `video-ad/scripts/voice_match.py <H1.mp4> <candidates>`, send the samples and let the user pick. H1 and the body must sound like one person.
  - **Record:** create a project.json for H1 from what you learn, so H4 next month is quick.
- **Brief vs H1 differences:** compare the brief's "From here on: continue with H1 from ..." quote against H1's actual words. If they differ (B4-H2 quoted Scene 2 differently from H1), keep H1, tell the user, and offer to re-voice that one line.

## 2. Name and track
- **Log under the variant's own code**, e.g. `<ANGLE>/ <CODE>-H2`, for both credits and minutes (`--code`). Never under H1.
- **Name:** take the file name from the brief. Skipped numbers are deliberate. H2 was skipped once because the Meta ad name of H1 was already "…H2_ITA", so a new H2 would land on the wrong row. Never "fix" a skipped number.
- **Record:** add to project.json `hooks`: `"h3": {"dir": "hook3", "replaces": [1, 2], "name": "..._H3", "code": "..."}`. `replaces` lists the H1 line numbers the new hook replaces (Scene 1 can be 1 or 2 lines).

## 3. Voice
- Make `02_AUDIO_H<n>/script.tsv` with lines `H01_slug`, `H02_slug`... using the SAME voice id as H1.
- Generate the hook lines with the ElevenLabs connector (`creative_generate_speech`, same `voice.id` from project.json, see video-ad section 3) and pick OK takes only.

## 4. Frames: reuse first
- **Reuse:** if an existing H1 shot frame already shows the hook's action (e.g. "applies stick to cheeks" = H1 frame 02), reuse it for free.
- **New action** (pointing the stick at the camera, putting the phone face down): make ONE edit of the H1 MASTER with the "same woman, same room, EXACTLY the same camera position... change only her hands and expression" prompt.
- **Show the user** the hook frames plus the clip quote for the chosen model (one clip per hook line) and wait for "go".
- **Cost log:** log each paid call into the parent project's `COST_LOG.csv` under the variant's own code: `cost_log.py log <parent> --code "<A#/ CO#-B#-H2>" ...` (DEFAULTS rule 29).

## 5. Clips, QA, assemble
- **Clips:** model per DEFAULTS item 5 (lip-sync HeyGen, b-roll MAGI-2/Kling/Wan, Seedance only when really needed); otherwise as in video-ad section 5. Clips go in `03_CLIPS_SEEDANCE_480p/hook<n>/H0N_slug.mp4`.
- **QA:** `video-ad/scripts/qa_clips.py <project> hook<n> 02_AUDIO_H<n>/script.tsv`, then apply the fix table from video-ad section 6. Typical issues: an added "E" at the start becomes `edit.first_word`; a bezel border gets `crop_bezel.py`.
- **Assemble:** `video-ad/scripts/assemble.py <project> --hook h<n>` gives `<hooks.hN.name>_FINAL.mp4`. Then check:
  - transcribe the first 20 s; the hook should run straight into H1's next line;
  - frame strip of the hook;
  - the hook should be within ~1.5 dB of the body (a 2.5 dB jump was audible on Storytime H4);
  - H1's final file is unchanged (date/size).

## 6. Different editing tools (not the clip-per-line engine)
For older ads cut in other scripts (e.g. `STORYTIME_C01-B1-H1/BUILD_STORYTIME_V*.py`), copy the last build script to the next version number. Change only the intro clip and its in/out points (from the hook's Scribe word times: start mid-action so the first word lands within ~0.7 s) and the output name. Diff it against the previous version to prove nothing else changed.

## 7. Report
Report:
- what the hook says and does;
- what was reused;
- any brief/H1 mismatch;
- credits (one frame + N clips);
- the code its cost and time are logged under.

## Pipeline contract
Follows `~/.claude/skills/ad-router/PIPELINE.md` (stages, exact file names, gates, hand-off notes). `P=~/.claude/skills/ad-router/scripts/pipeline.py`.
- Starts from a delivered project: `py -3 $P status <project>` (stage deliver done), then project.json for `voice`, `clean_master`, and the storyboard for where the body starts.
- A hook is new storyboard rows for the opening only: copy `_build/storyboard.tsv` to `_build/storyboard_H<n>.tsv`, replace the hook rows, keep every body row unchanged, run `storyboard.py --board` on it and pass the same animatic gate before any frame or clip.
- **Writes:** frames/clips under the new shot ids, `hooks.H<n>` in project.json, its own deliverables.
