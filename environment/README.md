# Environment setup on a fresh machine

Tested on macOS with Apple silicon, CPU only. Python 3.12 through uv.

1. Install uv (0.11.31 was used) and let it fetch CPython 3.12.

2. Create the environment from the lockfile:

   ```
   cd environment
   uv sync --python 3.12 --frozen
   ```

3. Get the authors' repository at the pinned commit into the shared cache. It has no license: keep it outside public files and do not redistribute its data.

   ```
   git clone https://github.com/kkhuang81/thriftLLM <workspace>/cache/repos/thriftLLM
   cd <workspace>/cache/repos/thriftLLM
   git checkout abf5173f725d8f6a2979068a18c481fb7c2a1106
   ```

4. Check the three data files against the sha256 values in FEASIBILITY.md (`shasum -a 256 data/OVERRULING/*`). The runner refuses to start if they differ.

5. Fetch the tokenizer once into the shared cache:

   ```
   TIKTOKEN_CACHE_DIR=<workspace>/cache/tiktoken environment/.venv/bin/python -c "import tiktoken; tiktoken.get_encoding('cl100k_base')"
   ```

6. Run the tests: `environment/.venv/bin/python -m pytest -q tests`.

7. Development slice (allowed at any time): `environment/.venv/bin/python scripts/run_extension.py --cohort dev`. The sealed test run and its exact command are in PROTOCOL.md.

Paths in the scripts are absolute for this laptop. On another machine, edit DATA in scripts/run_extension.py and the paths in scripts/with_receipt.py, which changes sealed files and therefore needs an AMENDMENT file.
