# Protocol: is ThriftLLM's independence-based correctness probability calibrated on Overruling?

Registered 2026-12-01. Paper: arXiv 2501.04901v4. Development work used only the historical split.

## Status at registration

UNRUN on the evaluation cohort. Locally frozen: this file, the runner, its helper module, the tests and the lockfiles are hashed in results/freeze.json by `python3 -m prt seal`. Results/exposure-ledger.md lists every look at the data before the seal; the test file was not opened.

## Question

ThriftLLM chooses LLM sets by their correctness probability PA(S), computed as if the models erred independently. On Overruling, does PA(S) match how often the chosen sets' weighted votes are right on held-out queries?

## Hypothesis

The 12 models' errors on Overruling are positively correlated, so PA(S) under independence is higher than the realized accuracy of the sets that a budgeted PA-greedy selector picks at B = 1e-4 USD per query, and the gap is larger for sets of 4 or more models than for single models. An empirical PA(S), which scores the same weighted vote on the historical queries of the same cluster, is within the equivalence margin of the realized accuracy.

## Data

- Answer table and embeddings for Overruling from https://github.com/kkhuang81/thriftLLM at commit abf5173f725d8f6a2979068a18c481fb7c2a1106. The repository has no license, so the files stay in the shared cache and are never copied into public files. Overruling itself comes from the CaseHOLD repository (https://github.com/reglab/casehold, Apache License 2.0).
- Historical split: Queried_OVERRULING_all_models_clean_train.csv, 1,728 rows, sha256 d84356d406c2760044ce2b3c0dc1a8eb37b796cc1b3b6970fbec7596af335796.
- Test split: Queried_OVERRULING_all_models_clean_test.csv, 432 rows, sha256 dc1dcc9c82c7a0229f92f6334c10f77a8ea7d9d94f51cf72f88f6fb155572d0f.
- Embeddings: OVERRULING_embeddings.json, sha256 6717ca2030e4b8b5b78fa033a77c829bfb68fe80e9db23fe152c869c4f09396f.
- Token counts for prices: tiktoken cl100k_base (cache file sha256 223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7). Prices are Table 4 of the paper.
- The runner refuses to start if any of the three data hashes differ.

## Evaluation cohort

- Rule, fixed now: all 432 rows of the test split. Clusters and success probabilities are fit on all 1,728 historical rows. No row is dropped; a query with no affordable model keeps an empty set, scored as PA 0 and wrong.
- Why all 432: the precision floor below needs between 268 and 422 queries depending on the error rate (Analysis plan). The paper reports a higher error rate on the test split (about 4.6%) than this package saw on the development slice (about 2.9%), which puts the requirement at 422. The remaining 10 rows would have no use as a reserve, and keeping the full split keeps the cohort identical to the paper's Figure 4a.
- Development slice used before the seal: the 349 historical rows with int(sha256(query_raw), 16) % 5 == 0, scored with clusters fit on the other 1,379 historical rows. In the sealed run these 349 rows are only fitting data, and none of the 432 evaluation rows informed any design choice.

## Methods

Written for this package from Sections 2 and 3 of the paper (src/thrift_calib.py); no code from the authors' repository is used.

