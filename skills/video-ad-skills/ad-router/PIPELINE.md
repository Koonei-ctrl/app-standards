# The ad pipeline contract (every ad skill follows this)

One project folder, one order, one plan. Skills talk to each other through **three shared things**, never through chat memory:
1. **`project.json`**: facts and approvals (`voice`/`voices`, `glossary`, `outro`, `clean_master`, `deliverables`, `gates`).
2. **`_build/storyboard.tsv` (+ `storyboard_timed.tsv`)**: the plan. Shot ids in it are the file names everywhere.
3. **`_build/notes.tsv`**: hand-off notes from one skill to a later one ("10c: head leaves frame after 2.7 s").

`S=~/.claude/skills/ad-router/scripts/pipeline.py`
- **Before starting a stage:** `py -3 $S check <project> <stage>`. If it says NOT READY, do the missing stage first; never work around it. It also prints the notes left for you.
- **Anything the next skill must know:** `py -3 $S note <project> --from <skill> --for <skill> --shot <id> "<text>"`. Close a note you acted on: `notes <project> --done N`.
- **When the stage's check passes / the user approves:** `py -3 $S gate <project> <stage> "<what was approved>"`.
- **Lost? New session?** `py -3 $S status <project>` prints every stage and the NEXT step.

| # | Stage | Owner skill | Reads | Writes (exact names) | Gate (who / what) |
|---|---|---|---|---|---|
| 1 | brief | video-ad part 01 | the user's brief | `00_REF/brief.md` (the brief, verbatim), `project.json`, `COST_LOG.csv`, `00_REF/` outro, logo, `screens/` | user answered the one-message questions |
| 1b | style (only with a reference video) | style-reference | the reference video, context.md / brand | `00_REF/ref_<name>.mp4`, `00_REF/style_study/` (sheets, cuts, colours), `00_REF/style-card.md`, `style_reference` in `project.json`, notes for shot-planner and ad-edit | none (free); the card is approved through the animatic and the EDL |
| 1c | script (only when the brief has no locked wording) | ad-script | brief, context.md / client memory, `00_REF/screens/`, `00_REF/style-card.md` | `_build/script_draft.md`, `_build/hooks.md`, `02_AUDIO/script.tsv`, `script_tts.tsv`, `script` (stage, angle, hooks) in `project.json` | **user approves the script** |
| 2 | voice | video-ad part 02 | brief, glossary | `02_AUDIO/script.tsv` (`slug<TAB>speaker<TAB>text`), `02_AUDIO/_takes/<slug>_tN.mp3`, `02_AUDIO/<slug>.mp3`, `picks.tsv` | `check_voice.py`: every line OK |
| 3 | storyboard | shot-planner | brief, script, voice files, `00_REF/style-card.md` if present | `_build/storyboard.tsv`, `storyboard_timed.tsv`, `voice_starts.tsv`, `animatic.mp4` | **user approves the animatic** |
| 4 | masters | cast-lineup, location-plate, ensemble-master | storyboard `loc` list, brief | `01_FRAMES/CAST_LINEUP.png`, `LOC_<loc>.png`, `MASTER_<loc>.png`, rows in `01_FRAMES/frames_jobs.tsv` | none (shown with stage 5) |
| 5 | frames | video-ad part 03, free-coverage, camera-angle | storyboard rows (`shows`, size, angle), `MASTER_<loc>.png` | `01_FRAMES/<shot>.png` for every shot, `frames_jobs.tsv`, animatic rebuilt with frames | **user approves animatic + video quote** |
| 6 | clips | video-ad part 04 (`build_clips.py`, `check_takes.py`) | `storyboard_timed.tsv` (`clip_s`, `shows`, `why`, move, link, `sync`/`voff`/`vlen`/`says`), frames, notes for video-ad | `02_AUDIO/_sync/<shot>.mp3` (sync shots), `03_CLIPS/<shot>.mp4` (old projects: `_seedance`, `03_CLIPS_SEEDANCE_480p`), `_plan_<round>.tsv`, `_heygen_<round>.tsv`, `_batch_<round>_names.tsv`, notes for ad-edit per clip | every clip looked at; sync shots within 150 ms |
| 7 | edit | ad-edit (+ effects-picker) | `storyboard_timed.tsv`, `voice_starts.tsv`, clips, notes, `00_REF/style-card.md` + `_build/ref_rhythm.json` if present | `_build/edl.tsv`, `_build/_vo.wav`, `_build/sfx.tsv`, `<name>_NOCAPTIONS.mp4`, `clean_master` in project.json | `qa_edit.py` PASS **and** watched in real time |
| 8 | captions | captions | clean master, `script.tsv`, glossary | `<delivery_name>.mp4` | phrase list read against the script; `ad-edit/scripts/safe_zone.py diff` PASS (Meta safe areas) |
| 9 | deliver | video-ad part 05 | everything | `deliverables` in project.json, credit report, `_build/chain_test.txt` | files sent |

**After delivery** (hook-variant, ad-fix, ad-localize): start from `pipeline.py status`, read `project.json` (voice id, clean master, glossary) and the storyboard (which shots a change touches). A new hook = new storyboard rows for the hook only, same gates. A fix = change only the rows/clips named, then re-run stage 7 on.

**Rules that keep the stages aligned**
- A shot id is created once, in the storyboard. Frame, clip, EDL row and notes use the same id. No file without a storyboard row; no storyboard row without a `why`.
- No stage edits an earlier stage's file. If the edit needs a different shot length, change the storyboard and re-run `storyboard.py`; the edit never re-times on its own.
- Costs are quoted from `storyboard.py` and logged with `cost_log.py log` to `COST_LOG.csv` at every paid call (DEFAULTS rule 29).
- `chain_test.py <project>` audits a finished ad against this contract for free.
