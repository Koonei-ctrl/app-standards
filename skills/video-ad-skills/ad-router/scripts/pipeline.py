"""The shared state of an ad project: which stage it is at, what the next skill may start, and notes passed between skills.
Every skill runs `check` before it starts and `gate` when its stage is approved; anything the next skill must know goes in a `note`.
  py -3 pipeline.py status <project>                     stage table, missing files per shot, open notes, NEXT step
  py -3 pipeline.py check  <project> <stage>             exit 1 (with the reason) if the stages before <stage> are not done
  py -3 pipeline.py gate   <project> <stage> "<who approved / what was checked>"     record an approval in project.json
  py -3 pipeline.py note   <project> --from <skill> --for <skill> [--shot ID] "<text>"   leave a hand-off note
  py -3 pipeline.py notes  <project> [--for <skill>] [--done N]                     list open notes / close note N
Stages, in order: brief voice storyboard masters frames clips edit captions deliver   (contract: ../PIPELINE.md)
A stage is DONE when its files exist AND, where it has a gate, the gate is recorded."""
import argparse, csv, datetime, glob, json, os, sys

STAGES = ["brief", "voice", "storyboard", "masters", "frames", "clips", "edit", "captions", "deliver"]
OWNER = {"brief": "video-ad (part 01)", "voice": "video-ad (part 02)", "storyboard": "shot-planner",
         "masters": "cast-lineup / location-plate / ensemble-master", "frames": "video-ad (part 03) + free-coverage / camera-angle",
         "clips": "video-ad (part 04)", "edit": "ad-edit (+ effects-picker)", "captions": "captions", "deliver": "video-ad (part 05)"}
GATED = {"brief": "user answered the one-message questions, cost quoted", "storyboard": "user approved the animatic (grey cards or frames)",
         "frames": "user approved animatic with real frames + the video quote", "clips": "every clip checked (acting, lip-sync), failures re-rolled",
         "edit": "qa_edit PASS + final watched in real time", "deliver": "files sent, credits reported, chain_test run"}

ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["status", "check", "gate", "note", "notes"]); ap.add_argument("project")
ap.add_argument("rest", nargs="*"); ap.add_argument("--from", dest="frm", default="?"); ap.add_argument("--for", dest="to", default="")
ap.add_argument("--shot", default="-"); ap.add_argument("--done", type=int)
A = ap.parse_args(); P = os.path.abspath(A.project); J = lambda *x: os.path.join(P, *x)
pjp = J("project.json"); pj = json.load(open(pjp, encoding="utf-8")) if os.path.exists(pjp) else {}
clipdir = lambda P, cfg: os.path.join(P, cfg.get("clips_dir") or ("03_CLIPS_SEEDANCE_480p" if os.path.isdir(os.path.join(P, "03_CLIPS_SEEDANCE_480p")) else "03_CLIPS"))  # models.clips_dir
CLD = os.path.basename(clipdir(P, pj))
gates = pj.get("gates", {}); has = lambda *pats: any(glob.glob(J(p)) for p in pats)
def board():
    for f in ("_build/storyboard_timed.tsv", "_build/storyboard.tsv"):
        if os.path.exists(J(f)): return list(csv.DictReader(open(J(f), encoding="utf-8"), delimiter="\t"))
    return []
def files(stage):
    """(ok, detail) from the files on disk"""
    B = board()
    if stage == "brief": return has("00_REF/brief.*") and bool(pj), "00_REF/brief.md + project.json"
    if stage == "voice":
        sc = J("02_AUDIO", "script.tsv")
        if not os.path.exists(sc): return False, "no 02_AUDIO/script.tsv"
        miss = [l.split("\t")[0] for l in open(sc, encoding="utf-8") if "\t" in l and not os.path.exists(J("02_AUDIO", l.split("\t")[0] + ".mp3"))]
        return not miss, ("all lines picked" if not miss else "no voice for: " + " ".join(miss[:8]))
    if stage == "storyboard":
        if not B: return False, "no _build/storyboard.tsv"
        nw = [r["shot"] for r in B if not (r.get("why") or "").strip()]
        ok = os.path.exists(J("_build", "storyboard_timed.tsv")) and not nw and has("_build/animatic*.mp4")
        return ok, f"{len(B)} shots" + (f", no reason: {' '.join(nw[:6])}" if nw else "") + ("" if has("_build/animatic*.mp4") else ", no animatic") + ("" if os.path.exists(J("_build", "storyboard_timed.tsv")) else ", storyboard.py not run")
    if stage == "masters":
        locs = sorted({r["loc"] for r in B if r.get("size") != "INS"}); miss = [l for l in locs if not has(f"01_FRAMES/MASTER_{l}.png")]
        return bool(locs) and not miss, (f"{len(locs)} scene masters" if not miss else "no 01_FRAMES/MASTER_<loc>.png for: " + " ".join(miss))
    if stage == "frames":
        need = [r["shot"] for r in B if r.get("move") != "freeze"]; miss = [s for s in need if not has(f"01_FRAMES/{s}.png")]
        return bool(need) and not miss, (f"{len(need)} frames" if not miss else "no 01_FRAMES/<shot>.png for: " + " ".join(miss[:10]))
    if stage == "clips":
        need = [r["shot"] for r in B if str(r.get("clip_s", "1")) not in ("0", "")]; miss = [s for s in need if not has(f"{CLD}/{s}.mp4")]
        return bool(need) and not miss, (f"{len(need)} clips" if not miss else "no clip for: " + " ".join(miss[:10]))
    if stage == "edit":
        cm = str(pj.get("clean_master") or "").split(" ")[0]
        return os.path.exists(J("_build", "edl.tsv")) and bool(cm) and os.path.exists(J(cm)), "_build/edl.tsv + clean master in project.json"
    if stage == "captions": return has("*NOCAPTIONS*.mp4") and len(glob.glob(J("*.mp4"))) >= 2, "captioned file + _NOCAPTIONS copy"
    if stage == "deliver": return bool(pj.get("deliverables")) and (os.path.exists(J("COST_LOG.csv")) or os.path.exists(J("CREDITS_LOG.csv"))), "deliverables in project.json + COST_LOG.csv"
