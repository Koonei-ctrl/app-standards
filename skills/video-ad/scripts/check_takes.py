#!/usr/bin/env python3
"""check_takes.py - download, measure and pick the best lip-sync take (HeyGen or Seedance) per line in one go.

  py -3 check_takes.py fetch <project> <round> <jobs.tsv>
        jobs.tsv: index<TAB>result_url (from jobs_wait). Saves each to <clips dir>/<name from _batch_<round>_names.tsv>,
        8 downloads in parallel. Never overwrites an existing take.
  py -3 check_takes.py check <project> [--lines a,b] [--max-ms 150]
        Storyboard projects: every lip-sync shot (storyboard column sync), takes <shot>_tK.mp4 vs 02_AUDIO/_sync/<shot>.mp3 (old: _seedance);
        the best passing take is also copied to <clips dir>/<shot>.mp4 for the edit.
        Old projects, for every line: all takes NN_slug_tK.mp4 (and an old NN_slug.mp4) vs the padded reference voice
        (02_AUDIO/_seedance/NN_slug.mp3, else 02_AUDIO/NN_slug.mp3). Local Whisper, no credits:
        per-word offset median/max, pace, words matched, wording vs script.
        PASS = |median| <= max-ms and >= 90% of the words matched.
        Best passing take -> 03_CLIPS_FINAL/NN_slug.mp4 (+ _sources.tsv). Prints the lines to re-roll.
"""
import argparse, concurrent.futures as cf, glob, json, os, re, shutil, difflib, subprocess, sys, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import models as M

def load_names(CL, rnd):
    p = os.path.join(CL, f"_batch_{rnd}_names.tsv")
    return dict(l.rstrip("\n").split("\t") for l in open(p, encoding="utf-8") if "\t" in l)

def fetch(P, cfg, rnd, jobs):
    CL = M.clips_dir(P, cfg); names = load_names(CL, rnd)
    todo = []
    for l in open(jobs, encoding="utf-8"):
        c = l.split()
        if len(c) >= 2 and c[0] in names:
            out = os.path.join(CL, names[c[0]])
            if os.path.exists(out): print("exists, kept:", names[c[0]]); continue
            todo.append((c[1], out))
    def get(t):
        urllib.request.urlretrieve(t[0], t[1]); return os.path.basename(t[1])
    with cf.ThreadPoolExecutor(8) as ex:
        for n in ex.map(get, todo): print("saved", n)

def norm(s, alias):
    s = re.sub(r"\[[^]]*\]", " ", s.lower().replace("’", "'"))
    for a, b in alias.items(): s = s.replace(a, b)
    return re.sub(r"[^\wàèéìòóùáíúñçãõâêôäöüß ]", " ", s).split()  # apostrophes split words: quell'attore = quell attore

