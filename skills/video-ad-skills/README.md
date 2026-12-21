<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo-dark.svg">
    <img src="docs/logo.svg" alt="Video Ads Skill" width="720">
  </picture>
</p>

<p align="center">
  <a href="#quick-start"><img alt="Claude Code" src="https://img.shields.io/badge/Claude%20Code-skills-1B1F3B?style=flat-square"></a>
  <img alt="Skills" src="https://img.shields.io/badge/skills-21-2846EB?style=flat-square">
  <img alt="Effects" src="https://img.shields.io/badge/visual%20effects-51-2846EB?style=flat-square">
  <img alt="Format" src="https://img.shields.io/badge/output-9%3A16%20%C2%B7%201080%C3%971920-5B6078?style=flat-square">
  <img alt="Private" src="https://img.shields.io/badge/repo-private-5B6078?style=flat-square">
</p>

<p align="center">
  Paid 9:16 video ads, end to end, inside Claude Code.<br>
  One pasted brief in, a captioned master and a clean master out.
</p>

---

## What it does

Paste a brief, or just a reference video. The router reads it, picks the skills, and runs them in order with an approval gate at every paid step. A reference plus the client's `context.md` and Figma screens is enough for a full ad: no script needed. Every project leaves a `project.json` behind, so a hook variant, a client fix or a translation months later starts from the same voice, master frame and clean master.

```mermaid
flowchart LR
  B([Brief]) --> R[ad-router]
  R -.->|reference video| SR[style-reference<br/>style card]
  SR -.-> S
  SR -.-> E
  R --> V[video-ad<br/>voice · frames · clips]
  V --> S[shot-planner<br/>storyboard · animatic]
  S --> V
  V --> E[ad-edit<br/>EDL · hook · graphics · SFX]
  E --> FX[effects-picker<br/>2–4 of 51 effects]
  FX --> C[captions]
  C --> D([Captioned + clean master])
  D -.-> H[hook-variant]
  D -.-> F[ad-fix]
  D -.-> L[ad-localize]
```

| Stage | Tool | What you approve |
| --- | --- | --- |
| Style | style-reference: the reference read as sheets, measured, written as a style card | the card's key lines; free |
| Script | ad-script, when the brief brings none: context + screens + style card + awareness stage | the script, free |
| Voice | ElevenLabs | one take per line, word-checked |
| Storyboard | shot-planner | a free animatic cut to the real voice |
| Frames | soul_2 casting with the photograph prompt rule, gpt-image edits, one master per scene, free crops | the contact sheet and the cost quote |
| Clips | Seedance 2.5 (lip-sync and b-roll), HeyGen (talking heads) | clips measured against the voice |
| Edit | ad-edit, effects, captions | the EDL table, the QA sheet, a real-time watch |

## Quick start

```bash
git clone https://github.com/muhammadali-koonei/Video-ads-skill.git ~/.claude/skills
bash ~/.claude/skills/effects/scripts/setup.sh     # one-time: Python 3.12 venv for the effects renderer
```

Then in Claude Code, paste a brief or say `/ad-router` and let it route. New editor? Paste the message in [`docs/ONBOARDING.md`](docs/ONBOARDING.md) and Claude does the setup.

**Keys are never in this repo.**

| Service | Where the key lives |
| --- | --- |
| ElevenLabs | `~/.config/elevenlabs/api_key` |
| HeyGen | `~/.config/heygen/api_key_2` |
| Higgsfield, HeyGen, Figma, ElevenLabs connectors | Claude connectors, no file |

**Updating**

```bash
cd ~/.claude/skills && git pull
```

A session started after the pull follows the new rules. Open sessions keep the old text until restarted. Rendered videos never change; only the process does.

## The skills

