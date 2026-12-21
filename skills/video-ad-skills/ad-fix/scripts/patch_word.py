#!/usr/bin/env python3
"""patch_word.py <clip.mp4> <slot_start> <slot_end> <take.mp3> <take_start> <take_end>
Replace ONE word in a lip-synced clip's audio with the same word from a new TTS take, without touching the video:
the new word is time-stretched into the old word's slot, level-matched, and crossfaded (12 ms) at both splice points.
Slots: use Scribe word times (midpoints of the gaps around the word). Original kept in ../_rejected/<name>_orig.mp4.
Used for: Italian stress fixes ("impazzéndo"), brand names (a plural brand said as singular), single swapped words."""
import os, shutil, subprocess, sys
clip, a, b, take, ta, tb = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], float(sys.argv[5]), float(sys.argv[6])
XF = 0.012
def rms(path, x, y):
    r = subprocess.run(["ffmpeg", "-i", path, "-af", f"atrim={x}:{y},volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(r.split("mean_volume:")[1].split("dB")[0])
d = os.path.dirname(os.path.abspath(clip))
rej = os.path.join(os.path.dirname(d) if os.path.basename(d).startswith("hook") else d, "_rejected"); os.makedirs(rej, exist_ok=True)
orig = os.path.join(rej, os.path.basename(clip)[:-4] + "_orig.mp4")
if not os.path.exists(orig): shutil.copy(clip, orig)
tempo = (tb - ta) / (b - a); gain = rms(orig, a, b) - rms(take, ta, tb)
if not 0.5 <= tempo <= 2.0: sys.exit(f"tempo x{tempo:.2f} out of range: pick a take where the word length is closer")
fc = (f"[0:a]aresample=48000,aformat=channel_layouts=mono,asplit[o1][o2];[o1]atrim=0:{a + XF},asetpts=PTS-STARTPTS[pre];"
      f"[o2]atrim={b - XF},asetpts=PTS-STARTPTS[post];[1:a]aresample=48000,aformat=channel_layouts=mono,"
      f"atrim={ta - XF / 2}:{tb + XF / 2},asetpts=PTS-STARTPTS,atempo={tempo:.5f},volume={gain:.2f}dB[w];"
      f"[pre][w]acrossfade=d={XF}:c1=tri:c2=tri[pw];[pw][post]acrossfade=d={XF}:c1=tri:c2=tri[aout]")
tmp = clip[:-4] + "_patched.mp4"
subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", orig, "-i", take, "-filter_complex", fc,
                "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", tmp], check=True)
os.replace(tmp, clip)
print(f"{os.path.basename(clip)}: slot {a:.2f}-{b:.2f}, tempo x{tempo:.3f}, gain {gain:+.1f} dB. Re-run scribe.sh on the clip.")
