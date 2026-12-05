# Ideas: ThriftLLM on Overruling

Quick depth (Harsh, 1 Dec): candidates are limited to what the released Overruling table can test on a laptop CPU with no API calls.

## Candidates

1. Calibration of PA(S) under correlated errors. Compare the independence-based PA(S) of each selected set with the realized correctness of that set's vote on held-out queries, and with an empirical PA(S) that scores the same vote on the cluster's historical queries. Mechanism: positive error correlation makes the independent estimate too high, more so for larger sets.
2. Correlation-aware selection. Run the same budgeted greedy with the empirical PA(S) in place of the independent one and compare accuracy and cost per query. Mechanism: a better-calibrated objective stops buying models whose errors repeat those already in the set.
3. Paired accuracy test against the best single model. Recompute ThriftLLM and the best affordable single model on the same 432 queries and test the difference on discordant pairs (exact McNemar). Mechanism: none beyond statistics; it asks whether the 2-query margins in Table 7 are distinguishable from zero.
4. Run-to-run spread. Rerun the authors' code with 10 seeds of the numba sampler and report the spread of correct counts. Mechanism: Monte Carlo error in PA(S) changes the greedy's choices near ties.
5. Cluster-count sensitivity. Repeat the run with k-means at 4 and 8 clusters (the README and run.sh disagree) and with DBSCAN (named in Section 3.1). Mechanism: success probabilities from small clusters are noisy.

## Novelty check

Not searched (quick depth). The closest paper met in the reading is LLM-Topla (Tekin, Ilhan, Huang, Hu and Liu, "LLM-TOPLA: Efficient LLM Ensemble by Maximising Diversity", Findings of EMNLP 2024), which ThriftLLM compares against. It optimizes ensemble diversity, which is related to error correlation; whether it reports a calibration check of an independence-based accuracy estimate was not read.

## Chosen hypothesis

Candidate 1, with candidate 2 as a secondary measure.

On Overruling, the 12 LLMs' errors are positively correlated, so the independence-based PA(S) overstates the realized accuracy of the sets that a budgeted PA-greedy selector picks at B = 1e-4 USD per query, and the overstatement grows with set size. An empirical PA(S) from the joint answers of the same cluster's historical queries is closer to the realized accuracy.

The outcomes can be told apart:

- Supported: the mean overstatement of the independent estimate on the 432 test queries is above zero with a 95% interval that excludes zero, it is larger for sets of 4 or more models than for single models, and the mean pairwise phi coefficient between model errors on the historical queries is positive.
- Tie: the overstatement interval lies inside the equivalence margin in PROTOCOL.md.
- Refuted: the interval lies below zero (the independent estimate is too low), or the error phi coefficient is at or below zero while the overstatement is still positive, which would point to a different mechanism.
