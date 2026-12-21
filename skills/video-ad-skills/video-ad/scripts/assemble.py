#!/usr/bin/env python3
"""Assemble a talking-head ad from one lip-synced clip per script line, driven by <project>/project.json.

Usage:  assemble.py <project_dir> [--hook h2] [--captions] [--no-captions] [--out NAME.mp4]

What it does (the recipe proven on PIXAR_GRWM_CO#-B#/B4/B5 and the Storytime hooks):
1. Clips: <clips_dir>/NN_slug.mp4 in line order, each with its OWN lip-synced audio (no separate VO track).
   Each clip is trimmed to its speech from Scribe word times (<transcripts_dir>/<clip>.json).
   Pauses >= pause_min inside a line are cut to `keep` s either side, at the same points on audio and video.
   Per-clip fixes: first_word (drop words Seedance added at the start), last_word (cut after a word),
   beat_after (keep a scripted pause longer), no_cut_after (never cut after a word).
2. Hook variants: --hook h2 swaps the lines listed in hooks.h2.replaces for <clips_dir>/<hooks.h2.dir>/H0*_*.mp4.
3. Optional face card (photo on a word), screen recording over one line up to a word, end hold,
   outro with a dissolve, music bed placed music.gap_db under the voice and ducked, burned captions.
4. Scales then crops to W x H (never stretches), dissolves, -14 LUFS / -1.5 dBTP, H.264 Main without B-frames.
Writes <name>_FINAL.mp4 and <name>_EDIT_LIST.txt next to project.json.
"""
import glob, json, math, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import models as M

args = sys.argv[1:]
if not args or args[0].startswith("-"):
    sys.exit(__doc__)
P = os.path.abspath(args[0])
cfg = json.load(open(os.path.join(P, "project.json")))
hook = args[args.index("--hook") + 1] if "--hook" in args else None
E = cfg.get("edit", {})
FPS, W, H = cfg.get("fps", 24), cfg.get("width", 1080), cfg.get("height", 1920)
PAUSE_MIN, KEEP = E.get("pause_min", 0.35), E.get("keep", 0.12)
HEAD, TAIL = E.get("head", 0.10), E.get("tail", 0.14)
XF_CUT, XF_JOIN = E.get("xf_cut", 0.12), E.get("xf_join", 0.20)
FIRST_WORD, LAST_WORD = E.get("first_word", {}), E.get("last_word", {})
BEAT_AFTER, NO_CUT_AFTER = E.get("beat_after", {}), E.get("no_cut_after", {})
CL = M.clips_dir(P, cfg)
TR = os.path.join(P, cfg.get("transcripts_dir", "TRANSCRIPTS/clips"))
p_ = lambda x: x if not x or os.path.isabs(x) else os.path.join(P, x)
FACE, REC, OUTRO, MUSIC = (cfg.get("face_card") or {}), (cfg.get("screen_rec") or {}), p_(cfg.get("outro")), (cfg.get("music") or {})
CAPS = (cfg.get("captions") or {})
if "--captions" in args: CAPS = {**CAPS, "enabled": True}
if "--no-captions" in args: CAPS = {**CAPS, "enabled": False}
name = cfg["name"] if not hook else cfg["hooks"][hook].get("name", re.sub(r"H\d+$", hook.upper(), cfg["name"]))
OUT = os.path.join(P, args[args.index("--out") + 1]) if "--out" in args else os.path.join(P, name + "_FINAL.mp4")
TMP = os.path.join(P, ".work", hook or "h1"); os.makedirs(TMP, exist_ok=True)

def run(cmd): return subprocess.run(cmd, capture_output=True, text=True, check=True)
def dur(p): return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).stdout)
F = lambda t: round(t * FPS)
clean = lambda s: s.lower().strip(".,?!…:;\"'«»")

# ---- 1. segments ---------------------------------------------------------------------------------
CLIPS = [(p, int(os.path.basename(p)[:2])) for p in sorted(glob.glob(os.path.join(CL, "[0-9][0-9]_*.mp4")))]
if hook:
    h = cfg["hooks"][hook]
    hclips = [(p, 0) for p in sorted(glob.glob(os.path.join(CL, h["dir"], "H0[0-9]_*.mp4")))]
    rep = set(h["replaces"])
    first = min(i for i, c in enumerate(CLIPS) if c[1] in rep)
    CLIPS = [c for c in CLIPS[:first] if c[1] not in rep] + hclips + [c for c in CLIPS[first:] if c[1] not in rep]
