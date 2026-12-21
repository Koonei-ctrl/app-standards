#!/usr/bin/env node
// Survey a project for the email-autocomplete skill: what it's built with, and every input
// that takes an email address (with a first verdict: convert / review / done).
//
//   node find-email-inputs.mjs [projectRoot] [--json]
//
// Heuristic, not a parser: it reads JSX/HTML opening tags and looks for email signals in
// their attributes (type="email", name="email", register("email"), placeholder="you@…").
// Read each hit before acting on it, and grep for anything it can't see — inputs built from
// config arrays, custom components with unusual prop names.

import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { extname, join, relative, sep } from "node:path";

const args = process.argv.slice(2);
const asJson = args.includes("--json");
const root = args.find((a) => !a.startsWith("--")) ?? process.cwd();

const SKIP_DIRS = new Set(["node_modules", ".git", ".next", "dist", "build", "out", "coverage", ".turbo", ".vercel", ".output", ".svelte-kit", ".nuxt", "storybook-static", ".cache", "vendor", ".expo", "android", "ios"]);
const CODE_EXTS = new Set([".tsx", ".jsx", ".ts", ".js", ".mjs", ".cjs", ".vue", ".svelte", ".html", ".astro", ".mdx"]);
const SKIP_FILE = /\.(min|d)\.[cm]?[jt]s$|\.(test|spec|stories)\.[cm]?[jt]sx?$/;

function walk(dir, out = []) {
  let names;
  try {
    names = readdirSync(dir);
  } catch {
    return out;
  }
  for (const name of names) {
    if (SKIP_DIRS.has(name)) continue;
    const p = join(dir, name);
    let s;
    try {
      s = statSync(p);
    } catch {
      continue;
    }
    if (s.isDirectory()) walk(p, out);
    else out.push({ path: p, size: s.size });
  }
  return out;
}

const rel = (p) => relative(root, p).split(sep).join("/");
const read = (p) => {
  try {
    return readFileSync(p, "utf8");
  } catch {
    return "";
  }
};
const lineAt = (text, index) => text.slice(0, index).split("\n").length;

const all = walk(root);
const codeFiles = all.filter((f) => CODE_EXTS.has(extname(f.path)) && f.size < 1_000_000 && !SKIP_FILE.test(f.path));

// ── Project ──────────────────────────────────────────────────────────────────────────────

const pkgFiles = all.filter((f) => f.path.endsWith(`${sep}package.json`) || f.path === join(root, "package.json"));
const packages = pkgFiles.map((f) => {
  let pkg = {};
  try {
    pkg = JSON.parse(read(f.path));
  } catch {}
  const deps = { ...(pkg.dependencies ?? {}), ...(pkg.devDependencies ?? {}), ...(pkg.peerDependencies ?? {}) };
  return { dir: rel(join(f.path, "..")) || ".", name: pkg.name ?? null, deps: Object.keys(deps), scripts: Object.keys(pkg.scripts ?? {}) };
});
const hasDep = (name) => packages.filter((p) => p.deps.includes(name)).map((p) => p.dir);
const rootPkg = packages.find((p) => p.dir === ".");
let rootPkgJson = {};
try {
  rootPkgJson = JSON.parse(read(join(root, "package.json")));
} catch {}

const LIBS = {
  framework: ["next", "vite", "react-scripts", "@remix-run/react", "react-router", "astro", "gatsby", "expo", "react-native"],
  styling: ["tailwindcss", "styled-components", "@emotion/react", "@mui/material", "@chakra-ui/react", "@mantine/core"],
  i18n: ["next-intl", "react-i18next", "i18next", "@lingui/react", "react-intl", "next-i18next"],
  forms: ["react-hook-form", "formik", "@tanstack/react-form", "zod", "yup", "valibot", "@conform-to/react"],
  server: ["hono", "express", "fastify", "koa", "@nestjs/core", "elysia", "h3"],
};
const libs = Object.fromEntries(Object.entries(LIBS).map(([k, names]) => [k, Object.fromEntries(names.map((n) => [n, hasDep(n)]).filter(([, dirs]) => dirs.length))]));

