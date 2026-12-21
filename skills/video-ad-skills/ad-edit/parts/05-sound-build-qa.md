# ad-edit part: transitions, sound, build, QA

Part of the ad-edit skill. Scripts: `~/.claude/skills/ad-edit/scripts/`, templates: `assets/templates/`.

## 4. Transitions and sound
- Hard cuts by default. Between b-roll and full-screen UI use a **zoom-through** (scale 1→1.25 plus 4-frame blur) or a **whip** (directional blur, 5 frames). No crossfades except into the outro.
- Sound layers, mixed under the voice: whoosh on every transition, pop/click per UI element, a soft tick under timers, a riser before the reveal, and a hit on the reveal. Music per house rule: voiceover/talking ads get music **in the outro only** by default (client rework on CO#-B#), so the SFX layer carries the body; ask before putting music under the voice. Funny/cheeky, never chill lo-fi.
- SFX: Epidemic Sound through Higgsfield (`search_sound_effects` → `download_sound_effect`, one download per track per video), saved in `02_AUDIO/sfx/`. Never pure sine beeps.


## 5. Build
`py -3 scripts/build_edit.py <project>` reads `_build/edl.tsv` and renders each row (clip trim + crop from face_safe, or HTML graphic), applies the punch-ins and transitions, overlays the alpha graphics, mixes voice + SFX + music, and appends the outro. Clean master first, then captions through the `captions` skill on a **voice-only copy padded to full length** (SFX confuse Whisper, and a voice-only copy that stops at the end of the voice loses the outro).


## 6. QA before delivery (all of it)
- `py -3 scripts/qa_edit.py <final.mp4>`: a contact sheet every 0.5 s, the longest static stretch (FAIL > 2 s), black/frozen frames, a face-cut check, caption–face overlap, video duration = audio duration, -14 LUFS.
- `py -3 scripts/safe_zone.py diff <NOCAPTIONS.mp4> <captioned.mp4> --end <outro_start>`: FAIL if captions, hook text or cards were burned into the Reels/Feed clear bands (part 02, section 2b). `safe_zone.py sheet <final>` draws the bands on a contact sheet for the eye check.
- Look at the sheet as a viewer: does it look like a real ad from this brand? Does every shot move? Would someone know what the app is from the graphics?
- Report what you fixed and what you couldn't.
