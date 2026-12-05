# Gap: ThriftLLM on Overruling

Paper: ThriftLLM: On Cost-Effective Selection of Large Language Models for Classification Queries, arXiv 2501.04901v4 (PVLDB). Checked 2026-12-01 at quick depth.

## Demonstrated

- The paper picks, for each query, a set of LLMs whose total price fits a per-query budget B, then combines their answers with a likelihood-weighted vote. It scores a set by its correctness probability PA(S), the chance that the weighted vote is right on a random query of the query's cluster.
- PA(S) is computed from per-cluster success probabilities under two stated assumptions: the LLMs' responses are mutually independent (Section 3, "for ease of exposition"), and a wrong answer is spread evenly over the other K-1 classes.
- On Overruling (law, 2 classes, 1,728 historical and 432 test queries, answers of 12 commercial LLMs collected once by the authors), Figure 4a reports ThriftLLM at 411 to 413 correct of 432 across 5 budgets, against 409 to 412 for GreedyLLM, at 16% to 43% lower cost per query. Table 7 reports the best single models at 411 of 432 (Gemini-1.5 Pro and Phi-3-medium).
- Figure 6 reports that adaptive selection saves 10% to 40% of the SurGreedyLLM cost with identical accuracy.

## Reproducible here

- The answer table, embeddings and code for Overruling are in the authors' repository (commit abf5173, no license, private use only). Every number above can be recomputed on a laptop CPU with no API calls, because the 12 answers per query are stored.
- The other 9 datasets are not released, so only Overruling is in scope.
- No output log is released (exp/OVERRULING_results.txt is 0 bytes), so a run of their code is a fresh run, not a replay. Their Monte Carlo sampler is unseeded, so their own numbers can move between runs.

## Weakness

- The independence assumption is never tested in the paper. If the 12 models tend to fail on the same hard queries, PA(S) overstates how often a multi-model vote is right, and the overstatement should grow with the number of models in the set. The selector uses PA(S) to decide whether an extra model is worth its price, so a biased PA(S) can buy models that add cost without adding accuracy.
- On Overruling K = 2, so the uniform-error assumption is vacuous there (there is only one wrong class). Independence is the only assumption that can bind on this dataset.
- The reported accuracy differences are 0 to 2 queries of 432 (at most 0.46 percentage points). An unpaired count cannot separate methods at that size; the paper reports no paired test and no run-to-run spread.

## Prior work

- The paper itself makes the independence assumption and does not measure error correlation; Section 5 and the limitations read for this package give no such check.
- LLM-Topla (Tekin et al., Findings of EMNLP 2024), which the paper uses as a baseline, selects LLM subsets by maximizing diversity with a genetic algorithm. It is the closest work met in the reading. Its paper was not read here, so whether it measures error correlation on Overruling is not known.
- No literature search was run at quick depth.

## Outcomes

- Useful: the independence-based PA(S) on the sets ThriftLLM-style selection picks overstates realized accuracy on the 432 test queries by more than the precision floor, the overstatement is larger for bigger sets, and an estimate that keeps the joint error pattern of the cluster's historical queries is closer to the realized accuracy.
- Tie: the overstatement lies inside the equivalence margin fixed in PROTOCOL.md. Independence is then adequate on Overruling for this purpose, and that is reported as such.
- Failure: the pipeline cannot reproduce the authors' ordering on the development slice, or the endpoint cannot be resolved at n = 432. Either is reported as a failure of this study, not of the paper.
