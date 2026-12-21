#!/usr/bin/env python3
"""check_voice.py - check every voice take against the script locally (Whisper, free) and pick one per line.

  py -3 check_voice.py <project> [--script 02_AUDIO/script.tsv] [--pick]

Takes live in 02_AUDIO/_takes/ named <NN>_tK.mp3 or <NN_slug>_<letter>.mp3 (Higgsfield generate_audio_batch or
tts_takes.sh). For each line it prints every take: OK/DIFF + speech length. With --pick, the first OK take
(shortest if several) is copied to 02_AUDIO/<NN_slug>.mp3 and written to 02_AUDIO/picks.tsv (an existing pick is kept).
At the end it prints the lines that have no OK take: make ONE new take only for those.
Fast path: 1 take per line for all lines in one batch -> check_voice -> redo only the DIFF lines.
"""
import argparse, difflib, glob, json, os, re, shutil, subprocess, sys

def norm(s, alias):
    s = re.sub(r"\[[^]]*\]", " ", s.lower().replace("’", "'"))
    for a, b in alias.items(): s = s.replace(a, b)
    return re.sub(r"[^\wàèéìòóùáíúñçãõâêôäöüß ]", " ", s).split()

def main():
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--script", default=None); ap.add_argument("--pick", action="store_true")
    a = ap.parse_args(); P = os.path.abspath(a.project); cfg = json.load(open(os.path.join(P, "project.json"), encoding="utf-8"))
    SC = os.path.join(P, a.script or cfg.get("script", "02_AUDIO/script.tsv")); AD = os.path.dirname(SC); TK = os.path.join(AD, "_takes")
    lang = cfg.get("language", cfg.get("voice", {}).get("language_code", "it"))
    alias = {k.lower(): v.lower() for k, v in cfg.get("glossary", {}).get("aliases", {}).items()}
    import numpy as np
    from faster_whisper import WhisperModel
    M = WhisperModel("small", device="cpu", compute_type="int8")
    def text(f):
        x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                                         capture_output=True).stdout, np.int16).astype(np.float32) / 32768
        segs, _ = M.transcribe(x, language=lang, word_timestamps=True); ws = [w for s in segs for w in s.words]
        return " ".join(w.word for w in ws), (ws[-1].end - ws[0].start) if ws else 0
    picks_p = os.path.join(AD, "picks.tsv")
    picks = dict(l.rstrip("\n").split("\t")[:2] for l in open(picks_p, encoding="utf-8") if "\t" in l) if os.path.exists(picks_p) else {}
    redo = []
    for l in open(SC, encoding="utf-8"):
        c = l.rstrip("\n").split("\t")
        if len(c) < 2: continue
        slug, line = c[0], c[-1]; nn = slug.split("_")[0]
        # <NN>_tK.mp3 (only when NN is the whole slug prefix and digits follow 't'), <slug>_tK.mp3, <slug>_<letter>.mp3
        takes = sorted(set([f for f in glob.glob(os.path.join(TK, f"{nn}_t*.mp3")) if re.fullmatch(rf"{re.escape(nn)}_t\d+\.mp3", os.path.basename(f))]
                           + glob.glob(os.path.join(TK, f"{slug}_t*.mp3")) + glob.glob(os.path.join(TK, f"{slug}_?.mp3"))))
        if not takes: redo.append(slug); print(f"{slug}: no takes"); continue
        want = norm(line, alias); good = []
        for t in takes:
            got, length = text(t); g = norm(got, alias)
            diffs = [f"{op} '{' '.join(want[i1:i2])}'->'{' '.join(g[j1:j2])}'" for op, i1, i2, j1, j2 in
                     difflib.SequenceMatcher(None, want, g).get_opcodes()
                     if op != "equal" and not (g[j1:j2] and all(x.isdigit() for x in g[j1:j2]))
                     and not (op == "replace" and ("".join(want[i1:i2]) == "".join(g[j1:j2]) or difflib.SequenceMatcher(None, " ".join(want[i1:i2]), " ".join(g[j1:j2])).ratio() >= 0.88))]  # split/merged words  # quand'/quando
            print(f"{os.path.basename(t):24s} {length:5.2f}s  {'OK' if not diffs else 'DIFF: ' + '; '.join(diffs)[:150]}")
            if not diffs: good.append((length, t))
        if not good: redo.append(slug); continue
        if a.pick and slug not in picks:
            best = min(good)[1]; shutil.copy2(best, os.path.join(AD, slug + ".mp3"))
            picks[slug] = os.path.splitext(os.path.basename(best))[0]
    if a.pick:
        open(picks_p, "w", encoding="utf-8").write("".join(f"{k}\t{v}\n" for k, v in picks.items())); print("picks ->", picks_p)
    print("\nREDO (one new take each): " + ",".join(redo) if redo else "\nall lines have an OK take")

if __name__ == "__main__": main()
