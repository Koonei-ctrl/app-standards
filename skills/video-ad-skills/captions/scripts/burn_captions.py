"""Burn YourBrand-style word-by-word captions onto a finished video.

Usage:
  py -3 burn_captions.py <video.mp4> [--script script.tsv] [--end SECONDS] [--out OUT.mp4]
                         [--lang it] [--size 66] [--y 0.60] [--no-pill] [--single-style]

- Word timings: local faster-whisper (small, int8). Free.
- Wording: each Whisper word is aligned to the script (script.tsv: slug<TAB>[speaker<TAB>]text) so
  mis-hearings (merged or split words) are shown as the script spells them. Tokens with digits
  keep Whisper's form (e.g. 120, 91%) because numbers read better on screen. [tags] are dropped.
- Style (house style from AI-BROLL CO#-B#-H#): Inter Bold, max 3 words / 18 chars per phrase, never
  across a pause or after , : . ? ! ; current word the highlight colour, others white, thin dark outline + soft
  shadow, lower third at y=0.60 (centre; keeps the pill above Meta's Reels CTA band at 0.65, see ad-edit part 02 §2b). Over light frames (app screens) a dark ink pill goes behind the phrase:
  detected automatically from the brightness of the caption band.
- --end: no captions after this time (put the start of the outro here; default = auto from the last word).
- Audio is copied untouched; video re-encoded H.264 Main, no B-frames.
Writes <out> and <out>_CAPTIONS_CHECK.jpg (frames at 6 caption moments).
"""
import argparse, difflib, os, re, subprocess, sys, unicodedata
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = os.path.join(HERE, "..", "assets", "Inter.ttf")
LIME, WHITE, INK, PILL = (255, 216, 77), (255, 255, 255), (20, 20, 20), (26, 26, 26, 225)

ap = argparse.ArgumentParser()
ap.add_argument("video"); ap.add_argument("--script"); ap.add_argument("--end", type=float)
ap.add_argument("--out"); ap.add_argument("--lang", default="it"); ap.add_argument("--size", type=int, default=66)
ap.add_argument("--y", type=float, default=0.60); ap.add_argument("--y-at", action="append", default=[], help="START-END=Y, e.g. 14.36-17.54=0.5 (split-screen divider)"); ap.add_argument("--no-pill", action="store_true"); ap.add_argument("--pill-always", action="store_true", help="dark pill behind every phrase (style cards that ask for a pill; DEFAULTS 4 one style)")
ap.add_argument("--single-style", action="store_true", help="one look throughout: all words white, no highlight, no pill, no trailing , . : ;")
ap.add_argument("--spell", action="append", default=[], help="force a caption word, e.g. 86=ottantasei (numbers stay digits otherwise)")
A = ap.parse_args()
YAT = [(float(r.split("=")[0].split("-")[0]), float(r.split("=")[0].split("-")[1]), float(r.split("=")[1])) for r in A.y_at]
yfor = lambda t: next((y for a, b, y in YAT if a <= t < b), A.y)
src = os.path.abspath(A.video)
out = os.path.abspath(A.out or re.sub(r"(_NOCAPTIONS)?\.mp4$", "_CAPTIONS.mp4", src))
work = out[:-4] + "_capwork"; os.makedirs(work, exist_ok=True)

def probe(f, e):
    return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", e, "-of", "csv=p=0", f],
                          capture_output=True, text=True).stdout.strip()
W, H = map(int, probe(src, "stream=width,height").split(","))
num, den = map(int, probe(src, "stream=r_frame_rate").split("/")); FPS = num / den
DUR = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                           capture_output=True, text=True).stdout)

# ---- 1. words -----------------------------------------------------------------------------------
from faster_whisper import WhisperModel
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
audio = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
segs, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(audio, language=A.lang, word_timestamps=True)
words = []
for s in segs:
    for w in s.words:
        t = w.word.strip()
        if not t: continue
        if (t.startswith("'") or t in ("%", "%.", "%,")) and words:         # whisper splits "dell" + "'intelligenza": glue back
            words[-1][2] += t; words[-1][1] = w.end; continue
        words.append([w.start, w.end, t])
