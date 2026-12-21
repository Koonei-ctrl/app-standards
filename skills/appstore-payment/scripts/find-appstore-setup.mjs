#!/usr/bin/env node
// Survey a project before wiring the App Store landing's payment.
//   node find-appstore-setup.mjs <project-root>
// Read-only. Prints what is there and what is missing, with file paths, so the work starts from
// facts. It is a heuristic: read every file it points at before acting on it.
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative, sep } from "node:path";

const root = process.argv[2] ?? process.cwd();
const SKIP = new Set(["node_modules", ".next", ".git", "dist", "build", ".turbo", "coverage", ".vercel", "out"]);
const rel = (p) => relative(root, p).split(sep).join("/");
const read = (p) => {
  try {
    return readFileSync(p, "utf8");
  } catch {
    return "";
  }
};

function walk(dir, out = [], depth = 0) {
  if (depth > 12) return out;
  let entries = [];
  try {
    entries = readdirSync(dir);
  } catch {
    return out;
  }
  for (const name of entries) {
    if (SKIP.has(name)) continue;
    const p = join(dir, name);
    let st;
    try {
      st = statSync(p);
    } catch {
      continue;
    }
    if (st.isDirectory()) walk(p, out, depth + 1);
    else if (/\.(tsx?|jsx?|mjs|json|css)$/.test(name) || name.startsWith(".env")) out.push(p);
  }
  return out;
}

const files = walk(root);
const code = files.filter((f) => /\.(tsx?|jsx?|mjs)$/.test(f));
const grep = (re, list = code) => list.filter((f) => re.test(read(f)));
const lines = (f, re, max = 8) =>
  read(f)
    .split(/\r?\n/)
    .map((l, i) => [i + 1, l])
    .filter(([, l]) => re.test(l))
    .slice(0, max)
    .map(([n, l]) => `    ${rel(f)}:${n}  ${l.trim().slice(0, 140)}`);

const section = (title) => console.log(`\n## ${title}`);
const item = (ok, text) => console.log(`  ${ok === null ? "·" : ok ? "✓" : "✗"} ${text}`);

console.log(`# App Store landing payment survey: ${root}`);

// ── Apps and packages ──────────────────────────────────────────────────────────────────────
section("Apps and packages");
const pkgs = files.filter((f) => f.endsWith(`${sep}package.json`) || f === join(root, "package.json"));
let webDir = null;
let apiDir = null;
for (const p of pkgs) {
  const j = (() => {
    try {
      return JSON.parse(read(p));
    } catch {
      return null;
    }
  })();
  if (!j) continue;
  const deps = { ...j.dependencies, ...j.devDependencies };
  const dir = p.slice(0, -"package.json".length - 1);
  const tags = [];
  if (deps.next) tags.push(`next ${deps.next}`);
  if (deps["next-intl"]) tags.push(`next-intl ${deps["next-intl"]}`);
  if (deps.hono) tags.push("hono");
  if (deps.express) tags.push("express");
  for (const k of ["@koonei/stripe", "@koonei/plans", "@koonei/tracking", "@koonei/test-mode", "@stripe/stripe-js", "@stripe/react-stripe-js", "stripe"])
    if (deps[k]) tags.push(k);
  if (!tags.length) continue;
  console.log(`  ${rel(dir) || "."}: ${tags.join(", ")}`);
  if (deps.next && !webDir && /appstore|landing|web/.test(rel(dir) + JSON.stringify(j.name ?? "")) ) webDir = dir;
  if (deps.next && !webDir) webDir = dir;
  if ((deps.hono || deps.express) && deps["@koonei/stripe"] && !apiDir) apiDir = dir;
}
const kooneiJson = join(root, "koonei.json");
if (existsSync(kooneiJson)) console.log(`  koonei.json present (a Koonei app: \`npx koonei add stripe\` is the kit's installer)`);

const hasKit = pkgs.some((p) => /"@koonei\/stripe"/.test(read(p)));
item(hasKit, hasKit ? "@koonei/stripe installed: the main path of the skill applies" : "@koonei/stripe NOT installed: read references/without-kit.md before anything else");

