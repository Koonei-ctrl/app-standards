#!/usr/bin/env python3
"""voice_match.py <reference_video_or_audio> <candidate1.mp3> [candidate2.mp3 ...] [--ref-from S --ref-len T]
Which ElevenLabs voice did an existing ad use? Compares spectral timbre (cosine of log-band profile) and median pitch.
Same voice: cos >= ~0.96 and F0 within ~10 Hz. Make candidates with the SAME short line in each voice (tts.sh)
and read the result with your ears too (send the user the samples). Needs numpy: auto-creates ~/.cache/video-ad-venv."""
import os, subprocess, sys
VENV = os.path.expanduser("~/.cache/video-ad-venv")
try:
    import numpy as np
except ImportError:
    if sys.prefix != VENV:
        if not os.path.exists(os.path.join(VENV, "bin", "python")):
            subprocess.run([sys.executable, "-m", "venv", VENV], check=True)
            subprocess.run([os.path.join(VENV, "bin", "pip"), "-q", "install", "numpy"], check=True)
        os.execv(os.path.join(VENV, "bin", "python"), [os.path.join(VENV, "bin", "python")] + sys.argv)
    raise
a = sys.argv[1:]; ss = float(a[a.index("--ref-from") + 1]) if "--ref-from" in a else 0; tl = float(a[a.index("--ref-len") + 1]) if "--ref-len" in a else 40
files = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or not a[i - 1].startswith("--"))]
def load(f, s=0, t=None):
    cmd = ["ffmpeg", "-loglevel", "error", "-ss", str(s), "-i", f] + (["-t", str(t)] if t else []) + ["-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.int16).astype(np.float32) / 32768
def feats(x):
    n, h = 1024, 160; fr = np.lib.stride_tricks.sliding_window_view(x, n)[::h] * np.hanning(n)
    e = (fr ** 2).mean(1); fr = fr[e > np.percentile(e, 60)]
    spec = np.abs(np.fft.rfft(fr, axis=1)) + 1e-9; fq = np.fft.rfftfreq(n, 1 / 16000); ed = np.geomspace(150, 7600, 31)
    lb = np.log(np.stack([spec[:, (fq >= lo) & (fq < hi)].mean(1) for lo, hi in zip(ed[:-1], ed[1:])], 1)); lb -= lb.mean(1, keepdims=True)
    f0 = []
    for f in fr[::4]:
        ac = np.correlate(f, f, "full")[n - 1:]; lo, hi = 16000 // 450, 16000 // 90; k = lo + np.argmax(ac[lo:hi])
        if ac[k] > 0.35 * ac[0]: f0.append(16000 / k)
    return lb.mean(0), float(np.median(f0))
ref = feats(load(files[0], ss, tl))
print(f"reference F0 {ref[1]:.0f} Hz")
rows = []
for f in files[1:]:
    v = feats(load(f)); c = float(np.dot(ref[0], v[0]) / np.linalg.norm(ref[0]) / np.linalg.norm(v[0]))
    rows.append((c - abs(v[1] - ref[1]) / 400, f"{os.path.basename(f):32s} cos {c:.3f}  F0 {v[1]:.0f} Hz ({v[1] - ref[1]:+.0f})"
                 + ("  <- likely same voice" if c >= 0.96 and abs(v[1] - ref[1]) <= 12 else "")))
for _, r in sorted(rows, reverse=True): print(r)
