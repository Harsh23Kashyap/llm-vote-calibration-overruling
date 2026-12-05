"""Write public/data.json from validated results only. Fails if a validation did not pass or its input hash changed."""
import hashlib
import json
import os

PKG = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "public", "data.json")
SUMMARY = "results/extension-run/summary.json"

# Each bench measurement: the displayed strings come from the claim's display_values, and the build checks
# that the run's own number rounds to the same string.
MEASUREMENTS = [
    {"id": "indep-1e-4", "claim": "C1", "estimate": "PA_indep", "name": "PA_indep",
     "panel": "budget", "setting": "1e-4 USD per query, 432 test queries", "tally": None, "tally_open": False,
     "path": ["per_budget", "0.0001", "overstatement_indep"], "n_path": ["n"], "unit": "test queries"},
    {"id": "emp-1e-4", "claim": "C3", "estimate": "PA_emp", "name": "PA_emp",
     "panel": "budget", "setting": "1e-4 USD per query, 432 test queries", "tally": None, "tally_open": False,
     "path": ["per_budget", "0.0001", "overstatement_emp"], "n_path": ["n"], "unit": "test queries"},
    {"id": "size-1", "claim": "C5", "estimate": "PA_indep", "name": "Single models",
     "panel": "pooled", "setting": "pooled over the 5 budgets, 85 query-budget pairs", "tally": 1, "tally_open": False,
     "path": ["pooled_by_set_size_all_budgets", "1", "overstatement_indep"], "n_path": ["pooled_by_set_size_all_budgets", "1", "n"], "unit": "query-budget pairs"},
    {"id": "size-2-3", "claim": "C5", "estimate": "PA_indep", "name": "Sets of 2 or 3",
     "panel": "pooled", "setting": "pooled over the 5 budgets, 343 query-budget pairs", "tally": 2, "tally_open": True,
     "path": ["pooled_by_set_size_all_budgets", "2-3", "overstatement_indep"], "n_path": ["pooled_by_set_size_all_budgets", "2-3", "n"], "unit": "query-budget pairs"},
    {"id": "size-4plus", "claim": "C5", "estimate": "PA_indep", "name": "Sets of 4 or more",
     "panel": "pooled", "setting": "pooled over the 5 budgets, 1,729 query-budget pairs", "tally": 4, "tally_open": True,
     "path": ["pooled_by_set_size_all_budgets", "4+", "overstatement_indep"], "n_path": ["pooled_by_set_size_all_budgets", "4+", "n"], "unit": "query-budget pairs"},
]


def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def dig(obj, path):
    for key in path:
        obj = obj[key]
    return obj


def fmt3(x):
    return f"{x:.3f}"


def project_measurement(spec, summary, claim):
    raw = dig(summary, spec["path"])
    point, lo, hi = (raw, None, None) if isinstance(raw, (int, float)) else raw
    n = dig(summary, spec["n_path"])
    shown = {"value": fmt3(point), "lo": fmt3(lo) if lo is not None else None, "hi": fmt3(hi) if hi is not None else None, "n": f"{int(n):,}"}
    for key, text in shown.items():
        assert text is None or text in claim["display_values"], f"{spec['id']}: {key} {text} is not a display value of {claim['id']}"
    out = {k: spec[k] for k in ("id", "claim", "estimate", "name", "panel", "setting", "tally", "tally_open", "unit")}
    out.update(shown)
    out["evidence"] = SUMMARY + "#/" + "/".join(spec["path"])
    return out


def main():
    validations = [f for f in os.listdir(os.path.join(PKG, "results")) if f.endswith("-validation.json")]
    assert validations, "no validation results"
    for name in validations:
        rec = json.load(open(os.path.join(PKG, "results", name)))
        assert rec["passed"] is True, f"{name} did not pass"
        for rel, digest in rec["inputs"].items():
            assert sha256(os.path.join(PKG, rel)) == digest, f"{rel} changed after {name}"
    claims = json.load(open(os.path.join(PKG, "claims.json")))["claims"]
    by_id = {c["id"]: c for c in claims}
    summary = json.load(open(os.path.join(PKG, SUMMARY)))
    assert fmt3(summary["mechanism_mean_pairwise_error_phi_fit_rows"]) in by_id["C2"]["display_values"], "phi does not match C2"
    data = {
        "schema": 1,
        "package_version": "1.0.0",
        "claims": [{k: c[k] for k in ("id", "text", "label", "evidence", "display_values")} for c in claims],
        "measurements": [project_measurement(m, summary, by_id[m["claim"]]) for m in MEASUREMENTS],
        "scale": {"min": "-0.020", "max": "0.080", "margin": "0.025", "margin_claim": "C4"},
    }
    body = json.dumps(data, sort_keys=True)
    data["data_sha256"] = hashlib.sha256(body.encode()).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1)
    print("wrote", os.path.relpath(OUT, PKG))


if __name__ == "__main__":
    main()
