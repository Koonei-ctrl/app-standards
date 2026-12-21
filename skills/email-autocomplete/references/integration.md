# Converting an email input: recipes

Each recipe shows the shape before and after. Keep everything the original input had (`id`,
`placeholder`, `className`, `required`, `autoFocus`, `aria-*`, `disabled={pending}`, data
attributes, test ids): `EmailField` passes unknown props through to the `<input>`, so they keep
working. What changes is the value wiring, the `check`, and the submit gate.

Contents
- A. Controlled input (`useState`)
- B. Native form, `FormData`, server action
- C. react-hook-form with `register`
- D. react-hook-form `Controller` / shadcn `<FormField>`
- E. Formik, TanStack Form and other libraries
- F. Password login (identifier only)
- G. Layout: input + button rows, wrappers, clipped dropdowns
- H. Submit gates in one place

---

## A. Controlled input (`useState`)

```tsx
// before
const [email, setEmail] = useState("");
<input type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="input" required />

async function onSubmit(e: FormEvent) {
  e.preventDefault();
  await subscribe(email);
}
```

```tsx
// after
const [email, setEmail] = useState("");
const check = useEmailCheck(email);
<EmailField value={email} onValueChange={setEmail} check={check} className="input" required />

async function onSubmit(e: FormEvent) {
  e.preventDefault();
  // Invalid, or a domain that takes no mail: the hint under the field says why.
  if (!(await check.confirm())) return;
  await subscribe(email);
}
```

If `onChange` did more than set state (clearing an error, tracking), move that into
`onValueChange={(v) => { setEmail(v); setError(null); }}`, because picking from the list or
accepting a suggestion also goes through `onValueChange`.

If the form already shows its own "invalid email" error, keep it and pass
`showInvalid={false}`, so the visitor doesn't get the same message twice. The suggestion and
the no-mail warning still show.

## B. Native form, `FormData`, server action

`EmailField` needs a controlled value. Add the state, and keep `name` so `FormData` still
carries the address:

```tsx
// before (in a server component)
<form action={subscribe}>
  <input type="email" name="email" required className="input" />
  <button>Subscribe</button>
</form>
```

```tsx
// after: a small client component; the server action comes in as a prop
"use client";
export function NewsletterForm({ subscribe }: { subscribe: (data: FormData) => Promise<void> }) {
  const [email, setEmail] = useState("");
  const check = useEmailCheck(email);
  return (
    <form
      action={subscribe}
      onSubmit={(e) => {
        // Synchronous gate: the DNS verdict has normally arrived by now (the lookup starts
        // 400 ms after a valid domain is typed). Anything not yet known goes through.
        if (!check.canSubmit) {
          e.preventDefault();
          check.onBlur(); // shows the hint
        }
      }}
    >
      <EmailField name="email" value={email} onValueChange={setEmail} check={check} required className="input" />
      <button>Subscribe</button>
    </form>
  );
}
```

Server actions can be passed from a server component into a client component as props. A form
that used `defaultValue={user.email}` starts with `useState(user.email ?? "")`.

## C. react-hook-form with `register`

`register` hands the library an uncontrolled input. Switch that field to `Controller`. You
keep RHF's validation, dirty and touched state, and focus-on-error, because `EmailField`
forwards `ref` to the `<input>`.

```tsx
// before
const { register, handleSubmit, formState: { errors } } = useForm<Values>({ resolver: zodResolver(schema) });
<input type="email" {...register("email")} className="input" />
{errors.email && <p>{errors.email.message}</p>}
```

```tsx
// after
const { register, control, handleSubmit, watch, formState: { errors } } = useForm<Values>({ resolver: zodResolver(schema) });
const check = useEmailCheck(watch("email"));

<Controller
  name="email"
  control={control}
  render={({ field }) => (
    <EmailField
      ref={field.ref}
      name={field.name}
      value={field.value ?? ""}
      onValueChange={field.onChange}
      onBlur={field.onBlur}
      check={check}
      showInvalid={false} // the form prints its own error below
      className="input"
    />
  )}
/>
{errors.email && <p>{errors.email.message}</p>}

const onSubmit = handleSubmit(async (values) => {
  if (!(await check.confirm())) return;
  // …the original submit body
});
```

If the form uses `useFormContext()`, take `control` and `watch` from it. If the form's
schema validates the email (`z.string().email()`), add `.refine(isValidEmail, { message: … })`
with the existing message, so the form's own error and the field agree on what's valid.

## D. react-hook-form `Controller` / shadcn `<FormField>`

```tsx
// before (shadcn)
<FormField control={form.control} name="email" render={({ field }) => (
  <FormItem>
    <FormLabel>Email</FormLabel>
    <FormControl><Input type="email" placeholder="you@example.com" {...field} /></FormControl>
    <FormMessage />
  </FormItem>
)} />
```

