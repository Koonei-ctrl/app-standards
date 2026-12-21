#!/usr/bin/env python3
"""qa_clips.py <project_dir> [clip_subdir] [script.tsv]
For every NN_slug.mp4 / H0N_slug.mp4 clip: Scribe transcript -> TRANSCRIPTS/clips/<slug>.json (skipped if present),
text check vs the script line, and a border check (Seedance sometimes adds a dark phone bezel).
Writes 03_CLIPS.../_QA_SHEET.jpg (2 frames per clip). Read the sheet before editing: identity, hands, eyes on lens, phone screens."""
import glob, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import models as M
P = os.path.abspath(sys.argv[1]); cfg = json.load(open(os.path.join(P, "project.json")))
D = os.path.dirname(os.path.abspath(__file__))
CL = os.path.join(M.clips_dir(P, cfg), sys.argv[2] if len(sys.argv) > 2 else "")
TR = os.path.join(P, cfg.get("transcripts_dir", "TRANSCRIPTS/clips")); os.makedirs(TR, exist_ok=True)
SC = os.path.join(P, sys.argv[3] if len(sys.argv) > 3 else cfg.get("script", "02_AUDIO/script.tsv"))
script = dict(l.rstrip("\n").split("\t", 1) for l in open(SC) if "\t" in l)
lang = cfg.get("voice", {}).get("language_code", "it")
def border(f):
    W, H = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.split(","))
    b = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "2", "-i", f, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    row = lambda y: sum(b[y * W + x] for x in range(W // 10, W - W // 10)) / (W * 0.8)
    col = lambda x: sum(b[y * W + x] for y in range(H // 8, H - H // 8)) / (H * 0.75)
    t, l, r = row(2), col(2), col(W - 3)
    inner = row(H // 6)
    return "BORDER? top %.0f left %.0f right %.0f (crop_bezel.py)" % (t, l, r) if max(t, l, r) < 40 and inner > 60 else ""
clips = sorted(glob.glob(os.path.join(CL, "[0-9H][0-9]*_*.mp4")))
for f in clips:
    k = os.path.basename(f)[:-4]; j = os.path.join(TR, k + ".json")
    if not os.path.exists(j): subprocess.run(["bash", os.path.join(D, "scribe.sh"), f, TR, lang])
    ref = script.get(k)
    res = subprocess.run([sys.executable, os.path.join(D, "compare_text.py"), ref, j, P], capture_output=True, text=True).stdout.strip() if ref else "(no script line)"
    w = [x for x in json.load(open(j))["words"] if x["type"] == "word"]
    print(f"{k:26s} {w[0]['start']:5.2f}-{w[-1]['end']:5.2f}  {res}  {border(f)}")
tiles = []
# Windows ffmpeg builds have no fontconfig setup, so drawtext needs an explicit font file there.
_wf = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "arial.ttf")
FONT = (":fontfile='" + _wf.replace("\\", "/").replace(":", "\\:") + "'") if os.name == "nt" and os.path.exists(_wf) else ""
for f in clips:
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)
    for k in (1, 2):
        o = os.path.join(CL, f".qa_{os.path.basename(f)[:3]}_{k}.png")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{d * k / 3:.2f}", "-i", f, "-frames:v", "1", "-vf",
                        f"scale=160:-2,drawtext=text={os.path.basename(f)[:3]}{FONT}:x=4:y=4:fontsize=16:fontcolor=yellow", o])
        if os.path.exists(o): tiles.append(o)
if tiles:
    lay = "|".join(f"{(i % 10) * 160}_{(i // 10) * 285}" for i in range(len(tiles)))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *sum((["-i", t] for t in tiles), []), "-filter_complex",
                    f"xstack=inputs={len(tiles)}:layout={lay}:fill=black", os.path.join(CL, "_QA_SHEET.jpg")])
    for t in tiles: os.remove(t)
    print("sheet:", os.path.join(CL, "_QA_SHEET.jpg"))
