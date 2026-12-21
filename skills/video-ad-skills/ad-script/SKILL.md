---
name: ad-script
description: Write the spoken script of a paid 9:16 ad when the brief has none - from the client's context.md (claims, pricing, tone, glossary), the real product screens (Figma), the style card of the reference (speech shape, pace, caption rhythm) and the viewer's AWARENESS STAGE (unaware, problem-aware, solution-aware, product-aware, most-aware). Writes 02_AUDIO/script.tsv with the key words marked for captions, three hook options, a compliance check of every line against context.md, and the runtime at speaking pace; stops for approval before the voice. Use when a brief, a reference-only request or "write the script / write the vocals / write the VO" arrives without locked wording, and for a new angle or awareness stage on an existing product.
---

# Ad script: context + screens + style card + awareness stage -> approved script

Where it sits: after `style-reference` (if there is a reference) and the brief, before `video-ad` part 02 (voice). Pipeline stage
`script`. It never runs when the brief brings locked wording: then the words are the client's and only the compliance check runs.

## 1. Inputs (all four, in this order)
1. **context.md / client memory**: the product in one paragraph, message pillars, allowed claims, banned claims, demo content never
   to use, pricing rules, tone (do / don't table), glossary and spellings, language. Nothing in the script may come from outside
   the allowed list.
2. **Real screens** (`00_REF/screens/`, Figma): the product moments the script may point at. A line about a feature exists only
   if a screen of it exists or the brief promises one.
3. **The style card** (`00_REF/style-card.md`, if there is a reference): the shape of the speech. Read "The rhythm", "Captions"
   and the hand-off: how long the hook is, how many words a caption carries, sentence length, where the key words fall, total
   length. A reference with 2-4 word captions needs a script written in short clauses with one concept word each.
4. **Awareness stage** (brief, or ask in the one-message questions). It changes the script more than anything else:

| Stage | The viewer | The script opens with | The body is | The close is |
|---|---|---|---|---|
| unaware | does not know they have the problem | a recognisable moment or story, never the product | the problem made visible, the product late | a soft next step |
| problem-aware | knows the problem, not that a fix exists | the problem named in their words | the mechanism: how it works, step by step | try it |
| solution-aware | knows fixes exist, not this one | the category, then the difference | why this one: the 2-3 things others lack | the CTA |
| product-aware | knows this product, has not bought | the doubt, named | proof: screens, numbers, a demo moment | the offer |
| most-aware | wants it, needs a reason now | the offer or price in the first line | one reminder of the value | the CTA with the price rule |

Also from the brief: angle, format, length target, language, CTA wording, outro, whether a price may be said, and the style
mode (`style_reference.mode` in project.json): **ditto** = write to the reference's move-by-move speech shape and length;
**adapted** = keep its pace and caption rhythm, free structure; **free** = the stage and angle decide everything.

## 2. Write `_build/script_draft.md`
One block per line, in film order. Each line is one shot and one beat (video-ad: one line = one shot = one clip):
```
## 01_hook   [stage: problem-aware, beat: the problem in their words]
You have a BOX of old photos, and nobody knows who's in them. That's fixable in TWO MINUTES.
why: the viewer recognises the box before they hear a product name
screen: none (full frame)
```
Rules:
- Key words in CAPS: the one concept word per caption card (the captions skill and the board template colour them). Never a
  function word. One or two per line.
- Hook: 5-22 words, works muted, names something the first frame can show, matches the stage's opening. Write THREE hooks
  (H1, H2, H3) with the same body; H1 goes in the script, the others to `_build/hooks.md` for `hook-variant`.
- Sentences 6-14 words, spoken register, "you" and "your"; one claim per line; every claim from the allowed list; pricing
  only with its rule (after-trial price visible wherever the trial is mentioned, billing period as the client words it).
- Brand name spelled as the glossary says; add the TTS respelling to the draft if the voice says it wrong (`Radichayo`-style),
  the script keeps the real spelling.
- Point at the screen when one is on screen ("look at this", "this is...") and name the screen file in `screen:`.
- Length: words / 2.6 = seconds; the style card's length wins over the brief's wish, and say so when they differ.
- The outro is not a line; it is the card at the end. The CTA is the last spoken line.

## 3. Check it
```bash
python3 ~/.claude/skills/ad-script/scripts/script_check.py <project> [--context 00_REF/context.md] [--wpm 156]
```
It converts the draft to `02_AUDIO/script.tsv` (`slug<TAB>speaker<TAB>text`, CAPS lowered, respellings applied to a
`script_tts.tsv` copy), writes `_build/hooks.md`, and prints per line: words, seconds, key words, FIX for a banned-claim word
from context.md's "Never claim" / "Not for paid content" sections, a glossary misspelling, a trial price without the after-trial
price, a line over 14 words or without a key word, and the total runtime against the target. Fix every FIX; read every WARN.

## 4. Approval (one message, then stop)
Show the script as spoken lines with the key words bold, the runtime, the stage and angle, the three hooks, and the compliance
result. Wait for the user's go: wording changes here are free, after the voice they cost a take. Then
`py -3 ~/.claude/skills/ad-router/scripts/pipeline.py gate <project> script "<user's words>"`, record in `project.json`:
`"script": {"stage": "...", "angle": "...", "hooks": ["H1", "H2", "H3"], "words": N, "runtime_s": N}`.

## Pipeline contract
Follows `~/.claude/skills/ad-router/PIPELINE.md`. **Stage:** script (between brief and voice). **Reads:** brief, context.md /
client memory, `00_REF/screens/`, `00_REF/style-card.md`. **Writes:** `_build/script_draft.md`, `_build/hooks.md`,
`02_AUDIO/script.tsv`, `02_AUDIO/script_tts.tsv`, `script` in `project.json`. **Gate:** the user approved the script.
**Notes:** `--for captions` with the key words and any respelling; `--for shot-planner` with the screen named per line.
