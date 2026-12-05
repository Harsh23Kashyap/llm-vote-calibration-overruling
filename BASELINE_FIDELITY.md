# Baseline fidelity: ThriftLLM on Overruling

Sections Reported, Ours and Tolerance were written on 2026-12-01 before any baseline run. Verdict was added after the runs.

## Reported

Source: arXiv 2501.04901v4, Figure 4a (Overruling panel, values read from the TikZ coordinates in exp.tex) and Figure 6. All reported numbers are on the 432 test queries.

| Budget B (USD per query) | ThriftLLM correct of 432 | ThriftLLM cost (1e-5 USD per query) | GreedyLLM correct of 432 | GreedyLLM cost (1e-5 USD per query) |
|---|---|---|---|---|
| 1e-5 | 411 | 0.587 | 409 | 0.702 |
| 5e-5 | 412 | 2.428 | 411 | 4.281 |
| 1e-4 | 412 | 4.483 | 411 | 7.261 |
| 5e-4 | 412 | 24.84 | 412 | 34.17 |
| 1e-3 | 413 | 38.00 | 412 | 47.61 |

Ordering claimed by the paper on this dataset: ThriftLLM accuracy is equal to or above GreedyLLM at every budget, at 16% to 43% lower cost per query. Figure 6 adds that ThriftLLM spends 10% to 40% less than SurGreedyLLM with identical accuracy, because adaptive selection queries a subset of the SurGreedyLLM set and returns the same prediction.

The authors release no output log (exp/OVERRULING_results.txt is 0 bytes) and no per-query predictions, so there is nothing to replay. The baseline is therefore a fresh run of their code on a development slice.

## Ours

- Code: the authors' repository at commit abf5173f725d8f6a2979068a18c481fb7c2a1106, run unmodified from the shared cache through a private driver (private/baseline/run_baseline.py). The driver calls their ThriftLLM.answer once per query, which is the body of their test() loop, so it can keep per-query predictions.
- Settings from run.sh for Overruling: k-means with 8 clusters (random_state 191 from parameters.py), eps 0.1, delta 0.01, percent 1.0, no per-class mode.
- Data: a development slice, not the 432 test queries. The 1,728 historical rows are split by int(sha256(query_raw), 16) % 5: 349 rows (remainder 0) form dev_eval and 1,379 rows form dev_fit. Clusters and success probabilities are fit on dev_fit only. The test file is never read in this stage, so the test split stays unexposed for the sealed extension.
- Seeding: their main.py seeds Python's random module only. The numba Monte Carlo sampler in PredictionAccuracy.py draws from numba's own generator, which that call does not seed. The driver seeds it with a jitted np.random.seed call. This is a setting difference.
- Budgets run: chosen after timing the first run, and listed in the Verdict. The slice size is fixed at 349.
- Environment: Python 3.12, numpy 2.5.5, pandas 3.1.2, scikit-learn 1.9.1, numba 0.68.1, tiktoken 0.14.0 (environment/uv.lock). The paper does not give versions.

## Tolerance

Fixed before running. Because dev_eval is a different sample of 349 queries, the absolute counts are not expected to match Figure 4a. The check is on the ordering and on levels within sampling error.

1. Accuracy level: ThriftLLM accuracy on dev_eval lies within 3 percentage points of the reported 95.14% to 95.60%, that is between 92.1% and 98.6%. At n = 349 and p = 0.95 the binomial standard error is 1.17 points, so 3 points is about 2.6 standard errors.
2. Cost ordering: ThriftLLM mean cost per query is below GreedyLLM's at every budget run.
3. Adaptive saving: ThriftLLM mean cost is at most the mean cost of the SurGreedyLLM set it starts from (exp_cost) at every budget run.
4. Accuracy ordering: ThriftLLM correct count is at least GreedyLLM's minus 2. The reported gaps are 0 to 2 queries of 432, which no slice of this size can resolve, so a reversal of 2 or fewer queries is not counted as a failure.
5. Cost level: ThriftLLM mean cost divided by B lies within 0.15 of the reported ratio at the same budget (0.587, 0.486, 0.448, 0.497, 0.380 from Figure 4a).

