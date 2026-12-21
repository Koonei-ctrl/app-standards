#!/usr/bin/env python3
"""cost_log.py - cost and time per video (Tonny's proposal, v1.1). Every paid generation and every work step is logged
on this PC; the totals go to Notion only when the video's Status is Approved.

  cost_log.py log <project_dir> --tool Higgsfield --model happy_wan --credits 10 [--resolution 480p] [--seconds 10]
                  [--attempt first|regen] [--code "A1/ CO1-B1-H2"] [--lang it] [--job <id>] [--note "..."]
      One line per paid generation -> <project_dir>/COST_LOG.csv. code, lang and product come from project.json unless
      given (a hook variant, fix or translation passes its own --code/--lang; its lines live in the parent's log).
  cost_log.py time <project_dir> --step voice --minutes 25 [--revision] [--code ...] [--lang ...] [--note "..."]
      Hands-on minutes for one step -> <project_dir>/TIME_LOG.csv. --revision for rework after feedback (own column).
  cost_log.py total <project_dir>        credits per tool, regenerations, EUR and minutes for each code+lang
  cost_log.py sync [--dry-run]           rows with Status = Approved and an empty "AI Cost (all)" get AI Cost (all) in EUR
                                         and AI Credits (all) (all tools added up; a text column gets "HF 54 · EL 300")
                                         written once. Regenerations, Time (min), Revision (min) and Cost synced are
                                         written too only if the database has those columns. Rows with no log (made
                                         before v1.1) are left empty.
  cost_log.py month [YYYY-MM]            monthly check: credits logged per tool (compare with the HeyGen, Higgsfield
                                         and ElevenLabs dashboards; a gap above ~10-15% is untracked use), EUR, videos,
                                         regenerations, minutes, and the fixed monthly costs.
  cost_log.py forecast --videos N [--extra-eur X] [--buffer 0.2]
                                         N planned videos x average EUR per approved video (incl. regenerations)
                                         + extra (e.g. Affiliate usage) + buffer.
  cost_log.py balance --tool Higgsfield --credits 150
                                         prints LOW BALANCE and who tops up when below the configured threshold.

Config ~/.config/video-ads/notion.json (never in this repo):
  {"token": "ntn_...",                                          # or env NOTION_TOKEN; secret owned by Bhaskar
   "databases": [{"id": "<32-char database id>", "product": "<project.json client>"}],
   "eur_per_credit": {"Higgsfield": 0.0, "ElevenLabs": 0.0, "HeyGen": 0.0},  # plan price / included credits
   "fixed_monthly_eur": {"Claude Code": 0.0},                   # subscriptions: a fixed line, not per video
   "low_balance": {"Higgsfield": 300, "HeyGen": 50, "ElevenLabs": 20000}, "topup_owner": "<name>",
   "columns": {...optional renames of the defaults in COLUMNS below...}}
"""
import argparse, csv, glob, json, os, sys, urllib.request, urllib.error
from datetime import date, datetime

ROOT = os.path.expanduser(os.environ.get("VIDEO_ROOT", "~/Videos/Videos production"))
CONFIG = os.path.expanduser(os.environ.get("NOTION_CONFIG", "~/.config/video-ads/notion.json"))
SYNCED = os.path.join(os.path.dirname(CONFIG), "synced.csv")  # what sync wrote: the base for the forecast
API = os.environ.get("NOTION_API", "https://api.notion.com/v1")
LOG, TLOG = "COST_LOG.csv", "TIME_LOG.csv"
FIELDS = ["time", "editor", "product", "code", "lang", "tool", "model", "resolution", "seconds", "credits", "attempt", "job_id", "note"]
TFIELDS = ["time", "editor", "product", "code", "lang", "step", "minutes", "kind", "note"]
# Notion column names. cost and credits are required; the rest are written only if the database has them.
COLUMNS = {"creative": "Creative", "lang": "Lang", "status": "Status", "approved": "Approved",
           "cost": "AI Cost (all)", "credits": "AI Credits (all)", "regens": "Regenerations", "time": "Time (min)",
           "revision": "Revision (min)", "synced": "Cost synced"}
SHORT = {"Higgsfield": "HF", "ElevenLabs": "EL", "HeyGen": "HG"}


def norm(s):
    return " ".join(str(s or "").lower().split())


def project_info(d):
    pj = os.path.join(d, "project.json")
    return json.load(open(pj)) if os.path.exists(pj) else {}


def append(path, fields, row):
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fields)
        if new:
            w.writeheader()
        w.writerow(row)


