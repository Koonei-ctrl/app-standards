import { Resolver } from "node:dns/promises";
// ↓ Point at the shared email module (SKILL.md: "Place the shared module").
import { isKnownEmailDomain, type EmailDomainStatus } from "@/lib/email";

/**
 * Can this domain receive email at all? The DNS half of the email fields' live check
 * (use-email-check.ts) — the part the browser can't do. Format and typos are the shared
 * module's isValidEmail and suggestEmail; this catches what's well-formed but goes nowhere,
 * like a mistyped company domain that doesn't exist.
 *
 * Answers "no" only when DNS is definite about it. Anything else — a timeout, a resolver
 * hiccup — is `unknown`, and callers let the address through: a flaky lookup must never
 * cost a signup or a sale.
 *
 * Node only (node:dns). Not for Edge runtimes or Workers — see the skill's
 * references/server.md for the DNS-over-HTTPS variant.
 */

const resolver = new Resolver({ timeout: 1500, tries: 2 });

/** Hard ceiling on one check, whatever the resolver's own retries add up to. */
const CHECK_TIMEOUT_MS = 3000;

// A yes is kept for a day, a no for an hour; `unknown` isn't kept at all.
const OK_TTL_MS = 24 * 60 * 60_000;
const NO_MAIL_TTL_MS = 60 * 60_000;
const CACHE_MAX = 10_000;

const DEAD_EXCHANGES: ReadonlySet<string> = new Set(["", ".", "localhost"]);

const cache = new Map<string, { status: EmailDomainStatus; expiresAt: number }>();
const inFlight = new Map<string, Promise<EmailDomainStatus>>();

/** `domain` must already be a valid, lower-case email domain (the route checks). */
export async function checkEmailDomain(domain: string): Promise<EmailDomainStatus> {
  if (isKnownEmailDomain(domain)) return "ok";

  const cached = cache.get(domain);
  if (cached && cached.expiresAt > Date.now()) return cached.status;

  // Several visitors on the same domain at once share one lookup.
  const pending = inFlight.get(domain);
  if (pending) return pending;

  const lookup = withTimeout(lookupDomain(domain))
    .catch((): EmailDomainStatus => "unknown")
    .then((status) => {
      remember(domain, status);
      return status;
    })
    .finally(() => inFlight.delete(domain));
  inFlight.set(domain, lookup);
  return lookup;
}

async function lookupDomain(domain: string): Promise<EmailDomainStatus> {
  try {
    const mx = await resolver.resolveMx(domain);
    // RFC 7505 "null MX" (pointing at ".") declares the domain takes no mail; pointing at
    // localhost amounts to the same, and is what parked typo domains (gimail.com) do.
    if (mx.length > 0) return mx.every((r) => DEAD_EXCHANGES.has(r.exchange.toLowerCase())) ? "no_mail" : "ok";
  } catch (err) {
    const code = (err as NodeJS.ErrnoException).code;
    if (code === "ENOTFOUND") return "no_mail"; // NXDOMAIN: the domain doesn't exist
    if (code !== "ENODATA") return "unknown"; // a resolver problem, not an answer
  }

  // No MX records: RFC 5321 §5.1 still delivers to the domain's own address, so it's only
  // a no if there's no address either.
  for (const resolve of [(d: string) => resolver.resolve4(d), (d: string) => resolver.resolve6(d)]) {
    try {
      if ((await resolve(domain)).length > 0) return "ok";
    } catch (err) {
      const code = (err as NodeJS.ErrnoException).code;
      if (code !== "ENODATA" && code !== "ENOTFOUND") return "unknown";
    }
  }
  return "no_mail";
}

function withTimeout(p: Promise<EmailDomainStatus>): Promise<EmailDomainStatus> {
  return Promise.race([p, new Promise<EmailDomainStatus>((resolve) => setTimeout(() => resolve("unknown"), CHECK_TIMEOUT_MS).unref?.())]);
}

function remember(domain: string, status: EmailDomainStatus): void {
  if (status === "unknown") return;
  if (cache.size >= CACHE_MAX) {
    const oldest = cache.keys().next().value; // Map order = insertion order
    if (oldest !== undefined) cache.delete(oldest);
  }
  cache.set(domain, { status, expiresAt: Date.now() + (status === "ok" ? OK_TTL_MS : NO_MAIL_TTL_MS) });
}

// ── Rate limit ────────────────────────────────────────────────────────────────────────────
// A real visitor checks one or two domains; this only stops a script using the endpoint as a
// free DNS resolver. Per process and in memory — if the project already has a rate limiter
// (Redis, Upstash, middleware), use that instead and delete this.

const WINDOW_MS = 10 * 60_000;
const MAX_PER_WINDOW = 40;
const hits = new Map<string, { count: number; resetAt: number }>();

export function domainCheckRateLimited(ip: string | null | undefined): boolean {
  const key = ip || "unknown";
  const now = Date.now();
  const entry = hits.get(key);
  if (!entry || entry.resetAt <= now) {
    if (hits.size >= CACHE_MAX) hits.clear();
    hits.set(key, { count: 1, resetAt: now + WINDOW_MS });
    return false;
  }
  entry.count += 1;
  return entry.count > MAX_PER_WINDOW;
}
