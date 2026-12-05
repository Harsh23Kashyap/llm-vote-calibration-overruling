"""Compare a clean rerun with the sealed run under the PROTOCOL.md rerun tolerance and write results/rerun.json.

Rule: per_query.jsonl byte for byte; summary.json and the runner record exactly except "seconds".
Usage: compare_rerun.py <package_dir> <rerun_root> <started> <finished> <command>
"""
import hashlib
import json
import os
import sys


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def flat(obj, prefix=""):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            out.update(flat(v, f"{prefix}.{k}" if prefix else k))
        return out
    if isinstance(obj, list):
        out = {}
        for i, v in enumerate(obj):
            out.update(flat(v, f"{prefix}[{i}]"))
        return out
    return {prefix: obj}


def main():
    pkg, root, started, finished, command = sys.argv[1:6]
    pairs = {
        "per_query.jsonl": ("results/extension-run/per_query.jsonl", os.path.join(root, "results/extension-run/per_query.jsonl")),
        "summary.json": ("results/extension-run/summary.json", os.path.join(root, "results/extension-run/summary.json")),
        "runner record": ("results/extension-run.runner.json", os.path.join(root, "results/extension-run.json")),
    }
    excluded = ["seconds"]
    differences, compared, hashes = [], [], {}
    a, b = (os.path.join(pkg, pairs["per_query.jsonl"][0]), pairs["per_query.jsonl"][1])
    hashes["per_query.jsonl"] = {"sealed_run": sha256(a), "rerun": sha256(b)}
    compared.append("per_query.jsonl (bytes)")
    if hashes["per_query.jsonl"]["sealed_run"] != hashes["per_query.jsonl"]["rerun"]:
        differences.append("per_query.jsonl bytes differ")
    for name in ("summary.json", "runner record"):
        a, b = os.path.join(pkg, pairs[name][0]), pairs[name][1]
        hashes[name] = {"sealed_run": sha256(a), "rerun": sha256(b)}
        fa, fb = flat(json.load(open(a))), flat(json.load(open(b)))
        keys = sorted(set(fa) | set(fb))
        compared.append(f"{name}: {len([k for k in keys if k not in excluded])} leaf fields")
        for k in keys:
            if k in excluded:
                continue
            if fa.get(k, "<missing>") != fb.get(k, "<missing>"):
                differences.append(f"{name} {k}: {fa.get(k, '<missing>')} vs {fb.get(k, '<missing>')}")
    seconds = {"sealed_run": json.load(open(os.path.join(pkg, pairs["summary.json"][0])))["seconds"],
               "rerun": json.load(open(pairs["summary.json"][1]))["seconds"]}
    pyc = [os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs if f.endswith(".pyc")]
    rec = {
        "label": "clean rerun",
        "environment": ("same locked environment (environment/.venv from environment/uv.lock, no new build); "
                        "python -B and -X pycache_prefix=<empty dir> in both processes, so no bytecode was read from or written to __pycache__; "
                        "sealed files copied byte for byte into a new directory with no __pycache__; the runner keeps no computation cache; "
                        "the tiktoken file is an input, hash-checked against PROTOCOL.md"),
        "commands": [command],
        "started": started,
        "finished": finished,
        "rerun_directory": os.path.relpath(root, pkg),
        "compared": compared,
        "excluded_fields": excluded,
        "tolerances": {"per_query.jsonl": "byte for byte", "summary.json": "exact except seconds", "runner record": "exact except seconds"},
        "hashes": hashes,
        "seconds": seconds,
        "pyc_files_written_in_rerun_directory": len(pyc),
        "matched": not differences,
        "differences": differences,
    }
    with open(os.path.join(pkg, "results", "rerun.json"), "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"matched": rec["matched"], "differences": differences[:5], "compared": compared, "pyc": len(pyc)}, indent=1))


if __name__ == "__main__":
    main()
