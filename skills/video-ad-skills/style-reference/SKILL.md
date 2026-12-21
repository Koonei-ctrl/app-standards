---
name: style-reference
description: Copy the editing STYLE of a reference video (a client's winning ad, a competitor ad, a YouTube/Instagram/TikTok link or a file) into a one-page style card that the rest of the ad pipeline follows - palette, type, how graphics arrive and leave, cut pace, layout, caption look and up to three signature moves - and, when asked, prove it with a short original HyperFrames render. Use when a brief or the user gives a reference video "in this style", "make it look like this", "same editing as this ad", "copy this style", or a context.md names a reference; run it BEFORE shot-planner and ad-edit so they build to the card. Copies the style, never the content: no footage, words, logos or people from the reference.
---

# Style reference: one video in, one style card out

Where it sits: `ad-router` runs this first whenever a request comes with a reference video plus a script (or a brief) and
a client context. The card it writes is read by **shot-planner** (pace, shot sizes, where the person sits), **ad-edit** (palette,
type, motion, transitions, signature moves, graphics), **captions** (caption look) and **video-ad** part 03 (framing, how much
air, where the screens sit). `ad-edit/parts/06-reference-rhythm.md` measures the *pace* with `rhythm_match.py`; this skill
measures the *look and the motion*. Both run on the same reference; they do not replace each other.

Adapted from Jason Cooperson's `claude-copy-style` (MIT). The tool is `kit/style.mjs` in this folder (`SKILL_DIR/kit/style.mjs`).

## Precedence (read before you fill the card)
`DEFAULTS.md` applies: brief > defaults > client memory > this skill. So:
- **Brand beats reference.** The client's colours, fonts, logo, screens and outro (context.md, Figma, `00_REF/`) replace the
  reference's palette and type wherever they clash. The card then says "reference uses #hex; ours is brand #hex" so ad-edit does
  not guess. Graphics still come from the real product screens (defaults item 17).
- **The 9:16 safe middle, one caption style per video, hard cuts by default** (defaults items 4, 20, 21) stay. If the
  reference breaks one, the card records what the reference does and what we do instead.
- **Style, never content.** Nothing from the reference's footage, script, numbers, names, logos or people goes into our ad.

## 1. Setup check (once per computer)
```bash
node SKILL_DIR/kit/style.mjs check
```
Node 22+, ffmpeg, HyperFrames 0.9.40 (pinned, never upgrade) must be ✅. `yt-dlp` is only needed for links; without it, ask for
the file. The render browser (one 200 MB download, `check --fix`) is only needed for the optional proof render in step 5; the
study steps work without it. Missing tools: [setup.md](setup.md).

## 2. Bring the reference in
1. Reference = the link or file from the brief / context.md / the user. Put the original in the project's `00_REF/` as
   `ref_<short-name>.mp4` (download with yt-dlp if a link; Instagram and TikTok sometimes block it, then ask for the file).
2. Study the **whole ad** (default: from 0, up to 180 s). Skip a long outro with `--seconds`.
3. The study lives in the project, next to the ad it serves:
   ```bash
   node SKILL_DIR/kit/style.mjs init <project>/00_REF/style_study
   cd <project>/00_REF/style_study
   node style.mjs reference ../ref_<short-name>.mp4 [--from 0:00] [--seconds 45]
   ```
   Every command after this runs inside that folder. Nothing else in the project is touched by the kit.

## 3. Study it like an editor
You cannot watch video, so read it as stills, wide first, then close.
```bash
node style.mjs cuts          # study/cuts.json: changes a minute, average / shortest / longest shot
node style.mjs sheet         # contact sheets, one still a second, in study/sheets/
node style.mjs colors        # study/colors.json: the main hex colours
~/.claude/skills/effects/.venv/bin/python SKILL_DIR/scripts/measure.py reference/study.mp4   # study/measure.json: the layout numbers
```
`measure.py` reads what the eye gets wrong: the layout states (full frame / card / board-only) with their times, the footage
card's aspect, size and position, the caption band, the horizon line, the largest graphic as a share of the frame WIDTH, the
rows the graphics occupy, the empty share, the longest still stretch per region, and the ink drift (a row sliding). Copy
its numbers into the card before reading the sheets; the sheets then explain the numbers.
1. **Read every sheet, every tile.** Write down what is on screen, when it changes, what keeps coming back: hook text, captions,
   phone screens, product shots, reaction cuts, stickers, arrows, counters, before/after.
2. **Pick the signature moves, three at most**: the things a viewer would recognise this editor by.
3. **Get close on each one.** A 12 fps burst through its entrance and exit, then full-size frames of it settled:
   ```bash
   node style.mjs sheet --from 3 --to 4.5 --fps 12
   node style.mjs frames --at 3.9
   ```
   Timings in seconds (12 tiles = 1 s). Note the ease (snappy, bouncy, smooth), the type weight, sizes as a share of the
   frame height, margins, corner radius, shadow, glow, texture, where captions sit and how they highlight.
   **Measure the graphics too, not only the type** (lesson from a board-explainer test, 11 Dec 2026): each icon or insert as a share
   of the frame WIDTH; what keeps moving after it lands; the one motif that recurs across scenes; the exact aspect of a footage
   card and what of the person it keeps; the drawing language (silhouette, outline, stroke weight); how much of the frame is
   empty. A copy that gets the layout right and these wrong reads as a tidy imitation.
4. **Colours** from `study/colors.json`, read against the sheets: which hex is background, type, accent. Then map each to the
   brand colour that replaces it. One pass averages the whole ad, so a short outro or a dark card vanishes: run
   `node style.mjs colors --from <s> --to <s>` once more per distinct scene (the outro at least).
5. **Fonts:** name what it looks like and the closest match from: Inter, Montserrat, Outfit, Nunito, Oswald, League Gothic,
   Archivo Black, Space Mono, IBM Plex Mono, JetBrains Mono, EB Garamond, Playfair Display, Source Code Pro, Roboto, Open Sans,
   Lato, Poppins. House captions stay Inter Bold unless the brief says otherwise.
6. **Pace:** if ad-edit's `rhythm_match.py` has not run yet, run it now on the same file so the card and `_build/ref_rhythm.json`
   agree. It needs numpy and OpenCV, which live in the effects venv on Linux/Mac:
   `~/.claude/skills/effects/.venv/bin/python ~/.claude/skills/ad-edit/scripts/rhythm_match.py <project>/00_REF/ref_<short-name>.mp4 --target <our length s> --skip-tail <outro s> --out <project>/_build/ref_rhythm.json`
   (`py -3` on Windows where the venv is on the path).

## 3b. How close: the mode
The brief may say `style: ditto | adapted | free` (default adapted). Record it at the top of the card and in `project.json`
(`style_reference.mode`). Ditto: the hand-off copies the reference's layout, moves, pace, caption rhythm, speech shape and
length as hard targets, and ad-script writes to the reference's move-by-move structure. Adapted: layout, moves and pace are
targets; the speech shape is advice. Free: only the signature moves are kept; ad-script and shot-planner decide the rest.
In every mode the content is ours, never the reference's footage, words, numbers, names, logos or people.

## 4. Write the style card (the deliverable)
Copy [style-card.md](style-card.md) to `<project>/00_REF/style-card.md` and fill it in. Real numbers where measured (hex,
seconds, shares of the frame, cuts a minute), plain words elsewhere, one page. Its last section, **Hand-off**, is a checklist
of exact instructions per downstream skill; that is what shot-planner and ad-edit read first.

Then:
- `py -3 ~/.claude/skills/ad-router/scripts/pipeline.py note <project> --from style-reference --for shot-planner "style card at 00_REF/style-card.md: <pace line>"` and the same `--for ad-edit "<look line>"`.
- Add `"style_reference": {"source": "00_REF/ref_<short-name>.mp4", "card": "00_REF/style-card.md"}` to `project.json`.
- Show the user the card's key lines in a few sentences ("Reference style: ...; brand overrides: ...") and continue; the
  user's gates are the animatic (shot-planner) and the EDL (ad-edit), not this card.

## 5. Proof render (optional, free, only when the user asks or the style is new to the team)
A 10 to 20 s original sample of the two or three signature moves on our words, built with HyperFrames, so the user can approve
the look before any paid frame or clip. Useful for motion-graphics-heavy references; skip it for plain talking-head or UGC styles.
```bash
node style.mjs example --seconds 15      # example/index.html, shaped like the reference (9:16 for ads)
# rewrite example/index.html in the card's style: brand palette as CSS vars, the fonts picked, sizes in var(--u), measured timings
node style.mjs snap                      # renders/snaps/contact-sheet.jpg: compare with a reference sheet before rendering
node style.mjs render                    # renders/example.mp4 (three renders budget; a fourth needs --more "why")
```
Rules that keep it rendering are at the top of `kit/template.html` (every timed element is a `.clip` with `data-start` and
`data-duration`; animate a child; no CSS transform on what GSAP moves; no randomness). The stand-in panel stays a stand-in:
the proof shows graphics, never anyone's footage. The HTML is also the cleanest spec of each signature move for ad-edit's
graphics templates (`ad-edit/assets/`): link it from the card.

## 6. Compare before delivery (mandatory)
```bash
python3 SKILL_DIR/scripts/compare.py <project>/00_REF/ref_<name>.mp4 <our cut.mp4> --out <project>/_build/ref_vs_ours_frames.jpg
```
It also runs `measure.py` on both and prints the numbers side by side (card aspect, caption y, largest graphic share, empty
share, longest still). A number off by more than a fifth is a miss. Then look at the sheet as a viewer, reference over ours,
and answer in one line each: same card shape and what it keeps of the
person; graphics the same share of the frame; same amount of empty space; something moving at least every 2 s; the motif
present; captions on every state including the hook; one drawing language. Every "no" goes to ad-edit as a note before
delivery. The Meta safe-middle rule covers readable elements only: decoration may use the full height like the reference.

## 7. Close
Report in a few lines: where the card is, the style in one sentence, the signature moves, what brand overrides, what could
not be copied (real footage, a 3D shot, an exact font) and, if made, the proof render path. The next skill in the plan is
whatever ad-router said (usually video-ad → shot-planner).

## When something goes wrong
- **Download fails:** ask for the file (phone screen recording is fine).
- **Sheets black at the start:** the video opens on black; `--from` a later second.
- **`cuts` finds almost nothing but sheets change:** soft changes; `node style.mjs cuts --threshold 0.15`.
- **Snap shows black / nothing moves:** open `example/index.html` in a browser, read the console.
- **Render fails first time:** `node style.mjs check --fix` (render browser missing), try again.
- **Font won't show:** only the listed fonts work by name; otherwise a font file in `example/assets/fonts/` + `@font-face`.