def state(stage):
    ok, d = files(stage)
    if not ok: return "todo", d
    if stage in GATED and stage not in gates: return "gate", d + " | waiting for gate: " + GATED[stage]
    return "done", d + (f" | gate: {gates[stage]['note']}" if stage in gates else "")
NP = J("_build", "notes.tsv")
def notes(): return [l.rstrip("\n").split("\t") for l in open(NP, encoding="utf-8")] if os.path.exists(NP) else []
def show_notes(to=""):
    for i, n in enumerate(notes()):
        if n[5] == "open" and (not to or to in n[2]): print(f"   note {i}: [{n[1]} -> {n[2]}] shot {n[3]}: {n[4]}")

if A.cmd == "status":
    print(f"PIPELINE {os.path.basename(P)}"); nxt = None
    sr = pj.get("style_reference") or ({"card": "00_REF/style-card.md"} if os.path.exists(J("00_REF", "style-card.md")) else None)
    if sr: print(f"  style      style-reference (optional, free)                   card: {sr.get('card', '00_REF/style-card.md')}  <- shot-planner, ad-edit, captions read it")
    elif has("00_REF/ref_*.mp4", "00_REF/ref_*.mov"): print("  style      style-reference                                    reference video in 00_REF/ but no style-card.md yet: run style-reference before storyboard")
    if isinstance(pj.get("script"), dict): sc = pj["script"]; print(f"  script     ad-script (stage {sc.get('stage','?')}, angle {sc.get('angle','?')}, {sc.get('words','?')} words)" + ("" if "script" in gates else "  <- waiting for the user's approval of the script"))
    elif os.path.exists(J("_build", "script_draft.md")): print("  script     ad-script draft exists, script_check.py not run or project.json not updated")
    for s in STAGES:
        st, d = state(s); nxt = nxt or (s if st != "done" else None)
        print(f"  {'DONE' if st == 'done' else 'GATE' if st == 'gate' else 'todo':<5}{s:<11}{OWNER[s]:<50}{d}")
    print("open notes:"); show_notes()
    print(f"NEXT: {nxt} -> {OWNER[nxt]}" if nxt else "NEXT: nothing, all stages done")
elif A.cmd == "check":
    stage = A.rest[0]; bad = [(s,) + state(s) for s in STAGES[:STAGES.index(stage)] if state(s)[0] != "done"]
    for s, st, d in bad: print(f"NOT READY for {stage}: {s} is {'waiting for its gate' if st == 'gate' else 'not done'} ({d})")
    if not bad: print(f"OK to start {stage}. Notes for you:"); show_notes(OWNER[stage].split(" ")[0])
    sys.exit(1 if bad else 0)
elif A.cmd == "gate":
    stage = A.rest[0]; ok, d = files(stage)
    if not ok: sys.exit(f"cannot gate {stage}: files not complete ({d})")
    pj.setdefault("gates", {})[stage] = {"time": datetime.datetime.now().isoformat(timespec="minutes"), "note": " ".join(A.rest[1:])}
    json.dump(pj, open(pjp, "w", encoding="utf-8"), indent=1, ensure_ascii=False); print("gate recorded:", stage)
elif A.cmd == "note":
    os.makedirs(J("_build"), exist_ok=True)
    open(NP, "a", encoding="utf-8").write("\t".join([datetime.datetime.now().isoformat(timespec="minutes"), A.frm, A.to, A.shot, " ".join(A.rest).replace("\t", " "), "open"]) + "\n")
    print("note saved for", A.to)
elif A.cmd == "notes":
    if A.done is not None:
        N = notes(); N[A.done][5] = "done"; open(NP, "w", encoding="utf-8").write("".join("\t".join(n) + "\n" for n in N)); print("closed note", A.done)
    else: show_notes(A.to)