Within tolerance means all five checks pass at every budget run. A failure on 2 or 3 is a discrepancy that blocks the extension until explained. A failure on 1, 4 or 5 alone is recorded and examined, and the extension may proceed if the cause is the slice rather than the pipeline.

## Verdict

Filled 2026-12-01 after the runs. Evidence label: actual local execution, development slice only.

Budgets run: 1e-5, 1e-4 and 1e-3 USD per query, ThriftLLM and GreedyLLM at each, numba seed 0. The budgets 5e-5 and 5e-4 were not run (see Unrun below). All 6 runs exited with code 0; each has a gzip receipt and a per-query JSON in private/baseline/runs/.

| B | ThriftLLM correct of 349 | ThriftLLM cost / B | SurGreedyLLM set cost / B | GreedyLLM correct of 349 | GreedyLLM cost / B | Reported ThriftLLM cost / B | Discordant pairs, ThriftLLM right only / GreedyLLM right only |
|---|---|---|---|---|---|---|---|
| 1e-5 | 336 (96.28%) | 0.542 | 0.708 | 337 | 0.725 | 0.587 | 1 / 2 |
| 1e-4 | 339 (97.13%) | 0.431 | 0.777 | 339 | 0.731 | 0.448 | 0 / 0 |
| 1e-3 | 338 (96.85%) | 0.413 | 0.516 | 338 | 0.474 | 0.380 | 0 / 0 |

Checks against the tolerance:

1. Accuracy level: 96.28% to 97.13%, inside 92.1% to 98.6%. Pass at 3 of 3 budgets. At each budget the slice is 1.1 to 1.8 points above the reported test accuracy at the same budget.
2. Cost ordering: ThriftLLM is cheaper than GreedyLLM at 3 of 3 budgets (25%, 41% and 13% lower).
3. Adaptive saving: ThriftLLM spends less than the SurGreedyLLM set it starts from at 3 of 3 budgets (23%, 45% and 20% lower), close to the 10% to 40% the paper states.
4. Accuracy ordering: ThriftLLM is 1 query behind GreedyLLM at 1e-5 and level at 1e-4 and 1e-3. Pass under the 2-query allowance.
5. Cost level: differences from the reported ratios are 0.045, 0.017 and 0.033, all within 0.15.

Verdict: within tolerance at the 3 budgets run. The pipeline reproduces the paper's cost ordering and adaptive saving on this slice. It cannot reproduce or refute the accuracy ordering: across the 3 budgets there are 3 discordant pairs in total, and an exact McNemar test needs at least 6 one-sided pairs to reach p below 0.05. Scaled to 432 test queries that is about 4 expected pairs, so the accuracy ordering cannot be resolved at the paper's own test size either. This is why the sealed extension does not use accuracy as its primary endpoint (PROTOCOL.md, Analysis plan).

Context, not a validation claim: on the same slice, this package's own selector (scripts/run_extension.py, dev mode) scored 339 of 349 at 1e-4, the same count as the authors' ThriftLLM run, at 0.799 of the budget for the full set against 0.777 for their SurGreedyLLM set.

Unrun:

- Budgets 5e-5 and 5e-4 for both methods: `cd <workspace>/toolkit && python3 -m prt heavy -- ./environment/.venv/bin/python ./private/baseline/receipt_run.py ThriftLLM 0.00005 0 thrift_B5e-5_s0` (and the same with Greedy, and with 0.0005).
- The authors' unseeded script on the 432 test queries (Figure 4a at paper scale). Not run, to keep the test split unexposed before the sealed extension; it can run after the extension finishes.
- Run-to-run spread over numba seeds.
