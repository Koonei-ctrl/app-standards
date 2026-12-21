#!/usr/bin/env python3
"""master_swap.py <clip.mp4> <master.mp3> <clip_scribe.json> <master_scribe.json> [--force]
Seedance swapped a word in its own audio but the lips follow the master: put the master voice back,
aligned on the first word. Refuses when the speech spans differ by > 0.15 s (lips would drift by the end):
then keep the clip's own audio if the change is harmless, or re-roll. Original kept in ../_rejected/."""
import json, os, shutil, subprocess, sys
clip, mp3, cj, mj = sys.argv[1:5]
w = lambda j: [x for x in json.load(open(j))["words"] if x["type"] == "word"]
c, m = w(cj), w(mj)
cs, ms = c[-1]["end"] - c[0]["start"], m[-1]["end"] - m[0]["start"]
delay = c[0]["start"] - m[0]["start"]
print(f"clip span {cs:.2f}s, master span {ms:.2f}s, drift {cs - ms:+.2f}s, delay {delay:+.2f}s")
if abs(cs - ms) > 0.15 and "--force" not in sys.argv: sys.exit("drift > 0.15 s: NOT swapped (lips would be off by the end)")
rej = os.path.join(os.path.dirname(os.path.abspath(clip)), "_rejected"); os.makedirs(rej, exist_ok=True)
orig = os.path.join(rej, os.path.basename(clip)[:-4] + "_seedance_audio.mp4"); shutil.copy(clip, orig)
pad = f"adelay={int(max(0, delay) * 1000)}:all=1," if delay >= 0 else f"atrim=start={-delay:.3f},asetpts=PTS-STARTPTS,"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", orig, "-i", mp3, "-filter_complex", f"[1:a]{pad}aresample=44100,apad[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", clip], check=True)
print("swapped; re-run scribe.sh on the clip so the edit uses the new word times")
