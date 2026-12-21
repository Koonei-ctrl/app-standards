---
name: camera-angle
description: Generate a NEW camera direction of an existing scene (reverse shot, over-the-shoulder, down-the-table, side angle, high/top view) that keeps the same people in the same seats and the same room. Use when a shot cannot be cropped from the master because the camera must face another way. Handles the left/right swap and which wall is newly revealed.
---

# New camera angle of the same scene

One image generation per angle (~1.75 credits at 2K). Tested 2026-11-27: reverse over-the-shoulder and down-the-table both correct first try (right seats, left/right swapped, room kept).

First ask: can `free-coverage` crop this from the master? Only generate when the camera direction changes.

## 0. One person in the scene: use Angles first (tested 12 Dec 2026)
Higgsfield's Angles model (`3d_jutsu_angles`, Seedream 5 Pro) re-films a still from a new camera in one line, with the master
as the only reference. On a solo talking-head master it held the face, hair, glasses, knit, the prop in the hand and the room
in all three tries, and invented a believable table top for a high angle. **Price: 2.5 credits per image through the API**
(the app shows 0.2; that is not what the account is charged), so it is dearer than the generation below, not cheaper: use it
for reliability, not for savings.
```json
{"model": "3d_jutsu_angles", "aspect_ratio": "9:16", "resolution": "2k",
 "prompt": "Same scene, same person, same room, same light. New camera: orbit the camera <N> degrees around her to her <left|right>, so her face turns to a <three-quarter> view and the <wall/landmark> comes into frame; <eye level | N degrees above eye level looking down | N degrees below>. Same distance. She keeps her pose, expression and <prop>. Keep the top of the head and a hand's width of wall above it inside the frame.",
 "medias": [{"value": "<master job id>", "role": "image_references"}]}
```
What two tests taught (12 Dec 2026, 6 images): say the move as an orbit with the landmark that must come into view ("35 degrees to
her left" alone gave about 10; "orbit 45 degrees to her left so the window on her left comes into frame" gave a true three-quarter,
and "orbit 90 to her right, full side profile, window behind her" gave a true profile); a high angle lands as asked; a close-up
loses the headroom unless the last sentence is there, and the free crop from `free-coverage` is the better close-up anyway.
Props persist on their own: the photo in the hand and a phone on the table edge stayed in all six views. Check the result like any frame: same face, same prop, room landmarks
where the turn puts them. One retry restating the degrees and the landmark; then fall back to the generation below.
**Cameras B and C of a talking scene (14 Dec 2026).** `scenes.tsv` names them (`B=orbit 45 left, window in; C=high 30`).
Make each from the master with the Angles request above, name the files `01_FRAMES/MASTER_<loc>_B.png`, `_C.png`, and
treat each as a master of its own direction: the shot frames of camera B are `free-coverage` crops of `MASTER_<loc>_B.png`
(the speaker's lip-sync start frame: a crop centred on the face, lips parted, eyes on the lens, like any sync frame). Keep
the chain short: B and C come from the original master, never from each other. Budget: 2.5 credits per camera.
Not for groups: Angles has no seating map, so the left-right order of several people is not guaranteed. Groups use sections 1-3.

## 1. Work out the new view on paper (free, this is the whole trick)
From the seating map and landmark map, write for the NEW camera:
- **Where the camera stands and faces**, named by landmarks ("on the window side behind grandpa's right shoulder, looking back toward the kids").
- **Left/right after the turn.** Facing the opposite way swaps left and right: a row that was L->R A,B,C becomes R->L A,B,C. Side views: the far side of the table goes to one frame edge, the near side to the other. Write the final frame order explicitly; never leave it to the model.
- **Who is in frame and who is not.** Only list those visible. Foreground over-the-shoulder person: "soft out-of-focus back of <tags> head and shoulder, frame left".
- **What's revealed behind the old camera.** Describe it in the room's style (same walls, trim, a doorway, a sideboard). It's new content, so keep it plain.
- Which landmarks move where (fireplace now frame right edge, bookshelf behind the far end).

## 2. Prompt (2k; same model as the master, see `image-model-picker`; references: image 1 = master, image 2 = cast lineup)
```
Image 1 is the master shot of this exact scene: same room, same table, same food, same
<N> people in the same seats, same light. Image 2 is only the identity key for the people
(ignore its numbers and grey background).
NEW CAMERA ANGLE - <NAME>: the camera is now <position by landmarks>, at <height>,
looking <direction>. <"This is the opposite direction to image 1, so left and right are swapped." when reversing>
Foreground: <OTS element if any>.
<Each visible person: frame position + #n + 2-3 visual tags + what they do>.
Background: <landmarks / newly revealed wall>.
Only the people that fit this framing appear. Same faces, hair, clothes and style as the
references. No duplicates, no new people.
```
Angle names that worked: REVERSE OVER-THE-SHOULDER, DOWN THE TABLE (one-point perspective from the empty end). Also usable: HIGH ANGLE / TOP DOWN, LOW ANGLE from a child's seat, SIDE PROFILE along one row.

## 3. Check
Each visible person in the right frame position for the NEW view (not the old one), clothes colours match the lineup, landmark positions consistent with the turn, no extra people.
Wrong order: one retry that only restates the frame order. Never more than one retry per angle.

## 4. Reuse
A good new angle is a new master for its direction: crop more shots from it with `free-coverage`.
Keep reference chains short. Always reference the ORIGINAL master + lineup, not an angle made from an angle.

## Pipeline contract
Follows `~/.claude/skills/ad-router/PIPELINE.md` (stages, exact file names, gates, hand-off notes). `P=~/.claude/skills/ad-router/scripts/pipeline.py`.
- **Stage:** frames. **Start:** `py -3 $P check <project> frames`.
- **Reads:** `MASTER_<loc>.png` as the reference, the seating map in project.json `scenes.<loc>`, the shot's storyboard row. **Writes:** `01_FRAMES/<shot>.png`, a row in `frames_jobs.tsv` (job id, "re-angle of MASTER_<loc>").
- **Note to leave:** `--for video-ad --shot <id>` if left/right swapped versus the master, so the clip prompt keeps screen direction.
