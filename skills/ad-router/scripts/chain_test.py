"""Dry-run test of the ad production chain on FINISHED projects. Free: no generation, local Whisper only.
Usage: py -3 chain_test.py <project> [<project> ...] [--no-whisper]
For each project it checks
  A. stage artifacts: did every skill leave the file the next skill needs? (brief, script, voice picks, storyboard,
     scene masters, frame/clip logs, EDL, QA sheet, clean master, captioned copy, credits log)
  B. handoffs: script slugs -> voice files, storyboard shots -> clips (+ a written reason per shot),
     EDL rows -> sources long enough (a row that runs past its clip freezes on the last frame)
  C. the final film: cuts found in the picture vs phrase starts in the voice. A cut is "on the voice" when it lands on a
     phrase start (-0.20..+0.25 s) or in a pause; otherwise it is a mid-phrase cut. Also shot-length spread.
Writes <project>/_build/chain_test.txt and prints one summary row per project. Exit 1 if any project has a BREAK."""
import argparse, csv, glob, json, os, re, subprocess, sys
import numpy as np, cv2

ap = argparse.ArgumentParser(); ap.add_argument("projects", nargs="+"); ap.add_argument("--no-whisper", action="store_true")
ap.add_argument("--video", help="test this file (relative to the project) instead of the delivered film, e.g. _build/animatic.mp4")
A = ap.parse_args()
dur = lambda f: float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).decode() or 0)
_M = None
def words(f, lang, cache):
    global _M
    if os.path.exists(cache): return json.load(open(cache, encoding="utf-8"))
    from faster_whisper import WhisperModel
    _M = _M or WhisperModel("small", device="cpu", compute_type="int8")
    x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                                     capture_output=True).stdout, np.int16).astype(np.float32) / 32768
    segs, _ = _M.transcribe(x, language=lang, word_timestamps=True, vad_filter=True)
    W = [[w.word.strip(), round(w.start, 2), round(w.end, 2)] for s in segs for w in s.words]
    json.dump(W, open(cache, "w", encoding="utf-8"), ensure_ascii=False); return W
def cuts(f, end):
    cap = cv2.VideoCapture(f); fps = cap.get(cv2.CAP_PROP_FPS) or 24; prev = ph = None; C = []; i = 0
    while True:
        ok, fr = cap.read()
        if not ok: break
        t = i / fps; i += 1
        if t > end: break
        s = cv2.resize(fr, (180, 320))[:200]            # top 62%: ignores burned-in captions
        g = cv2.cvtColor(s, cv2.COLOR_BGR2GRAY).astype(np.float32)
        h = cv2.calcHist([cv2.cvtColor(s, cv2.COLOR_BGR2HSV)], [0, 1], None, [16, 8], [0, 180, 0, 256]); cv2.normalize(h, h)
        if prev is not None:
            hd = cv2.compareHist(ph, h, cv2.HISTCMP_BHATTACHARYYA); d = float(np.abs(g - prev).mean())
            if (hd > 0.45 or (hd > 0.3 and d > 25)) and (not C or t - C[-1] > 0.2): C.append(round(t, 2))
        prev, ph = g, h
    return C

