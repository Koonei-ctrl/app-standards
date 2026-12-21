#!/usr/bin/env python3
"""cover_captions.py <words.json> <out.ass> [--box x0,y0,x1,y1] [--size 1080x1920] [--offset S] [--from T] [--to T]
                     [--font "Inter ExtraBold"] [--fs 64] [--box-color 1A1426] [--box-alpha 0.88] [--highlight w1,w2]
                     [--fit --font-file F.ttf --old-boxes old.json --pad 34 --radius 999]

Hide burned-in captions under NEW captions instead of blurring them: every caption group gets a rounded box at a
FIXED position (sized from the measured old-caption band, so it always covers the old text) with new white text on
top and one key word in yellow (H1 Pixar-storytime style). Box and text are both libass events, so the whole thing
burns in one ffmpeg pass:  ffmpeg -i in.mp4 -vf "ass=out.ass:fontsdir=/usr/share/fonts" ...
words.json: Scribe JSON (uses type=="word"). --offset shifts word times onto the output timeline; --from/--to keep
only words in that output window. Gaps < 0.6 s between groups keep the box on (no flicker over old captions).
--fit: each box is only as wide as needed = max(new text width + pad, old caption width under it) and centred;
old.json = [[t, x0, x1], ...] old-caption extents in OUTPUT pixels (measured per frame; outliers trimmed to the 85th pct).
--box then only gives the box's vertical band (y0,y1) and the widest allowed x range. --radius 999 = full pill."""
import json, re, sys
a = sys.argv[1:]
opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
W, H = map(int, opt("--size", "1080x1920").split("x"))
x0, y0, x1, y1 = map(int, opt("--box", f"{int(W * .13)},{int(H * .559)},{int(W * .87)},{int(H * .626)}").split(","))
off, t_from, t_to = float(opt("--offset", 0)), float(opt("--from", -1e9)), float(opt("--to", 1e9))
font, fs = opt("--font", "Inter ExtraBold"), int(opt("--fs", 64))
bc, ba = opt("--box-color", "1A1426"), float(opt("--box-alpha", 0.88))
hl = [x.lower() for x in opt("--highlight", "").split(",") if x]
clean = lambda s: s.lower().strip(".,?!…:;\"'«»")
ws = [dict(t=w["text"], s=w["start"] + off, e=w["end"] + off) for w in json.load(open(a[0]))["words"]
      if w["type"] == "word" and not re.match(r"^\[.*\]$", w["text"])]
ws = [w for w in ws if t_from <= w["s"] < t_to]
groups, cur = [], []
for w in ws:
    cur.append(w)
    if len(cur) >= 4 or re.search(r"[.,:?!…]$", w["t"]) or len(" ".join(x["t"] for x in cur)) > 22: groups.append(cur); cur = []
if cur: groups.append(cur)
ts = lambda x: f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
R = min(int(opt("--radius", 26)), (y1 - y0) // 2)
def rect(x0, x1):
    r = min(R, (x1 - x0) // 2)
    return (f"m {x0 + r} {y0} l {x1 - r} {y0} b {x1} {y0} {x1} {y0} {x1} {y0 + r} l {x1} {y1 - r} b {x1} {y1} {x1} {y1} {x1 - r} {y1} "
            f"l {x0 + r} {y1} b {x0} {y1} {x0} {y1} {x0} {y1 - r} l {x0} {y0 + r} b {x0} {y0} {x0} {y0} {x0 + r} {y0}")
FIT = "--fit" in a
if FIT:
    from PIL import ImageFont
    pil = ImageFont.truetype(opt("--font-file"), fs); pad = int(opt("--pad", 34))
    old = json.load(open(opt("--old-boxes"))) if opt("--old-boxes") else []
def box_for(s, e, text):
    if not FIT: return x0, x1
    tw = pil.getlength(text)
    ws_ = sorted(b - a_ for t, a_, b in old if s - 0.1 <= t <= e)
    ow = ws_[int(len(ws_) * 0.85)] if ws_ else 0
    w = max(tw + 2 * pad, ow + 24); cx = (x0 + x1) / 2
    return int(max(x0, cx - w / 2)), int(min(x1, cx + w / 2))
bgr = bc[4:6] + bc[2:4] + bc[0:2]; alpha = f"{int(round((1 - ba) * 255)):02X}"
ev = []
for i, g in enumerate(groups):
    s = g[0]["s"] - 0.05
    nxt = groups[i + 1][0]["s"] - 0.05 if i + 1 < len(groups) else None
    e = g[-1]["e"] + 0.25
    if nxt is not None and nxt - e < 0.6: e = nxt          # bridge short gaps: the box never blinks off over old text
    if nxt is not None: e = min(e, nxt)
    key = next((x["t"] for x in g if clean(x["t"]) in hl), max((x["t"] for x in g), key=lambda z: len(clean(z))))
    txt = " ".join(("{\\c&H00D7FF&}" + x["t"] + "{\\c&HFFFFFF&}") if x["t"] == key else x["t"] for x in g)
    bx0, bx1 = box_for(s, e, " ".join(x["t"] for x in g))
    ev.append(f"Dialogue: 0,{ts(s)},{ts(e)},Box,,0,0,0,,{{\\an7\\pos(0,0)\\p1\\1c&H{bgr}&\\1a&H{alpha}&\\bord0\\shad0}}{rect(bx0, bx1)}{{\\p0}}")
    ev.append(f"Dialogue: 1,{ts(s)},{ts(e)},Cap,,0,0,0,,{{\\an5\\pos({(x0 + x1) // 2},{(y0 + y1) // 2})}}{txt}")
open(a[1], "w").write(
    f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\n\n[V4+ Styles]\n"
    "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
    f"Style: Box,Arial,20,&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    f"Style: Cap,{font},{fs},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,2,2,5,0,0,0,1\n\n"
    "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n" + "\n".join(ev) + "\n")
print(f"{len(groups)} caption groups, box {x0},{y0}-{x1},{y1} -> {a[1]}")
