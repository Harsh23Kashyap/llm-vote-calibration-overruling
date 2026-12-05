# UI spec: ThriftLLM calibration check

Written before any markup. Every number on the site comes from claims.json; structural numbers (citations, licence versions) are listed in claims-allow.txt.

## Audience and job

Readers who know cost-aware LLM selection, starting with the paper's authors. In one screen they should learn the question, what the paper showed, what we measured on Overruling with its denominator, and the control. Below that they can read the paper half (aim, method, what we reproduced) and our half (the extension, its result, what failed), then use one bench to compare two measured gaps and download the pair as a checked record.

## Direction

- Product: a study page that checks whether ThriftLLM's accuracy estimate for a chosen set of LLMs matches how that set votes on Overruling, a law dataset.
- Character: exact, judicial, a little dry.
- World: a printed law report and a reader's highlighter. Overruling is a law dataset, so the page borrows the report's book face, its headnote-before-opinion order and warm paper.
- Moments: the one chart of gaps on a shared scale, and the highlighter stroke on the figure that matters.
- Signature: tally strokes that count the models in a set (1 stroke for a single model, 2 or 3, 4 and more, 12 for the full roster). Used only where a number of models is named.

## Type pairing

- Headings and text: a Century family first, as in court briefs (`"Century Schoolbook", "New Century Schoolbook", "TeX Gyre Schola"`), then `Palatino, "Palatino Linotype", "Book Antiqua", Georgia, serif`. This laptop has no Century face, so screenshots show Palatino.
- Figures, claim ids and evidence paths: `Menlo, "SF Mono", Consolas, monospace` with tabular figures.
- Weights 400 and 600 only. Sentence case everywhere, no tracked uppercase, no italic for emphasis.
- Scale on a 16px base: 14, 16, 18, 22, 28, 36. Body line height 1.6 (serif), headings 1.2. Reading column capped at 68ch.

## Palette with contrast

Measured with `python3 -m prt contrast website/palette.json`; every pair is declared there for light and dark.

| Role | Light | Dark | Use |
|---|---|---|---|
| Paper | #fbf8f1 | #1a1813 | page background |
| Raised | #f2ede1 | #24211a | bench and record card |
| Ink | #1f1d18 | #ece6d6 | primary text, chart marks for PA_indep |
| Secondary | #4b463c | #c6bea9 | secondary text, PA_emp marks |
| Muted | #645e52 | #a8a08c | captions, axis labels |
| Rule | #8a8374 | #7c7565 | control borders and chart reference lines (3:1 or more) |
| Highlighter (accent) | #d9ee6e | #d9ee6e | selection band and the headline figure, always with ink #1f1d18 on it |

The accent is a lime highlighter. It never carries text colour itself and never sits behind light text. Focus rings use ink, 3px.

## Spacing

4px grid. Steps used: 4, 8, 12, 16, 24, 32, 48, 64. Inside a group 8 to 16, between sections 48 to 64. Controls are at least 44px tall. Card padding 24, page edges 24 (phone 16).

## Layout archetype

Law report headnote split. First screen: on the left the question, what the paper showed, the finding with its denominator, the control and one action; on the right a saved comparison record (single models against sets of 4 or more, pooled over the 5 budgets) that the action opens in the bench. Then the paper half, our half, the bench, and disclosures. On phones and at 200% and 250% text everything stacks in reading order.

Copy budget: the QA takes full-page screenshots, and Chrome repeats content past 16,384 px, so the page at 250% text on a 390 px phone has to stay under that height. The visible copy is held to about 600 words; longer method, protocol and reproduction text sits in the closed disclosures. Phones also drop the section links in the masthead and use body line height 1.5.

## Signature visualisation

One measured chart: each measured gap (estimate minus realized vote score) as a dot on one shared horizontal scale, with its 95% interval as a line where the run reported one. Two panels, each titled with its setting: "At 1e-4 USD per query, 432 test queries" (PA_indep, PA_emp) and "Pooled over the 5 budgets" (single models, sets of 2 or 3, sets of 4 or more, each row prefixed by its tally strokes). A rule at 0 and a dashed rule at the 0.025 practical margin. The two measurements chosen in the bench get the highlighter band; the rest stay in ink and secondary.

## Control states

- Selects: rule border, ink text; focus 3px ink outline; disabled not used.
- Buttons: primary is ink with paper text; secondary is paper with rule border. Hover is a one-step surface change (inside `@media (hover: hover)`); press scales to 0.98.
- Bench: loading shows the status line with `aria-busy="true"`; a failed load shows the explained error with Retry; an empty pair cannot happen because both selects always hold a value.
- Playback: Play, Pause, a status line that reads playing, paused or done.

## Motion

Only the user-started step-through of the 3 set-size rows: 1 step per 1.2 s, finite, pausable, paused when the tab is hidden. Under reduced motion the Play button is hidden and the last step is shown. Colour transitions 120 ms ease-out; nothing animates layout.

## Copy tone

Plain and specific, like a careful bench memo. Each claim sits under a heading that names its own setting. Numbers carry denominators. Headings and labels end without a period. No hype, no exclamation marks.

## References used

1. Supreme Court of the United States, Rule 33.1, which sets booklet-format briefs in a Century family typeface. Decision: the text stack starts with Century Schoolbook.
2. Matthew Butterick, Practical Typography, on line length (about 45 to 90 characters) and on avoiding all caps for emphasis. Decision: 68ch column, sentence-case labels.
3. William S. Cleveland and Robert McGill, "Graphical Perception", Journal of the American Statistical Association, 1984: position on a common scale is judged more accurately than length or area. Decision: one dot-and-interval chart on a shared scale instead of bars.
4. Unslop by Damir Sokolovsky (CC BY 4.0, commit 620163e) and its signs list. Decision: quiet chrome, one accent used on the selection and the headline figure only, and the screenshot review in UNSLOP_REVIEW.md.
