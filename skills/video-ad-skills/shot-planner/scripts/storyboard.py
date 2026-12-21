"""Time and check a STORYBOARD: the one plan every later step follows (frames, animatic, clips, edit).
Usage: py -3 storyboard.py <project> [--board _build/storyboard.tsv] [--gap 0.25] [--lead 0.08] [--handles 1.0]
       [--min-clip 4] [--cost-per-s 1.0] [--lipsync 04a,10a]
storyboard.tsv (tab separated, header row), one row per shot, in film order:
  shot   id, also the frame/clip file name (01_FRAMES/<shot>.png, <clips dir>/<shot>.mp4)
  line   voice slug (02_AUDIO/<slug>.mp3), or '-' for a silent shot
  cue    where the shot STARTS: '^' = first word of the line, or the exact script words it starts on ("and ten seconds later"),
         or '-' with beat for a silent shot. Cuts belong on phrase starts; the checker warns when a cue is mid-phrase.
  why    REQUIRED. What the viewer must understand or feel here that the previous shot did not give. No reason = no shot.
  shows  what is on screen (one line; becomes the frame/clip brief)
  size angle move   ECU/CU/MCU/MS/WS/INS (or 'MCU>CU' push) | EYE/LOW/HIGH/OTS/POV/DUTCH/TOP | static/push-in/.../still/freeze/reuse
  loc    scene id. Every shot of one loc is cropped/re-angled from ONE scene master (01_FRAMES/MASTER_<loc>.png).
  link   how it joins the previous shot: new (new scene: orient) | match (same scene, action continues) |
         time (time jump: needs a visible transition, say which in 'shows') | insert (screen/object)
  beat   extra silent seconds held at the END of the shot (reaction, freeze). Default 0.
  sync   (optional column) the speaker's name when this shot shows that person SAYING its words (lip-sync). Empty =
         voiceover or silent acting. Sync shots get voff/vlen/says in the timed file and a clip length that fits the audio.
Timing comes from word times of the picked voice files (local Whisper, cached in 02_AUDIO/_words/), aligned to the script
text, so a cue always resolves even where Whisper mishears. Picture leads the word by --lead seconds.
Writes _build/storyboard_timed.tsv (start, edit_s, clip_s), _build/voice_starts.tsv, _build/storyboard_report.txt.
FIX = must change before frames are made. The checker never asks for MORE shots: variety is not a goal."""
import argparse, csv, difflib, json, math, os, re, subprocess, unicodedata, collections
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--board", default="_build/storyboard.tsv")
ap.add_argument("--gap", type=float, default=0.25); ap.add_argument("--lead", type=float, default=0.08)
ap.add_argument("--handles", type=float, default=1.0); ap.add_argument("--min-clip", type=float, default=4.0)
ap.add_argument("--cost-per-s", type=float, default=1.0); ap.add_argument("--lipsync", default="")
A = ap.parse_args(); P = os.path.abspath(A.project); J = lambda *x: os.path.join(P, *x)
norm = lambda s: re.sub(r"[^\w]", "", "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c)))
R = list(csv.DictReader(open(J(A.board), encoding="utf-8"), delimiter="\t"))
# scenes.tsv: the consistency contract (loc, cast, props as Element handles, state_start, state_end, master)
SC = {}
if os.path.exists(J("_build", "scenes.tsv")):
    for row in csv.DictReader(open(J("_build", "scenes.tsv"), encoding="utf-8"), delimiter="\t"):
        if row.get("loc"): SC[row["loc"].strip()] = row
    print("scenes:")
    for k, v in SC.items(): print(f"  {k:10s} cast {v.get('cast','-'):28s} props {v.get('props','-'):28s} master {v.get('master','-')}")
    print()
script = {}
for l in open(J("02_AUDIO", "script.tsv"), encoding="utf-8"):
    c = l.rstrip("\n").split("\t")
    if len(c) >= 2: script[c[0]] = re.sub(r"\[[^\]]*\]", " ", c[-1])
_M = None
try: _LANG = json.load(open(J("project.json"), encoding="utf-8")).get("language", "it") or "it"
except Exception: _LANG = "it"
def line_words(slug):
    """[(script_token, start, end, phrase_start?)] for one voice line"""
    global _M
    os.makedirs(J("02_AUDIO", "_words"), exist_ok=True); cache = J("02_AUDIO", "_words", slug + ".json"); f = J("02_AUDIO", slug + ".mp3")
    if os.path.exists(cache) and os.path.getmtime(cache) >= os.path.getmtime(f): W = json.load(open(cache, encoding="utf-8"))
    else:
        from faster_whisper import WhisperModel
        _M = _M or WhisperModel("small", device="cpu", compute_type="int8")
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                                         capture_output=True).stdout, np.int16).astype(np.float32) / 32768
        segs, _ = _M.transcribe(x, language=_LANG, word_timestamps=True)
        W = [[w.word.strip(), round(w.start, 2), round(w.end, 2)] for s in segs for w in s.words]
        json.dump(W, open(cache, "w", encoding="utf-8"), ensure_ascii=False)
    toks = [t for t in script[slug].replace("…", "… ").split() if norm(t)]
    T = [[t, None, None] for t in toks]
    sm = difflib.SequenceMatcher(None, [norm(t) for t in toks], [norm(w[0]) for w in W], autojunk=False)
    for b in sm.get_matching_blocks():
        for k in range(b.size): T[b.a + k][1], T[b.a + k][2] = W[b.b + k][1], W[b.b + k][2]
    end = W[-1][2] if W else 0.0
    for i, t in enumerate(T):                       # misheard words: spread evenly between known neighbours
        if t[1] is None:
            a = next((T[k][2] for k in range(i - 1, -1, -1) if T[k][2] is not None), W[0][1] if W else 0.0)
            j = next((k for k in range(i + 1, len(T)) if T[k][1] is not None), None)
            b = T[j][1] if j is not None else end; n = (j if j is not None else len(T)) - i
            t[1] = round(a + (b - a) * 0 / max(n, 1), 2); t[2] = round(a + (b - a) / max(n, 1), 2)
    out = []
    for i, t in enumerate(T):
        ps = i == 0 or bool(re.search(r"[.,?!…:;]$", T[i - 1][0])) or (t[1] - T[i - 1][2] >= 0.2)
        out.append((t[0], t[1], t[2], ps))
    return out, (W[0][1] if W else 0.0), end

