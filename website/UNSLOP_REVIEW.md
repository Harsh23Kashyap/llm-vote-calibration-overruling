# Unslop review

Method: Unslop by Damir Sokolovsky (CC BY 4.0, commit 620163e), skills/unslop/SKILL.md and references/signs.md, applied to the built site in website/dist/. The audit was done on the code first, then on screenshots from QA run 1. After the fixes, QA run 2 passed 41 of 41 checks.

## Direction

- Product: a study page that checks whether ThriftLLM's accuracy estimate for a chosen LLM set matches how that set votes on Overruling.
- Character: exact, judicial, a little dry.
- World: a printed law report and a reader's highlighter.
- Moments: the one dot-and-interval chart in the bench, and the highlighter stroke on the headline figure.
- Signature: tally strokes that count the models in a set.

## Audit against the signs list (code pass)

| Group | Finding | Action |
|---|---|---|
| Surfaces and color | No gradients, glows, blobs or glass. One tinted neutral ramp (paper, raised, ink, secondary, muted). | none needed |
| Surfaces and color | Control borders use the rule colour at 3.2 to 3.9 to 1 instead of a 6 to 10% hairline. | kept on purpose: form controls need 3 to 1 for WCAG 1.4.11; card and section borders stay at 10% |
| Surfaces and color | Accent appears on the hero figure, the C1 figure in the study section and the 2 picked chart rows. | kept: once per screen, always marking the measurement in question |
| Type | Headings 400 (h1, h2) and 600 (h3); no tracked uppercase, no italic, no negative tracking. | none needed |
| Type | Numbers have mixed precision: 0.046, 0.0197, 0.0023, 6.12e-5. | kept: each is the claim's own display value; all gap values use 3 decimals |
| Icons | No emoji; the only glyphs are the tally strokes, one inline SVG style at one stroke width. | none needed |
| Spacing | Margins, paddings and gaps are 4px steps; the hero's minimum height subtracts the 69px masthead (44 + 2 x 12 + 1). | none needed |
| Copy | No exclamation marks, no greeting, no hype words, no trailing periods on headings or buttons. The headline names ThriftLLM and its estimate. | none needed |
| Copy | The hero sentence carried a hedge word before "voted". | removed in the humanizer pass |
| Components | Claim ids are quiet mono text, not pills. No badges. | none needed |
| Landing | Asymmetric split at desktop (7 to 5), one primary action, nav as plain links. | none needed |
| Motion | Only the user-started set-size steps; transitions name background-color and color; press scales to 0.98; nothing loops. | none needed |
| Template look | Warm paper and a serif sit near the "cream, serif, terracotta" default. | kept: the paper tint and the book face come from the law-report world, and the accent is a highlighter, not terracotta |

## Screenshot review (QA run 1)

3 images were opened, each a montage of crops from one QA screenshot: desktop-home.png (first screen and bench), tablet-text-200.png and phone-text-250.png. The montages are in qa/review-run-1/.

| Seen | Problem | Fix |
|---|---|---|
| Evidence paths in the cards, 200% text | `hyphens: auto` split file paths ("over-statement_indep", "rerun.j-son"), which changes what a reader would copy | paths use `hyphens: none` and break after "/", "#", "_", "." and "@" |
| Headline and body, 200% text | frequent hyphenation, including "ac-curacy" in the h1 | headings break only an overlong word; body text hyphenates only words of 10 letters or more |
| Phone, 250% text | the page was 38,607 px tall, and Chrome's full-page capture repeated the top of the page after 16,384 px, so the screenshot did not read as one page | visible copy cut from 1,412 to 584 words, detail moved into the closed disclosures, masthead links hidden on phones; the run 2 screenshot is 15,771 px |
| Bench cards | the setting appeared twice per card, and the full claim text and paths sat inline | one setting line under the title; claim text and paths in an "Evidence" disclosure per card |
| Chart value column, desktop | "(-0.010 to 0.029)" wrapped inside a narrow column | wider value column |
| Tally strokes, enlarged text | the strokes stayed 16 px tall while text grew, and read as stray marks | the SVG height is 1em |
| Bench status | "Saved results loaded" sat at body size above the selects | muted 14 px status line |

Found in code during the same pass: the primary button's focus ring used the button's own text colour, invisible on the paper, so every focus ring now uses ink; and the reduced-motion path left Play visible because `.button { display: inline-flex }` overrode `[hidden]` (the one failure in QA run 1), fixed with `[hidden] { display: none !important; }`.

## After the fixes

No further screenshots were opened (limit of 3). The fixed build was checked by a DOM probe at the 3 QA sizes (no page overflow, no squeezed text, no overlapping axis labels; page heights 3,932, 7,998 and 15,771 px) and by QA run 2: 41 passed, 0 failed, Lighthouse localhost lab 100 for performance and accessibility on mobile and desktop, CLS 0.

Not changed, suggested for a later pass: the desktop headline is capped at 22ch and runs to 3 or 4 lines; 26ch would set it in 3.