def ident(a):
    d = os.path.abspath(os.path.expanduser(a.project))
    if not os.path.isdir(d):
        sys.exit(f"no project folder {d}")
    p = project_info(d)
    code, lang = a.code or p.get("code"), a.lang or p.get("lang")
    if not code or not lang:
        sys.exit("code/lang missing: not in project.json, pass --code and --lang")
    return d, {"time": datetime.now().isoformat(timespec="seconds"), "editor": os.environ.get("USER", ""),
               "product": a.product or p.get("client", ""), "code": code, "lang": lang.lower()}


def cmd_log(a):
    d, base = ident(a)
    append(os.path.join(d, LOG), FIELDS, {**base, "tool": a.tool, "model": a.model, "resolution": a.resolution or "",
                                          "seconds": a.seconds or "", "credits": a.credits, "attempt": a.attempt,
                                          "job_id": a.job or "", "note": a.note or ""})
    print(f"logged {a.credits:g} {a.tool} credits to {base['code']} [{base['lang']}]")


def cmd_time(a):
    d, base = ident(a)
    append(os.path.join(d, TLOG), TFIELDS, {**base, "step": a.step, "minutes": a.minutes,
                                            "kind": "revision" if a.revision else "first", "note": a.note or ""})
    print(f"logged {a.minutes:g} min ({a.step}{', revision' if a.revision else ''}) to {base['code']} [{base['lang']}]")


def read_lines(paths):
    for path in paths:
        with open(path, newline="") as f:
            yield from csv.DictReader(f)


def all_logs(name):
    return glob.glob(os.path.join(ROOT, "*", "*", name))


def summarize(lines, rates, tlines=()):
    """lines of one code+lang -> credits per tool, regens, eur (None if a rate is missing), minutes"""
    tools, regens = {}, 0
    for r in lines:
        tools[r["tool"]] = tools.get(r["tool"], 0.0) + float(r["credits"] or 0)
        regens += r["attempt"] == "regen"
    missing = [t for t in tools if t not in rates]
    eur = None if missing else round(sum(c * rates[t] for t, c in tools.items()), 2)
    mins = sum(float(t["minutes"] or 0) for t in tlines if t["kind"] != "revision")
    rev = sum(float(t["minutes"] or 0) for t in tlines if t["kind"] == "revision")
    return {"tools": tools, "regens": regens, "eur": eur, "missing": missing, "min": round(mins), "rev": round(rev)}


def credits_text(tools):
    return " · ".join(f"{SHORT.get(t, t)} {c:g}" for t, c in sorted(tools.items()))


def load_config(need_notion=True):
    cfg = json.load(open(CONFIG)) if os.path.exists(CONFIG) else {}
    cfg["token"] = os.environ.get("NOTION_TOKEN") or cfg.get("token")
    cfg["columns"] = {**COLUMNS, **cfg.get("columns", {})}
    if need_notion and (not cfg["token"] or not cfg.get("databases")):
        sys.exit(f"Notion not set up: put token and databases in {CONFIG} (see the top of this script)")
    return cfg


def group(lines):
    g = {}
    for r in lines:
        g.setdefault((norm(r["code"]), norm(r["lang"])), []).append(r)
    return g


def eur_text(s):
    return f"EUR {s['eur']:.2f}" if s["eur"] is not None else f"EUR ? (no rate for {', '.join(s['missing'])})"


def cmd_total(a):
    rates = load_config(need_notion=False).get("eur_per_credit", {})
    d = os.path.expanduser(a.project)
    cl = list(read_lines([p for p in [os.path.join(d, LOG)] if os.path.exists(p)]))
    tl = list(read_lines([p for p in [os.path.join(d, TLOG)] if os.path.exists(p)]))
    if not cl and not tl:
        sys.exit(f"no {LOG} or {TLOG} in {d}")
    cg, tg = group(cl), group(tl)
    for k in sorted(set(cg) | set(tg)):
        s = summarize(cg.get(k, []), rates, tg.get(k, []))
        first = (cg.get(k) or tg.get(k))[0]
        print(f"{first['code']} [{first['lang']}]  {credits_text(s['tools']) or '-'}  regens {s['regens']}  {eur_text(s)}  "
              f"time {s['min']} min + revisions {s['rev']} min")


def notion(cfg, method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {cfg['token']}", "Notion-Version": "2022-06-28",
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"Notion {method} {path}: {e.code} {e.read().decode()[:300]}")
    except urllib.error.URLError as e:
        raise SystemExit(f"Notion unreachable ({e.reason}): nothing written; run sync again later")


