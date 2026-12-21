# video-ad part: Step 5: Seedance lip-sync clips + directed prompts

> **Since 16 Dec 2026 (DEFAULTS item 5):** lip-sync goes to HeyGen and b-roll to MAGI-2, Kling or Wan. Use this part only when Seedance is really needed and the user agreed; the audio-length and prompt lessons below still apply to any model.
> **Scripts:** `build_clips.py prep|batch <project> [--broll-model happy_wan|kling|magi_2] [--resolution 480p|720p|1080p]` quotes per model and prints Higgsfield requests for b-roll; lip-sync shots go to `<clips>/_heygen_<round>.tsv` (frame, padded audio, length) for `create_video_from_avatar`, saved as `<shot>_t<k>.mp4`, then `check_takes.py` as before. Seedance needs `--allow-seedance`. Models, prices and folder names: `scripts/models.py`. New projects use `03_CLIPS/` and `02_AUDIO/_sync/`; old projects keep their Seedance folders.

Part of the video-ad skill. Scripts are in `~/.claude/skills/video-ad/scripts/`.

## 5. Lip-sync clips (Seedance 2.5, one per line)
**Fast path: one request per STORYBOARD shot** (`build_clips.py`; lip-sync and silent acting shots in the same batch). The rules further down explain why.
0. `py -3 ~/.claude/skills/ad-router/scripts/pipeline.py check <project> clips` (storyboard and frames approved).
1. In the storyboard, the column `sync` names the speaker on every shot that shows a person SAYING its words. Voiceover and reaction shots leave it empty. `storyboard.py` then gives each sync shot its slice of the voice (`voff`, `vlen`, `says`) and a clip length that fits it.
2. `py -3 scripts/build_clips.py prep <project>`: sync shots get their words cut from the picked voice, 0.6 s lead on short lines, padded to exactly the clip length -> `02_AUDIO/_seedance/<shot>.mp3`; 2 takes up front when short (< 2.5 s) or with an inner pause >= 0.8 s. Acting shots: no audio, 1 take. It prints the credit quote (3.6/s) and what to upload.
3. Upload: padded audio -> `02_AUDIO/_seedance/audio_media_ids.tsv`; crop frames (no job id) -> `01_FRAMES/frame_media_ids.tsv` (`<shot><TAB>media_id`).
4. Optional but worth it on the key shots: `02_AUDIO/direction.json` keyed by **shot id** (see "Directed prompts"). Without it the prompt is built from the storyboard row: `shows`, `why`, size/angle, move, and for `match` shots where the previous shot left the action.
5. `py -3 scripts/build_clips.py batch <project>`: prints `generate_video_batch` requests in chunks of 8 (the concurrency limit). Read one prompt before sending; send the next chunk as slots free up.
6. `jobs_wait`, write `index<TAB>result_url` to a jobs file, `py -3 scripts/check_takes.py fetch <project> r1 <jobs.tsv>` (saves `<shot>.mp4` or `<shot>_tK.mp4`).
7. `py -3 scripts/check_takes.py check <project>`: measures every sync shot against its padded reference (local Whisper, free), copies the best passing take to `<shot>.mp4`, prints the shots to re-roll. Look at a frame strip of EVERY clip, acting ones too: does it do what `shows` says, does a `match` shot start where the last one ended?
8. Re-roll only failures: `prep --round r2 --shots ... --takes 2` -> upload -> `batch --round r2` -> fetch -> check.
9. Leave a note for the edit on any clip with a limited usable range: `pipeline.py note <project> --from video-ad --for ad-edit --shot <id> "in=1.6 opens on her legs"`. Then `pipeline.py gate <project> clips "<what was checked>"`.
Old projects without a storyboard still use `build_seedance.py` (per script line).
Tested as a dry run on CO#-B# (2026-11-30): 26 requests from the storyboard; the two existing lip-sync clips re-measured -10 ms and -80 ms against the per-shot references.

