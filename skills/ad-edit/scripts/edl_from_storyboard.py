"""Turn the approved storyboard into the edit: voice track + EDL (+ the stills/freezes/app-screen shots it needs).
Usage: py -3 edl_from_storyboard.py <project> [--timed _build/storyboard_timed.tsv] [--no-render]
Reads  _build/storyboard_timed.tsv (shot, start, edit_s, size, move, link, optional src), _build/voice_starts.tsv,
       _build/notes.tsv (notes for ad-edit: "in=1.6" sets a clip's in-point, "punch" adds a punch-in, "tilt=10" a dutch tilt).
Writes _build/_vo.wav and _build/edl.tsv for build_edit.py. The edit never re-times: a shot runs from its storyboard
start to the next shot's start. Shots by kind:
  clip                    <clips dir>/<shot>.mp4 from in-point (default 0.5 s, inside the handles)
  move=still / size=INS   01_FRAMES/<shot>.png (or src) as a slow push; INS sits on the brand paper colour (real UI only)
  move=freeze             last frame of the previous shot's clip, held
  move=reuse              src = another shot's id: that clip from a later in-point (note in= to choose)
  link=time               gets the zoom-through entrance (flag Z); name any other transition in a note
  size=INS + move=static  full-frame image held without push or paper card (clients who reject zooms)
  note 'xf=0.2'           dissolve INTO this shot over 0.2 s (flag X=0.2; build_edit overlaps the previous shot)
Exit 1 lists every shot whose source is missing or too short (it would freeze on its last frame)."""
import argparse, csv, json, os, re, subprocess

ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--timed", default="_build/storyboard_timed.tsv")
ap.add_argument("--no-render", action="store_true"); A = ap.parse_args()
P = os.path.abspath(A.project); J = lambda *x: os.path.join(P, *x); FPS, W, H = 24, 1080, 1920
R = list(csv.DictReader(open(J(A.timed), encoding="utf-8"), delimiter="\t")); os.makedirs(J("_build", "gfx"), exist_ok=True)
def ff(a): subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + a, check=True)
dur = lambda f: float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).decode())
clipdir = lambda P, cfg: os.path.join(P, cfg.get("clips_dir") or ("03_CLIPS_SEEDANCE_480p" if os.path.isdir(os.path.join(P, "03_CLIPS_SEEDANCE_480p")) else "03_CLIPS"))  # models.clips_dir
CL = clipdir(P, json.load(open(J("project.json"), encoding="utf-8")) if os.path.exists(J("project.json")) else {})
clip = lambda s: os.path.join(CL, s + ".mp4")
N = {}
if os.path.exists(J("_build", "notes.tsv")):
    for l in open(J("_build", "notes.tsv"), encoding="utf-8"):
        c = l.rstrip("\n").split("\t")
        if len(c) >= 6 and "ad-edit" in c[2] and c[5] == "open": N.setdefault(c[3], []).append(c[4])
def opt(shot, key, default=None):
    for t in N.get(shot, []):
        m = re.search(rf"\b{key}=([\d.\-]+)", t)
        if m: return float(m.group(1))
        if key in ("punch",) and re.search(rf"\b{key}\b", t): return True
    return default
total = float(R[-1]["start"]) + float(R[-1]["edit_s"])
# ---- voice ----
ins, fc = [], []
for k, l in enumerate(open(J("_build", "voice_starts.tsv"), encoding="utf-8")):
    slug, t, w0 = l.rstrip("\n").split("\t"); ins += ["-i", J("02_AUDIO", slug + ".mp3")]
    fc.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=mono,atrim=start={max(0, float(w0)-0.03):.3f},asetpts=PTS-STARTPTS,adelay={int(float(t)*1000)}:all=1[v{k}]")
