"""Sealed runner: is the independence-based PA(S) calibrated on the sets the selector picks for Overruling?

--cohort dev fits on 1,379 historical rows and scores the other 349 (development slice, allowed before the
seal). --cohort test fits on all 1,728 historical rows and scores the 432 test rows; it refuses to start
unless results/freeze.json exists and every sealed file still matches its hash. Neither mode overwrites
an earlier run: the output directory is created exclusively.
"""
import argparse
import json
import math
import os
import sys
import time

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLKIT = "../../toolkit"
DATA = "../../cache/repos/thriftLLM/data/OVERRULING"
sys.path.insert(0, os.path.join(PKG, "src"))
sys.path.insert(0, TOOLKIT)

import numpy as np  # noqa: E402

import thrift_calib as tc  # noqa: E402
from prt import integrity  # noqa: E402

INPUT_SHA256 = {
    "Queried_OVERRULING_all_models_clean_train.csv": "d84356d406c2760044ce2b3c0dc1a8eb37b796cc1b3b6970fbec7596af335796",
    "Queried_OVERRULING_all_models_clean_test.csv": "dc1dcc9c82c7a0229f92f6334c10f77a8ea7d9d94f51cf72f88f6fb155572d0f",
    "OVERRULING_embeddings.json": "6717ca2030e4b8b5b78fa033a77c829bfb68fe80e9db23fe152c869c4f09396f",
}
BUDGETS = [1e-5, 5e-5, 1e-4, 5e-4, 1e-3]
PRIMARY_BUDGET = 1e-4
N_BOOT = 10000
BOOT_SEED = 20261201


def input_problems(data_dir=DATA):
    return [f"input hash mismatch: {name}" for name, digest in INPUT_SHA256.items()
            if integrity.sha256_file(os.path.join(data_dir, name)) != digest]


def seal_problems(pkg):
    path = os.path.join(pkg, "results", "freeze.json")
    if not os.path.exists(path):
        return ["no seal: results/freeze.json is missing"]
    return integrity.check_seal(pkg)


def new_run_dir(pkg, cohort):
    base = os.path.join(pkg, "results", "extension-run" if cohort == "test" else "dev-run")
    if cohort == "test":
        os.makedirs(os.path.dirname(base), exist_ok=True)
        os.mkdir(base)
        return base
    n = 1
    while True:
        cand = f"{base}-{n}"
        try:
            os.makedirs(os.path.dirname(cand), exist_ok=True)
            os.mkdir(cand)
            return cand
        except FileExistsError:
            n += 1


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def load_cohort(cohort):
    import tiktoken

    hq, hcorr, models = tc.read_table(os.path.join(DATA, "Queried_OVERRULING_all_models_clean_train.csv"))
    if cohort == "dev":
        dev = tc.dev_split(hq)
        fit_q, fit_c = [q for q, d in zip(hq, dev) if not d], hcorr[~dev]
        ev_q, ev_c = [q for q, d in zip(hq, dev) if d], hcorr[dev]
    else:
        fit_q, fit_c = hq, hcorr
        ev_q, ev_c, test_models = tc.read_table(os.path.join(DATA, "Queried_OVERRULING_all_models_clean_test.csv"))
        assert test_models == models
    emb_path = os.path.join(DATA, "OVERRULING_embeddings.json")
    fit_e, ev_e = tc.load_embeddings(emb_path, fit_q), tc.load_embeddings(emb_path, ev_q)
    costs = tc.query_costs(ev_q, models, tiktoken.get_encoding("cl100k_base"))
    return models, fit_e, fit_c, ev_e, ev_c, costs


