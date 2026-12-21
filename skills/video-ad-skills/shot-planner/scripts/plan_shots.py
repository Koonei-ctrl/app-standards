"""Time a shot plan from the real voice files and check the cutting rules.
Usage: py -3 plan_shots.py <project> [--plan _build/shotplan.tsv] [--handles 1.0] [--min-clip 4] [--cost-per-s 3]
       [--lipsync 04a,10a] [--gap 0.25]
shotplan.tsv columns: shot line size angle move side weight beat [location] note  (tab separated, header row)
  line = voice slug in 02_AUDIO/<slug>.mp3 ('-' = silent shot); weight = share of the line; beat = extra silent seconds.
  size can be a push 'MCU>CU' (one clip, the camera moves between sizes). move 'still' (flash still with a Ken Burns
  push, <= 1.0 s), 'freeze' (freeze frame of the previous shot, not a cut) or 'reuse' (cut from another shot's clip,
  note says which) generate no clip. INS (app screens, real UI) is animated in the edit: no clip. A note containing 'montage' skips the orient-first rule.
  location: optional; when missing it is taken from the note's first word in [brackets], else carried from the previous row.
Speech length per line = first to last sound above -40 dB in the picked voice file (not the file length).
Writes _build/shotplan_timed.tsv and _build/shotplan_report.txt. Exit 1 if any FIX."""
import argparse, os, subprocess, math, numpy as np, re, collections

SIZES = ["WS", "MS", "MCU", "CU", "ECU"]
RANGE = {"ECU": (0.6, 1.6), "CU": (1.0, 2.5), "MCU": (1.5, 3.2), "MS": (1.8, 3.5), "WS": (1.5, 3.0), "INS": (1.5, 3.0)}
EMO = {"proud", "embarrassed", "cringing", "mortified", "frustrated", "amused", "satisfied", "curious", "quietly", "knowing"}

def speech_len(path):
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
    if not len(x): return 0.0
    e = np.array([np.sqrt((x[i:i + 320] ** 2).mean()) for i in range(0, len(x) - 320, 160)]) + 1e-9
    on = np.where(20 * np.log10(e) > -40)[0]
    return float((on[-1] - on[0]) * 0.01) if len(on) else 0.0

ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--plan", default="_build/shotplan.tsv")
ap.add_argument("--handles", type=float, default=1.0); ap.add_argument("--min-clip", type=float, default=4.0)
ap.add_argument("--cost-per-s", type=float, default=3.0); ap.add_argument("--lipsync", default="")
ap.add_argument("--gap", type=float, default=0.25, help="pause kept between voice lines in the edit")
A = ap.parse_args(); P = A.project
rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(P, A.plan), encoding="utf-8") if l.strip()]
head, rows = rows[0], rows[1:]
R = [dict(zip(head, r + [""] * (len(head) - len(r)))) for r in rows]
lip = set(filter(None, A.lipsync.split(",")))
tones = {}
sc = os.path.join(P, "02_AUDIO", "script.tsv")
if os.path.exists(sc):
    for l in open(sc, encoding="utf-8"):
        c = l.rstrip("\n").split("\t"); m = re.match(r"\[(\w+)", c[-1]); tones[c[0]] = m.group(1).lower() if m else ""
L = {}
for r in R:
    ln = r["line"]
    if ln != "-" and ln not in L:
        f = os.path.join(P, "02_AUDIO", ln + ".mp3"); L[ln] = speech_len(f) if os.path.exists(f) else None
wsum = collections.Counter()
for r in R:
    if r["line"] != "-": wsum[r["line"]] += float(r.get("weight") or 1)
fix, warn = [], []
t = 0.0; prev_line = None; loc = None
for i, r in enumerate(R):
    ln = r["line"]; w = float(r.get("weight") or 1); beat = float(r.get("beat") or 0)
    if ln != "-" and L.get(ln) is None: fix.append(f"{r['shot']}: no voice file 02_AUDIO/{ln}.mp3"); L[ln] = 0
    if ln != "-" and ln != prev_line and prev_line is not None: t += A.gap
    speech = (L[ln] * w / wsum[ln]) if ln != "-" else 0.0
    r["edit_s"] = round(speech + beat, 2); r["start"] = round(t, 2); t += r["edit_s"]
    r["clip_s"] = 0 if (r["move"] in ("still", "reuse", "freeze") or r["size"] == "INS") else int(max(A.min_clip, math.ceil(r["edit_s"] + A.handles)))
    m = re.match(r"\[([^\]]+)\]", r.get("note", "")); loc = r.get("location") or (m.group(1) if m else loc); r["loc"] = loc
    prev_line = ln if ln != "-" else prev_line