### Several cameras on one talking scene (14 Dec 2026)
When `scenes.tsv` lists cameras B and C and the storyboard rows carry `cam`, the talking clips come per camera. Two ways,
try them in this order; the second is the one that always works.
1. **Re-film one clip (untested, first candidate when a real talking clip exists).** Make the camera-A clip of the whole line
   as usual. Then `videoshop_camera_move` with `mode: "angles"`, the A clip as the one `video_references` media, `render:
   "edit"` (keeps closest to the clip, priced as an edit: read the price first), and `angle` as the camera of B from
   scenes.tsv as an object `{azimuth: 45, elevation: 0, shot: "ms"}` or as text. Same words, same timing by construction, so
   a cut from A to B lands anywhere. Check the B clip like a take: same face, lips moving on the words, the room where the
   orbit puts it. If the face drifts or the mouth stalls, fall back to 2.
2. **One clip per camera from its own frame.** Each `cam` row is its own sync shot: `build_clips.py prep` already cuts the
   row's words from the voice and pads them to the clip length; the start frame is the crop of `MASTER_<loc>_B.png` for that
   row. Costs a full clip per row like any sync shot. The mouths of A and B will not match frame for frame, so every cut
   between cameras lands on a phrase start (the checker already puts cues there) and never inside a word.
Either way, the edit (`ad-edit`) treats a camera change as a hard cut with no transition, and `qa_edit.py` must still see a
size or angle change at every cut (rules.md 1): B at the same size as A is the point, since the angle changes.

### Directed prompts (always, every line)
Learned on CO#-B#-H# scene 1 (2026-11-27): the old prompt was ~80% lip-sync rules + one generic action. The clip synced (median -110 ms) but the user judged it "not that great": the speaker barely moved for 6 s, never looked at the doorway, the chuckle had no body motion, the listener froze, no steam, dead camera. Seedance animates what you direct; give it acting, not just rules.

`02_AUDIO/direction.json`, one entry per **storyboard shot id** (per script line only in old projects); `build_clips.py batch` turns it into the prompt and puts the **real phrase times from the voice file** on each beat, so the acting lands on the words:
```json
{"01_hook": {
  "shot": "vertical medium two-shot in the sunny kitchen, the speaker at the stove left, the listener right, a doorway behind right",
  "camera": "locked off with a very slow, subtle push-in",
  "beats": ["<phrase 1 acting>", "<phrase 2 acting>", "<[chuckles] acting>", "<silence at the end>"],
  "listener": "the listener keeps her mouth closed; eyes light up at the name, small delighted nod on the punch word...",
  "environment": "steam curls from the sauce, sunbeams with floating dust, basil leaves stir",
  "style": "(optional, default = Pixar-quality expressive squash-and-stretch acting)",
  "avoid": "(optional)"}}
```
How to write the beats:
- **One beat per spoken phrase** (split at . ? ! …), plus one per sound tag ([chuckles], [sighs]) and one for the silent tail. The script prints them with times, e.g. `0.0-0.9 s "<first phrase>": ...`. Phrase level only, never per word (per-word timestamps made Seedance invent words).
- Each beat = **body + face + eyes**, concrete and visible: "eyes dart to the doorway", "freezes the spoon mid-stir", "shoulders bounce with a stifled giggle". Not "speaks naturally", "looks happy".
- **Escalate** across the line: setup -> lean in -> peak expression on the punch word -> reaction/button at the end. The last beat (silence) is a held reaction, not stillness.
- **Use the props in the frame** (spoon, cup, phone, glasses, napkin) and the subtext of the line (gossip = checking nobody listens; teasing = pointing the fork; pride = chin up).
- **Listener always has a reaction** tied to words in the line, mouth closed. Name who speaks; every other character's mouth stays closed.
- **Environment**: 1-3 small motions that already exist in the frame (steam, curtains, sunbeam dust, other diners in the background). Nothing new that could appear from nowhere.
- **Camera**: locked or a very slow push-in for dialogue (sync stays safe). Bigger moves only on silent beats.
- Keep the whole prompt under ~2,000 characters (scene 1 came to ~1,800); trim adjectives before cutting beats.
- Sound tags with no pause before them (`<word> [chuckles]`) share the previous phrase's time slot; the script merges them ("... then [chuckles]: ..."), so still write them as their own beat.
Not yet measured: whether the directed prompt keeps the same sync rate as the old one. Check the first batch with check_takes and note the result here.

