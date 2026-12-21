---
name: free-coverage
description: Make extra shots and camera motion from ONE high-res still for free with ffmpeg - close-ups and medium shots cropped from a wide master, 9:16 vertical crops from a 16:9 frame, slow push-ins (Ken Burns), and hard-cut assembly. Use whenever a video needs more shots of a scene that already has a master frame, before paying for any new generation.
---

# Free coverage from one master

Every shot cropped from the same master keeps faces, seats and light identical, and costs 0 credits.

Script: `~/.claude/skills/free-coverage/scripts/coverage.sh` (run with no args for help).

```bash
S=~/.claude/skills/free-coverage/scripts/coverage.sh
$S crop master.png cu_grandpa.png 0.55 0.36 0.33          # centre x,y (0-1), width fraction
$S crop master.png reel_grandpa.png 0.55 0.45 0.30 9:16   # vertical shot from a 16:9 master
$S push cu_grandpa.png s2.mp4 2.5 1.08 0.5 0.5            # 2.5s slow push to 1.08x
$S push master.png s1.mp4 4 1.25 0.555 0.36               # push-in on the wide toward a person
$S join edit.mp4 s1.mp4 s2.mp4 s3.mp4
```

## How to pick the crops
1. Look at the master and note each person's centre in display pixels, divide by the display width/height to get 0-1 values.
2. Plan coverage like an editor: wide -> the speaker's close-up -> reactions (2-3 people) -> back to wide.
3. Width fraction: 0.33 on a 4K master = 1280px, upscaled to 1080p and still sharp. Below ~0.28 it gets soft (the script warns).
4. Look at every crop before using it: no half faces at the edge, no cut-off hands holding props.

## Motion rules
- Wide: push 1.15-1.3 over 3-4s toward the person who matters.
- Close/medium: subtle 1.05-1.08 over 2-2.5s so stills don't feel frozen.
- Cut every 2-3s; alternate push targets so cuts don't feel repetitive.

## Limits (when to pay instead)
- Crops can't change the camera direction. A reverse or side angle needs `camera-angle` (one image generation).
- Talking, lip-sync, gestures need video generation: only for the 1-2 shots that have dialogue, using a crop as the start frame.

Request a master at 4K (`resolution: 4k`) when you plan to crop from it. It costs about 1 credit more than 2K and gives every crop full sharpness.

## Pipeline contract
Follows `~/.claude/skills/ad-router/PIPELINE.md` (stages, exact file names, gates, hand-off notes). `P=~/.claude/skills/ad-router/scripts/pipeline.py`.
- **Stage:** frames. **Start:** `py -3 $P check <project> frames`.
- **Reads:** `MASTER_<loc>.png`, the shot's storyboard row (size, angle, `shows`). **Writes:** `01_FRAMES/<shot>.png` (the storyboard shot id) and a row in `frames_jobs.tsv`: `<shot>  crop  MASTER_<loc> x:y:w:h`.
- A crop keeps the master's angle. If the row asks for another angle (LOW/HIGH/OTS), hand that shot to `camera-angle` instead of faking it.
