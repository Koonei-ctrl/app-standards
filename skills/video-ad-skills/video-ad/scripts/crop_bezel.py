#!/usr/bin/env python3
"""crop_bezel.py <clip.mp4>  Remove a static dark border (Seedance 'phone bezel') and scale back to full size.
Measures the dark rows/cols, crops to the largest 9:16 box inside, keeps audio. Original kept in ../_rejected/."""
import os, shutil, subprocess, sys
f = sys.argv[1]
W, H = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.split(","))
b = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "2", "-i", f, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
row = lambda y: sum(b[y * W + x] for x in range(W // 10, W - W // 10)) / (W * 0.8)
col = lambda x: sum(b[y * W + x] for y in range(H // 8, H - H // 8)) / (H * 0.75)
dark = lambda v: v < 40
t = next(y for y in range(H // 4) if not dark(row(y))); bo = next(y for y in range(H // 4) if not dark(row(H - 1 - y)))
l = next(x for x in range(W // 4) if not dark(col(x))); r = next(x for x in range(W // 4) if not dark(col(W - 1 - x)))
t, bo, l, r = t + 6, bo + (6 if bo else 0), l + 3, r + 3
cw, chh = W - l - r, H - t - bo
if cw / chh > W / H: cw = int(chh * W / H) // 2 * 2
else: chh = int(cw * H / W) // 2 * 2
if t <= 6 and l <= 3 and r <= 3: sys.exit("no border found")
rej = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(f))) if os.path.basename(os.path.dirname(os.path.abspath(f))).startswith("hook") else os.path.dirname(os.path.abspath(f)), "_rejected")
os.makedirs(rej, exist_ok=True); orig = os.path.join(rej, os.path.basename(f)[:-4] + "_raw_bezel.mp4"); shutil.copy(f, orig)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", orig, "-vf", f"crop={cw}:{chh}:{l}:{t},scale={W}:{H}:flags=lanczos,setsar=1",
                "-c:v", "libx264", "-crf", "14", "-preset", "slow", "-c:a", "copy", f], check=True)
print(f"cropped {cw}x{chh}+{l}+{t} -> {W}x{H} (zoom {W / cw:.3f}x)")
