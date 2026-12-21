# ad-edit part: framing - faces never leave the frame

Part of the ad-edit skill. Scripts: `~/.claude/skills/ad-edit/scripts/`, templates: `assets/templates/`.

## 2. Framing: faces never leave the frame
- Run `py -3 scripts/face_safe.py <clip|png> --box W:H[:x:y]` for EVERY crop: 9:16 from 16:9, split-screen halves, punch-ins. It finds the face over time and prints a crop that keeps the whole head plus ≥ 8% headroom, or FAIL.
- **Split screens:** generate the frames for the half (prompt: "subject's head in the middle of the frame with generous headroom, framed for a wide 16:9 crop"). Don't crop a full-height 9:16 shot into a half. Use left/right halves only when both shots are close-ups; for vertical ads stack top/bottom with each crop face-centred.
- On a top/bottom split screen, captions go ON the divider line (`captions --y-at <start>-<end>=0.5`); the user asked for this on CO#-B#-H#.
- Captions and UI never cover the face: captions in the band the face isn't in (check `face_safe.py` y-range against the caption y).

## 2b. Meta safe areas: nothing readable under Meta's own UI
Meta draws its profile row, caption, CTA button and the right-hand icon column over our 9:16 ad. On a 1080x1920 frame keep these bands CLEAR of anything the viewer must read (captions, hook words, prices, CTA text, logo, product UI the ad is about):

| placement | top | bottom | sides | why |
|---|---|---|---|---|
| **Reels** (build to this) | 14 % = 269 px | **35 % = 672 px** | 6 % = 65 px | CTA button + caption + icons |
| Stories | 14 % = 269 px | 20 % = 384 px | 6 % = 65 px | reply bar / CTA |
| Feed 4:5 crop | 14.8 % = 285 px | 14.8 % = 285 px | 0 | Feed shows 9:16 cropped to 4:5 |

So the **text-safe middle is y 285–1248 px, x 65–1015 px**. Faces and b-roll may fill the frame; only *readable* elements must stay inside.
- Captions: centre at **y 0.60** (captions skill default, bottom of the pill ≈ 0.62) or lower-third-style **0.55–0.62**. Never 0.70+ (that is the Reels CTA area; CO2-B1-H1 Radiceo shipped like that before this rule).
- Text hook (`hook_text.html`): block top ≥ 300 px, block bottom ≤ 1248 px. Face card ≥ 280 px from the top.
- Split-screen captions on the divider (y 0.5) are fine.
- **Outro end cards we make** (default from 10 Dec 2026): logo, CTA text and button inside y 285–1248 px, x 65–1015 px; the background may fill the frame. A client-supplied end card is delivered as given, and if its CTA sits below 1248 px the delivery note says so.

**When the safe area and the face disagree, pick the best available spot in this order (10 Dec 2026):**
1. Start at the default spot inside the safe middle (captions 0.60, hook text from 300 px down, a card beside the head).
2. It covers the face? Move it *inside* the safe middle first: captions up to 0.55 or 0.50 (`--y-at` for that range), hook text lower, the card to the other side of the head.
3. Still covering? Shrink the element or shorten the text before leaving the safe middle.
4. Only then let it enter a band: prefer the Feed 4:5 band over the Reels band (Reels hides more), and write it in the delivery note.
`safe_zone.py box` prints the nearest passing y for a box that fails, so step 2 is a number, not a guess.
- Check: `py -3 scripts/safe_zone.py box <name> <y0> <y1>` for any element you move, `py -3 scripts/safe_zone.py pos <project>` before rendering (no video needed), `py -3 scripts/safe_zone.py diff <NOCAPTIONS> <final>` after captions (FAIL on reels/feed45), `py -3 scripts/safe_zone.py sheet <final>` to look at it with the bands drawn.

