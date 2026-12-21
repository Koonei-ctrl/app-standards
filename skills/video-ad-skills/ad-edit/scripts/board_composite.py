"""board_composite.py - composite a talking-head video into the "card on a paper board" layout (style-reference: podcast card).
Usage: python board_composite.py <project> --talk <talking.mp4> --board <board.mp4> --board-at 5.67 --board-end 31.29
         --card 105,150,870,640 [--insert 14.47,17.56,<image.png>] [--cu 10.48-14.47,23.65-26.94] [--outro <outro.mp4>] --out <file.mp4>
Timeline (seconds on the voice timeline = the talking video's timeline):
  0 .. board-at          full frame talking head (hook)
  board-at .. board-end  the board video is the background (it starts at board-at); the talking head is scaled into the CARD
                         rect with rounded corners (scale-in over --trans s at board-at, scale-out over --trans s at board-end)
  --insert a,b,img       between a and b the card shows the image (a real product screen) with a slow push-in
  --cu a-b,...           ranges where the card uses a tighter crop (the "CU" angle) instead of the chest-up crop
  board-end .. end       full frame again (close) with a slow push-in; then the outro with a 0.3 s crossfade
Audio: the talking video's own track (DEFAULTS item 5); the outro's audio is crossfaded in if it has one.
Frame by frame with numpy + Pillow over rawvideo pipes, 1080x1920 at --fps."""
import argparse, subprocess, os, numpy as np
from PIL import Image, ImageDraw, ImageFilter
ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--talk", required=True); ap.add_argument("--board", required=True)
ap.add_argument("--board-at", type=float, required=True); ap.add_argument("--board-end", type=float, required=True)
ap.add_argument("--card", default="105,150,870,640"); ap.add_argument("--insert", default=""); ap.add_argument("--cu", default="")
ap.add_argument("--outro", default=""); ap.add_argument("--out", required=True); ap.add_argument("--fps", type=int, default=24)
ap.add_argument("--trans", type=float, default=0.4); ap.add_argument("--radius", type=int, default=56)
A = ap.parse_args(); W, H, FPS = 1080, 1920, A.fps
P = os.path.abspath(A.project); J = lambda *x: os.path.join(P, *x)
CX, CY, CW, CH = [int(v) for v in A.card.split(",")]
cu_ranges = [tuple(float(v) for v in r.split("-")) for r in A.cu.split(",") if r]
ins = None
if A.insert:
    a, b, img = A.insert.split(","); ins = (float(a), float(b), Image.open(img if os.path.isabs(img) else J(img)).convert("RGB"))
def probe(f):
    o = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).decode().strip()
    return float(o)
def reader(f):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-i", f, "-r", str(FPS), "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-"], stdout=subprocess.PIPE, bufsize=10**8)
def frame(p):
    b = p.stdout.read(W * H * 3); return None if len(b) < W * H * 3 else np.frombuffer(b, np.uint8).reshape(H, W, 3)
tdur, bdur = probe(A.talk), probe(A.board)
talk, board = reader(A.talk), reader(A.board)
ease = lambda x: 1 - (1 - x) ** 3
FULL = (0, 0, W, H, 0); CARD = (CX, CY, CW, CH, A.radius)
def rect_at(t):
    if t < A.board_at: return FULL
    if t < A.board_at + A.trans: k = ease((t - A.board_at) / A.trans)
    elif t < A.board_end: k = 1.0
    elif t < A.board_end + A.trans: k = 1 - ease((t - A.board_end) / A.trans)
    else: return FULL
    return tuple(FULL[i] + (CARD[i] - FULL[i]) * k for i in range(5))
def crop_box(t, w, h):
    """source crop with the target aspect; chest-up by default, tighter and higher for CU ranges"""
    cu = any(a <= t < b for a, b in cu_ranges); asp = w / h
    cw, ch = (W, int(W / asp)) if asp >= W / H else (int(H * asp), H)
    s = 0.82 if cu else 1.0; cw, ch = int(cw * s), int(ch * s)
    cy = int(H * (0.34 if cu else 0.37)) if ch < H else H // 2
    left = min(max(0, W // 2 - cw // 2), W - cw); top = min(max(0, cy - ch // 2), H - ch)
    return (left, top, left + cw, top + ch)
_masks = {}
def rounded_mask(w, h, r):
    k = (w, h, int(r))
    if k not in _masks:
        m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=int(r), fill=255); _masks[k] = m
    return _masks[k]
tmp = J("_build", "_board_video.mp4")
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
n = int(round(tdur * FPS)); last_board = None; bi = 0
for i in range(n):
    t = i / FPS; tf = frame(talk)
    if tf is None: break
    base = Image.fromarray(tf)
    if A.board_at <= t < A.board_end + A.trans:
        if t < A.board_at + bdur:
            bf = frame(board)
            if bf is not None: last_board = bf
        if t >= A.board_end: canvas = base.copy()                      # scale-out: full frame behind the shrinking card
        else: canvas = Image.fromarray(last_board) if last_board is not None else Image.new("RGB", (W, H), (251, 248, 243))
        x, y, w, h, r = rect_at(t); w, h = max(2, int(w)), max(2, int(h))
        if ins and ins[0] <= t < ins[1]:
            k = (t - ins[0]) / max(0.01, ins[1] - ins[0]); z = 1.0 + 0.08 * k
            src = ins[2]; sw, sh = src.size; asp = w / h
            cw = int(sw / z) if sw / sh <= asp else int(sh * asp / z); ch = int(cw / asp)
            left = (sw - cw) // 2; top = int((sh - ch) * 0.15)
            piece = src.crop((left, top, left + cw, top + ch)).resize((w, h), Image.LANCZOS)
        else:
            piece = base.crop(crop_box(t, w, h)).resize((w, h), Image.LANCZOS)
        if r > 1 and t < A.board_end:
            sm = rounded_mask(w, h, r).filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.3))
            canvas.paste(Image.new("RGB", (w, h), (110, 100, 90)), (int(x), int(y) + 20), sm)
        canvas.paste(piece, (int(x), int(y)), rounded_mask(w, h, r))
        out = canvas
    elif t >= A.board_end:
        k = min(1, (t - A.board_end) / max(0.1, tdur - A.board_end)); z = 1 + 0.06 * k
        cw, ch = int(W / z), int(H / z); l, tp = (W - cw) // 2, (H - ch) // 2
        out = base.crop((l, tp, l + cw, tp + ch)).resize((W, H), Image.LANCZOS)
    else: out = base
    enc.stdin.write(np.asarray(out, np.uint8).tobytes())
enc.stdin.close(); enc.wait(); talk.kill(); board.kill()
vd = probe(tmp)
if A.outro:
    od = probe(A.outro)
    has_audio = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type", "-of", "csv=p=0", A.outro], capture_output=True, text=True).stdout.strip() != ""
    fc = f"[0:v][2:v]xfade=transition=fade:duration=0.3:offset={vd-0.3:.3f}[v];" + (f"[1:a][2:a]acrossfade=d=0.3[a]" if has_audio else f"[1:a]apad=pad_dur={od-0.3:.3f}[a]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-i", A.talk, "-i", A.outro, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", A.out], check=True)
else:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-i", A.talk, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", A.out], check=True)
print("wrote", A.out, f"({vd:.2f} s + outro)" if A.outro else f"({vd:.2f} s)")