if not CLIPS: sys.exit(f"no clips in {CL}")
segs, face_at = [], None
for path, line in CLIPS:
    key = os.path.basename(path)[:-4]
    words = [w for w in json.load(open(os.path.join(TR, key + ".json")))["words"] if w["type"] == "word"]
    if key in LAST_WORD:
        k = next(i for i, w in enumerate(words) if clean(w["text"]).startswith(LAST_WORD[key]))
        words = words[:k + 1]
    head = HEAD
    if key in FIRST_WORD:
        k = next(i for i, w in enumerate(words) if clean(w["text"]) == FIRST_WORD[key])
        if k: head = min(HEAD, (words[k]["start"] - words[k - 1]["end"]) / 2)
        words = words[k:]
    clip_len = dur(path)
    a, pieces = max(0.0, words[0]["start"] - head), []
    for w0, w1 in zip(words, words[1:]):
        if key in NO_CUT_AFTER and clean(w0["text"]).startswith(NO_CUT_AFTER[key]):
            continue
        keep = KEEP
        if key in BEAT_AFTER and clean(w0["text"]).startswith(BEAT_AFTER[key][0]): keep = BEAT_AFTER[key][1]
        if w1["start"] - w0["end"] >= max(PAUSE_MIN, 2 * keep + 0.1):
            pieces.append((a, w0["end"] + keep)); a = w1["start"] - keep
    pieces.append((a, min(clip_len - 0.05, words[-1]["end"] + TAIL)))
    if REC and line == REC["line"]:
        s, e = pieces[0][0], pieces[-1][1]
        end_hold = REC.get("end_hold", 1.2)
        if REC.get("until_word"):
            ru = next(w for w in words if clean(w["text"]).startswith(REC["until_word"]))
            nxt = words[words.index(ru) + 1]
            m = (ru["end"] + nxt["start"]) / 2
            pieces = [(s, m, "rec"), (m, min(clip_len - 0.05, e + end_hold), None)]
        else:
            pieces = [(s, e, "rec"), (e, min(clip_len - 0.05, e + end_hold), None)]
    for k, pc in enumerate(pieces):
        segs.append(dict(src=path, key=key, line=line, a=pc[0], b=pc[1], rec=len(pc) > 2 and pc[2] == "rec", first=k == 0, words=words))
    if FACE and line == FACE["line"]:
        fw = next(w for w in words if clean(w["text"]).startswith(FACE["word"]))
        face_at = (len(segs) - len(pieces), fw["start"])
for g in segs:
    g["n"] = F(g["b"] - g["a"])
t = 0
for i, g in enumerate(segs):
    g["o"] = t; t += g["n"]
    g["xf"] = 0 if i == 0 else F(XF_JOIN if g["first"] or g["rec"] or segs[i - 1]["rec"] else XF_CUT)
talk_total = t
outro_n, outro_xf = (F(dur(OUTRO)), F(XF_JOIN)) if OUTRO else (0, 0)
total = t + outro_n

face_t = None
if FACE:
    if face_at is None: sys.exit(f"face_card word '{FACE['word']}' not found in line {FACE['line']}")
    si, st = face_at
    for g in segs[si:]:
        if g["line"] == FACE["line"] and g["a"] <= st <= g["b"]:
            face_t = (g["o"] + F(st - g["a"])) / FPS
            break