| Skill | Job | Run it when |
| --- | --- | --- |
| **ad-router** | reads `DEFAULTS.md`, then the brief, picks the chain | always, first |
| **context-saver** | a client's `context.md` into that folder's memory: client facts only, Figma links out, brief-always-wins stamped | first time in a SaaS project folder, or when the context changes |
| **style-reference** | copies the editing style of a reference video into a one-page style card: palette, type, motion, pace, layout numbers from `measure.py`, three signature moves, a hand-off per skill; `compare.py` checks our cut against the reference before delivery | a brief or a context.md comes with a video "in this style" |
| **ad-script** | writes the spoken script from context.md (claims, pricing, tone), the real screens, the style card and the viewer's awareness stage; key words marked, three hooks, compliance check, runtime; stops for approval | the brief has no locked wording, "write the script / the vocals", a new angle or stage |
| **video-ad** | voice, identity-locked frames, clips, QA | a new ad or a full new body |
| **shot-planner** | a scene block first (cast and props as Element handles, start and end state, master, cameras A/B/C), then one storyboard with a reason and a camera per shot, then a free animatic; warns when a talking scene over 8 s sits on one camera | inside video-ad, before any frame |
| **ad-edit** | EDL from the storyboard, 3-second hook, framing, product-UI graphics, transitions, SFX | every edit and re-edit |
| **effects-picker** · **effects** | pick and render 2–4 of the 51 effects on face shots | the brief names effects or says `effects: yes` |
| **captions** | house-style word-by-word captions inside Meta's safe area | after the clean master |
| **hook-variant** | H2, H3: new opening, byte-identical body | `Test variable: HOOK` |
| **ad-fix** | one word, a caption, an outro, without remaking the ad | a client comment on a delivered ad |
| **ad-localize** · **heygen-lipsync** | one ad in other languages: HeyGen lip-sync for talking heads, ElevenLabs dubbing for voiceover-only, text-only for song videos; then the hook text, outro and captions redone per language | "do the 7 languages", "make it Italian" |
| **cast-lineup** · **location-plate** · **ensemble-master** · **camera-angle** · **free-coverage** | one identity key per cast, one empty plate per location, one master per scene, then free crops; new cameras of a solo scene with Higgsfield Angles from the master (B and C at 2.5 credits each), groups by the seating-map generation | group scenes, extra angles, multi-camera talking heads |
| **image-model-picker** | which image model for the job, with a cheap bake-off when two are close | before any image generation |

## Copy a reference's style

Give the router a reference video with the brief. `style-reference` reads it as contact sheets and 12 fps bursts, measures what the eye gets wrong (card aspect and position, caption band, horizon, largest graphic as a share of the width, empty share, longest still stretch) and writes a one-page style card with exact hand-off lines for shot-planner, frames, ad-edit and captions. Brand always beats the reference: the card records the reference's colour and the brand colour that replaces it. Before delivery, `compare.py` puts reference frames over ours with both sets of numbers; a number off by more than a fifth is a miss.

ad-edit gained the first style built this way, the **board explainer**: the talking head shrinks into a rounded card over a paper board, a two-tone caption with the key word in the accent, and hand-drawn icons that pop on the spoken word along a horizon line. `board_explainer.html` draws the board from word times; `board_composite.py` scales the footage in and out of the card, swaps in a real product screen and appends the outro.

<p align="center"><img src="docs/style-reference-compare.jpg" alt="Reference reel frames above, our ad built from its style card below" width="900"></p>
<p align="center"><sub>Reference frames on top, our ad below: same card-on-a-board layout, caption and icon rhythm, none of the reference's content. The presenter is a still stand-in in this test. Template alone: <a href="docs/style-reference-sheet.jpg">style-reference-sheet.jpg</a>.</sub></p>

Casting also changed: frames are prompted as a photograph, not a scene list (who took it and with what, three imperfections, one prop, a plain wall and the light named). Same model, same cost, a real phone photo instead of a catalogue set. The rule and its proof are in `video-ad/parts/03-frames.md`.

## From a reference alone

One reference video, the client's `context.md` and the Figma screens make a complete ad. The chain is `style-reference` (the card) → `ad-script` (the words) → `video-ad` → `ad-edit` → `captions`. How close to the reference is a dial you set in the brief, from a ditto copy to full creativity:

| Mode | What is kept from the reference | What is new | Say in the brief |
| --- | --- | --- | --- |
| **Ditto** | layout, moves, cut pace, caption rhythm, the speech's move-by-move shape, length | the words, the product, the person, the brand colours | `style: ditto` |
| **Adapted** | layout, moves, pace; the speech shape only where it serves | the angle, the hook form, the story beats | `style: adapted` (default) |
| **Full creativity** | the two or three signature moves, nothing else | everything: structure, awareness stage, angle, length | `style: free` |

