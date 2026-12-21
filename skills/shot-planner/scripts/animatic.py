"""Build an ANIMATIC: the storyboard's stills cut to the real voice, to watch and approve BEFORE any video is generated.
Usage: py -3 animatic.py <project> [--timed _build/storyboard_timed.tsv] [--out _build/animatic.mp4] [--frames-from clips]
Each shot shows 01_FRAMES/<shot>.png (or, with --frames-from clips, the middle frame of an existing clip - used to
dry-run old projects). Missing frame -> a grey card with the 'shows' text, so the plan can be watched even before frames exist.
The shot id, size/angle and the 'why' are printed on the picture. Voice lines start where storyboard.py put them
(_build/voice_starts.tsv). Free: ffmpeg only."""
import argparse, csv, json, os, subprocess, textwrap
import numpy as np, cv2

ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--timed", default="_build/storyboard_timed.tsv")
ap.add_argument("--out", default="_build/animatic.mp4"); ap.add_argument("--frames-from", default="frames")
A = ap.parse_args(); P = os.path.abspath(A.project); J = lambda *x: os.path.join(P, *x)
clipdir = lambda P, cfg: os.path.join(P, cfg.get("clips_dir") or ("03_CLIPS_SEEDANCE_480p" if os.path.isdir(os.path.join(P, "03_CLIPS_SEEDANCE_480p")) else "03_CLIPS"))  # models.clips_dir
CL = clipdir(P, json.load(open(J("project.json"), encoding="utf-8")) if os.path.exists(J("project.json")) else {})
W, H, FPS = 540, 960, 24
R = list(csv.DictReader(open(J(A.timed), encoding="utf-8"), delimiter="\t"))
tmp = J("_build", "_animatic"); os.makedirs(tmp, exist_ok=True)
def put(im, text, y, scale=0.55, col=(0, 255, 255)):
    for k, line in enumerate(textwrap.wrap(text, 46)[:3]):
        cv2.putText(im, line, (10, y + k * 22), cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(im, line, (10, y + k * 22), cv2.FONT_HERSHEY_SIMPLEX, scale, col, 1, cv2.LINE_AA)
def still(r):
    im = None; f = J("01_FRAMES", r["shot"] + ".png"); c = os.path.join(CL, r["shot"] + ".mp4")
    if A.frames_from == "clips" and os.path.exists(c):
        cap = cv2.VideoCapture(c); cap.set(cv2.CAP_PROP_POS_FRAMES, int(cap.get(cv2.CAP_PROP_FRAME_COUNT) * 0.5)); ok, im = cap.read()
    if im is None and os.path.exists(f): im = cv2.imdecode(np.fromfile(f, np.uint8), cv2.IMREAD_COLOR)
    if im is None:
        im = np.full((H, W, 3), 70, np.uint8); put(im, "NO FRAME YET: " + (r.get("shows") or ""), H // 2 - 30, 0.6, (255, 255, 255))
    h, w = im.shape[:2]; s = max(W / w, H / h); im = cv2.resize(im, (int(w * s + 0.5), int(h * s + 0.5)))
    h, w = im.shape[:2]; im = im[(h - H) // 2:(h - H) // 2 + H, (w - W) // 2:(w - W) // 2 + W].copy()
    put(im, f"{r['shot']}  {r['size']} {r['angle']}  {r.get('link','')}  {float(r['edit_s']):.1f}s", 24)
    put(im, "why: " + (r.get("why") or "-"), H - 70, 0.5, (255, 255, 255))
    return im
lst = []
for i, r in enumerate(R):
    p = os.path.join(tmp, f"{i:03d}.png"); cv2.imwrite(p, still(r))
    end = float(R[i + 1]["start"]) if i + 1 < len(R) else float(r["start"]) + float(r["edit_s"])
    lst.append(f"file '{p.replace(os.sep, '/')}'\nduration {max(0.04, end - float(r['start'])):.3f}\n")
lst.append(lst[-1].split("\n")[0] + "\n")
open(os.path.join(tmp, "list.txt"), "w", encoding="utf-8").write("".join(lst))
total = float(R[-1]["start"]) + float(R[-1]["edit_s"])
ins, fc = [], []
for k, l in enumerate(open(J("_build", "voice_starts.tsv"), encoding="utf-8")):
    slug, t, w0 = l.rstrip("\n").split("\t"); ins += ["-i", J("02_AUDIO", slug + ".mp3")]
    fc.append(f"[{k+1}:a]aresample=48000,aformat=channel_layouts=mono,atrim=start={float(w0):.3f},asetpts=PTS-STARTPTS,adelay={int(float(t)*1000)}:all=1[v{k}]")
n = len(fc); fc.append("".join(f"[v{k}]" for k in range(n)) + f"amix=inputs={n}:normalize=0,apad,atrim=0:{total:.3f}[a]")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "list.txt")] + ins +
               ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[a]", "-vf", f"fps={FPS}", "-t", f"{total:.3f}",
                "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", J(A.out)], check=True)
print("animatic", J(A.out), f"{total:.1f}s, {len(R)} shots")
