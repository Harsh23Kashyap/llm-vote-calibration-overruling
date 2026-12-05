# Paper selection: Laks V.S. Lakshmanan (UBC)

Checked 2026-12-01.

## Shortlist rule and search

Rule for this package: shortlist no more than 2 candidates and take the first one that passes the feasibility gate. Passing means pip or npm code, public data, a CPU-only primary experiment under about 15 minutes per run (30 minutes including its clean rerun), and no paid API. Candidate 1 passed, so no second candidate was assessed.

Search: an arXiv API query for author Lakshmanan returned his 60 newest entries (2016 to 2026). For the candidate I then read the arXiv LaTeX source and the code repository that the paper names.

## Candidate 1: ThriftLLM: On Cost-Effective Selection of Large Language Models for Classification Queries

- Venue: PVLDB (DOI https://doi.org/10.14778/3749646.3749702, which redirects to dl.acm.org). Publication year not confirmed from the publisher page. Read at arXiv 2501.04901v4 (7 Jan 2026).
- Authors and affiliations, from the paper's author block: Keke Huang (University of British Columbia), Yimin Shi (National University of Singapore), Dujian Ding (University of British Columbia), Yifei Li (University of British Columbia), Yang Fei (National University of Singapore), Laks Lakshmanan (University of British Columbia), Xiaokui Xiao (National University of Singapore; CNRS@CREATE, Singapore). Lakshmanan is author 6 of 7.
- Open access: https://arxiv.org/abs/2501.04901v4, CC BY-NC-SA 4.0 (license shown on the arXiv abstract page).
- Code: https://github.com/kkhuang81/thriftLLM at commit abf5173f725d8f6a2979068a18c481fb7c2a1106 (2025-06-12), Python. The tree at this commit has no LICENSE file. That means the code is used only in private/, and anything public reimplements the mechanism from the paper.
- Data: the repository ships 1 of the paper's 10 datasets, Overruling. It has 1,728 historical queries and 432 test queries. Each query comes with the answers of 12 LLMs and an embedding, in data/OVERRULING (the whole repository is 108 MB). The Overruling dataset itself comes from the CaseHOLD repository (https://github.com/reglab/casehold, whose LICENSE file is Apache License 2.0; its README says Overruling is released with Casetext). The table of LLM answers and the embeddings exist only in the unlicensed ThriftLLM repository, so they stay private too.

### Feasibility gate

| Check | Result |
|---|---|
| Authorship | Pass. He is named in the author block with a UBC affiliation and his official email. |
| Access | Pass. The arXiv v4 PDF and LaTeX source download without login. |
| Artifact | Pass, with a restriction. Python code exists for the main experiment. There is no license, so it is used privately only. |
| Data | Pass for Overruling. The LLM answers are precomputed, so nothing is sent to a paid API. The other 9 datasets are not in the repository and are out of scope. |
| Compute fit | Pass on an estimate; nothing has been run. The code in src/ imports numpy, pandas, scikit-learn, numba, tiktoken, tqdm and nltk. requirements.txt also lists openai, google and azure-ai-inference, but no file in src/ imports them. tiktoken downloads its cl100k_base file once. My estimate comes from reading src/main.py and src/ThriftLLM.py: 1 k-means fit on 1,728 embeddings, then a greedy selection with numba Monte Carlo estimates for each of 432 test queries, at 5 budgets. I expect a full sweep to take under 15 minutes on the laptop CPU, but the baseline stage has to time it. |
| Scale | Pass. The released Overruling run is at the paper's own scale (432 test queries), so nothing has to be scaled down. The reported differences are a few queries out of 432, so the baseline should compare exact counts. |

### Substance scores

- Scientific value, 19 of 30: the paper selects an LLM ensemble under a per-query budget and proves an instance-dependent approximation guarantee. On Overruling the reported margin over single models is small. ThriftLLM's best is 95.60% (413 of 432 test queries). Gemini-1.5 Pro and Phi-3-medium reach 95.14% (411 of 432), and GPT-4o reaches 94.68% (409 of 432).
- Centrality, 17 of 25: he is author 6 of 7, and the first author lists UBC. Other cost-aware LLM papers with him on arXiv include 2404.14618 (Hybrid LLM), 2406.04508 (OCCAM), 2506.22716 (BEST-Route) and 2607.23765 (WISERouter).
- Headroom, 15 of 20: the aggregation rule and the correctness probability both assume that LLM errors are independent and that a wrong answer is spread evenly over the other classes (Sections 2 and 3). The released answer table (12 LLMs on 2,160 queries) lets both assumptions be checked directly. Two reported Overruling numbers also differ between Figure 4a and Figure 6; READ_COVERAGE.json lists the details.
- Scale invariance, 15 of 15: the paper-scale experiment runs on a laptop CPU from the released table.
- Application and fit, 8 of 10: the paper frames the ensemble as LLM operators inside a data processing system, which is query processing. It needs only free tools and a CPU. It is not graph mining.
- Total: 74 of 100.

## Chosen paper

Chosen paper: ThriftLLM (arXiv 2501.04901v4). It was the first candidate examined and it passed every gate check, with the license restriction stated above. The reproduction target is the Overruling accuracy-versus-cost result at budgets of 1, 5, 10, 50 and 100 times 10^-5 USD per query: ThriftLLM against GreedyLLM (Figure 4a, Table 8 "Original" column) and against SurGreedyLLM (Figure 6). In src/ThriftLLM.py, one ThriftLLM run returns both the adaptive cost ("total-cost") and the cost of the SurGreedyLLM set it starts from ("exp-cost"). GreedyLLM runs with --baseline Greedy.