# ---- 2. captions (optional): words mapped onto the output timeline --------------------------------
ass = None
if CAPS.get("enabled"):
    ow = []
    for g in segs:
        for w in g["words"]:
            if g["a"] <= w["start"] < g["b"] and not re.match(r"^\[.*\]$", w["text"]):
                ow.append(dict(text=w["text"], s=(g["o"] + (w["start"] - g["a"]) * FPS) / FPS,
                               e=(g["o"] + (min(w["end"], g["b"]) - g["a"]) * FPS) / FPS, rec=g["rec"]))
    groups, cur = [], []
    for w in ow:
        cur.append(w)
        if len(cur) >= CAPS.get("words_per_group", 3) or re.search(r"[.,:?!…]$", w["text"]): groups.append(cur); cur = []
    if cur: groups.append(cur)
    hl = [x.lower() for x in CAPS.get("highlight", [])]
    col = CAPS.get("highlight_ass", "&H5CD4FF&")
    tsf = lambda x: f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
    ev = []
    for i, gr in enumerate(groups):
        s = gr[0]["s"]; e = min(groups[i + 1][0]["s"] if i + 1 < len(groups) else talk_total / FPS, gr[-1]["e"] + 0.6)
        keyw = next((x["text"] for x in gr if clean(x["text"]) in hl), max((x["text"] for x in gr), key=lambda z: len(clean(z))))
        parts = [("{\\c" + col + "}" + x["text"] + "{\\c&HFFFFFF&}") if x["text"] == keyw else x["text"] for x in gr]
        txt = (" ".join(parts[:-1]) + ("\\N" if len(parts) == 3 else " ") + parts[-1]) if len(parts) > 1 else parts[0]
        ev.append(f"Dialogue: 0,{tsf(s)},{tsf(e)},Cap,,0,0,0,,{txt}")
    ass = os.path.join(TMP, "caps.ass")
    size, marg = CAPS.get("size", 78) * H // 1280, int(H * (1 - CAPS.get("y", 0.60)))
    open(ass, "w").write(f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\n\n[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Cap,{CAPS.get('font', 'Plus Jakarta Sans ExtraBold')},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,4,3,2,60,60,{marg},1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n" + "\n".join(ev) + "\n")

# ---- 3. render -----------------------------------------------------------------------------------
inputs, ch = [], []
FIT = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}"
for i, g in enumerate(segs):
    ext = segs[i + 1]["xf"] if i + 1 < len(segs) else outro_xf
    n = g["n"] + ext
    if g["rec"]:
        rp = p_(REC["file"]); sp = dur(rp) / (n / FPS); g["sp"] = sp
        inputs += ["-i", rp]
        crop = f"crop={REC['crop']}," if REC.get("crop") else ""
        ch.append(f"[{i}:v]{crop}setpts=(PTS-STARTPTS)/{sp:.5f},fps={FPS},{FIT},"
                  f"tpad=stop_mode=clone:stop_duration=1,trim=end_frame={n},setpts=PTS-STARTPTS,settb=AVTB,setsar=1,format=yuv420p[v{i}]")
    else:
        inputs += ["-ss", f"{g['a']:.4f}", "-i", g["src"]]
        ch.append(f"[{i}:v]fps={FPS},{FIT},unsharp=5:5:0.45:5:5:0.0,tpad=stop_mode=clone:stop_duration=1,trim=end_frame={n},"
                  f"setpts=PTS-STARTPTS,settb=AVTB,setsar=1,format=yuv420p[v{i}]")
nxt = len(segs)
prev = "v0"
for i in range(1, len(segs)):
    ch.append(f"[{prev}][v{i}]xfade=transition=fade:duration={segs[i]['xf'] / FPS:.4f}:offset={segs[i]['o'] / FPS:.4f}[x{i}]")
    prev = f"x{i}"
if OUTRO:
    inputs += ["-i", OUTRO]
    ch.append(f"[{nxt}:v]fps={FPS},{FIT},setsar=1,trim=end_frame={outro_n},setpts=PTS-STARTPTS,settb=AVTB,format=yuv420p[vout0]")
    ch.append(f"[{prev}][vout0]xfade=transition=fade:duration={outro_xf / FPS:.4f}:offset={talk_total / FPS:.4f}[vcat]")
    prev = "vcat"; nxt += 1
if FACE:
    inputs += ["-loop", "1", "-t", f"{FACE.get('dur', 3.0) + 0.2:.2f}", "-i", p_(FACE["file"])]
    R, BW, FD = 26, 8, FACE.get("dur", 3.0)
    crop = f"crop={FACE['crop']}," if FACE.get("crop") else ""
    ch.append(f"[{nxt}:v]{crop}scale={FACE.get('width', 560)}:-2:flags=lanczos,pad=iw+{2 * BW}:ih+{2 * BW}:{BW}:{BW}:white,format=rgba,"
              f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='if(gt(abs(W/2-X),W/2-{R})*gt(abs(H/2-Y),H/2-{R}),"
              f"if(lte(hypot({R}-(W/2-abs(W/2-X)),{R}-(H/2-abs(H/2-Y))),{R}),255,0),255)',"
              f"fade=t=in:st=0:d=0.2:alpha=1,fade=t=out:st={FD - 0.2:.2f}:d=0.2:alpha=1,setpts=PTS+{face_t:.3f}/TB[face]")
    ch.append(f"[{prev}][face]overlay=x=(W-w)/2:y={FACE.get('y', 280)}:enable='between(t,{face_t:.3f},{face_t + FD:.3f})':eof_action=pass[vf]")
    prev = "vf"; nxt += 1
if ass:
    fd = p_(CAPS.get("fonts_dir", "fonts"))
    ch.append(f"[{prev}]ass={ass}" + (f":fontsdir={fd}" if os.path.isdir(fd) else "") + "[vc]")
    prev = "vc"
ch.append(f"[{prev}]format=yuv420p[vout]")
# voice: each clip's own audio over the same ranges, silence under the outro
srcs = sorted({g["src"] for g in segs})
ai = nxt
for s in srcs: inputs += ["-i", s]
for i, g in enumerate(segs):
    d = g["n"] / FPS
    ch.append(f"[{ai + srcs.index(g['src'])}:a]atrim={g['a']:.4f}:{g['a'] + d:.4f},asetpts=PTS-STARTPTS,aresample=48000,"
              f"aformat=channel_layouts=mono,highpass=f=70,afade=t=in:d=0.006,afade=t=out:st={max(0, d - 0.006):.4f}:d=0.006[a{i}]")
if OUTRO: ch.append(f"anullsrc=r=48000:cl=mono,atrim=0:{outro_n / FPS:.4f}[asil]")
ch.append("".join(f"[a{i}]" for i in range(len(segs))) + ("[asil]" if OUTRO else "") +
          f"concat=n={len(segs) + (1 if OUTRO else 0)}:v=0:a=1[voice]")
gap_report = ""
if MUSIC.get("file"):
    def lvl(f, extra=()):
        r = subprocess.run(["ffmpeg", "-i", f, *extra, "-af", "volumedetect", "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
        return float(re.search(r"mean_volume: (-?[\d.]+)", r).group(1))
    vl = sum(lvl(s) for s in srcs) / len(srcs); ml = lvl(p_(MUSIC["file"]))
    gap = MUSIC.get("gap_db", 18); mv = 10 ** ((vl - gap - ml) / 20)
    mi = ai + len(srcs); inputs += ["-stream_loop", "-1", "-i", p_(MUSIC["file"])]
    T = total / FPS
    ch.append(f"[voice]asplit[v1][v2];[{mi}:a]aresample=48000,aformat=channel_layouts=mono,atrim=0:{T:.3f},afade=t=in:d=0.8,"
              f"afade=t=out:st={T - 1.5:.3f}:d=1.5,volume={mv:.4f}[m];[m][v2]sidechaincompress=threshold=0.03:ratio=3:attack=20:release=400[md];"
              f"[v1][md]amix=inputs=2:normalize=0[araw]")
    gap_report = f"music {gap} dB under voice (vol {mv:.3f}) {'OK' if gap >= 15 else '<-- TOO LOUD'}"
else:
    ch.append("[voice]anull[araw]")
pre = os.path.join(TMP, "edit_premaster.mov")
run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inputs, "-filter_complex", ";".join(ch),
     "-map", "[vout]", "-map", "[araw]", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
     "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "pcm_s16le", "-t", f"{total / FPS:.4f}", pre])

# ---- 4. loudness -14 LUFS / -1.5 dBTP, final encode ---------------------------------------------
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", pre, "-vn", "-af", "pan=stereo|c0=c0|c1=c0,loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
                    "-f", "null", "-"], capture_output=True, text=True).stderr
m = json.loads(r[r.rindex("{"):])
ln = (f"pan=stereo|c0=c0|c1=c0,loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
      f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,"
      f"alimiter=limit=0.84:level=disabled,aresample=48000")
run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", pre, "-map", "0:v", "-map", "0:a",
     "-c:v", "libx264", "-profile:v", "main", "-bf", "0", "-g", str(FPS), "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
     "-af", ln, "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", OUT])

