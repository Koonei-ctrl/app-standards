"""patch_word.py - splice one word of audio into a finished clip or ad; the video is untouched (ad-fix section 1).
Usage: python3 patch_word.py <video.mp4> <slot_a> <slot_b> <source.(mp3|wav|mp4)> <src_a> <src_b> --out <patched.mp4> [--xf 0.012] [--max-stretch 2.0]
  slot_a, slot_b   the bad word in the video's audio, seconds (use the midpoints of the gaps around it)
  src_a, src_b     the good word inside the source audio, seconds
The source word is time-stretched to the slot length (atempo, 0.5x-2.0x), level-matched to the audio around the slot (RMS),
and crossfaded in and out over --xf seconds. Prints the stretch factor and the level change. Keeps the original: the caller
moves it to _rejected/ first."""
import argparse, subprocess, os, tempfile, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("slot_a", type=float); ap.add_argument("slot_b", type=float)
ap.add_argument("source"); ap.add_argument("src_a", type=float); ap.add_argument("src_b", type=float); ap.add_argument("--out", required=True)
ap.add_argument("--xf", type=float, default=0.012); ap.add_argument("--max-stretch", type=float, default=2.0); ap.add_argument("--sr", type=int, default=48000)
A = ap.parse_args(); SR = A.sr
def load(f, a=None, b=None):
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(a)] if a is not None else []) + ["-i", f] + (["-t", str(b - a)] if b is not None else []) + ["-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()
full = load(A.video); word = load(A.source, A.src_a, A.src_b)
slot_len, src_len = A.slot_b - A.slot_a, A.src_b - A.src_a
stretch = slot_len / src_len                                   # >1 = slow the word down to fill the slot
if not (1 / A.max_stretch <= stretch <= A.max_stretch): raise SystemExit(f"stretch {stretch:.2f}x is outside 1/{A.max_stretch}..{A.max_stretch}: pick a closer source or widen the slot")
# time-stretch with atempo (tempo = 1/stretch), chained if outside 0.5..2.0
tmp = tempfile.mkdtemp(); wav_in = os.path.join(tmp, "w.wav"); wav_out = os.path.join(tmp, "s.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", wav_in], input=word.tobytes(), check=True)
tempo = 1 / stretch; chain = []
while tempo < 0.5: chain.append("atempo=0.5"); tempo /= 0.5
while tempo > 2.0: chain.append("atempo=2.0"); tempo /= 2.0
chain.append(f"atempo={tempo:.5f}")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav_in, "-af", ",".join(chain), "-ar", str(SR), "-ac", "1", "-f", "f32le", wav_out], check=True)
w = np.fromfile(wav_out, np.float32)
n = int(round(slot_len * SR)); w = w[:n] if len(w) >= n else np.pad(w, (0, n - len(w)))
# level match: RMS of the slot's neighbourhood (0.3 s either side) vs the word
a, b = int(A.slot_a * SR), int(A.slot_b * SR)
ctx = np.concatenate([full[max(0, a - int(0.3 * SR)):a], full[b:b + int(0.3 * SR)]])
rms = lambda x: float(np.sqrt(np.mean(x ** 2)) + 1e-9)
gain = rms(full[a:b]) / rms(w) if rms(w) > 1e-6 else 1.0; gain = float(np.clip(gain, 0.25, 4.0)); w = w * gain
# crossfade in and out
xf = max(1, int(A.xf * SR)); ramp = np.linspace(0, 1, xf, dtype=np.float32)
patched = full.copy(); seg = patched[a:b].copy()
seg[:xf] = seg[:xf] * (1 - ramp) + w[:xf] * ramp; seg[xf:n - xf] = w[xf:n - xf]; seg[n - xf:] = seg[n - xf:] * ramp + w[n - xf:] * (1 - ramp)
patched[a:b] = seg
raw = os.path.join(tmp, "p.f32"); patched.astype(np.float32).tofile(raw)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", A.video, "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", raw, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", A.out], check=True)
print(f"patched {A.out}: slot {A.slot_a:.2f}-{A.slot_b:.2f} ({slot_len:.2f} s) <- source {A.src_a:.2f}-{A.src_b:.2f} ({src_len:.2f} s), stretch {stretch:.2f}x, gain {20*np.log10(gain):+.1f} dB, crossfade {A.xf*1000:.0f} ms; video copied untouched")