def evaluate(models, fit_e, fit_c, ev_e, ev_c, costs, progress_path):
    cl = tc.Clusters(fit_e, fit_c)
    ev_cluster = cl.assign(ev_e)
    memo = {}

    def pa_fn(kind, c):
        p = cl.p[c]
        rows = fit_c[cl.labels == c]

        def f(members):
            key = (kind, c, tuple(sorted(members)))
            if key not in memo:
                idx = list(key[2])
                memo[key] = tc.pa_independent(p[idx]) if kind == "indep" else tc.pa_empirical(rows[:, idx], p[idx])
            return memo[key]
        return f

    phi_all, _ = tc.error_phi(fit_c)
    per_budget, pooled = {}, []
    for budget in BUDGETS:
        recs = []
        for i in range(len(ev_c)):
            c = int(ev_cluster[i])
            pi, pe = pa_fn("indep", c), pa_fn("emp", c)
            s_ind = tc.select(cl.p[c], costs[i], budget, pi)
            s_emp = tc.select(cl.p[c], costs[i], budget, pe)
            rec = {"budget": budget, "i": i, "cluster": c,
                   "set_indep": [models[k] for k in s_ind], "size_indep": len(s_ind),
                   "cost_indep": float(costs[i][s_ind].sum()) if s_ind else 0.0,
                   "pa_indep": pi(s_ind) if s_ind else 0.0, "pa_emp_same_set": pe(s_ind) if s_ind else 0.0,
                   "correct_indep": tc.answer_correct(ev_c[i], s_ind, cl.p[c]) if s_ind else 0.0,
                   "set_emp": [models[k] for k in s_emp],
                   "cost_emp": float(costs[i][s_emp].sum()) if s_emp else 0.0,
                   "correct_emp": tc.answer_correct(ev_c[i], s_emp, cl.p[c]) if s_emp else 0.0}
            recs.append(rec)
            integrity.append_progress(progress_path, rec)
        per_budget[str(budget)] = summarize(recs)
        pooled += recs
    return {"n": int(len(ev_c)), "mechanism_mean_pairwise_error_phi_fit_rows": phi_all,
            "cluster_sizes_fit": np.bincount(cl.labels).tolist(), "per_budget": per_budget,
            "pooled_by_set_size_all_budgets": summarize(pooled)["by_set_size"],
            "primary_budget": PRIMARY_BUDGET}


def summarize(recs):
    pa_i = np.array([r["pa_indep"] for r in recs])
    pa_e = np.array([r["pa_emp_same_set"] for r in recs])
    y = np.array([r["correct_indep"] for r in recs])
    y_emp_sel = np.array([r["correct_emp"] for r in recs])
    size = np.array([r["size_indep"] for r in recs])
    out = {"accuracy_indep_selection": float(y.mean()), "correct_indep_selection": float(y.sum()),
           "mean_cost_indep_selection": float(np.mean([r["cost_indep"] for r in recs])),
           "accuracy_emp_selection": float(y_emp_sel.mean()),
           "mean_cost_emp_selection": float(np.mean([r["cost_emp"] for r in recs])),
           "mean_set_size_indep": float(size.mean()),
           "overstatement_indep": tc.bootstrap_mean_ci(pa_i - y, N_BOOT, BOOT_SEED),
           "overstatement_emp": tc.bootstrap_mean_ci(pa_e - y, N_BOOT, BOOT_SEED),
           "brier_diff_indep_minus_emp": tc.bootstrap_mean_ci((pa_i - y) ** 2 - (pa_e - y) ** 2, N_BOOT, BOOT_SEED)}
    by_size = {}
    for name, mask in (("1", size == 1), ("2-3", (size >= 2) & (size <= 3)), ("4+", size >= 4)):
        if mask.sum():
            by_size[name] = {"n": int(mask.sum()), "overstatement_indep": float((pa_i - y)[mask].mean()),
                             "overstatement_emp": float((pa_e - y)[mask].mean())}
    out["by_set_size"] = by_size
    clusters = np.array([r["cluster"] for r in recs])
    out["by_cluster"] = {str(c): {"n": int((clusters == c).sum()), "overstatement_indep": float((pa_i - y)[clusters == c].mean())}
                         for c in sorted(set(clusters.tolist()))}
    b = int(((y > y_emp_sel)).sum())
    c = int(((y < y_emp_sel)).sum())
    out["selection_discordant"] = {"indep_better": b, "emp_better": c, "mcnemar_exact_p": mcnemar_exact(b, c)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort", choices=["dev", "test"], required=True)
    a = ap.parse_args()
    problems = input_problems()
    if a.cohort == "test":
        problems += seal_problems(PKG)
    if problems:
        sys.exit("refusing to run: " + "; ".join(problems))
    run_dir = new_run_dir(PKG, a.cohort)
    t0 = time.time()
    data = load_cohort(a.cohort)
    summary = evaluate(*data, progress_path=os.path.join(run_dir, "per_query.jsonl"))
    summary["cohort"] = a.cohort
    summary["seconds"] = round(time.time() - t0, 2)
    with integrity.open_new(os.path.join(run_dir, "summary.json")) as f:
        json.dump(summary, f, indent=1)
    if a.cohort == "test":
        with integrity.open_new(os.path.join(PKG, "results", "extension-run.json")) as f:
            json.dump({"ran": True, "exit_code": 0, "cohort": "test", "seconds": summary["seconds"],
                       "outputs": ["results/extension-run/summary.json", "results/extension-run/per_query.jsonl"]}, f, indent=1)
    print(json.dumps({k: summary[k] for k in ("cohort", "n", "seconds", "mechanism_mean_pairwise_error_phi_fit_rows")}))
    print(json.dumps(summary["per_budget"][str(PRIMARY_BUDGET)], indent=1))


if __name__ == "__main__":
    main()