def check(P, cfg, only, max_ms):
    import numpy as np
    from faster_whisper import WhisperModel
    lang = cfg.get("language", cfg.get("voice", {}).get("language_code", "it"))
    M = WhisperModel("small", device="cpu", compute_type="int8")
    def pcm(f):
        return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                                            capture_output=True).stdout, np.int16).astype(np.float32) / 32768
    def words(f):
        segs, _ = M.transcribe(pcm(f), language=lang, word_timestamps=True)
        return [(re.sub(r"[^\w]", "", w.word.lower()), w.start, w.end) for s in segs for w in s.words if re.sub(r"[^\w]", "", w.word)]
    alias = {k.lower(): v.lower() for k, v in cfg.get("glossary", {}).get("aliases", {}).items()}
    script = {}
    for l in open(os.path.join(P, cfg.get("script", "02_AUDIO/script.tsv")), encoding="utf-8"):
        c = l.rstrip("\n").split("\t")
        if len(c) >= 2: script[c[0]] = c[-1]
    # storyboard projects: the items are the lip-sync SHOTS (column sync), their words are the 'says' column
    board = os.path.join(P, "_build", "storyboard_timed.tsv"); shots = set()
    if os.path.exists(board):
        import csv
        for r in csv.DictReader(open(board, encoding="utf-8"), delimiter="\t"):
            if (r.get("sync") or "").strip(): script[r["shot"]] = r.get("says", ""); shots.add(r["shot"])
    CL = M.clips_dir(P, cfg); FIN = os.path.join(P, "03_CLIPS_FINAL"); os.makedirs(FIN, exist_ok=True)
    src = os.path.join(FIN, "_sources.tsv"); reroll = []; summary = []
    for slug in script:
        if only and slug not in only: continue
        takes = sorted(glob.glob(os.path.join(CL, f"{slug}_t[0-9]*.mp4")))
        if os.path.exists(os.path.join(CL, slug + ".mp4")) and not (slug in shots and takes): takes.append(os.path.join(CL, slug + ".mp4"))
        if not takes: continue
        ref = os.path.join(M.sync_audio_dir(P), slug + ".mp3")
        if not os.path.exists(ref): ref = os.path.join(P, "02_AUDIO", slug + ".mp3")
        mw = words(ref); best = None
        print(f"\n{slug}  ({len(takes)} take{'s' * (len(takes) > 1)})")
        for t in takes:
            cw = words(t)
            sm = difflib.SequenceMatcher(a=[w[0] for w in mw], b=[w[0] for w in cw], autojunk=False)
            pr = [(mw[i], cw[j]) for a_, b_, n in sm.get_matching_blocks() for i, j in zip(range(a_, a_ + n), range(b_, b_ + n))]
            if not pr: print(f"  {os.path.basename(t):26s} FAIL no matching words"); continue
            off = [(c[1] - m[1]) * 1000 for m, c in pr]; med = float(np.median(off)); mx = float(max(abs(o) for o in off))
            pace = (cw[-1][2] - cw[0][1]) / max(0.01, mw[-1][2] - mw[0][1]); cov = len(pr) / len(mw)
            got = " ".join(w[0] for w in cw); want = norm(script[slug], alias)
            g = norm(got, alias)
            diffs = [f"{op} '{' '.join(want[i1:i2])}'->'{' '.join(g[j1:j2])}'"
                     for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, want, g).get_opcodes()
                     if op != "equal" and not (g[j1:j2] and all(x.isdigit() for x in g[j1:j2]))  # '40' for 'quaranta' is fine
                     and not (op == "replace" and ("".join(want[i1:i2]) == "".join(g[j1:j2]) or difflib.SequenceMatcher(None, " ".join(want[i1:i2]), " ".join(g[j1:j2])).ratio() >= 0.88))]  # split/merged words  # quand'/quando
            wd = ("  wording: " + "; ".join(diffs))[:180] if diffs else ""
            # words match the SCRIPT (wd empty) also counts: Whisper can mishear the reference voice
            # (a short phrase misheard), which lowers cov without any real error in the clip
            ok = abs(med) <= max_ms and (cov >= 0.9 or not wd)
            print(f"  {os.path.basename(t):26s} {'PASS' if ok else 'FAIL'}  median {med:+5.0f} ms  max {mx:4.0f}  pace x{pace:.2f}  words {len(pr)}/{len(mw)}{wd}")
            score = abs(med) + 0.3 * mx + (0 if not wd else 50)
            if ok and (best is None or score < best[0]): best = (score, t, med)
        if best:
            shutil.copy2(best[1], os.path.join(FIN, slug + ".mp4"))
            if slug in shots and os.path.abspath(best[1]) != os.path.abspath(os.path.join(CL, slug + ".mp4")):
                shutil.copy2(best[1], os.path.join(CL, slug + ".mp4"))      # pipeline contract: the picked clip is <shot>.mp4
            with open(src, "a", encoding="utf-8") as f: f.write(f"{slug}\t{os.path.basename(best[1])}\t{best[2]:+.0f}ms\n")
            summary.append(f"{slug}: {os.path.basename(best[1])}")
        else:
            reroll.append(slug)
    print("\nPICKED -> 03_CLIPS_FINAL:\n  " + "\n  ".join(summary) if summary else "\nnothing passed")
    if reroll:
        print(f"\nRE-ROLL {len(reroll)}: --lines {','.join(reroll)}")
        print("  (build_clips.py prep/batch --round rN --shots ... for storyboard projects, build_seedance.py --lines ... for old ones; long held pauses: 2-3 takes)")

def main():
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["fetch", "check"]); ap.add_argument("project")
    ap.add_argument("rest", nargs="*"); ap.add_argument("--lines", default=""); ap.add_argument("--max-ms", type=float, default=150)
    a = ap.parse_args(); P = os.path.abspath(a.project); cfg = json.load(open(os.path.join(P, "project.json"), encoding="utf-8"))
    if a.cmd == "fetch": fetch(P, cfg, a.rest[0], a.rest[1])
    else: check(P, cfg, set(x for x in a.lines.split(",") if x), a.max_ms)

if __name__ == "__main__": main()
