"""Render an animated HTML/CSS page to video, frame-exact, with the local Chrome (Playwright).
Every CSS animation/transition is paused and seeked to t for each frame, so timing is deterministic.
Usage: py -3 render_html.py page.html out.mp4 --dur 4.2 [--fps 24] [--w 1080 --h 1920] [--alpha]
--alpha: transparent page background -> ProRes 4444 .mov with alpha (for overlays over b-roll).
The page may define window.seek = (t) => {...} for JS-driven parts (counters); it is called every frame."""
import argparse, os, subprocess, tempfile, shutil
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser(); ap.add_argument("html"); ap.add_argument("out")
ap.add_argument("--dur", type=float, required=True); ap.add_argument("--fps", type=int, default=24)
ap.add_argument("--w", type=int, default=1080); ap.add_argument("--h", type=int, default=1920); ap.add_argument("--alpha", action="store_true")
A = ap.parse_args()
tmp = tempfile.mkdtemp(prefix="rh_")
SEEK = """(t) => { for (const a of document.getAnimations()) { a.pause(); a.currentTime = t * 1000; }
                   if (window.seek) window.seek(t); }"""
with sync_playwright() as p:
    try: b = p.chromium.launch(channel="chrome")
    except Exception: b = p.chromium.launch()          # no Google Chrome installed: Playwright's bundled Chromium
    pg = b.new_page(viewport={"width": A.w, "height": A.h})
    pg.goto("file:///" + os.path.abspath(A.html).replace(os.sep, "/"))
    pg.evaluate("document.fonts.ready")
    n = round(A.dur * A.fps)
    for k in range(n):
        pg.evaluate(SEEK, k / A.fps)
        pg.screenshot(path=os.path.join(tmp, f"{k:05d}.png"), omit_background=A.alpha)
    b.close()
inp = ["-framerate", str(A.fps), "-i", os.path.join(tmp, "%05d.png")]
enc = (["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le"] if A.alpha
       else ["-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p"])
subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + inp + enc + [A.out], check=True)
shutil.rmtree(tmp, ignore_errors=True)
print("rendered", A.out, f"{n} frames")
