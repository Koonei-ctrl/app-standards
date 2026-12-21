# ad-edit part: graphics = the product's real UI, animated

Part of the ad-edit skill. Scripts: `~/.claude/skills/ad-edit/scripts/`, templates: `assets/templates/`.

## 3. Graphics = the product's real UI, animated
- Build every graphic as **HTML/CSS using the brand file**: real fonts, card radius, shadows, components copied from the product's real screens. The brief's colours are accents; the product's own look wins. If they clash badly, show both in one frame and ask.
- Animate with CSS keyframes (spring easing `cubic-bezier(.34,1.56,.64,1)`, 180–320 ms pops, 60–90 ms stagger). Render with `py -3 scripts/render_html.py page.html out.mp4 --dur S [--alpha]` (Playwright + local Chrome, seeks every animation per frame, so the timing is exact). `--alpha` gives a ProRes 4444 overlay for over-b-roll elements.
- Place UI on a **phone mockup or a floating card** over blurred b-roll for "app" moments; use full-screen paper-coloured UI for puzzle/question moments, like the product itself.
- Numbers count up, bars fill with easing, the key item takes the highlight colour, the warning item pulses in the accent colour. Nothing sits static for more than 1 s.
- Templates: `assets/templates/` (generic pieces; a client's own product-UI screens are built per client from its real screens). Copy one, edit its text/timing and keep its classes.

## Template catalog (copy, edit the constants at the top of the script, keep the classes)
All render with `render_html.py <file> <out> --dur S [--alpha]`. Emoji are Apple PNGs in `assets/emoji/` (get more with `scripts/fetch_emoji.py <slug>_<code>`); never system emoji.

| Template | Use for | Type | Dur |
|---|---|---|---|
| `hook_text.html` | **opening text hook**: words slam in on the voice, key word highlighted, emoji last | alpha | 2.6 |
| `before_after.html` | before vs after split with wipe and counting values | full | 3.4 |
| `stat_counter.html` | big number counting up ("250.000+ people...") | alpha | 2.8 |
| `comment_bubble.html` | social-proof comments stacking, stars, likes. **Approved real review text only**, never invented quotes shown as genuine | alpha | 3.6 |
| `notification.html` | push notification drops ("your result is ready") with the brand logo | alpha | 3.2 |
| `progress_chart.html` | progress line chart drawing, delta % | full | 3.4 |
| `emoji_burst.html` | 1-1.5 s reaction burst on a punchline (pair with a pop SFX) | alpha | 1.6 |

Timings in each template are in seconds from the clip start: set them from the real voice word times so pops land on the words.