const monorepo = Boolean(rootPkgJson.workspaces) || existsSync(join(root, "pnpm-workspace.yaml")) || existsSync(join(root, "turbo.json")) || existsSync(join(root, "nx.json"));
const sharedPackages = packages.filter((p) => p.dir.startsWith("packages/") && /shared|common|core|utils|lib/i.test(`${p.dir} ${p.name ?? ""}`)).map((p) => `${p.dir} (${p.name ?? "no name"})`);
const shadcn = all.filter((f) => f.path.endsWith(`${sep}components.json`)).map((f) => rel(f.path));
const uiInputs = all.filter((f) => /[\\/]components[\\/]ui[\\/](input|text-?field|text-?input)\.(t|j)sx$/i.test(f.path)).map((f) => rel(f.path));
const routeHandlers = all.filter((f) => /[\\/]app[\\/](.*[\\/])?api[\\/].*route\.(t|j)s$/.test(f.path)).map((f) => rel(f.path));
const pagesApi = all.filter((f) => /[\\/]pages[\\/]api[\\/]/.test(f.path)).map((f) => rel(f.path));
const messageDirs = [...new Set(all.filter((f) => /[\\/](messages|locales|i18n|translations|lang)[\\/].*\.json$/.test(f.path)).map((f) => rel(join(f.path, ".."))))];
const globalCss = all
  .filter((f) => /\.(css|scss)$/.test(f.path) && /(globals?|index|app|main|styles?|tailwind)\.s?css$/.test(f.path))
  .map((f) => {
    const t = read(f.path);
    const tw = /@import\s+["']tailwindcss["']|@tailwind\s+(base|components|utilities)/.test(t) ? " [tailwind]" : "";
    return rel(f.path) + tw;
  });

const existing = [];
const emailSchemas = [];
for (const f of codeFiles) {
  const text = read(f.path);
  for (const name of ["completeEmailDomains", "suggestEmail", "useEmailCheck", "EmailField", "checkEmailDomain", "domain-check"]) {
    if (new RegExp(`\\b${name}\\b`).test(text)) existing.push(`${rel(f.path)}: ${name}`);
  }
  const schemaRe = /z\.string\(\)(?:\.[\w]+\([^()]*\))*\.email\(|z\.email\(|yup\.string\(\)(?:\.[\w]+\([^()]*\))*\.email\(|\bisEmail\(|isValidEmail\(/g;
  let m;
  while ((m = schemaRe.exec(text))) emailSchemas.push(`${rel(f.path)}:${lineAt(text, m.index)}  ${text.slice(m.index, m.index + 60).split("\n")[0]}`);
}

// ── Email inputs ─────────────────────────────────────────────────────────────────────────

const NON_INPUT_COMPONENTS = new Set(["Link", "Trans", "Button", "Label", "FormLabel", "FormMessage", "FormDescription", "FormItem", "Image", "Text", "Heading", "Typography", "Tooltip", "Badge", "Avatar", "Fragment"]);
const S = String.raw;
const strAttr = (name, inner) => new RegExp(S`\b${name}\s*=\s*(?:\{\s*)?["'\`]${inner}["'\`]`, "i");
const SIGNALS = {
  strong: {
    'type="email"': strAttr("type", "email"),
    'autoComplete="email"': strAttr("auto[cC]omplete", S`(?:[\w-]+\s+)*email`),
    'inputMode="email"': strAttr("inputMode", "email"),
    'register("…email…")': /register\(\s*["'`][^"'`]*e-?mail[^"'`]*["'`]/i,
    'name="…email…"': strAttr("name", S`[^"'\`]*e-?mail[^"'\`]*`),
  },
  medium: {
    'id="…email…"': strAttr("id", S`[^"'\`]*e-?mail[^"'\`]*`),
    "placeholder mentions email/@": /\bplaceholder\s*=\s*(?:(?:\{\s*)?["'`][^"'`]*(?:@|e-?mail)[^"'`]*["'`]|\{[^}]*e-?mail[^}]*\})/i,
    "aria-label mentions email": /\baria-label\s*=\s*(?:(?:\{\s*)?["'`][^"'`]*e-?mail[^"'`]*["'`]|\{[^}]*e-?mail[^}]*\})/i,
    "value bound to *email*": /\b(?:value|defaultValue)\s*=\s*\{\s*[\w.?]*e-?mail[\w.?]*\s*\}/i,
    "label mentions email": /\blabel\s*=\s*(?:(?:\{\s*)?["'`][^"'`]*e-?mail[^"'`]*["'`]|\{[^}]*e-?mail[^}]*\})/i,
  },
};
const NOT_TEXT_TYPE = /\btype\s*=\s*(?:\{\s*)?["'`](checkbox|radio|hidden|submit|button|password|file|image|reset|range|color|date|number|tel)["'`]/i;
const SKIP_HINTS = [
  [/\breadOnly\b(?!\s*=\s*\{\s*false\s*\})|\breadonly\b/, "read-only"],
  [/\bdisabled\b(?!\s*=)|\bdisabled\s*=\s*\{\s*true\s*\}/, "always disabled"],
  [/\btype\s*=\s*(?:\{\s*)?["'`]search["'`]/i, "search box"],
  [/\b(?:name|placeholder|aria-label|id)\s*=\s*(?:\{\s*)?["'`][^"'`]*(?:search|filter|query|find)[^"'`]*["'`]/i, "search/filter field"],
  [/\bplaceholder\s*=\s*(?:\{\s*)?["'`][^"'`]*(?:,|;|separat|comma|one per line|emails|addresses)[^"'`]*["'`]/i, "takes several addresses"],
  [/\bmultiple\b/, "takes several addresses"],
];

/** Every opening tag `<Name …>` in a file, attributes included (braces and strings respected). */
function* openingTags(text) {
  const re = /<([A-Za-z][\w.:-]*)(?=[\s/>])/g;
  let m;
  while ((m = re.exec(text))) {
    const start = m.index;
    let i = re.lastIndex;
    let depth = 0;
    let quote = null;
    const limit = Math.min(text.length, i + 4000);
    for (; i < limit; i++) {
      const c = text[i];
      if (quote) {
        if (c === "\\") i++;
        else if (c === quote) quote = null;
        continue;
      }
      if (c === '"' || c === "'" || c === "`") quote = c;
      else if (c === "{") depth++;
      else if (c === "}") depth = Math.max(0, depth - 1);
      else if (c === ">" && depth === 0) break;
      else if (c === "<" && depth === 0) break; // not a tag after all
    }
    if (i >= limit || text[i] !== ">") continue;
    yield { name: m[1], attrs: text.slice(re.lastIndex, i), index: start };
  }
}

const NO_JSX = new Set([".ts", ".mts", ".cts", ".js", ".mjs", ".cjs"]);
const inputs = [];
for (const f of codeFiles) {
  const text = read(f.path);
  if (!/e-?mail|@/i.test(text)) continue;
  const lines = text.split("\n");
  const definesEmailField = /\b(?:function|const|let)\s+EmailField\b/.test(text);

  // Forms built from config (`{ name: "email", type: "email" }`) have no tag to find.
  const configRe = /\btype\s*:\s*["'`]email["'`]/g;
  let cm;
  while ((cm = configRe.exec(text))) {
    const line = lineAt(text, cm.index);
    if (/^\s*(\*|\/\/|\/\*)/.test(lines[line - 1] ?? "")) continue;
    inputs.push({ file: rel(f.path), line, tag: "(config)", signals: ['type: "email"'], verdict: "review", reasons: ["field defined in a config object: find the component that renders it"] });
  }

  // Plain .ts/.js can hold no JSX (a plain .js React file can — scan it if it imports React).
  if (NO_JSX.has(extname(f.path)) && !(extname(f.path) === ".js" && /from\s+["']react["']/.test(text))) continue;

  for (const tag of openingTags(text)) {
    const line = lineAt(text, tag.index);
    // A tag named in a comment ("Pair it with <EmailField>") is not one.
    const lineText = lines[line - 1] ?? "";
    if (/^\s*(\*|\/\/|\/\*)/.test(lineText) || /\{\s*\/\*[^]*$/.test(lineText.slice(0, lineText.indexOf("<" + tag.name)))) continue;
    const lower = tag.name.toLowerCase();
    const isHtml = tag.name[0] === lower[0];
    if (isHtml && lower !== "input" && lower !== "textarea") continue;
    if (!isHtml && NON_INPUT_COMPONENTS.has(tag.name.split(".").pop())) continue;
    // Look only at the tag's own attributes, not at JSX nested inside a render prop.
    const own = tag.attrs.replace(/=>\s*(?:\([\s\S]*\)|<[\s\S]*>)/g, "=>…");
    if (NOT_TEXT_TYPE.test(own)) continue;
    const strong = Object.entries(SIGNALS.strong).filter(([, re]) => re.test(own)).map(([k]) => k);
    const medium = Object.entries(SIGNALS.medium).filter(([, re]) => re.test(own)).map(([k]) => k);
    if (tag.name === "EmailField") {
      inputs.push({ file: rel(f.path), line, tag: tag.name, signals: [], verdict: "done", reasons: ["already an EmailField"] });
      continue;
    }
    if (definesEmailField && (strong.length || medium.length)) {
      inputs.push({ file: rel(f.path), line, tag: tag.name, signals: [...strong, ...medium], verdict: "done", reasons: ["the input inside EmailField itself"] });
      continue;
    }
    if (strong.length === 0 && medium.length < 1) continue;
    // A lone weak signal on a generic component is noise more often than not.
    if (strong.length === 0 && medium.length === 1 && medium[0] === "label mentions email" && !isHtml) continue;
    const reasons = [...new Set(SKIP_HINTS.filter(([re]) => re.test(own)).map(([, why]) => why))];
    if (lower === "textarea") reasons.push("textarea (probably a list of addresses)");
    const wrapper = /^(Controller|FormField|Field|FastField)$/.test(tag.name);
    if (wrapper) reasons.push("form-library wrapper: convert the input it renders");
    const verdict = reasons.some((r) => !r.startsWith("form-library")) ? "review (likely skip)" : strong.length ? "convert" : "review";
    inputs.push({ file: rel(f.path), line, tag: tag.name, signals: [...strong, ...medium], verdict, reasons });
  }
}

// ── Conventions, per package ─────────────────────────────────────────────────────────────
// Where things live and how they're written, so new files can follow suit.

const NEXT_SPECIAL = /^(page|layout|loading|error|not-found|template|default|route|middleware|global-error|head|opengraph-image|icon|sitemap|robots)$/;
/** JSON with comments and trailing commas (tsconfig, biome) → JSON. Respects strings: "@/*" isn't a comment. */
function stripJsonc(text) {
  let out = "";
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (ch === '"') {
      let j = i + 1;
      while (j < text.length && text[j] !== '"') j += text[j] === "\\" ? 2 : 1;
      out += text.slice(i, j + 1);
      i = j;
    } else if (ch === "/" && text[i + 1] === "/") {
      while (i < text.length && text[i] !== "\n") i++;
      out += "\n";
    } else if (ch === "/" && text[i + 1] === "*") {
      const end = text.indexOf("*/", i + 2);
      if (end < 0) break;
      i = end + 1;
    } else out += ch;
  }
  return out.replace(/,(\s*[}\]])/g, "$1");
}
const top = (counts, n = 4) =>
  Object.entries(counts)
    .sort((a, b) => b[1] - a[1])
    .slice(0, n)
    .map(([k, v]) => `${k} (${v})`);
const bump = (o, k) => (o[k] = (o[k] ?? 0) + 1);

function namingStyle(base) {
  if (/^[A-Z][A-Za-z0-9]*$/.test(base)) return "PascalCase";
  if (/^[a-z0-9]+(-[a-z0-9]+)+$/.test(base)) return "kebab-case";
  if (/^[a-z]+[a-z0-9]*[A-Z][A-Za-z0-9]*$/.test(base)) return "camelCase";
  if (/^[a-z0-9]+(_[a-z0-9]+)+$/.test(base)) return "snake_case";
  return "one-word";
}

const packageDirs = packages.map((p) => p.dir).sort((a, b) => b.length - a.length);
const ownerOf = (relPath) => packageDirs.find((d) => d === "." || relPath === d || relPath.startsWith(`${d}/`)) ?? ".";

const conventionsByPkg = {};
for (const dir of packageDirs) {
  if (monorepo && dir === "." && packageDirs.length > 1) continue;
  conventionsByPkg[dir] = {
    componentDirs: {}, hookDirs: {}, libDirs: {}, componentNaming: {}, hookNaming: {}, folderPerComponent: 0,
    defaultExports: 0, namedExports: 0, semicolons: 0, noSemicolons: 0, doubleQuotes: 0, singleQuotes: 0,
    indent: {}, cssModules: 0, styled: 0, barrels: [], tests: { colocated: 0, testsDir: 0, suffix: {} }, stories: 0,
    useClient: 0, routeFiles: {}, dataLayer: new Set(), envModules: [], aliases: [], formatters: [], featureDirs: new Set(),
  };
}

for (const f of codeFiles) {
  const r = rel(f.path);
  const pkgDir = ownerOf(r);
  const c = conventionsByPkg[pkgDir];
  if (!c) continue;
  const inPkg = pkgDir === "." ? r : r.slice(pkgDir.length + 1);
  const parts = inPkg.split("/");
  const file = parts[parts.length - 1];
  const ext = extname(file);
  const base = file.slice(0, -ext.length).replace(/\.(test|spec|stories|module)$/, "");
  const parent = parts.slice(0, -1).slice(0, 3).join("/") || ".";
  const text = read(f.path);

  if (/\.(test|spec)\.[cm]?[jt]sx?$/.test(file)) {
    parts.includes("__tests__") ? c.tests.testsDir++ : c.tests.colocated++;
    bump(c.tests.suffix, file.includes(".spec.") ? ".spec" : ".test");
    continue;
  }
  if (/\.stories\./.test(file)) {
    c.stories++;
    continue;
  }
  const fd = parts.findIndex((p) => /^(features|modules|domains|entities|widgets)$/.test(p));
  if (fd >= 0) c.featureDirs.add(parts.slice(0, fd + 1).join("/"));

  if (/^use[A-Z-]/.test(base)) {
    bump(c.hookDirs, parent);
    bump(c.hookNaming, base.includes("-") ? "use-kebab" : "useCamel");
  } else if ((ext === ".tsx" || ext === ".jsx") && !NEXT_SPECIAL.test(base) && !(parts.includes("app") && base === "index")) {
    bump(c.componentDirs, parent);
    if (base !== "index") bump(c.componentNaming, namingStyle(base));
    const folder = parts[parts.length - 2];
    if (base === "index" || base === folder) c.folderPerComponent++;
    if (/export\s+default\s/.test(text)) c.defaultExports++;
    else if (/export\s+(const|function|class)\s/.test(text)) c.namedExports++;
  } else if ((ext === ".ts" || ext === ".js") && /(^|\/)(lib|utils|helpers|services|shared|common)(\/|$)/.test(parts.slice(0, -1).join("/"))) {
    bump(c.libDirs, parent);
  }

  if (/^index\.[cm]?[jt]sx?$/.test(file)) {
    const lines = text.split("\n").map((l) => l.trim()).filter((l) => l && !l.startsWith("//") && !l.startsWith("/*") && !l.startsWith("*"));
    if (lines.length > 0 && lines.every((l) => /^export\s.*from\s/.test(l))) c.barrels.push(parts.slice(0, -1).join("/") || ".");
  }
  if (/^\s*["']use client["']/.test(text)) c.useClient++;
  for (const m of text.matchAll(/^import\s[^\n]*?from\s+(["'])[^"']+\1(;?)\s*$/gm)) {
    m[1] === '"' ? c.doubleQuotes++ : c.singleQuotes++;
    m[2] ? c.semicolons++ : c.noSemicolons++;
  }
  const ind = text.match(/\n( +|\t+)[^\s*]/); // not JSDoc " * " lines
  if (ind) bump(c.indent, ind[1].startsWith("\t") ? "tabs" : `${Math.min(ind[1].length, 8)} spaces`);
  if (/from\s+["']styled-components["']|from\s+["']@emotion\/styled["']/.test(text)) c.styled++;
  if (/\.module\.s?css["']/.test(text)) c.cssModules++;
  if (/(^|\/)(routes?|routers?|controllers?|api)\//.test(inPkg) && /\.[cm]?[jt]s$/.test(file) && !/^index\./.test(file)) {
    const suffix = file.match(/\.(routes?|router|controller|handler|resolver)\.[cm]?[jt]s$/)?.[1];
    if (base === "route" && parts.includes("app")) bump(c.routeFiles, `app/**/route${ext} (Next route handlers)`);
    else if (parts.includes("pages") && parts.includes("api")) bump(c.routeFiles, `pages/api/<name>${ext}`);
    else bump(c.routeFiles, suffix ? `*.${suffix}${ext}` : `${parts.slice(0, -1).slice(-1)[0]}/<name>${ext}`);
  }
  if (/@trpc\//.test(text)) c.dataLayer.add("tRPC");
  if (/from\s+["']@tanstack\/react-query["']/.test(text)) c.dataLayer.add("TanStack Query");
  if (/from\s+["']swr["']/.test(text)) c.dataLayer.add("SWR");
  if (/from\s+["']axios["']/.test(text)) c.dataLayer.add("axios");
  if (/from\s+["']ky["']/.test(text)) c.dataLayer.add("ky");
  if (/from\s+["']@apollo\/client["']|graphql-request|urql/.test(text)) c.dataLayer.add("GraphQL");
  if (/(^|\/)(lib|utils|services)\/(api|client|fetcher|http|api-client)\.[jt]sx?$/.test(inPkg)) c.dataLayer.add(`API helper: ${inPkg}`);
  if (/(^|\/)env\.[cm]?[jt]s$/.test(inPkg) && /createEnv|z\.object|zod/.test(text)) c.envModules.push(inPkg);
}

for (const dir of Object.keys(conventionsByPkg)) {
  const c = conventionsByPkg[dir];
  const abs = dir === "." ? root : join(root, dir);
  try {
    const ts = JSON.parse(stripJsonc(read(join(abs, "tsconfig.json"))) || "{}");
    c.aliases = Object.entries(ts.compilerOptions?.paths ?? {}).map(([k, v]) => `${k} → ${[].concat(v)[0]}`);
  } catch {}
  for (const where of [abs, root]) {
    for (const name of [".prettierrc", ".prettierrc.json", ".prettierrc.js", ".prettierrc.cjs", ".prettierrc.mjs", "prettier.config.js", "prettier.config.mjs", "biome.json", "biome.jsonc", ".editorconfig", "eslint.config.js", "eslint.config.mjs", ".eslintrc.json", ".eslintrc.js", ".eslintrc.cjs"]) {
      const p = join(where, name);
      if (!existsSync(p)) continue;
      let detail = "";
      if (/prettierrc(\.json)?$|biome\.jsonc?$/.test(name)) {
        try {
          const j = JSON.parse(stripJsonc(read(p)));
          const o = j.formatter ? { ...j.formatter, ...(j.javascript?.formatter ?? {}) } : j;
          detail = ` {${Object.entries(o).filter(([, v]) => typeof v !== "object").map(([k, v]) => `${k}: ${v}`).join(", ")}}`;
        } catch {}
      }
      const label = `${rel(p)}${detail}`;
      if (!c.formatters.includes(label)) c.formatters.push(label);
    }
  }
  const pj = (() => {
    try {
      return JSON.parse(read(join(abs, "package.json")));
    } catch {
      return {};
    }
  })();
  if (pj.prettier && typeof pj.prettier === "object") c.formatters.push(`package.json prettier {${Object.entries(pj.prettier).map(([k, v]) => `${k}: ${v}`).join(", ")}}`);
  if (!c.formatters.some((x) => /prettier|biome/i.test(x))) {
    const deps = { ...(rootPkgJson.devDependencies ?? {}), ...(rootPkgJson.dependencies ?? {}), ...(pj.devDependencies ?? {}), ...(pj.dependencies ?? {}) };
    if (deps.prettier) c.formatters.push("prettier installed, no config (defaults)");
    if (deps["@biomejs/biome"]) c.formatters.push("biome installed, no config (defaults)");
  }
}

const conventions = Object.fromEntries(
  Object.entries(conventionsByPkg).map(([dir, c]) => [
    dir,
    {
      componentDirs: top(c.componentDirs),
      componentNaming: top(c.componentNaming, 3),
      folderPerComponent: c.folderPerComponent,
      exports: `${c.namedExports} named, ${c.defaultExports} default`,
      hookDirs: top(c.hookDirs, 3),
      hookNaming: top(c.hookNaming, 2),
      libDirs: top(c.libDirs, 3),
      featureDirs: [...c.featureDirs],
      barrels: c.barrels.slice(0, 6),
      style: `${c.doubleQuotes >= c.singleQuotes ? "double" : "single"} quotes, ${c.semicolons >= c.noSemicolons ? "semicolons" : "no semicolons"}, indent ${top(c.indent, 1)[0] ?? "?"}`,
      css: [c.cssModules ? `CSS modules (${c.cssModules} files)` : null, c.styled ? `styled-components/emotion (${c.styled})` : null].filter(Boolean),
      useClient: c.useClient,
      routeFiles: top(c.routeFiles, 3),
      dataLayer: [...c.dataLayer],
      envModules: c.envModules,
      aliases: c.aliases,
      tests: c.tests.colocated + c.tests.testsDir ? `${c.tests.colocated} colocated, ${c.tests.testsDir} in __tests__, suffix ${top(c.tests.suffix, 1)[0]}` : "none",
      stories: c.stories,
      formatters: c.formatters,
    },
  ]),
);

// ── Report ───────────────────────────────────────────────────────────────────────────────

const report = {
  root,
  project: {
    monorepo,
    packages: packages.map((p) => `${p.dir}${p.name ? ` (${p.name})` : ""}`),
    sharedPackages,
    libs,
    shadcn: shadcn.length ? shadcn : null,
    uiInputComponents: uiInputs,
    nextRouteHandlers: routeHandlers,
    nextPagesApi: pagesApi,
    messageDirs,
    globalCss,
    scripts: rootPkg?.scripts ?? [],
  },
  conventions,
  existingImplementation: existing,
  emailSchemas,
  inputs,
};

if (asJson) {
  console.log(JSON.stringify(report, null, 2));
} else {
  const p = report.project;
  const list = (xs) => (xs && xs.length ? xs.join(", ") : "—");
  const libLine = (k) => list(Object.entries(p.libs[k]).map(([n, dirs]) => `${n} [${dirs.join(", ")}]`));
  console.log(`# Project: ${root}`);
  console.log(`monorepo: ${p.monorepo}   packages: ${list(p.packages)}`);
  console.log(`shared packages: ${list(p.sharedPackages)}`);
  for (const k of Object.keys(LIBS)) console.log(`${k}: ${libLine(k)}`);
  console.log(`shadcn: ${list(p.shadcn)}   ui input components: ${list(p.uiInputComponents)}`);
  console.log(`next route handlers: ${p.nextRouteHandlers.length}${p.nextRouteHandlers.length ? ` (e.g. ${p.nextRouteHandlers.slice(0, 3).join(", ")})` : ""}   pages/api: ${p.nextPagesApi.length}`);
  console.log(`message dirs: ${list(p.messageDirs)}`);
  console.log(`global css: ${list(p.globalCss)}`);
  console.log(`root scripts: ${list(p.scripts)}`);
  for (const [dir, c] of Object.entries(report.conventions)) {
    console.log(`\n# Conventions: ${dir === "." ? "(root)" : dir}`);
    console.log(`components: ${list(c.componentDirs)}   naming: ${list(c.componentNaming)}   folder-per-component: ${c.folderPerComponent}   exports: ${c.exports}`);
    console.log(`hooks: ${list(c.hookDirs)} ${c.hookNaming.length ? `[${c.hookNaming.join(", ")}]` : ""}   lib/utils: ${list(c.libDirs)}${c.featureDirs.length ? `   feature folders: ${c.featureDirs.join(", ")}` : ""}`);
    console.log(`code style: ${c.style}   "use client" files: ${c.useClient}${c.css.length ? `   css: ${c.css.join(", ")}` : ""}`);
    console.log(`aliases: ${list(c.aliases)}   barrels: ${list(c.barrels)}`);
    if (c.routeFiles.length || c.dataLayer.length || c.envModules.length) console.log(`server routes: ${list(c.routeFiles)}   data layer: ${list(c.dataLayer)}   env module: ${list(c.envModules)}`);
    console.log(`tests: ${c.tests}   stories: ${c.stories}   formatter/lint: ${list(c.formatters)}`);
  }
  console.log(`\n# Already present (reuse, don't duplicate)\n${existing.length ? existing.map((e) => `- ${e}`).join("\n") : "- nothing"}`);
  console.log(`\n# Email validation in schemas/code\n${emailSchemas.length ? emailSchemas.map((e) => `- ${e}`).join("\n") : "- none found"}`);
  const order = { convert: 0, review: 1, "review (likely skip)": 2, done: 3 };
  const sorted = [...inputs].sort((a, b) => order[a.verdict] - order[b.verdict] || a.file.localeCompare(b.file) || a.line - b.line);
  console.log(`\n# Email inputs: ${inputs.length} (${["convert", "review", "review (likely skip)", "done"].map((v) => `${inputs.filter((i) => i.verdict === v).length} ${v}`).join(", ")})`);
  for (const i of sorted) {
    console.log(`- [${i.verdict}] ${i.file}:${i.line}  <${i.tag}>  ${i.signals.join(", ")}${i.reasons.length ? `  — ${i.reasons.join("; ")}` : ""}`);
  }
}