edit_list = os.path.join(P, name + "_EDIT_LIST.txt")
warn = [f"  WARNING screen rec plays x{g['sp']:.2f} (>3x looks rushed: move until_word later)" for g in segs if g.get("sp", 0) > 3]
with open(edit_list, "w") as f:
    f.write(f"final {total / FPS:.2f}s ({len(segs)} shots" + (f" + outro {outro_n / FPS:.2f}s" if OUTRO else "") + ")"
            + (f", face card at {face_t:.2f}s" if face_t is not None else "") + (", captions burned" if ass else ", no captions")
            + (f", {gap_report}" if gap_report else "") + "\n" + "\n".join(warn) + "\n\n")
    for g in segs:
        f.write(f"out {g['o'] / FPS:7.2f}  line {g['line']:02d} {g['key'][:22]:22s} in {g['a']:5.2f}-{g['b']:5.2f}  "
                f"{'SCREEN REC x%.2f' % g['sp'] if g['rec'] else 'talk'}  in:{'dissolve %.2fs' % (g['xf'] / FPS) if g['xf'] else 'start'}\n")
    if OUTRO: f.write(f"out {talk_total / FPS:7.2f}  OUTRO {os.path.basename(OUTRO)}\n")
print(open(edit_list).read() + f"-> {OUT}")
