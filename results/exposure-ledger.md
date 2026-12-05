# Exposure ledger

Every look at the Overruling data, by split. The sealed evaluation cohort is the 432 test rows (Queried_OVERRULING_all_models_clean_test.csv).

| Date | Stage | What was looked at | Split | Seen per query |
|---|---|---|---|---|
| 2026-12-01 | Reading | Row and column counts of the train and test answer tables | historical 1,728 and test 432 | Nothing beyond the shape |
| 2026-12-01 | Baseline | Answer value counts per model (pandas value_counts) to find the class labels | historical 1,728 | Label frequencies only, no correctness |
| 2026-12-01 | Baseline | Development split by sha256 of query_raw: dev_fit 1,379 rows, dev_eval 349 rows | historical 1,728 | Row membership only |
| 2026-12-01 | Baseline | Authors' code, ThriftLLM and GreedyLLM, fit on dev_fit and scored on dev_eval | historical 1,728 | Predictions, correctness and cost per dev_eval query |
| 2026-12-01 | Design | This package's runner in dev mode: fit on dev_fit, scored on dev_eval, for the discriminating-power check | historical 1,728 | PA estimates, selected sets and correctness per dev_eval query |
| 2026-12-01, 23:44 | Experimenter | The sealed run (results/extension-run/), after the seal of 23:33:48: fit on all 1,728 historical rows, scored on the 432 test rows at 5 budgets | historical 1,728 and test 432 | PA estimates, selected sets, costs and correctness per test query |
| 2026-12-01, 23:52 | Validator | validate/validate_extension.py re-scored the sealed run's sets from the raw files, after the sealed run | historical 1,728 and test 432 | Recomputed clusters, PA values and vote scores; no design choice changed |
| 2026-12-01, 23:54 | Rerunner | Clean rerun of the sealed runner, unchanged, in private/rerun-1/ | historical 1,728 and test 432 | The same outputs as the sealed run; no design choice changed |

The test file was not opened in the baseline or design stages. Test-split results exist only after the sealed run.
