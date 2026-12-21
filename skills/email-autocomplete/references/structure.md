# Fitting the project's structure and conventions

The result should read as if the project's own developers wrote it. A reviewer scanning the
diff shouldn't find a file in an odd place, a naming style the project doesn't use, a second
API client, or formatting that fights the rest of the codebase.

The bundled files are **content, not layout**. Their names, folders, export style, CSS
approach, the way they're split and their comment density can all change. What has to survive
is the behaviour: the matching rules, the timings, the submit gates, the "unknown means ok"
semantics.

Contents
- 1. Read the conventions
- 2. Decide the layout (the plan)
- 3. Write in the project's style
- 4. Wire into what the project already has
- Examples: Koonei monorepo (MySharpMind), component folders, feature folders, NestJS, tRPC

---

## 1. Read the conventions

The finder prints a **Conventions** block per app or package:
- where components, hooks and lib code live, and how files are named;
- folder-per-component layouts, named vs default exports, barrels, path aliases;
- quotes, semicolons and indentation, CSS approach, server route naming;
- the data layer (tRPC, TanStack Query, an API helper), an env module, tests, stories, the formatter.

Then open two or three files that are closest to what you're adding:
- the component nearest in kind to `EmailField`, such as another form input or a combobox;
- an existing hook;
- an existing server route;
- the file that mounts routes.

Copy their shape: imports, props typing, export style, where comments go. In a monorepo,
**each app has its own conventions**. Read them per app.

## 2. Decide the layout (the plan)

Before copying anything, write down where each piece goes and what it's called. Put it in your
notes, and later in the report. Follow the first rule that matches:

| Piece | Goes where |
|---|---|
| shared rules (email.ts, email-tlds.ts) | the package or folder that web and server code both import (`packages/shared/src/`, `src/shared/lib/`, `lib/`, `utils/`) |
| hook | the project's hooks folder (`hooks/`, `lib/hooks/`, `src/hooks/`); if hooks sit next to the component that uses them, next to EmailField |
| EmailField and EmailHint | the folder for shared, app-specific components (`components/`, `components/forms/`, `src/shared/ui/`). Avoid shadcn's `components/ui/` unless the project already keeps its own components there, because the shadcn CLI regenerates that folder |
| styles | global CSS appended (default); `EmailField.module.css` in a CSS-modules project; styled components in a styled-components project; utilities in `DEFAULT_CLASSNAMES` in a Tailwind-utility project |
| server check | next to the existing routes, named like them (`email.routes.ts`, `email.controller.ts`, `app/api/email/domain-check/route.ts`), mounted where they're mounted |
| messages | the project's i18n layout (`messages/en.json`, or `messages/en/emailCheck.json` plus a namespace list) |
| tests | colocated or in `__tests__/`, with the project's suffix (`.test.ts` / `.spec.ts`) and runner |

**File names follow the project.** In a kebab-case project use `email-field.tsx`. In a
PascalCase one use `EmailField.tsx`. In a folder-per-component project use
`EmailField/EmailField.tsx` plus `EmailField/index.ts`, and a story and test if its siblings
have them. Hooks follow the hook files (`use-email-check.ts` or `useEmailCheck.ts`).
Identifiers keep their React names: `EmailField`, `useEmailCheck`.

**Splitting and merging.** If the project keeps a component and its hint together, merge
EmailHint into the EmailField file. If it puts types in `types.ts` beside components, move the
exported interfaces there. Don't split a file just because the bundle ships it as two.

## 3. Write in the project's style

- **Formatting.** Use the project's formatter if it can run (`prettier --write <files>`,
  `biome format --write <files>`, or the project's `format` script on just your files). If it
  can't, match by hand: quotes, semicolons, indent, trailing commas, line width.
- **Exports.** Named or default, as the neighbouring files do. If the folder has a barrel
  (`components/index.ts`, `hooks/index.ts`), add the new exports to it. In a package with an
  `exports` map, add an entry if that's how its other modules are exposed.
- **Imports.** Use the project's alias (`@/`, `~/`, `#/`) the way the neighbours do, and the
  same React import style (`import * as React` vs named imports). Keep the same import order
  the linter enforces.
- **Types.** `type` vs `interface`, `function` vs arrow components, and how props are typed
  (`React.ComponentProps<"input">` vs an explicit interface). Follow the neighbours.
- **"use client".** Next.js App Router files that use hooks need it. Elsewhere, follow what
  the project does.
