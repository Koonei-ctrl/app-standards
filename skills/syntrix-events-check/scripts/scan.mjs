#!/usr/bin/env node
// Inventory of the Syntrix tracking in a repo, for the syntrix-events-check skill.
//
//   node scan.mjs [repoRoot]        → markdown on stdout
//
// It is a MAP, not a verdict: it lists what the code mentions (page rules, track / lead / purchase
// calls, event-name strings, products, routes) with file:line, so the audit knows where to read.
// Commented-out code is ignored (and commented page rules are listed separately). No dependencies.

import fs from "node:fs";
import path from "node:path";

const ROOT = path.resolve(process.argv[2] ?? process.cwd());
const SKIP_DIRS = new Set(["node_modules", ".next", "dist", "build", "out", "coverage", "vendor", ".turbo", ".git", ".vercel", ".output", "storybook-static"]);
const SRC_EXT = new Set([".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"]);
const CATALOG = [
  "page_view", "quiz_step", "add_to_cart", "generate_lead", "view_item", "begin_checkout",
  "start_trial", "purchase_main", "purchase", "subscribe", "view_upsell", "purchase_upsell",
  "view_thank_you", "cart_recovery_opened", "begin_recovery_checkout", "refund",
];
const FUNNEL_WORDS = /quiz|plan|pricing|checkout|pay|upsell|offer|welcome|thank|success|appstore|listicle|sales|landing|discount|billing|start|results|reading|membership|trial|paywall|order|\big\b|^\/$/i;

const rel = (f) => path.relative(ROOT, f).split(path.sep).join("/");
const isTest = (f) => /(^|\/)(__tests__|tests?|e2e|fixtures?)\//.test(rel(f)) || /\.(test|spec)\.[cm]?[jt]sx?$/.test(f);

function walk(dir, out = []) {
  let entries;
  try {
    entries = fs.readdirSync(dir, { withFileTypes: true });
  } catch {
    return out;
  }
  for (const e of entries) {
    if (e.isDirectory()) {
      if (!SKIP_DIRS.has(e.name) && !e.name.startsWith(".")) walk(path.join(dir, e.name), out);
    } else out.push(path.join(dir, e.name));
  }
  return out;
}

/** Blanks comments (keeps every offset and newline), leaves strings intact. */
function stripComments(src) {
  let out = "";
  let i = 0;
  const n = src.length;
  while (i < n) {
    const c = src[i];
    const d = src[i + 1];
    if (c === "/" && d === "/") {
      while (i < n && src[i] !== "\n") (out += " "), i++;
    } else if (c === "/" && d === "*") {
      out += "  ";
      i += 2;
      while (i < n && !(src[i] === "*" && src[i + 1] === "/")) (out += src[i] === "\n" ? "\n" : " "), i++;
      if (i < n) (out += "  "), (i += 2);
    } else if (c === '"' || c === "'" || c === "`") {
      const q = c;
      out += c;
      i++;
      while (i < n && src[i] !== q) {
        if (src[i] === "\\") (out += src[i] + (src[i + 1] ?? "")), (i += 2);
        else if (q !== "`" && src[i] === "\n") break;
        else (out += src[i]), i++;
      }
      if (i < n) (out += src[i]), i++;
    } else (out += c), i++;
  }
  return out;
}

const lineOf = (text, idx) => text.slice(0, idx).split("\n").length;

/** The {…} or […] block that opens at `open` (index of the bracket), in comment-stripped text. */
function blockAt(text, open) {
  const pairs = { "{": "}", "[": "]", "(": ")" };
  const stack = [pairs[text[open]]];
  let i = open + 1;
  while (i < text.length && stack.length) {
    const c = text[i];
    if (c === '"' || c === "'" || c === "`") {
      const q = c;
      i++;
      while (i < text.length && text[i] !== q) i += text[i] === "\\" ? 2 : 1;
    } else if (pairs[c]) stack.push(pairs[c]);
    else if (c === stack[stack.length - 1]) stack.pop();
    i++;
  }
  return { start: open, end: i, body: text.slice(open + 1, i - 1) };
}

