"""Place picked video effects on the right words, with safe spacing, and write the plan for the effects skill.

1) Find candidate moments (numbers, %, before/after words, lists, timers, myths, questions, CTA, the client's topic words):
   py -3 place_effects.py suggest words.json [--topic "word1,word2"]
2) Place picks:
   py -3 place_effects.py place words.json picks.json out_effects.json [--total 32.5] [--busy 0-0:broll,24.0-32.5:outro]
   [--max-per-30 4] [--gap 2.0]

words.json: [{"w": "word", "s": start, "e": end}, ...]  (effects/scripts/words.py output; ElevenLabs Scribe JSON with
            "words":[{"text","start","end"}] also works).
picks.json: [{"fx": "backdrop-word", "word": "<topic>", "nth": 1, "dur": 2.5, "lead": 0.1, "why": "hook topic", "text": "<TOPIC>"}, ...]
            "word" can be a phrase ("dopo 30 giorni"); "nth" picks the occurrence (default 1); "at": seconds overrides "word".
            Every other key (text, to, from, ticks, color, look, ...) is passed to fx.py unchanged.
            "ticks_words": ["word1","word2"] is turned into the "ticks" option (seconds joined with |) for todo/apple-toggles.
--busy:     time ranges with no face (b-roll, full-screen UI, outro, screen recording) - effects may not touch them.
Rules enforced: window 0.8-6 s, inside the video, not in busy ranges, overlay effects don't overlap each other (a camera
effect may overlap one overlay), >= --gap s of clean picture between overlays, at most --max-per-30 effects per 30 s,
camera effects listed first. Violations are printed as FIX lines and the pick is dropped (exit 1)."""
import json, re, sys, argparse, unicodedata

CAMERA = {"locked-on", "lean-in", "spotlight", "slow-push", "over-the-shoulder-zoom", "headline-box"}
DEFAULT_DUR = {"lean-in": 1.0, "reject-stamp": 1.2, "tap": 1.8, "locked-on": 2.0, "select-resize": 2.0, "huge-strike": 2.0,
               "backdrop-word": 2.5, "spotlight": 2.5, "swipe": 2.5, "liquid-glass-graph": 3.0, "todo": 4.0,
               "checklist": 4.0, "messages": 3.5, "over-the-shoulder-zoom": 5.0, "slow-push": 3.0, "countdown-flip": 2.5}

def norm(s):
    s = unicodedata.normalize("NFKD", s.lower()); s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^\w%]+", "", s)

def load_words(p):
    d = json.load(open(p, encoding="utf-8"))
    if isinstance(d, dict): d = d.get("words", [])
    out = []
    for w in d:
        if "w" in w: out.append({"w": w["w"], "s": float(w["s"]), "e": float(w["e"])})
        elif w.get("type", "word") == "word" and "text" in w: out.append({"w": w["text"], "s": float(w["start"]), "e": float(w["end"])})
    return [w for w in out if norm(w["w"])]

def find(words, phrase, nth=1):
    toks = [norm(t) for t in phrase.split() if norm(t)]; hits = 0
    for i in range(len(words) - len(toks) + 1):
        if all(norm(words[i + k]["w"]) == toks[k] for k in range(len(toks))):
            hits += 1
            if hits == nth: return words[i]["s"], words[i + len(toks) - 1]["e"]
    return None

TRIGGERS = {
    "number / stat -> liquid-glass-graph, select-resize": r"^\d+([.,]\d+)?%?$|^(percento|percent|top|record|punti|points)$",
    "before/after -> swipe, over-the-shoulder-zoom": r"^(prima|dopo|before|after|adesso|ora|now|giorni|days|settimane|weeks)$",
    "list / steps -> todo, lineup, the-bill": r"^(primo|secondo|terzo|first|second|third|step|passo|esercizi|exercises|cose|things|tipi|types)$",
    "timer / speed -> countdown-flip, lean-in": r"^(minuti|minutes|secondi|seconds|veloce|fast|subito|quickly)$",
    "myth / wrong -> huge-strike, reject-stamp": r"^(mito|myth|falso|false|sbagliato|wrong|mai|never|smetti|stop|nessuno|nobody)$",
    "secret / confession -> spotlight, slow-push": r"^(segreto|secret|confesso|confess|onesta|honest|verita|truth)$",
    "CTA -> lean-in, headline-box, tape-label": r"^(scarica|download|prova|try|link|gratis|free|oggi|today|clicca|tap)$",
}

