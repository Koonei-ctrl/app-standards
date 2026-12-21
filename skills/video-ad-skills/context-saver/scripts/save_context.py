#!/usr/bin/env python3
"""Save a client context.md into this folder's Claude memory as client facts, with the brief-always-wins rule.
usage: save_context.py <context.md> [--client NAME] [--cwd DIR]"""
import re, sys, os, shutil, datetime, argparse, json

ap = argparse.ArgumentParser(); ap.add_argument("context"); ap.add_argument("--client"); ap.add_argument("--cwd", default=os.getcwd())
a = ap.parse_args()
src = os.path.abspath(a.context); cwd = os.path.abspath(a.cwd)
if not os.path.exists(src): sys.exit(f"not found: {src}")
text = open(src, encoding="utf-8", errors="ignore").read()

# 1. copy into the client folder
dst = os.path.join(cwd, "context.md")
if os.path.abspath(src) != dst: shutil.copy2(src, dst)

# 2. extract
def first(pat, flags=re.I | re.M):
    m = re.search(pat, text, flags); return m.group(1).strip() if m else None
title = first(r"^#\s+(.+?)\s*(?:[—\-–:]\s*.*)?$") or os.path.basename(cwd)
client = a.client or re.split(r"[—\-–:(]", title)[0].strip()
slug = re.sub(r"[^a-z0-9]+", "-", client.lower()).strip("-") or "client"
figma = sorted(set(re.findall(r"https?://(?:www\.)?figma\.com/[^\s)>\]]+", text)))
links = sorted(set(re.findall(r"https?://[^\s)>\]]+", text)) - set(figma))
colours = sorted(set(re.findall(r"#[0-9A-Fa-f]{6}\b", text)))
langs = sorted(set(re.findall(r"\b(Italian|English|Spanish|French|German|Dutch|Polish|Portuguese|IT|EN|ES|FR|DE|NL|PL|PT-BR|PT-PT)\b", text)))
def section(names):
    for n in names:
        m = re.search(rf"^#{{1,4}}\s*[^\n]*\b{n}\b[^\n]*\n(.*?)(?=^#{{1,4}}\s|\Z)", text, re.I | re.M | re.S)
        if m: return m.group(1).strip()
    return None
sec = {k: section(v) for k, v in {
    "one_liner": ["In one paragraph", "Summary", "What it is", "Product"],
    "brand": ["Brand", "Visual", "Tone"],
    "claims": ["Claims", "Compliance", "Legal", "Never claim"],
    "pricing": ["Pricing", "Price"],
    "glossary": ["Glossary", "Spelling", "Names"],
    "outro": ["Outro", "CTA"],
    "audience": ["Audience", "Persona"],
    "status": ["Where it stands", "Status"],
}.items()}
SECRET = re.compile(r"(api[_ -]?key|secret|password|token|sk_[a-z0-9]{8,}|xi-api-key)", re.I)
dropped = []
def clean(s):
    if not s: return None
    out = []
    for ln in s.splitlines():
        if SECRET.search(ln): dropped.append(ln.strip()[:60]); continue
        out.append(ln)
    s = "\n".join(out).strip()
    return s[:1800] + (" …" if len(s) > 1800 else "")

# 3. memory file
home = os.path.expanduser("~"); mslug = cwd.replace("/", "-").replace("\\", "-").replace(":", "-")
mdir = os.path.join(home, ".claude", "projects", mslug, "memory"); os.makedirs(mdir, exist_ok=True)
today = datetime.date.today().isoformat()
body = [f"---", f"name: {slug}-context", f'description: "{client}: client facts from context.md (brand, claims, pricing, glossary, Figma links) as of {today}; the brief always wins over this"',
        "metadata:", "  type: project", "---", "",
        f"**Rule:** the pasted ad brief always wins over this context. This context supplies CLIENT FACTS only; process rules live in `~/.claude/skills/ad-router/DEFAULTS.md` and beat this file. Precedence: brief > DEFAULTS.md > this memory > the skill's own text.",
        f"**Source:** `{dst}` (saved {today} with context-saver; re-run the script when it changes, it replaces this file).", ""]
if sec["one_liner"]: body += ["**Product:** " + clean(sec["one_liner"]), ""]
if langs: body += ["**Languages mentioned:** " + ", ".join(langs), ""]
if sec["audience"]: body += ["**Audience:** " + clean(sec["audience"]), ""]
if sec["brand"] or colours: body += ["**Brand:** " + (clean(sec["brand"]) or "") + ("\nColours: " + ", ".join(colours) if colours else ""), ""]
if sec["claims"]: body += ["**Claims / compliance:** " + clean(sec["claims"]), ""]
if sec["pricing"]: body += ["**Pricing:** " + clean(sec["pricing"]), ""]
if sec["glossary"]: body += ["**Glossary / spelling:** " + clean(sec["glossary"]), ""]
if sec["outro"]: body += ["**Outro / CTA:** " + clean(sec["outro"]), ""]
if sec["status"]: body += ["**Status (at save time):** " + clean(sec["status"]), ""]
body += ["**Figma:** " + ("\n".join("- " + f for f in figma) if figma else "none in context.md (ask the client; frames need real screens)"), ""]
if links: body += ["**Other links:** " + ", ".join(links[:12]), ""]
body += ["**How to apply:** read this at the start of any ad for this client; take screens, logo and outro from the Figma links; spell names per the glossary; never claim what the claims section forbids. When the brief says otherwise, follow the brief.", ""]
mpath = os.path.join(mdir, f"{slug}-context.md"); open(mpath, "w", encoding="utf-8").write("\n".join(body))
idx = os.path.join(mdir, "MEMORY.md"); line = f"- [{client} context]({slug}-context.md) — client facts from context.md (brand, claims, pricing, glossary, Figma); brief always wins\n"
old = open(idx, encoding="utf-8").read() if os.path.exists(idx) else ""
old = "\n".join(l for l in old.splitlines() if f"({slug}-context.md)" not in l); open(idx, "w", encoding="utf-8").write((old.rstrip("\n") + "\n" if old.strip() else "") + line)

# 5. summary
print(f"saved  {mpath}")
print(f"client {client}   context copy: {dst}")
print("figma  " + (", ".join(figma) if figma else "MISSING - add the Figma link to context.md"))
missing = [k for k in ("outro", "glossary", "claims", "brand") if not sec[k]]
if missing: print("missing in context.md: " + ", ".join(missing))
if dropped: print(f"dropped {len(dropped)} line(s) that looked like secrets: " + "; ".join(dropped[:3]))