total = t
def first(z): return z.split(">")[0]
def last(z): return z.split(">")[-1]
seen = set()
for i, r in enumerate(R):
    s, a, sz = r["shot"], r["angle"], r["size"]
    if ">" in sz:
        a0, b0 = RANGE.get(first(sz), (0.8, 3.5)), RANGE.get(last(sz), (0.8, 3.5)); lo, hi = min(a0[0], b0[0]), a0[1] + 1.5
    else: lo, hi = RANGE.get(sz, (0.8, 3.5))
    if r["move"] in ("still", "freeze"): lo, hi = 0.4, 1.0
    if r["start"] < 3.0: lo = min(lo, 0.5)   # hook: the 1.4 s cap wins over the size minimum
    if r["start"] < 3.0 and r["edit_s"] > 1.4: fix.append(f"{s}: hook shot {r['edit_s']}s > 1.4s - split it or cut tighter")
    elif r["edit_s"] < lo - 0.05 or r["edit_s"] > hi + 0.05:
        (fix if r["edit_s"] > hi + 1.0 or r["edit_s"] < lo - 0.4 else warn).append(f"{s}: {sz} for {r['edit_s']}s (range {lo}-{hi}s) - change weight/beat or split")
    if s in lip and first(sz) not in ("MCU", "CU"): fix.append(f"{s}: lip-sync shot is {sz}; use MCU or CU")
    if i:
        p = R[i - 1]
        if p["loc"] == r["loc"] and last(p["size"]) == first(sz) and p["angle"] == a and r["move"] not in ("reuse", "freeze"): fix.append(f"{p['shot']}->{s}: jump cut (same size {sz} and angle {a}) - change one")
        if p["loc"] == r["loc"] and r["side"] in "LR" and p["side"] in "LR" and r["side"] != p["side"] and "cross" not in r.get("note", ""):
            fix.append(f"{p['shot']}->{s}: 180-degree flip ({p['side']}->{r['side']})")
        if p["loc"] != r["loc"] and r["loc"] not in seen and "montage" not in r.get("note", ""):
            nxt = R[i + 1]["size"] if i + 1 < len(R) else ""
            if first(sz) not in ("WS", "MS") and a != "OTS" and first(nxt) != "WS": fix.append(f"{s}: new location '{r['loc']}' opens on {sz} with no wide after it - orient the viewer")
    seen.add(r["loc"])
    if i >= 2 and "freeze" not in (R[i - 1]["move"], r["move"]) and last(R[i - 2]["size"]) == first(R[i - 1]["size"]) == first(sz) and last(R[i - 1]["size"]) == first(sz): fix.append(f"{R[i-2]['shot']},{R[i-1]['shot']},{s}: 3 {sz} in a row")
cnt = collections.Counter(first(r["size"]) for r in R)
for k, v in cnt.items():
    if v / len(R) > 0.4: warn.append(f"{k} is {v}/{len(R)} shots (>40%) - vary sizes")
ang = collections.Counter(r["angle"] for r in R)
if ang.get("EYE", 0) / len(R) > 0.7: warn.append(f"EYE level on {ang['EYE']}/{len(R)} shots - use LOW/HIGH/OTS for the emotional beats")
for ln in L:
    if tones.get(ln) in EMO and not any(r["line"] == ln and ({"CU", "ECU"} & set(r["size"].split(">"))) for r in R):
        warn.append(f"line {ln} [{tones[ln]}] has no CU/ECU")
avg = total / len(R)
if not 1.6 <= avg <= 2.6: warn.append(f"average shot {avg:.2f}s (aim 1.6-2.6s)")
clip_total = sum(r["clip_s"] for r in R)
out = [f"{'shot':<6}{'line':<18}{'size':<5}{'angle':<6}{'move':<10}{'start':>6}{'edit':>6}{'clip':>5}  note"]
for r in R: out.append(f"{r['shot']:<6}{r['line']:<18}{r['size']:<5}{r['angle']:<6}{r['move']:<10}{r['start']:6.2f}{r['edit_s']:6.2f}{r['clip_s']:5d}  {r.get('note','')[:60]}")
out.append(f"\nshots {len(R)}  body {total:.1f}s  avg shot {avg:.2f}s  sizes {dict(cnt)}  angles {dict(ang)}")
out.append(f"clips to generate {clip_total}s  -> ~{clip_total * A.cost_per_s:.0f} credits at {A.cost_per_s}/s")
out += ["FIX: " + f for f in fix] + ["WARN: " + w for w in warn]
rep = "\n".join(out); print(rep)
os.makedirs(os.path.join(P, "_build"), exist_ok=True)
open(os.path.join(P, "_build", "shotplan_report.txt"), "w", encoding="utf-8").write(rep)
cols = head + ["start", "edit_s", "clip_s"]
open(os.path.join(P, "_build", "shotplan_timed.tsv"), "w", encoding="utf-8").write(
    "\t".join(cols) + "\n" + "".join("\t".join(str(r.get(c, "")) for c in cols) + "\n" for r in R))
raise SystemExit(1 if fix else 0)
