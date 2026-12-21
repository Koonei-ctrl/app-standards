# ad-edit part: inputs + edit plan (EDL)

Part of the ad-edit skill. Scripts: `~/.claude/skills/ad-edit/scripts/`, templates: `assets/templates/`.

## 0. Inputs (from project.json)
Voice lines (trimmed), clips, frames, product screens (`00_REF/screens`, Figma exports), outro, captions setting, brand file `assets/brands/<client>.css`. No brand file yet: sample the product screens (`py -3 scripts/sample_palette.py <png>... --client <name> --out assets/brands/<name>.css`), then check the colour roles by eye against the screens before any graphic.


## 1. Edit plan first (EDL) - show it before building
Write `_build/edl.tsv`: `start  end  layer  source  motion  transition_in  sfx  note`, one row per shot or graphic, from the real voice timings. Rules:
- **Shot length 0.8–2.2 s** on b-roll; a graphic may hold up to 3 s only while it animates. Never more than ~2 s without a visible change (cut, punch-in, element popping in).
- **Cut on the voice:** a new shot on the first word of each phrase, and graphic elements popping in on the word that names them.
- **Every b-roll shot is real video.** Ken Burns on a still only for flash inserts ≤ 0.8 s. A brief with 8 b-roll moments needs ~8–12 video clips. Quote them in video-ad's approval message (Seedance 480p = 3 cr/s, so 5 s ≈ 15 cr). Use 2–3 cuts per clip (in-points 0.3 s, 2.0 s, 3.5 s) to get more shots from each one.
- **Use each clip's best motion:** pick in-points from a frame strip, at the peak of the gesture, never the frozen first 0.3 s.
- **Pattern interrupt every 3–5 s:** a punch-in (1.0 → 1.15 in 6 frames), a graphic over b-roll, or a hard cut to full-screen UI.
- Show the EDL as a short table with a 6-frame contact sheet of the sources, and get a go. Changes here are free; after rendering they aren't.