fc.append("".join(f"[v{k}]" for k in range(len(fc))) + f"amix=inputs={len(fc)}:normalize=0,apad,atrim=0:{total:.3f}[a]")
if not A.no_render: ff(ins + ["-filter_complex", ";".join(fc), "-map", "[a]", J("_build", "_vo.wav")])
# ---- shots ----
def kb(img, out, d, z1, paper=False):
    n = int(round(d * FPS)) + 12
    if paper: src = ["-f", "lavfi", "-i", f"color=c=0xF7F7F5:s={W}x{H}:r={FPS}", "-loop", "1", "-i", img]; pre = f"[1]scale={int(W*0.84)}:-2[s];[0][s]overlay=(W-w)/2:(H-h)/2,scale={W*2}:{H*2},"
    else: src = ["-loop", "1", "-i", img]; pre = f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},"
    ff(src + ["-filter_complex", pre + f"zoompan=z='1.0+{z1-1:.3f}*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={1 if paper else n}:s={W}x{H}:fps={FPS}",
              "-t", f"{n/FPS:.3f}", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out])
edl, bad = ["# start end kind src in flags   (generated from the storyboard: edit the storyboard, not this file)"], []
for i, r in enumerate(R):
    s = r["shot"]; a = float(r["start"]); b = float(R[i + 1]["start"]) if i + 1 < len(R) else total; L = b - a
    src = (r.get("src") or "").strip(); flags = ("Z" if r.get("link") == "time" else "") + ("P" if opt(s, "punch") or r["move"] == "push-in" and ">" not in r["size"] else "")
    xf = opt(s, "xf")
    if xf: flags += f"X={xf:g}"
    g = J("_build", "gfx", s + ".mp4"); rel = f"_build/gfx/{s}.mp4"
    if r["move"] == "freeze":
        pc = clip(src or R[i - 1]["shot"])
        if not os.path.exists(pc): bad.append(f"{s}: freeze needs the clip of {src or R[i-1]['shot']}"); continue
        if not A.no_render:
            ff(["-ss", f"{dur(pc)-0.1:.3f}", "-i", pc, "-frames:v", "1", J("_build", "gfx", s + ".png")]); kb(J("_build", "gfx", s + ".png"), g, L, 1.0)
        edl.append(f"{a:.3f}\t{b:.3f}\tG\t{rel}\t0\t-")
    elif r["move"] == "still" or r["size"] == "INS":
        img = J(src) if src and os.path.exists(J(src)) else J("01_FRAMES", s + ".png")
        if not os.path.exists(img): bad.append(f"{s}: no image {os.path.relpath(img, P)}"); continue
        static = r["move"] == "static"
        if not A.no_render: kb(img, g, L, 1.0 if static else (1.10 if r["size"] == "INS" else 1.06), paper=r["size"] == "INS" and not static)
        fl2 = ("Z" if r["size"] == "INS" and not static else "") + (f"X={opt(s, 'xf'):g}" if opt(s, "xf") else "")
        edl.append(f"{a:.3f}\t{b:.3f}\tG\t{rel}\t0\t{fl2 or '-'}")
    else:
        cs = src if r["move"] == "reuse" and src else s; c = clip(cs)
        if not os.path.exists(c): bad.append(f"{s}: no clip {cs}.mp4"); continue
        d = dur(c); inp = opt(s, "in", min(0.5, max(0.0, d - L - 0.05)))
        if inp + L > d + 0.02: bad.append(f"{s}: needs {L:.2f}s from {inp:.1f}s but {cs}.mp4 is {d:.1f}s (frozen tail {inp + L - d:.1f}s): shorten the shot in the storyboard or lower in=")
        tl = opt(s, "tilt")
        if tl is not None:
            if not A.no_render: ff(["-ss", f"{inp}", "-i", c, "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},rotate={tl}*PI/180:c=black,crop={int(W*0.8)}:{int(H*0.8)},scale={W}:{H}", "-an", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", g])
            edl.append(f"{a:.3f}\t{b:.3f}\tG\t{rel}\t0\t{flags or '-'}")
        else: edl.append(f"{a:.3f}\t{b:.3f}\tC\t{cs}\t{inp:.2f}\t{flags or '-'}")
open(J("_build", "edl.tsv"), "w", encoding="utf-8").write("\n".join(edl) + "\n")
print(f"edl: {len(edl)-1} rows, body {total:.2f}s, notes used for {len(N)} shots")
for x in bad: print("FIX:", x)
raise SystemExit(1 if bad else 0)
