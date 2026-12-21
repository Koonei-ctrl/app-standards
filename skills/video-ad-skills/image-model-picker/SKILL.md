---
name: image-model-picker
description: Pick the right Higgsfield image model for the job instead of always using one - photoreal people, stylized/3D/cartoon characters, multi-reference group scenes, precise edits, text/typography, product/materials, cheap drafts, upscales and outpaints. Use before any image generation in any skill (cast-lineup, location-plate, ensemble-master, camera-angle, video-ad frames) and whenever the user asks which model to use.
---

# Image model picker

No single model is best. Pick by the job, draft cheap, and only pay for the strong model on the frame you keep.
Prices are Higgsfield credits per image at 2K 16:9, quoted 2026-11-27. They change: re-quote with `estimate_image_cost` before a batch.

## 1. Pick by job

| Job | First choice | Why | Alternative |
|---|---|---|---|
| Realistic person from text: casting, candid phone selfie, UGC face, natural skin | **`soul_2`** (1.5k or 2k, General moodboard), ~0.12-1 credit | User's pick (2026-11-27): Soul 2.0 gives the most real "smartphone candid" look. Prompt style: "Natural smartphone photo, head and shoulders, of a <age> <origin> <woman/man> with <hair>, <expression>, natural skin texture, minimal makeup, <clothes>, soft daylight at home, plain <colour> wall, looking at camera, authentic candid photo" | `gpt_image_2_6` candid-selfie prompt. Never Nano Banana for photoreal ("looks AI") |
| Realistic person that must stay the same across shots, edits, other angles, or combined with a room/props | `gpt_image_2_6` (Sunburst) with the Soul 2 face as reference | Soul 2 takes only ONE reference image, so it can't composite or hold a face across many refs | `soul_2` with a trained Soul ID for many solo shots of one person |
| Stylized / 3D / cartoon character: ONE new design or single image | `nano_banana_2` / `nano_banana_pro` 2.0 | Strong style range for a fresh design | `gpt_image_2_6` |
| Stylized / 3D / cartoon: new angles, several characters together, lineup + room combining | **`gpt_image_2_6`** | User's warning: Nano Banana tends to struggle across angles and when combining references. GPT Image held 10 stylized people across a master and 2 new angles in our test | `flux_3_image` (10 refs) in a bake-off |
| Group scene from several references (lineup + room) | `gpt_image_2_6` medium 4K, 2.75 | Tested: 10 people, right seats, room kept, first try. Takes up to 16 refs | `flux_3_image` (10 refs, 3.0) |
| Small precise edit of an existing frame (expression, hands, remove an object) | `gpt_image_2_6` with the frame as the reference | Sunburst = tightest edit control | `seedream_v5_pro` (2.5) for instruction edits; `ideogram_4_6_precise_edit` when a mask is needed |
| Edit refused/"nsfw" false positive | `seedream_v4_5` quality high | Already proven in video-ad | `seedream_v5_pro` |
| Readable text, labels, UI, posters, true brand colour | `gpt_image_2_6` | Higgsfield: GPT Image is best at text and precise colour | `nano_banana_pro`, `ideogram_4_6` for typography layouts |
| Product, glass, water, steam, fabric, material swaps, recolours | `seedream_v5_pro` 2.5 | Higgsfield: Seedream for detailed scenes and materials | `gpt_image_2_6` |
| Long, complex prompt with lots of layout logic | `seedream_v5_pro` | "Visual reasoning" family | `gpt_image_2_6` high (2.0) |
| Cinematic film still / concept frame | `soul_cinematic` | Film-grade look | `cinematic_studio_2_5` |
| Empty location, environment only | the same model as the cast (style match matters more than the model) | Mixing models across plate and cast shifts the style | `soul_location` for photoreal places |
| Logos, icons, vector | `recraft_v4_1` (vector) | Vector-native | `ideogram_vector`, GPT Image with `output_format: svg` |

## 2. Cheap drafting tier (explore ideas before paying)
| Model | Credits | Use for |
|---|---|---|
| `z_image` | 0.15 | Quick stylized look tests, mood, composition thumbnails. No references |
| `seedream_5_0_flash` | 0.5 | Fast drafts and edits with references (up to 10) |
| `gpt_image_2_6` low 1K | 0.75 | Same model as the final, so the look carries over |
| `nano_banana_2_lite` | 1.0 | Fast reference-based drafts at 1K |

Pattern: 2-4 drafts on a cheap model -> pick the composition -> one final on the strong model with the draft as a reference.

## 3. Free or nearly free fixes before regenerating
- More shots of the same scene: `free-coverage` (ffmpeg crops, 0 credits).
- Wider frame / different aspect: `outpaint` or `flux_2_pro_outpaint` (negative values crop for free).
- Sharper / bigger: `bytedance_image_upscale` or `topaz_image` instead of regenerating at 4K.
- Background out: `image_background_remover`.

## 4. Rules
- **Prompt before model (bake-off 2026-12-11):** the same scene-list prompt looked staged on GPT Image 2.6 and muddy on soul_2; a prompt written as a photograph (who took it, with what, three imperfections, one prop, light named, plain wall) looked real on GPT Image 2.6. Fix the prompt with the rule in `video-ad/parts/03-frames.md` before swapping models.
- **HARD RULE (user, 2026-11-28): Soul 2 = NEW person only; GPT Image = every frame after.** Cast/design the face on `soul_2`, then make EVERY other frame (master edit, second angle, shot frames, b-roll of the same person) on `gpt_image_2_6` with the Soul 2 image as reference. Never use `soul_2` with a reference to place an existing person in a new scene: on CO#-B#-H# v3 (kitchen crossword b-roll) it ignored the reference and returned a different man at a mic. For a more real b-roll look on GPT Image, prompt "candid unstaged smartphone snapshot, ordinary home light, not cinematic, no bokeh, natural pores, slight noise" instead of switching models.
- **Design vs. hold:** a model that's great at a single new image isn't always good at keeping it consistent. Split the work: design the face/character on the best "look" model (Soul 2 for realistic, Nano Banana for a fresh cartoon design), then do every angle, combination and edit on `gpt_image_2_6` with that image as the reference.
- **One style per project:** cast, location and every angle use the SAME model family, or faces and rendering drift. Change model only for a one-off job (text card, product insert, upscale).
- **Quality knob before model swap:** for GPT Image try low -> medium -> high (0.75 -> 1.75 -> 2.0) before jumping to another model.
- **Sunburst vs Flare:** `gpt_image_2_6` is Sunburst (precision, edits). `gpt_image_2_6_flare` is the fast variant for high-volume drafts; same price here, so use it only when speed matters.
- **Not sure between two?** Run a mini bake-off: the same prompt and refs on 2-3 candidates at low/1K (~2-4 credits total), pick, then make the final. Note the winner in memory for that style.
- Always check: `models_explore get <id>` for reference limits and aspect ratios before using a model for the first time.

## Sources
Higgsfield help center "Which AI model should I use?" (Aug 2026), Higgsfield Soul 2.0 vs Nano Banana Pro blog, third-party Sunburst vs Flare write-ups, the 2026-11-27 multi-character test in `mysharpemind production/TESTS/multi-char-table`.

## Pipeline contract
Follows `~/.claude/skills/ad-router/PIPELINE.md` (stages, exact file names, gates, hand-off notes). `P=~/.claude/skills/ad-router/scripts/pipeline.py`.
- No stage of its own. Record the pick once in project.json `image_model` (model + why); every frame skill reads it, so the whole ad stays in one model family.