- **Comments.** The bundled files explain their non-obvious choices in comments. Keep the
  ones that prevent regressions: mousedown not click, only a definite "no" blocks, the domain
  not the address, the timings. Trim the rest to the project's level of commenting, in its
  voice.
- **Lint rules.** If the linter can run, run it on your files. Otherwise read its config for
  rules your code might break: import order, nested ternaries, `react/function-component-definition`.

## 4. Wire into what the project already has

- **Its API client.** If the web app talks to its backend through a helper (`lib/api.ts`, an
  axios or ky instance, a fetch wrapper with the base URL and error handling), call the domain
  check through it. Don't make `fetch` calls with a second base URL. Keep the behaviour: a
  4-second timeout and "unknown" on any failure.
- **Its env handling.** If env vars go through a validated module (`env.ts`, `@t3-oss/env`),
  read the API base from it, and add a new variable there rather than reading `process.env`
  directly. Use the framework's public prefix (`NEXT_PUBLIC_`, `VITE_`).
- **Its server patterns.** Use the project's rate limiter, client-IP helper, logger and error
  responses. Mount the route in the same file and style as the other public routes. If the
  project documents its API (an OpenAPI spec, a routes list in a README), add the endpoint.
- **Its data layer, where it's the only way the client talks to the server.**
  - *tRPC:* add a public `email.domainCheck` query to the app router. Call it from the hook
    with the project's vanilla client or `utils.email.domainCheck.fetch` if one is exposed. If
    the hook can't reach a client outside React Query, a small REST route is still fine.
  - *GraphQL:* a public query, or a REST route if the schema is generated elsewhere.
- **Its i18n and its namespaces list**, as covered in SKILL.md.

---

## Examples

### Koonei monorepo (MySharpMind, fated-cards, song-builder)

Kebab-case files, named exports, double quotes and semicolons, `@/*` per app, Hono routes
named `*.routes.ts`, next-intl with one JSON file per namespace:

```
packages/shared/src/email.ts, email-tlds.ts        ← export * from "./email" in src/index.ts
apps/web/lib/use-email-check.ts                     ← hooks live in lib/ here
apps/web/components/email-field.tsx, email-hint.tsx
apps/web/app/globals.css                            ← CSS appended
apps/web/messages/{en,it,fr}/emailCheck.json        ← plus "emailCheck" in i18n/namespaces.ts
apps/api/src/lib/email-domain.ts
apps/api/src/routes/email.routes.ts                 ← routes.route("/email", emailRoutes) in routes/index.ts,
                                                      using lib/rate-limit.ts and lib/client-ip.ts
```

### Component folders (PascalCase, CSS modules, stories)

```
src/components/EmailField/EmailField.tsx
src/components/EmailField/EmailField.module.css     ← email-field.css converted: .list, .option, … via styles.*
src/components/EmailField/EmailHint.tsx
src/components/EmailField/index.ts                  ← export { EmailField } from "./EmailField";
src/components/EmailField/EmailField.stories.tsx    ← if sibling components have stories
src/hooks/useEmailCheck.ts
src/utils/email/index.ts, emailTlds.ts
```

When converting to CSS modules, keep the `:root` variables in the global stylesheet, so the
design mapping stays in one place. Selectors like `[aria-selected="true"]` work unchanged
inside a module.

### Feature folders (feature-sliced or `src/features/*`)

Shared, cross-feature pieces go in the shared layer, not in one feature:

```
src/shared/lib/email/index.ts, email-tlds.ts
src/shared/ui/email-field/email-field.tsx, email-hint.tsx, use-email-check.ts, index.ts
src/features/auth/…                                  ← only the call sites change here
```

### NestJS backend

A small module, not a bare router:

```
src/email/email.module.ts        ← registered in AppModule
src/email/email.controller.ts    ← @Controller("email") @Get("domain-check"), @Public() if the app has a global auth guard
src/email/email.service.ts       ← checkEmailDomain() from email-domain.ts as an injectable method
```

Validate the `domain` query with the project's DTO and pipe pattern. Rate-limit with
`@nestjs/throttler` if it's installed (`@Throttle({ default: { limit: 40, ttl: 600_000 } })`).

### tRPC (e.g. create-t3-app)

```
src/server/api/routers/email.ts   ← emailRouter = createTRPCRouter({ domainCheck: publicProcedure.input(z.object({ domain: z.string() })).query(...) })
src/server/api/root.ts            ← email: emailRouter
```

Keep `checkEmailDomain` in a server-only lib file and call it from the procedure. The env
module is `src/env.js`, so read the base URL from there if the hook needs one.
