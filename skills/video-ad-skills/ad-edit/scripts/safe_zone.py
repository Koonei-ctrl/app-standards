"""Meta safe areas for 9:16 ads: check that captions, text hooks, cards and other burned-in elements stay
inside the area Meta's own UI (profile row, CTA button, caption, right-hand icon column) does not cover.

Placements (fractions of a 1080x1920 frame, Meta's recommendation; top/bottom/left/right kept CLEAR):
  reels    top 14 %  bottom 35 %  sides 6 %      Facebook/Instagram Reels ads (CTA + caption pull the bottom deep)
  stories  top 14 %  bottom 20 %  sides 6 %      Stories ads
  feed45   top/bottom 14.8 % each (4:5 centre crop of 9:16)   Feed shows 9:16 creatives cropped to 4:5
  feed11   top/bottom 21.9 % each (1:1 centre crop)           older Feed / right column
Build to `reels`; it is the strictest at the bottom. feed45 is the strictest at the top.
Top/bottom bands FAIL; the side bands only WARN (centred text rarely reaches them, the right one is the icon column).

Usage:
  py -3 safe_zone.py sheet <video.mp4> [--every 1.0]
      Contact sheet with the bands drawn on every sampled frame -> <video>_SAFEZONE_SHEET.jpg. Look at it.
  py -3 safe_zone.py diff <clean_NOCAPTIONS.mp4> <final.mp4> [--end OUTRO_START_S] [--placements reels,feed45]
      Frame-by-frame difference between the clean master and the delivered file: anything that was burned on
      (captions, pills, hook text, cards) and lands inside a clear band is reported with its time range.
      FAIL for reels/feed45 by default (exit 1); stories/feed11 are reported as info.
  py -3 safe_zone.py pos <project_dir> [--placements reels,feed45]
      No video needed: reads project.json (captions size/y as assemble.py renders them, face_card y) and the
      captions-skill defaults, and says where each element's box lands. Use before rendering.
  py -3 safe_zone.py box <name> <y0_px> <y1_px> [--x0 X --x1 X] [--h 1920 --w 1080]
      Check any box you know the pixels of (e.g. a hook_text.html block: top 300, bottom 640).
"""
import argparse, json, os, re, subprocess, sys

PLACEMENTS = {            # top, bottom, left, right fractions to keep clear
    "reels":   (0.14, 0.35, 0.06, 0.06),
    "stories": (0.14, 0.20, 0.06, 0.06),
    "feed45":  (0.1484, 0.1484, 0.0, 0.0),
    "feed11":  (0.2188, 0.2188, 0.0, 0.0),
}
STRICT_DEFAULT = ["reels", "feed45"]

def probe(f):
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate:format=duration", "-of", "json", f],
                       capture_output=True, text=True).stdout
    j = json.loads(o); s = j["streams"][0]; n, d = s["r_frame_rate"].split("/")
    return int(s["width"]), int(s["height"]), int(n) / int(d), float(j["format"]["duration"])

def bands(W, H, names):
    """-> list of (placement, band_name, x, y, w, h) in pixels."""
    out = []
    for p in names:
        t, b, l, r = PLACEMENTS[p]
        out.append((p, "top", 0, 0, W, int(H * t)))
        out.append((p, "bottom", 0, H - int(H * b), W, int(H * b)))
        if l: out.append((p, "left", 0, 0, int(W * l), H))
        if r: out.append((p, "right", W - int(W * r), 0, int(W * r), H))
    return out

def check_box(name, y0, y1, x0, x1, W, H, names):
    """Report which clear bands a box [y0,y1]x[x0,x1] touches. Returns list of (placement, band, overlap_px)."""
    hits = []
    for p, bn, bx, by, bw, bh in bands(W, H, names):
        oy = min(y1, by + bh) - max(y0, by); ox = min(x1, bx + bw) - max(x0, bx)
        if oy > 0 and ox > 0: hits.append((p, bn, oy if bn in ("top", "bottom") else ox))
    return hits

def suggest(y0, y1, x0, x1, W, H, names, strict):
    """nearest y0 (same height) whose box clears every strict top/bottom band; None if the box is taller than the safe middle"""
    h = y1 - y0; top = max(int(H * PLACEMENTS[p][0]) for p in strict); bot = min(H - int(H * PLACEMENTS[p][1]) for p in strict)
    if h > bot - top: return None
    return min(max(y0, top), bot - h)

