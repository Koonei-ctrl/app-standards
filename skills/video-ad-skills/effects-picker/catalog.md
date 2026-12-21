# Effect catalog by ad purpose

Source: the `effects` skill (51 effects, `~/.claude/skills/effects/SKILL.md`, which lists every option). Grouped here by **what the moment in the ad needs**. All effects need a **visible face** (talking-head or selfie shot), not b-roll or full-screen UI.

**Brand fit**
- **OK**: neutral look, fine for any client ad.
- **SOCIAL**: copies Instagram/iPhone/iMessage UI. Use only when the format is social/UGC-native (LO-FI, selfie, storytime) or the brief asks for it.
- **SET TEXT**: the default text says "Claude" or "EFFECTS". Always pass your own `text`, `item` or `name`, or don't use it.
- **NO**: never in client ads (adds an "Edited by Claude" badge, or Claude is the content).
- **IMG**: needs a folder of images/clips (`images=`); skip it if the project has none.

## 1. Hook / stop the scroll (0-3 s)
| fx | Why it works | Fit | Dur |
|---|---|---|---|
| `locked-on` | brackets snap onto the face, camera follows: "look at THIS person" | OK | 1.5-2.5 |
| `backdrop-word` | giant word drops in behind the head: the topic in one word | OK | 2-3 |
| `spotlight` (+`look=sparkle` = glitter-spotlight) | lights die, the speaker glows: drama, secret, confession | OK | 2-3 |
| `huge-strike` | huge word, then crossed out: myth-busting (the false belief, then struck) | OK | 1.5-2.5 |
| `reject-stamp` | red stamp slams: "WRONG", "STOP", "MYTH" | OK | 1-1.5 |
| `red-collage` | B&W + giant red word + 3 lines slam: bold, editorial claim | OK | 2.5-3.5 |
| `rabbit-hole` | frame tunnels into itself: "down the rabbit hole", curiosity | OK | 1.5-2 |
| `pause-point` | freeze + hand-drawn arrow at the speaker: "this is me before..." | OK | 1.5-2.5 |
| `crayon-write` | crayon writes the word behind the head: playful, handmade | OK | 2-3 |

## 2. Emphasis on one word / punchline
| fx | Why | Fit | Dur |
|---|---|---|---|
| `lean-in` | fast punch-in on the word | OK | 0.8-1.5 |
| `slow-push` | slow cinematic push, background blurs: emotional, serious line | OK | 2.5-4 |
| `headline-box` | punch-in + 2-line headline, 2nd line boxed | OK | 2-3 |
| `tape-label` | yellow tape with the line on the chest | OK | 2-3 |
| `select-resize` | selection box grabs a number above the head and drags it bigger ("2X") | OK | 1.5-2.5 |
| `scribble` | marker doodles around the speaker | OK | 2-3 |
| `led-sign` | lights drop, LED sign types the line | OK | 2.5-3.5 |

## 3. Numbers / proof / results
| fx | Why | Fit | Dur |
|---|---|---|---|
| `liquid-glass-graph` (+`look=bento`) | glass card, graph climbs, number counts up (`from`,`to`) | OK | 2.5-3.5 |
| `over-the-shoulder-zoom` | two corner pushes, two related graphs: "before X, now Y" in numbers | OK | 4-6 |
| `select-resize` | one number made bigger | OK | 1.5-2.5 |
| `countdown-flip` | 3-2-1 flip clock: timer, "in 3 minutes" | OK | 2-3 |
| `headline-wall` | headlines pile behind the head, then a total pops | OK (own headlines only) | 3-4 |
| `profile-wall` | reels grid fills the wall, counter ticks | IMG | 3-4 |

## 4. Lists / steps / how it works
| fx | Why | Fit | Dur |
|---|---|---|---|
| `todo` | checklist beside the head ticks off on given seconds (`ticks`) | OK | 3-5 |
| `checklist` | task list under the chin, each step spins then ticks | SET TEXT (title) | 3-5 |
| `apple-toggles` | iPhone settings switches flip on one per line | SOCIAL | 3-4 |
| `the-bill` | instructions print like a receipt above the head | OK | 3-4 |
| `lineup` | numbered tiles fan out above the head: "3 types of..." | OK | 2-3 |
| `tier-list` | tier list, an item flies into S tier | SET TEXT (item, others) | 3-4 |
| `wave-trim` | silence trims away from a waveform: "cut the noise" metaphor | OK | 2-3 |

## 5. Before / after / transformation
| fx | Why | Fit | Dur |
|---|---|---|---|
| `swipe` | before/after slider across the speaker (`grade` = after look) | OK | 2-3 |
| `moody` | colour grade (`moody`,`bw`,`warm`,`cool`,`pop`): the "before" mood | OK | any |
| `dot-reveal` | shot builds out of glowing dots: reveal, "the new you" | OK | 1.5-2.5 |
| `split-headline` | headline card pushes the speaker to the bottom half | OK | 3-4 |
| `cover-star` (+`look=editorial`) | speaker becomes a magazine cover: success, status | OK | 2.5-3.5 |

## 6. Social proof / messages / community
| fx | Why | Fit | Dur |
|---|---|---|---|
| `messages` | iMessage notifications stack up: friends reacting, results arriving | SOCIAL | 3-4 |
| `comment-box` | Instagram comment bar types and posts | SOCIAL + SET TEXT | 2-3 |
| `tap` | Follow button flips to Following | SOCIAL | 1.5-2 |
| `pastel-word` | lavender room, giant word, profile card gets followed | SOCIAL | 3 |
| `reel-frame` | video shrinks into a reel card | SOCIAL | 2-3 |
| `place-in-grid` | speaker shrinks into a 3x3 profile grid with view counts | SOCIAL + IMG | 3-4 |
| `noise`, `orbit`, `carousel-spin`, `phone-fan`, `fan-build`, `check-pills`, `broll-split` | reels/covers around the speaker: creator/content topics | IMG (mostly creator ads, rarely ours) | 2-4 |

## 7. Tech / editing / AI topics (rarely for our clients)
`timeline` (editing timeline + REC), `shortcut-rain` (keyboard keys), `uninstall` (glitch bar), `match-cut` (SET TEXT: news pages on one word). `glass-widgets` is **NO** by default ("Edited by Claude" pill); use it only if the user removes the pill first.

## Picking by ad angle (any brand; the examples are placeholders)
| Angle / line type | First choice | Alternatives |
|---|---|---|
| Curiosity hook ("Your <thing> is better than you think") | `backdrop-word` (the topic word) | `locked-on`, `spotlight` |
| Myth-busting ("<thing> can't change") | `huge-strike` | `reject-stamp` |
| Confession / storytime ("I never told anyone...") | `spotlight` | `slow-push`, `pause-point` |
| Score / stat ("top 12%", "from 95 to 118") | `liquid-glass-graph` | `select-resize`, `over-the-shoulder-zoom` |
| Steps ("3 exercises a day") | `todo` | `lineup`, `the-bill` |
| Timer / speed ("in 5 minutes") | `countdown-flip` | `lean-in` |
| Transformation ("after 30 days") | `swipe` | `dot-reveal`, `cover-star` |
| Friends reacting / social | `messages` (social formats only) | `tap` |
| Punchline / CTA word | `lean-in` | `headline-box`, `tape-label` |
