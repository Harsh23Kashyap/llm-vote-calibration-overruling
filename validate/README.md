# validate

- validate_extension.py: the separately implemented validator. It imports neither src/thrift_calib.py nor scripts/run_extension.py. It refits k-means (8 clusters, random_state 191) on the 1,728 historical embeddings, recomputes PA_indep, PA_emp and every vote score for all 2,160 query-budget rows, recomputes the values in results/extension-run/summary.json with its own bootstrap, and runs 9 corruption tests. Arguments: the package folder, `--run` (default results/extension-run) and `--out` (default results/extension-validation.json). Pass `--out "$(mktemp -d)/validation.json"` to keep the first result unchanged. It reads the data from the DATA constant at the top of the file.
- compare_rerun.py: compares a rerun folder with the sealed run. Arguments: package folder, rerun folder, start time, finish time, command. It writes results/rerun.json, so run it on a copy of the package when the first record must stay.

Neither file imports the research toolkit.