if A.end is not None: words = [w for w in words if w[0] < A.end]
for sp in A.spell:
    a, b = sp.split("=", 1)
    for w in words:
        if re.sub(r"[^\w]", "", w[2]) == a: w[2] = re.sub(re.escape(a), b, w[2], count=1)

norm = lambda s: re.sub(r"[^\w%]", "", unicodedata.normalize("NFKD", s.lower()).encode("ascii", "ignore").decode())
if A.script:
    toks = []
    for line in open(A.script, encoding="utf-8"):
        cols = line.rstrip("\n\r").split("\t")
        if len(cols) < 2: continue
        txt = re.sub(r"\[[^\]]*\]", " ", cols[-1])
        toks += [t for t in re.split(r"\s+", txt.replace("…", "… ")) if norm(t) or re.search(r"\d", t)]
    sm = difflib.SequenceMatcher(None, [norm(w[2]) for w in words], [norm(t) for t in toks], autojunk=False); ins = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "replace" and (i2 - i1) == (j2 - j1):
            for k in range(i2 - i1):
                if not re.search(r"\d", words[i1 + k][2]): words[i1 + k][2] = toks[j1 + k]
        elif op == "replace" and (i2 - i1) == 1 and not re.search(r"\d", words[i1][2]):
            words[i1][2] = " ".join(toks[j1:j2])            # one heard word -> two script words
        elif op == "replace" and (i2 - i1) > (j2 - j1) and not any(re.search(r"\d", words[k][2]) for k in range(i1, i2)):
            for k in range(i2 - i1):                        # two heard words -> one script word: more heard words than script words
                words[i1 + k][2] = toks[j1 + k] if k < (j2 - j1) else ""
        elif op == "equal":
            for k in range(i2 - i1):
                if not re.search(r"\d", words[i1 + k][2]): words[i1 + k][2] = toks[j1 + k]
        elif op == "insert" and (j2 - j1) <= 2: ins.append((i1, " ".join(toks[j1:j2])))   # script words whisper skipped
        elif op == "delete" and (i2 - i1) <= 2:          # whisper-only extra words (extra heard words) are not in the script: drop
            for k in range(i1, i2):
                if not re.search(r"\d", words[k][2]): words[k][2] = ""
    for i, t in sorted(ins, reverse=True):      # in a pause (> 0.4 s): own slot in the pause; else shown with the next word
        p_end = words[i - 1][1] if i > 0 else 0.0
        if i < len(words) and words[i][0] - p_end > 0.4: words.insert(i, [p_end + 0.05, min(p_end + 0.75, words[i][0] - 0.05), t])
        elif i < len(words): words[i][2] = t + " " + words[i][2]
        elif words: words.append([words[-1][1] + 0.05, words[-1][1] + 0.75, t])
for w in words: w[2] = w[2].strip("«»\"")
words = [w for w in words if w[2] and w[2] not in ("…", "...")]

# ---- 2. phrases ---------------------------------------------------------------------------------
groups, g = [], []
for w in words:
    if g and (w[0] - g[-1][1] > 0.45 or len(g) == 3 or len(" ".join(x[2] for x in g + [w])) > 18
              or re.search(r"[,:.?!…]$", g[-1][2])):
        groups.append(g); g = []
    g.append(w)
if g: groups.append(g)
# never start a caption just before a hard cut (whisper often puts the first word early): snap to the cut
_sc = subprocess.run(["ffmpeg", "-hide_banner", "-i", src, "-vf", "select='gt(scene,0.3)',showinfo", "-an", "-f", "null", "-"],
                     capture_output=True, text=True).stderr
CUTS = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", _sc)]
for g in groups:
    for c in CUTS:
        if 0 < c - g[0][0] <= 0.5 and c < g[0][1]: g[0][0] = c + 0.01