- Query classes: k-means with 8 clusters (random_state 191, as in the authors' run.sh and parameters.py) on the historical embeddings. A test query joins the cluster with the nearest centroid.
- Success probability p of each model in a cluster: its share of correct answers on that cluster's historical rows, clipped to [1e-6, 1 - 1e-6]. An answer outside {yes, no} counts as wrong.
- Weighted vote: each model votes with weight log(p / (1 - p)); with two classes this is the paper's belief rule. An exact tie scores 0.5.
- PA_indep(S): exact probability that the vote is right when each model is right with probability p independently, by enumerating all 2^|S| patterns. No Monte Carlo sampling.
- PA_emp(S): the vote's score averaged over the cluster's historical rows, using the same weights.
- Cost of a call: input tokens of query_raw at the model's input price plus one output token at its output price, as in the authors' price.py.
- Selector: start empty; repeatedly add the affordable model with the largest marginal PA gain per unit cost (gain may be zero, because with two classes the second model of a pair never changes the vote alone; negative gains are skipped; ties go to the higher p); stop when no affordable model with a non-negative gain remains; return the best single affordable model instead if it has a higher PA. This is a PA-greedy with the best-single guard of SurGreedyLLM. It omits the paper's surrogate-greedy branch and adaptive pruning, which changes cost but not the vote (Proposition in Section 4).
- Budgets: 1e-5, 5e-5, 1e-4, 5e-4 and 1e-3 USD per query. Primary budget: 1e-4.
- Mechanism check: mean pairwise phi coefficient between the 12 models' error indicators on the 1,728 historical rows. The hypothesis needs it above 0. Development value: 0.644 on 1,379 rows.

## Control

The empirical estimate PA_emp on the very same sets. It uses the same clusters, the same historical rows and the same weights, so it is equally informed; it differs only in keeping the joint error pattern instead of assuming independence.

## Primary endpoint

Overstatement of the independence-based estimate at B = 1e-4: the mean over the 432 test queries of PA_indep(S_q) minus the realized vote score c_q of the set S_q chosen with PA_indep. Development value: 0.028 (95% bootstrap interval 0.011 to 0.046, n = 349). Numerical target: an interval whose lower bound is above 0; a point estimate of 0.025 or more counts as practically relevant.

## Analysis plan

- Independent unit: the test query (n = 432).
- Clustering: queries share one of 8 clusters, and each cluster's success probabilities feed every PA value in it. The primary interval resamples queries; as a sensitivity the per-cluster overstatement is reported for all 8 clusters with the count of positive ones. On the development slice 4 of 8 clusters carried a gap of 0.022 to 0.061 and the other 4 were within 0.0003 of zero.
- Precision floor: 95% interval half-width at most 0.020. The per-query standard deviation of PA_indep minus c was 0.167 on the development slice (n = 349). With that value the half-width at n = 432 is 0.016 and the floor needs n = 268. With the paper's reported test accuracy (about 95.4%) the standard deviation would be about 0.209, giving a half-width of 0.020 at n = 432 and a floor of n = 422.
- Minimum detectable effect at n = 432 (two-sided 5%, 80% power): 0.022 with the development standard deviation, 0.028 with the reported-accuracy one. The development estimate (0.028) is at or above both.
- Equivalence margin for a tie: plus or minus 0.025, the largest round value that the expected half-width (0.016 to 0.020) can fit inside while leaving room for a point estimate near zero.
- Discordant-pair floor (secondary selection comparison): an exact McNemar test needs at least 6 one-sided discordant pairs to reach p below 0.05; with fewer than 6 discordant pairs that comparison is reported as inconclusive by rule. The development slice gave 0 to 4 per budget.
- Method: percentile bootstrap of the mean, 10,000 resamples of queries, seed 20261201.
- Seeds and determinism: k-means random_state 191, bootstrap seed 20261201, OMP_NUM_THREADS 1; PA_indep is exact, so nothing else is random.
- Decision: supported if the interval's lower bound is above 0 and the mechanism phi is above 0 (if the upper bound is also at most 0.025, it is reported as supported but below the practical margin). Tie if the interval lies inside plus or minus 0.025 and includes 0. Refuted if the upper bound is below 0. A positive gap with phi at or below 0 is reported as a gap with an unexplained mechanism. Anything else is inconclusive.
- One primary test; secondary measures are descriptive and are not corrected for multiplicity.

## Secondary measures

1. Overstatement of PA_indep and of PA_emp at all 5 budgets, with bootstrap intervals.
2. Overstatement by set size (1, 2 to 3, 4 or more models) pooled over the 5 budgets. The same query appears at up to 5 budgets, so these are descriptive without intervals. Development values: 0.011 (76 query-budget pairs), -0.004 (277) and 0.030 (1,391).
3. Per-cluster overstatement at 1e-4 (see Analysis plan).
4. Paired Brier score difference, PA_indep minus PA_emp, at 1e-4. The development interval included 0 (-0.0009 to 0.0028).
5. Correlation-aware selection: accuracy and mean cost per query when the selector uses PA_emp instead of PA_indep, at each budget, with discordant pairs and the exact McNemar p-value.

## Costs

CPU only, no network, no API calls, 0 USD. Development runs took 7.0 to 9.4 s for 349 queries at 5 budgets (5 runs); the sealed run is expected to take under 30 s.

## Rerun tolerance

A clean rerun on this laptop with environment/uv.lock must reproduce results/extension-run/per_query.jsonl byte for byte and summary.json exactly except the "seconds" field. Development runs 2 and 3 met this, and so did runs 4 and 5 with the final runner code (run 4 also reproduced run 2's per_query.jsonl byte for byte after a change that only added summary fields). On another machine or thread count, PA values may differ by at most 1e-9, and every selected set and vote score must be identical; any differing set is a rerun failure to be explained.

## Failure handling

- The runner refuses to start if the seal or an input hash does not match; nothing is changed to make it start. A needed change goes into AMENDMENT-1.md with a new seal and a new run directory.
- If the run crashes, results/extension-run/ and its receipt are kept as they are, results/extension-run.json records the failure with failure_kept, and the rerun goes into a new directory under an amendment. The runner will not reuse results/extension-run/.
- If the test file's model columns differ from the historical file's, the runner stops on an assertion; that is recorded the same way.

## Validation scope

- Covers: calibration of the independence-based PA on sets chosen by this package's PA-greedy selector, for Overruling (2 classes), the 12 answers stored in the authors' repository, k-means with 8 clusters and the 5 paper budgets.
- Does not cover: the authors' surrogate-greedy branch and adaptive pruning, the uniform-error assumption (it has no effect with 2 classes), the other 9 datasets, freshly collected LLM answers, or the paper's accuracy ordering, which the baseline showed cannot be resolved at this size.
- The selector was compared with the authors' code only on the development slice: 339, 339 and 338 of 349 correct at 1e-5, 1e-4 and 1e-3, against 336, 339 and 338 for their ThriftLLM.

## Unrun

- The sealed run itself: `cd <workspace>/toolkit && python3 -m prt heavy -- ./environment/.venv/bin/python ./scripts/with_receipt.py ./results/receipts/extension-test.json.gz -- ./environment/.venv/bin/python ./scripts/run_extension.py --cohort test`
- Baseline budgets 5e-5 and 5e-4, the authors' code on the 432 test queries, and a seed sweep of their sampler (commands in BASELINE_FIDELITY.md).
- Sensitivity to 4 clusters and to DBSCAN, and a literature search for prior calibration checks.
