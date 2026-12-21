---
name: location-plate
description: Make one EMPTY establishing shot of a location (no people) to anchor every shot of a scene - room, office, street, cafe, classroom. Use before placing characters into any scene that has more than one shot or more than two people.
---

# Location plate (the empty room)

The location is the harder half of consistency: furniture, light direction, wall colour, window, props must hold across shots. One empty wide image fixes them. ~1.75 credits (2k, 16:9). Use the SAME model as the cast lineup so the style matches (`image-model-picker`).

## Rules that make it reusable
- **No people, animals, silhouettes or portraits** in it, or they leak into every shot.
- **Wide three-quarter camera** from a front corner at chest height, looking diagonally. Never flat-frontal: a three-quarter view shows depth and two walls, so new angles have something to rotate around.
- **3-4 landmarks you can name** on different walls (fireplace left, window back, bookshelf right, pendant lamp over the table). Later prompts steer the camera by naming them.
- **One clear key light** with a source (lamp, window), plus fill.
- **Seats/standing spots counted and empty** ("EXACTLY TEN empty chairs: four near side, four far side, one each end").
- Props that matter in the story are placed here, so they stay put.

## Prompt template
```
Empty <location> in <STYLE>. NO people, no animals, no figures anywhere.
Wide three-quarter establishing shot from the <front-right corner> at about chest height,
looking diagonally across the room. <Main furniture> with EXACTLY <N> empty <seats>:
<where>. <Story props>. Clear landmarks: <A> on the left wall, <B> on the back wall,
<C> on the right, <D> overhead. Main light <source and colour>, fill <source>.
All <seats> fully visible and empty.
```

## Check
No people anywhere (look in windows/mirrors), seat count right, landmarks visible. Write down the landmark map (left/back/right/front walls); `camera-angle` needs it.

Next: `ensemble-master`.

## Pipeline contract
Follows `~/.claude/skills/ad-router/PIPELINE.md` (stages, exact file names, gates, hand-off notes). `P=~/.claude/skills/ad-router/scripts/pipeline.py`.
- **Stage:** masters. One plate per storyboard `loc`; before the storyboard exists, only for places the brief names outright.
- **Writes:** `01_FRAMES/LOC_<loc>.png` (`<loc>` = the storyboard's scene id, lower case, no spaces) and a `LOC_<loc>` row in `frames_jobs.tsv`.
- **Note to leave:** `--for ensemble-master` the landmarks that must stay visible (window side, door, screen).
