# Design standard (steps 3a, 3b and 4)

The design step used to say "tasteful animations" and "must not look AI-generated" and nothing else, so the design tool filled the gaps with its defaults: a clean, flat template identical to every other AI landing page (example: Slow Chi, Dec 2026).

This file has two layers:

- **Part A, mandatory standards.** The same for every product, measurable, checked automatically in the quality gate. They stop a design from being hard to read, slow or broken.
- **Part B, style toolkits.** One per art direction, chosen per product in step 3a. They decide the look, so two products from the factory don't end up with the same face.

A funnel that looks great but loads slowly or distracts at the quiz loses money. When a toolkit effect conflicts with a mandatory standard, the standard wins.

---

## Part A — Mandatory standards (every product)

### A1. Design tokens
All values live in `tokens.json` and as CSS variables in one `:root` block. The design uses no value outside them.
- **Type:** display font + text font (with the reason), at most 2 families and 4 weights. Fluid scale with `clamp()`: display, h1, h2, h3, body, small, caption.
- **Spacing:** 4px base: 4 8 12 16 24 32 48 64 96 128. Section padding 96-128px desktop, 64px mobile.
- **Radius:** small (inputs, chips), medium (cards), large (hero media, modals), full (pills). Same values everywhere.
- **Borders:** 1px hairlines in the text colour at 8-12% opacity, not flat grey.
- **Elevation:** 3 levels of layered shadows tinted with the brand colour, never plain black. Example level 2: `0 1px 2px rgb(<brand> / .06), 0 12px 32px -12px rgb(<brand> / .22)`.
- **Colour:** neutrals tinted toward the brand hue (no pure #000, #fff, #ccc), primary, accent, success, warning, error. No flat backgrounds: a grain layer (SVG noise, opacity .03-.05) and, where it helps, an almost invisible warm radial gradient.
- **Primary button:** shadow tinted with the button's own colour (never grey), a 1px inner highlight on top; a tone-on-tone gradient is optional. A flat button is fine when contrast with the background is strong (Daily Stronger).
- **Motion:** `fast 150ms`, `base 250ms`, `slow 450ms`, `reveal 700ms`; easing `out: cubic-bezier(.16,1,.3,1)`, `in-out: cubic-bezier(.65,0,.35,1)`.

### A2. Readability and accessibility (WCAG 2.2 AA)
- Body text ≥ 16px mobile, ≥ 17px desktop; ≥ 18px on both for audiences 45+. Labels in widgets and footers ≥ 14px. Text inside an app mockup (a phone screen shown as illustration) is exempt. Line height 1.5-1.65 for body, max line length 65ch.
- Contrast ≥ 4.5:1 for body text and ≥ 3:1 for large text and UI borders that carry meaning. On gradient buttons check the lightest stop (white on #C35A31 is only 4.35:1); on text over photos check by eye or on the photo's colour, because automatic checks can't see the image.
- Touch targets ≥ 44×44px; visible focus state on every interactive element.
- Headings: heavy grotesk display ≥ 64px may go to letter-spacing -0.06em and line height 0.92; serif display to -0.03em and 1.0. Always checked in the longest launch language (DE and IT run 30-40% longer than EN) and with accented capitals (È, À).

### A3. Performance (mobile, mid-range phone, 4G)
- LCP < 2.5 s, CLS < 0.1, INP < 200 ms. Lighthouse mobile performance ≥ 85 on landing and quiz.
- Hero image AVIF/WebP, sized, preloaded; `font-display: swap`.
- At most one animation library (Motion One or GSAP core), loaded after first paint. No WebGL, no video backgrounds on the funnel.
- `backdrop-filter` only on small elements (header, chips), never on large sections.

### A4. Motion safety
- Animate only `transform` and `opacity`; nothing shifts layout.
- Everything wrapped in `@media (prefers-reduced-motion: no-preference)`.
- Mouse effects (magnetic buttons, spotlight borders, hover glare) only behind `@media (hover: hover) and (pointer: fine)`; on touch the element is static.
- Nothing delays or hides the CTA: the hero headline and hero image (the LCP element) never start at opacity 0 (they may only move or scale in), and the CTA is fully visible within 500 ms. No scroll-jacking; no motion that loops forever next to text.

### A5. Motion by screen
Motion follows what the screen has to do.

| Screen | Job | Motion |
|---|---|---|
| Landing hero | stop the scroll, build trust | staggered reveal of headline, subline, CTA, media (`reveal`, 60-100ms stagger); one signature motion moment |
| Landing sections | keep them scrolling | scroll-reveal once per element (fade + 16-24px rise); counters count up once if the page has numbers |
| Quiz / onboarding | answer fast | screen change at `base`; animated progress bar; selected option scales to 1.02 with a check; no delays, no scroll effects |
| Analysis / loading | build perceived value | the richest moment of the funnel: progress ring or bar, steps ticking one by one, social-proof cards fading in, 3-6 s |
| Result + paywall | decide | short build-up before the result; recommended plan one elevation level higher with a badge; sticky CTA on mobile |
| Upsells | yes or no in one look | one emphasis animation on the price, nothing else moving |
| Member area | use the product | skeleton loaders, optimistic UI, toasts, real AI progress states, `fast` micro-interactions |

### A6. Conversion components
The funnel structure is the competitor's and is not changed. These components are styled to the toolkit when the competitor has them or when the MVP adds them:
- one primary CTA per screen on the funnel (a secondary link is fine, a second button is not);
- landing header: logo, language selector, at most one CTA; no menu links that lead away from the funnel;
- FAQ as an accordion with smooth height transition, placed before the final CTA;
- final CTA banner before the footer;
- sticky CTA on mobile from the second screen height of the landing;
- reviews or press as a marquee or a grid (demo content, as in step 2).

### A7. Mobile first
Design 390 first, then 1440. Every grid collapses to one tidy column. Nothing horizontal-scrolls except an intended marquee or carousel.

---

## Part B — Art direction and style toolkits

### B1. Choosing the direction (step 3a, in the name card)
Claude picks the direction from audience and niche and proposes it as the second question in the step 3a name card, recommended option first. Each product also gets ONE **signature element** (written in `03_brand.md`), used on every page and, where possible, as the hero's motion moment. Without it the design is a template.

| Direction | Fits |
|---|---|
| Calm premium | wellness, 45+, sleep, mindfulness, gentle fitness |
| Bold product | AI tools, productivity, utilities, tech-savvy 18-40 |
| Warm playful | pets, family, hobbies, kids, food |
| Clinical trust | health-adjacent, money, security, legal |
| Editorial | astrology, spirituality, personal stories, culture |

### B2. Composition (all directions)
Taken from Daily Stronger, our best-looking app. These apply to every product.
- **Scale contrast:** the hero headline is at least 4× the lead text on desktop and at most 6 words per line block. Section headlines are short (3-6 words).
- **Mobile hero:** text and CTA above, photo below; never text on the person.
- **Photography leads.** Hero is a full-bleed photo (edge to edge) or a split with the product; images come from the product's photo brief (3b), one recurring character, one light, one wardrobe colour. Never mixed stock faces.
- **Every section a different composition.** Two consecutive sections never share a layout. Choose from: full-bleed hero with text on the photo · interactive feature list that switches a phone mockup · edge-to-edge photo mosaic with product widgets on top · horizontal carousel whose cards bleed off the screen edge (overflow-x) · one tall card beside two wide ones · full-bleed photo with a single panel · editorial pull quote · FAQ · final CTA.
- **No symmetric identical grids** (2×2 or 3 columns of the same card) for features, services or practices.
- **Overlays on photos only show the product:** real UI or data (today's plan, a progress ring, a streak). Never decorative pills, quotes or white boxes laid on a photo.
- **No "4 icons + text" strip.** Use a slow typographic marquee, a short high-impact quote, or a hairline row with labels aligned to the edges.
- **Optional, max one per page:** one controlled imperfection (an image overlapping into the next section, or a photo rotated 1-1.5° in an editorial context). Never on UI, never on the paywall.

### B3. Toolkits
The chosen toolkit is copied into PROMPT.md. Font pairs are examples: don't reuse the same pair on two products in a row.

**Calm premium**
- Palette: warm light neutrals, one deep natural colour, one warm accent for CTAs. Light mode.
- Type: soft serif or humanist display (Fraunces, Newsreader, Gloock) at poster scale + friendly sans text (Figtree, Hanken Grotesk, Instrument Sans) at 18-19px. House reference: Biblova.
- Surfaces: large photography with generous radius, layered tinted shadows, subtle paper grain (SVG noise, opacity .03).
- Layout: wide margins, asymmetric hero with the image larger than the text column, few elements per screen.
- Motion: slow fades and rises (`slow`/`reveal`), a "breathing" signature (slow scale 1 → 1.04 → 1, 6-8 s) on one decorative element only.
- Avoid: dark mode, glass, neon, bento grids, fast springy motion.

**Bold product**
- Palette: dark-first (#070709-#0a0a0c, never #000) with surfaces #111-#16161a, one luminous accent (neon or metallic), optional light mode.
- House reference: Daily Stronger (Archivo Bold display, tracking -0.06em, full-bleed cinematic photos, product widgets on photos).
- Type: Archivo, Space Grotesk, Syne, Clash Display, Plus Jakarta Sans or Outfit for display; Geist, Satoshi, DM Sans or Inter for text; Geist Mono or JetBrains Mono for badges and numbers. H1 `clamp(3rem, 6vw, 5.5rem)`, tracking -0.03em, line height 1.05 (A2 limits).
- Surfaces: Liquid glass on small elements (header, badges, floating cards): semi-transparent fill, 1px outer border rgba(255,255,255,.1), top inner highlight, grain overlay .03. Bento grid for features, asymmetric, radius 24px. Ambient lighting: blurred radial gradients slowly moving behind the hero (static on mobile).
- Micro-typography: monospace labels for numbers and steps (`01 / ...`, `15 MIN`) are allowed in this toolkit and in Editorial only.
- Details: border beam or spotlight border on the main card and CTA (desktop only, A4), subtle text gradient on the H1 (white → silver), word-by-word or blur-to-clear reveal on the H1.
- Components: floating island header (pill, glass, shrinks on scroll); hero badge above the title; product visual in the hero (UI mock in perspective or a live demo of the AI tool); pricing toggle monthly/annual only if the competitor sells both.
- Motion: scroll-driven scale and opacity, sticky stacking cards for "how it works", magnetic CTA and glare on hover (desktop only), infinite marquee with edge fade (`mask-image`) that pauses on hover.
- Avoid: these effects on the quiz and the paywall (A5 rules apply there), large glass sections (A3).

**Warm playful**
- Palette: light warm base, 2 saturated accents, coloured shadows.
- Type: rounded display (Bricolage Grotesque, Baloo 2, Nunito) + clean text (DM Sans, Figtree).
- Surfaces: big radii, sticker-like badges, illustrated details or a mascot as signature.
- Motion: springy (overshoot easing), small bounces on selection, confetti only on the result screen.
- Avoid: dark mode, thin serif type, minimal grey layouts.

**Clinical trust**
- Palette: cool whites, one trustworthy blue or teal, green for positive states.
- Type: precise sans (IBM Plex Sans, Public Sans, Manrope) + tabular numbers.
- Surfaces: crisp cards, thin borders, data visuals (charts, scores), badges and guarantees close to the CTA.
- Motion: restrained: counters, chart draws, progress; nothing decorative.
- Avoid: playful shapes, heavy gradients, glass.

**Editorial**
- Palette: deep or ink colours, paper tones, one metallic or jewel accent.
- Type: expressive serif display (Playfair Display, Cormorant, DM Serif Display) + neutral sans text.
- Surfaces: strong grid, big type as image, texture, image-led sections, card illustrations.
- Motion: text reveals line by line, slow image parallax (max 8%), page-turn feel on the quiz.
- Avoid: bento, neon, tech badges.

### B4. Patterns that make a design look AI-generated
Avoid unless the brand file says why; at most 2 per page:
- serif headline with one italic word in a second colour on every section;
- a small eyebrow label above every heading;
- a row of 4 big numbers with tiny captions;
- sections alternating between two pastel backgrounds;
- three identical feature cards with an icon on top;
- pill chips used as decoration;
- gradient blobs or glass by default (outside Bold product);
- emoji as icons;
- body text at 12-14px in light grey;
- every image a stock "smiling person in a bright living room";
- decorative pills or white text boxes laid over the hero photo;
- a strip of 4 thin icons with a short label each;
- a symmetric grid of identical cards (eyebrow, title, text, photo on the right);
- portraits in an arch-shaped mask;
- cream background + dark grey text + terracotta button as the whole palette;
- monospace "01 / LABEL" micro-labels outside the Bold product and Editorial toolkits.

The separate `ai-design-patterns-review` skill checks the same list page by page.

---

## Quality gate and approval (step 4, when the HTML is back)

**1. Automatic gate (Part A only).** Claude screenshots every screen at 1440 and 390 with Playwright, records a short video of hero, quiz, analysis screen and paywall (Figma can't show motion), runs Lighthouse mobile on landing and quiz, and checks A1-A7, B2 and B4. Claude fixes every fail itself in the HTML, without asking, and lists the fixes in one line each.

**2. Approval card (style).** Then one click card, with the screenshots and the video:
"Design ready. How do we continue?" → Approve, go to build (Recommended) / I want changes (type them in "Something else") / Redo with another art direction.
- Small changes (colours, spacing, copy, one component) Claude makes directly in the HTML, no ChatGPT round.
- "Redo with another direction" is the only case that goes back to the design tool, with a new prompt ready to paste and the new toolkit.
- **Maximum 2 rounds.** On the third card the options become: Go to build, open changes become enrichment items (Recommended) / Send to Amit to decide. The loop always ends.

**3. Record.** The gate results, the video link and the number of approval rounds go into `04_copy_and_screens_en.md` and `00_status.md` ("Design rounds: N"). After a few products, rounds per product show whether the prompt and toolkits work.
