"use client";

import type { ReactNode } from "react";
// ↓ Adjust if the hook doesn't sit next to this file.
import type { EmailCheck } from "./use-email-check";

interface HintMessages {
  /** "Did you mean <fix>{email}</fix>?" — `fix` wraps the address in the one-tap fix button. */
  suggestion: (email: string, fix: (children: ReactNode) => ReactNode) => ReactNode;
  invalid: string;
  noMail: (domain: string) => string;
}

/**
 * The words. English as shipped; in a translated app, replace the body with the project's i18n
 * (keys for every locale are in the skill's assets/messages/email-check.json). For example:
 *
 *   // next-intl
 *   const t = useTranslations("emailCheck");
 *   return {
 *     suggestion: (email, fix) => t.rich("suggestion", { email, fix: (chunks) => fix(chunks) }),
 *     invalid: t("invalid"),
 *     noMail: (domain) => t("noMail", { domain }),
 *   };
 *
 *   // react-i18next (messages use {{email}} / {{domain}} there)
 *   const { t } = useTranslation();
 *   return {
 *     suggestion: (email, fix) => <Trans i18nKey="emailCheck.suggestion" values={{ email }} components={{ fix: fix(null) as ReactElement }} />,
 *     invalid: t("emailCheck.invalid"),
 *     noMail: (domain) => t("emailCheck.noMail", { domain }),
 *   };
 */
function useHintMessages(): HintMessages {
  return {
    suggestion: (email, fix) => <>Did you mean {fix(email)}?</>,
    invalid: "Please check your email address. It doesn’t look quite right.",
    noMail: (domain) => `${domain} can’t receive email. Please check it for a typo.`,
  };
}

/**
 * Extra classes for the hint's parts, added to the email-field.css ones (utilities win over
 * them). Copy them from the product: `error` from the form's own error text, `fix` from its
 * inline links, `hint` from its helper text.
 */
export interface EmailHintClassNames {
  /** Both kinds of line: the suggestion and the error. */
  hint?: string;
  /** The suggestion line only ("Did you mean …?"). */
  suggestion?: string;
  /** The error line only ("… can't receive email", "doesn't look right"). */
  error?: string;
  /** The one-tap fix button inside the suggestion. */
  fix?: string;
}

const cx = (...parts: (string | false | null | undefined)[]) => parts.filter(Boolean).join(" ");

/**
 * The line under an email field: "Did you mean name@gmail.com?" with a one-tap fix, or why
 * the address won't work. Renders nothing when there's nothing to say.
 */
export function EmailHint({
  check,
  onAccept,
  showInvalid = true,
  className = "",
  classNames = {},
}: {
  check: EmailCheck;
  /** Replace the field's value with the suggested address. */
  onAccept: (email: string) => void;
  /** Off for forms that already print their own "invalid email" error. */
  showInvalid?: boolean;
  className?: string;
  classNames?: EmailHintClassNames;
}) {
  const messages = useHintMessages();
  const { hint, suggestion, domain } = check;

  if (hint === "suggestion" && suggestion) {
    return (
      // Keyed by kind, not text: it eases in once rather than on every keystroke.
      <p key="suggestion" role="status" className={cx("email-field__hint", classNames.hint, classNames.suggestion, className)}>
        {messages.suggestion(suggestion, (children) => (
          <button type="button" onClick={() => onAccept(suggestion)} className={cx("email-field__fix", classNames.fix)}>
            {children}
          </button>
        ))}
      </p>
    );
  }

  const error = hint === "noMail" && domain ? messages.noMail(domain) : hint === "invalid" && showInvalid ? messages.invalid : null;
  if (!error) return null;
  return (
    <p key={hint ?? undefined} role="alert" className={cx("email-field__hint email-field__hint--error", classNames.hint, classNames.error, className)}>
      {error}
    </p>
  );
}
