// Next.js App Router: app/api/email/domain-check/route.ts (under src/ if the app uses it).
// For the Pages Router, see references/server.md.
import { NextResponse, type NextRequest } from "next/server";
// ↓ Point at the shared email module and at email-domain.ts.
import { isValidEmailDomain, type EmailDomainCheckResponse } from "@/lib/email";
import { checkEmailDomain, domainCheckRateLimited } from "@/lib/email/email-domain";

// node:dns needs the Node runtime, and every answer is per request.
export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/**
 * GET /api/email/domain-check?domain=gmail.com — can this domain receive email?
 *
 * Public (called while a visitor is still typing). Takes the domain, not the address: the
 * answer doesn't depend on the mailbox, and no one's address ends up in a URL or an access
 * log. Any non-200 means "couldn't check" and the form lets the address through.
 */
export async function GET(req: NextRequest) {
  const ip = req.headers.get("cf-connecting-ip") ?? req.headers.get("x-real-ip") ?? req.headers.get("x-forwarded-for")?.split(",")[0]?.trim();
  if (domainCheckRateLimited(ip)) return NextResponse.json({ error: "rate_limited" }, { status: 429 });

  const domain = (req.nextUrl.searchParams.get("domain") ?? "").trim().toLowerCase();
  if (!isValidEmailDomain(domain)) return NextResponse.json({ error: "invalid_domain" }, { status: 400 });

  return NextResponse.json({ status: await checkEmailDomain(domain) } satisfies EmailDomainCheckResponse);
}