// ── The landing ────────────────────────────────────────────────────────────────────────────
section("The App Store landing");
const landingPages = code.filter((f) => /appstore[^/\\]*[/\\](.*[/\\])?page\.(t|j)sx?$/i.test(rel(f)) || /[/\\]app[/\\].*appstore.*[/\\]page\.(t|j)sx?$/i.test(f));
if (!landingPages.length) item(false, "no app/**/appstore*/page.tsx found: ask the user which page is the landing");
for (const f of landingPages) item(null, rel(f));
const landingComponents = code.filter((f) => /components[/\\].*appstore/i.test(f));
if (landingComponents.length) {
  console.log("  Components:");
  for (const f of landingComponents) console.log(`    ${rel(f)}`);
}
const ctaRe = /href=["'{][^"'}]*(checkout|quiz|start|pricing)|<button|<Link[^>]*href|<a [^>]*href/i;
const ctaHits = [...landingComponents, ...landingPages].flatMap((f) => lines(f, ctaRe, 12));
if (ctaHits.length) {
  console.log("  Buttons and links that may be the CTA (convert every buy button, skip nav/legal links):");
  ctaHits.slice(0, 30).forEach((l) => console.log(l));
}

// ── Already there ──────────────────────────────────────────────────────────────────────────
section("Already present (reuse, don't duplicate)");
const already = [
  ["wallet helpers (stripe-wallet)", /export function deviceWallet|export function merchantCountry/],
  ["Payment Request sheet (stripe.paymentRequest)", /\.paymentRequest\(/],
  ["ExpressCheckoutElement", /ExpressCheckoutElement/],
  ["AppstoreCheckoutProvider / BuyButton", /AppstoreCheckoutProvider|function BuyButton/],
  ["InlinePayment copy with wallets.link never", /wallets:\s*\{\s*link:\s*["']never["']/],
  ["the kit's <InlinePayment>", /<InlinePayment[\s>]/],
];
for (const [label, re] of already) {
  const hits = grep(re);
  item(hits.length > 0 ? null : null, `${label}: ${hits.length ? hits.map(rel).join(", ") : "none"}`);
}

// ── Kit wiring ─────────────────────────────────────────────────────────────────────────────
section("Stripe kit wiring");
const provider = grep(/<StripeKitProvider/).filter((f) => !/node_modules/.test(f));
item(provider.length > 0, `StripeKitProvider wrapper: ${provider.map(rel).join(", ") || "none (koonei add stripe creates components/koonei-stripe-provider.tsx)"}`);
const handlers = grep(/\.handle\(c\.req\.raw|stripe\.handle\(/);
// The routes file `koonei add stripe` writes (it has the GUEST_OK list); else whatever calls handle().
const routes = handlers.filter((f) => /GUEST_OK/.test(read(f))).length ? handlers.filter((f) => /GUEST_OK/.test(read(f))) : handlers;
item(routes.length > 0, `API Stripe routes (stripe.handle): ${routes.map(rel).join(", ") || "none"}`);
for (const f of routes) {
  const src = read(f);
  const hasMerchant = /["'`]\/merchant["'`]/.test(src) && /\.get\(\s*["'`]\/merchant/.test(src);
  const guestOk = /GUEST_OK[^\n]*["']\/merchant["']/.test(src);
  item(hasMerchant, `GET /merchant route in ${rel(f)}${hasMerchant ? "" : " (add assets/api/merchant-route.hono.ts)"}`);
  item(guestOk, `"/merchant" in GUEST_OK${guestOk ? "" : " (add it, or signed-out visitors get 401)"}`);
}
const plans = files.filter((f) => /koonei-plans\.(t|j)s$/.test(f));
for (const f of plans) {
  const keys = [...read(f).matchAll(/^\s{2,6}["']?([a-z][\w-]*)["']?\s*:\s*\{\s*(?:\n\s*)?type:\s*["'](subscription|one_time|payment)["']/gim)].map((m) => `${m[1]} (${m[2]})`);
  item(null, `plans: ${rel(f)}${keys.length ? ` → items: ${keys.join(", ")}` : ""}`);
}
const offerItem = grep(/stripe\/offer\?|useOffer\(/).flatMap((f) => lines(f, /item[=:]|useOffer\(/, 3));
if (offerItem.length) {
  console.log("  Items the web app already asks offers for:");
  offerItem.slice(0, 10).forEach((l) => console.log(l));
}

// ── After payment ──────────────────────────────────────────────────────────────────────────
section("After payment (where a paid buyer should land)");
const postPages = code.filter((f) => /[/\\]app[/\\].*(thank-you|thankyou|welcome|success|done)[/\\]page\.(t|j)sx?$/i.test(f));
if (!postPages.length) item(false, "no thank-you / welcome / success page: add assets/web/app/appstore-landing/thank-you");
for (const f of postPages) item(null, rel(f));
const onPaid = grep(/onPaid=|onPaid:|savePaid\(|rememberPurchase\(/).filter((f) => !/node_modules/.test(f));
if (onPaid.length) {
  console.log("  What the existing checkouts do once paid (mirror it):");
  onPaid.slice(0, 6).forEach((f) => lines(f, /onPaid|router\.(push|replace)|savePaid|rememberPurchase/, 4).forEach((l) => console.log(l)));
}
const purchaseCalls = grep(/\bpurchase\(\s*\{|<TrackPurchase/);
item(null, `browser purchase reported in: ${purchaseCalls.map(rel).join(", ") || "nowhere yet"} (fire it once per payment)`);

// ── Email, tracking, i18n ──────────────────────────────────────────────────────────────────
section("Email field, tracking, i18n");
const emailField = grep(/export (function|const) EmailField/);
const emailCheck = grep(/export function useEmailCheck/);
item(emailField.length > 0 && emailCheck.length > 0, `EmailField + useEmailCheck: ${[...emailField, ...emailCheck].map(rel).join(", ") || "missing (run /email-autocomplete first, or use a plain input)"}`);
const tracking = grep(/from ["']@koonei\/tracking\/next["']/);
item(tracking.length > 0, `@koonei/tracking used in the web app: ${tracking.length ? `${tracking.length} files` : "no (drop the track/lead/purchase calls or map them to the project's tracker)"}`);
const nav = files.filter((f) => /i18n[/\\]navigation\.(t|j)sx?$/.test(f));
item(nav.length > 0, `locale-aware navigation: ${nav.map(rel).join(", ") || "none (use next/link and next/navigation)"}`);
const msgDirs = [...new Set(files.filter((f) => /[/\\]messages[/\\].*\.json$/.test(f)).map((f) => rel(f).replace(/\/[^/]+$/, "")))];
item(null, `message folders: ${msgDirs.join(", ") || "none"}`);
for (const d of msgDirs.slice(0, 6)) {
  const names = readdirSync(join(root, d)).filter((n) => n.endsWith(".json") || statSync(join(root, d, n)).isDirectory());
  console.log(`    ${d}: ${names.join(", ")}`);
}
const routing = files.filter((f) => /i18n[/\\](routing|request)\.(t|j)s$/.test(f));
for (const f of routing) lines(f, /locales|defaultLocale|localePrefix|messages/, 6).forEach((l) => console.log(l));

// ── Apple Pay domain, middleware, env ──────────────────────────────────────────────────────
section("Apple Pay domain file, middleware, env");
const assoc = files.filter((f) => /apple-developer-merchantid-domain-association/.test(f));
item(assoc.length > 0, `domain association: ${assoc.map(rel).join(", ") || "none (add assets/web/app/well-known-apple-pay as app/.well-known/apple-developer-merchantid-domain-association/)"}`);
const mw = code.filter((f) => /[/\\](middleware|proxy)\.(t|j)s$/.test(f) && !/[/\\]lib[/\\]/.test(f));
for (const f of mw) lines(f, /matcher|\.well-known/, 4).forEach((l) => console.log(l));
const envs = files.filter((f) => /[/\\]\.env\.example$|[/\\]\.env\.local\.example$/.test(f));
for (const f of envs) {
  const src = read(f);
  for (const k of ["NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY", "NEXT_PUBLIC_API_URL", "API_URL", "STRIPE_SECRET_KEY", "STRIPE_WEBHOOK_SECRET"])
    if (new RegExp(`^${k}=`, "m").test(src)) item(true, `${k} listed in ${rel(f)}`);
}

console.log("\nNext: read every file listed above that you'll touch, then follow SKILL.md from step 2.");
