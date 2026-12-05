# Claims

Every sentence and number meant for the site or the email, with its evidence label and the file that backs it. The same list is in claims.json.

## C1

At a budget of 1e-4 USD per query, ThriftLLM's independence-based estimate PA_indep was on average 0.046 above the realized vote score of the chosen set over 432 test queries of Overruling (95% bootstrap interval 0.027 to 0.067).

- Label: separately implemented local validation
- Evidence: `results/extension-run/summary.json#/per_budget/0.0001/overstatement_indep`; `results/extension-validation.json#/recomputed/overstatement_indep@0.0001`; `results/rerun.json#/matched`
- Display values: 1e-4, 0.046, 432, 95%, 0.027, 0.067

## C2

The 12 models' errors are positively correlated: the mean pairwise phi between their error indicators is 0.640 on 1,728 historical queries.

- Label: separately implemented local validation
- Evidence: `results/extension-run/summary.json#/mechanism_mean_pairwise_error_phi_fit_rows`; `results/extension-validation.json#/checks`
- Display values: 12, 0.640, 1,728

## C3

The control, an empirical estimate PA_emp scored on the same sets with the models' actual joint answers, was 0.008 above realized accuracy at 1e-4 (95% interval -0.010 to 0.029, n = 432).

- Label: separately implemented local validation
- Evidence: `results/extension-run/summary.json#/per_budget/0.0001/overstatement_emp`; `results/extension-validation.json#/recomputed/overstatement_emp@0.0001`
- Display values: 0.008, 1e-4, 95%, -0.010, 0.029, 432

## C4

PA_emp was not shown to be within plus or minus 0.025 of realized accuracy: its upper bounds are 0.029 to 0.037 across the 5 budgets.

- Label: separately implemented local validation
- Evidence: `results/extension-run/summary.json#/per_budget`; `PROTOCOL.md`
- Display values: 0.025, 0.029, 0.037, 5

## C5

Pooled over the 5 budgets, the gap is 0.010 for single models (85 query-budget pairs), 0.023 for sets of 2 or 3 (343 pairs) and 0.046 for sets of 4 or more (1,729 pairs).

- Label: separately implemented local validation
- Evidence: `results/extension-run/summary.json#/pooled_by_set_size_all_budgets`
- Display values: 5, 0.010, 85, 0.023, 2, 3, 343, 0.046, 4, 1,729

## C6

The interval's half-width is 0.0197, within the 0.020 precision floor fixed before the run.

- Label: separately implemented local validation
- Evidence: `results/extension-run/summary.json#/per_budget/0.0001/overstatement_indep`; `PROTOCOL.md`
- Display values: 0.0197, 0.020

## C7

The chosen sets answered 412 of 432 test queries correctly (95.4%), the count the paper's Figure 4a reports for ThriftLLM at 1e-4; the selector here is a reimplementation without the surrogate-greedy branch and adaptive pruning.

- Label: separately implemented local validation
- Evidence: `results/extension-run/summary.json#/per_budget/0.0001/correct_indep_selection`; `BASELINE_FIDELITY.md`; `PROTOCOL.md`
- Display values: 412, 432, 95.4%, 4, 1e-4

## C8

At 1e-4, 7 of 8 clusters have a positive gap, from 0.024 to 0.074.

- Label: separately implemented local validation
- Evidence: `results/extension-run/summary.json#/per_budget/0.0001/by_cluster`
- Display values: 1e-4, 7, 8, 0.024, 0.074

## C9

Selecting with PA_emp instead got 411 of 432 right against 412, at 6.12e-5 against 7.97e-5 USD per query; with 0 to 2 discordant queries per budget, under the floor of 6, the accuracy comparison is inconclusive.

- Label: actual local execution
- Evidence: `results/extension-run/summary.json#/per_budget/0.0001/selection_discordant`; `results/extension-run/summary.json#/per_budget/0.0001/mean_cost_emp_selection`; `PROTOCOL.md`
- Display values: 411, 432, 412, 6.12e-5, 7.97e-5, 0, 2, 6

## C10

The paired Brier score difference at 1e-4, PA_indep minus PA_emp, is 0.0023 (95% interval 0.0005 to 0.0043).

- Label: separately implemented local validation
- Evidence: `results/extension-run/summary.json#/per_budget/0.0001/brier_diff_indep_minus_emp`; `results/extension-validation.json#/recomputed/brier_diff_indep_minus_emp@0.0001`
- Display values: 1e-4, 0.0023, 95%, 0.0005, 0.0043

## C11

On a development slice of 349 historical queries, the authors' code was within the tolerance fixed before the run at 3 of 3 budgets, with 336, 339 and 338 correct, and the cost ordering and adaptive saving reproduced.

- Label: actual local execution
- Evidence: `BASELINE_FIDELITY.md`
- Display values: 349, 3, 336, 339, 338

## C12

A separately written validator passed 16 of 16 checks and rejected 9 of 9 corrupted inputs, and a clean rerun on the same laptop matched per_query.jsonl byte for byte.

- Label: clean rerun
- Evidence: `results/extension-validation.json#/passed`; `results/extension-validation.json#/corruption_tests`; `results/rerun.json#/matched`
- Display values: 16, 9