# ---- 3. light-frame detection for the pill ------------------------------------------------------
def band_bright(t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1",
                          "-vf", f"crop={W}:{int(H*0.12)}:0:{int(H*yfor(t) - H*0.06)},scale=64:8,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).mean() if raw else 0

# ---- 4. render one transparent PNG per word step --------------------------------------------------
fnt = ImageFont.truetype(FONT, int(A.size * H / 1920))
try: fnt.set_variation_by_name("Bold")
except Exception: pass
S = A.size * H / 1920
meas = ImageDraw.Draw(Image.new("RGBA", (1, 1))); sp = meas.textlength(" ", font=fnt)
blank = os.path.join(work, "blank.png"); Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(blank)
seq, last, n, checks = [], 0.0, 0, []
for gi, g in enumerate(groups):
    ws = [x[2] for x in g]
    if A.single_style: ws = [re.sub(r"[,.:;…]+$", "", x) for x in ws]
    wl = [meas.textlength(x, font=fnt) for x in ws]
    total = sum(wl) + sp * (len(ws) - 1); x0 = (W - total) / 2; y = H * yfor(g[0][0]) - S * 0.6
    pill = not (A.no_pill or A.single_style) and (A.pill_always or band_bright((g[0][0] + g[-1][1]) / 2) > 170)
    end_g = g[-1][1] + 0.25
    if gi + 1 < len(groups): end_g = min(end_g, groups[gi + 1][0][0])
    for j, (a, b, _) in enumerate(g):
        b2 = g[j + 1][0] if j + 1 < len(g) else end_g
        if a > last + 1e-3: seq.append((blank, a - last))
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if pill:
            ImageDraw.Draw(im).rounded_rectangle((x0 - S * .52, y - S * .21, x0 + total + S * .52, y + S * 1.25 + 4), radius=int(S * .9), fill=PILL)
        else:
            sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sh); x = x0
            for w, L in zip(ws, wl): sd.text((x, y + 5), w, font=fnt, fill=(0, 0, 0, 150)); x += L + sp
            im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
        d = ImageDraw.Draw(im); x = x0
        for i2, (w, L) in enumerate(zip(ws, wl)):
            d.text((x, y), w, font=fnt, fill=LIME if (i2 == j and not A.single_style) else WHITE, stroke_width=int(S / 9) if A.single_style else max(2, int(S / 22)), stroke_fill=INK)
            x += L + sp
        p = os.path.join(work, f"w{n:04d}.png"); im.save(p); seq.append((p, max(b2 - a, 1 / FPS))); last = a + max(b2 - a, 1 / FPS); n += 1
        if j == 0: checks.append((a + b) / 2)
seq.append((blank, max(DUR - last, 0.1)))
lst = os.path.join(work, "list.txt")
with open(lst, "w") as f:
    for p, d in seq: f.write(f"file '{p.replace(os.sep, '/')}'\nduration {d:.4f}\n")
    f.write(f"file '{blank.replace(os.sep, '/')}'\n")

# ---- 5. overlay ----------------------------------------------------------------------------------
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-f", "concat", "-safe", "0", "-i", lst,
                "-filter_complex", f"[1]fps={FPS},format=rgba[c];[0][c]overlay=0:0:shortest=0:eof_action=pass,format=yuv420p[v]",
                "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "main",
                "-bf", "0", "-c:a", "copy", "-t", f"{DUR:.3f}", "-movflags", "+faststart", out], check=True)

# ---- 6. check sheet ------------------------------------------------------------------------------
pick = [checks[int(i * (len(checks) - 1) / 5)] for i in range(6)] if len(checks) >= 6 else checks
ins = sum((["-ss", f"{t:.2f}", "-i", out] for t in pick), [])
fc = "".join(f"[{i}]scale=270:-1[s{i}];" for i in range(len(pick))) + "".join(f"[s{i}]" for i in range(len(pick))) + f"hstack={len(pick)}"
if len(pick) > 1:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-frames:v", "1", out[:-4] + "_CAPTIONS_CHECK.jpg"])
print(f"{out}\n  {len(groups)} phrases, {n} word steps, {sum(1 for _ in words)} words")
for g in groups: print("   ", f"{g[0][0]:6.2f}", " ".join(x[2] for x in g))
