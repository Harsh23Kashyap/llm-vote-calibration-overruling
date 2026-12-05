# scripts

- run_extension.py: the sealed runner. `--cohort dev` runs the development slice of the historical queries; `--cohort test` is the one sealed run on the 432 test queries (PROTOCOL.md has the exact command). Before running it checks the seal and the sha256 of the 3 input files, it refuses to reuse a run directory, and it writes results/extension-run/ and results/extension-run.json.
- with_receipt.py: runs a command with a minimal environment and no credentials (PATH, HOME, LANG, PYTHONHASHSEED, OMP_NUM_THREADS and TIKTOKEN_CACHE_DIR only) and writes a gzip receipt with the command, return code, timeout flag, seconds, output and input hashes. It refuses to overwrite an existing receipt.

Both files are sealed (results/freeze.json) and both import the integrity module of the research toolkit used to build this package, which is not part of the public release. The DATA and TOOLKIT constants and the paths in with_receipt.py point at the original laptop; on another machine, changing them needs an AMENDMENT file.
