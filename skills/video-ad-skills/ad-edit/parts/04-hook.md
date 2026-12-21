# ad-edit part: the hook (first 3 seconds)

Part of the ad-edit skill. The first 3 s decide if anyone watches the rest; edit them before anything else and give them the most care.

## Rules
- **Frame 1 is already moving and already loud.** No fade-in, no logo, no slow push on a still. Open on a sound hit (impact/whoosh/record-scratch) or the first word at 0.0 s. Picture changes within 0.5 s.
- **3-4 cuts in the first 3 s** (shots 0.6-1.0 s), then settle into the body's rhythm. If a reference was measured, match its `cuts_first_3s`.
- **Text hook on screen from frame 1**: `hook_text.html` over the first shot. Max ~8 words, words appear on the voice, one key word highlighted, one Apple emoji at the end. Placed in the band the face isn't in (check with face_safe.py) **and inside the Meta safe middle** (block top ≥ 300 px, bottom ≤ 1248 px; `safe_zone.py box hook 300 640`): the top 14 % is Meta's profile row.
- **Open on the strongest visual**, not on context: the reaction, the surprising number, the result screen. Context comes after the viewer is hooked.
- **Punch-in on the hook word** (1.0 -> 1.15 in 6 frames) and an SFX hit under it.
- Captions do not start until the text hook leaves (never two text layers fighting).
- Hook variants (hook-variant skill) only change this 3 s block; keep the body edit identical so results compare cleanly.

## EDL
Write the hook rows first and tag them `hook` in the note column. Show them as their own mini-sheet in the EDL approval.

## Check
`qa_edit.py` FAILS if nothing changes in the first 0.5 s or the first 0.2 s is silent, and WARNS under 2 cuts in 3 s. Watch the first 3 s with sound off too: is it still clear and intriguing?
