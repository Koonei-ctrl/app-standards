# video-ad part: Step 4: character + frames (identity lock)

Part of the video-ad skill. Scripts are in `~/.claude/skills/video-ad/scripts/`.

## 4. Character + frames (identity lock)
**Model choice:** check `image-model-picker` for the style (photoreal, Pixar/3D, text cards, product inserts) and use cheap drafts before the final. Keep one model family for the whole ad so faces don't drift.

**Order (pipeline stages 4-5; the storyboard is already approved):** frames are made per scene, never shot by shot from the brief.
1. `cast-lineup`: one numbered image of the whole cast (can start while the voice renders).
2. `location-plate`: one empty plate per storyboard `loc`.
3. `ensemble-master`: `MASTER_<loc>.png` for EVERY scene, also a one-person scene. It fixes the room, props and positions for all its shots.
4. Each storyboard shot of that scene -> `01_FRAMES/<shot>.png`: a crop of the master (`free-coverage`, free) when the row keeps the master's angle; a re-angle edit of the master (`camera-angle`) when it asks for LOW/HIGH/OTS/reverse. **Every lip-sync start frame is a crop centred on the speaker**, then edited like step 3 below (lips parted, eyes on the lens).
5. `match` rows continue the previous shot: same props and positions; say in the frame prompt where the action is ("mouse hand already on the mouse").
6. Rebuild the animatic with the real frames (`shot-planner/scripts/animatic.py`) and watch it before the approval message.
Solo talking-head ads (one person, one room): steps 1-3 below make the single master; the shot frames are still storyboard rows.
Quote the scene before generating: about 6-8 credits for lineup + plate + master, plus ~1.75 per extra angle.

**Casting prompt rule (bake-off 11 Dec 2026, GPT Image 2.6 and soul_2):** describe a *photograph*, not a scene list. A list of props renders as a staged
catalogue set (copper pans, a basil plant, even light, clean skin). What made the real-looking frame was: (1) who took it and with what
("smartphone selfie, arm reaching to the lens" / "a friend's phone across the table"); (2) three small imperfections on the person (loose
strands, light freckles, a crease in the knit, uneven skin); (3) ONE prop at most, in the hand, and the room as a plain wall with the
light named ("plain cream wall, soft daylight from a window") instead of furniture; (4) the mood in the light and the lens ("slightly
soft, unretouched UGC look"), never in the set dressing; (5) "fictional" before the person. Keep the pipeline needs after that:
a hand's width of empty wall above the head (write it that way: "head in the upper third" alone was ignored on soul_2, 11 Dec), mouth above the lower half, eyes on the lens, lips parted mid-word, no text, no logos; say "nothing on the table, no phone anywhere" ("no phone" alone still put one at the bottom edge). Proof: soul_2 with the old scene-list prompt vs the new one, same seed family, 11 Dec 2026 (bake-off sheet, talking-head test).
Template: `Photorealistic smartphone selfie of a fictional <nationality> <woman/man> around <age>, <hair with one imperfection>, <eyes>,
<skin with one imperfection>, <makeup or none>, <expression>, looking straight into the lens, lips parted mid-word. Head and shoulders,
<plain wall colour> behind, soft daylight from a window on the <side>. <one prop in the hand, if the story needs it>. Natural skin
texture, unretouched UGC look, head in the upper third with headroom. No text, no logos, no phone, no other people.`

1. **Casting:** realistic people: 2 options on `soul_2` (text only, no reference), then ALL later frames on `gpt_image_2_6` with the pick as reference (image-model-picker hard rule). Stylized/Pixar: 2 options, `nano_banana_pro` with the format reference as the ONLY style reference: "use the reference ONLY for render style and composition, create a completely NEW character...". The user picks.
2. **Master:**
   - Fix the pick with ONE small edit ("remove the phone on the stand, keep everything else identical").
   - If recomposing goes wrong (mirror and camera confused, two phones, head cropped), give a **known-good layout frame** as the second reference ("copy camera/composition of image 1, the woman from image 2").
   - Show the master frame alone before making the rest; the user asked for this.
3. **Shot frames:** `generate_image_batch` (≤12 per call), each an edit of the MASTER: "Same woman, same room, same outfit, same hair, EXACTLY the same camera position, distance and framing as the reference. Her face stays exactly identical. Change only her hands and expression: ...". Add to every prompt:
   - "Lips parted mid-word, mouth fully visible, hands below the chin" (closed lips plus fingers near the mouth gives a voiceover clip where the lips don't move);
   - "eyes on the lens";
   - "Only one phone, lying flat face down";
   - "No text";
   - the makeup/state progression (blush from shot N on, and so on).
4. **Check the sheet:** build a contact sheet (`01_FRAMES/_SHEET.jpg`) and look at it: same face, same props, one phone, nothing readable. Re-do only bad frames.
5. **Failed or "nsfw" image jobs:** these are false positives and are refunded. Retry once, then switch to `seedream_v4_5` (quality high) for that edit.
6. **Approval (ONE message):** the animatic with real frames, the frame sheet, the voice picks (one preview mp3 or the list), and the Seedance quote from `build_seedance.py prep` together; wait for "go". One decision point instead of several. Waiting on separate approvals was ~1.5 h of idle time on the Pixar ad.

**Meta safe middle, at the frame stage (10 Dec 2026):** a frame that bakes in a readable screen (phone, laptop, report, note) keeps that screen inside y 285–1248 px, x 65–1015 px of the 1080x1920 frame; on talking shots the mouth sits above y 1050 so the captions at 0.60 never cover it. Check the contact sheet against `py -3 ~/.claude/skills/ad-edit/scripts/safe_zone.py sheet <frame-or-animatic.mp4>` before approving. A client outro we build (`make_outro.py` style) keeps logo and CTA inside the same middle.