def suggest(words):
    print("Candidate moments (time  word  -> fitting effects). The first 3 s are the hook window.\n")
    for i, w in enumerate(words):
        n = norm(w["w"]); tags = [k for k, rx in TRIGGERS.items() if re.search(rx, n)]
        if w["w"].strip().endswith("?"): tags.append("question -> locked-on, lean-in, pause-point")
        for t in tags:
            ctx = " ".join(x["w"] for x in words[max(0, i - 3): i + 4])
            print(f"{w['s']:6.2f}  {w['w']:<14} {t:<48} | {ctx}")
    print(f"\nwords end at {words[-1]['e']:.2f}s")

def place(words, picks, total, busy, max30, gap):
    out, fixes = [], []
    for p in picks:
        p = dict(p); fx = p.pop("fx"); why = p.pop("why", ""); lead = float(p.pop("lead", 0.1))
        dur = float(p.pop("dur", DEFAULT_DUR.get(fx, 2.5)))
        if "at" in p: s0 = float(p.pop("at")); label = f"@{s0:.2f}s"
        else:
            phrase = p.pop("word"); nth = int(p.pop("nth", 1)); hit = find(words, phrase, nth)
            if not hit: fixes.append(f"{fx}: word '{phrase}' (#{nth}) not found in the voice"); continue
            s0 = hit[0]; label = f"'{phrase}'"
        if "ticks_words" in p:
            ts = []
            for tw in p.pop("ticks_words"):
                h = find(words, tw)
                if h: ts.append(f"{h[0]:.2f}")
                else: fixes.append(f"{fx}: tick word '{tw}' not found")
            p["ticks"] = "|".join(ts)
        start = max(0.0, round(s0 - lead, 2)); end = round(min(total, start + dur), 2)
        out.append({"fx": fx, "start": start, "end": end, **p, "_why": why, "_on": label, "_rank": len(out)})
    keep = []
    for e in sorted(out, key=lambda e: e["start"]):
        d = e["end"] - e["start"]; bad = None
        if d < 0.8: bad = f"window {d:.1f}s too short (video ends?)"
        elif d > 6: bad = f"window {d:.1f}s too long (max 6)"
        for a, b, tag in busy:
            if e["start"] < b and e["end"] > a: bad = f"touches {tag} {a}-{b}s (no face there)"
        if not bad and e["fx"] not in CAMERA:
            for k in keep:
                if k["fx"] in CAMERA: continue
                if e["start"] < k["end"] + gap and e["end"] > k["start"] - gap:
                    bad = f"too close to {k['fx']} ({k['start']}-{k['end']}s); need {gap}s clean between overlays"
        if bad: fixes.append(f"{e['fx']} on {e['_on']} at {e['start']}s: {bad}"); continue
        keep.append(e)
    limit = max(1, round(max30 * total / 30))
    if len(keep) > limit:   # picks.json order = importance: keep the first ones listed
        keep.sort(key=lambda e: e["_rank"])
        for e in keep[limit:]: fixes.append(f"{e['fx']} at {e['start']}s: over the limit of {limit} effects for {total:.0f}s - dropped (least important = last in picks.json)")
        keep = keep[:limit]
    keep.sort(key=lambda e: (e["fx"] not in CAMERA, e["start"]))
    return keep, fixes

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["suggest", "place"]); ap.add_argument("words")
    ap.add_argument("picks", nargs="?"); ap.add_argument("out", nargs="?"); ap.add_argument("--total", type=float)
    ap.add_argument("--busy", default=""); ap.add_argument("--max-per-30", type=float, default=4); ap.add_argument("--gap", type=float, default=2.0)
    ap.add_argument("--lang", default="it"); ap.add_argument("--topic", default="", help="the client's topic words from the brief, comma separated")
    A = ap.parse_args()
    if A.topic: TRIGGERS["topic word -> backdrop-word, locked-on"] = "^(" + "|".join(norm(t) for t in A.topic.split(",") if norm(t)) + ")$"
    W = load_words(A.words)
    if not W: sys.exit("no words in " + A.words)
    if A.mode == "suggest": suggest(W); sys.exit(0)
    total = A.total or W[-1]["e"] + 0.5
    busy = []
    for r in filter(None, A.busy.split(",")):
        rng, _, tag = r.partition(":"); a, b = rng.split("-"); busy.append((float(a), float(b), tag or "busy"))
    picks = json.load(open(A.picks, encoding="utf-8"))
    keep, fixes = place(W, picks, total, busy, A.max_per_30, A.gap)
    print(f"{'start':>6} {'end':>6}  {'effect':<24} on            why")
    for e in sorted(keep, key=lambda e: e["start"]): print(f"{e['start']:6.2f} {e['end']:6.2f}  {e['fx']:<24} {e['_on']:<13} {e['_why']}")
    plan = {"effects": [{k: v for k, v in e.items() if not k.startswith("_")} for e in keep]}
    json.dump(plan, open(A.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for f in fixes: print("FIX:", f)
    print(f"wrote {A.out} ({len(keep)} effects)")
    sys.exit(1 if fixes else 0)
