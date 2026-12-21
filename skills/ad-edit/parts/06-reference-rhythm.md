# ad-edit part: copy a reference ad's rhythm

Part of the ad-edit skill. When the brief or user gives a reference / winning ad, copy its **pace**, never its content, footage or music. The **look** (palette, type, motion, layout, signature moves) comes from `00_REF/style-card.md`, written by the `style-reference` skill; if a reference was given and no card exists, run `style-reference` before the EDL. Its Hand-off section lists what the EDL and the graphics must follow; brand colours and real screens win over the reference's.

1. Put the reference in `00_REF/` and run, before writing the EDL:
   `py -3 scripts/rhythm_match.py 00_REF/<ref>.mp4 --target <our length s> --skip-tail <ref outro s> --out _build/ref_rhythm.json`
2. Read the numbers: `avg_shot`, `median_shot`, `longest_shot`, `cuts_first_3s`, `punch_in_shots`, `audio_hits_per_s` (SFX/beat density), `text_on_screen_share`. Look at `_build/ref_rhythm_shots.jpg` for shot types (selfie, close-up product, screen, reaction).
3. Build the EDL to that rhythm: use `plan_for_target.starts` as a guide for cut times, then **snap every cut to the nearest phrase start of our voice** (voice timing wins over the plan). Match the punch-in count and SFX density roughly.
4. Say in the EDL approval: "reference: X shots, avg Y s, Z cuts in the hook; ours: ...".
5. After the build: `qa_edit.py final.mp4 --rhythm _build/ref_rhythm.json` warns if we are much slower.

Tested 2026-11-28 on a 35 s reference ad: 16 shots found, all real cuts on the shot sheet, median 1.4 s, 10 punch-ins, 2.7 audio hits/s.
