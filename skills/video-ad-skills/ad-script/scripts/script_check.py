"""script_check.py - turn _build/script_draft.md into 02_AUDIO/script.tsv and check every line against the client context.
Usage: python3 script_check.py <project> [--draft _build/script_draft.md] [--context 00_REF/context.md] [--wpm 156] [--target 35]
Draft format (one block per line):
  ## 01_hook   [stage: problem-aware, beat: ...]     <- slug, then optional tags
  You have a BOX of old photos ...                     <- the spoken line; CAPS words = key words for the captions
  why: ...   screen: ...   tts: Radiceo=Radichayo      <- optional lines; tts gives a respelling for the voice only
  ## HOOKS  (optional section: H2 and H3 lines, written the same way, go to _build/hooks.md)
Checks: banned-claim words from the context's "Never claim" / "Not for paid content" sections, brand spelling from the
glossary line, a trial price without the after-trial price, lines over 14 words or without a key word, runtime vs target."""
import argparse, json, os, re, sys
ap = argparse.ArgumentParser(); ap.add_argument("project"); ap.add_argument("--draft", default="_build/script_draft.md")
ap.add_argument("--context", default="00_REF/context.md"); ap.add_argument("--wpm", type=float, default=156.0); ap.add_argument("--target", type=float, default=0)
A = ap.parse_args(); P = os.path.abspath(A.project); J = lambda *x: os.path.join(P, *x)
STOP = set("a an the and or but so then to of in on at for with your you it its is are was be this that these those from by as if we our they their".split())
# ---- context: banned words, brand spellings, price rule
banned, brand, aliases, allowed = [], None, {}, set()
if os.path.exists(J(A.context)):
    ctx = open(J(A.context), encoding="utf-8").read()
    m = re.search(r"#+\s*Allowed claims.*?\n(.*?)(?=\n#+\s|\Z)", ctx, re.S | re.I)
    if m: allowed = {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z'-]+", m.group(1))}
    for head in ("Never claim", "Not for paid content", "Avoid"):
        m = re.search(r"#+\s*" + head + r".*?\n(.*?)(?=\n#+\s|\Z)", ctx, re.S | re.I)
        if m:
            for line in m.group(1).splitlines():
                line = line.strip(" -*")
                if not line: continue
                core = re.split(r"[(:]", line)[0]            # the claim itself, not the explanation after "(" or ":"
                # keep the content words of the banned claim, minus anything the allowed-claims section also uses and the brand
                words = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z'-]+", core)
                         if (w.lower() not in STOP and len(w) > 3 and w.lower() not in allowed and not core.lower().startswith(w.lower() + " "))
                         or w.lower() in ("billions", "archives", "records", "ancestors", "genealogists", "colouring", "colorize", "restoring", "testimonials", "countdown", "counter")]
                if words: banned.append((line[:70], words))
    m = re.search(r"\|\s*Name\s*\|\s*\*\*([A-Za-z0-9]+)\*\*", ctx)
    if m: brand = m.group(1)
pj = json.load(open(J("project.json"), encoding="utf-8")) if os.path.exists(J("project.json")) else {}
g = pj.get("glossary", {}); brand = brand or (g.get("terms") or [None])[0]; aliases = g.get("aliases", {})
# ---- parse the draft
if not os.path.exists(J(A.draft)): sys.exit(f"no draft at {A.draft}")
blocks, hooks, cur, section = [], [], None, "script"
for raw in open(J(A.draft), encoding="utf-8"):
    line = raw.rstrip("\n")
    if line.startswith("## "):
        head = line[3:].strip()
        if head.upper().startswith("HOOKS"): section = "hooks"; cur = None; continue
        slug = head.split()[0]; tags = re.search(r"\[(.*?)\]", head); cur = dict(slug=slug, tags=tags.group(1) if tags else "", text="", meta={})
        (hooks if section == "hooks" else blocks).append(cur); continue
    if cur is None or not line.strip(): continue
    m = re.match(r"(why|screen|tts|speaker):\s*(.*)", line.strip(), re.I)
    if m: cur["meta"][m.group(1).lower()] = m.group(2).strip(); continue
    cur["text"] = (cur["text"] + " " + line.strip()).strip()
