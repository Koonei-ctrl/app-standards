"""Sample a brand palette from product screenshots (Figma exports, app screens) and print a starter brand CSS.
Usage: py -3 sample_palette.py screen1.png [screen2.png ...] [--client name] [--out ../assets/brands/<client>.css]
Prints the dominant colours with their share, guesses paper/card/ink/accent roles, writes the CSS if --out is given.
Always look at the result next to the screens and fix the roles by hand; this is a starting point, not the answer."""
import argparse, numpy as np, cv2, datetime
ap = argparse.ArgumentParser(); ap.add_argument("images", nargs="+"); ap.add_argument("--client", default="client")
ap.add_argument("--out"); ap.add_argument("--k", type=int, default=10); A = ap.parse_args()
px = []
for p in A.images:
    im = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_COLOR)
    if im is None: raise SystemExit(f"cannot read {p}")
    im = cv2.resize(im, (200, int(200 * im.shape[0] / im.shape[1])))
    px.append(im.reshape(-1, 3))
X = np.concatenate(px).astype(np.float32)
_, lab, C = cv2.kmeans(X, A.k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 3, cv2.KMEANS_PP_CENTERS)
share = np.bincount(lab.ravel(), minlength=A.k) / len(lab)
cols = sorted([(share[i], C[i][::-1]) for i in range(A.k)], key=lambda x: -x[0])   # BGR -> RGB
hx = lambda c: "#%02X%02X%02X" % tuple(int(v) for v in c)
lum = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
sat = lambda c: (max(c) - min(c)) / (max(c) + 1e-6)
for s, c in cols: print(f"{hx(c)}  {s*100:5.1f}%  lum {lum(c):5.0f}  sat {sat(c):.2f}")
light = [c for s, c in cols if lum(c) > 200]; dark = [c for s, c in cols if lum(c) < 80]
accents = [c for s, c in sorted(cols, key=lambda x: -sat(x[1])) if sat(c) > 0.35]
paper = light[0] if light else cols[0][1]; card = light[1] if len(light) > 1 else np.array([255, 255, 255])
ink = dark[0] if dark else np.array([26, 26, 26])
a1 = accents[0] if accents else np.array([47, 107, 255]); a2 = accents[1] if len(accents) > 1 else a1
css = f"""/* {A.client} brand kit - sampled by sample_palette.py from {len(A.images)} screen(s), {datetime.date.today()}. CHECK ROLES BY EYE. */
:root {{
  --paper: {hx(paper)}; --card: {hx(card)}; --ink: {hx(ink)}; --accent: {hx(a1)}; --accent-2: {hx(a2)};
  --r-card: 32px; --r-pill: 999px; --shadow: 0 18px 50px rgba(0,0,0,.10), 0 2px 6px rgba(0,0,0,.06);
  --pop: cubic-bezier(.34,1.56,.64,1); --out: cubic-bezier(.22,1,.36,1);
}}
"""
print("\n" + css)
if A.out: open(A.out, "w", encoding="utf-8").write(css); print("wrote", A.out)
