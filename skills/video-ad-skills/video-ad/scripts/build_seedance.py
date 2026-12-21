#!/usr/bin/env python3
"""build_seedance.py - make the whole Seedance lip-sync batch from files, no hand-written prompts.

  py -3 build_seedance.py prep  <project> [--lines 03_cucina,05_verita] [--takes auto|1|2|3] [--round r1]
  py -3 build_seedance.py batch <project> [--round r1]

prep  : for every script line with a picked voice (02_AUDIO/NN_slug.mp3):
        - finds speech start/end and inner pauses (ffmpeg silencedetect, free),
        - short line (<2.5 s speech) -> 0.6 s lead silence,
        - duration D = max(4, ceil(lead + speech_end + 0.5)), max 30,
        - pads the voice to exactly D -> 02_AUDIO/_seedance/NN_slug.mp3 (this is also the QA reference),
        - risk: short line or an inner pause >= 0.8 s -> 2 takes up front (auto), else 1,
        - writes 03_CLIPS_SEEDANCE_480p/_plan_<round>.tsv and lists the padded files to upload.
        Upload those files (media_upload -> PUT -> media_confirm type=audio) and write
        02_AUDIO/_seedance/audio_media_ids.tsv  (NN_slug<TAB>media_id).
batch : prints the generate_video_batch requests JSON (chunks of <=12; Seedance runs max 8 at once).
        Frames: 01_FRAMES/frames_jobs.tsv (idx NN -> job_id). Per-line action/speaker: optional
        02_AUDIO/actions.tsv  (NN_slug<TAB>action[<TAB>speaker]).
        Prompt core: project.json lipsync.prompt_core if set, else a Pixar or realistic default.
Clips are then saved as 03_CLIPS_SEEDANCE_480p/NN_slug_tK.mp4 and checked with check_takes.py.
"""
import argparse, json, math, os, re, subprocess, sys

def sh(*a): return subprocess.run(a, capture_output=True, text=True)
def dur(f): return float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f).stdout)

def speech(f):
    """(start, end, longest inner pause) of speech in f, from silencedetect."""
    d = dur(f); err = sh("ffmpeg", "-hide_banner", "-i", f, "-af", "silencedetect=n=-35dB:d=0.25", "-f", "null", "-").stderr
    ss = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    se = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    sil = list(zip(ss, se + [d] * (len(ss) - len(se))))
    start = sil[0][1] if sil and sil[0][0] < 0.05 else 0.0
    end = sil[-1][0] if sil and sil[-1][1] >= d - 0.05 else d
    inner = [b - a for a, b in sil if a > start + 0.05 and b < end - 0.05]
    return start, end, max(inner, default=0.0)

def read_script(p):
    rows = []
    for l in open(p, encoding="utf-8"):
        c = l.rstrip("\n").split("\t")
        if len(c) >= 2 and c[0].strip():
            rows.append((c[0], c[1] if len(c) == 3 else "", c[-1]))
    return rows

def tsv(p, n=2):
    if not os.path.exists(p): return {}
    out = {}
    for l in open(p, encoding="utf-8"):
        c = l.rstrip("\n").split("\t")
        if len(c) >= 2: out[c[0]] = c[1:] if n > 2 else c[1]
    return out

PIXAR = ("Pixar-style 3D animated character speaks EXACTLY the reference audio line in {lang}, lip-sync matched from first to last syllable. "
         "The reference audio is the fixed master voice track: reproduce it word for word, do not regenerate, change or invent any speech, no dialect.")
REAL = ("Realistic person speaks EXACTLY the reference audio line in {lang}, natural lip-sync matched from first to last syllable. "
        "The reference audio is the fixed master voice track: reproduce it word for word, do not regenerate, change or invent any speech.")
def phrases(f):
    """Speech segments [(start, end)] of the padded voice, split at pauses >= 0.25 s (free, silencedetect)."""
    d = dur(f); err = sh("ffmpeg", "-hide_banner", "-i", f, "-af", "silencedetect=n=-35dB:d=0.25", "-f", "null", "-").stderr
    ss = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    se = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    sil = list(zip(ss, se + [d] * (len(ss) - len(se))))
    segs, t = [], 0.0
    for a, b in sil:
        if a - t > 0.12: segs.append((t, a))
        t = b
    if d - t > 0.12: segs.append((t, d))
    return segs

def split_text(text):
    """Script line -> spoken phrases, with [sound] tags (chuckles, sighs) kept as their own beats."""
    SOUND = ("chuckles", "laughs", "sighs", "scoffs", "giggles", "gasps")
    out = []
    for p in re.findall(r"\[[^]]*\]|[^.?!…\[]+[.?!…]*", text):
        p = p.strip()
        if not p: continue
        if p.startswith("["):
            if p[1:-1].strip().lower() in SOUND: out.append(p)   # audible beat, keep
            continue                                              # delivery tag like [whispering]: not a beat
        out.append(p)
    return out

