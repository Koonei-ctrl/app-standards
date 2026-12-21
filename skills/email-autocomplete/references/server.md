# The server side: domain check and validation

Contents
- Where the domain check goes
- Hono / Express / Fastify (separate API)
- Next.js (App Router, Pages Router)
- Edge runtimes and Workers: DNS over HTTPS
- No server at all
- Aligning server-side validation

---

## Where the domain check goes

| The project has | Put the route in | `DOMAIN_CHECK_URL` in use-email-check.ts |
|---|---|---|
| a separate API app (Hono, Express, Fastify, Nest) | that API, under its existing prefix | `${API_BASE}/…/email/domain-check` (use the env var the web app already uses for the API) |
| only Next.js | `app/api/email/domain-check/route.ts` (or `pages/api/…`) | `"/api/email/domain-check"` |
| both | the separate API: it's where the other public endpoints live | as for a separate API |
| a static SPA with no server | nowhere: skip the layer | `null` |

The route is public: visitors call it while typing, before they're signed in. Mount it
outside any auth middleware.

## Hono / Express / Fastify (separate API)

- Copy `assets/server/email-domain.ts` into the API's lib folder, and the matching route
  template (`route.hono.ts`, `route.express.ts`) next to the other routes.
- Mount it where the other routes are mounted, e.g. Hono: `routes.route("/email", emailRoutes)`,
  Express: `app.use("/api/email", emailRouter)`.
- If the API already has a rate limiter or a client-IP helper, use them and delete
  `domainCheckRateLimited` from email-domain.ts. A Redis limiter shared by every process beats
  the in-memory one.
- **CORS.** The web app calls this from the browser, from another origin. Check that the API's
  CORS config allows `GET` from the web origin. Most do already for their other public
  endpoints.
- **Fastify.** The handler body is the same: `app.get("/api/email/domain-check", async (req, reply) => …)`,
  returning `reply.code(429).send({ error: "rate_limited" })` and so on.
- Behind Cloudflare, the visitor's IP is in `cf-connecting-ip`. The templates read it first.

## Next.js

**App Router.** Copy `assets/server/route.next.ts` to `app/api/email/domain-check/route.ts`
(under `src/` if the app uses it). It sets `runtime = "nodejs"` because `node:dns` doesn't run
on the Edge runtime. `email-domain.ts` goes next to the shared email module
(`lib/email/email-domain.ts`). If the project has the `server-only` package, add
`import "server-only";` at the top of email-domain.ts so it can never end up in a client bundle.

If middleware guards `/api/*` (auth, i18n locale rewriting), exclude this path the same way
the project excludes its other public API routes. Look at the middleware `matcher`.

**Pages Router.** `pages/api/email/domain-check.ts`:

```ts
import type { NextApiRequest, NextApiResponse } from "next";
import { isValidEmailDomain } from "@/lib/email";
import { checkEmailDomain, domainCheckRateLimited } from "@/lib/email/email-domain";

export default async function handler(req: NextApiRequest, res: NextApiResponse) {
  if (req.method !== "GET") return res.status(405).end();
  const header = (n: string) => (req.headers[n] as string | undefined)?.split(",")[0]?.trim();
  if (domainCheckRateLimited(header("cf-connecting-ip") ?? header("x-real-ip") ?? header("x-forwarded-for"))) {
    return res.status(429).json({ error: "rate_limited" });
  }
  const domain = String(req.query.domain ?? "").trim().toLowerCase();
  if (!isValidEmailDomain(domain)) return res.status(400).json({ error: "invalid_domain" });
  res.json({ status: await checkEmailDomain(domain) });
}
```

## Edge runtimes and Workers: DNS over HTTPS

Cloudflare Workers, Vercel Edge and Deno Deploy have no `node:dns`. Swap `lookupDomain` in
email-domain.ts for a DNS-over-HTTPS version, and drop the `Resolver` import. Only the domain
leaves the server, as before.

```ts
type DohAnswer = { Status: number; Answer?: { type: number; data: string }[] };

async function doh(domain: string, type: "MX" | "A" | "AAAA"): Promise<DohAnswer> {
  const res = await fetch(`https://cloudflare-dns.com/dns-query?name=${encodeURIComponent(domain)}&type=${type}`, {
    headers: { accept: "application/dns-json" },
    signal: AbortSignal.timeout(2500),
  });
  if (!res.ok) throw new Error(`DoH ${res.status}`);
  return (await res.json()) as DohAnswer;
}

async function lookupDomain(domain: string): Promise<EmailDomainStatus> {
  const mx = await doh(domain, "MX");
  if (mx.Status === 3) return "no_mail"; // NXDOMAIN
  if (mx.Status !== 0) return "unknown";
  const exchanges = (mx.Answer ?? []).filter((a) => a.type === 15).map((a) => (a.data.split(" ")[1] ?? "").replace(/\.$/, "").toLowerCase());
  if (exchanges.length > 0) return exchanges.every((x) => DEAD_EXCHANGES.has(x)) ? "no_mail" : "ok";
  for (const [type, code] of [["A", 1], ["AAAA", 28]] as const) {
    const r = await doh(domain, type);
    if (r.Status !== 0 && r.Status !== 3) return "unknown";
    if ((r.Answer ?? []).some((a) => a.type === code)) return "ok";
  }
  return "no_mail";
}
```

The `setTimeout(...).unref?.()` in `withTimeout` is already optional-chained, so it's safe
on these runtimes.

## No server at all

Set `DOMAIN_CHECK_URL = null`. The autocomplete, the suggestion and the format check all run
in the browser and keep working. Tell the user that the mail-server layer was skipped and why.

## Aligning server-side validation

The format check is only worth having if the server agrees with it. Otherwise an address the
field rejects might be accepted by a direct API call, or worse, one the field accepts gets
rejected by the server. For each endpoint that **takes a new address** from the forms you
converted (sign-up, lead or newsletter capture, checkout, contact or support, change-email),
add the shared check to its schema:

```ts
email: z.string().email().max(254).refine(isValidEmail, "invalid email"),   // zod 3
email: z.email().max(254).refine(isValidEmail),                              // zod 4
email: yup.string().email().test("email", "invalid email", (v) => !v || isValidEmail(v)),
```

Leave these alone:
- **Endpoints that look up an existing account** (password login, forgot-password, account
  lookup). A stricter check there could lock out a real user whose address predates it.
- **Env and config schemas** (`ADMIN_EMAIL: z.email()`) and internal or admin tooling that
  imports data.
- **Third-party webhooks** (Stripe, auth providers). Their payloads are what they are.

If the server can't import the shared module (a separate repo, another language), skip this
step and say so in the report.
