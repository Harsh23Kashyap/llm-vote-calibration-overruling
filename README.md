# ThriftLLM's independence-based accuracy estimate against realized accuracy on Overruling

This is an independent study of one assumption in ThriftLLM: On Cost-Effective Selection of Large Language Models for Classification Queries (Huang, Shi, Ding, Li, Fei, Lakshmanan and Xiao; PVLDB, DOI 10.14778/3749646.3749702; read at arXiv 2501.04901v4). For each classification query, ThriftLLM picks a set of LLMs under a per-query budget. It scores a candidate set with PA(S), the probability that the set's weighted vote is right, computed as if the models err independently. The paper states this assumption at the opening of Section 3.

- [Live study and interactive explorer](https://harsh23kashyap.github.io/llm-vote-calibration-overruling/)
- [GitHub repository](https://github.com/Harsh23Kashyap/llm-vote-calibration-overruling)

## Question

On Overruling, how far does the independence-based PA(S) sit from the accuracy that the chosen sets reach? The input is the 12 models' stored answers in the authors' repository; no model was queried here.

## Finding

At a budget of 1e-4 USD per query, over all 432 test queries, PA_indep was on average 0.046 above the realized vote score of the chosen set. The 95% percentile bootstrap interval is 0.027 to 0.067 (10,000 resamples of queries, seed 20261201). The 12 models' errors are positively correlated: the mean pairwise phi between their error indicators is 0.640 on the 1,728 historical queries. Under the sealed protocol the decision is "supported".

The control is PA_emp, scored on the same sets with the same clusters and vote weights, but on the historical queries' actual joint answers instead of assuming independence. At 1e-4 it was 0.008 above realized accuracy (95% interval -0.010 to 0.029, n = 432).

The hypothesis also said PA_emp would sit within plus or minus 0.025 of realized accuracy. That part is not shown, because the PA_emp upper bounds are 0.029 to 0.037 across the 5 budgets. Selecting with PA_emp instead of PA_indep got 411 of 432 right against 412, at 6.12e-5 against 7.97e-5 USD per query. With 0 to 2 discordant queries per budget, under the floor of 6, that accuracy comparison is inconclusive.

Pooled over the 5 budgets, the gap is 0.010 for single models (85 query-budget pairs), 0.023 for sets of 2 or 3 (343 pairs) and 0.046 for sets of 4 or more (1,729 pairs). FINDINGS.md has every number with its interval, and CLAIMS.md lists each claim with its evidence label and file.

## What was reproduced, extended and built

- On a development slice of 349 historical queries, the authors' unmodified code was within the tolerance fixed before the run at 3 of 3 budgets (1e-5, 1e-4 and 1e-3 USD per query), with 336, 339 and 338 correct. The cost ordering against GreedyLLM and the adaptive saving reproduced. The accuracy ordering between ThriftLLM and GreedyLLM could not be resolved (3 discordant pairs in total). BASELINE_FIDELITY.md has the details. The authors' code was not run on the 432 test queries.
- src/thrift_calib.py reimplements PA(S) from Sections 2 and 3 of the paper and adds PA_emp. scripts/run_extension.py ran the sealed protocol (PROTOCOL.md) once on the 432 test queries at 5 budgets. No code from the authors' repository is copied.
- validate/validate_extension.py was written separately and imports neither src/thrift_calib.py nor scripts/run_extension.py. It recomputed every reported value from the raw outputs and the data, passed 16 of 16 checks and rejected 9 of 9 corrupted inputs. A clean rerun on the same laptop matched per_query.jsonl byte for byte.
- The site in website/ shows the question, the paper's method, the finding beside its control, and a bench where a reader picks 2 of 5 measured gaps, sees them on one chart and exports the comparison as JSON. website/tools/check_export.py checks an export against the site's data.

## Install

Python 3.12 through uv, CPU only:

```
cd environment
uv sync --python 3.12 --frozen
```

The data comes from the authors' repository, https://github.com/kkhuang81/thriftLLM, at commit abf5173f725d8f6a2979068a18c481fb7c2a1106. That repository has no license, so this release does not include its files. Clone it yourself and check data/OVERRULING against the sha256 values in FEASIBILITY.md. The runner refuses to start if they differ.

scripts/run_extension.py and validate/validate_extension.py read the data directory from the DATA constant near the top of each file, and scripts/with_receipt.py sets the toolkit and tokenizer cache paths. Set them for your machine. scripts/run_extension.py and scripts/with_receipt.py are sealed (results/freeze.json), so changing either one needs an AMENDMENT file.

The runner, its receipt wrapper and the tests import a small integrity module (seal check, write-once files, run receipts) from the research toolkit used to build this package. The toolkit is not part of this release. src/thrift_calib.py and validate/ do not need it.

## Run

- Unit tests (12): `environment/.venv/bin/python -m pytest -q tests`
- Validator on the saved run, writing to a new file so the first result stays as it is: `environment/.venv/bin/python validate/validate_extension.py . --out "$(mktemp -d)/validation.json"`
- Rerun: the runner refuses to reuse results/extension-run/. Copy the sealed files listed in results/freeze.json and results/freeze.json itself into a new directory, run `python -B scripts/run_extension.py --cohort test` there, then compare the two folders with validate/compare_rerun.py (it writes results/rerun.json, so run it on a copy of the package). per_query.jsonl must match byte for byte, and summary.json must match except "seconds".
- Development slice (allowed at any time): `environment/.venv/bin/python scripts/run_extension.py --cohort dev`

## Site

```
cd website
npm ci
npm run build
npm run check
npm run preview
```

`npm run build` writes website/dist/. `npm run check` checks that every shown value equals a claim display value and the rounded run value. `npm run preview` serves on 127.0.0.1. Set SITE_BASE to the path the host serves the site under (default "./") before building.

## Evidence labels

- actual local execution: run on one laptop, first attempt kept.
- separately implemented local validation: recomputed by validate/validate_extension.py, which shares no code with the runner.
- clean rerun: rerun from byte-identical sealed files in a fresh directory, outputs compared.
- locally frozen: PROTOCOL.md, the code and the lockfile were sealed before the test split was opened (results/freeze.json).
- locally QA checked: the last QA run of the site had 41 checks passed and 0 failed (qa/qa-report.json).
- unrun: listed below, not done.

## Limits

- One dataset, Overruling, with 2 classes. The paper's other 9 datasets are not covered. With 2 classes the paper's uniform-error assumption has no effect, so it was not tested.
- The 12 answers are the ones stored in the authors' repository. No answers were collected fresh.
- The selector is not the authors' full ThriftLLM. It leaves out the surrogate-greedy branch and adaptive pruning.
- Query classes come from k-means with 8 clusters, as in the authors' scripts, while the paper's text says DBSCAN.
- The validator does not re-derive which set the PA-greedy rule picks, and it does not recompute per-model costs from token counts and the paper's Table 4 prices.
- The rerun used the same laptop and environment, so the cross-machine tolerance in PROTOCOL.md is untested.
- The precision floor (half-width 0.020) was met by a small margin: the half-width is 0.0197.

Unrun: the authors' code on the 432 test queries at all 5 budgets, baseline budgets 5e-5 and 5e-4 on the development slice, a seed sweep of the authors' sampler, sensitivity to 4 clusters and to DBSCAN, an independent check of the selector and the per-model costs, and a literature search for earlier calibration checks.

## Licenses and credits

- Code written for this package: MIT License (LICENSE).
- Paper: arXiv 2501.04901v4, CC BY-NC-SA 4.0. Reported numbers are cited to it.
- The authors' code and data (https://github.com/kkhuang81/thriftLLM, commit abf5173): no license, so nothing from it is redistributed. results/ holds per-query values computed from the stored answers: set membership, costs, PA values and correctness, with no query text and no model answers.
- Overruling dataset origin: the CaseHOLD repository (https://github.com/reglab/casehold), Apache License 2.0, credited to Zheng, Guha et al., ICAIL 2021.
- Python packages keep their own licenses (environment/uv.lock). DATA_AND_LICENSES.md and THIRD_PARTY_NOTICES.md have the details, including the site's build tools and the Unslop design checklist (CC BY 4.0).

Built by Harsh Kashyap.

An independent study of ThriftLLM: On Cost-Effective Selection of Large Language Models for Classification Queries; not affiliated with or endorsed by its authors.
