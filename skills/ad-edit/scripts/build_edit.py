"""Build an ad from an EDL. Usage: py -3 build_edit.py <project> [--edl _build/edl.tsv] [--sfx _build/sfx.tsv]
   [--vo _build/_vo.wav] [--outro 00_REF/OUTRO.mp4] [--music 02_AUDIO/MUSIC.mp3 --music-mode outro|bed] --out NAME.mp4

edl.tsv (tab-separated, '#' comments), times in seconds on the voice timeline:
  start  end  kind  src            in     flags
  0.00   5.46 G     _build/gfx2/hook.mp4  0      -          full-screen graphic
  5.46   6.94 C     09_bench_easy  3.3    P              b-roll clip from the clips dir (P = punch-in 1.0->1.08)
  14.36  17.54 S    09_bench_easy|10_bus_lost  1.0|0.3  y=120|y=60   split screen top|bottom, crop y from face_safe.py
  5.46   11.10 O    _build/gfx2/ov_corner.mov  0  -           alpha overlay over that range
flags: P punch-in, Z zoom-through entrance (fast 1.18->1 scale with blur, use after a whoosh), y=N crop offset (C/S),
       X=0.2 dissolve INTO this row over 0.2 s (the previous row is rendered 0.2 s longer so the timeline does not move)
--outro-xfade 0.4: crossfade picture and sound into the outro instead of a hard cut (0 = hard cut, the old default)
sfx.tsv: time  file(relative to 02_AUDIO/sfx)  gain_db  [trim_seconds]
Writes <out> (clean, no captions). Captions: run the captions skill afterwards on a voice-only copy."""
import argparse, json, os, subprocess

ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--edl", default="_build/edl.tsv")
ap.add_argument("--sfx", default="_build/sfx.tsv"); ap.add_argument("--vo", default="_build/_vo.wav")
ap.add_argument("--outro", default="00_REF/OUTRO.mp4"); ap.add_argument("--music"); ap.add_argument("--music-mode", default="outro")
ap.add_argument("--out", required=True); ap.add_argument("--fps", type=int, default=24); ap.add_argument("--outro-xfade", type=float, default=0.0)
A = ap.parse_args(); P = os.path.abspath(A.project); J = lambda *x: os.path.join(P, *x)
W, H, FPS = 1080, 1920, A.fps; TMP = J("_build", "_edit"); os.makedirs(TMP, exist_ok=True)
def ff(args): subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + args, check=True)
dur = lambda f: float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).decode())
rows = [l.rstrip("\n").split("\t") for l in open(J(A.edl), encoding="utf-8") if l.strip() and not l.startswith("#")]
clipdir = lambda P, cfg: os.path.join(P, cfg.get("clips_dir") or ("03_CLIPS_SEEDANCE_480p" if os.path.isdir(os.path.join(P, "03_CLIPS_SEEDANCE_480p")) else "03_CLIPS"))  # models.clips_dir
CL = clipdir(P, json.load(open(J("project.json"), encoding="utf-8")) if os.path.exists(J("project.json")) else {})
clip = lambda s: os.path.join(CL, s + ".mp4")
ENC = ["-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS), "-an"]

def motion(flags, L, w=W, h=H):
    """scale/crop chain for punch-in and zoom-through on a w x h canvas"""
    f = []
    if "Z" in flags: f.append(f"scale=w='{w}*(1+0.18*max(0,1-t/0.22))':h=-2:eval=frame,crop={w}:{h},boxblur=12:enable='lt(t,0.10)'")
    if "P" in flags: f.append(f"scale=w='{w}*(1+0.08*t/{L:.3f})':h=-2:eval=frame,crop={w}:{h}")
    return ("," + ",".join(f)) if f else ""
def xdur(flags):
    for x in flags.replace("|", ",").split(","):
        for y in [x[i:] for i in range(len(x))]:
            if y.startswith("X="):
                try: return float(y[2:])
                except ValueError: return 0.0
    return 0.0
def yoff(flags, default):
    for x in flags.split(","):
        if x.startswith("y="): return x[2:]
    return default

segs, overlays, n, xfs = [], [], 0, []
vrows = [r for r in rows if r[2] != "O"]
for r in rows:
    st, en, kind, src = float(r[0]), float(r[1]), r[2], r[3]; inp = r[4] if len(r) > 4 else "0"; fl = r[5] if len(r) > 5 else "-"
    L = round((en - st) * FPS) / FPS
    if kind != "O":
        k = vrows.index(r); nxt = vrows[k + 1] if k + 1 < len(vrows) else None
        L += round(xdur(nxt[5] if nxt and len(nxt) > 5 else "-") * FPS) / FPS
        xfs.append(xdur(fl))
    if kind == "O": overlays.append((st, en, J(src))); continue
    o = os.path.join(TMP, f"s{n:02d}.mp4"); n += 1
    if kind == "G":
        ff(["-ss", inp, "-i", J(src), "-t", f"{L:.3f}", "-vf", f"scale={W}:{H},setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration=2" + motion(fl, L)] + ["-t", f"{L:.3f}"] + ENC + [o])
    elif kind == "C":
        y = yoff(fl, "(ih-oh)/2")
        ff(["-ss", inp, "-i", clip(src), "-t", f"{L:.3f}", "-vf", f"scale={W}:-2,crop={W}:{H}:0:{y},setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration=2" + motion(fl, L)] + ["-t", f"{L:.3f}"] + ENC + [o])
    elif kind == "S":
        (a, b), (ia, ib) = src.split("|"), inp.split("|"); ys = (fl.split("|") + ["-", "-"])[:2]
        ya, yb = yoff(ys[0], "0"), yoff(ys[1], "0"); hh = H // 2
        ff(["-ss", ia, "-i", clip(a), "-ss", ib, "-i", clip(b), "-filter_complex",
            f"[0]scale={W}:-2,crop={W}:{hh}:0:{ya},setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration=3[t];"
            f"[1]scale={W}:-2,crop={W}:{hh}:0:{yb},setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration=3[u];"
            f"[t][u]vstack,drawbox=x=0:y={hh-5}:w={W}:h=10:color=0xF7F7F5:t=fill", "-t", f"{L:.3f}"] + ENC + [o])
    segs.append(o)
body = os.path.join(TMP, "body.mp4")
if any(xfs[1:]):
    ins_, fc_, last, t = [], [], "0:v", dur(segs[0]) if segs else 0
    for i, sg in enumerate(segs): ins_ += ["-i", sg]
    for i in range(1, len(segs)):
        d = xfs[i]
        if d > 0: fc_.append(f"[{last}][{i}:v]xfade=transition=fade:duration={d:.3f}:offset={t - d:.3f}[x{i}]"); t += dur(segs[i]) - d
        else: fc_.append(f"[{last}][{i}:v]concat=n=2:v=1:a=0[x{i}]"); t += dur(segs[i])
        last = f"x{i}"
    ff(ins_ + ["-filter_complex", ";".join(fc_), "-map", f"[{last}]"] + ENC + [body])
else:
    lst = os.path.join(TMP, "list.txt"); open(lst, "w").write("".join(f"file '{s.replace(os.sep, '/')}'\n" for s in segs))
    ff(["-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", body])
if overlays:
    ins, fc, last = ["-i", body], "", "0:v"
    for i, (st, en, f) in enumerate(overlays):
        ins += ["-itsoffset", f"{st:.3f}", "-i", f]
        fc += f"[{last}][{i+1}:v]overlay=0:0:eof_action=pass:enable='between(t,{st:.3f},{en:.3f})'[v{i}];"; last = f"v{i}"
    b2 = os.path.join(TMP, "body_ov.mp4"); ff(ins + ["-filter_complex", fc.rstrip(";"), "-map", f"[{last}]"] + ENC + [b2]); body = b2
BODY_D = dur(body)

# ---- audio: voice + sfx (+ music) ----
nin = lambda: sum(1 for x in ins if x == "-i")   # count real inputs (-stream_loop adds args, not inputs)
ins, parts = ["-i", J(A.vo)], ["[0:a]aresample=48000,aformat=channel_layouts=mono,apad,atrim=0:%.3f[vo]" % BODY_D]
mix = ["[vo]"]
if os.path.exists(J(A.sfx)):
    for k, l in enumerate(x for x in open(J(A.sfx), encoding="utf-8") if x.strip() and not x.startswith("#")):
        c = l.rstrip("\n").split("\t"); t, f, g = float(c[0]), c[1], float(c[2]); tr = f",atrim=0:{c[3]}" if len(c) > 3 else ""
        ins += ["-i", J("02_AUDIO", "sfx", f)]; i = nin() - 1
        parts.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=mono{tr},afade=t=out:st=0:d=0.01:curve=nofade,volume={g}dB,adelay={int(t*1000)}:all=1[x{k}]"); mix.append(f"[x{k}]")
if A.music and A.music_mode == "bed":
    ins += ["-stream_loop", "-1", "-i", J(A.music)]; i = nin() - 1
    parts.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=mono,volume=0.04,atrim=0:{BODY_D:.3f}[mb]"); mix.append("[mb]")
parts.append(f"{''.join(mix)}amix=inputs={len(mix)}:normalize=0,atrim=0:{BODY_D:.3f}[a]")
bav = os.path.join(TMP, "body_av.mp4")
ff(ins + ["-i", body, "-filter_complex", ";".join(parts), "-map", f"{nin()}:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", bav])

# ---- outro (music in the outro by default) ----
o_ins = ["-i", bav, "-i", J(A.outro)]; mfc = "[1:a]aresample=48000,aformat=channel_layouts=mono[oa];"
if A.music:
    o_ins += ["-i", J(A.music)]
    mfc = f"[2:a]aresample=48000,aformat=channel_layouts=mono,afade=t=in:d=0.15,volume=0.35,atrim=0:{dur(J(A.outro)):.3f}[om];[1:a]aresample=48000,aformat=channel_layouts=mono[o1];[o1][om]amix=inputs=2:normalize=0[oa];"
ff(o_ins + ["-filter_complex",
    f"[0:v]fps={FPS},setsar=1[a];[1:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1[b];"
    f"[0:a]aformat=channel_layouts=mono[aa];{mfc}" + (f"[a][b]xfade=transition=fade:duration={A.outro_xfade:.3f}:offset={BODY_D - A.outro_xfade:.3f}[v];[aa][oa]acrossfade=d={A.outro_xfade:.3f}:c1=tri:c2=tri[x];[x]loudnorm=I=-14:TP=-1.5[y]"
    if A.outro_xfade > 0 else "[a][aa][b][oa]concat=n=2:v=1:a=1[v][x];[x]loudnorm=I=-14:TP=-1.5[y]"),
    "-map", "[v]", "-map", "[y]", "-c:v", "libx264", "-profile:v", "main", "-bf", "0", "-crf", "18", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", J(A.out)])
print("DONE", A.out, f"body {BODY_D:.2f}s")
