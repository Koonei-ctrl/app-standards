"""Measure the editing rhythm of a reference (winning) ad so our EDL copies its PACE - never its content.
Usage: py -3 rhythm_match.py ref.mp4 [--target 30] [--out _build/ref_rhythm.json] [--skip-tail 6]
Measures every cut (time + shot length), average/median/longest shot, cuts in the first 3 s, shots with a
punch-in/zoom, motion level per shot, audio hits per second (SFX/beat density), and a rough text-on-screen share.
Writes rhythm.json + <out>_shots.jpg (first frame of each shot, to see the shot types).
--target S also prints a cut plan scaled to S seconds: shot start times to use in edl.tsv.
--skip-tail drops the reference's own end card/outro from the measurement."""
import argparse, subprocess, json, os, numpy as np, cv2

ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--target", type=float)
ap.add_argument("--out"); ap.add_argument("--skip-tail", type=float, default=0.0); A = ap.parse_args()
cap = cv2.VideoCapture(A.video); fps = cap.get(cv2.CAP_PROP_FPS) or 30
dur = cap.get(cv2.CAP_PROP_FRAME_COUNT) / fps; end = dur - A.skip_tail
orb = cv2.ORB_create(400); bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
prev = prevh = kp0 = None; cuts = [0.0]; motion = []; zoom = []; firsts = []; texty = n = i = 0
while True:
    ok, f = cap.read()
    if not ok: break
    t = i / fps; i += 1
    if t > end: break
    small = cv2.resize(f, (180, 320)); g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    h = cv2.calcHist([cv2.cvtColor(small, cv2.COLOR_BGR2HSV)], [0, 1], None, [16, 8], [0, 180, 0, 256]); cv2.normalize(h, h)
    if prev is None:
        firsts.append(small.copy())
    else:
        hd = cv2.compareHist(prevh, h, cv2.HISTCMP_BHATTACHARYYA); d = float(np.abs(g.astype(np.float32) - prev).mean())
        if (hd > 0.45 or (hd > 0.3 and d > 25)) and t - cuts[-1] > 0.2:
            cuts.append(t); firsts.append(small.copy()); kp0 = None
        motion.append((t, d))
    if i % 3 == 0:  # scale change against the shot's first analysed frame = punch-in / zoom
        k, des = orb.detectAndCompute(g, None)
        if kp0 is None: kp0 = (k, des)
        elif des is not None and kp0[1] is not None and len(k) > 20:
            m = bf.match(kp0[1], des)
            if len(m) > 20:
                a = np.float32([kp0[0][x.queryIdx].pt for x in m]); b = np.float32([k[x.trainIdx].pt for x in m])
                M, _ = cv2.estimateAffinePartial2D(a, b)
                if M is not None: zoom.append((t, float(np.hypot(M[0, 0], M[1, 0]))))
    flat = (g.astype(np.float32).std(axis=1) < 6).mean(); n += 1
    texty += 1 if 0.15 < flat < 0.6 else 0
    prev, prevh = g.astype(np.float32), h
cuts.append(end); shots = np.diff(cuts); spans = list(zip(cuts[:-1], cuts[1:]))
seg_motion = [round(float(np.mean([d for t, d in motion if s0 < t < s1] or [0])), 2) for s0, s1 in spans]
punch = [round(s0, 2) for s0, s1 in spans if any(abs(s - 1) > 0.06 for t, s in zoom if s0 < t < s1)]

pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", A.video, "-t", str(end), "-ac", "1", "-ar", "16000",
                      "-f", "s16le", "-"], capture_output=True).stdout
x = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768; hop = 160
onsets = []
if len(x) > 640:
    e = np.array([np.sqrt((x[j:j + 320] ** 2).mean()) for j in range(0, len(x) - 320, hop)]) + 1e-6
    flux = np.maximum(0, np.diff(np.log(e))); thr = flux.mean() + 2.5 * flux.std()
    for j in np.where(flux > thr)[0]:
        o = j * hop / 16000
        if not onsets or o - onsets[-1] > 0.12: onsets.append(o)

R = {"video": os.path.basename(A.video), "duration": round(end, 2), "cuts": [round(c, 2) for c in cuts[1:-1]],
     "shot_lengths": [round(float(s), 2) for s in shots], "avg_shot": round(float(shots.mean()), 2),
     "median_shot": round(float(np.median(shots)), 2), "longest_shot": round(float(shots.max()), 2),
     "cuts_first_3s": sum(1 for c in cuts[1:-1] if c <= 3), "first_cut": round(cuts[1], 2) if len(cuts) > 2 else None,
     "punch_in_shots": punch, "motion_per_shot": seg_motion,
     "audio_hits_per_s": round(len(onsets) / max(end, 1), 2), "text_on_screen_share": round(texty / max(n, 1), 2)}
print(json.dumps({k: v for k, v in R.items() if k not in ("cuts", "shot_lengths", "motion_per_shot")}, indent=1))
print("shot lengths:", " ".join(f"{s:.1f}" for s in R["shot_lengths"]))
if A.target:
    R["plan_for_target"] = {"target": A.target, "starts": [round(c * A.target / end, 2) for c in cuts[:-1]]}
    print(f"\ncut plan for {A.target}s (shot start times, same rhythm):\n" + " ".join(map(str, R["plan_for_target"]["starts"])))
out = A.out or os.path.splitext(A.video)[0] + "_rhythm.json"
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
json.dump(R, open(out, "w", encoding="utf-8"), indent=1)
th = [cv2.resize(f, (90, 160)) for f in firsts[:48]]
while len(th) % 8: th.append(np.zeros_like(th[0]))
sheet = np.vstack([np.hstack(th[r:r + 8]) for r in range(0, len(th), 8)])
cv2.imencode(".jpg", sheet)[1].tofile(os.path.splitext(out)[0] + "_shots.jpg")
print("wrote", out, "+ _shots.jpg")
