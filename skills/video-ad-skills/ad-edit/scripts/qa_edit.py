"""QA a finished edit: contact sheet every 0.5 s, longest static stretch, black frames, durations, loudness,
plus HOOK checks on the first 3 s and an optional pace comparison with a reference ad.
Usage: py -3 qa_edit.py final.mp4 [--body-end S] [--rhythm _build/ref_rhythm.json]
  --body-end: static/pace checks stop there, so the outro is ignored.
  --rhythm:   rhythm.json from rhythm_match.py; warns if our shots are much longer than the reference's.
Hook checks: picture changes within 0.5 s (FAIL), sound in the first 0.2 s (FAIL), >= 2 cuts in 3 s (WARN).
Writes <final>_QA_SHEET.jpg. Exit 1 on any FAIL."""
import argparse, subprocess, re, json, numpy as np, cv2, os

ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--body-end", type=float)
ap.add_argument("--rhythm"); A = ap.parse_args()
pr = lambda e: subprocess.run(["ffprobe", "-v", "error"] + e + [A.video], capture_output=True, text=True).stdout
vd = float(pr(["-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0"]).strip() or 0)
ad = float(pr(["-select_streams", "a:0", "-show_entries", "stream=duration", "-of", "csv=p=0"]).strip() or 0)
fails, warns = [], []
if abs(vd - ad) > 0.15: fails.append(f"video {vd:.2f}s vs audio {ad:.2f}s")

cap = cv2.VideoCapture(A.video); fps = cap.get(cv2.CAP_PROP_FPS); prev = None; still = 0.0; worst = (0, 0); i = 0; black = 0
first_change = None; cuts = []
end = A.body_end or vd
while True:
    ok, f = cap.read()
    if not ok: break
    t = i / fps; i += 1
    if t > end: break
    g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (90, 160)).astype(np.float32)
    if g.mean() < 8: black += 1
    if prev is not None:
        d = np.abs(g - prev).mean()
        if first_change is None and d > 2.0: first_change = t
        if d > 18 and (not cuts or t - cuts[-1] > 0.25): cuts.append(t)
        still = still + 1 / fps if d < 0.6 else 0.0
        if still > worst[0]: worst = (still, t)
    prev = g
print(f"longest static stretch {worst[0]:.2f}s ending at {worst[1]:.2f}s")
if worst[0] > 2.0: fails.append(f"static {worst[0]:.1f}s at {worst[1]:.1f}s")
if black > 2: fails.append(f"{black} black frames")

# --- hook: first 3 seconds ---
hook_cuts = [c for c in cuts if c <= 3.0]
fc = f"{first_change:.2f}s" if first_change is not None else "never"
print(f"hook: first visible change at {fc}, {len(hook_cuts)} cut(s) in the first 3 s")
if first_change is None or first_change > 0.5: fails.append("hook: nothing changes in the first 0.5 s")
if len(hook_cuts) < 2: warns.append(f"hook: only {len(hook_cuts)} cut(s) in the first 3 s (aim 3-4)")
pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", A.video, "-t", "0.2", "-ac", "1", "-ar", "16000",
                      "-f", "s16le", "-"], capture_output=True).stdout
x = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
if len(x) and 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9) < -40:
    fails.append("hook: silent first 0.2 s (open on a sound hit or the first word)")

# --- pace vs reference ---
if cuts:
    avg = end / (len(cuts) + 1); print(f"average shot length {avg:.2f}s ({len(cuts)} cuts)")
    if A.rhythm:
        R = json.load(open(A.rhythm, encoding="utf-8"))
        print(f"reference: average shot {R['avg_shot']:.2f}s, {R['cuts_first_3s']} cuts in first 3 s")
        if avg > R["avg_shot"] * 1.35: warns.append(f"pace: {avg:.2f}s per shot vs reference {R['avg_shot']:.2f}s - cut faster")
        if len(hook_cuts) + 1 < R["cuts_first_3s"]: warns.append(f"hook pace: {len(hook_cuts)} cuts vs reference {R['cuts_first_3s']}")

lo = subprocess.run(["ffmpeg", "-i", A.video, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
m = re.findall(r"I:\s+(-?[\d.]+) LUFS", lo); I = float(m[-1]) if m else 0
print(f"loudness {I} LUFS")
if abs(I + 14) > 1.0: fails.append(f"loudness {I}")
sheet = os.path.splitext(A.video)[0] + "_QA_SHEET.jpg"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", A.video, "-vf", "fps=2,scale=160:-1,tile=12x8", "-frames:v", "1", sheet])
print("sheet", sheet)
for w in warns: print("WARN:", w)
print("FAIL: " + "; ".join(fails) if fails else "PASS (now look at the sheet)")
raise SystemExit(1 if fails else 0)
