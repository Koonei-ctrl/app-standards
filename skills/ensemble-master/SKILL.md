---
name: ensemble-master
description: Put a whole cast into a location in ONE wide master shot using the cast-lineup and location-plate images as references and a written seating map. Use for any group scene (dinner table, meeting, classroom, party) after the lineup and empty location exist; the master then feeds free-coverage crops and camera-angle shots.
---

# Ensemble master shot

Never one-shot a group from text. Compose it from two references + a seating map. Tested 2026-11-27: 10 people, all in the right seats, room unchanged, first try (2.75 credits at 4K).

## 1. Seating map first (free)
Write who sits where, by side of the table and order **as seen from this camera**, frame left to right:
```
FAR SIDE (facing camera), L->R: #6, #5, #2, #1, #4, #3
RIGHT END: #8 (three-quarter view)
NEAR SIDE (turned sideways, faces in profile), L->R: #7, #9, #10 (booster), empty
```
- Near-side people with their backs to camera are wasted faces: turn them sideways, or leave the near side empty.
- Put the most important person centre-far, facing camera, under the key light.
- Save the map in the project notes; `camera-angle` re-derives every new view from it.

## 2. Generate (**4k**, 16:9; a multi-reference model from `image-model-picker`, tested on gpt_image_2_6 medium)
References in this order: image 1 = location plate (or a previous master), image 2 = cast lineup.
```
Use image 1 as the exact location and camera: same room, same three-quarter angle, same
<furniture, props, landmarks>, same lighting. Keep the room unchanged.
Use image 2 ONLY as the identity key for the <N> people (numbers are labels, do not draw
numbers or the grey background). Show exactly <N> people, each exactly once, same faces,
hair, body shapes and clothes as image 2, same <STYLE>.
Seat them like this (frame left to right):
<seating map, each person as  #n role (2-3 visual tags)>
All seated, correct relative sizes. <Action/moment: who does what, where others look>.
No extra people, no duplicates.
```
4K so `free-coverage` can crop close-ups from it.

## 3. Check (before anything else uses it)
Count heads = N. Walk the seating map seat by seat: right person, right clothes colour. Room landmarks unchanged. Relative heights right.
If 1-2 people are wrong: one image edit with the master as reference naming only those seats. Don't regenerate the whole scene.

Next: `free-coverage` for close-ups and motion; `camera-angle` only for a different camera direction.

## Pipeline contract
Follows `~/.claude/skills/ad-router/PIPELINE.md` (stages, exact file names, gates, hand-off notes). `P=~/.claude/skills/ad-router/scripts/pipeline.py`.
- **Stage:** masters. **Start:** `py -3 $P check <project> masters` (the storyboard must be approved: its `loc` list and the shots of each scene say who is in it and the widest view needed).
- **Reads:** `CAST_LINEUP.png`, `LOC_<loc>.png`, the storyboard rows of that `loc`, project.json `cast`. **Writes:** `01_FRAMES/MASTER_<loc>.png` (one per scene, also for a single-person scene), `MASTER_<loc>` row in `frames_jobs.tsv`, the seating map in project.json `scenes.<loc>`.
- **Note to leave:** `--for free-coverage` / `--for camera-angle` who sits where (L/R) and which shots cannot be cropped from this master.
