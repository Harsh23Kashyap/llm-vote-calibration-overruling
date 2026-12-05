# Findings: how far ThriftLLM's independence-based accuracy estimate sits from realized accuracy on Overruling

Paper: ThriftLLM, arXiv 2501.04901v4 (PVLDB, DOI 10.14778/3749646.3749702). For each query, ThriftLLM picks a set of LLMs under a per-query budget. It scores a candidate set with PA(S), the probability that the set's weighted vote is right, computed as if the models err independently. The paper states this assumption at the opening of Section 3. This package measured the gap between PA(S) and the accuracy the chosen sets reach on Overruling. The input is the 12 stored model answers from the authors' repository.

## Primary result

At a budget of 1e-4 USD per query, over all 432 test queries, the independence-based estimate PA_indep was on average 0.046 above the realized vote score of the chosen set. The 95% percentile bootstrap interval is 0.027 to 0.067 (10,000 resamples of queries, seed 20261201). Evidence: actual local execution, checked by a separately implemented local validation and a clean rerun.

- Decision under the sealed protocol: supported. The lower bound is above 0, and the mechanism check is above 0: the mean pairwise phi between the 12 models' error indicators is 0.640 on the 1,728 historical queries.
- Size: the point estimate (0.046) and the upper bound (0.067) are both above the 0.025 practical margin set before the run.
- Precision floor: the interval's half-width is 0.0197, within the 0.020 floor, by a small margin. The upper side alone is 0.0208.
- The development estimate before the seal was smaller: 0.028 (95% interval 0.011 to 0.046) on 349 historical queries.
- The chosen sets answered 412 of 432 test queries correctly (95.4%). The paper's Figure 4a reports the same count, 412 of 432, for ThriftLLM at this budget. The selector here is this package's own reimplementation, a PA-greedy with a best-single guard, and it leaves out the paper's surrogate-greedy branch and adaptive pruning. So the equal count is context only.

## Control

The control is an empirical estimate, PA_emp, scored on the same sets. It uses the same clusters, the same historical queries and the same vote weights. The only difference is that it scores the vote on the historical queries' actual joint answers instead of assuming independence. At 1e-4 it was 0.008 above realized accuracy (95% interval -0.010 to 0.029, n = 432), against 0.046 for PA_indep.

- Paired Brier score difference at 1e-4, PA_indep minus PA_emp: 0.0023 (95% interval 0.0005 to 0.0043). PA_emp has the lower Brier score.

## What failed

- The hypothesis also said PA_emp would sit within plus or minus 0.025 of realized accuracy. That part is not shown. Every PA_emp interval includes 0, but its upper bounds are 0.029 to 0.037 across the 5 budgets, past the 0.025 margin, so no budget meets the protocol's tie rule.
- The correlation-aware selection comparison is inconclusive by rule. Selecting with PA_emp instead of PA_indep at 1e-4 got 411 of 432 right against 412, at a mean cost of 6.12e-5 against 7.97e-5 USD per query. Each budget had 0 to 2 discordant queries (exact McNemar p 0.5 to 1.0). An exact McNemar test needs at least 6 one-sided discordant pairs to reach p below 0.05.

## Secondary measures

Descriptive, not corrected for multiplicity.

- PA_indep overstatement by budget (95% intervals): 0.020 (0.0006 to 0.042) at 1e-5, 0.047 (0.028 to 0.068) at 5e-5, 0.046 (0.027 to 0.067) at 1e-4, 0.046 (0.028 to 0.067) at 5e-4 and 0.046 (0.028 to 0.067) at 1e-3.
- By set size, pooled over the 5 budgets, so one query counts once per budget: 0.010 for single models (85 query-budget pairs), 0.023 for sets of 2 or 3 (343 pairs) and 0.046 for sets of 4 or more (1,729 pairs). The gap grows with set size, as the hypothesis predicted. The remaining 3 of the 2,160 pairs are queries with no affordable model at 1e-5. Under the protocol those are scored as PA 0 and wrong.
- Per cluster at 1e-4: 7 of 8 clusters have a positive gap, from 0.024 to 0.074. Cluster 0 (52 queries) is at -0.000002.
- Cost: PA_emp selection cost less than PA_indep selection at the 4 budgets from 5e-5 up and about the same at 1e-5.

## Baseline check

Before the extension, the authors' code ran unmodified on a development slice of 349 historical queries at 1e-5, 1e-4 and 1e-3 USD per query. A private driver ran it, and it seeded the authors' Monte Carlo sampler, which their script leaves unseeded; that is a setting difference. ThriftLLM got 336, 339 and 338 of 349 right, within the tolerance fixed before the run at 3 of 3 budgets. The cost ordering against GreedyLLM and the adaptive saving reproduce on the slice. The accuracy ordering between ThriftLLM and GreedyLLM could not be resolved: there were 3 discordant pairs in total across the 3 budgets. Evidence: actual local execution, development slice only.

## Checks on the result

- Separately implemented local validation: validate/validate_extension.py imports neither src/thrift_calib.py nor scripts/run_extension.py. It refit the clusters and recomputed PA_indep, PA_emp and every vote score on all 2,160 query-budget rows, then rebuilt the bootstrap intervals. It passed 16 of 16 checks and rejected 9 of 9 corrupted inputs.
- Clean rerun: per_query.jsonl matched byte for byte, and summary.json matched in all 218 compared fields apart from the run time field.

## Limits

- One dataset, Overruling, with 2 classes. The paper's other 9 datasets are not covered. With 2 classes the paper's uniform-error assumption has no effect, so it was not tested.
- The 12 answers are the ones stored in the authors' repository, and no answers were collected fresh. That repository has no license, so its files stay private, and this package's code reimplements Sections 2 and 3 of the paper.
- The selector is not the authors' full ThriftLLM. It leaves out the surrogate-greedy branch and adaptive pruning; the paper's Section 4 proposition says pruning changes cost but not the vote.
- Query classes come from k-means with 8 clusters, as in the authors' scripts, while the paper's text says DBSCAN.
- The validator does not re-derive which set the PA-greedy rule picks. It does not recompute per-model costs from token counts and Table 4 prices either.
- The rerun used the same laptop and environment, so the cross-machine tolerance in the protocol is untested.

## Unrun

- The authors' code on the 432 test queries at all 5 budgets (Figure 4a at paper scale): run.sh's Overruling loop, `python3 main.py --thread 1 --B <B> --dataset OVERRULING --clsmethod kmeans --ncluster 8` for each B in 0.00001, 0.00005, 0.0001, 0.0005 and 0.001, from the repository's src/ directory, through `python3 -m prt heavy`.
- Baseline budgets 5e-5 and 5e-4 for ThriftLLM and GreedyLLM on the development slice, and a seed sweep of the authors' sampler. Commands are in BASELINE_FIDELITY.md, Unrun.
- Sensitivity to 4 clusters and to DBSCAN.
- An independent check of the selector and of the per-model costs from Table 4 prices and cl100k_base token counts.
- A literature search for earlier calibration checks of independence-based ensemble estimates.
