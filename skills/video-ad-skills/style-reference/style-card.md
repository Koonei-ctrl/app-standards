# Style card: {{style name}}

**Copied from:** {{the reference: title or file name in 00_REF/, the stretch studied (0:00 to 0:45), who sent it (brief / context.md / user)}}
**For:** {{client, code CO#-B#-H#, format}}
**In one sentence:** {{what this style is, the way an editor would say it}}

## The look

- **Canvas:** {{what's behind everything: footage, a flat colour, a gradient, paper, a texture}}
- **Palette:** {{reference: background #hex, type #hex, accent #hex, second accent; which one points at things}}
  → **ours:** {{brand background / type / accent #hex from context.md or Figma; "same as reference" only if the brand has no rule}}
- **Type:** {{heavy or light, rounded or sharp, all caps or not, tight or loose tracking; closest font used, and that it is a close match}}
  → **ours:** {{brand font if any; captions stay house style (Inter Bold) unless the brief says otherwise}}
- **Shapes and surfaces:** {{cards, pills, boxes: corner radius, shadow, glow, border, texture; or none}}
- **The footage card (if the person sits in a card):** {{its exact aspect (square? 4:5?), what of the person it keeps (chest-up with hands, face only), where it sits}}
- **Drawing language of the graphics:** {{flat silhouette, outline, stroke weight, fill vs line, hand-drawn wobble or geometric; one language or several}}

## The motion

- **How things arrive:** {{slide, pop, scale, type-on, mask wipe; seconds; the ease (snappy, bouncy, smooth)}}
- **How things live while on screen:** {{what keeps moving after the entrance: a figure vibrating, a ring rolling, a plane flying, a slow drift; "nothing" is a finding too. Our rule: no graphic frozen over 2 s}}
- **The recurring motif:** {{one object that returns in every scene and carries the story (a ring that travels left, a seedling that becomes a tree); where it sits and how it moves between scenes; or "none"}}
- **How things leave:** {{cut away, fade, slide out; seconds}}
- **The camera:** {{punch-ins, slow push, whip, shake, still}}
- **Between shots:** {{hard cuts, flashes, whips, zooms through; what we keep (defaults: hard cuts, zoom-through into UI, crossfade only into the outro)}}

## The rhythm

- **Pace:** {{cuts a minute, average shot, longest hold}} (from `study/cuts.json`; agrees with `_build/ref_rhythm.json`)
- **The first 3 seconds:** {{what happens before the viewer can scroll: text, cut count, sound}}
- **How long a graphic stays up:** {{seconds}}
- **How busy:** {{one thing on screen at a time, or layers stacked}}

## The layout

- **Where things sit:** {{as shares of the frame: centred, lower third, left 40 %; margins from the edge; inside Meta's safe middle y 285–1248 or not}}
- **Size of the main type:** {{as a share of the frame height}}
- **Size of the graphics:** {{icons and inserts as a share of the frame WIDTH (the reference's icons are often 30-40 %; drawn small they read as clipart); how much of the frame is empty, and where}}
- **Safe middle:** {{what sits outside Meta's safe middle (y 285-1248). Our rule applies to READABLE elements (captions, labels, prices, CTA, logo). Decoration (icons, lines, texture) may use the full height like the reference; say which is which}}
- **The person:** {{full frame, small in a corner, cut out on a background, beside the graphics; or no person at all; mouth height vs caption line}}
- **Screens and product:** {{where the phone/app sits, how big, straight or tilted, how it is revealed}}
- **Captions:** {{present or not; words per line, highlight colour, pill or plain, position; → ours: house style + any brand colour}}

## Signature moves (three at most)

1. **{{name}}:** {{what it looks like, when it fires (on a number, a list, a name...), how it moves, seconds in and out}}
2. **{{name}}:** {{...}}
3. **{{name}}:** {{...}}

## What this editor never does

{{the things this style avoids, seen across the stretch: no captions, never more than one colour, nothing slow...}}

## Not copied, and why

{{real footage, a 3D shot, an exact font, music under the voice (defaults item 18), anything that breaks the safe middle}}

## Hand-off (what each skill takes from this card)

- **shot-planner:** {{average shot s, cuts in the hook, shot sizes that recur (selfie / close product / screen / reaction), where the person sits}}
- **video-ad frames:** {{framing, head room, where the screen sits, how much air around the product}}
- **ad-edit:** {{palette as ours, type, entrance/exit timings and eases, transitions, the 2–3 signature moves and which template each maps to; proof HTML at 00_REF/style_study/example/index.html if made}}
- **captions:** {{position, highlight, pill or plain, max words}}
- **effects-picker:** {{which of the 51 effects the reference uses, if any; "none" if the style is clean}}

## Compare (after the first edit)
{{`compare.py` sheet: reference frames over ours, same count. Judge as a viewer: same card shape? graphics the same share of the frame? same amount of empty space? does something move every 2 s? is the motif there? captions on every state? One line per miss, and the fix. Delivered only when the sheet passes.}}