- Upload all master mp3s:
  - `media_upload` with `files[]` (up to 20). The response is large and lands in a tool-results file; parse it with `jq`.
  - Local `curl -X PUT -H "Content-Type: audio/mpeg" -H "If-None-Match: *" --data-binary @f URL` for each file.
  - `media_confirm type=audio`.
- `generate_video_batch` (≤12, max 8 running at once): `seedance_2_5`, `mode omni_reference`, `resolution 480p`, `aspect_ratio 9:16`, `generate_audio true`, `duration` as below, medias `[{frame_job_id, start_image}, {audio_media_id, audio_references}]`.
- **Audio length = clip length (MOST IMPORTANT for lip-sync).** Seedance fills the whole clip with speech: a 2 s line in a 4 s clip came out 1.7–1.9× slower and drifted up to 1.5 s. Always:
  1. `duration = max(4, ceil(speech_end + 0.5))`;
  2. pad the voice file with silence to **exactly** that duration (`apad=whole_dur=D,atrim=0:D`);
  3. in the prompt, state the timeline: "the reference audio is the exact soundtrack of this D-second video… speech from 0.00 s to X s, then complete silence until D s… do not slow down, stretch, re-time or re-voice; no pause after the first word; do not fill the silence with speech".
  - Measured on PIXAR CO#-B#-H# (2026-11-27): 5 of 9 lines came out within ~±150 ms (02, 03, 07, 09, 15; before this, 1 of 15). The rest still drifted 0.3–0.8 s, often by adding a pause after the first word or a long lead-in. Measure every clip with `ADS/_tools/measure_lock.py master.mp3 clip.mp4` and re-roll anything with a median over ~150 ms.
  - Do NOT put per-word timestamps in the prompt: it made things worse and Seedance invented words.
  - **Short lines (under ~2.5 s of speech in the minimum 4 s clip)** tend to add a pause after the first word. Put **0.6 s of lead silence** before the voice (`adelay=600`), state "silence 0.0–0.6 s, then '<line>' as ONE quick continuous phrase", and give the assembly voice file the same 0.6 s lead. This fixed lines 11 and 14 on CO#-B#-H#.
  - **Lines with a long held pause inside** (e.g. 1.4 s after a question): Seedance changes the pause length on each take, so make 2–3 takes and keep the one that measures right (05 passed on take 5). Don't "compensate" by stating a shorter pause; that overshot by −600 ms.
  - Expect about 1.5–2 takes per line overall. CO#-B#-H# needed 27 recipe-A clips for 14 lines.
  - If action must happen BEFORE speaking (phone put down), add lead silence (`adelay=800:all=1`), describe the action "in silence, in the first second", and include that lead in the stated timeline.
- **Clips still off:** re-roll with recipe A until `scripts/measure_lock.py` (run with the effects venv python; `LANG_CODE=it`) shows a median within ~150 ms. Don't use any post-fix: the client rejected voice warping (audio cuts and gaps), video retiming (jerky picture, frozen frames) and lip-sync redraw tools such as VEED.
- **Prompt core:**
  - Pixar: "speaks EXACTLY the reference audio line in Italian, lip-sync matched from first to last syllable. The reference audio is the fixed master voice track: reproduce it word for word, do not regenerate, change or invent any speech, no dialect."
  - Realistic: the Italian vlog template ("Il parlato deve essere IDENTICO all'audio fornito...").
  - Then the directed beats from `direction.json` (section "Directed prompts"), not one generic action. Keep "same character/room/light as the start image, only one phone lying flat, no text, no extra people" in AVOID.
- Save job ids in `seedance_jobs.tsv`, poll with `jobs_wait` (≤15 s), and download with `curl` into `03_CLIPS_SEEDANCE_480p/NN_slug.mp4`.