/** Top-level `key: <value>` entries of an object body (depth 0 only). */
function topLevelEntries(body, baseOffset) {
  const entries = [];
  let depth = 0;
  let i = 0;
  while (i < body.length) {
    const c = body[i];
    if (c === '"' || c === "'" || c === "`") {
      const q = c;
      const s = i;
      i++;
      while (i < body.length && body[i] !== q) i += body[i] === "\\" ? 2 : 1;
      i++;
      if (depth === 0) {
        const m = /^\s*:\s*/.exec(body.slice(i));
        if (m) {
          const vStart = i + m[0].length;
          entries.push({ key: body.slice(s + 1, i - 1), valueAt: vStart, offset: baseOffset + s });
        }
      }
      continue;
    }
    if ("{[(".includes(c)) depth++;
    else if ("}])".includes(c)) depth--;
    else if (depth === 0 && /[A-Za-z_$]/.test(c) && (i === 0 || /[\s,{]/.test(body[i - 1]))) {
      const m = /^([A-Za-z_$][\w$]*)\s*:\s*/.exec(body.slice(i));
      if (m) {
        entries.push({ key: m[1], valueAt: i + m[0].length, offset: baseOffset + i });
        i += m[1].length;
        continue;
      }
    }
    i++;
  }
  return entries;
}

const read = (f) => {
  try {
    return fs.readFileSync(f, "utf8");
  } catch {
    return null;
  }
};
const readJson = (f) => {
  try {
    return JSON.parse(fs.readFileSync(f, "utf8"));
  } catch {
    return null;
  }
};

// ---------------------------------------------------------------------------------------------
const files = walk(ROOT);
const src = files.filter((f) => SRC_EXT.has(path.extname(f)) && !isTest(f) && !f.endsWith(".d.ts"));
const text = new Map(); // file → { raw, code }
for (const f of src) {
  const raw = read(f);
  if (raw != null && raw.length < 1_500_000) text.set(f, { raw, code: stripComments(raw) });
}
const out = [];
const p = (s = "") => out.push(s);

p(`# Syntrix tracking inventory — ${path.basename(ROOT)}`);
p();
p(`Scanned ${text.size} source files under \`${ROOT.split(path.sep).join("/")}\` (tests, node_modules, builds skipped). Comments ignored.`);
p();
const CHECKLIST_AT = out.length; // section 0 (what the app has → events it needs) is inserted here at the end

// --- 1. Stack ---------------------------------------------------------------------------------
p("## 1. Stack");
p();
const koonei = readJson(path.join(ROOT, "koonei.json"));
const plug = koonei?.plugins ?? {};
if (plug.tracking) p(`- **@koonei/tracking ${plug.tracking.version}** (koonei.json): config \`${plug.tracking.configFile}\`, server \`${plug.tracking.setupFile}\`, web \`${plug.tracking.webComponent}\``);
if (plug.stripe) p(`- @koonei/stripe ${plug.stripe.version}: setup \`${plug.stripe.setupFile}\`, base path \`${plug.stripe.basePath}\``);
if (plug.plans) p(`- @koonei/plans ${plug.plans.version}: \`${plug.plans.configFile}\``);
const pkgs = files.filter((f) => path.basename(f) === "package.json");
const trackingDeps = [];
for (const f of pkgs) {
  const j = readJson(f);
  const deps = { ...(j?.dependencies ?? {}), ...(j?.devDependencies ?? {}) };
  for (const d of Object.keys(deps)) if (/@koonei\/(tracking|stripe|plans)/.test(d)) trackingDeps.push(`${rel(f)} → ${d}@${deps[d]}`);
}
if (trackingDeps.length) p(`- Workspaces using the Koonei kit: ${trackingDeps.map((s) => `\`${s}\``).join(", ")}`);
const handRolled = [...text.keys()].filter((f) => /syntrix/i.test(path.basename(f)) || /\/track\/s2s|stxq\.min\.js|window\.stxq|\bstxq\s*\(/.test(text.get(f).code));
if (handRolled.length) p(`- Files with their own Syntrix code (tracker / S2S / stxq): ${handRolled.map((f) => `\`${rel(f)}\``).join(", ")}`);
const docs = files.filter((f) => /syntrix|tracking/i.test(path.basename(f)) && /\.md$/i.test(f));
p(docs.length ? `- Tracking docs in the repo (read them: they may record deliberate exceptions): ${docs.map((f) => `\`${rel(f)}\``).join(", ")}` : "- No tracking doc in the repo (no `*syntrix*.md` / `*tracking*.md`).");
if (!plug.tracking && !trackingDeps.some((s) => s.includes("tracking")) && !handRolled.length) p("- **No Syntrix integration found.**");
p();

// --- 2. Mounts and server wiring --------------------------------------------------------------
p("## 2. Tracker mounts and server wiring");
p();
const mountRe = /<(Tracking|KooneiTracking|TrackingRoot|SyntrixScript)\b|initTracking\s*\(|stxq\.min\.js/g;
const serverRe = /\btracking\.stripe\b|\bcreateTracking\s*\(|\/track\/s2s|\bsendSyntrixEvent\s*\(/g;
for (const [label, re] of [["Browser tracker", mountRe], ["Server side", serverRe]]) {
  const hits = [];
  for (const [f, { code }] of text) for (const m of code.matchAll(re)) hits.push(`\`${rel(f)}:${lineOf(code, m.index)}\` ${m[0].trim()}`);
  p(`- ${label}: ${hits.length ? hits.join(" · ") : "**none found**"}`);
}
const pluginsLine = [];
for (const [f, { code }] of text) {
  const m = /createKooneiStripe\s*\(/.exec(code);
  if (!m) continue;
  const pl = /plugins\s*:\s*\[([^\]]*)\]/.exec(code.slice(m.index, m.index + 4000));
  pluginsLine.push(`\`${rel(f)}\`: plugins [${pl ? pl[1].trim() : "— none —"}]${pl && /tracking\.stripe/.test(pl[1]) ? "" : " ← **no tracking.stripe: no server purchase / start_trial / renewals**"}`);
}
if (pluginsLine.length) p(`- Stripe kit: ${pluginsLine.join(" · ")}`);
const envVars = new Map();
for (const f of files.filter((f) => /\.env\.(example|sample|template)$/.test(path.basename(f)) || /(^|\/)deploy\/.*\.(sh|ya?ml|cjs)$/.test(rel(f)) || /docker-compose.*\.ya?ml$/.test(path.basename(f)))) {
  const raw = read(f) ?? "";
  for (const m of raw.matchAll(/\b((?:NEXT_PUBLIC_)?SYNTRIX_[A-Z_]+|TRACKING_TEST_EMAILS)\b/g)) {
    if (!envVars.has(rel(f))) envVars.set(rel(f), new Set());
    envVars.get(rel(f)).add(m[1]);
  }
}
for (const [f, vars] of envVars) p(`- Env names in \`${f}\`: ${[...vars].join(", ")}`);
p("- (Values are not read: production settings live on the server. The live check shows what is really on.)");
p();

