"""How exactly did Seedance keep the master timing? For each clip vs its master line: Whisper word starts in both,
matched by text; prints per-word offset (clip - master, ms), the median/max, and the speech length ratio
(clip speech / master speech; 1.00 = same pace, 1.40 = 40 % slower).
Usage: python measure_lock.py master.mp3 clip1.mp4 [clip2.mp4 ...]   (language: LANG_CODE env var, default it)
Needs faster-whisper + numpy: run it with the effects skill venv (~/.claude/skills/effects/.venv/bin/python)."""
import sys, re, difflib, subprocess, os, numpy as np
from faster_whisper import WhisperModel
LANG = os.environ.get("LANG_CODE", "it")
M = WhisperModel("small", device="cpu", compute_type="int8")
def pcm(f): return np.frombuffer(subprocess.run(["ffmpeg","-v","error","-i",f,"-ac","1","-ar","16000","-f","s16le","-"],capture_output=True).stdout,np.int16).astype(np.float32)/32768
def words(f):
    segs, _ = M.transcribe(pcm(f), language=LANG, word_timestamps=True)
    return [(re.sub(r"[^\wàèéìòù]", "", w.word.lower()), w.start, w.end) for s in segs for w in s.words if re.sub(r"[^\w]", "", w.word)]
master, clips = sys.argv[1], sys.argv[2:]
mw = words(master); mspan = mw[-1][2] - mw[0][1]
print(f"master: {' '.join(w[0] for w in mw)}  ({mspan:.2f} s of speech)")
for c in clips:
    cw = words(c)
    sm = difflib.SequenceMatcher(a=[w[0] for w in mw], b=[w[0] for w in cw], autojunk=False)
    pr = [(mw[i], cw[j]) for a, b, n in sm.get_matching_blocks() for i, j in zip(range(a, a + n), range(b, b + n))]
    if not pr: print(f"{c}: no matching words: {' '.join(w[0] for w in cw)}"); continue
    off = [(x[1][1] - x[0][1]) * 1000 for x in pr]
    cspan = cw[-1][2] - cw[0][1]
    print(f"{c}\n  says: {' '.join(w[0] for w in cw)}\n  per word (ms): {' '.join(f'{x[0][0]}{o:+.0f}' for x, o in zip(pr, off))}"
          f"\n  matched {len(pr)}/{len(mw)} | offset median {np.median(off):+.0f} ms, max |{max(np.abs(off)):.0f}| ms | pace x{cspan / mspan:.2f}")
