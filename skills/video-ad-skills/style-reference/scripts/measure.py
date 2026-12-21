"""measure.py - numbers the eye gets wrong, read straight from the reference while studying it.
Usage: python3 measure.py <reference/study.mp4> [--out study/measure.json] [--step 0.5]
For every sampled frame it finds:
  bg          the flat background colour (paper/board) and how much of the frame is flat (the "board" share)
  footage     the box of photographic content (high local detail): x,y,w,h as shares of the frame, its aspect, and what share of
              the frame it covers -> the "footage card" when it is smaller than ~0.9 of the frame, "full frame" otherwise
  graphics    ink blobs on the flat area outside the footage and the text band: each blob's width as a share of the frame
              WIDTH, the largest one, their count, and the vertical span they occupy
  text        the band of small horizontal detail just below the footage (captions): its y centre and height as shares
  horizon     a long thin dark horizontal line, if any (y share, width share)
  empty       share of frame rows with nothing but background (the dead space)
Across the whole clip:
  states      runs of consecutive frames with the same layout state (full | card | board-only)
  still       longest stretch with no visible change, overall and per region (footage box / graphics area): the "frozen" test
  drift       x-centroid of the ink mass over time: a steady move = the row/motif sliding
Writes JSON + prints a short report. Needs numpy + OpenCV (effects venv)."""
import argparse, json, subprocess, sys, numpy as np
try: import cv2
except ImportError: sys.exit("needs OpenCV: run with ~/.claude/skills/effects/.venv/bin/python")
ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("--out", default=None); ap.add_argument("--step", type=float, default=0.5)
A = ap.parse_args()
cap = cv2.VideoCapture(A.video); fps = cap.get(cv2.CAP_PROP_FPS) or 30; n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); W = int(cap.get(3)); H = int(cap.get(4))
every = max(1, int(round(fps * A.step)))
def analyse(img):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    # local detail: std-dev per cell (cell ~ 1/45 of the width)
    cell = max(8, g.shape[1] // 45); hh, ww = g.shape[0] // cell, g.shape[1] // cell
    cells = g[:hh * cell, :ww * cell].reshape(hh, cell, ww, cell).swapaxes(1, 2).reshape(hh, ww, -1)
    sd = cells.std(axis=2); mean = cells.mean(axis=2)
    flat = sd < 6
    # background colour = median of flat cells (in BGR)
    small = cv2.resize(img, (ww, hh), interpolation=cv2.INTER_AREA)
    bg = np.median(small[flat], axis=0) if flat.sum() > 10 else np.median(small.reshape(-1, 3), axis=0)
    bg_hex = "#%02X%02X%02X" % (int(bg[2]), int(bg[1]), int(bg[0]))
    board_share = float(flat.mean())
    # photographic content: dense high-detail region (sd high and not a thin stroke): close + largest component
    # photographic content = a dense block of cells far from the background colour; thin ink is removed by an opening
    far = (np.abs(small.astype(int) - bg.astype(int)).sum(axis=2) > 60).astype(np.uint8)
    photo = cv2.morphologyEx(far, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    num, lab, stats, _ = cv2.connectedComponentsWithStats(photo)
    foot = None
    if num > 1:
        i = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA]); x, y, w, h, area = stats[i]
        fill = area / float(w * h) if w * h else 0
        if w * h > 0.04 * hh * ww and fill > 0.6:
            foot = dict(x=round(x / ww, 3), y=round(y / hh, 3), w=round(w / ww, 3), h=round(h / hh, 3), aspect=round((w * cell) / (h * cell), 2), share=round(w * h / (hh * ww), 3))
    state = "full" if (board_share < 0.3 or (foot and foot["share"] > 0.85)) else "card" if foot else "board-only"
    if state == "full": foot = dict(x=0.0, y=0.0, w=1.0, h=1.0, aspect=round(g.shape[1] / g.shape[0], 2), share=1.0)
    # ink on the board: cells much darker than bg (or strongly coloured), outside the footage box
    dark = (np.abs(small.astype(int) - bg.astype(int)).sum(axis=2) > 90)
    if foot:
        y0, y1 = int(foot["y"] * hh), int((foot["y"] + foot["h"]) * hh); x0, x1 = int(foot["x"] * ww), int((foot["x"] + foot["w"]) * ww)
        dark[max(0, y0 - 1):y1 + 1, max(0, x0 - 1):x1 + 1] = False
    ink = dark.astype(np.uint8)
    # text band: rows below the footage with many small alternations (caption line) -> rows where ink is wide but thin
    rows = ink.sum(axis=1) / ww
    text = None; graphics = []
    if foot and state == "card":
        below = np.arange(hh) > (foot["y"] + foot["h"]) * hh
        cand = np.where(below & (rows > 0.08))[0]
        if cand.size:
            # the first dense run after the card is the caption band
            runs = np.split(cand, np.where(np.diff(cand) > 1)[0] + 1); r = runs[0]
            if 1 <= len(r) <= max(2, int(0.06 * hh)):
                text = dict(y=round(float(r.mean() + 0.5) / hh, 3), h=round(len(r) / hh, 3)); ink[r[0]:r[-1] + 1, :] = 0
    # horizon: a row with a long continuous dark run and little ink around it
    horizon = None
    for yy in range(hh - 1, 0, -1):
        row = ink[yy];
        if row.mean() > 0.45:
            runs = np.split(np.where(row)[0], np.where(np.diff(np.where(row)[0]) > 1)[0] + 1); L = max(len(r) for r in runs)
            if L / ww > 0.45 and ink[max(0, yy - 2)].mean() < 0.3: horizon = dict(y=round((yy + 0.5) / hh, 3), w=round(L / ww, 3)); ink[max(0, yy - 1):yy + 2] = 0; break
    num, lab, stats, cent = cv2.connectedComponentsWithStats(cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)))
    for i in range(1, num):
        x, y, w, h, area = stats[i]
        if area >= 3: graphics.append(dict(x=round(x / ww, 3), y=round(y / hh, 3), w=round(w / ww, 3), h=round(h / hh, 3)))
    graphics.sort(key=lambda b: -b["w"] * b["h"])
    ink_rows = (ink.sum(axis=1) > 0)
    used = np.zeros(hh, bool); used |= ink_rows
    if foot: used[int(foot["y"] * hh):int((foot["y"] + foot["h"]) * hh) + 1] = True
    if text: used[int((text["y"] - text["h"] / 2) * hh):int((text["y"] + text["h"] / 2) * hh) + 1] = True
    empty = round(float(1 - used.mean()), 3)
    ys, xs = np.where(ink); drift = round(float(xs.mean() / ww), 3) if xs.size else None
    return dict(bg=bg_hex, board_share=round(board_share, 3), state=state, footage=foot, text=text, horizon=horizon,
                graphics=dict(count=len(graphics), largest_w=graphics[0]["w"] if graphics else 0, largest_h=graphics[0]["h"] if graphics else 0,
                              span_y=[round(min(b["y"] for b in graphics), 3), round(max(b["y"] + b["h"] for b in graphics), 3)] if graphics else None,
                              boxes=graphics[:6]), empty=empty, ink_x=drift), g, foot