def text_of(prop):
    if not prop:
        return ""
    t = prop["type"]
    if t in ("title", "rich_text"):
        return "".join(x["plain_text"] for x in prop[t])
    if t in ("select", "status"):
        return (prop[t] or {}).get("name", "")
    if t == "multi_select":
        return ",".join(x["name"] for x in prop[t])
    return ""


def approved_rows(cfg, db, schema):
    c = cfg["columns"]
    st = schema[c["status"]]["type"]  # status or select
    done = ({"property": c["synced"], "date": {"is_empty": True}} if c["synced"] in schema
            else {"property": c["cost"], "number": {"is_empty": True}})  # written once: an empty cost means not synced yet
    body = {"filter": {"and": [{"property": c["status"], st: {"equals": c["approved"]}}, done]}, "page_size": 100}
    while True:
        res = notion(cfg, "POST", f"/databases/{db['id']}/query", body)
        yield from res["results"]
        if not res.get("has_more"):
            return
        body["start_cursor"] = res["next_cursor"]


def cmd_sync(a):
    cfg = load_config()
    c, rates = cfg["columns"], cfg.get("eur_per_credit", {})
    written = skipped = 0
    for db in cfg["databases"]:
        schema = notion(cfg, "GET", f"/databases/{db['id']}")["properties"]
        need = [c[k] for k in ("creative", "lang", "status", "cost", "credits") if c[k] not in schema]
        if need:
            sys.exit(f"Notion database {db['id']} has no column {', '.join(need)}: add it or rename it under columns in {CONFIG}")
        extra = [c[k] for k in ("regens", "time", "revision", "synced") if c[k] in schema]
        print(f"writing: {c['cost']}, {c['credits']}" + (", " + ", ".join(extra) if extra else "") + " (other columns not in the database)")
        mine = lambda r: not db.get("product") or norm(r["product"]) == norm(db["product"])
        cg = group(r for r in read_lines(all_logs(LOG)) if mine(r))
        tg = group(r for r in read_lines(all_logs(TLOG)) if mine(r))
        for row in approved_rows(cfg, db, schema):
            props = row["properties"]
            creative, lang = text_of(props.get(c["creative"])), text_of(props.get(c["lang"]))
            k = (norm(creative), norm(lang))
            if k not in cg and k not in tg:
                print(f"skip  {creative} [{lang}]: no log lines (made before v1.1 or logged elsewhere)")
                skipped += 1
                continue
            s = summarize(cg.get(k, []), rates, tg.get(k, []))
            if s["eur"] is None:
                print(f"skip  {creative} [{lang}]: no EUR rate for {', '.join(s['missing'])} in {CONFIG}")
                skipped += 1
                continue
            print(f"{'would write' if a.dry_run else 'write'} {creative} [{lang}]: EUR {s['eur']:.2f}  "
                  f"{credits_text(s['tools'])}  regens {s['regens']}  time {s['min']} + {s['rev']} min")
            if not a.dry_run:
                total = round(sum(s["tools"].values()), 2)
                props = {c["cost"]: {"number": s["eur"]},
                         c["credits"]: ({"number": total} if schema[c["credits"]]["type"] == "number"
                                        else {"rich_text": [{"text": {"content": credits_text(s["tools"])}}]})}
                for k, v in (("regens", {"number": s["regens"]}), ("time", {"number": s["min"]}), ("revision", {"number": s["rev"]}),
                             ("synced", {"date": {"start": date.today().isoformat()}})):
                    if c[k] in schema: props[c[k]] = v
                notion(cfg, "PATCH", f"/pages/{row['id']}", {"properties": props})
                append(SYNCED, ["date", "code", "lang", "eur", "credits", "regens", "min", "rev"],
                       {"date": date.today().isoformat(), "code": creative, "lang": lang, "eur": s["eur"],
                        "credits": credits_text(s["tools"]), "regens": s["regens"], "min": s["min"], "rev": s["rev"]})
            written += 1
    print(f"done: {written} {'to write' if a.dry_run else 'written'}, {skipped} skipped")


