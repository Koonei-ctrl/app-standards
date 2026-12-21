"use client";

import { forwardRef, useId, useMemo, useState, type ChangeEvent, type ElementType, type FocusEvent, type InputHTMLAttributes, type KeyboardEvent } from "react";
// ↓ Point at the shared email module (SKILL.md: "Place the shared module") and at the hook next to this file.
import { completeEmailDomains } from "@/lib/email";
import type { EmailCheck } from "./use-email-check";
import { EmailHint, type EmailHintClassNames } from "./email-hint";

type InputProps = Omit<InputHTMLAttributes<HTMLInputElement>, "value" | "onChange" | "type">;

/**
 * Extra classes for each part, added to the email-field.css ones (utilities win over them).
 * In a Tailwind product, put the product's own menu classes here — the same ones its
 * dropdowns, comboboxes or popovers use — so the list looks like the rest of the product.
 */
export interface EmailFieldClassNames extends EmailHintClassNames {
  list?: string;
  option?: string;
  /** Added to the highlighted option, alongside `option`. */
  optionActive?: string;
  /** The part before the @ in an option. */
  local?: string;
  /** The @domain part of an option. */
  domain?: string;
}

/**
 * The product's look for every email field: fill in from its existing menus and form messages
 * (references/design.md). Empty means the email-field.css variables alone style the parts.
 * A field's own `classNames` prop is merged on top.
 */
const DEFAULT_CLASSNAMES: EmailFieldClassNames = {};

const cx = (...parts: (string | false | null | undefined)[]) => parts.filter(Boolean).join(" ");

export interface EmailFieldProps extends InputProps {
  value: string;
  onValueChange: (value: string) => void;
  check: EmailCheck;
  /** App locale ("it", "en-GB", "pt-br"…): orders the providers for that market. Defaults to <html lang>, then the browser's language. */
  locale?: string;
  /** Passed to <EmailHint>: off where the form prints its own "invalid email" error. */
  showInvalid?: boolean;
  /** Off to render <EmailHint> yourself somewhere else (e.g. under an input + button row). */
  renderHint?: boolean;
  hintClassName?: string;
  /** Layout classes that sat on the input (flex-1, grid placement, width caps) belong here now. */
  wrapperClassName?: string;
  /** The project's own input component (shadcn <Input>, a design-system TextInput…) so the field keeps its look. It must pass its props and ref through to an <input>. */
  as?: ElementType;
  /** Per-part classes for the list, options and hint — see EmailFieldClassNames. */
  classNames?: EmailFieldClassNames;
}

function pageLocale(): string | undefined {
  if (typeof document === "undefined") return undefined;
  return document.documentElement.lang || navigator.language || undefined;
}

/**
 * An email input with the provider autocomplete that opens on "@" (`name@` → name@gmail.com,
 * name@libero.it… for an Italian visitor) and the <EmailHint> under it ("Did you mean …?").
 * Picking a finished address from a list is the cheapest typo prevention there is.
 *
 * Styling: the input keeps whatever `className` the caller gives it (or `as`'s own look); the
 * list and hint are styled by the `email-field__*` rules (shipped as email-field.css; say here
 * where the project keeps them), matched to the product's design through their variables and,
 * in Tailwind products, `classNames`. Arrow keys move through the list; Enter and Tab
 * pick the highlighted option, and with nothing highlighted they behave as usual, so the form's
 * own Enter-to-submit keeps working. Escape closes the list.
 */
export const EmailField = forwardRef<HTMLInputElement, EmailFieldProps>(function EmailField(
  { value, onValueChange, check, locale, showInvalid, renderHint = true, hintClassName = "", wrapperClassName = "", as: Input = "input", classNames: ownClassNames, onBlur, onFocus, onKeyDown, ...inputProps },
  ref,
) {
  const classNames = useMemo(() => ({ ...DEFAULT_CLASSNAMES, ...ownClassNames }), [ownClassNames]);
  const listId = useId();
  const [focused, setFocused] = useState(false);
  const [active, setActive] = useState(-1);
  // Escape closes the list until the value changes again.
  const [dismissedFor, setDismissedFor] = useState<string | null>(null);

  const options = useMemo(() => completeEmailDomains(value ?? "", locale ?? pageLocale()), [value, locale]);
  const open = focused && options.length > 0 && dismissedFor !== value;

  const pick = (option: string) => {
    onValueChange(option);
    setActive(-1);
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (open) {
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        const step = e.key === "ArrowDown" ? 1 : -1;
        setActive((i) => (i + step + options.length) % options.length);
        return;
      }
      if ((e.key === "Enter" || e.key === "Tab") && options[active]) {
        e.preventDefault();
        pick(options[active]!);
        return;
      }
      if (e.key === "Escape") {
        e.preventDefault();
        setDismissedFor(value);
        return;
      }
    }
    onKeyDown?.(e);
  };

  return (
    <div className={cx("email-field", wrapperClassName)}>
      <div className="email-field__control">
        <Input
          {...inputProps}
          ref={ref}
          type="email"
          inputMode="email"
          autoComplete={inputProps.autoComplete ?? "email"}
          autoCapitalize="none"
          autoCorrect="off"
          spellCheck={false}
          value={value ?? ""}
          onChange={(e: ChangeEvent<HTMLInputElement>) => {
            onValueChange(e.target.value);
            setActive(-1);
          }}
          onFocus={(e: FocusEvent<HTMLInputElement>) => {
            setFocused(true);
            onFocus?.(e);
          }}
          onBlur={(e: FocusEvent<HTMLInputElement>) => {
            setFocused(false);
            setActive(-1);
            check.onBlur();
            onBlur?.(e);
          }}
          onKeyDown={handleKeyDown}
          role="combobox"
          aria-autocomplete="list"
          aria-expanded={open}
          aria-controls={open ? listId : undefined}
          aria-activedescendant={open && active >= 0 ? `${listId}-${active}` : undefined}
        />
        {open ? (
          <ul id={listId} role="listbox" className={cx("email-field__list", classNames.list)}>
            {options.map((option, i) => {
              const at = option.indexOf("@");
              return (
                <li
                  key={option}
                  id={`${listId}-${i}`}
                  role="option"
                  aria-selected={i === active}
                  // mousedown, not click: a click would blur the input first, closing the list before the pick lands.
                  onMouseDown={(e) => {
                    e.preventDefault();
                    pick(option);
                  }}
                  onMouseEnter={() => setActive(i)}
                  className={cx("email-field__option", classNames.option, i === active && classNames.optionActive)}
                >
                  <span className={cx("email-field__local", classNames.local)}>{option.slice(0, at)}</span>
                  <span className={cx("email-field__domain", classNames.domain)}>{option.slice(at)}</span>
                </li>
              );
            })}
          </ul>
        ) : null}
      </div>
      {/* Held back while the list is open — it would only repeat it. */}
      {renderHint && !open ? <EmailHint check={check} onAccept={onValueChange} showInvalid={showInvalid} className={hintClassName} classNames={classNames} /> : null}
    </div>
  );
});
