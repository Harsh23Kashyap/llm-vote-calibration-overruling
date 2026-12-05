# src

thrift_calib.py is this package's own reimplementation, written from the method in arXiv 2501.04901v4 (Sections 2 and 3). No code from the authors' repository is copied.

- pa_independent: PA(S) for the weighted vote, assuming the models err independently (PA_indep).
- pa_empirical: the same weighted vote scored on the historical queries of the query's cluster (PA_emp, the control).
- weights, vote_score, answer_correct: log-odds vote weights and the vote itself.
- select: PA-greedy selection under a per-query budget with a best-single guard. It leaves out the paper's surrogate-greedy branch and adaptive pruning.
- error_phi, bootstrap_mean_ci: the mechanism check and the percentile bootstrap.
- read_table, dev_split, load_embeddings, query_costs: input loading, the development split and per-model costs from cl100k_base token counts.

The file is sealed (results/freeze.json); a change needs an AMENDMENT file. It imports nothing from the research toolkit. Tests are in tests/.