def cmd_month(a):
    cfg = load_config(need_notion=False)
    rates, m = cfg.get("eur_per_credit", {}), a.month or date.today().strftime("%Y-%m")
    cl = [r for r in read_lines(all_logs(LOG)) if r["time"].startswith(m)]
    tl = [r for r in read_lines(all_logs(TLOG)) if r["time"].startswith(m)]
    tools = {}
    for r in cl:
        tools[r["tool"]] = tools.get(r["tool"], 0.0) + float(r["credits"] or 0)
    print(f"MONTH {m}  (all projects under {ROOT} on this PC; add the other editors' reports)")
    print("credits logged per tool -> compare with each dashboard's usage for the month; a gap above ~10-15% is untracked use:")
    var = 0.0
    for t, cr in sorted(tools.items()):
        e = cr * rates[t] if t in rates else None
        var += e or 0
        print(f"  {t:12s} {cr:10.1f} credits   {'EUR %.2f' % e if e is not None else 'EUR ? (no rate)'}")
    fixed = cfg.get("fixed_monthly_eur", {})
    for k, v in fixed.items():
        print(f"  {k:12s} fixed      EUR {v:.2f}")
    videos = group(cl)
    print(f"videos with spend {len(videos)}   regenerations {sum(r['attempt'] == 'regen' for r in cl)}   "
          f"time {sum(float(r['minutes'] or 0) for r in tl if r['kind'] != 'revision'):.0f} min + revisions "
          f"{sum(float(r['minutes'] or 0) for r in tl if r['kind'] == 'revision'):.0f} min")
    print(f"total EUR {var + sum(fixed.values()):.2f}  (variable {var:.2f} + fixed {sum(fixed.values()):.2f})")


def cmd_forecast(a):
    rows = list(read_lines([SYNCED])) if os.path.exists(SYNCED) else []
    if rows:
        avg, base = sum(float(r["eur"]) for r in rows) / len(rows), f"{len(rows)} approved videos synced"
    else:
        rates = load_config(need_notion=False).get("eur_per_credit", {})
        sums = [s["eur"] for s in (summarize(v, rates) for v in group(read_lines(all_logs(LOG))).values()) if s["eur"] is not None]
        if not sums:
            sys.exit("nothing to base a forecast on yet: no approved videos synced and no logged videos with EUR rates")
        avg, base = sum(sums) / len(sums), f"{len(sums)} logged videos (none approved+synced yet: rough)"
    sub = a.videos * avg + a.extra_eur
    print(f"average EUR {avg:.2f} per video ({base}, regenerations included)")
    print(f"{a.videos} videos x {avg:.2f} + extra {a.extra_eur:.2f} = {sub:.2f}; + {a.buffer:.0%} buffer = EUR {sub * (1 + a.buffer):.2f}")
    print("re-run if the default resolution changes (720p is about double the credits of 480p)")


def cmd_balance(a):
    cfg = load_config(need_notion=False)
    low = cfg.get("low_balance", {}).get(a.tool)
    if low is None:
        print(f"{a.tool}: {a.credits:g} credits (no low_balance threshold set in {CONFIG})")
    elif a.credits < low:
        print(f"LOW BALANCE {a.tool}: {a.credits:g} < {low:g} credits. Tell the user and {cfg.get('topup_owner', 'the top-up owner')} "
              "before generating; finish only what fits.")
        sys.exit(2)
    else:
        print(f"{a.tool}: {a.credits:g} credits, above the {low:g} threshold")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    ids = argparse.ArgumentParser(add_help=False)
    ids.add_argument("project")
    ids.add_argument("--code")
    ids.add_argument("--lang")
    ids.add_argument("--product")
    ids.add_argument("--note")
    lg = sub.add_parser("log", parents=[ids])
    lg.add_argument("--tool", required=True)
    lg.add_argument("--model", required=True)
    lg.add_argument("--credits", required=True, type=float)
    lg.add_argument("--resolution")
    lg.add_argument("--seconds", type=float)
    lg.add_argument("--attempt", choices=["first", "regen"], default="first")
    lg.add_argument("--job")
    tm = sub.add_parser("time", parents=[ids])
    tm.add_argument("--step", required=True)
    tm.add_argument("--minutes", required=True, type=float)
    tm.add_argument("--revision", action="store_true")
    sub.add_parser("total").add_argument("project")
    sub.add_parser("sync").add_argument("--dry-run", action="store_true")
    sub.add_parser("month").add_argument("month", nargs="?")
    fc = sub.add_parser("forecast")
    fc.add_argument("--videos", required=True, type=int)
    fc.add_argument("--extra-eur", type=float, default=0.0)
    fc.add_argument("--buffer", type=float, default=0.2)
    bl = sub.add_parser("balance")
    bl.add_argument("--tool", required=True)
    bl.add_argument("--credits", required=True, type=float)
    a = ap.parse_args()
    {"log": cmd_log, "time": cmd_time, "total": cmd_total, "sync": cmd_sync, "month": cmd_month,
     "forecast": cmd_forecast, "balance": cmd_balance}[a.cmd](a)


if __name__ == "__main__":
    main()