def directed_prompt(dj, slug, speaker, text, D, lead, send, core, audio, lang):
    """02_AUDIO/direction.json -> one Seedance prompt. Keys per line (all optional except beats):
       style, shot, camera, beats[list, one acting note per spoken phrase/sound, in order], listener, environment, avoid.
       Times come from the real voice file, so every beat lands on its words."""
    who = speaker.replace("_", " ").title() if speaker else "the speaker"
    segs = phrases(audio) or [(lead, send)]; phr = split_text(text); beats = dj.get("beats", [])
    spoken, tail = beats[:len(phr)], beats[len(phr):]          # one beat per phrase/sound, the rest = silent tail
    # a phrase with no pause before it (e.g. "<word> [chuckles]") shares the previous segment: merge into it
    groups = [[i] for i in range(min(len(phr), len(segs)))]
    for i in range(len(segs), len(phr)): (groups[-1] if groups else groups.append([]) or groups[-1]).append(i)
    lines = []
    for g, (s, e) in zip(groups, segs):
        label = " then ".join(f'"{phr[i]}"' if not phr[i].startswith("[") else phr[i] for i in g)
        act = "; then ".join(spoken[i] for i in g if i < len(spoken))
        if act: lines.append(f"{s:.1f}-{e:.1f} s {label}: {act}")
    if tail: lines.append(f"{segs[-1][1]:.1f}-{D:.1f} s (silence): " + "; then ".join(tail))
    out = [
        f"STYLE: {dj.get('style', 'Pixar-quality 3D animation, expressive squash-and-stretch acting, big readable faces')}.",
        f"SHOT: {dj.get('shot', 'same framing as the start image')}. CAMERA: {dj.get('camera', 'locked off, very slow subtle push-in')}.",
        f"PERFORMANCE of {who}, timed to the voice:",
        *lines,
        f"LISTENER: {dj['listener']}." if dj.get("listener") else "",
        f"ENVIRONMENT: {dj['environment']}." if dj.get("environment") else "",
        f"LIP-SYNC: only {who} speaks, word for word in {lang} exactly as the reference audio, mouth shapes matched syllable by syllable; "
        f"speech {lead:.1f}-{send:.1f} s, silence after, do not stretch, re-time or add words; every other character keeps their mouth closed.",
        f"AVOID: {dj.get('avoid', 'text, subtitles, extra people, cuts, morphing faces, frozen stiff bodies')}.",
    ]
    return "\n".join(x for x in out if x)

