---
name: email-autocomplete
description: Add email autocomplete to every email input in a React or Next.js project. It adds a provider dropdown on "@" (name@ → name@gmail.com, ordered for the visitor's locale), a one-tap "Did you mean name@gmail.com?" typo fix, a stricter format check (real TLDs only) and a server-side check that the domain can receive mail. It finds every email field (monorepos, react-hook-form, shadcn, Formik, server actions, plain inputs), converts them all, wires up their submit handlers, and fits each project's own file layout, code conventions and design (menus, tokens, error text, dark mode). Use this skill whenever the user asks for email autocomplete, email suggestions or an email domain dropdown, email typo detection or correction, "did you mean" for emails, or catching fake or mistyped emails at signup, login or checkout. Also use it when they want email fields to work like MySharpMind, fated-cards or song-builder, even if they mention only one form or just say "the email thing".
---

# Email autocomplete

This skill gives every email field in a project the same live check that MySharpMind,
fated-cards and song-builder use. A mistyped address costs more than a failed form. The
receipt, the magic link and every later email go nowhere, and the customer is gone. So each
field gets four layers, from the cheapest to the most thorough:

1. **Autocomplete.** On "@", a list of finished addresses (`name@gmail.com`, `name@libero.it`
   for an Italian visitor) narrows as they type, typos included (`hotmial` → hotmail).
   Picking a finished address is the cheapest typo prevention there is.
2. **"Did you mean …?"** A one-tap fix for near-misses (`gimail.com`, `gmail.comr`,
   `libero.comit`, `gmail,com`). It's only a suggestion: it never changes what they typed.
3. **Format.** A well-formed address whose TLD actually exists. The server runs the same
   test, so the two can't disagree.
4. **Mail server.** A server-side DNS lookup: can this domain receive mail at all? Only a
   definite "no" blocks. A lookup that times out lets the address through, because a flaky
   resolver must never cost a signup.

The proven implementation is bundled in `assets/`. Copy it and adapt the imports, the
styling and the wiring. Don't rewrite it: the matching rules and timings have been tuned on
real traffic.

## What gets added

| File (bundled in `assets/`) | Goes to | Role |
|---|---|---|
| `shared/email.ts`, `shared/email-tlds.ts` | shared package, or `lib/email/` | validation, autocomplete, suggestions: no dependencies, runs on browser and server |
| `react/use-email-check.ts` | where the project keeps hooks/lib | the live check: state, timings, DNS verdicts |
| `react/email-field.tsx`, `react/email-hint.tsx` | where the project keeps shared components | the input with its dropdown, and the line under it |
| `react/email-field.css` | appended to the global stylesheet | dropdown and hint structure and motion. Its `--email-field-*` variables are placeholders, matched to the product in step 7 |
| `server/email-domain.ts` + `server/route.{next,hono,express}.ts` | the backend | `GET …/email/domain-check?domain=…` |
| `messages/email-check.json` | the i18n message files, if any | hint text in en, it, fr, de, es, pt, pt-br, nl, pl |
| `shared/email.test.ts` | next to email.ts, if the project runs unit tests | regression tests for the rules |

"Goes to" is only the default. Step 3 decides the real paths, file names and styling approach
for each project.

## Workflow

### 1. Survey

Run the finder from the project root:

```bash
node <skill-dir>/scripts/find-email-inputs.mjs <project-root>
```

It prints the stack (monorepo, frameworks, Tailwind, i18n, form libraries, backend, global
CSS, message folders), anything of this feature that's already there, the email schemas on
the server, and every email input with a first verdict.

It's a heuristic, so read every hit before acting on it. Then grep for what it can't see:
inputs built from config arrays, custom components with unusual prop names (`<AuthInput
kind="email">`), or fields labelled only by translation keys. Look at each form's submit
handler while you're there, because you'll wire it up in step 8.

**If the feature is already partly there** ("Already present" isn't empty), reuse those
pieces and only convert the inputs still missing them. Don't add a second copy. When an
existing piece differs from the bundled version, keep the project's version and mention the
difference in the report.

### 2. Decide which inputs to convert

**Convert** every input where a person types one address: sign-up, login and magic link,
newsletter, checkout, contact and support, forgot-password, change-email, single-person
invites. Include admin forms that create or edit a user's address.

**Skip**, and list each with its reason in the report:
- read-only or always-disabled displays of an address that already exists;
- search and filter boxes, where partial queries are the point and an "invalid" hint would nag;
- fields that take several addresses (comma-separated lists, textareas, tag inputs);
- hidden inputs, HTML email templates, tests, stories and fixtures;
- third-party widgets you can't modify (Stripe Elements' email, hosted auth pages).

When a case is ambiguous, convert it if the user clearly wanted "every email field", and
flag it in the report.

### 3. Fit the project's structure

Every project lays its code out differently, and the new code should look like its own
developers wrote it. The bundled files are content, not layout: their names, folders, export
style, CSS approach and splitting all change to fit. Only their behaviour has to stay. Read
`references/structure.md`. Then, before copying anything, write a short plan with the target
path and file name of every piece, based on:

- **the finder's Conventions block**, per app: where components, hooks and lib code live; file
  naming (kebab-case or PascalCase, folder per component); named or default exports; barrels;
  path aliases; quotes, semicolons and indent; CSS approach; how server routes are named; the
  data layer; the env module; tests and stories; the formatter;
- **the two or three existing files closest to each piece:** a form input or combobox, a hook,
  a server route, and the file that mounts routes. Copy their shape.

Then hold the work to the plan:
- Write in the project's style, and run its formatter on your files if it can run.
- Use what the project already has instead of adding parallel copies: its API client, its env
  module, its rate limiter, its i18n layout.
- In a monorepo, plan each app on its own terms.

### 4. Place the shared module

- **Monorepo with a shared package** that both web and server import (e.g. `packages/shared`,
  `@repo/shared`): add `email.ts` and `email-tlds.ts` to its `src/`. Export them the way the
  package exports everything else: `export * from "./email";` in its index, or a subpath in
  `package.json` `exports`. If the package is built (tsup/tsc to `dist/`), note that it needs
  rebuilding.
- **Single app:** wherever the project keeps shared logic, according to your plan. Without a
  clear convention, use `lib/email/index.ts` (the contents of email.ts) and
  `lib/email/email-tlds.ts`, under `src/` if the app uses it.
- Fix the `import … from "@/lib/email"` lines in the copied files to point here, with the
  project's alias.
- If the project already has an email validation helper, keep its exports working for the
  code that calls it. Re-export the new functions or leave it alone; don't break callers.

### 5. Add the mail-server check

Read `references/server.md` and pick the host: the separate API if there is one, otherwise
a Next.js route handler, otherwise skip the layer (`DOMAIN_CHECK_URL = null`). Name the route
and mount it the way the project's other routes are named and mounted. That might be a Nest
module or a tRPC procedure rather than a bare router; `references/structure.md` has examples.
Set `DOMAIN_CHECK_URL` in use-email-check.ts to match. If the web app reaches its API through a
helper or a validated env module, call the check through that.

### 6. Add the client pieces

- Put the hook and both components where your plan says, with the project's file names and
  export style, and add them to any barrel. In a monorepo where several apps take emails (web
  and admin), put them in a shared UI package if there is one, or else in each app.
- Add the styles the way the project does: append `email-field.css` to the global stylesheet
  after any Tailwind import, or convert it to a CSS module or styled components if that's the
  project's way. Step 7 matches it to the product's design.
- **i18n.**
  - *next-intl or react-i18next:* replace the body of `useHintMessages()` in email-hint.tsx
    with the version in its comment. Add the `emailCheck` keys from
    `messages/email-check.json` to every locale the app has, and translate from `en` for a
    locale that isn't bundled. Follow the project's layout: one file per locale, or one file
    per namespace, and if the project keeps a list of loaded namespaces, add `emailCheck`
    to it. In next-intl apps, default EmailField's locale to `useLocale()` instead of
    `pageLocale()`.
  - *No i18n:* keep the English strings, or translate them if the site isn't in English.
- `"use client"` is required in the Next.js App Router. In other setups it's harmless, so
  remove it only if the bundler complains.

### 7. Match the product's design

The list and the hint should look like they were part of the product from the start, not
like an add-on. The bundled colours, sizes and spacing are placeholders: replace every one of
them with this product's own design. Read `references/design.md` and work through it:

- **Find the sources**, strongest first:
  1. a dropdown, menu, popover, select or combobox the product already has;
  2. its design tokens (Tailwind `@theme` or config, shadcn variables, MUI/Chakra/Mantine theme);
  3. the input being converted;
  4. the form's own error and helper text;
  5. its inline links;
  6. its motion;
  7. its dark mode, and any dark sections where a field sits.
- **Map every part.** Surface, border, corners, shadow, list padding, item shape, option text,
  the highlighted row, the muted part before the @, hint spacing, size and colour, error
  colour, the fix link, motion and layer. Point the `--email-field-*` variables at the
  product's tokens by reference so themes and dark mode carry through. In Tailwind products
  whose menus use utility classes, put those same classes in `DEFAULT_CLASSNAMES` in
  email-field.tsx.
- **Change the copied CSS and markup** when the product's menus have a look the variables
  can't express. They're the product's code now.
- **Map each app separately** in a monorepo whose apps look different, such as web and admin.
- **Leave no placeholder behind.** Every bundled value is a placeholder, including sizes,
  weights and gaps, not just colours. Before moving on, give each `--email-field-*` variable
  (or `DEFAULT_CLASSNAMES` key) a source in the product. The ones most often missed: option
  text size, which should equal the input's unless the product's menus differ; the error
  line's size, weight and gap, which should copy the form's own error text exactly; and list
  padding and item shape.
- **Check it.** In a browser if you can: compare the open list and the hint with an existing
  dropdown and error, in light and dark. Otherwise read it back against the sources. Note the
  mapping for the report.

### 8. Convert each input

Read `references/integration.md` for the recipe that matches each form: controlled state,
native form or server action, react-hook-form, shadcn `FormField`, Formik, password login.
Also read its notes on layout and clipped dropdowns. The essentials:

- `const check = useEmailCheck(value)` next to the value, and
  `<EmailField value onValueChange check … />` in place of the input. Carry over every prop
  the input had.
- **Gate the submit.** In an async handler, add `if (!(await check.confirm())) return;`. On a
  native form or server action, check `check.canSubmit` in `onSubmit`. Forms that look up an
  existing account (password login, forgot-password) get no gate: the address was accepted
  before the stricter check existed, so blocking it there can lock a real user out.
- Pass `showInvalid={false}` where the form already prints its own "invalid email" error.
- Don't change what the form submits beyond what it already did, such as lower-casing.
  Existing accounts may be looked up case-sensitively.

### 9. Align server validation

Wherever a converted form posts a *new* address (sign-up, lead, checkout, contact,
change-email), add `isValidEmail` to the server's schema so both sides agree. Leave
account-lookup endpoints alone (login, forgot-password), as well as env schemas and webhooks.
`references/server.md` has the details.

### 10. Verify

- Run the project's typecheck (`check-types`, `typecheck`, or `tsc --noEmit` per package)
  and its linter. Fix what your changes broke.
- If the project has a unit test runner (vitest, jest, bun test), add `email.test.ts` next to
  email.ts, adapting the import, and run it.
- Re-run the finder. Nothing should be left at `convert` except inputs you deliberately
  skipped.
- If you can run the app and drive a browser, type `name@` into one converted field and
  confirm the list opens. Don't hold up the work for this if you can't.

### 11. Report

End with a short report for the user:

```
## Email autocomplete added

Converted (N)
| File | Form | Notes |   ← e.g. "react-hook-form → Controller", "hint moved under the row"

Skipped (M)
| File | Why |

Files (per app)
| File | Role | Why here |   ← e.g. "apps/web/lib/use-email-check.ts | hook | hooks live in lib/ in this app"
Design (per app)
| Part | Matched to |   ← e.g. "list: DropdownMenuContent (components/ui/dropdown-menu.tsx)", "error: the form's text-[14px] text-coral"
Mail-server check: GET … (or: skipped, no backend)
Server validation: isValidEmail added to … (or: why not)
Checks: typecheck ✓/✗, tests ✓/✗/none
Follow-ups: anything the user should know (built package to rebuild, untranslated locale, clipped dropdown)
```

## Principles

These come from running this in production, and they settle most judgment calls:

- **Suggest, never correct.** A wrong correction that gets accepted turns a working address
  into a broken one. That's why suggestions need a tap, and why the matcher is conservative.
- **Only a definite "no" blocks.** Timeouts, resolver errors and missing backends all count
  as "ok". A false block loses a customer; a missed typo costs a bounced email.
- **Send the domain, not the address.** The DNS check only needs `gmail.com`, so no one's
  address ends up in a URL, a log or a third-party resolver.
- **Don't nag mid-word.** Hints wait for a typing pause or for the visitor to leave the field.
  The hook's timings do this, so leave them alone.
- **Keep the form's own behaviour.** Enter still submits when nothing in the list is
  highlighted, the input keeps its look, and existing validation and errors stay.
- **Look native, read native.** Each product has its own design and its own codebase
  conventions. The field should follow both: copy the product's existing menus, messages,
  file layout and code style rather than importing the bundle's.