// --- 3. Products ------------------------------------------------------------------------------
p("## 3. What is sold (decides trial vs membership vs one-time)");
p();
const planFiles = [plug.plans?.configFile, plug.stripe?.setupFile].filter(Boolean).map((f) => path.join(ROOT, f));
for (const f of [...text.keys()]) if (/koonei-plans\.ts$|plans\.config\.ts$/.test(f) && !planFiles.includes(f)) planFiles.push(f);
let anyItem = false;
const itemsInfo = []; // for the checklist (section 0): what each item sells
for (const f of planFiles) {
  const t = text.get(f);
  if (!t) continue;
  for (const key of ["items", "products"]) {
    const m = new RegExp(`\\b${key}\\s*:\\s*\\{`).exec(t.code);
    if (!m) continue;
    const blk = blockAt(t.code, m.index + m[0].length - 1);
    const rows = [];
    for (const e of topLevelEntries(blk.body, blk.start + 1)) {
      const at = blk.start + 1 + e.valueAt;
      if (t.code[at] !== "{") continue;
      const b = blockAt(t.code, at).body;
      const own = topLevelEntries(b, 0);
      const val = (k) => {
        const x = own.find((o) => o.key === k);
        if (!x) return undefined;
        return b.slice(x.valueAt).match(/^("[^"]*"|'[^']*'|[^,\n}]+|\{)/)?.[0]?.replace(/["']/g, "").trim();
      };
      const type = val("type") ?? val("mode") ?? "?";
      const trial = val("trialDays");
      const intro = own.some((o) => o.key === "intro") || own.some((o) => o.key === "initialPriceId");
      const upsells = own.some((o) => o.key === "upsells");
      const sub = /subscription/.test(type);
      const model = !sub
        ? type === "addon" ? "add-on (one-time, with the base)" : "one-time"
        : trial
          ? `**paid trial**: ${trial} days, a small fee today → start_trial, then {order}_1…`.replace("paid trial**", intro ? "paid trial**" : "free trial**").replace(", a small fee today", intro ? ", a small fee today" : ", nothing today")
          : intro ? "membership paid today (intro price first) → purchase {order}, renewals _2…" : "membership paid today → purchase {order}, renewals _2…";
      itemsInfo.push({ key: e.key, sub, trial: Boolean(trial), oneTime: !sub, upsells, where: `${rel(f)}:${lineOf(t.code, e.offset)}` });
      rows.push(`| \`${e.key}\` | ${type} | ${val("interval") ? `${val("intervalCount") ?? 1} ${val("interval")}` : ""} | ${model} | ${upsells ? "yes" : ""} | ${val("listed") === "false" ? "no" : ""} | \`${rel(f)}:${lineOf(t.code, e.offset)}\` |`);
    }
    if (rows.length) {
      anyItem = true;
      p(`\`${rel(f)}\` → \`${key}\`:`);
      p();
      p("| item | type | billing | model | upsells in code | listed | where |");
      p("|---|---|---|---|---|---|---|");
      rows.forEach((r) => p(r));
      p();
    }
  }
}
if (!anyItem) p("No @koonei/plans items or Stripe kit products found: read the pricing / checkout code to see what is sold, with or without a trial.");
p("Upsells and prices can also be set in the admin (DB), so \"no upsells in code\" does not prove there are none: the live check settles it.");
p();

// Order refs: @koonei/tracking uses a payment's `ref` as {order} (orderOf = p.ref ?? p.id), so a
// ref passed to the Stripe kit must be unique per order. A constant ("academy") gives every sale the
// same transaction_id, and Syntrix keeps only the first.
const refRows = [];
for (const [f, { code }] of text) {
  if (!/inlineStart|InlinePayment|PaymentForm|\.checkout\s*\(|checkout\.start|startCheckout|createCheckout/.test(code)) continue;
  for (const m of code.matchAll(/(?<![\w$.])(ref\s*:|refId=\{)\s*([^,}\n]+)/g)) {
    const expr = m[2].trim().replace(/\}$/, "").trim();
    if (/^(\(|function\b|use[A-Z]|el\b|node\b|null\b|undefined\b)/.test(expr) || /=>/.test(expr)) continue; // React refs, callbacks
    // A string literal, or a name the same file sets to one (const ACADEMY_REF = "academy").
    const consts = [...expr.matchAll(/\b([A-Za-z_$][\w$]*)\b/g)].map((x) => x[1]).filter((n) => new RegExp(`\\b(?:const|let|var)\\s+${n.replace(/\$/g, "\\$")}\\s*=\\s*["'\`][^"'\`$]*["'\`]`).test(code));
    const constant = /^["'`][^"'`$]*["'`]$/.test(expr) || /\?\s*["'][^"']*["']/.test(expr) || consts.length > 0;
    refRows.push(`| \`${rel(f)}:${lineOf(code, m.index)}\` | \`${expr.slice(0, 60)}\` | ${constant ? "**a constant: every order gets the same id**" : "per order? check"} |`);
  }
}
if (refRows.length) {
  p("### Order refs passed to the Stripe kit (they become `{order}`)");
  p();
  p("`@koonei/tracking` uses the payment's `ref` as `{order}` (`p.ref ?? p.id`). It must be unique per order; with no ref the payment id is used.");
  p();
  p("| where | ref | note |");
  p("|---|---|---|");
  refRows.forEach((r) => p(r));
  p();
}

// --- 4. Page map ------------------------------------------------------------------------------
p("## 4. Page map (events a page sends on load)");
p();
const configFile = plug.tracking?.configFile ? path.join(ROOT, plug.tracking.configFile) : [...text.keys()].find((f) => /defineTracking\s*\(/.test(text.get(f).code));
const pageRules = [];
let leadEvent = "add_to_cart";
if (configFile && text.get(configFile)) {
  const { raw, code } = text.get(configFile);
  const le = /leadEvent\s*:\s*["']([a-z0-9_]+)["']/.exec(code);
  if (le) leadEvent = le[1];
  // consent only matters when it is "required" (nothing is sent before the visitor agrees).
  const ov = [...code.matchAll(/\b(ids|purchaseMain|subscribeOnRenewal|skipAfterPurchase|serverTwins|refunds|consent|leadEvent|recoveryPath)\s*:\s*(["'][^"']*["'])?/g)]
    .filter((m) => m[1] !== "consent" || /required/.test(m[2] ?? "") && !/not-required/.test(m[2] ?? ""))
    .map((m) => `${m[1]}${m[1] === "consent" ? ' "required": nothing is sent until consent(true), so check the banner calls it' : ""} (line ${lineOf(code, m.index)})`);
  if (ov.length) p(`Config overrides of the fated-cards defaults: ${ov.join(", ")} — check each still gives the ids/events the model expects.`);
  const pm = /\bpages\s*:\s*\{/.exec(code);
  if (pm) {
    const blk = blockAt(code, pm.index + pm[0].length - 1);
    for (const e of topLevelEntries(blk.body, blk.start + 1)) {
      const at = blk.start + 1 + e.valueAt;
      const v = blockAt(code, at).body;
      for (const r of v.matchAll(/event\s*:\s*["']([a-z0-9_]+)["']([^}]*)/g)) {
        const item = /item\s*:\s*["']([^"']+)["']/.exec(r[2])?.[1];
        const ifQuery = /ifQuery\s*:\s*["']([^"']+)["']/.exec(r[2])?.[1];
        pageRules.push({ path: e.key, event: r[1], item, ifQuery, line: lineOf(code, e.offset) });
      }
    }
    p(`Active rules in \`${rel(configFile)}\`:`);
    p();
    if (pageRules.length) {
      p("| path | event | item (priced) | only with ?query | line |");
      p("|---|---|---|---|---|");
      for (const r of pageRules) p(`| \`${r.path}\` | ${r.event} | ${r.item ?? ""} | ${r.ifQuery ?? ""} | ${r.line} |`);
    } else p("_none_");
    p();
    const commented = raw
      .slice(blk.start, blk.end)
      .split("\n")
      .map((l, k) => ({ l, line: lineOf(raw, blk.start) + k }))
      .filter(({ l }) => /^\s*\/\/\s*"\/[^"]*"\s*:/.test(l));
    if (commented.length) {
      p("Commented-out rules (not active):");
      for (const c of commented) p(`- line ${c.line}: \`${c.l.trim().slice(0, 140)}\``);
      p();
    }
  } else p(`No \`pages\` block in \`${rel(configFile)}\`.`);
} else p("No @koonei/tracking config (`defineTracking`) found.");
p(`Lead event (what \`lead()\` sends): **${leadEvent}**`);
p();

// --- 5. Calls in code -------------------------------------------------------------------------
p("## 5. Events sent from code");
p();
const constMap = new Map(); // CONST_KEY → event, e.g. quizStep → quiz_step
for (const [, { code }] of text)
  for (const m of code.matchAll(new RegExp(`\\b([A-Za-z_$][\\w$]*)\\s*:\\s*["'](${CATALOG.join("|")}|[a-z][a-z0-9]*_[a-z0-9_]+)["']`, "g"))) if (!["event", "eventType", "type", "name", "kind", "leadEvent", "item"].includes(m[1])) constMap.set(m[1], m[2]);
const constCache = new Map();
/** `key: "name"` anywhere in the code, for event constants whose value has no underscore (EVENTS.login → "login"). */
const resolveConst = (key) => {
  if (!/^[A-Za-z_][\w]*$/.test(key)) return undefined;
  if (!constCache.has(key)) {
    let hit;
    const re = new RegExp(`\\b${key}\\s*:\\s*["']([a-z][a-z0-9_]*)["']`);
    for (const [, { code }] of text) {
      const m = re.exec(code);
      if (m) {
        hit = m[1];
        break;
      }
    }
    constCache.set(key, hit);
  }
  return constCache.get(key);
};
const byEvent = new Map();
const add =(ev, f, code, idx, kind) => {
  if (!byEvent.has(ev)) byEvent.set(ev, []);
  const k = `${rel(f)}:${lineOf(code, idx)}`;
  if (!byEvent.get(ev).some((x) => x.k === k)) byEvent.get(ev).push({ k, kind });
};
/** Same text with string contents blanked (quotes kept), so calls are never matched inside a string. */
const blankStrings = (code) => code.replace(/(["'`])((?:\\.|(?!\1)[^\\\n])*)\1/g, (_, q, body) => q + " ".repeat(body.length) + q);
const seenLines = new Set();
/** Options of a Koonei track() call worth seeing: item (priced), once, nextPage. Flags the ones the model needs. */
const optionsNote = (ev, args) => {
  const notes = [];
  // `item: X`, or the shorthand `{ item, … }`.
  const item = /\bitem\s*:\s*([^,}\s]+)/.exec(args)?.[1] ?? (/[{,]\s*item\s*(?=[,}])/.test(args) ? "item" : undefined);
  const once = /\bonce\s*:\s*["']?(\w+)/.exec(args)?.[1];
  if (item) notes.push(`item ${item.replace(/["']/g, "")}`);
  if (once) notes.push(`once ${once}`);
  if (/nextPage\s*:\s*true/.test(args)) notes.push("nextPage");
  if (["begin_checkout", "quiz_step"].includes(ev) && !once && !/\bkey\s*:/.test(args)) notes.push("**no once: repeats every time it runs**");
  if (["view_item", "begin_checkout", "view_upsell"].includes(ev) && !item && !/\bvalue\s*:/.test(args))
    // A spread (`...offerValue(o)`) may carry the value: say so instead of calling it unpriced.
    notes.push(/\.\.\.\s*[\w$]/.test(args) ? "price only via a spread: check it sets value" : "**no item/value: sent without a price**");
  return notes.length ? ` [${notes.join(", ")}]` : "";
};
for (const [f, { code }] of text) {
  if (f === configFile) continue;
  const bare = blankStrings(code);
  const mark = (idx) => seenLines.add(`${f}:${lineOf(code, idx)}`);
  // A file that talks to tracking: a bare track(x) there is probably an event; elsewhere it is some other helper.
  const usesTracking = /@koonei\/tracking|useTracking\s*\(|syntrix|stxq|lib\/pixel|tracking/i.test(code.slice(0, 4000));
  for (const m of bare.matchAll(/(\b[\w$]+\.)?\btrack\s*\(\s*/g)) {
    const after = code.slice(m.index + m[0].length, m.index + m[0].length + 200);
    const lit = /^["'`]([a-z0-9_]+)["'`]/.exec(after);
    const side = m[1] === "tracking." ? "server" : m[1] && !/^(stxq|window)\.$/.test(m[1]) ? `${m[1]}track` : "browser";
    if (/^\s*\)/.test(after) || /function\s+track|track\s*\(\s*\w+\s*:/.test(code.slice(m.index - 20, m.index + 40))) continue;
    if (/^(true|false|null|undefined|\d)/.test(after)) continue; // track(copy: boolean)-style helpers, not events
    const args = blockAt(code, code.indexOf("(", m.index)).body;
    if (lit) {
      add(lit[1], f, code, m.index, `track (${side})${optionsNote(lit[1], args)}`);
      mark(m.index + m[0].length); // the name may sit on the next line: don't count it again as a mention
    } else {
      const expr = /^[\w$.]+/.exec(after)?.[0] ?? after.slice(0, 30);
      const obj = expr.split(".").slice(0, -1).join(".");
      const key = expr.split(".").pop();
      // Only an events-map member (EVENTS.quizStep, SYNTRIX_EVENTS.x) names a constant; anything else stays unresolved.
      const eventsMap = /event|track|syntrix/i.test(obj);
      const resolved = eventsMap ? constMap.get(key) ?? resolveConst(key) : undefined;
      const name = resolved ?? (eventsMap || (!obj && usesTracking) ? `?${expr}` : `other: ${m[1] ?? ""}track(${expr})`);
      add(name, f, code, m.index, `track (${side}) via ${expr}${optionsNote(resolved ?? "", args)}`);
    }
    mark(m.index);
  }
  for (const m of bare.matchAll(/\blead\s*\(\s*\{/g)) {
    const blk = blockAt(code, code.indexOf("(", m.index));
    add(leadEvent, f, code, m.index, `lead()${/subscribe\s*:/.test(blk.body) ? " + subscribe" : ""}${/nextPage\s*:\s*true/.test(blk.body) ? " nextPage" : ""}`);
    mark(m.index);
  }
  for (const m of bare.matchAll(/(^|[^\w$.])purchase\s*\(\s*(?!\))/g)) {
    const at = m.index + m[1].length;
    if (/function\s+$/.test(code.slice(Math.max(0, at - 12), at))) continue;
    const args = blockAt(code, code.indexOf("(", at)).body.replace(/\s+/g, " ").trim().slice(0, 60);
    add("purchase relay", f, code, at, `purchase(${args}) — relays the server's sale event`);
    mark(at);
  }
  for (const m of code.matchAll(/<TrackOnLoad\b[\s\S]{0,200}?\bevent=\{?\s*["']([a-z0-9_]+)["']/g)) (add(m[1], f, code, m.index, "<TrackOnLoad>"), mark(m.index));
  for (const m of code.matchAll(/<TrackPurchase\b/g)) (add("purchase relay", f, code, m.index, "<TrackPurchase>"), mark(m.index));
  for (const m of code.matchAll(/\bstxq\s*\(\s*["']track["']\s*,\s*["'`]?([\w$.]+)/g)) (add(constMap.get(m[1].split(".").pop()) ?? m[1], f, code, m.index, "stxq('track')"), mark(m.index));
  for (const m of code.matchAll(/\beventType\s*:\s*["']([a-z0-9_]+)["']/g)) (add(m[1], f, code, m.index, "eventType (S2S body)"), mark(m.index));
}
// Mentions of catalog names not on a line already counted (constant maps, hand-rolled catalogs, switch cases).
for (const [f, { code }] of text) {
  if (f === configFile) continue;
  // Only files that talk to tracking: a "refund" or "purchase" string in UI code is not an event.
  // Tested on the code with strings blanked: a privacy text that names Syntrix doesn't count.
  // track( / trackX( is case-sensitive: a <TrackForm> component is not tracking.
  const bareCode = blankStrings(code);
  if (!/syntrix|stxq|pixel/i.test(bareCode) && !/useTracking|eventType|\btrack[A-Z]?\w*\s*\(/.test(bareCode) && !/@koonei\/tracking/.test(code)) continue;
  for (const m of code.matchAll(new RegExp(`["'\`](${CATALOG.join("|")})["'\`]`, "g"))) {
    const k = `${f}:${lineOf(code, m.index)}`;
    // signIn("purchase", …) and similar provider names are not events.
    if (/\bsignIn\s*\(\s*$|\bprovider\s*[:=]\s*$|\bid\s*:\s*$/.test(code.slice(Math.max(0, m.index - 20), m.index))) continue;
    if (!seenLines.has(k)) add(m[1], f, code, m.index, "mention");
  }
}

// Files that send events but that nothing imports: their events never fire (e.g. an installed
// koonei-upsells.tsx while the real offers page uses useUpsells directly). Next.js route files load by themselves.
const imported = (f) => {
  const base = path.basename(f).replace(/\.(tsx|ts|jsx|js|mjs|cjs)$/, "");
  if (/^(page|layout|route|template|loading|error|not-found|middleware|proxy|index|worker|server|main)$/.test(base)) return true;
  const re = new RegExp(`(from\\s+|import\\s*\\(\\s*|require\\s*\\(\\s*)["'][^"']*\\/${base.replace(/[.$]/g, "\\$&")}(\\.\\w+)?["']`);
  for (const [g, t] of text) if (g !== f && re.test(t.code)) return true;
  return false;
};
const orphanCache = new Map();
for (const [ev, list] of byEvent) {
  if (![...CATALOG, "purchase relay"].includes(ev)) continue;
  for (const x of list) {
    if (x.kind === "mention") continue;
    const file = path.join(ROOT, x.k.slice(0, x.k.lastIndexOf(":")));
    if (!orphanCache.has(file)) orphanCache.set(file, imported(file));
    if (!orphanCache.get(file)) x.kind += " — **file not imported anywhere: never runs?**";
  }
}
const order = [...CATALOG, "purchase relay"];
const keys = [...byEvent.keys()].sort((a, b) => (order.indexOf(a) + 1 || 99) - (order.indexOf(b) + 1 || 99) || a.localeCompare(b));
const core = keys.filter((k) => order.includes(k) || k.startsWith("?"));
const custom = keys.filter((k) => !core.includes(k));
for (const ev of core) {
  const list = byEvent.get(ev);
  const shown = list.slice(0, 14);
  p(`- **${ev}** (${list.length}): ${shown.map((x) => `\`${x.k}\` ${x.kind}`).join(" · ")}${list.length > shown.length ? ` · … +${list.length - shown.length} more` : ""}`);
}
if (!core.length) p("_No catalog event calls found._");
if (custom.length) {
  p();
  p(`Other (custom) events — not part of the sales funnel check, listed so nothing is hidden: ${custom.map((k) => `${k} ×${byEvent.get(k).length} (\`${byEvent.get(k)[0].k}\`)`).join(", ")}`);
}
p();

// Email captures: every place an email is typed or taken, and whether a lead event is sent in that file.
// The biggest misses are email steps that only save the lead to the database.
const leadCallRe = /\blead\s*\(\s*\{|track(LeadCaptured|AddToCart|GenerateLead|Lead)\w*\s*\(|["'](add_to_cart|generate_lead)["']/;
const emailRows = [];
const emailCaps = []; // for the checklist (section 0)
for (const [f, { code }] of text) {
  if (!/\.(tsx|jsx)$/.test(f) || /(^|\/)apps\/[^/]*admin[^/]*\//.test(rel(f))) continue;
  const hits = [...code.matchAll(/type=\{?\s*["']email["']|<EmailField\b|inputMode=\{?\s*["']email["']|autoComplete=\{?\s*["']email["']/g)];
  if (!hits.length) continue;
  // A sign-in form, by its path or by what it does (a sign-in link sent by email), unless it also takes a payment.
  const pays = /inlineStart|InlinePayment|PaymentElement|PaymentForm|confirmPayment|paymentRequest|checkout\s*\(/i.test(code);
  const signIn =
    /login|sign-?in|auth|verify|account|magic-link|forgot|password/i.test(rel(f)) ||
    (!pays && /\bsignIn\s*\(|sign-?in[/-]?link|magic[-_ ]?link|send\w*(Login|SignIn|Magic)\w*Link/i.test(code));
  // The shared email input itself (email-field.tsx): its users are the captures, each listed by its <EmailField>.
  const inputItself = /(^|\/)(email[-_]?(field|input))\.(tsx|jsx)$/i.test(rel(f)) || (/export\s+(function|const)\s+Email(Field|Input)\b/.test(code) && !leadCallRe.test(code));
  const leadHere = leadCallRe.test(code);
  emailCaps.push({ at: `${rel(f)}:${lineOf(code, hits[0].index)}`, funnel: !inputItself && !signIn, leadHere });
  emailRows.push(`| \`${rel(f)}:${lineOf(code, hits[0].index)}\` | ${inputItself ? "the shared email input itself (not a capture)" : signIn ? "sign-in / account form (not a funnel lead)" : leadHere ? "yes" : "**no — trace its submit handler (the parent may send it)**"} |`);
}
if (emailRows.length) {
  p("### Email captures");
  p();
  p("Every email field before payment needs the lead event (fated-cards: `add_to_cart`), either in that file or in the handler it calls. Wallet sheets give the payer's email without a field: check those handlers too.");
  p();
  p("| field | lead event in the same file |");
  p("|---|---|");
  emailRows.sort().forEach((r) => p(r));
  p();
}

// Hand-rolled catalogs (fated-cards: lib/syntrixEvents.ts, services/syntrix.service.ts): components call
// catalog FUNCTIONS, not track() — map each function to the events inside it and to its call sites.
const catalogs = [...text.keys()].filter((f) => /syntrix|tracking|analytics|pixel/i.test(rel(f)) && /\.(ts|js)x?$/.test(f) && !/koonei-tracking/.test(f));
const fnRows = [];
for (const f of catalogs) {
  const { code } = text.get(f);
  for (const m of code.matchAll(/export\s+(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(|export\s+const\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\(/g)) {
    const name = m[1] ?? m[2];
    const open = code.indexOf("{", code.indexOf(")", m.index));
    if (open < 0) continue;
    const blk = blockAt(code, open);
    const [l1, l2] = [lineOf(code, m.index), lineOf(code, blk.end)];
    const evs = [];
    for (const [ev, list] of byEvent)
      // Any event name inside the body counts, mentions included: own catalogs pass names through their own helpers.
      if (list.some((x) => x.k.startsWith(rel(f) + ":") && +x.k.split(":").pop() >= l1 && +x.k.split(":").pop() <= l2)) evs.push(ev);
    if (!evs.length && !/track|send|report|fire|syntrix/i.test(name)) continue;
    // A function is used by calling it; a React component (Capitalised) also by rendering it: <Name …/>.
    const esc = name.replace(/\$/g, "\\$");
    const callRe = new RegExp(/^[A-Z]/.test(name) ? `(^|[^\\w$.])(?:${esc}\\s*\\(|<${esc}\\b)` : `(^|[^\\w$.])${esc}\\s*\\(`, "g");
    const calls = [];
    // Callers in the same workspace (apps/web's trackX is not apps/api's trackX); a shared package is used by all.
    const ws = (x) => rel(x).split("/").slice(0, 2).join("/");
    const shared = rel(f).startsWith("packages/");
    for (const [g, t] of text) {
      if (!shared && ws(g) !== ws(f)) continue;
      for (const c of blankStrings(t.code).matchAll(callRe)) {
        const line = lineOf(t.code, c.index + c[1].length);
        if (g === f && line >= l1 && line <= l2) continue;
        if (g === f && line === l1) continue;
        calls.push(`${rel(g)}:${line}`);
      }
    }
    fnRows.push(`| \`${name}\` \`${rel(f)}:${l1}\` | ${evs.join(", ")} | ${calls.length ? calls.slice(0, 8).map((c) => `\`${c}\``).join(" · ") + (calls.length > 8 ? ` · +${calls.length - 8}` : "") : "**never called**"} |`);
  }
}
if (fnRows.length) {
  p("### Tracking functions and where they are called");
  p();
  p("For apps with their own catalog: each exported tracking function, the events inside it, and its call sites. A function that is never called is an event that never fires.");
  p();
  p("| function | events inside | called from |");
  p("|---|---|---|");
  fnRows.forEach((r) => p(r));
  p();
}

// --- 6. Catalog coverage ----------------------------------------------------------------------
p("## 6. Catalog names: where each one shows up");
p();
p("| event | page rules | code | note |");
p("|---|---|---|---|");
const auto = { page_view: "sent by the tracker itself; must NOT appear in code", purchase_main: "server-built (Koonei: tracking.stripe); browser relays it", purchase: "server-built + relayed; renewals server-only", start_trial: "server-built + relayed (trial items only)", purchase_upsell: "server-built + relayed (upsells only)", subscribe: "server, every paid membership charge (with billing_reason)", refund: "server, off unless `refunds: true`" };
for (const ev of CATALOG) {
  const rules = pageRules.filter((r) => r.event === ev).length;
  const code = (byEvent.get(ev) ?? []).filter((x) => x.kind !== "mention").length;
  const mentions = (byEvent.get(ev) ?? []).filter((x) => x.kind === "mention").length;
  p(`| ${ev} | ${rules || ""} | ${code || ""}${mentions ? ` (+${mentions} mentions)` : ""} | ${auto[ev] ?? (rules || code ? "" : "**not found**")} |`);
}
const relays = (byEvent.get("purchase relay") ?? []).length + pageRules.filter((r) => r.event === "purchase").length;
p(`| _purchase relays_ | ${pageRules.filter((r) => r.event === "purchase").length || ""} | ${(byEvent.get("purchase relay") ?? []).length || ""} | browser copies of the server's sale events${relays ? "" : " — **none found**"} |`);
p();

// --- 7. Routes --------------------------------------------------------------------------------
p("## 7. Pages and the page rules that cover them");
p();
const matchRule = (rule, route) => {
  const a = rule.split("/").filter(Boolean);
  const b = route.split("/").filter(Boolean);
  for (let i = 0; i < a.length; i++) {
    if (a[i] === "*") return true;
    if (i >= b.length) return false;
    if (/^\[.+\]$/.test(a[i]) || a[i] === b[i]) continue;
    return false;
  }
  return a.length === b.length;
};
const pages = files.filter((f) => /(^|\/)app\/(.*\/)?page\.(tsx|jsx|ts|js)$/.test(rel(f)));
const byApp = new Map();
/** The Next.js `app` folder a page belongs to: the nearest ancestor named `app` whose workspace (parent, or parent of `src`) has a package.json. */
/** A member-area page (after sign-in): not part of the sales funnel. */
const memberArea = (route, file) => /\((member|account|paid|auth)\)|\/(member|account|settings)\//.test(file) || /^\/(app|account|settings|lobby|dashboard)(\/|$)/.test(route) && route !== "/app";
const nextRootOf = (f) => {
  for (let d = path.dirname(f); d.length >= ROOT.length; d = path.dirname(d)) {
    if (path.basename(d) !== "app") continue;
    const ws = path.basename(path.dirname(d)) === "src" ? path.dirname(path.dirname(d)) : path.dirname(d);
    if (fs.existsSync(path.join(ws, "package.json"))) return { appDir: d, ws };
    if (d === path.dirname(d)) break;
  }
  return null;
};
for (const f of pages) {
  const root = nextRootOf(f);
  if (!root) continue;
  const after = rel(f).slice(rel(root.appDir).length + 1).replace(/\/?page\.(tsx|jsx|ts|js)$/, "");
  const segs = after.split("/").filter((s) => s && !/^\(.*\)$/.test(s) && !/^\[(locale|lang|lng)\]$/.test(s) && !s.startsWith("@"));
  const route = "/" + segs.join("/");
  const app = rel(root.ws) || ".";
  if (!byApp.has(app)) byApp.set(app, []);
  byApp.get(app).push({ route, file: rel(f) });
}
for (const [app, list] of byApp) {
  if (/admin|dashboard|backoffice/i.test(path.basename(app))) {
    p(`**${app}** — ${list.length} pages, an admin app: not part of the funnel, skipped.`);
    p();
    continue;
  }
  p(`**${app}**`);
  p();
  p("| route | funnel? | page rules that fire | page file |");
  p("|---|---|---|---|");
  for (const { route, file } of list.sort((x, y) => x.route.localeCompare(y.route))) {
    const rules = pageRules.filter((r) => matchRule(r.path, route)).map((r) => `${r.event}${r.item ? `(${r.item})` : ""}${r.ifQuery ? ` ?${r.ifQuery}` : ""}`);
    // A page that only redirects (no JSX) shows nothing: its rules never matter.
    const pc = text.get(path.join(ROOT, file))?.code ?? "";
    const redirectOnly = /\b(redirect|permanentRedirect)\s*\(/.test(pc) && !/(return|=>)\s*\(?\s*<[A-Za-z>]/.test(pc);
    p(`| \`${route}\` | ${redirectOnly ? "redirect only" : memberArea(route, file) ? "member area" : FUNNEL_WORDS.test(route) ? "yes" : ""} | ${rules.join(", ")} | \`${file}\` |`);
  }
  p();
}
// Page rules that match no page in any app: dead (or served by a rewrite / middleware: check).
const allRoutes = [...byApp.entries()].filter(([app]) => !/admin|dashboard|backoffice/i.test(path.basename(app))).flatMap(([, l]) => l.map((x) => x.route));
const dead = pageRules.filter((r) => allRoutes.length && !allRoutes.some((route) => matchRule(r.path, route)));
if (dead.length) {
  p(`**Page rules that match no page:** ${dead.map((r) => `\`${r.path}\` ${r.event} (line ${r.line})`).join(", ")}. They never fire, unless a rewrite or middleware serves that path: check, then delete or fix them.`);
  p();
}
p("Page rules only cover what a page sends on load. Events fired by the components a page renders are in section 5: trace each funnel page's components to them.");

// --- 0. What the app has → the events it needs (inserted at the top) ------------------------------
// The core events every Koonei app is checked for, and whether THIS app needs each one, guessed from
// what the code has (a quiz, email fields, trials, memberships, offers after payment, a thank-you
// page, recovery links). Fated-cards-only features (mini-reading, the membership checkbox,
// generate_lead) are never expected unless the app has them.
{
  const sec = [];
  const q = (s = "") => sec.push(s);
  const notAdmin = (f) => !/(^|\/)apps\/[^/]*admin[^/]*\//.test(rel(f));
  // Funnel pages only: not admin apps, not the member area.
  const funnelPages = [...byApp.entries()].filter(([app]) => !/admin|dashboard|backoffice/i.test(path.basename(app))).flatMap(([, l]) => l).filter((x) => !memberArea(x.route, x.file));
  const routesLike = (re) => [...new Set(funnelPages.map((x) => x.route).filter((r) => re.test(r)))];
  const filesWith = (re, onlyUi = false) =>
    [...text.entries()].filter(([f, t]) => notAdmin(f) && (!onlyUi || /\.(tsx|jsx)$/.test(f)) && re.test(t.code)).map(([f, t]) => `${rel(f)}:${lineOf(t.code, t.code.search(re))}`);
  const list = (arr, n = 3) => (arr.length ? arr.slice(0, n).map((x) => `\`${x}\``).join(", ") + (arr.length > n ? ` +${arr.length - n}` : "") : "");
  const found = (ev) => {
    const calls = (byEvent.get(ev) ?? []).filter((x) => x.kind !== "mention").map((x) => x.k);
    const rules = pageRules.filter((r) => r.event === ev).map((r) => `page rule ${r.path}`);
    return [...rules, ...calls];
  };
  const mentions = (ev) => (byEvent.get(ev) ?? []).filter((x) => x.kind === "mention" && /(^|\/)(apps\/api|server|backend)\//.test(x.k)).map((x) => x.k);
  const cfg = configFile ? text.get(configFile)?.code ?? "" : "";
  const koonieServer = [...text.values()].some((t) => /createKooneiStripe\s*\([\s\S]{0,4000}?plugins\s*:\s*\[[^\]]*tracking\.stripe/.test(t.code));
  const handServer = [...text.entries()].some(([f, t]) => /\bsendSyntrixEvent\s*\(|\/track\/s2s/.test(t.code) && !/node_modules/.test(f));
  const server = koonieServer ? "server: built by `tracking.stripe`" : handServer ? "server: own S2S code" : "**no server tracking found**";
  const relays = [...(byEvent.get("purchase relay") ?? []).map((x) => x.k), ...pageRules.filter((r) => r.event === "purchase").map((r) => `page rule ${r.path}`)];

  // What the app has.
  // Forms outside the funnel: help / contact, account, settings, cancel, member area, order lookup, post-payment intake.
  const offFunnel = /help|contact|support|settings|cancel|account|member|profile|unsubscribe|purchases|delivery|intake|feedback/i;
  const quiz = routesLike(/(^|\/)quiz(\/|$)/);
  const caps = emailCaps.filter((c) => c.funnel && !offFunnel.test(c.at.replace(/:\d+$/, "")));
  const capsNoLead = caps.filter((c) => !c.leadHere);
  const wallet = filesWith(/\bpayerEmail\b/);
  const trials = itemsInfo.filter((i) => i.trial);
  const paidToday = itemsInfo.filter((i) => i.sub && !i.trial);
  const oneTime = itemsInfo.filter((i) => i.oneTime);
  const subs = itemsInfo.filter((i) => i.sub);
  const upsellsInCode = itemsInfo.filter((i) => i.upsells).map((i) => i.key);
  const offerUi = filesWith(/\buseUpsells\s*\(|<(KooneiUpsells|UpsellOffers)\b/, true).filter((x) => !/koonei-upsells\.tsx:/.test(x));
  const offerRoutes = routesLike(/upsell|(^|\/)offers?(\/|$)/);
  const adminOffers = Boolean(plug.plans) || trackingDeps.some((s) => /@koonei\/plans/.test(s));
  const thanks = routesLike(/thank|welcome|success|(^|\/)done(\/|$)|confirmation/);
  const recovery = filesWith(/\?recover=|\brecoveryPath\s*:|cart_recovery_opened|abandon(ed)?[-_ ]?(cart|checkout)/i);
  // A marketing opt-in: a checkbox with newsletter / marketing / consent wording around it, in a funnel
  // form (it may also accept the terms). Not a withdrawal box, not the "add the membership" box, not a member-area setting.
  const optIn = [];
  for (const [f, t] of text) {
    if (!/\.(tsx|jsx)$/.test(f) || !notAdmin(f) || offFunnel.test(rel(f))) continue;
    for (const m of t.code.matchAll(/type=\{?\s*["']checkbox["']/g)) {
      const win = t.code.slice(Math.max(0, m.index - 400), m.index + 400);
      if (/newsletter|marketing|\bconsent\b|promo/i.test(win) && !/withdraw|recess|membership/i.test(win)) {
        optIn.push(`${rel(f)}:${lineOf(t.code, m.index)}`);
        break;
      }
    }
  }
  const leadWithSubscribe = (byEvent.get(leadEvent) ?? []).filter((x) => /\+ subscribe/.test(x.kind)).map((x) => x.k);
  const knowsItems = itemsInfo.length > 0;
  const names = (arr) => arr.map((i) => `\`${i.key}\``).join(", ");

  q("## 0. What this app has, and the events it needs");
  q();
  q("A first guess from the code: confirm each line by reading it. The admin can add a trial or offers after payment without a code change, so the live check has the last word.");
  q();
  q("**What the app has:**");
  q(`- Quiz: ${quiz.length ? `yes (${list(quiz)})` : "no quiz page found"}`);
  q(`- Email asked before payment: ${caps.length ? `${caps.length} field(s) (${list(caps.map((c) => c.at))})` : "no email field found"}${wallet.length ? `; the wallet sheet also gives the payer's email (${list(wallet, 2)})` : ""}`);
  if (knowsItems) {
    q(`- Sells: ${[trials.length && `trial: ${names(trials)}`, paidToday.length && `membership paid today: ${names(paidToday)}`, oneTime.length && `one-time: ${names(oneTime)}`].filter(Boolean).join(" · ")}`);
  } else q("- Sells: **not found in a plans file**: read the pricing / checkout code (hand-rolled apps keep it there)");
  q(`- Offers after payment (upsells): ${upsellsInCode.length ? `in code on ${upsellsInCode.map((k) => `\`${k}\``).join(", ")}` : "none in code"}; offer screen: ${offerUi.length ? list(offerUi) : offerRoutes.length ? list(offerRoutes) : "none found"}${adminOffers ? " (the admin can add offers: Pricing → \"Offers after payment\")" : ""}`);
  q(`- Thank-you / welcome page: ${thanks.length ? list(thanks, 4) : "none found"}`);
  q(`- Recovery emails / links: ${recovery.length ? list(recovery, 2) : "none found"}`);
  q(`- Marketing opt-in checkbox: ${optIn.length ? list(optIn, 2) : "none found"}`);
  q();

  const rows = [];
  const row = (ev, needed, why, foundCell) => rows.push(`| ${ev} | ${needed} | ${why} | ${foundCell} |`);
  const cell = (arr) => (arr.length ? `${arr.length}: ${list(arr, 2)}` : "**not found**");
  const mounts = [...text.entries()].flatMap(([f, t]) => [...t.code.matchAll(mountRe)].map((m) => `${rel(f)}:${lineOf(t.code, m.index)}`));

  row("`page_view`", "yes", "every page (the tracker sends it itself)", mounts.length ? `tracker mounted: ${list(mounts, 2)}` : "**tracker not mounted**");
  row("`quiz_step`", quiz.length ? "yes" : "no", quiz.length ? "the app has a quiz" : "no quiz", quiz.length ? cell(found("quiz_step")) : found("quiz_step").length ? cell(found("quiz_step")) : "—");
  row(`\`${leadEvent}\` (email captured)`, caps.length || wallet.length ? "yes" : "no", caps.length || wallet.length ? `at every email field before payment${wallet.length ? " and the wallet sheet" : ""}` : "no email asked before payment", `${cell(found(leadEvent))}${capsNoLead.length ? ` · fields with no lead in the same file: ${capsNoLead.length} (trace their handler)` : ""}`);
  row("`view_item` (price shown)", "yes", "every page or panel that first shows a price", cell(found("view_item")));
  row("`begin_checkout`", "yes", "every checkout path: checkout page, in-page card form, wallet tap", cell(found("begin_checkout")));
  if (knowsItems) {
    row("`start_trial`", trials.length ? "yes" : "no", trials.length ? `trial items: ${names(trials)}` : "no item has a trial", trials.length ? `${server}; browser copy: ${cell(relays)}` : "—");
    row("`purchase_main` + `purchase` `{order}` (sale paid today)", paidToday.length || oneTime.length || trials.length ? "yes" : "no", paidToday.length || oneTime.length ? `paid today: ${names([...paidToday, ...oneTime])}` : trials.length ? "returning members on a trial offer pay today" : "nothing is paid today", `${server}; browser copy: ${cell(relays)}${/purchaseMain\s*:\s*false/.test(cfg) ? " · **purchaseMain: false in the config**" : ""}`);
    row("`purchase` + `subscribe` `{order}_N` (each recurring charge)", subs.length ? "yes" : "no", subs.length ? `memberships: ${names(subs)}. ${paidToday.length ? "Paid today: `_2`, `_3`…" : ""}${paidToday.length && trials.length ? " · " : ""}${trials.length ? "After a trial: `_1`, `_2`…" : ""}` : "one-time sales only: no renewals", subs.length ? `${server} (Stripe \`invoice.paid\`, no browser copy)${/subscribeOnRenewal\s*:\s*false/.test(cfg) ? " · **subscribeOnRenewal: false in the config**" : ""}` : "—");
  } else {
    row("`start_trial`", "? (read the pricing code)", "only if an item has a trial", cell([...found("start_trial"), ...mentions("start_trial")]));
    row("`purchase_main` + `purchase` `{order}`", "yes", "every sale paid today", `${server}; browser: ${cell(found("purchase_main"))}; server code: ${cell(mentions("purchase"))}`);
    row("`purchase` + `subscribe` `{order}_N`", "? (read the pricing code)", "only if it sells memberships", cell(mentions("subscribe")));
  }
  const upsellNeeded = upsellsInCode.length || offerUi.length || offerRoutes.length;
  row("`view_upsell` + `purchase_upsell`", upsellsInCode.length ? "yes" : upsellNeeded ? "only when offers are on (the screen is ready)" : adminOffers ? "no (unless the admin adds offers)" : "no", upsellsInCode.length ? "offers after payment are set in code" : upsellNeeded ? "an offer screen is wired: offers switched on in the admin show there, so its events must be ready" : "no offers after payment in code and no offer screen", upsellNeeded ? `view_upsell ${cell(found("view_upsell"))}; purchase_upsell: ${server}` : "—");
  row("`view_thank_you`", thanks.length ? "yes" : "no", thanks.length ? `the end page: ${list(thanks, 2)}` : "no thank-you page found", thanks.length ? cell(found("view_thank_you")) : "—");
  row("`cart_recovery_opened` / `begin_recovery_checkout`", recovery.length ? "yes" : "no", recovery.length ? "recovery links exist" : "no recovery emails or links", recovery.length ? `${cell(found("cart_recovery_opened"))} / ${cell(found("begin_recovery_checkout"))}` : "—");
  row("`subscribe` at an email opt-in", optIn.length ? "yes" : "no", optIn.length ? "a marketing opt-in checkbox exists" : "no marketing opt-in checkbox", optIn.length || leadWithSubscribe.length || found("subscribe").length ? cell([...leadWithSubscribe, ...found("subscribe")]) : "—");
  if (found("generate_lead").length) row("`generate_lead`", "no", `old name: the standard lead event is \`${leadEvent}\``, `**found** ${cell(found("generate_lead"))}: use one name`);

  q("**The events, and whether this app needs them:**");
  q();
  q("| Event | Needed here? | Why | Found in code |");
  q("|---|---|---|---|");
  rows.forEach((r) => q(r));
  q();
  q("\"Found\" means a call or rule exists, not that it is right: check the moment, the item / value and every path (sections 4 and 5). \"no\" rows are not gaps: say why in the report.");
  q();
  out.splice(CHECKLIST_AT, 0, ...sec);
}

process.stdout.write(out.join("\n") + "\n");
