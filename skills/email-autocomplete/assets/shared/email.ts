import { IANA_TLDS } from "./email-tlds";

// What counts as an email address, shared by every form that asks for one and
// every API schema that accepts one, so the two can never disagree. Framework-free
// and dependency-free: import it from the browser and from the server alike.
//
// Why it's stricter than "has an @ and a dot": `name@gmail.comr`,
// `name@btinternet.vom` or `name@libero.comit` pass a loose check but can never
// receive mail (receipts, sign-in links). So the domain has to be well-formed AND
// end in a top-level domain that actually exists — see email-tlds.ts.
//
// What's in here:
//   - isValidEmail() / normalizeEmail() / emailDomain(): the format check.
//   - completeEmailDomains(): the provider autocomplete (`name@` → name@gmail.com…).
//   - suggestEmail(): "Did you mean name@gmail.com?" for near-misses that are
//     syntactically fine but almost certainly a typo (`gimail.com`).
// And one layer that lives elsewhere: the server's domain check
// (GET …/email/domain-check), does the domain have a mail server at all. It needs
// DNS, so it can't run here.

export const EMAIL_MAX = 254;
const LOCAL_PART_MAX = 64;
const DOMAIN_MAX = 253;

// RFC 5322 dot-atom, minus quoted local parts: real people don't type them, and
// mail tools downstream often choke on them anyway. ASCII only, for the same
// reason — an accented address is far likelier a typo than a working mailbox.
const LOCAL_PART =
  /^[a-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[a-z0-9!#$%&'*+/=?^_`{|}~-]+)*$/;
const DOMAIN_LABEL = /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/;

/** Trimmed and lowercased — how an address should be stored and compared. */
export function normalizeEmail(raw: string): string {
  return raw.trim().toLowerCase();
}

/** The part after the @, normalized; null when there's no single @. */
export function emailDomain(raw: string): string | null {
  const email = normalizeEmail(raw);
  const at = email.indexOf("@");
  if (at < 0 || at !== email.lastIndexOf("@")) return null;
  return email.slice(at + 1);
}

/** A domain someone could have a mailbox at: well-formed labels, and a TLD that
 *  exists. Says nothing about whether it has a mail server — that's the API's
 *  domain check. */
export function isValidEmailDomain(domain: string): boolean {
  const d = domain.toLowerCase();
  if (d.length === 0 || d.length > DOMAIN_MAX) return false;
  const labels = d.split(".");
  if (labels.length < 2) return false;
  if (!labels.every((label) => DOMAIN_LABEL.test(label))) return false;
  return IANA_TLDS.has(labels[labels.length - 1]!);
}

export function isValidEmail(raw: string): boolean {
  const email = normalizeEmail(raw);
  if (email.length > EMAIL_MAX) return false;
  const at = email.indexOf("@");
  if (at < 1 || at !== email.lastIndexOf("@")) return false;
  const local = email.slice(0, at);
  if (local.length > LOCAL_PART_MAX || !LOCAL_PART.test(local)) return false;
  return isValidEmailDomain(email.slice(at + 1));
}

// --- The API's mail-server check, typed here so web and API agree ------------

/** `ok`: the domain accepts mail (or is a provider we know does). `no_mail`: DNS
 *  says definitively that it can't — no such domain, or no mail server and no
 *  address to fall back to. `unknown`: couldn't tell (timeout, resolver error),
 *  which every caller must treat as `ok`. */
export type EmailDomainStatus = "ok" | "no_mail" | "unknown";

export interface EmailDomainCheckResponse {
  status: EmailDomainStatus;
}

// --- Typo suggestions ---------------------------------------------------------

// Mail providers our buyers actually use, most common first within each market —
// the order breaks ties between equally close suggestions. Only real mail
// domains belong here: anything listed is both accepted silently and offered as
// a correction, so a wrong entry would steer people to an address that bounces.
const KNOWN_DOMAINS: readonly string[] = [
  // Global
  "gmail.com",
  "hotmail.com",
  "yahoo.com",
  "outlook.com",
  "icloud.com",
  "live.com",
  "aol.com",
  "msn.com",
  "me.com",
  "mac.com",
  "googlemail.com",
  "ymail.com",
  "rocketmail.com",
  "protonmail.com",
  "proton.me",
  "gmx.com",
  "gmx.net",
  "mail.com",
  "email.com",
  "zoho.com",
  "yandex.com",
  "fastmail.com",
  "comcast.net",
  "verizon.net",
  "att.net",
  "sbcglobal.net",
  // Italy
  "libero.it",
  "virgilio.it",
  "alice.it",
  "hotmail.it",
  "yahoo.it",
  "live.it",
  "outlook.it",
  "tiscali.it",
  "tin.it",
  "tim.it",
  "email.it",
  "fastwebnet.it",
  "inwind.it",
  "iol.it",
  "katamail.com",
  // France
  "orange.fr",
  "wanadoo.fr",
  "free.fr",
  "sfr.fr",
  "laposte.net",
  "hotmail.fr",
  "yahoo.fr",
  "live.fr",
  "outlook.fr",
  "neuf.fr",
  "bbox.fr",
  "aliceadsl.fr",
  "club-internet.fr",
  "gmx.fr",
  // UK / Ireland
  "btinternet.com",
  "hotmail.co.uk",
  "yahoo.co.uk",
  "live.co.uk",
  "outlook.co.uk",
  "sky.com",
  "virginmedia.com",
  "talktalk.net",
  "ntlworld.com",
  "blueyonder.co.uk",
  "aol.co.uk",
  "tiscali.co.uk",
  "eircom.net",
  // Australia / New Zealand
  "bigpond.com",
  "bigpond.net.au",
  "optusnet.com.au",
  "yahoo.com.au",
  "outlook.com.au",
  "xtra.co.nz",
  // Canada
  "hotmail.ca",
  "yahoo.ca",
  "live.ca",
  "shaw.ca",
  "rogers.com",
  "sympatico.ca",
  "bell.net",
  "telus.net",
  "videotron.ca",
  // Germany
  "web.de",
  "gmx.de",
  "t-online.de",
  "hotmail.de",
  "yahoo.de",
  "outlook.de",
  "live.de",
  "freenet.de",
  "arcor.de",
  "posteo.de",
  "mailbox.org",
  // Spain
  "hotmail.es",
  "yahoo.es",
  "outlook.es",
  "live.com.mx",
  "telefonica.net",
  "terra.es",
  // Poland
  "wp.pl",
  "o2.pl",
  "onet.pl",
  "interia.pl",
  "op.pl",
  "gazeta.pl",
  "vp.pl",
  "poczta.onet.pl",
  "onet.eu",
  "interia.eu",
  // Switzerland
  "bluewin.ch",
  "gmx.ch",
  "hispeed.ch",
  "sunrise.ch",
  "hotmail.ch",
  "outlook.ch",
  // Netherlands
  "ziggo.nl",
  "kpnmail.nl",
  "hotmail.nl",
  "live.nl",
  "outlook.nl",
  "planet.nl",
  "home.nl",
  "xs4all.nl",
  "telfort.nl",
  // Portugal
  "sapo.pt",
  "hotmail.pt",
  "outlook.pt",
  "live.com.pt",
  "netcabo.pt",
  "clix.pt",
  // Brazil
  "hotmail.com.br",
  "outlook.com.br",
  "yahoo.com.br",
  "bol.com.br",
  "uol.com.br",
  "terra.com.br",
  "ig.com.br",
  "globo.com",
];

const KNOWN_DOMAIN_SET: ReadonlySet<string> = new Set(KNOWN_DOMAINS);

/** A domain in the list above — the API skips its DNS lookup for these. */
export function isKnownEmailDomain(domain: string): boolean {
  return KNOWN_DOMAIN_SET.has(domain.toLowerCase());
}

// --- Domain autocomplete --------------------------------------------------------

// What a buyer in each market most likely uses, most common first — the order
// the autocomplete offers them in right after "@". Keyed by app locale, as the
// app spells it (`gb`, `en-ie`, `pt-br`) — popularFor() also resolves standard
// tags (`en-GB`, `de_CH`, `pt-BR`, `fr`). A market not listed here gets `en`'s.
// Every entry must also be in KNOWN_DOMAINS.
const POPULAR_BY_LOCALE: Readonly<Record<string, readonly string[]>> = {
  en: [
    "gmail.com",
    "yahoo.com",
    "hotmail.com",
    "outlook.com",
    "icloud.com",
    "aol.com",
    "live.com",
    "msn.com",
  ],
  gb: [
    "gmail.com",
    "hotmail.co.uk",
    "outlook.com",
    "yahoo.co.uk",
    "icloud.com",
    "btinternet.com",
    "live.co.uk",
    "hotmail.com",
    "sky.com",
  ],
  "en-ie": [
    "gmail.com",
    "hotmail.com",
    "outlook.com",
    "yahoo.com",
    "icloud.com",
    "eircom.net",
    "hotmail.co.uk",
    "live.com",
  ],
  au: [
    "gmail.com",
    "hotmail.com",
    "outlook.com",
    "bigpond.com",
    "yahoo.com.au",
    "icloud.com",
    "optusnet.com.au",
    "outlook.com.au",
  ],
  nz: [
    "gmail.com",
    "xtra.co.nz",
    "hotmail.com",
    "outlook.com",
    "yahoo.com",
    "icloud.com",
    "live.com",
  ],
  ca: [
    "gmail.com",
    "hotmail.com",
    "outlook.com",
    "yahoo.ca",
    "hotmail.ca",
    "icloud.com",
    "live.ca",
    "shaw.ca",
    "rogers.com",
  ],
  it: [
    "gmail.com",
    "libero.it",
    "hotmail.it",
    "yahoo.it",
    "virgilio.it",
    "outlook.it",
    "icloud.com",
    "alice.it",
    "live.it",
    "tiscali.it",
  ],
  fr: [
    "gmail.com",
    "hotmail.fr",
    "orange.fr",
    "yahoo.fr",
    "outlook.fr",
    "free.fr",
    "sfr.fr",
    "laposte.net",
    "wanadoo.fr",
    "icloud.com",
  ],
  de: [
    "gmail.com",
    "web.de",
    "gmx.de",
    "t-online.de",
    "outlook.de",
    "hotmail.de",
    "yahoo.de",
    "icloud.com",
    "googlemail.com",
  ],
  es: [
    "gmail.com",
    "hotmail.com",
    "hotmail.es",
    "outlook.es",
    "yahoo.es",
    "icloud.com",
    "outlook.com",
    "live.com",
  ],
  pl: [
    "gmail.com",
    "wp.pl",
    "o2.pl",
    "onet.pl",
    "interia.pl",
    "op.pl",
    "outlook.com",
    "icloud.com",
  ],
  "de-ch": [
    "gmail.com",
    "bluewin.ch",
    "gmx.ch",
    "hotmail.com",
    "outlook.com",
    "icloud.com",
    "hispeed.ch",
    "sunrise.ch",
    "yahoo.com",
  ],
  "fr-ch": [
    "gmail.com",
    "bluewin.ch",
    "hotmail.com",
    "outlook.com",
    "gmx.ch",
    "icloud.com",
    "hotmail.ch",
    "sunrise.ch",
    "yahoo.fr",
  ],
  nl: [
    "gmail.com",
    "hotmail.com",
    "outlook.com",
    "live.nl",
    "ziggo.nl",
    "kpnmail.nl",
    "hotmail.nl",
    "icloud.com",
    "planet.nl",
    "xs4all.nl",
  ],
  pt: [
    "gmail.com",
    "hotmail.com",
    "sapo.pt",
    "outlook.com",
    "outlook.pt",
    "live.com.pt",
    "icloud.com",
    "yahoo.com",
    "netcabo.pt",
  ],
  "pt-br": [
    "gmail.com",
    "hotmail.com",
    "outlook.com",
    "yahoo.com.br",
    "icloud.com",
    "bol.com.br",
    "uol.com.br",
    "live.com",
    "terra.com.br",
  ],
};

// Standard region codes that name an English-speaking market keyed above under
// its own name (`en-GB` → `gb`, `en-AU` → `au`).
const REGION_KEYS: Readonly<Record<string, string>> = {
  gb: "gb",
  uk: "gb",
  ie: "en-ie",
  au: "au",
  nz: "nz",
  ca: "ca",
};

/** The market's favourite providers, for an app locale or a BCP 47 tag. */
function popularFor(locale: string | undefined): readonly string[] {
  const tag = (locale ?? "").trim().toLowerCase().replace(/_/g, "-");
  const exact = POPULAR_BY_LOCALE[tag];
  if (exact) return exact;
  const [language = "", region = ""] = tag.split("-");
  // fr-CA is a French speaker in Canada: go by language, except for English,
  // whose markets differ more by region than the language does.
  const regional = language === "en" ? REGION_KEYS[region] : undefined;
  return (regional && POPULAR_BY_LOCALE[regional]) || POPULAR_BY_LOCALE[language] || POPULAR_BY_LOCALE.en || [];
}

const AUTOCOMPLETE_LIMIT = 5;

// How many offers one provider may take while the name is still being typed,
// so `name@ho` shows hotmail AND yahoo rather than five hotmails. Lifted once
// there's a dot — `name@hotmail.` is choosing between hotmail's endings.
const AUTOCOMPLETE_PER_PROVIDER = 2;

// matchRank's first near-miss rank: below it, a match is a direct one.
const FUZZY_RANK = 2;

/**
 * Finished addresses to offer while the domain is being typed: `name@` gives the
 * market's most used providers, and what follows narrows them. Matched, best
 * first:
 *   1. the domain starts with what's typed   `ho`      → hotmail.it
 *   2. what's typed appears inside it        `hoo`     → yahoo.it
 *   3. it starts with what's typed, give or  `hotmial` → hotmail.it
 *      take a slip (from 3 letters on) — only when nothing matches 1 or 2
 * Ties go to the market's favourites, then the global list's order. Empty when
 * there's nothing to offer — no "@" yet, or the domain typed is a complete known
 * one.
 */
export function completeEmailDomains(raw: string, locale?: string): string[] {
  const value = raw.trim();
  const at = value.indexOf("@");
  if (at < 1 || at !== value.lastIndexOf("@")) return [];
  const local = value.slice(0, at);
  if (/\s/.test(local)) return [];
  const partial = value.slice(at + 1).toLowerCase();
  if (KNOWN_DOMAIN_SET.has(partial)) return [];

  // The market's favourites first, then everything else known, so `name@g`
  // still reaches gmx.de for a German buyer after gmail.com.
  const popular = popularFor(locale);
  const pool = [...new Set([...popular, ...KNOWN_DOMAINS])];

  const matches = pool
    .map((domain, order) => ({
      domain,
      order,
      rank: matchRank(partial, domain),
    }))
    .filter(
      (m): m is { domain: string; order: number; rank: number } =>
        m.rank !== null,
    );
  // The near-miss tier is for typos only. When what's typed already matches
  // something outright, the near-misses are just other real providers one letter
  // away — `gmail` would drag in ymail.com, mail.com and email.com.
  const hasDirect = matches.some((m) => m.rank < FUZZY_RANK);
  const ranked = matches
    .filter((m) => !hasDirect || m.rank < FUZZY_RANK)
    .sort((a, b) => a.rank - b.rank || a.order - b.order)
    .map((m) => m.domain);

  // Spread the offers across providers, then top up from what the cap held
  // back if that leaves the list short.
  const picked: string[] = [];
  const held: string[] = [];
  const perProvider = new Map<string, number>();
  const capped = !partial.includes(".");
  for (const domain of ranked) {
    const provider = domain.slice(0, domain.indexOf("."));
    const count = perProvider.get(provider) ?? 0;
    if (capped && count >= AUTOCOMPLETE_PER_PROVIDER) {
      held.push(domain);
      continue;
    }
    perProvider.set(provider, count + 1);
    picked.push(domain);
  }
  return [...picked, ...held]
    .slice(0, AUTOCOMPLETE_LIMIT)
    .map((domain) => `${local}@${domain}`);
}

// Lower is better; null is no match. See completeEmailDomains for the tiers.
function matchRank(partial: string, domain: string): number | null {
  if (domain.startsWith(partial)) return 0;
  // Two letters before matching mid-word: a single `o` is in half the list.
  if (partial.length >= 2 && domain.includes(partial)) {
    return 1;
  }
  if (partial.length >= 3) {
    // Compare against the domain's opening at about the typed length — one
    // shorter or longer covers a dropped or doubled letter.
    const limit = partial.length >= 6 ? 2 : 1;
    let best = Infinity;
    for (const len of [
      partial.length - 1,
      partial.length,
      partial.length + 1,
    ]) {
      best = Math.min(best, editDistance(partial, domain.slice(0, len)));
    }
    if (best <= limit) return FUZZY_RANK + best;
  }
  return null;
}

// Providers that run a domain per country (hotmail.it, yahoo.co.jp, gmx.at…). An
// address at one of these under a real TLD we haven't listed is plausibly real,
// so it isn't "corrected" to a listed sibling. Every other provider above uses
// only the domains listed, so `gmail.co` or `libero.com` is a typo.
const REGIONAL_PROVIDERS: ReadonlySet<string> = new Set([
  "hotmail",
  "outlook",
  "live",
  "yahoo",
  "gmx",
  "aol",
  "orange",
  "mail",
  "email",
  "yandex",
  "terra",
  "wanadoo",
  "o2",
  "bell",
]);

// Real TLDs that are far more often a slip on `.com` / `.net` than a deliberate
// choice when they follow a big provider's name: `gmail.co`, `hotmail.cm`,
// `yahoo.om`, `btinternet.ne`.
const TYPO_SUFFIXES: ReadonlySet<string> = new Set(["co", "cm", "om", "ne"]);

// For a domain we don't recognize whose TLD doesn't exist: the endings our
// markets use, to guess which one was meant (`mycompany.vom` → `.com`).
const COMMON_TLDS: readonly string[] = [
  "com",
  "net",
  "org",
  "it",
  "fr",
  "de",
  "es",
  "pl",
  "uk",
  "au",
  "nz",
  "ca",
  "ie",
  "eu",
  "info",
];

// Group the known domains by their first label: "libero" → ["libero.it"].
const DOMAINS_BY_NAME: ReadonlyMap<string, readonly string[]> = (() => {
  const map = new Map<string, string[]>();
  for (const domain of KNOWN_DOMAINS) {
    const name = domain.slice(0, domain.indexOf("."));
    map.set(name, [...(map.get(name) ?? []), domain]);
  }
  return map;
})();

/**
 * A corrected address when the given one looks like a typo, else null.
 *
 * Only ever a suggestion — the form shows "Did you mean …?" and the buyer
 * decides. Deliberately conservative: a wrong suggestion that gets accepted turns
 * a working address into a broken one, which is worse than saying nothing.
 *
 *   name@gimail.com        → name@gmail.com      (close to a known provider)
 *   name@gmail.comr        → name@gmail.com
 *   name@libero.comit      → name@libero.it      (right provider, wrong ending)
 *   name@btinternet.vom    → name@btinternet.com
 *   name@gmail,com         → name@gmail.com      (punctuation slip)
 *   name@mycompany.vom     → name@mycompany.com  (unknown domain, TLD that doesn't exist)
 *   name@hotmail.be        → null                (regional provider, real TLD)
 */
export function suggestEmail(raw: string): string | null {
  const email = normalizeEmail(raw);
  const at = email.lastIndexOf("@");
  if (at < 1) return null;

  const local = email.slice(0, at).replace(/\s+/g, "");
  const domain = cleanDomain(email.slice(at + 1));
  if (local.length === 0 || domain.length === 0) return null;

  const fixed = `${local}@${suggestDomain(domain) ?? domain}`;
  return fixed !== email && isValidEmail(fixed) ? fixed : null;
}

// The punctuation slips that make an address unparseable but leave no doubt
// about what was meant: `gmail,com`, `gmail..com`, `gmail.com.`, `gmail. com`.
function cleanDomain(domain: string): string {
  return domain
    .replace(/\s+/g, "")
    .replace(/,/g, ".")
    .replace(/\.{2,}/g, ".")
    .replace(/^\.+|\.+$/g, "");
}

function suggestDomain(domain: string): string | null {
  if (KNOWN_DOMAIN_SET.has(domain)) return null;

  const dot = domain.indexOf(".");
  const name = dot < 0 ? domain : domain.slice(0, dot);
  const suffix = dot < 0 ? "" : domain.slice(dot + 1);

  // Right provider, wrong ending: `libero.comit`, `gmail.co`, `gmail` alone.
  const siblings = DOMAINS_BY_NAME.get(name);
  if (siblings) {
    const suffixIsReal =
      isValidEmailDomain(domain) && !TYPO_SUFFIXES.has(suffix);
    // A real ending after a provider that has one per country, or after a name
    // too short to be distinctive (`tin`, `wp`, `sky`), may well be a real
    // address we just haven't listed.
    if (suffixIsReal && (REGIONAL_PROVIDERS.has(name) || name.length < 4)) {
      return null;
    }
    return closest(suffix, siblings, (d) => d.slice(d.indexOf(".") + 1));
  }

  // Close to a known provider: `gimail.com`, `gmial.com`, `hotmial.it`. One edit
  // for short domains, two for longer ones — `me.com` and `mac.com` are two
  // apart and both real, so short domains can't afford the slack.
  let best: string | null = null;
  let bestDistance = Infinity;
  for (const known of KNOWN_DOMAINS) {
    const limit = known.length >= 9 ? 2 : 1;
    const d = editDistance(domain, known);
    if (d <= limit && d < bestDistance) {
      best = known;
      bestDistance = d;
    }
  }
  if (best) return best;

  // Unknown domain whose TLD doesn't exist: `mycompany.vom`. Swap in the closest
  // real ending; the name in front is theirs to know.
  const lastDot = domain.lastIndexOf(".");
  if (lastDot < 1 || isValidEmailDomain(domain)) return null;
  const tld = domain.slice(lastDot + 1);
  // A one-letter ending (`b.c`) is too little to guess from.
  if (tld.length < 2) return null;
  const replacement = closest(tld, COMMON_TLDS, (t) => t, 2);
  return replacement ? `${domain.slice(0, lastDot)}.${replacement}` : null;
}

// The candidate whose key is fewest edits from `target`, first-listed on a tie.
function closest(
  target: string,
  candidates: readonly string[],
  key: (candidate: string) => string,
  maxDistance = Infinity,
): string | null {
  let best: string | null = null;
  let bestDistance = Infinity;
  for (const candidate of candidates) {
    const d = editDistance(target, key(candidate));
    if (d <= maxDistance && d < bestDistance) {
      best = candidate;
      bestDistance = d;
    }
  }
  return best;
}

// Damerau-Levenshtein (optimal string alignment): insertions, deletions,
// substitutions, and swapping two neighbours each cost one — so `gmial` is one
// edit from `gmail`, not two.
function editDistance(a: string, b: string): number {
  const rows = a.length + 1;
  const cols = b.length + 1;
  const d: number[][] = Array.from({ length: rows }, (_, i) =>
    Array.from({ length: cols }, (_, j) => (i === 0 ? j : j === 0 ? i : 0)),
  );
  for (let i = 1; i < rows; i++) {
    for (let j = 1; j < cols; j++) {
      const cost = a[i - 1] === b[j - 1] ? 0 : 1;
      let v = Math.min(
        d[i - 1]![j]! + 1,
        d[i]![j - 1]! + 1,
        d[i - 1]![j - 1]! + cost,
      );
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) {
        v = Math.min(v, d[i - 2]![j - 2]! + 1);
      }
      d[i]![j] = v;
    }
  }
  return d[a.length]![b.length]!;
}