samples = []; prev = None; still = dict(all=0.0, footage=0.0, graphics=0.0); run = dict(all=0.0, footage=0.0, graphics=0.0); still_at = dict(all=0, footage=0, graphics=0)
i = 0
while True:
    ok = cap.grab()
    if not ok: break
    if i % every == 0:
        ok, img = cap.retrieve(); t = i / fps
        a, g, foot = analyse(img); a["t"] = round(t, 2); samples.append(a)
        if prev is not None:
            d = cv2.absdiff(g, prev);
            regions = {"all": d}
            if foot:
                y0, y1 = int(foot["y"] * H), int((foot["y"] + foot["h"]) * H); x0, x1 = int(foot["x"] * W), int((foot["x"] + foot["w"]) * W)
                regions["footage"] = d[y0:y1, x0:x1]; m = np.ones_like(d, bool); m[y0:y1, x0:x1] = False; regions["graphics"] = d[m]
            for k, dd in regions.items():
                moved = (dd > 25).mean() > 0.004 if dd.size else False
                if moved: run[k] = 0.0
                else:
                    run[k] += A.step
                    if run[k] > still[k]: still[k] = run[k]; still_at[k] = round(t - run[k], 2)
        prev = g
    i += 1
# layout states as runs
states = []
for s in samples:
    if states and states[-1]["state"] == s["state"]: states[-1]["to"] = s["t"]
    else: states.append(dict(state=s["state"], **{"from": s["t"], "to": s["t"]}))