In every mode the content is ours: never the reference's footage, words, numbers, names, logos or people. `compare.py` shows the frames side by side before delivery, so a ditto looks like the same editor cut it and a free take still carries the signature.

## Continuity and cameras

Every shot of a scene comes from one master image, so the room, the light and the props are inherited, not re-described. Two things were added on 12 and 14 Dec:

- **The scene block** (`_build/scenes.tsv`) is the written contract: cast and props as Higgsfield Element handles (`@kitchen`, `@franco1`), the state at the scene's start and end, the master, and the cameras. The checker refuses a shot that belongs to no scene, warns when a shot names a prop the scene does not carry, and refuses a camera the scene does not list.
- **Cameras B and C** of a one-person scene are made from the master with Higgsfield Angles: one line, the camera written as an orbit plus the landmark that must come into view. In six test images the face, hair, glasses, knit and the props in frame held across a three-quarter, a high angle and a full profile. Real price through the API is 2.5 credits per image. Groups keep the seating-map generation, since Angles has no seating map.
- **Multi-camera talking heads** like the reels: a talking scene over 8 s plans at least two cameras, every shot carries its camera, and cuts between cameras land on phrase starts. The clip per camera comes either by re-filming the camera-A clip with the Angles clip twin (untested) or as its own clip from its own frame.

## The 51 effects

Rendered for free on the talking-head track, placed on the exact word from the voice. A brief names them per scene, or says `effects: yes` and the picker chooses by purpose: hook, emphasis, numbers, lists, before/after, social proof.

<p align="center"><img src="docs/effects-sheet.jpg" alt="17 of the 51 effects on one clip" width="900"></p>

```markdown
SCENE 4 - THE PHOTO
VISUAL: ...cut to Giovanna's face, hand on her chest.
EFFECT: slow-push on "È lei"
EFFECT: liquid-glass-graph on "centodiciotto" - label "Il mio QI", from 95 to 118
```

Face shots only. Never over b-roll, product screens, the text hook or the outro. Real numbers only.

## Where the rules live

| What | Where | Who changes it |
| --- | --- | --- |
| Editing defaults, production checklist, precedence | [`ad-router/DEFAULTS.md`](ad-router/DEFAULTS.md) | commit, or a pull request |
| How each step works | `<skill>/SKILL.md` and `parts/` | commit, or a pull request |
| Client facts: brand, claims, pricing, glossary, brand css | that client's folder and its memory, never this repo | the session in that folder |
| Per-project state: voice id, master frame, clean master, gates | `project.json` in the project folder | the pipeline |

**Precedence when rules disagree**

```
pasted brief  >  DEFAULTS.md (process rules)  >  client memory (client facts only)  >  the skill's own text
```

A stale client memory never beats a default. Every line in `DEFAULTS.md` carries the date and the incident it came from, and says whether a script or a person checks it.

## Repository layout

```
ad-router/        entry point · DEFAULTS.md · PIPELINE.md · pipeline + chain-test scripts
video-ad/         parts/01-05 · build_clips · check_takes · measure_lock · qa_clips
shot-planner/     storyboard.py (scenes.tsv + storyboard.tsv checks) · animatic.py · rules.md
ad-edit/          parts/01-06 · build_edit · qa_edit · face_safe · render_html · board_composite · HTML graphic templates
style-reference/  SKILL.md · style-card.md · kit (study sheets, cuts, colours) · measure.py · compare.py
ad-script/        SKILL.md · script_check.py (draft -> script.tsv, claims and glossary check, runtime, hooks)
effects/          fx.py (51 effects) · fonts · face models · setup.sh
effects-picker/   catalog.md · place_effects.py
captions/         burn_captions.py · Inter
hook-variant/  ad-fix/  ad-localize/  heygen-lipsync/
cast-lineup/  location-plate/  ensemble-master/  camera-angle/  free-coverage/  image-model-picker/
context-saver/    save_context.py
docs/             logo · effects sheet · style-reference sheet · ONBOARDING.md
```

## Contributing

1. Branch from `main`, change one thing, open a pull request.
2. A rule change goes in `DEFAULTS.md` with the date and the incident beside the line.
3. Never commit a key, a `.env`, a venv or a rendered video. `.gitignore` and `.gitattributes` enforce LF line endings and keep those out.

<p align="center"><sub>Koonei · built on Claude Code · 2026</sub></p>
