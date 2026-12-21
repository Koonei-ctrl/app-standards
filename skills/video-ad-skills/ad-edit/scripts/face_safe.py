"""Face-safe crop finder. Detects the face over a clip (or in a still) and returns a crop of the requested
size/aspect that keeps the whole head + headroom inside, for every sampled frame.
Usage: py -3 face_safe.py <clip.mp4|frame.png> --box 1080:960 [--scale-to 1080] [--headroom 0.08] [--check x:y]
  --box W:H       output crop size in the SCALED source (source is first scaled to width --scale-to).
  --check x:y     test a given crop origin instead of proposing one.
Prints: face y-range (fraction of height), proposed crop 'x:y', and OK/FAIL with the worst frame."""
import argparse, subprocess, sys, numpy as np, cv2

ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("--box", required=True)
ap.add_argument("--scale-to", type=int, default=1080); ap.add_argument("--headroom", type=float, default=0.08)
ap.add_argument("--check"); A = ap.parse_args()
bw, bh = map(int, A.box.split(":"))
import os
MODEL = os.path.join(os.path.dirname(__file__), "..", "assets", "models", "face_detection_yunet_2023mar.onnx")
DET = cv2.FaceDetectorYN.create(MODEL, "", (320, 320), 0.6)
def detect(f):
    DET.setInputSize((f.shape[1], f.shape[0])); _, r = DET.detect(f)
    return [] if r is None else [tuple(int(v) for v in x[:4]) for x in r]

def frames():
    if A.src.lower().endswith((".png", ".jpg", ".jpeg")):
        yield cv2.imread(A.src); return
    cap = cv2.VideoCapture(A.src); fps = cap.get(cv2.CAP_PROP_FPS) or 24; i = 0
    while True:
        ok, f = cap.read()
        if not ok: break
        if i % max(1, int(fps / 4)) == 0: yield f        # 4 samples per second
        i += 1

heads = []
for f in frames():
    s = A.scale_to / f.shape[1]; f = cv2.resize(f, (A.scale_to, int(f.shape[0] * s))); H = f.shape[0]
    fs = detect(f)
    if not fs: continue
    x, y, w, h = max(fs, key=lambda r: r[2] * r[3])
    # face box -> head box (hair above, chin below)
    heads.append((x - .25 * w, y - .55 * h, x + 1.25 * w, y + 1.2 * h, H))
if not heads: print("NO FACE FOUND - check by eye"); sys.exit(2)
H = heads[0][4]
x0 = min(h[0] for h in heads); y0 = min(h[1] for h in heads); x1 = max(h[2] for h in heads); y1 = max(h[3] for h in heads)
print(f"head range x {x0:.0f}-{x1:.0f}  y {y0:.0f}-{y1:.0f}  (y {y0/H:.2f}-{y1/H:.2f} of height {H})")
hr = A.headroom * bh
if A.check: cx, cy = map(float, A.check.split(":"))
else:
    cy = max(0, min(H - bh, y0 - hr)); cx = max(0, min(A.scale_to - bw, (x0 + x1) / 2 - bw / 2))
bad = [h for h in heads if h[1] < cy + (hr if cy > 0 else 0) - 1 or h[3] > cy + bh or h[0] < cx or h[2] > cx + bw]
print(f"crop {int(cx)}:{int(cy)}  size {bw}x{bh}  ->", "OK" if not bad else f"FAIL ({len(bad)}/{len(heads)} samples cut the head)")
if (y1 - y0) + hr > bh: print("head taller than the box: use a wider shot or regenerate the frame for this box")
sys.exit(0 if not bad else 1)