if not blocks: sys.exit("no lines found: each line starts with '## <slug>'")
# ---- checks + outputs
os.makedirs(J("02_AUDIO"), exist_ok=True); os.makedirs(J("_build"), exist_ok=True)
tsv, tts, total_w, fixes, warns = [], [], 0, 0, 0
def lower_caps(t): return re.sub(r"\b([A-Z][A-Z'’-]{1,})\b", lambda m: m.group(1).lower() if m.group(1) not in ("A3", "A4", "TV", "PDF", "PNG", "GEDCOM", "I") else m.group(1), t)
print(f"{'line':10s} {'words':>5s} {'sec':>5s}  key words / findings")
for b in blocks:
    t = b["text"]; keys = [w for w in re.findall(r"\b[A-Z][A-Z'’-]{1,}\b", t) if w not in ("I",)]
    spoken = lower_caps(t); spoken = re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), spoken)
    if brand: spoken = re.sub(re.escape(brand), brand, spoken, flags=re.I)
    n = len(re.findall(r"[\w'’]+", spoken)); s = n / A.wpm * 60; total_w += n
    notes = []
    if not keys: notes.append("WARN no key word"); warns += 1
    if n > 14 and "." not in spoken[:-1] and "," not in spoken: notes.append(f"WARN {n} words in one breath"); warns += 1
    low = spoken.lower()
    for label, words in banned:
        hit = [w for w in words if re.search(r"\b" + re.escape(w) + r"\b", low)]
        if len(hit) >= 2 or (len(words) == 1 and hit): notes.append(f"FIX touches banned claim: '{label}' ({', '.join(hit)})"); fixes += 1
    if brand:
        for wrong in re.findall(r"\b" + re.escape(brand[:4]) + r"\w*", spoken):
            if wrong != brand and wrong.lower() not in {k.lower() for k in aliases}: notes.append(f"FIX brand spelled '{wrong}', glossary says '{brand}'"); fixes += 1
    if re.search(r"(€|\$|£)\s?\d|\d+[.,]\d\d\s?(€|\$|£)|\btrial\b", low) and not re.search(r"(then|after|every|al mese|ogni|/)", low): notes.append("WARN price or trial without the after-trial/period rule"); warns += 1
    speaker = b["meta"].get("speaker", "her"); tsv.append(f"{b['slug']}\t{speaker}\t{spoken}")
    tt = spoken
    for pair in b["meta"].get("tts", "").split(";"):
        if "=" in pair: a, c = pair.split("=", 1); tt = tt.replace(a.strip(), c.strip())
    tts.append(f"{b['slug']}\t{speaker}\t{tt}")
    print(f"{b['slug']:10s} {n:5d} {s:5.1f}  {', '.join(keys) or '-'}{'  | ' + '; '.join(notes) if notes else ''}")
open(J("02_AUDIO", "script.tsv"), "w", encoding="utf-8").write("\n".join(tsv) + "\n")
open(J("02_AUDIO", "script_tts.tsv"), "w", encoding="utf-8").write("\n".join(tts) + "\n")
if hooks:
    open(J("_build", "hooks.md"), "w", encoding="utf-8").write("# Hook options (same body)\n\n" + "\n".join(f"- **{h['slug']}** {h['tags']}: {h['text']}" for h in hooks) + "\n")
runtime = total_w / A.wpm * 60
print(f"\n{len(blocks)} lines, {total_w} words, ~{runtime:.0f} s at {A.wpm:.0f} wpm" + (f" (target {A.target:.0f} s: {'OK' if abs(runtime - A.target) <= A.target * 0.15 else 'off by ' + str(round(runtime - A.target)) + ' s'})" if A.target else ""))
print(f"banned-claim phrases loaded from context: {len(banned)}; brand: {brand}; hooks written: {len(hooks)}")
print(f"{fixes} FIX, {warns} WARN -> wrote 02_AUDIO/script.tsv, 02_AUDIO/script_tts.tsv" + (", _build/hooks.md" if hooks else ""))
sys.exit(1 if fixes else 0)