LANGS = {"it": "Italian", "en": "English", "es": "Spanish", "fr": "French", "de": "German", "pt": "Portuguese", "nl": "Dutch", "pl": "Polish"}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["prep", "batch"]); ap.add_argument("project")
    ap.add_argument("--lines", default=""); ap.add_argument("--takes", default="auto"); ap.add_argument("--round", default="r1")
    a = ap.parse_args(); P = os.path.abspath(a.project); cfg = json.load(open(os.path.join(P, "project.json"), encoding="utf-8"))
    SD = os.path.join(P, "02_AUDIO", "_seedance"); os.makedirs(SD, exist_ok=True)
    CL = os.path.join(P, cfg.get("clips_dir", "03_CLIPS_SEEDANCE_480p")); os.makedirs(CL, exist_ok=True)
    plan = os.path.join(CL, f"_plan_{a.round}.tsv")
    only = set(x for x in a.lines.split(",") if x)

    if a.cmd == "prep":
        rows = [r for r in read_script(os.path.join(P, cfg.get("script", "02_AUDIO/script.tsv"))) if not only or r[0] in only]
        out = ["line\tspeaker\ttakes\tdur\tlead\tspeech_end\tinner_pause\ttext"]; up = []
        for slug, spk, text in rows:
            v = os.path.join(P, "02_AUDIO", slug + ".mp3")
            if not os.path.exists(v): print(f"skip {slug}: no picked voice 02_AUDIO/{slug}.mp3"); continue
            s, e, pause = speech(v); length = e - s
            lead = 0.6 if length < 2.5 else 0.0
            D = min(30, max(4, math.ceil(lead + (e - s) + 0.5)))  # Seedance 2.5 takes 4-30 s
            t = int(a.takes) if a.takes != "auto" else (2 if length < 2.5 or pause >= 0.8 else 1)
            o = os.path.join(SD, slug + ".mp3")
            # trim to speech, add lead, pad to exactly D
            sh("ffmpeg", "-v", "error", "-y", "-i", v, "-af",
               f"atrim=start={max(0, s - 0.03):.3f},asetpts=PTS-STARTPTS,adelay={int(lead * 1000)}:all=1,apad=whole_dur={D},atrim=0:{D}",
               "-ar", "44100", "-ac", "1", "-b:a", "128k", o)
            out.append(f"{slug}\t{spk}\t{t}\t{D}\t{lead}\t{lead + length:.2f}\t{pause:.2f}\t{text}")
            up.append(o)
            flag = "  <- 2 takes (short)" if length < 2.5 else ("  <- 2 takes (inner pause)" if pause >= 0.8 else "")
            print(f"{slug:22s} speech {length:4.2f}s pause {pause:4.2f}s -> {D}s x{t}{flag if a.takes == 'auto' else ''}")
        open(plan, "w", encoding="utf-8").write("\n".join(out) + "\n")
        n = sum(int(l.split("\t")[2]) for l in out[1:]); secs = sum(int(l.split("\t")[2]) * int(l.split("\t")[3]) for l in out[1:])
        print(f"\nplan: {plan}\n{n} clips, {secs} s of Seedance 480p (~{secs * 3} credits at 3/s)")
        print("upload these (type audio), then write 02_AUDIO/_seedance/audio_media_ids.tsv:")
        for f in up: print("  " + f)
        return

    rows = [l.rstrip("\n").split("\t") for l in open(plan, encoding="utf-8")][1:]
    ids = tsv(os.path.join(SD, "audio_media_ids.tsv")); frames = tsv(os.path.join(P, cfg.get("frames_log", "01_FRAMES/frames_jobs.tsv")), 3)
    acts = tsv(os.path.join(P, "02_AUDIO", "actions.tsv"), 3)
    dpath = os.path.join(P, "02_AUDIO", "direction.json")
    direction = json.load(open(dpath, encoding="utf-8")) if os.path.exists(dpath) else {}
    style = (cfg.get("style", "") + cfg.get("format", "")).lower()
    lang = LANGS.get(cfg.get("language", "it"), cfg.get("language", "Italian"))
    core = cfg.get("lipsync", {}).get("prompt_core") or (PIXAR if "pixar" in style or "3d" in style else REAL).format(lang=lang)
    multi = len({r[1] for r in rows if r[1]}) > 1  # several speakers in the script
    reqs, missing = [], []
    for slug, spk, takes, D, lead, send, pause, text in rows:
        if only and slug not in only: continue
        nn = slug.split("_")[0]; fj = (frames.get(nn) or [None])[0]; aid = ids.get(slug)
        if not fj or not aid: missing.append(f"{slug}: frame={'ok' if fj else 'MISSING'} audio_id={'ok' if aid else 'MISSING'}"); continue
        D = int(D); lead = float(lead); send = float(send)
        a_ = acts.get(slug) or []
        action = a_[0] if a_ else "natural small head and hand movement while speaking"
        speaker = (a_[1] if len(a_) > 1 else spk) or ""
        dj = direction.get(slug)
        if dj:  # directed prompt: style, shot, beat-by-beat acting timed to the voice, listener, room life
            prompt = directed_prompt(dj, slug, speaker, text, D, lead, send, core, os.path.join(SD, slug + ".mp3"), lang)
            for k in range(1, int(takes) + 1):
                reqs.append({"index": len(reqs), "params": {"model": "seedance_2_5", "mode": "omni_reference", "resolution": "480p",
                             "aspect_ratio": "9:16", "generate_audio": True, "duration": D, "prompt": prompt,
                             "medias": [{"value": fj, "role": "start_image"}, {"value": aid, "role": "audio_references"}]},
                             "_save_as": f"{slug}_t{k}.mp4"})
            continue
        tl = (f"The reference audio is the exact soundtrack of this {D}-second video: "
              + (f"complete silence 0.00-{lead:.2f} s, then " if lead else "")
              + f"speech from {lead:.2f} s to {send:.2f} s as ONE continuous delivery, then complete silence until {D} s. "
              "Do not slow down, stretch, re-time or re-voice; no pause after the first word; do not fill the silence with speech.")
        # always name the speaker: a frame can show 2+ people even when the script has one voice
        who = (f" Only {speaker.replace('_', ' ').title()} speaks; every other character in the frame keeps their mouth closed." if speaker else "")
        prompt = (f"{core}{who} {tl} Action: {action}. Static camera, same character, room and light as the start image, "
                  "no text, no extra people.")
        for k in range(1, int(takes) + 1):
            reqs.append({"index": len(reqs), "params": {"model": "seedance_2_5", "mode": "omni_reference", "resolution": "480p",
                         "aspect_ratio": "9:16", "generate_audio": True, "duration": D, "prompt": prompt,
                         "medias": [{"value": fj, "role": "start_image"}, {"value": aid, "role": "audio_references"}]},
                         "_save_as": f"{slug}_t{k}.mp4"})
    if missing: print("NOT READY:\n  " + "\n  ".join(missing), file=sys.stderr)
    names = os.path.join(CL, f"_batch_{a.round}_names.tsv")
    open(names, "w", encoding="utf-8").write("".join(f"{r['index']}\t{r.pop('_save_as')}\n" for r in reqs))
    for i in range(0, len(reqs), 12):
        print(f"# chunk {i // 12 + 1} (indexes {i}-{min(i + 12, len(reqs)) - 1})")
        print(json.dumps(reqs[i:i + 12], ensure_ascii=False))
    print(f"# {len(reqs)} requests; index->file map: {names}", file=sys.stderr)

if __name__ == "__main__": main()