fix, warn = [], []; lip = set(filter(None, A.lipsync.split(",")))
lines = collections.OrderedDict()
for r in R:
    if r["line"] != "-" and r["line"] not in lines:
        if r["line"] not in script or not os.path.exists(J("02_AUDIO", r["line"] + ".mp3")): fix.append(f"{r['shot']}: no script/voice for line {r['line']}"); continue
        lines[r["line"]] = line_words(r["line"])
# ---- shot offsets inside each line ----
for r in R:
    r["beat"] = float(r.get("beat") or 0); r["off"] = None; r["hit"] = 0
    r["sync"] = (r.get("sync") or "").strip() or ("yes" if r["shot"] in lip else ""); r["voff"] = r["vlen"] = r["says"] = ""
    if r["line"] in lines:
        T, w0, w1 = lines[r["line"]]; cue = (r.get("cue") or "^").strip()
        if cue == "^": r["off"] = 0.0; continue
        ct = [norm(x) for x in cue.split() if norm(x)]; nt = [norm(t[0]) for t in T]
        hit = next((i for i in range(len(nt) - len(ct) + 1) if nt[i:i + len(ct)] == ct), None)
        if hit is None: fix.append(f"{r['shot']}: cue \"{cue}\" is not in line {r['line']} (copy the words from the script)"); r["off"] = 0.0; continue
        r["off"] = max(0.0, T[hit][1] - w0 - A.lead); r["hit"] = hit
        if not T[hit][3]: warn.append(f"{r['shot']}: cue \"{cue}\" is mid-phrase - move the cut to a phrase start unless it is a cut on action")
