# Feasibility

Checked 2026-12-01 on the laptop (Apple silicon, macOS, CPU only). Free disk at the start of this stage: 24 GiB.

## Tools

- uv 0.11.31 (Homebrew), CPython 3.12.13 (uv-managed).
- Packages, from environment/uv.lock (30 packages): numpy 2.5.5, pandas 3.1.2, scikit-learn 1.9.1, scipy 1.18.1, numba 0.68.1, llvmlite 0.50.0, tiktoken 0.14.0, tqdm 4.70.1, nltk 3.10.4, pytest 9.2.0.
- No npm packages and no release binaries. openai, google and azure-ai-inference from the authors' requirements.txt are left out because no file in their src/ imports them.

## Install commands used

```
cd environment
uv lock --python 3.12
uv sync --python 3.12 --frozen
```

Both took 4.6 s wall time with the shared uv wheel cache. The environment is 389 MB in environment/.venv, which batches leave out.

## Pinned inputs

| Input | Revision | sha256 |
|---|---|---|
| Authors' repository https://github.com/kkhuang81/thriftLLM (no license, private use) | commit abf5173f725d8f6a2979068a18c481fb7c2a1106 | not applicable |
| data/OVERRULING/Queried_OVERRULING_all_models_clean_train.csv (1,728 historical rows) | same commit | d84356d406c2760044ce2b3c0dc1a8eb37b796cc1b3b6970fbec7596af335796 |
| data/OVERRULING/Queried_OVERRULING_all_models_clean_test.csv (432 test rows) | same commit | dc1dcc9c82c7a0229f92f6334c10f77a8ea7d9d94f51cf72f88f6fb155572d0f |
| data/OVERRULING/OVERRULING_embeddings.json (74 MB) | same commit | 6717ca2030e4b8b5b78fa033a77c829bfb68fe80e9db23fe152c869c4f09396f |
| tiktoken cl100k_base, cached as cache/tiktoken/9b5ad71b2ce5302211f9c61530b329a4922fc6a4 (1,681,126 bytes) | downloaded 2026-12-01 by tiktoken 0.14.0 | 223921b76ee99bde995b7ff738513eef100fb51d18c93597a113bcffe865b2a7 |

All four data and tokenizer files stay in the shared cache. The runner checks the three data hashes before it starts.

## Preflight results

- Tokenizer: downloaded once into the shared cache; later runs read it with no network access needed.
- Tests: `environment/.venv/bin/python -m pytest -q tests` gave 12 passed.
- Authors' code under this environment: 6 runs on the development slice finished with exit code 0. Each run took 4.7 to 68.0 s inside the query loop and 11.2 to 101.1 s wall time. The first run spent 80.6 s outside the loop (loading the embeddings and compiling numba on a cold start); the other 5 spent 5.0 to 8.7 s. A joblib warning about the missing sysctl command appears because the clean PATH of those runs left out /usr/sbin; scikit-learn then counts logical cores, which does not change k-means with a fixed random_state.
- This package's runner, development slice: 7.0 to 9.4 s per run for 349 queries at 5 budgets. Runs 2 to 5 wrote byte-identical per_query.jsonl files.
- Expected cost of the sealed run on 432 test queries: under 30 s of CPU, 0 USD, no API calls.

## Verdict

Feasible on this laptop. The primary experiment needs no network, no GPU and no paid service, and it fits the 15-minute run limit with a wide margin.