def fmt_hits(name, y0, y1, hits, strict, x0=0, x1=None, W=1080, H=1920, names=None):
    if not hits: return f"PASS  {name:<22} y {y0}-{y1}px: inside every safe area"
    s = ", ".join(f"{p}/{b} by {o}px" for p, b, o in hits)
    lvl = "FAIL" if any(p in strict and b in ("top", "bottom") for p, b, _ in hits) else "WARN"   # sides only warn
    out = f"{lvl}  {name:<22} y {y0}-{y1}px: overlaps {s}"
    if lvl == "FAIL":
        ny = suggest(y0, y1, x0, x1 if x1 is not None else W, W, H, names or strict, strict)
        out += f"\n      nearest passing: y {ny}-{ny + (y1 - y0)}px (centre {(ny + (y1 - y0) / 2) / H:.2f})" if ny is not None else "\n      no passing position at this height: shrink it or shorten the text"
    return out

# ---------------------------------------------------------------------------------------------------
def cmd_sheet(a):
    W, H, fps, dur = probe(a.video)
    draw = []
    col = {"reels": "red@0.35", "stories": "orange@0.25", "feed45": "blue@0.25", "feed11": "cyan@0.15"}
    for p, bn, x, y, w, h in bands(W, H, a.placements):
        draw.append(f"drawbox=x={x}:y={y}:w={w}:h={h}:color={col[p]}:t=fill")
    # thin edge lines so stacked translucent boxes still read
    for p, bn, x, y, w, h in bands(W, H, a.placements):
        draw.append(f"drawbox=x={x}:y={y}:w={w}:h={h}:color={col[p].split('@')[0]}:t=3")
    n = max(1, int(dur / a.every)); cols = 6; rows = -(-n // cols)
    out = os.path.splitext(a.video)[0] + "_SAFEZONE_SHEET.jpg"
    vf = f"fps=1/{a.every}," + ",".join(draw) + f",scale=270:-1,tile={cols}x{rows}"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", a.video, "-vf", vf, "-frames:v", "1", "-q:v", "3", out], check=True)
    print(f"wrote {out}  ({n} frames, red=reels clear bands, orange=stories bottom, blue=feed 4:5 crop)")
    print("Anything you must read (captions, hook words, prices, CTA, logo) has to sit in the unshaded middle.")

def band_diff_ranges(clean, final, x, y, w, h, fps, end, thr_px=40, thr_frac=0.004):
    """Per-frame fraction of pixels in the band whose luma differs by > thr_px. Returns merged time ranges."""
    k = 4                                                     # analyse at quarter size, 12 fps: ~15x faster, same verdict
    x, y, w, h = x // k, y // k, max(1, w // k), max(1, h // k)
    fc = (f"[0:v]fps=12,scale=iw/{k}:ih/{k}[a];[1:v]fps=12,scale=iw/{k}:ih/{k}[b];[a][b]blend=all_mode=difference,format=gray,"
          f"crop={w}:{h}:{x}:{y},lutyuv=y='if(gt(val,{thr_px}),255,0)',signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-")
    cmd = ["ffmpeg", "-v", "error", "-i", clean, "-i", final, "-filter_complex", fc, "-an", "-f", "null", "-"]
    fps = 12
    o = subprocess.run(cmd, capture_output=True, text=True).stdout
    bad, t = [], None
    for ln in o.splitlines():
        m = re.search(r"pts_time:([\d.]+)", ln)
        if m: t = float(m.group(1)); continue
        m = re.search(r"YAVG=([\d.]+)", ln)
        if m and t is not None and (end is None or t < end) and float(m.group(1)) / 255 > thr_frac: bad.append(t)
    rng = []
    for t in bad:
        if rng and t - rng[-1][1] <= 1.5 / fps + 1e-3: rng[-1][1] = t
        else: rng.append([t, t])
    return [(a, b) for a, b in rng if b - a >= 0.15]      # ignore single-frame flickers

def cmd_diff(a):
    W, H, fps, dur = probe(a.final); W2, H2, _, dur2 = probe(a.clean)
    if (W, H) != (W2, H2): sys.exit(f"size mismatch: clean {W2}x{H2} vs final {W}x{H}")
    if abs(dur - dur2) > 0.1: print(f"note: durations differ (clean {dur2:.2f}s, final {dur:.2f}s)")
    fails, warns = [], []
    for p, bn, x, y, w, h in bands(W, H, a.placements):
        r = band_diff_ranges(a.clean, a.final, x, y, w, h, fps, a.end)
        if not r: print(f"ok    {p:<8}{bn:<7} clear"); continue
        txt = ", ".join(f"{s:.2f}-{e:.2f}s" for s, e in r[:8]) + (" ..." if len(r) > 8 else "")
        tot = sum(e - s for s, e in r)
        line = f"{p:<8}{bn:<7} burned-in content for {tot:.1f}s: {txt}"
        hard = p in a.strict and bn in ("top", "bottom")                   # side bands (icon column) only warn
        (fails if hard else warns).append(line); print(("FAIL  " if hard else "WARN  ") + line)
    print()
    if fails:
        print(f"FAIL: {len(fails)} band(s) of {'/'.join(a.strict)} carry burned-in content. Move captions up (--y) / hook text down,"
              " or accept on purpose and say so in the delivery note."); sys.exit(1)
    print("PASS: nothing burned into the strict safe areas" + (f" ({len(warns)} softer placement warning(s))" if warns else ""))

def cmd_pos(a):
    P = a.project; cfg = json.load(open(os.path.join(P, "project.json")))
    W, H = cfg.get("width", 1080), cfg.get("height", 1920); strict = a.strict; names = a.placements
    print(f"frame {W}x{H}; strict placements: {', '.join(strict)}\n")
    caps = cfg.get("captions") or {}
    size = caps.get("size", 78) * H // 1280; yb = int(H * caps.get("y", 0.60))
    print(fmt_hits("assemble.py captions", yb - 2 * size - 8, yb, check_box("", yb - 2 * size - 8, yb, 60, W - 60, W, H, names), strict)
          + f"   (project.json captions.y={caps.get('y', 0.60)}, 2 lines of {size}px, bottom-anchored)")
    S = a.caption_size * H / 1920; yc = H * a.caption_y
    print(fmt_hits("captions skill", int(yc - S * 0.6), int(yc + S * 0.6), check_box("", int(yc - S * 0.6), int(yc + S * 0.6), 60, W - 60, W, H, names), strict)
          + f"   (--y {a.caption_y} --size {a.caption_size})")
    fc = cfg.get("face_card")
    if fc:
        y0 = fc.get("y", 280); h = fc.get("h", 420)
        print(fmt_hits("face_card", y0, y0 + h, check_box("", y0, y0 + h, 0, W, W, H, names), strict) + f"   (face_card.y={y0}, assumed height {h}px; pass --face-h)")
    print(fmt_hits("hook_text.html (top)", a.hook_top, a.hook_top + a.hook_h, check_box("", a.hook_top, a.hook_top + a.hook_h, 70, W - 70, W, H, names), strict)
          + f"   (template .wrap top:{a.hook_top}px, ~{a.hook_h}px for 2 lines)")
    t, b, l, r = PLACEMENTS["reels"]; t2 = PLACEMENTS["feed45"][0]
    print(f"\nsafe middle for text (reels bottom + feed45 top): y {int(H * t2)}-{int(H * (1 - b))}px, x {int(W * l)}-{int(W * (1 - r))}px")

def cmd_box(a):
    hits = check_box(a.name, a.y0, a.y1, a.x0, a.x1 if a.x1 else a.w, a.w, a.h, a.placements)
    print(fmt_hits(a.name, a.y0, a.y1, hits, a.strict)); sys.exit(1 if any(p in a.strict and b in ("top", "bottom") for p, b, _ in hits) else 0)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--placements", default="reels,stories,feed45", help="comma list to report on")
    ap.add_argument("--strict", default=",".join(STRICT_DEFAULT), help="placements that FAIL (exit 1)")
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("sheet"); s.add_argument("video"); s.add_argument("--every", type=float, default=1.0); s.set_defaults(f=cmd_sheet)
    d = sp.add_parser("diff"); d.add_argument("clean"); d.add_argument("final"); d.add_argument("--end", type=float, help="ignore after this time (outro)"); d.set_defaults(f=cmd_diff)
    p = sp.add_parser("pos"); p.add_argument("project"); p.add_argument("--caption-y", type=float, default=0.60); p.add_argument("--caption-size", type=int, default=66)
    p.add_argument("--hook-top", type=int, default=300); p.add_argument("--hook-h", type=int, default=340); p.add_argument("--face-h", type=int, default=420); p.set_defaults(f=cmd_pos)
    b = sp.add_parser("box"); b.add_argument("name"); b.add_argument("y0", type=int); b.add_argument("y1", type=int); b.add_argument("--x0", type=int, default=0); b.add_argument("--x1", type=int, default=0)
    b.add_argument("--w", type=int, default=1080); b.add_argument("--h", type=int, default=1920); b.set_defaults(f=cmd_box)
    a = ap.parse_args(); a.placements = [x for x in a.placements.split(",") if x]; a.strict = [x for x in a.strict.split(",") if x]
    for x in a.placements + a.strict:
        if x not in PLACEMENTS: sys.exit(f"unknown placement {x}; choose from {', '.join(PLACEMENTS)}")
    a.f(a)
