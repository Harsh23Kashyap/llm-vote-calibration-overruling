# tests

test_thrift_calib.py has 12 unit tests for src/thrift_calib.py and the runner's helpers (it imports scripts/run_extension.py, which needs the toolkit's integrity module on the import path).

```
PYTHONPATH=../../toolkit environment/.venv/bin/python -B -m pytest -q -p no:cacheprovider tests
```

Run from the package folder. Expected: 12 passed (4.36 s on the original laptop, 2026-12-02). The file is sealed (results/freeze.json).
