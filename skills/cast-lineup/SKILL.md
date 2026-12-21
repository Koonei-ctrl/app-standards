---
name: cast-lineup
description: Make ONE identity-key image for a whole cast (3-12 people side by side, numbered) instead of a paid sheet per person. Use at the start of any video with several recurring characters - a family dinner, a meeting, a classroom, a group ad - before any scene or angle is generated.
---

# Cast lineup (one image = whole cast)

One generation (~1.75 credits at 2K medium) gives every later shot its identity key. Tested 2026-11-27: 10 people, all distinct, correct heights, first try.

## Before generating
Write the cast list as a table (number, role, age, build/height, skin, hair, ONE main clothing colour, one prop/detail). Make people easy to tell apart:
- **No two share a main clothing colour.** Colour is what survives small sizes and wide shots.
- Vary age, height, body shape, hair shape (bald, bun, bob, curls, braid, spiky, pigtails).
- Give lookalikes (siblings, twins) different palettes and heights on purpose.
Save the table into the project notes; later prompts copy from it.

**Prompt rule for every face (bake-off 11 Dec 2026, GPT Image 2.6 and soul_2):** describe a *photograph*, not a scene list. A list of props renders as a staged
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

## Prompt template (2k, 16:9; model from `image-model-picker`, tested on gpt_image_2_6 medium)
```
Character lineup reference sheet in <STYLE>. Exactly <N> different people standing
side by side in one row, full body, facing camera, evenly spaced, plain light-grey
studio background, soft even light. A small number 1 to <N> printed on the floor under
each person. No other text. Every person clearly different in age, height, body shape,
skin tone, hair and clothing colour (no two share a main colour):
1. <role>, <age>, <build>, <hair>, <clothes>.
...
Correct relative heights. Same art style for everyone.
```
- STYLE examples: "a stylized 3D animated feature-film style (soft rounded shapes, expressive faces, original characters)", or photoreal "natural editorial photo, real skin texture".
- Photoreal cast: follow the team's house rules (GPT Image, not Nano Banana).
- Up to ~10-12 people per row. More than that: two lineups.

## Check before moving on
Count the people, check each number matches its description, heights in the right order, no duplicate faces. Fix with ONE retry naming only what was wrong.

## Only when needed
A full 3-panel sheet (back / face / front) only for the 1-3 leads who get big close-ups or lip-sync. Everyone else lives on the lineup.

Next: `location-plate`, then `ensemble-master`.

## Pipeline contract
Follows `~/.claude/skills/ad-router/PIPELINE.md` (stages, exact file names, gates, hand-off notes). `P=~/.claude/skills/ad-router/scripts/pipeline.py`.
- **Stage:** masters (may start as soon as the brief gate is recorded: `py -3 $P check <project> voice`).
- **Writes:** `01_FRAMES/CAST_LINEUP.png`, a `LINEUP` row in `01_FRAMES/frames_jobs.tsv` (job id), and the cast table in project.json `cast` (number, role, main colour) so every later prompt copies the same words.
- **Note to leave:** `--for ensemble-master` anything that differs per scene (e.g. "lead at home: hair down, different sweater").