def med(key, where=None):
    v = [s for s in samples if (where is None or s["state"] == where)]
    vals = [key(s) for s in v if key(s) is not None]
    return round(float(np.median(vals)), 3) if vals else None
card = [s["footage"] for s in samples if s["state"] == "card" and s["footage"]]
summary = dict(
    duration=round(n / fps, 2), bg=max(set(s["bg"] for s in samples), key=[s["bg"] for s in samples].count),
    states=states,
    card=dict(aspect=med(lambda s: s["footage"]["aspect"], "card"), w=med(lambda s: s["footage"]["w"], "card"), h=med(lambda s: s["footage"]["h"], "card"),
              x=med(lambda s: s["footage"]["x"], "card"), y=med(lambda s: s["footage"]["y"], "card")) if card else None,
    text=dict(y=med(lambda s: s["text"] and s["text"]["y"], "card"), h=med(lambda s: s["text"] and s["text"]["h"], "card")),
    horizon=dict(y=med(lambda s: s["horizon"] and s["horizon"]["y"]), w=med(lambda s: s["horizon"] and s["horizon"]["w"])),
    graphics=dict(largest_w_median=med(lambda s: s["graphics"]["largest_w"] or None, "card"), largest_w_max=max((s["graphics"]["largest_w"] for s in samples), default=0),
                  span_y=[med(lambda s: s["graphics"]["span_y"] and s["graphics"]["span_y"][0], "card"), med(lambda s: s["graphics"]["span_y"] and s["graphics"]["span_y"][1], "card")]),
    empty_median=med(lambda s: s["empty"], "card"), still=dict(longest_s=still, starts_at=still_at),
    ink_x_drift=[(s["t"], s["ink_x"]) for s in samples if s["ink_x"] is not None][::max(1, len(samples) // 20)])
out = A.out or A.video.rsplit("/", 1)[0].replace("reference", "study") + "/measure.json"
json.dump(dict(summary=summary, samples=samples), open(out, "w"), indent=1)
S = summary
print(f"background {S['bg']}   states: " + ", ".join(f"{x['state']} {x['from']}-{x['to']}s" for x in states))
if S["card"]: print(f"footage card: aspect {S['card']['aspect']}  size {S['card']['w']} x {S['card']['h']} of the frame at x {S['card']['x']} y {S['card']['y']}")
if S["text"]["y"]: print(f"caption band: y {S['text']['y']}  height {S['text']['h']} of the frame")
if S["horizon"]["y"]: print(f"horizon line: y {S['horizon']['y']}  width {S['horizon']['w']}")
print(f"graphics: largest blob {S['graphics']['largest_w_median']} of the frame WIDTH (max {S['graphics']['largest_w_max']}), rows {S['graphics']['span_y']}")
print(f"empty rows (dead space) in card states: {S['empty_median']}")
print(f"longest still stretch: all {still['all']}s at {still_at['all']}s | footage {still['footage']}s | graphics {still['graphics']}s")
print(f"ink x-centroid over time (a steady fall = the row slides left): {S['ink_x_drift']}")
print("wrote", out)