# ---- absolute times: lines play in order; silent shots and beats push the next line later ----
t = 0.0; starts = {}; i = 0
while i < len(R):
    r = R[i]
    if r["line"] not in lines:
        r["start"] = t; r["edit_s"] = max(r["beat"], 0.4); t += r["edit_s"]; i += 1; continue
    grp = [x for x in R[i:] if x["line"] == r["line"]]; j = i
    grp = []
    while j < len(R) and R[j]["line"] == r["line"]: grp.append(R[j]); j += 1
    T, w0, w1 = lines[r["line"]]; L = w1 - w0; starts[r["line"]] = (t, w0); extra = 0.0
    offs = [g["off"] for g in grp]
    if offs != sorted(offs): fix.append(f"{grp[0]['shot']}..: cues of line {r['line']} are not in spoken order")
    for k, g in enumerate(grp):
        nxt = grp[k + 1]["off"] if k + 1 < len(grp) else L
        g["start"] = t + g["off"] + extra; g["edit_s"] = max(0.0, nxt - g["off"]) + g["beat"]
        nh = grp[k + 1]["hit"] if k + 1 < len(grp) else len(T)      # what this shot covers in the voice file
        g["voff"] = round(w0 + g["off"], 2); g["vlen"] = round(max(0.0, nxt - g["off"]), 2); g["says"] = " ".join(x[0] for x in T[g["hit"]:nh])
        if g["beat"] and k + 1 < len(grp): fix.append(f"{g['shot']}: a beat inside a line would cut the voice; put the beat on the line's last shot or a silent shot")
    t = t + L + grp[-1]["beat"] + A.gap; i = j
total = t - A.gap
first = lambda z: z.split(">")[0]; last = lambda z: z.split(">")[-1]
seen = set(); masters = collections.OrderedDict()
for i, r in enumerate(R):
    s = r["shot"]; r["start"] = round(r["start"], 2); r["edit_s"] = round(r["edit_s"], 2)
    noclip = r["move"] in ("still", "freeze", "reuse") or r["size"] == "INS"
    r["clip_s"] = 0 if noclip else int(max(A.min_clip, math.ceil(r["edit_s"] + A.handles)))
    if r["sync"] and not noclip:      # lip-sync: clip length = padded audio length (0.6 s lead on short lines), see video-ad part 04
        if r["vlen"] == "": fix.append(f"{s}: sync shot has no voice line")
        else: r["clip_s"] = int(min(30, max(A.min_clip, math.ceil((0.6 if r["vlen"] < 2.5 else 0.0) + r["vlen"] + 0.5))))
    if not (r.get("why") or "").strip(): fix.append(f"{s}: no 'why' - say what this shot gives the viewer, or delete it")
    if SC and r.get("loc", "").strip() not in SC: fix.append(f"{s}: loc '{r.get('loc')}' is not in _build/scenes.tsv (add the scene: cast, props, states, master)")
    if SC and r.get("loc", "").strip() in SC:
        sc = SC[r["loc"].strip()]; known = {h.strip() for h in (sc.get("cast", "") + "," + sc.get("props", "")).split(",") if h.strip().startswith("@")}
        for h in re.findall(r"@[A-Za-z0-9_]+", r.get("shows", "")):
            if h not in known: warn.append(f"{s}: shows names {h} but scene {r['loc']} does not list it in scenes.tsv")
        cams = {c.split("=")[0].strip() for c in sc.get("cameras", "").split(";") if c.strip()}
        if cams and r.get("cam", "").strip() and r["cam"].strip() not in cams: fix.append(f"{s}: cam '{r['cam']}' is not a camera of scene {r['loc']} ({', '.join(sorted(cams))})")
    if not (r.get("shows") or "").strip(): fix.append(f"{s}: no 'shows'")
    if r["edit_s"] < 0.5 and r["move"] != "freeze": fix.append(f"{s}: {r['edit_s']}s is too short to read - merge it into its neighbour")
    if r["edit_s"] > 5.0 and ">" not in r["size"]: warn.append(f"{s}: holds {r['edit_s']}s - fine only if the action keeps developing")
    if r["start"] < 3.0 and r["edit_s"] > 1.6 and i < 3: warn.append(f"{s}: hook shot holds {r['edit_s']}s")
    if r["sync"] and first(r["size"]) not in ("MCU", "CU"): fix.append(f"{s}: lip-sync shot must be MCU or CU")
    if r["sync"] and r["move"] not in ("static", "push-in", "track-back"): warn.append(f"{s}: lip-sync with move '{r['move']}' - keep the camera calm or the mouth drifts")
    link = (r.get("link") or "").strip()
    if link not in ("new", "match", "time", "insert"): fix.append(f"{s}: link must be new | match | time | insert")
    if i:
        p = R[i - 1]
        if link == "match" and p["loc"] != r["loc"] and (p.get("link") != "insert"): fix.append(f"{s}: link=match but the scene changes ({p['loc']} -> {r['loc']}); use new or time")
        if link == "match" and last(p["size"]) == first(r["size"]) and p["angle"] == r["angle"] and r["move"] not in ("freeze", "reuse"):
            fix.append(f"{p['shot']}->{s}: jump cut (same size and angle in the same scene)")
        if link in ("new", "time") and r["loc"] not in seen and first(r["size"]) in ("CU", "ECU") and r["angle"] != "OTS":
            warn.append(f"{s}: a new place opens on a {r['size']} - the viewer cannot tell where we are")
        if link == "time" and not re.search(r"transition|wipe|dissolve|match cut|title|whip|light change|calendar|clock", r.get("shows", ""), re.I):
            fix.append(f"{s}: time jump with no visible transition named in 'shows' (dissolve, whip, light change, calendar...)")
    seen.add(r["loc"])
    if r["size"] != "INS": masters.setdefault(r["loc"], []).append(s)
