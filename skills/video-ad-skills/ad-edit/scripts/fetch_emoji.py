"""Download Apple-style emoji PNGs (house rule: Apple emoji, never Windows/Google) into assets/emoji/.
Usage: py -3 fetch_emoji.py face-with-tears-of-joy_1f602 brain_1f9e0 ...
Names are Emojipedia slugs + codepoint, as in https://em-content.zobj.net/source/apple/419/<slug>_<code>.png
Templates use them as <img class="emo" src="../emoji/<code>.png"> sized to the text height (1em)."""
import sys, os, urllib.request
out = os.path.join(os.path.dirname(__file__), "..", "assets", "emoji"); os.makedirs(out, exist_ok=True)
for n in sys.argv[1:]:
    code = n.rsplit("_", 1)[-1]; dst = os.path.join(out, code + ".png")
    if os.path.exists(dst): print("have", dst); continue
    req = urllib.request.Request(f"https://em-content.zobj.net/source/apple/419/{n}.png", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r: open(dst, "wb").write(r.read())
    print("saved", dst)
