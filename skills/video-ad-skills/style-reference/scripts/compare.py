"""compare.py - one sheet: N frames of the reference on top, N frames of our cut below, labelled, same tile width.
Usage: python3 compare.py <reference.mp4> <ours.mp4> [--n 16] [--out ref_vs_ours_frames.jpg]"""
import argparse, subprocess, os, tempfile
ap = argparse.ArgumentParser(); ap.add_argument("ref"); ap.add_argument("ours"); ap.add_argument("--n", type=int, default=16); ap.add_argument("--out", default="ref_vs_ours_frames.jpg")
A = ap.parse_args()
FONT = os.path.expanduser("~/.claude/skills/ad-edit/assets/fonts/Inter.ttf")
dur = lambda f: float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).decode())
tmp = tempfile.mkdtemp(); cols = 8; rows = -(-A.n // cols)
def sheet(f, label, out):
    d = dur(f); txt = label.replace("'", "").replace(":", " ")
    vf = (f"fps={A.n}/{d:.3f},scale=216:-1,tile={cols}x{rows},drawbox=y=0:h=34:color=black@1:t=fill,"
          f"drawtext=fontfile={FONT}:text='{txt}':fontcolor=white:fontsize=22:x=12:y=6")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", vf, "-frames:v", "1", out], check=True)
a, b = os.path.join(tmp, "a.jpg"), os.path.join(tmp, "b.jpg")
sheet(A.ref, f"REFERENCE  {os.path.basename(A.ref)} ({dur(A.ref):.0f} s)", a)
sheet(A.ours, f"OURS  {os.path.basename(A.ours)} ({dur(A.ours):.0f} s)", b)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a, "-i", b, "-filter_complex", "[0][1]vstack", A.out], check=True)
print("wrote", A.out)

# ---- numbers side by side (measure.py on both), same venv
import json
M = os.path.join(os.path.dirname(os.path.abspath(__file__)), "measure.py")
def measure(f):
    out = os.path.join(tmp, os.path.basename(f) + ".json")
    subprocess.run([sys.executable, M, f, "--out", out], check=True, capture_output=True); return json.load(open(out))["summary"]
import sys
try:
    r, o = measure(A.ref), measure(A.ours)
    def g(d, *k):
        for x in k:
            d = d.get(x) if isinstance(d, dict) else None
        return d
    rows = [("card aspect", g(r, "card", "aspect"), g(o, "card", "aspect")), ("card width share", g(r, "card", "w"), g(o, "card", "w")),
            ("card top y", g(r, "card", "y"), g(o, "card", "y")), ("caption y", g(r, "text", "y"), g(o, "text", "y")),
            ("horizon y", g(r, "horizon", "y"), g(o, "horizon", "y")), ("largest graphic / width", g(r, "graphics", "largest_w_median"), g(o, "graphics", "largest_w_median")),
            ("graphics rows", g(r, "graphics", "span_y"), g(o, "graphics", "span_y")), ("empty rows share", r.get("empty_median"), o.get("empty_median")),
            ("longest still, graphics s", g(r, "still", "longest_s", "graphics"), g(o, "still", "longest_s", "graphics")),
            ("longest still, footage s", g(r, "still", "longest_s", "footage"), g(o, "still", "longest_s", "footage")), ("background", r.get("bg"), o.get("bg"))]
    print(f"{'measure':28s} {'reference':>16s} {'ours':>16s}")
    for k, a, b in rows: print(f"{k:28s} {str(a):>16s} {str(b):>16s}")
except Exception as e: print("numbers skipped:", str(e)[:200])
