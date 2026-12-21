"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
// ↓ Point at the shared email module (SKILL.md: "Place the shared module"): "@repo/shared", "@/lib/email", …
import { emailDomain, isKnownEmailDomain, isValidEmail, suggestEmail, type EmailDomainCheckResponse, type EmailDomainStatus } from "@/lib/email";

/**
 * The live email check every email field runs, so a typo is caught while the visitor can
 * still fix it — not after their receipt or sign-in link bounces. Three layers:
 *   - format: isValidEmail, the same test the server's schemas run.
 *   - typo: suggestEmail's "Did you mean …?" — only ever a suggestion.
 *   - mail server: the server's DNS check (DOMAIN_CHECK_URL), for well-formed domains that
 *     go nowhere. Only a definite "no mail here" blocks; a lookup that can't answer lets the
 *     address through.
 *
 * Pair it with <EmailField> (or <EmailHint>), which renders whichever message applies.
 */

// ── Configure ────────────────────────────────────────────────────────────────────────────
/**
 * Where the server's domain check answers (SKILL.md: "Add the mail-server check"), or null when the project has
 * no server to run it — the hook then skips the mail-server layer and the other two still work.
 *   Next.js route handler in the same app:  "/api/email/domain-check"
 *   Separate API (Hono/Express):            `${process.env.NEXT_PUBLIC_API_URL}/api/v1/email/domain-check`
 *   Vite + separate API:                    `${import.meta.env.VITE_API_URL}/api/email/domain-check`
 */
const DOMAIN_CHECK_URL: string | null = "/api/email/domain-check";
// ─────────────────────────────────────────────────────────────────────────────────────────

/** How long typing has to pause before the address counts as "finished" (no nagging mid-word). */
const SETTLE_MS = 900;
/** The DNS check waits for a pause too: once per domain, not once per keystroke. */
const LOOKUP_DELAY_MS = 400;
/** The most a submit waits for a pending DNS verdict before letting the address through. */
const CONFIRM_TIMEOUT_MS = 3_500;
const REQUEST_TIMEOUT_MS = 4_000;

async function fetchDomainStatus(domain: string): Promise<EmailDomainStatus> {
  if (!DOMAIN_CHECK_URL) return "unknown";
  try {
    // The domain only, never the address: no one's email ends up in a URL or an access log.
    const res = await fetch(`${DOMAIN_CHECK_URL}?domain=${encodeURIComponent(domain)}`, { signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS) });
    if (!res.ok) return "unknown";
    return ((await res.json()) as EmailDomainCheckResponse).status ?? "unknown";
  } catch {
    return "unknown";
  }
}

// One lookup per domain per page load, shared by every field on the page. A failed lookup
// isn't kept, so the next attempt asks again.
const verdicts = new Map<string, Promise<EmailDomainStatus>>();

function domainStatus(domain: string): Promise<EmailDomainStatus> {
  if (isKnownEmailDomain(domain)) return Promise.resolve("ok");
  let verdict = verdicts.get(domain);
  if (!verdict) {
    verdict = fetchDomainStatus(domain);
    verdicts.set(domain, verdict);
    void verdict.then((status) => {
      if (status === "unknown") verdicts.delete(domain);
    });
  }
  return verdict;
}

export type EmailHintKind = "suggestion" | "noMail" | "invalid";

export interface EmailCheck {
  /** Well-formed with a real TLD — the server's own test. */
  isValid: boolean;
  /** Valid AND not on a domain known to take no mail. Use it to gate a submit synchronously. */
  canSubmit: boolean;
  /** The full corrected address for "Did you mean …?", or null. */
  suggestion: string | null;
  /** The address's domain, once it's valid — named in the no-mail message. */
  domain: string | null;
  /** Which message belongs under the field right now, if any. */
  hint: EmailHintKind | null;
  /** Wire to the field's onBlur (EmailField does it for you): leaving the field means they're done typing. */
  onBlur: () => void;
  /** For async submit handlers: true when the address may go through (waits briefly for a pending DNS verdict, and shows the hint when the answer is no). */
  confirm: () => Promise<boolean>;
}

export function useEmailCheck(email: string | null | undefined): EmailCheck {
  const value = (email ?? "").trim().toLowerCase();
  const isValid = isValidEmail(value);
  const domain = isValid ? emailDomain(value) : null;
  const suggestion = useMemo(() => suggestEmail(value), [value]);

  // Left the field, or tried to submit: everything wrong is fair to show.
  const [touched, setTouched] = useState(false);
  // The value as of the last typing pause; equal to `value` once settled.
  const [settledValue, setSettledValue] = useState(value);
  const [statuses, setStatuses] = useState<Record<string, EmailDomainStatus>>({});

  useEffect(() => {
    const timer = setTimeout(() => setSettledValue(value), SETTLE_MS);
    return () => clearTimeout(timer);
  }, [value]);

  const knownStatus = domain ? statuses[domain] : undefined;
  useEffect(() => {
    if (!domain || knownStatus) return;
    const timer = setTimeout(() => {
      void domainStatus(domain).then((status) => setStatuses((prev) => ({ ...prev, [domain]: status })));
    }, LOOKUP_DELAY_MS);
    return () => clearTimeout(timer);
  }, [domain, knownStatus]);

  const noMail = knownStatus === "no_mail";
  const settled = settledValue === value;
  // An address that reads as complete (`x@something.`…) is judged once typing pauses; an
  // incomplete one only once they leave the field.
  const looksFinished = /@[^@]+\.[^@]*$/.test(value);

  let hint: EmailHintKind | null = null;
  if (suggestion && (settled || touched)) hint = "suggestion";
  else if (noMail) hint = "noMail";
  else if (!isValid && value.length > 0 && (touched || (settled && looksFinished))) hint = "invalid";

  const onBlur = useCallback(() => setTouched(true), []);

  const confirm = useCallback(async () => {
    setTouched(true);
    if (!domain) return false;
    const status = await Promise.race([domainStatus(domain), new Promise<EmailDomainStatus>((resolve) => setTimeout(() => resolve("unknown"), CONFIRM_TIMEOUT_MS))]);
    setStatuses((prev) => ({ ...prev, [domain]: status }));
    return status !== "no_mail";
  }, [domain]);

  return { isValid, canSubmit: isValid && !noMail, suggestion, domain, hint, onBlur, confirm };
}
