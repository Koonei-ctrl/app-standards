#!/usr/bin/env python3
"""build_clips.py - make the whole video batch from the STORYBOARD, one request per shot. Replaces build_seedance.py
(which worked per script line and could not do voiceover ads, where most shots have no lip-sync).

  py -3 build_clips.py prep  <project> [--shots 04a,10a] [--takes auto|1|2|3] [--round r1] [--broll-model happy_wan|kling|magi_2]
                             [--lipsync-model heygen] [--resolution 480p|720p|1080p] [--allow-seedance]
  py -3 build_clips.py batch <project> [same options]

Models (DEFAULTS item 5, table in models.py): sync shots -> HeyGen, b-roll / acting shots -> Happy Wan (default), Kling or
MAGI-2. Seedance (as b-roll or lip-sync model) only with --allow-seedance, after the user agreed. Defaults come from
project.json "models": {"broll": ..., "lipsync": ...} and "resolution"; a model without that resolution uses its own
(MAGI-2 is 1080p only). Clip folder: project.json clips_dir, else 03_CLIPS_SEEDANCE_480p if it exists, else 03_CLIPS.

Reads _build/storyboard_timed.tsv (from shot-planner/scripts/storyboard.py). For every shot with clip_s > 0:
  sync shot (storyboard column `sync` = speaker): cuts that shot's words out of the picked voice (voff, vlen), adds 0.6 s
       lead silence on short lines, pads to exactly clip_s -> 02_AUDIO/_sync/<shot>.mp3 (old projects: _seedance; also the
       QA reference).
       Recipe A: audio length = clip length. 2 takes up front when short (< 2.5 s) or with an inner pause >= 0.8 s.
  acting shot (no sync): no audio, generate_audio off, mouths closed, 1 take.
prep  : writes the padded audio, <clips>/_plan_<round>.tsv, the credit quote per model, and lists what to upload:
        audio (Seedance lip-sync only) -> <sync audio>/audio_media_ids.tsv (<shot><TAB>media_id);
        frames that are crops (no job id) -> 01_FRAMES/frame_media_ids.tsv (<shot><TAB>media_id).
batch : prints generate_video_batch requests for the Higgsfield shots (chunks of 8 = the concurrency limit), and writes
        <clips>/_heygen_<round>.tsv for the HeyGen lip-sync shots (frame, padded audio, length) with the steps to run. The prompt of every shot is built
        from its storyboard row: shows, why, size/angle, move, and for `match` shots where the previous shot left the
        action. Optional 02_AUDIO/direction.json[<shot>] adds beat-by-beat acting (see part 04). Open notes for
        video-ad on that shot are appended. Clips save as <clips>/<shot>.mp4 (1 take) or <shot>_tK.mp4;
        check_takes.py picks the best take of sync shots and copies it to <shot>.mp4.
"""
import argparse, csv, json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_seedance import sh, speech, directed_prompt, tsv, LANGS, PIXAR, REAL
import models as M

SIZE = {"ECU": "extreme close-up", "CU": "close-up", "MCU": "medium close-up", "MS": "medium shot", "WS": "wide shot"}
ANGLE = {"EYE": "eye level", "LOW": "low angle looking up", "HIGH": "high angle looking down", "OTS": "over the shoulder",
         "POV": "point of view", "DUTCH": "tilted dutch angle", "TOP": "top-down"}