rows, any_break = [], False
for P in A.projects:
    P = os.path.abspath(P); J = lambda *x: os.path.join(P, *x); name = os.path.basename(P); out = [f"CHAIN TEST {name}"]; br, wn = [], []
    pj = json.load(open(J("project.json"), encoding="utf-8")) if os.path.exists(J("project.json")) else {}
    clipdir = lambda P, cfg: os.path.join(P, cfg.get("clips_dir") or ("03_CLIPS_SEEDANCE_480p" if os.path.isdir(os.path.join(P, "03_CLIPS_SEEDANCE_480p")) else "03_CLIPS"))  # models.clips_dir
    CL = clipdir(P, pj)
    has = lambda *pats: any(glob.glob(J(p)) for p in pats)
    # ---- A. stage artifacts ----
    cm = str(pj.get("clean_master") or "").split(" ")[0]
    stages = [("brief saved (video-ad 1)", has("00_REF/brief.*", "00_REF/BRIEF*", "BRIEF*")),
              ("script.tsv (video-ad 1)", has("02_AUDIO/script.tsv")),
              ("storyboard / shot plan (shot-planner)", has("_build/storyboard.tsv", "_build/shotplan.tsv")),
              ("scene masters (frames)", has("01_FRAMES/MASTER*.png")),
              ("frames log", has("01_FRAMES/frames_jobs.tsv")),
              ("animatic approved before video", has("_build/animatic*.mp4")),
              ("clips log", has("seedance_jobs.tsv", "*/_batch_*_names.tsv", "*/_heygen_*.tsv")),
              ("EDL (ad-edit)", has("_build/edl.tsv")),
              ("QA sheet (ad-edit)", has("*_QA_SHEET.jpg")),
              ("clean master in project.json", bool(cm) and os.path.exists(J(cm))),
              ("captioned + NOCAPTIONS pair", has("*NOCAPTIONS*.mp4") and len(glob.glob(J("*.mp4"))) >= 2),
              ("cost log", has("COST_LOG.csv", "CREDITS_LOG.csv"))]
    out.append("A. stage artifacts"); out += [f"   {'ok  ' if v else 'MISSING'} {k}" for k, v in stages]
    miss = [k for k, v in stages if not v]
    # ---- B. handoffs ----
    out.append("B. handoffs")
    sc = J("02_AUDIO", "script.tsv"); slugs = []
    if os.path.exists(sc):
        slugs = [l.split("\t")[0] for l in open(sc, encoding="utf-8") if "\t" in l]
        nov = [s for s in slugs if not os.path.exists(J("02_AUDIO", s + ".mp3"))]
        out.append(f"   script lines {len(slugs)}, without a picked voice file: {len(nov)} {nov[:6]}")
        if nov: wn.append(f"{len(nov)} script lines have no 02_AUDIO/<slug>.mp3")
    sp = next((p for p in (J("_build", "storyboard.tsv"), J("_build", "shotplan_timed.tsv"), J("_build", "shotplan.tsv")) if os.path.exists(p)), None)
    if sp:
        R = list(csv.DictReader(open(sp, encoding="utf-8"), delimiter="\t"))
        noreason = [r["shot"] for r in R if not (r.get("why") or "").strip()]
        out.append(f"   shots {len(R)}, without a written reason ('why'): {len(noreason)}")
        if noreason: br.append(f"{len(noreason)}/{len(R)} shots have no reason")
    edl = J("_build", "edl.tsv")
    if os.path.exists(edl):
        froz = []
        for l in open(edl, encoding="utf-8"):
            c = l.rstrip("\n").split("\t")
            if l.startswith("#") or len(c) < 5 or c[2] not in ("C", "G"): continue
            try:
                src = os.path.join(CL, c[3] + ".mp4") if c[2] == "C" else J(c[3])
                over = float(c[4]) + float(c[1]) - float(c[0]) - dur(src)
                if over > 0.05: froz.append(f"{os.path.basename(c[3])} +{over:.1f}s")
            except Exception as e: froz.append(f"{c[3]}: source missing")
        out.append(f"   EDL rows running past their source (frozen tail): {len(froz)} {froz[:8]}")
        if froz: br.append(f"{len(froz)} EDL rows freeze or miss their source")
    # ---- C. the final film ----
    out.append("C. final film")
    vids = sorted(glob.glob(J("*.mp4")), key=lambda f: ("NOCAPTIONS" not in f, len(f)))
    vids = [v for v in vids if "FX_TEST" not in v]
    if A.video: vids = [J(A.video)]; pj = dict(pj, outro="")
    onw = None; avg = None; ncut = 0
    if vids:
        V = vids[0]; D = dur(V); outro = J(str(pj.get("outro") or "")); end = D - (dur(outro) if os.path.isfile(outro) else 0)
        C = cuts(V, end); ncut = len(C); L = np.diff([0] + C + [end]); avg = float(L.mean())
        out.append(f"   {os.path.basename(V)}: body {end:.1f}s, {ncut} cuts, shot avg {avg:.2f}s, shortest {L.min():.2f}s, longest {L.max():.2f}s")
        if not A.no_whisper and ncut:
            W = [w for w in words(V, pj.get("language", "it"), J("_build", "chain_words_" + os.path.splitext(os.path.basename(V))[0] + ".json")) if w[1] < end]
            os.makedirs(J("_build"), exist_ok=True)
            starts, sil = [], [(0, W[0][1])] if W else []
            for i, w in enumerate(W):
                gap = w[1] - W[i - 1][2] if i else 9
                if i == 0 or gap >= 0.25 or re.search(r"[.,?!…:;]$", W[i - 1][0]): starts.append(w[1])
                if i and gap >= 0.25: sil.append((W[i - 1][2], w[1]))
            if W: sil.append((W[-1][2], end))
            mid = []
            for c in C:
                if any(-0.20 <= c - p <= 0.25 for p in starts) or any(a - 0.05 <= c <= b + 0.05 for a, b in sil): continue
                k = max((i for i, w in enumerate(W) if w[1] <= c), default=0)
                mid.append((c, " ".join(x[0] for x in W[max(0, k - 2):k + 2])))
            onw = 100 * (1 - len(mid) / len(C))
            out.append(f"   cuts on the voice: {onw:.0f}%  ({len(mid)} mid-phrase cuts)")
            out += [f"      {c:6.2f}s  inside \"{t}\"" for c, t in mid[:14]]
            if onw < 75: br.append(f"only {onw:.0f}% of cuts land on the voice")
    crit = [m for m in miss if m.split(" (")[0] in ("brief saved", "storyboard / shot plan", "animatic approved before video", "EDL")]
    if crit: br.append("missing: " + ", ".join(m.split(" (")[0] for m in crit))
    out += ["BREAK: " + b for b in br] + ["WARN: " + w for w in wn] + (["PASS"] if not br else [])
    os.makedirs(J("_build"), exist_ok=True); open(J("_build", "chain_test.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("\n".join(out) + "\n"); any_break |= bool(br)
    rows.append((name, len(stages) - len(miss), len(stages), ncut, avg, onw, len(br)))
print(f"{'project':<36}{'stages':>8}{'cuts':>6}{'avg s':>7}{'on voice':>10}{'breaks':>8}")
for n, a, b, c, v, o, k in rows:
    print(f"{n:<36}{a:>5}/{b:<2}{c:>6}{(f'{v:.2f}' if v else '-'):>7}{(f'{o:.0f}%' if o is not None else '-'):>10}{k:>8}")
sys.exit(1 if any_break else 0)
