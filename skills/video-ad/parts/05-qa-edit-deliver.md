# video-ad part: Steps 6-8: clip QA, hand-off to ad-edit, deliver

Part of the video-ad skill. Scripts are in `~/.claude/skills/video-ad/scripts/`.

## 6. Clip QA (always, before editing)
Lip-sync and wording are already checked by `check_takes.py` (section 5). For the visual check run `scripts/qa_clips.py <project>`, or `<project> hookN 02_AUDIO_HN/script.tsv` for hook clips. Its transcript part needs an ElevenLabs key; without one, rely on check_takes and just look at the frames. It transcribes each clip, compares it to the script, flags dark borders and writes `_QA_SHEET.jpg`. Look at the sheet too: identity, eyes on the lens, hands, no readable screen.

Decide what to do from what went wrong (seen across ~60 clips):

| Result | Fix | Cost |
|---|---|---|
| OK, or only spelling (a glossary alias, un'emoji) | use it | 0 |
| one word swapped, timing same | `scripts/master_swap.py` (puts the master voice back; refuses above 0.15 s drift) | 0 |
| word added at START/END ("E io...") | `edit.first_word` / `edit.last_word` in project.json | 0 |
| harmless word added mid-line and the master drifts ("le screenshot") | keep the clip's own audio, tell the user | 0 |
| phrase DROPPED, gibberish or dialect | re-roll the clip, adding "Pronounce the WHOLE line including '<phrase>'..." | 1 clip |
| dark phone-bezel border | `scripts/crop_bezel.py clip.mp4` (~6% zoom) | 0 |
| lips don't move / eyes off the lens / wrong count gesture | fix the start frame, re-roll | 1 clip |

Move rejected clips to `_rejected/`; never delete them. Log every re-roll with `cost_log.py log ... --attempt regen`.

## 7. Edit -> hand off to the `ad-edit` skill
**This skill stops at approved assets** (voice picks, frames, clips, screens). The edit is the `ad-edit` skill's job: EDL first, every b-roll shot moving, face-safe crops, graphics that look like the product's real UI, transitions, SFX + music, captions, QA sheet. Invoke it with the project path.
- **B-roll / voiceover / motion-graphics formats:** always ad-edit. In the step 4 approval message, quote video for EVERY b-roll moment (no Ken Burns stills as shots; CO#-B#-H#'s first cut read as a slideshow because of them).
- **Talking-head formats:** the legacy script below still reproduces the B4/B5 deliveries; run ad-edit's QA (`qa_edit.py`) on its output anyway.

Legacy talking-head assembly: run `python3 scripts/assemble.py <project> [--hook hN] [--captions]`. It reproduces the delivered B4/B5 videos bit-for-bit.
- **Trimming:** each clip's own audio, trimmed to speech; pauses ≥0.35 s cut to 0.12 s; scripted beats kept (`beat_after`).
- **Transitions:** jump-cut dissolves of 0.12 s, 0.20 s between lines.
- **Face card** on a word (`face_card`).
- **Screen recording:** over the CTA up to a word (`screen_rec.until_word`). Pick a word so it plays at ≤ about 3x; the edit list warns.
- **Ending:** end hold, then the outro in the video's language.
- **Output:** scale+crop to 1080×1920 (never stretch), -14 LUFS / -1.5 dBTP, H.264 Main without B-frames.
- **Music:** only if requested; it sits `gap_db` (≥15, default 18) under the voice and is ducked. The voice always wins.
- **Captions:** OFF by default. Always deliver the clean master; a captioned copy is an extra file. Fonts go in `<project>/fonts`, otherwise a fallback font is used.

**Final QA:**
- transcribe the whole final and read it against the script;
- frame strip of hook, face card, screen recording, last shot and outro;
- loudness; the hook should be within ~1.5 dB of the body.

## 8. Deliver and report
- Send the file. Name it with `delivery_name` if given, else `<NAME>_FINAL.mp4`.
- **Report:**
  - what's in it;
  - what was fixed and how;
  - deviations from the brief (length, wording);
  - credits from `transactions`, counting ONLY your own lines; others share the account;
  - balance left.
- Check `cost_log.py total <project>` matches your `transactions` lines, and update project.json `deliverables`. The cost reaches Notion when the row is set to Approved (`cost_log.py sync`).
- For changes, redo only the affected clip, line or mix. Never regenerate everything.
