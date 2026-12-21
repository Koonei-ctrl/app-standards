# Shot-planner rules (vertical 9:16 paid ads)

## Shot sizes (tag -> what it is -> edit length on screen)
| Tag | Size | Use for | Edit length |
|---|---|---|---|
| `ECU` | extreme close-up (eyes, mouth, hands on phone) | panic, realisation, a detail that matters | 0.6-1.6 s |
| `CU` | head and shoulders, face fills ~45% of width | emotion, reaction, the key line | 1.0-2.5 s |
| `MCU` | chest up | talking, presenting, CTA, lip-sync | 1.5-3.2 s |
| `MS` | waist up / seated | action with hands, two people interacting | 1.8-3.5 s |
| `WS` | full body + room | establishing a place, group, comedy staging | 1.5-3.0 s (establishing <= 2.2) |
| `INS` | insert: app screen, object, calendar | proof, product | 1.5-3.0 s |

In the **hook (first 3 s)** every shot is <= 1.4 s and the first frame is a CU/MCU or a WS with ONE clear readable action, never a busy wide where the lead is small.

## Angles (tag -> feeling)
| Tag | Angle | Feeling it gives | Use on |
|---|---|---|---|
| `EYE` | eye level | neutral, honest | default, narration, CTA |
| `LOW` | camera below the eyes looking up | power, pride, confidence, victory | proud smirk, payoff, the boss being imposing |
| `HIGH` | camera above looking down | small, vulnerable, embarrassed, overwhelmed | cringe, failure, being stared at |
| `OTS` | over the shoulder | connection, what she sees | looking at the boss, at a screen, at the client |
| `POV` | what the character sees | involvement | phone/laptop (screen out of focus or real app screen insert) |
| `DUTCH` | tilted 8-15 deg | panic, things going wrong | the freeze, the blank mind |
| `TOP` | straight down | montage, desk, hands | sticky note, calendar, phone in hands |

## Emotion -> default choice (override when the story needs it)
| Beat / tone tag in the script | Size | Angle | Move |
|---|---|---|---|
| proud, confident, satisfied | MCU / MS | LOW | slow push-in |
| embarrassed, cringing, mortified | CU / MS | HIGH | static, or slow pull-out (she gets smaller) |
| panic, frozen, blank | ECU | DUTCH or EYE | snap zoom / static |
| curious, focused | CU / MCU | EYE / OTS | slow push-in |
| frustrated, sceptical | CU | EYE | static |
| reveal, result, discovery | CU -> INS | EYE / POV | push-in |
| montage, routine | MS / TOP / INS | mixed | small handheld drift |
| knowing, CTA to camera | MCU | EYE, eyes on lens | very slow push-in |
| fast talker, energy | MCU walking | EYE / LOW | tracking backwards |

## Cutting rules (checked by plan_shots.py)
1. **Size or angle must change at every cut** inside a scene (no jump cut): change size by >= 1 step (WS->MS->MCU->CU->ECU) or change angle tag.
2. **Never 3 shots in a row of the same size** anywhere.
3. **New location -> orient first:** the first shot in a new place is WS, or OTS/MS with the room clearly visible. A CU may open only if the next shot is a WS (deliberate reveal).
4. **180-degree line:** in a two-person scene each person keeps their screen side (`L`/`R`) across shots, unless a WS shows the camera crossing.
5. **Variety:** no size above 40% of all shots; every emotional scene has at least one CU or ECU.
6. **Lip-sync shots are MCU or CU**, face >= 25% of frame width, mouth unobstructed.
7. **Length follows the voice:** shots in a line share the line's speech time; a cut lands on a phrase start. Silent acting beats (freeze, reaction, walk-away) get their own time from the brief, 0.8-2.0 s.
8. **Average shot 1.6-2.6 s** for storytime / b-roll ads; a talking head may hold up to 4 s if the face keeps changing.
9. **Clip length to generate = edit length + 1.0 s handles (0.5 head, 0.5 tail), minimum 4 s** (Seedance minimum). Several short shots from ONE location and setup can come from one longer clip only if the camera doesn't move between them.
10. **Meta safe area starts here (10 Dec 2026):** on any shot that will carry captions, frame the speaker so the mouth sits above y 1050 of 1920 (head in the upper-middle, not low in frame); a readable screen (phone, laptop, report, note) sits inside y 285–1248 px, x 65–1015 px. Mark such shots `INS`/`screen` in `shows` so frames and the edit keep them there.

## Moves (what to ask the video model for)
`static`, `push-in` (slow, 5-10%), `pull-out`, `snap-zoom` (fast punch on a word), `track-back` (walking towards camera), `pan-L/R`, `handheld` (small drift, montage), `orbit` (avoid: faces drift). One move per clip. Dialogue / lip-sync: static or slow push only.
