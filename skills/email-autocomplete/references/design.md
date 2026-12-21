# Matching the product's design

The goal: the provider list and the hint should look like they were part of the product from the
start. Same surface, borders, corners, type, spacing and highlight as the product's other menus,
and the same error text as its other forms. A visitor shouldn't be able to tell they were added
later. The colours in `email-field.css` are placeholders, never the answer.

Contents
- 1. Find the sources
- 2. Decide each part
- 3. Apply it
- 4. Check it
- Examples: Tailwind @theme product, shadcn/ui, MUI

---

## 1. Find the sources

Look for these in order. The first ones carry the most weight.

1. **A dropdown that already exists in this product.** This is the strongest source, because
   the list should look like its siblings. Grep for `role="listbox"`, `role="menu"`, `Popover`,
   `DropdownMenu`, `Select`, `Command`, `Combobox`, `Autocomplete`, `Menu`, `suggestions`.
   In shadcn projects, read `components/ui/{popover,dropdown-menu,select,command}.tsx`. Note
   the container's surface, border, radius, padding, shadow and animation, and the item's
   padding, radius, text size and highlighted state.
2. **The design tokens.**
   - Tailwind v4: the `@theme` block in the global CSS.
   - Tailwind v3: `tailwind.config.{js,ts}` → `theme.extend`.
   - CSS custom properties: shadcn's `:root` and `.dark`.
   - Theme objects: MUI `createTheme`, Chakra `extendTheme`, Mantine `createTheme`, a
     styled-components `ThemeProvider`.
   - A `packages/ui` design system.
3. **The input being converted.** Its radius, border colour and width, text size, height,
   padding and focus ring. The list hangs off the input, so it should feel continuous with it.
4. **The form's own error and helper text.** Copy the exact classes or styles it uses: size,
   weight, colour, and the gap above it. The hint must look like the form's other messages.
5. **Inline links in body copy.** Their colour, underline and hover state. The one-tap fix in
   "Did you mean …?" is an inline link.
6. **Motion.** Transition tokens, `framer-motion`/`motion` configs, and how the product's
   popovers animate in (shadcn: `animate-in fade-in-0 zoom-in-95`).
7. **Themes and sections.** `.dark` / `[data-theme]` / `prefers-color-scheme`, and dark or
   coloured sections where an email field sits (a newsletter band on `bg-ink`, a hero).

In a monorepo, each app can have its own design. Web and admin usually do. Map each one
separately.

## 2. Decide each part

| Part | First choice | Fallback |
|---|---|---|
| List surface, border, radius, shadow | the product's menu/popover | the input's background, border and radius, plus a soft shadow |
| List padding and item shape | the menu's (e.g. shadcn `p-1` list with `rounded-sm` items) | full-width rows (`--email-field-list-padding: 4px 0`) |
| Option text: size, weight, font | the menu item's | the input's own text size |
| Highlighted option | the menu item's hover/focus state (`bg-accent text-accent-foreground`) | a light neutral or brand tint |
| Address before the @ / the @domain | muted text token / body text token, domain in the product's medium weight | — |
| Hint gap, size, colour | the form's helper text | 14px, body text colour |
| Error line colour and weight | the form's existing error text, exactly | the product's danger token |
| Fix button | the product's inline link | underline, accent on hover |
| Motion | the product's popover animation | the default ease-in |
| Layer (z-index) | the product's dropdown layer: above a sticky header if the field sits in one | 30 |

## 3. Apply it

- **Point the variables at the product's tokens by reference** (`var(--color-ink)`,
  `var(--popover)`, `theme(--color-line)`) rather than copying hex values. Then a later theme
  change, or dark mode, carries through.
- **Dark mode.** A variable that refers to another one is resolved where it's declared. Write
  `:root, .dark { --email-field-surface: var(--popover); … }` so a `.dark` subtree resolves
  against its own values. For `prefers-color-scheme` themes, add the matching media block. For
  `[data-theme]`, use that selector.
- **Tailwind products: use the product's own utility classes.** When the product's menus are
  styled with utilities, give `EmailField` the same classes through `classNames` (`list`,
  `option`, `optionActive`, `local`, `domain`, `hint`, `suggestion`, `error`, `fix`). Set them
  once in `DEFAULT_CLASSNAMES` inside the copied `email-field.tsx`, so every field shares one
  set and the call sites stay clean. Utilities win over the CSS file, because it sits in the
  `components` layer. Keep the CSS file for structure and motion. Two utilities for the same
  property on one element (`text-muted-foreground` and `text-destructive`) don't resolve by
  class order. So `hint` takes what both lines share (size, leading), and colours go in
  `suggestion`, `error` and `optionActive`.