MOVE = {"static": "locked-off camera", "push-in": "slow push-in", "pull-out": "slow pull-out", "snap-zoom": "fast snap-zoom in at the start, then hold",
        "track-back": "camera tracks backwards with the subject", "pan-L": "slow pan left", "pan-R": "slow pan right", "handheld": "slight handheld drift"}
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["prep", "batch"]); ap.add_argument("project")
    ap.add_argument("--shots", default=""); ap.add_argument("--takes", default="auto"); ap.add_argument("--round", default="r1")
    ap.add_argument("--broll-model", default=""); ap.add_argument("--lipsync-model", default=""); ap.add_argument("--resolution", default="")
    ap.add_argument("--allow-seedance", action="store_true", help="DEFAULTS item 5: only after the user agreed to Seedance for this job")
    a = ap.parse_args(); P = os.path.abspath(a.project); J = lambda *x: os.path.join(P, *x)
    cfg = json.load(open(J("project.json"), encoding="utf-8")); only = set(x for x in a.shots.split(",") if x)
    cm = cfg.get("models", {})
    broll = M.resolve(a.broll_model or cm.get("broll") or M.DEFAULT_BROLL); lips = M.resolve(a.lipsync_model or cm.get("lipsync") or M.DEFAULT_LIPSYNC)
    if broll == "heygen": sys.exit("HeyGen is for lip-sync shots; pick happy_wan, kling or magi_2 for b-roll")
    if lips != "heygen" and not M.MODELS[lips]["lipsync"]: sys.exit(f"{lips} can't do lip-sync (MAGI-2 failed it, 2 Dec): use heygen")
    if "seedance_2_5" in (broll, lips) and not a.allow_seedance:
        sys.exit("Seedance is the exception (DEFAULTS item 5): say why and quote it, and after the user agrees re-run with --allow-seedance")
    want_res = a.resolution or cfg.get("resolution", "480p")
    model_of = lambda sync: lips if sync else broll
    tp = J("_build", "storyboard_timed.tsv")
    if not os.path.exists(tp): sys.exit("no _build/storyboard_timed.tsv: run shot-planner/scripts/storyboard.py first")
    R = list(csv.DictReader(open(tp, encoding="utf-8"), delimiter="\t"))
    SD = M.sync_audio_dir(P); CL = M.clips_dir(P, cfg); os.makedirs(SD, exist_ok=True); os.makedirs(CL, exist_ok=True)
    plan = os.path.join(CL, f"_plan_{a.round}.tsv")
    todo = [r for r in R if str(r.get("clip_s", "0")) not in ("0", "") and (not only or r["shot"] in only)]
    jobs = {}
    fj = J(cfg.get("frames_log", "01_FRAMES/frames_jobs.tsv"))
    if os.path.exists(fj):
        for l in open(fj, encoding="utf-8"):
            c = l.rstrip("\n").split("\t")
            if len(c) >= 2 and UUID.match(c[1]): jobs[c[0]] = c[1]          # later rows (re-angles) win
    fmed = tsv(J("01_FRAMES", "frame_media_ids.tsv"))

    if a.cmd == "prep":
        out = ["shot\tsync\ttakes\tdur\tlead\tspeech_end\tinner_pause\tsays"]; up_a, up_f, cost, hg_secs = [], [], {}, 0
        for r in todo:
            s = r["shot"]; D = int(r["clip_s"]); sync = (r.get("sync") or "").strip(); mdl = model_of(sync)
            if mdl != "heygen":
                fD = M.fit_duration(mdl, D)
                if fD != D: print(f"NOTE {s}: {M.MODELS[mdl]['name']} takes {M.MODELS[mdl]['dur'][0]}-{M.MODELS[mdl]['dur'][1]} s, clip {D}s -> {fD}s"); D = fD
            if sync:
                v = J("02_AUDIO", r["line"] + ".mp3"); voff = float(r["voff"]); vlen = float(r["vlen"]); lead = 0.6 if vlen < 2.5 else 0.0
                if lead + vlen + 0.3 > D: print(f"FIX {s}: speech {vlen:.1f}s + lead does not fit clip_s {D}: re-run storyboard.py"); continue
                o = os.path.join(SD, s + ".mp3")
                sh("ffmpeg", "-v", "error", "-y", "-i", v, "-af",
                   f"atrim=start={max(0, voff - 0.03):.3f}:duration={vlen + 0.06:.3f},asetpts=PTS-STARTPTS,afade=t=out:st={vlen:.3f}:d=0.05,adelay={int(lead * 1000)}:all=1,apad=whole_dur={D},atrim=0:{D}",
                   "-ar", "44100", "-ac", "1", "-b:a", "128k", o)
                _, _, pause = speech(o)
                t = int(a.takes) if a.takes != "auto" else (2 if vlen < 2.5 or pause >= 0.8 else 1)
                out.append(f"{s}\t{sync}\t{t}\t{D}\t{lead}\t{lead + vlen:.2f}\t{pause:.2f}\t{r.get('says', '')}")
                if mdl != "heygen": up_a.append(o)
                print(f"{s:8s} SYNC {sync:10s} speech {vlen:4.2f}s -> {D}s x{t}   \"{r.get('says', '')[:50]}\"")
            else:
                t = int(a.takes) if a.takes != "auto" else 1
                out.append(f"{s}\t\t{t}\t{D}\t0\t0\t0\t"); print(f"{s:8s} acting                edit {float(r['edit_s']):4.2f}s -> {D}s x{t}")
            if mdl == "heygen": hg_secs += D * t
            else: res = M.pick_res(mdl, want_res); k = (mdl, res); cost[k] = cost.get(k, 0) + D * t
            if mdl != "heygen" and s not in jobs and s not in fmed:
                f = J("01_FRAMES", s + ".png"); up_f.append(f if os.path.exists(f) else f + "   <- MISSING: make the frame first")
        open(plan, "w", encoding="utf-8").write("\n".join(out) + "\n")
        print(f"\nplan: {plan}\n{len(out) - 1} shots. Quote this before sending:")
        for (mdl, res), sec in cost.items():
            print(f"  {M.MODELS[mdl]['name']:12s} {res:5s} {sec:4d} s x {M.MODELS[mdl]['cps'][res]}/s = ~{M.credits(mdl, res, sec):.0f} Higgsfield credits")
        if cost: print(f"  Higgsfield total ~{sum(M.credits(m, r, x) for (m, r), x in cost.items()):.0f} credits")
        if hg_secs: print(f"  HeyGen lip-sync {hg_secs} s of video: check the HeyGen wallet / plan credits before the batch")
        if up_a: print(f"upload (type audio), then write {os.path.join(SD, 'audio_media_ids.tsv')}  <shot><TAB>media_id:\n  " + "\n  ".join(up_a))
        if up_f: print("upload (type image), then write 01_FRAMES/frame_media_ids.tsv  <shot><TAB>media_id:\n  " + "\n  ".join(up_f))
        return

    rows = {l.split("\t")[0]: l.rstrip("\n").split("\t") for l in list(open(plan, encoding="utf-8"))[1:]}
    aids = tsv(os.path.join(SD, "audio_media_ids.tsv")); dp = J("02_AUDIO", "direction.json")
    direction = json.load(open(dp, encoding="utf-8")) if os.path.exists(dp) else {}
    notes = {}
    if os.path.exists(J("_build", "notes.tsv")):
        for l in open(J("_build", "notes.tsv"), encoding="utf-8"):
            c = l.rstrip("\n").split("\t")
            if len(c) >= 6 and "video-ad" in c[2] and c[5] == "open": notes.setdefault(c[3], []).append(c[4])
    stylestr = (cfg.get("style", "") + cfg.get("format", "")).lower(); pixar = "pixar" in stylestr or "3d" in stylestr
    lang = LANGS.get(cfg.get("language", "it"), "Italian"); core = (PIXAR if pixar else REAL).format(lang=lang)
    look = "Pixar-quality 3D animation, expressive squash-and-stretch acting, big readable faces" if pixar else "Realistic footage, natural acting, real skin texture"
    reqs, missing, heygen = [], [], []
    for i, r in enumerate(R):
        s = r["shot"]
        if s not in rows or (only and s not in only): continue
        _, sync, takes, D, lead, send, pause, says = (rows[s] + [""] * 8)[:8]; D = int(D); lead = float(lead); send = float(send)
        mdl = model_of(sync)
        if mdl == "heygen":
            f = J("01_FRAMES", s + ".png")
            heygen.append(f"{s}\t{sync}\t{takes}\t{D}\t{f if os.path.exists(f) else 'MISSING ' + f}\t{os.path.join(SD, s + '.mp3')}\t{says}")
            continue
        res = M.pick_res(mdl, want_res)
        frame = fmed.get(s) or jobs.get(s); aid = aids.get(s)
        if not frame or (sync and not aid): missing.append(f"{s}: frame={'ok' if frame else 'MISSING'}" + (f" audio={'ok' if aid else 'MISSING'}" if sync else "")); continue
        sz = r["size"]; push = f"moving from {SIZE.get(sz.split('>')[0], sz)} to {SIZE.get(sz.split('>')[-1], sz)}" if ">" in sz else SIZE.get(sz, sz)
        prev = R[i - 1] if i else None
        cont = (f"CONTINUITY: continues directly from the previous shot ({prev['shows']}): same room, props, clothes and positions; the action is already under way on the first frame."
                if prev is not None and r.get("link") == "match" else "CONTINUITY: same characters, room and light as the start image.")
        dj = direction.get(s) or {}
        if sync and dj.get("beats"):
            dj = dict(dj); dj.setdefault("style", look); dj.setdefault("shot", f"{push}, {ANGLE.get(r['angle'], r['angle'])}: {r['shows']}"); dj.setdefault("camera", MOVE.get(r["move"], r["move"]))
            prompt = directed_prompt(dj, s, sync, says, D, lead, send, core, os.path.join(SD, s + ".mp3"), lang) + "\n" + cont
        else:
            lines = [f"STYLE: {look}.", f"SHOT: {push}, {ANGLE.get(r['angle'], r['angle'])}. CAMERA: {MOVE.get(r['move'], r['move'])}.",
                     f"ACTION: {r['shows']}.", f"INTENT (what the viewer must get): {r['why']}."]
            if dj.get("beats"): lines.append("BEATS: " + "; then ".join(dj["beats"]) + ".")
            if dj.get("environment"): lines.append(f"ENVIRONMENT: {dj['environment']}.")
            lines.append(cont)
            if sync:
                who = sync.replace("_", " ").title()
                lines.append(f"LIP-SYNC: {core} Only {who} speaks; every other character keeps their mouth closed. The reference audio is the exact soundtrack of this {D}-second video: "
                             + (f"complete silence 0.00-{lead:.2f} s, then " if lead else "") + f"speech from {lead:.2f} s to {send:.2f} s as ONE continuous delivery, then complete silence until {D} s. "
                             "Do not slow down, stretch, re-time or re-voice; no pause after the first word; do not fill the silence with speech.")
            else: lines.append("Nobody speaks: every mouth stays closed (the story is told by a voiceover). The acting carries the moment for the whole clip, no frozen bodies.")
            lines.append(f"AVOID: {dj.get('avoid', 'text, subtitles, readable screens, extra people, cuts, morphing faces')}.")
            prompt = "\n".join(lines)
        if notes.get(s): prompt += "\nNOTE: " + " ".join(notes[s])
        medias = [{"value": frame, "role": "start_image"}] + ([{"value": aid, "role": "audio_references"}] if sync else [])
        for k in range(1, int(takes) + 1):
            reqs.append({"index": len(reqs), "params": M.params(mdl, res, D, prompt, medias, audio=bool(sync)),
                         "_save_as": f"{s}.mp4" if (int(takes) == 1 and not sync) else f"{s}_t{k}.mp4"})
    if heygen:
        hp = os.path.join(CL, f"_heygen_{a.round}.tsv")
        open(hp, "w", encoding="utf-8").write("shot\tspeaker\ttakes\tdur\tframe\taudio\tsays\n" + "\n".join(heygen) + "\n")
        print(f"# HeyGen lip-sync: {len(heygen)} shots -> {hp}\n#   per shot: photo avatar from the frame, upload the padded audio, create_video_from_avatar "
              f"(best available model, 9:16), save as {CL}/<shot>_t<k>.mp4, then check_takes.py", file=sys.stderr)
        for l in heygen:
            if "\tMISSING " in l: missing.append(l.split("\t")[0] + ": frame=MISSING")
    if missing: print("NOT READY:\n  " + "\n  ".join(missing), file=sys.stderr)
    names = os.path.join(CL, f"_batch_{a.round}_names.tsv")
    open(names, "w", encoding="utf-8").write("".join(f"{r['index']}\t{r.pop('_save_as')}\n" for r in reqs))
    for i in range(0, len(reqs), 8):
        print(f"# chunk {i // 8 + 1} (indexes {i}-{min(i + 8, len(reqs)) - 1}); send the next chunk as slots free up")
        print(json.dumps(reqs[i:i + 8], ensure_ascii=False))
    print(f"# {len(reqs)} requests; index->file map: {names}", file=sys.stderr)
    sys.exit(1 if missing else 0)

if __name__ == "__main__": main()
