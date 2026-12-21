---
name: shot-planner
description: The director step of a video ad. Turns script + real voice into ONE storyboard that every later step follows - for each shot the exact words it starts on, WHY it exists (what the viewer must understand or feel), what it shows, size/angle/move, which scene master it comes from, and how it joins the previous shot (match, new scene, time jump with a named transition). Checks it, then builds a free animatic (stills cut to the voice) to approve BEFORE frames are finalised or video is generated. Use in video-ad right after the voice, on any storytime / skit / b-roll / multi-shot ad, when an ad feels like random clips, "no reason behind the shots", wrong angles or lengths, or to audit an old ad.
---

# Shot planner: script + voice -> storyboard -> animatic -> approval

**Why this exists (CO#-B#-H#, 2026-11-29/30):** the ad passed every technical check and still felt like random clips. Causes: frames were generated before any plan; the planner then ADDED 12 shots to satisfy its own variety/pace rules; shot lengths were split by a guessed weight, so cuts fell mid-thought; every frame was generated alone, so rooms and positions changed between cuts; time jumps were hard cuts. 484 credits were spent before anyone watched the story. The fix is order and one source of truth: **storyboard first, reason for every shot, animatic approved, then spend.**

**Files:** `rules.md` (sizes, angles, emotion map, moves - a vocabulary, not a quota). `scripts/storyboard.py` (timing from the spoken words + checks). `scripts/animatic.py` (stills + voice, free). `scripts/plan_shots.py` is the old weight-based planner: do not use it for new work.

## 1. Inputs
The saved brief (`00_REF/brief.md`), `02_AUDIO/script.tsv`, and the **picked voice files**. No voice yet = no storyboard: lengths come from the real words.

## 2a. Write `_build/scenes.tsv` first: the consistency contract (12 Dec 2026)
One row per scene (`loc`), before any shot row. It names what every shot of that scene must keep, as Higgsfield **Element
handles** where they exist (`@kitchen`, `@Franco1`, `@shoebox`: the account's Elements library, `elements_search`), so every
frame and clip prompt of the scene cites the same references and the checker can test `match`:
```
loc	cast	props	state_start	state_end	master	cameras	notes
kitchen	@giulia	@shoebox,@oldphoto	photo in her hand, box open	A3 sheet on the table, photo back in the box	01_FRAMES/MASTER_kitchen.png	A=master; B=orbit 45 left, window in; C=high 30	window left, dusk, pendant on
app	-	@treeview	-	-	00_REF/screens/tree_view_mobile.png	A=master	real Figma screen, insert only
```
- `cast` and `props`: handles, or a plain name until the Element exists. Find existing handles with the connector's
  `elements_search` (the account already holds characters, locations with state variants, and props). Creating a new Element
  from a generation is done in the Higgsfield app for now (the connector's `elements_create` field for the source image is
  undocumented and five guesses failed, 12 Dec 2026); `cast-lineup` and `location-plate` write the handle back here once it exists.
- `state_start` / `state_end`: what is in whose hand, what is open or closed, who is where, at the scene's first and last shot.
  A shot's `shows` may not contradict the state in force; a prop that leaves or arrives is a shot with a reason.
- `cameras` (14 Dec 2026): the cameras of the scene, `A` is the master's camera, then `B`, `C` with their move from A written
  as an orbit plus the landmark that comes into view, e.g. `A=master; B=orbit 45 left, window in; C=high 30`. **A talking scene
  longer than 8 s plans at least two cameras**: the reels we copy cut between cameras every 2-4 s, and one camera with crops
  reads as one camera. Every shot row then carries `cam`. `camera-angle` makes B and C from the master with Angles; the
  clips step makes the talking clips per camera (video-ad part 04, "Several cameras").
- `storyboard.py` refuses a shot whose `loc` is not in scenes.tsv, warns when a `shows` names a handle the scene does not list,
  and prints the scene block above the shots so the frames step reads it first.

## 2. Write `_build/storyboard.tsv` (columns are documented at the top of storyboard.py)
Work line by line through the voice, and for each moment ask in this order:
1. **What must the viewer understand or feel right now** that they don't have yet? That sentence is `why`. If you can't write it, there is no shot: stay on the previous one.
2. **Which words does it start on?** `cue` = the exact script words (or `^` for the line start). Cuts go on phrase starts. The picture should show what the words mean at that moment ("two games on the bus" -> the bus), or the brief's action that those words narrate.
3. **How does it join the shot before?** `link`: `match` (same scene, the action continues: same scene master, positions kept), `new` (new scene: orient the viewer, don't open on a close-up), `time` (time jump: name the transition in `shows` - dissolve, whip, light change, calendar), `insert` (app screen, object).
4. Only then size / angle / move, from `rules.md`. The emotion picks the angle; variety is never a reason. Brief's explicit actions and silent beats (freeze, reaction) are shots with `line` = `-` and a `beat`.
- `cam` column: which camera of the scene (`A`, `B`, `C` from scenes.tsv) this shot is filmed from. Cuts between cameras land on
  phrase starts like every cut; a `match` shot may change camera, that is the point of having two.
- `sync` column: the speaker's name on a shot where we SEE that person say the words (lip-sync). Leave it empty for voiceover and reactions. It decides which shots get audio in the video step.
- One `loc` = one scene master. Fewer scenes with more shots each read as a film; many one-shot places read as random clips.
- Silent acting beats go on a silent shot or the LAST shot of a line (a beat inside a line would cut the voice).

## 3. Check
`py -3 scripts/storyboard.py <project> [--lipsync 04a,10a]`
Fix every `FIX` (no reason, cue not found, time jump without a transition, jump cut, match across scenes, unreadably short shot). Read every `WARN` and decide. It prints real start/length per shot, the clip seconds and credit quote, and the **scene masters needed**. It never asks for more shots.

## 4. Frames from scene masters
Per `loc`: one master image (`ensemble-master` for groups, or one approved frame), then every shot of that scene is a crop (`free-coverage`) or a re-angle edit of the master (`camera-angle`), so the room, props and positions stay the same across cuts. Name frames `01_FRAMES/<shot>.png`.

## 5. Animatic gate (always, before any video credit)
`py -3 scripts/animatic.py <project>` -> `_build/animatic.mp4`: the stills cut to the real voice, each shot labelled with its id and its `why`. Works even before frames exist (grey cards with the `shows` text), so the plan can be approved at zero cost.
- Watch it yourself first: does each picture arrive on its words? Is there a moment where you can't say why we cut?
- Send it to the user and get a go. Changes here are free; after video they cost 12-25 credits per shot.

## 6. Hand off
- Video (`video-ad` step 5, `build_clips.py`): reads the timed storyboard directly: clip length = `clip_s`, prompt from `shows` / `why` / size / angle / move, `match` shots continue the previous one, `sync` shots get their slice of the voice.
- Edit (`ad-edit`): `_build/storyboard_timed.tsv` IS the edit plan (start, length, link). `time` links get their named transition; SFX follow the story beat (a hit on the reveal), not a rule per cut.
- After delivery: `py -3 ~/.claude/skills/ad-router/scripts/chain_test.py <project>` (cuts on the voice, stage files, frozen tails).

## Hard rules
Storyboard before frames. A reason for every shot, or no shot. Cuts on the words. One master per scene. Time jumps get a visible transition. Animatic approved before video. Never add a shot to satisfy a rule.

## Pipeline contract
Follows `~/.claude/skills/ad-router/PIPELINE.md` (stages, exact file names, gates, hand-off notes). `P=~/.claude/skills/ad-router/scripts/pipeline.py`.
- **Stage:** storyboard. **Start:** `py -3 $P check <project> storyboard` (needs brief + voice).
- **Reads:** `00_REF/brief.md`, `02_AUDIO/script.tsv`, `02_AUDIO/<slug>.mp3`, `00_REF/style-card.md` if present. **Writes:** `_build/scenes.tsv`, `_build/storyboard.tsv`, `storyboard_timed.tsv`, `voice_starts.tsv`, `animatic.mp4`.
- **Notes to leave:** for frames (`--for video-ad`): props or states that must stay the same across shots; for ad-edit: transitions named on `time` links.
- **Gate:** after the user approves the animatic: `gate <project> storyboard "<user's words>"`. Any later change to shots goes back through storyboard.py.
