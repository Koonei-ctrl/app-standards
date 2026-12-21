#!/usr/bin/env python3
"""find_project.py <query...>   e.g.  find_project.py CO#-B#   |  find_project.py PIXAR GRWM CO#-B#
Lists existing ad projects that match all query words, from project.json files (and plain folder names as fallback)
under ~/Videos/Videos production/. Shows name, code, voice, hooks, deliverables, and whether a clean master exists."""
import glob, json, os, sys
ROOT = os.path.expanduser("~/Videos/Videos production")
q = [x.lower() for x in sys.argv[1:]]
hit = lambda s: all(w in s.lower() for w in q)
seen = set()
for pj in sorted(glob.glob(os.path.join(ROOT, "*", "*", "project.json"))):
    d = os.path.dirname(pj); c = json.load(open(pj)); seen.add(d)
    blob = " ".join([d, c.get("name", ""), c.get("code", ""), " ".join(h.get("code", "") + h.get("name", "") for h in c.get("hooks", {}).values())])
    if not hit(blob): continue
    cm = os.path.join(d, c.get("clean_master", "")) if c.get("clean_master") else ""
    print(f"PROJECT {d}\n  name {c.get('name')}  code {c.get('code')}  format {c.get('format')}\n"
          f"  voice {c.get('voice', {}).get('name')} {c.get('voice', {}).get('id')}  master_frame {c.get('master_frame', {}).get('job_id')}\n"
          f"  hooks {', '.join(k + '=' + v.get('code', '') for k, v in c.get('hooks', {}).items()) or '-'}\n"
          f"  clean master {'OK' if cm and os.path.exists(cm) else 'MISSING'}  deliverables {len(c.get('deliverables', []))}")
for d in sorted(glob.glob(os.path.join(ROOT, "*", "*"))):
    if os.path.isdir(d) and d not in seen and hit(os.path.basename(d)) and not os.path.basename(d).startswith("."):
        print(f"FOLDER  {d}  (no project.json: older project, read its build script / ask for voice + clean master)")