```tsx
// after
const check = useEmailCheck(form.watch("email"));

<FormField control={form.control} name="email" render={({ field }) => (
  <FormItem>
    <FormLabel>Email</FormLabel>
    <FormControl>
      <EmailField
        as={Input} // keeps the shadcn look
        placeholder="you@example.com"
        ref={field.ref}
        name={field.name}
        value={field.value ?? ""}
        onValueChange={field.onChange}
        onBlur={field.onBlur}
        check={check}
        showInvalid={false} // <FormMessage /> shows the schema's error
      />
    </FormControl>
    <FormMessage />
  </FormItem>
)} />

// in the submit handler passed to form.handleSubmit:
if (!(await check.confirm())) return;
```

`<FormControl>` (a Radix `Slot`) passes `id`, `aria-describedby` and `aria-invalid` to
`EmailField`, which forwards them to the input, so the label and messages stay connected.
`as` works with any input component that passes its props and ref through to an `<input>`.
shadcn's does. A component with a different API (MUI `TextField`, Mantine `TextInput`) does
not: use a plain `<input>` with the component's classes, or that library's own input
primitive (`InputBase`, `Input`).

## E. Formik, TanStack Form and other libraries

When the submit handler can't easily reach a hook that lives inside the form (Formik's
`onSubmit` sits outside the context), don't fight it:

- Put the field in a small inner component that reads the value from the library and runs
  `useEmailCheck`:

  ```tsx
  function FormikEmailField(props: Omit<EmailFieldProps, "value" | "onValueChange" | "check"> & { name: string }) {
    const [field, , helpers] = useField<string>(props.name);
    const check = useEmailCheck(field.value);
    return <EmailField {...props} value={field.value ?? ""} onValueChange={(v) => helpers.setValue(v)} onBlur={field.onBlur} check={check} showInvalid={false} />;
  }
  ```

- Make the format check part of the library's own validation. Yup:
  `.test("email", message, (v) => !v || isValidEmail(v))`. Zod: `.refine(isValidEmail)`.
- Leave the no-mail warning advisory: it shows, but it doesn't block. That's an acceptable
  trade, and say so in the report.

## F. Account lookups: password login, forgot-password

On a password sign-in form or a forgot-password form, the address only identifies an existing
account. Convert it for the autocomplete and the "Did you mean …?", but don't gate the submit
on `confirm()` or `canSubmit`, and pass `showInvalid={false}`. An account created before the
stricter check, or on a newly launched TLD, must still be able to sign in and to reset its
password. If the original input was `type="text"`, don't add `required` or anything else it
didn't have: `EmailField` already switches it to `type="email"`, and that's enough.

Magic-link sign-in is different: a link has to arrive, so gate it like any other form.

## G. Layout

- **Classes.** Visual classes (border, padding, font, focus ring) stay on the input through
  `className`. Layout classes that placed the input in its parent (`flex-1`, `min-w-0`,
  `col-span-2`, `max-w-*`, `self-*`) move to `wrapperClassName`, because the wrapper is now
  the parent's child. Margins can stay on the input.
- **Input + button in one row** (newsletter bars). The hint under the input makes the wrapper
  taller, and a row with the default `align-items: stretch` stretches the button with it. Use
  `items-start` on the row, or render the hint under the whole row:
  ```tsx
  <div className="flex gap-2">
    <EmailField wrapperClassName="flex-1" renderHint={false} … />
    <button>Join</button>
  </div>
  <EmailHint check={check} onAccept={setEmail} />
  ```
- **Clipped dropdown.** The list is positioned absolutely under the input. An ancestor with
  `overflow: hidden` (a card, a small dialog) can cut it off. Look at the containers around
  the field. If one clips, relax it to `overflow: visible` where that's harmless. Otherwise
  say so in the report: the field still works, the hint still shows.
- **Dark backgrounds.** If the field sits on a dark section or the app has a dark theme,
  override the `--email-field-*` variables there (for example `.dark { --email-field-surface: … }`).

## H. Submit gates in one place

| Form submits through | Gate |
|---|---|
| an async handler you control | `if (!(await check.confirm())) return;` |
| a native `action` / server action | `onSubmit`: `if (!check.canSubmit) { e.preventDefault(); check.onBlur(); }` |
| a library that validates itself | `isValidEmail` in its schema; no-mail stays advisory |
| password login | no gate |

`confirm()` returns false for an empty or malformed address too, and marks the field touched
so the hint appears. It never blocks on an unknown DNS answer.

**`noValidate`.** The browser's own email check fires before your handler and shows its own
bubble. Add `noValidate` to the `<form>` only when the handler checks every required field
itself. On a form with other `required` fields that rely on the browser (a password), leave
native validation on. Our stricter check runs after the browser's.
