#!/usr/bin/env python3
"""compare_text.py <script_line> <scribe.json> [project_dir]  -> prints OK/DIFF and the word-level differences.
Ignores punctuation, audio-event tags ([sospira]), common spelling variants (un'emoji=un emoji) and the
project's own aliases (project.json glossary.aliases, e.g. a name the transcriber spells differently)."""
import difflib, json, os, re, sys
ALIAS = {"un'emoji": "un emoji", "com'è": "come è", "e'": "è"}
if len(sys.argv) > 3 and os.path.exists(os.path.join(sys.argv[3], "project.json")):
    ALIAS.update({k.lower(): v.lower() for k, v in json.load(open(os.path.join(sys.argv[3], "project.json"))).get("glossary", {}).get("aliases", {}).items()})
def norm(s):
    s = re.sub(r"\[[^]]*\]", " ", s.lower().replace("’", "'"))
    for a, b in ALIAS.items(): s = s.replace(a, b)
    return re.sub(r"[^a-zàèéìòóù' ]", " ", s).split()
ref, d = norm(sys.argv[1]), json.load(open(sys.argv[2]))
got = norm(d["text"])
if ref == got: print("OK"); sys.exit(0)
out = []
for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ref, got).get_opcodes():
    if op == "replace": out.append(f"swapped '{' '.join(ref[i1:i2])}' -> '{' '.join(got[j1:j2])}'")
    elif op == "delete": out.append(f"DROPPED '{' '.join(ref[i1:i2])}'")
    elif op == "insert": out.append(f"added '{' '.join(got[j1:j2])}'" + (" at START" if j1 == 0 else " at END" if j2 == len(got) else ""))
print("DIFF: " + "; ".join(out)); sys.exit(1)
