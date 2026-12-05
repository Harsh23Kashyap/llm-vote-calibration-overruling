# Data and licenses

Checked 2026-12-02. Package versions and licenses for Python come from the installed package metadata in the locked environment (environment/uv.lock).

## Inputs

| Input | Source | Version | License | In this release |
|---|---|---|---|---|
| ThriftLLM paper | https://arxiv.org/abs/2501.04901v4 | v4 | CC BY-NC-SA 4.0 | No. Reported numbers are cited to it. |
| The 12 models' answers, labels and query embeddings for Overruling (data/OVERRULING) | https://github.com/kkhuang81/thriftLLM | commit abf5173f725d8f6a2979068a18c481fb7c2a1106 | None: the repository has no LICENSE file | No. Clone it yourself and check the sha256 values in FEASIBILITY.md. |
| The authors' code | same repository | same commit | None | No. This package reimplements the method from Sections 2 and 3 of the paper. |
| Overruling dataset, origin | https://github.com/reglab/casehold (README credits Zheng, Guha et al., ICAIL 2021, https://arxiv.org/abs/2104.08671, and says Overruling is released with Casetext) | main branch as served on 2026-12-01 | Apache License 2.0 | No. |
| cl100k_base tokenizer file | downloaded once by tiktoken into a local cache | sha256 recorded in PROTOCOL.md | tiktoken: MIT | No. |

## Outputs in this release

- results/: run records, receipts, summaries and per-query values computed from the inputs above. A per-query row lists the budget, query index, cluster, chosen model names, set size, cost, PA_indep, PA_emp and whether the vote was correct. No query text and no model answers are included.
- website/public/data.json and website/dist/: values projected from results/ and claims.json.
- Code written for this package: MIT License (LICENSE).

## Python packages (direct dependencies)

| Package | Version | License |
|---|---|---|
| numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| pandas | 3.1.2 | BSD-3-Clause |
| scikit-learn | 1.9.1 | BSD-3-Clause |
| numba | 0.68.1 | BSD |
| tiktoken | 0.14.0 | MIT |
| tqdm | 4.70.1 | MPL-2.0 AND MIT |
| nltk | 3.10.4 | Apache License 2.0 |
| pytest | 9.2.0 | MIT |

Transitive packages (for example scipy, llvmlite, joblib, regex and requests) are pinned in environment/uv.lock and keep their own licenses.

## Site build

Vite (MIT) and TypeScript (Apache License 2.0) are development dependencies, pinned in website/package-lock.json. See THIRD_PARTY_NOTICES.md for the Vite helper inside the built JavaScript and for the Unslop design checklist.
