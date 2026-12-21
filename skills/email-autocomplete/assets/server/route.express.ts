// Express: e.g. server/routes/email.ts, mounted with app.use("/api/email", emailRouter)
// (→ GET /api/email/domain-check). Plain JS project? Drop the types.
import { Router, type Request, type Response } from "express";
// ↓ Point at the shared email module and at email-domain.ts.
import { isValidEmailDomain, type EmailDomainCheckResponse } from "../lib/email";
import { checkEmailDomain, domainCheckRateLimited } from "../lib/email-domain";

export const emailRouter = Router();

/**
 * GET …/domain-check?domain=gmail.com — can this domain receive email?
 *
 * Public (called while a visitor is still typing). Takes the domain, not the address. Any
 * non-200 means "couldn't check" and the form lets the address through.
 */
emailRouter.get("/domain-check", async (req: Request, res: Response) => {
  // req.ip is only the visitor's when `app.set("trust proxy", …)` matches the deployment.
  const header = (name: string) => (req.headers[name] as string | undefined)?.split(",")[0]?.trim();
  if (domainCheckRateLimited(header("cf-connecting-ip") ?? header("x-real-ip") ?? req.ip)) {
    res.status(429).json({ error: "rate_limited" });
    return;
  }

  const domain = String(req.query.domain ?? "").trim().toLowerCase();
  if (!isValidEmailDomain(domain)) {
    res.status(400).json({ error: "invalid_domain" });
    return;
  }

  res.json({ status: await checkEmailDomain(domain) } satisfies EmailDomainCheckResponse);
});