- **Distinctive looks are fine to build.** If the product's menus have a frosted background, a
  pill shape, a check mark on the highlighted row, uppercase labels or bottom-only borders,
  change the CSS rules or the markup in the copied files. They're the product's code now.
- **Per-field context.** A field on a dark band gets a modifier class through
  `wrapperClassName`, e.g. `.email-field--inverse { --email-field-surface: …; --email-field-text: …; }`.
  `--email-field-hint-color` and `--email-field-error` usually need the inverse treatment too.
- **Keep it accessible.** The text before the @ is muted, but it should still contrast with
  the surface at 4.5:1. The highlighted row must be clearly distinguishable. Keep the fix
  button's focus outline and the reduced-motion rule.

## 4. Check it

- **No placeholder left.** Go through every `--email-field-*` variable you set, or every
  `DEFAULT_CLASSNAMES` key, and name its source in the product. A value still at the bundled
  default must be one you chose on purpose. Sizes, weights and gaps leak through more often
  than colours do. Check these three by measuring:
  - option text size = the product's menu item size, or else the input's own text size;
  - the error line = the form's existing error text, with the same size, weight, colour and
    gap above it (`mt-1` is 4px, not the bundled 8px);
  - list padding and item shape = the product's menu (shadcn: `p-1` list, `rounded-sm` items).
- If you can run the app and drive a browser, open the list (type `name@`) and trigger a
  suggestion (`name@gmial.com`). Look at both next to an existing dropdown and error, in light
  and dark. Fix what doesn't match.
- If you can't, re-read your mapping against the sources from step 1, part by part.
- In the report, add a short **Design** table: part → what it was matched to (file and token
  or class).

---

## Examples

### Tailwind `@theme` product (the original look in MySharpMind)

Inputs are `rounded-xl border-line text-[16px]`, form errors are `text-[14px] font-medium
text-[#c63b1c]`, links turn coral on hover. The defaults inside `email-field.tsx`:

```tsx
const DEFAULT_CLASSNAMES: EmailFieldClassNames = {
  list: "rounded-xl border border-line bg-white py-1 shadow-[0_8px_24px_rgba(27,31,59,0.12)]",
  option: "px-4 py-2.5 text-[15px] leading-5 text-ink",
  optionActive: "bg-sage",
  local: "text-muted",
  domain: "font-medium",
  hint: "text-[14px] leading-5",
  suggestion: "text-ink",
  error: "font-medium text-[#c63b1c]",
  fix: "font-semibold underline underline-offset-2 hover:text-coral",
};
```

(`DEFAULT_CLASSNAMES` already exists, empty, in the bundled `email-field.tsx`. Fill it in;
a field's own `classNames` prop is merged on top of it.)

### shadcn/ui

Match `DropdownMenuContent` and `CommandItem`, and the `FormDescription` / `FormMessage` text:

```tsx
const DEFAULT_CLASSNAMES: EmailFieldClassNames = {
  list: "rounded-md border bg-popover p-1 text-popover-foreground shadow-md",
  option: "rounded-sm px-2 py-1.5 text-sm",
  optionActive: "bg-accent text-accent-foreground",
  local: "text-muted-foreground",
  domain: "font-medium",
  hint: "text-sm",
  suggestion: "text-muted-foreground",
  error: "font-medium text-destructive",
  fix: "font-medium text-foreground underline underline-offset-4",
};
```

The shadcn tokens already switch under `.dark`, so these classes follow dark mode. Add
`animate-in fade-in-0 zoom-in-95` to `list` only if the project has `tw-animate-css` or
`tailwindcss-animate`. Otherwise leave the CSS file's animation in place.

### MUI

Read the values from the theme, the way MUI's own `Menu` uses them. With CSS variables enabled
(`cssVariables: true` / `CssVarsProvider`), reference them:

```css
:root {
  --email-field-surface: var(--mui-palette-background-paper);
  --email-field-border: var(--mui-palette-divider);
  --email-field-text: var(--mui-palette-text-primary);
  --email-field-muted: var(--mui-palette-text-secondary);
  --email-field-active: var(--mui-palette-action-hover);
  --email-field-error: var(--mui-palette-error-main);
  --email-field-accent: var(--mui-palette-primary-main);
  --email-field-radius: var(--mui-shape-borderRadius);
  --email-field-shadow: var(--mui-shadows-8); /* Menu's elevation */
}
/* Type: MUI's --mui-font-* variables are `font` shorthands, not families. Set
   --email-field-font-size / --email-field-line-height from theme.typography.body1, and
   leave --email-field-font as inherit. */
```

Without CSS variables, write the theme's values into the CSS file, or set the variables from
the theme in a `GlobalStyles` block.
