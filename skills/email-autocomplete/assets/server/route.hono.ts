// Hono: e.g. apps/api/src/routes/email.routes.ts, mounted with routes.route("/email", emailRoutes)
// under the API's existing prefix (→ GET /api/v1/email/domain-check).
import { Hono } from "hono";
// ↓ Point at the shared email module and at email-domain.ts. If the API already has helpers
//   for the client IP and rate limiting, use those instead of domainCheckRateLimited.
import { isValidEmailDomain, type EmailDomainCheckResponse } from "@repo/shared";
import { checkEmailDomain, domainCheckRateLimited } from "../lib/email-domain";

/** Public email helpers for the website's email fields. No sign-in: called while a visitor is still typing. */
export const emailRoutes = new Hono();

/**
 * GET …/email/domain-check?domain=gmail.com — can this domain receive email?
 *
 * Takes the domain, not the address: the answer doesn't depend on the mailbox, and no one's
 * address ends up in a URL or an access log. Any non-200 means "couldn't check" and the form
 * lets the address through.
 */
emailRoutes.get("/domain-check", async (c) => {
  const ip = c.req.header("cf-connecting-ip") ?? c.req.header("x-real-ip") ?? c.req.header("x-forwarded-for")?.split(",")[0]?.trim();
  if (domainCheckRateLimited(ip)) return c.json({ error: "rate_limited" }, 429);

  const domain = (c.req.query("domain") ?? "").trim().toLowerCase();
  if (!isValidEmailDomain(domain)) return c.json({ error: "invalid_domain" }, 400);

  return c.json({ status: await checkEmailDomain(domain) } satisfies EmailDomainCheckResponse);
});