clip_total = sum(r["clip_s"] for r in R)
if SC:
    for loc, sc in SC.items():
        rows_ = [r for r in R if r.get("loc", "").strip() == loc and (r.get("sync") or "").strip()]
        talk = sum(float(r.get("edit_s", 0) or 0) for r in rows_)
        cams_used = {(r.get("cam") or "A").strip() for r in rows_}
        if talk > 8 and len(cams_used) < 2: warn.append(f"scene {loc}: {talk:.1f} s of talking on one camera ({', '.join(sorted(cams_used))}); the reels cut between 2-3 cameras every 2-4 s. Add B (and C) in scenes.tsv cameras and give rows a cam")
out = [f"{'shot':<6}{'start':>6}{'len':>6}{'clip':>5}  {'size':<7}{'angle':<6}{'link':<7}{'loc':<11}why"]
for r in R: out.append(f"{r['shot']:<6}{r['start']:6.2f}{r['edit_s']:6.2f}{r['clip_s']:5d}  {r['size']:<7}{r['angle']:<6}{r.get('link',''):<7}{r['loc']:<9}{(r.get('cam') or '-'):<3}{(r.get('why') or '')[:68]}")
out.append(f"\nshots {len(R)}  body {total:.1f}s  clips {clip_total}s -> ~{clip_total * A.cost_per_s:.0f} credits at {A.cost_per_s}/s (rough, Happy Wan 480p; build_clips.py prep quotes per model, HeyGen lip-sync is billed by HeyGen)")
out.append("scene masters needed (one image per scene, every shot of the scene is a crop or re-angle of it):")
out += [f"   MASTER_{k}: {' '.join(v)}" for k, v in masters.items()]
out += ["FIX: " + f for f in fix] + ["WARN: " + w for w in warn] + ([] if fix else ["OK - next: frames from the scene masters, then animatic.py, then approval, then video"])
rep = "\n".join(out); print(rep); open(J("_build", "storyboard_report.txt"), "w", encoding="utf-8").write(rep)
cols = list(R[0].keys()); cols = [c for c in cols if c not in ("off", "hit")]
open(J("_build", "storyboard_timed.tsv"), "w", encoding="utf-8").write("\t".join(cols) + "\n" + "".join("\t".join(str(r.get(c, "")) for c in cols) + "\n" for r in R))
open(J("_build", "voice_starts.tsv"), "w", encoding="utf-8").write("".join(f"{k}\t{v[0]:.3f}\t{v[1]:.3f}\n" for k, v in starts.items()))
raise SystemExit(1 if fix else 0)
