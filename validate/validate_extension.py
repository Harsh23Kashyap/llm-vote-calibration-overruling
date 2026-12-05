"""Separately implemented validator for the sealed extension run.

Written from PROTOCOL.md, the run's raw outputs and the input data only. It does not
import the package's runner or its helper module. It recomputes clusters, success
probabilities, PA_indep, PA_emp and every vote score from the data, recomputes every
aggregate in summary.json from per_query.jsonl, and checks that planted corruptions
are rejected.

Usage: validate_extension.py <package_dir> [--run results/extension-run] [--out results/extension-validation.json]
"""
import argparse
import copy
import csv
import hashlib
import itertools
import json
import math
import os
import re
import sys

import numpy as np
from sklearn.cluster import KMeans

DATA = "../../cache/repos/thriftLLM/data/OVERRULING"
FILES = {
    "train": "Queried_OVERRULING_all_models_clean_train.csv",
    "test": "Queried_OVERRULING_all_models_clean_test.csv",
    "emb": "OVERRULING_embeddings.json",
}
BUDGETS = [1e-5, 5e-5, 1e-4, 5e-4, 1e-3]
PRIMARY = 1e-4
CLIP = 1e-6
TIE_TOL = 1e-9
PA_TOL = 1e-9
AGG_TOL = 1e-12
BOOT_N, BOOT_SEED = 10000, 20261201
BOOT_TOL = 0.002
MARGIN = 0.025


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def protocol_hashes(protocol_text):
    out = {}
    for name in FILES.values():
        m = re.search(re.escape(name) + r"[^\n]*?sha256 ([0-9a-f]{64})", protocol_text)
        out[name] = m.group(1) if m else None
    return out


def embed_key(query_raw):
    return query_raw.split("\nQuestion:")[0][len("Context:"):]


def load_data():
    train = list(csv.DictReader(open(os.path.join(DATA, FILES["train"]), newline="")))
    test = list(csv.DictReader(open(os.path.join(DATA, FILES["test"]), newline="")))
    with open(os.path.join(DATA, FILES["emb"])) as f:
        emb = json.load(f)
    return train, test, emb


class Model:
    """Clusters, success probabilities and vote weights, rebuilt from the historical split."""

    def __init__(self, train, test, emb):
        self.models = list(train[0].keys())[3:]
        xtr = np.array([emb[embed_key(r["query_raw"])] for r in train], dtype=float)
        xte = np.array([emb[embed_key(r["query_raw"])] for r in test], dtype=float)
        km = KMeans(n_clusters=8, random_state=191).fit(xtr)
        self.train_lab = km.labels_.astype(int)
        self.test_lab = km.predict(xte).astype(int)
        self.train_correct = np.array([[r[m] == r["ref_answer"] for m in self.models] for r in train], dtype=bool)
        self.test_correct = np.array([[r[m] == r["ref_answer"] for m in self.models] for r in test], dtype=bool)
        self.p = np.zeros((8, len(self.models)))
        for k in range(8):
            self.p[k] = np.clip(self.train_correct[self.train_lab == k].mean(axis=0), CLIP, 1 - CLIP)
        self.w = np.log(self.p / (1 - self.p))
        self._pa = {}

    def idx(self, names):
        return [self.models.index(n) for n in names]

    def vote(self, k, cols, correct_row):
        if not cols:
            return 0.0
        w = self.w[k, cols]
        c = correct_row[cols]
        diff = w[c].sum() - w[~c].sum()
        return 1.0 if diff > TIE_TOL else (0.5 if diff >= -TIE_TOL else 0.0)

    def pa_indep(self, k, cols):
        key = ("i", k, tuple(sorted(cols)))
        if key not in self._pa:
            if not cols:
                self._pa[key] = 0.0
            else:
                p, w = self.p[k, cols], self.w[k, cols]
                pats = np.array(list(itertools.product([True, False], repeat=len(cols))))
                prob = np.where(pats, p, 1 - p).prod(axis=1)
                diff = np.where(pats, w, -w).sum(axis=1)
                score = np.where(diff > TIE_TOL, 1.0, np.where(diff >= -TIE_TOL, 0.5, 0.0))
                self._pa[key] = float((prob * score).sum())
        return self._pa[key]

    def pa_emp(self, k, cols):
        key = ("e", k, tuple(sorted(cols)))
        if key not in self._pa:
            rows = self.train_correct[self.train_lab == k]
            self._pa[key] = float(np.mean([self.vote(k, cols, r) for r in rows])) if cols else 0.0
        return self._pa[key]


def mean_pairwise_phi(err):
    vals = []
    for a, b in itertools.combinations(range(err.shape[1]), 2):
        x, y = err[:, a], err[:, b]
        n11, n00 = np.sum(x & y), np.sum(~x & ~y)
        n10, n01 = np.sum(x & ~y), np.sum(~x & y)
        den = math.sqrt((n11 + n10) * (n01 + n00) * (n11 + n01) * (n10 + n00))
        vals.append((n11 * n00 - n10 * n01) / den)
    return float(np.mean(vals))


def mcnemar_exact(b, c):
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, j) for j in range(min(b, c) + 1)) / 2 ** n)


def boot_ci(x):
    rng = np.random.default_rng(BOOT_SEED)
    x = np.asarray(x, dtype=float)
    means = x[rng.integers(0, len(x), size=(BOOT_N, len(x)))].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def size_group(s):
    return None if s == 0 else ("1" if s == 1 else ("2-3" if s <= 3 else "4+"))


def run_checks(rows, summary, model, raw_ok):
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    add("input hashes match PROTOCOL.md", raw_ok["ok"], raw_ok["detail"])
    n_test = len(model.test_lab)
    add("split sizes 1,728 historical and 432 test", len(model.train_lab) == 1728 and n_test == 432,
        f"{len(model.train_lab)} and {n_test}")
    add("historical and test splits are disjoint", raw_ok["disjoint"], f"{raw_ok['overlap']} shared queries")

    expected_order = [(b, i) for b in BUDGETS for i in range(n_test)]
    got_order = [(r.get("budget"), r.get("i")) for r in rows]
    add("rows are 5 budgets x 432 queries in protocol order", got_order == expected_order,
        f"{len(rows)} rows; first mismatch at {next((j for j, (a, b) in enumerate(zip(got_order, expected_order)) if a != b), None)}")

    bad = []
    for j, r in enumerate(rows):
        s, se = r["set_indep"], r["set_emp"]
        if len(s) != r["size_indep"] or len(set(s)) != len(s) or len(set(se)) != len(se):
            bad.append((j, "size or duplicate"))
        if any(m not in model.models for m in s + se):
            bad.append((j, "unknown model"))
        if r["cost_indep"] > r["budget"] * (1 + 1e-12) or r["cost_emp"] > r["budget"] * (1 + 1e-12):
            bad.append((j, "over budget"))
        if sorted(s) == sorted(se) and abs(r["cost_indep"] - r["cost_emp"]) > 1e-15:
            bad.append((j, "same set, different cost"))
        if not s and (r["pa_indep"] != 0 or r["correct_indep"] != 0 or r["cost_indep"] != 0):
            bad.append((j, "empty set not scored PA 0 and wrong"))
    add("row identities (size, members, budget, empty-set rule)", not bad, f"{len(bad)} bad rows {bad[:3]}")

    cl_bad = [j for j, r in enumerate(rows) if not 0 <= r["i"] < n_test or r["cluster"] != int(model.test_lab[r["i"]])]
    add("test cluster of every row equals nearest-centroid recomputation", not cl_bad, f"{len(cl_bad)} mismatches")
    sizes = np.bincount(model.train_lab, minlength=8).tolist()
    add("cluster_sizes_fit equals recomputed k-means sizes", sizes == summary["cluster_sizes_fit"], f"recomputed {sizes}")

    worst = {"pa_indep": 0.0, "pa_emp_same_set": 0.0}
    n_bad = {"pa_indep": 0, "pa_emp_same_set": 0, "correct_indep": 0, "correct_emp": 0}
    for r in rows:
        k = int(model.test_lab[r["i"]])
        ci, ce = model.idx(r["set_indep"]), model.idx(r["set_emp"])
        for field, val in (("pa_indep", model.pa_indep(k, ci)), ("pa_emp_same_set", model.pa_emp(k, ci))):
            d = abs(val - r[field])
            worst[field] = max(worst[field], d)
            n_bad[field] += d > PA_TOL
        n_bad["correct_indep"] += model.vote(k, ci, model.test_correct[r["i"]]) != r["correct_indep"]
        n_bad["correct_emp"] += model.vote(k, ce, model.test_correct[r["i"]]) != r["correct_emp"]
    add("pa_indep recomputed exactly from data (tolerance 1e-9)", n_bad["pa_indep"] == 0,
        f"{n_bad['pa_indep']} of {len(rows)} differ; max abs diff {worst['pa_indep']:.3g}")
    add("pa_emp_same_set recomputed from data (tolerance 1e-9)", n_bad["pa_emp_same_set"] == 0,
        f"{n_bad['pa_emp_same_set']} of {len(rows)} differ; max abs diff {worst['pa_emp_same_set']:.3g}")
    add("realized vote score of set_indep recomputed from test labels", n_bad["correct_indep"] == 0,
        f"{n_bad['correct_indep']} of {len(rows)} differ")
    add("realized vote score of set_emp recomputed from test labels", n_bad["correct_emp"] == 0,
        f"{n_bad['correct_emp']} of {len(rows)} differ")

    phi = mean_pairwise_phi(~model.train_correct)
    add("mechanism phi recomputed on 1,728 historical rows",
        abs(phi - summary["mechanism_mean_pairwise_error_phi_fit_rows"]) < 1e-12, f"recomputed {phi}")
    add("summary n equals 432 and primary budget is 1e-4", summary["n"] == n_test and summary["primary_budget"] == PRIMARY,
        f"n {summary['n']}, primary {summary['primary_budget']}")

    agg_bad, boot_worst, recomputed = [], 0.0, {}
    for b in BUDGETS:
        sub = [r for r in rows if r["budget"] == b]
        s = summary["per_budget"][repr(b) if repr(b) in summary["per_budget"] else str(b)]
        c = np.array([r["correct_indep"] for r in sub])
        ce = np.array([r["correct_emp"] for r in sub])
        pi = np.array([r["pa_indep"] for r in sub])
        pe = np.array([r["pa_emp_same_set"] for r in sub])
        exact = {
            "accuracy_indep_selection": c.mean(), "correct_indep_selection": c.sum(),
            "mean_cost_indep_selection": np.mean([r["cost_indep"] for r in sub]),
            "accuracy_emp_selection": ce.mean(), "mean_cost_emp_selection": np.mean([r["cost_emp"] for r in sub]),
            "mean_set_size_indep": np.mean([r["size_indep"] for r in sub]),
        }
        for key, val in exact.items():
            if abs(val - s[key]) > AGG_TOL * max(1.0, abs(val)):
                agg_bad.append((b, key, float(val), s[key]))
        for key, x in (("overstatement_indep", pi - c), ("overstatement_emp", pe - c),
                       ("brier_diff_indep_minus_emp", (pi - c) ** 2 - (pe - c) ** 2)):
            lo, hi = boot_ci(x)
            if abs(x.mean() - s[key][0]) > AGG_TOL:
                agg_bad.append((b, key, float(x.mean()), s[key][0]))
            boot_worst = max(boot_worst, abs(lo - s[key][1]), abs(hi - s[key][2]))
            recomputed[f"{key}@{b}"] = [float(x.mean()), lo, hi]
        groups = {}
        for r in sub:
            g = size_group(r["size_indep"])
            if g:
                groups.setdefault(g, []).append(r)
        if set(groups) != set(s["by_set_size"]):
            agg_bad.append((b, "by_set_size keys", sorted(groups), sorted(s["by_set_size"])))
        for g, rs in groups.items():
            got = s["by_set_size"].get(g, {})
            if got.get("n") != len(rs) or abs(np.mean([r["pa_indep"] - r["correct_indep"] for r in rs]) - got.get("overstatement_indep", 9)) > AGG_TOL \
                    or abs(np.mean([r["pa_emp_same_set"] - r["correct_indep"] for r in rs]) - got.get("overstatement_emp", 9)) > AGG_TOL:
                agg_bad.append((b, f"by_set_size {g}"))
        for k in range(8):
            rs = [r for r in sub if r["cluster"] == k]
            got = s["by_cluster"].get(str(k), {})
            if got.get("n") != len(rs) or abs(np.mean([r["pa_indep"] - r["correct_indep"] for r in rs]) - got.get("overstatement_indep", 9)) > AGG_TOL:
                agg_bad.append((b, f"by_cluster {k}"))
        ib = int(np.sum(c > ce))
        eb = int(np.sum(ce > c))
        d = s["selection_discordant"]
        if (d["indep_better"], d["emp_better"]) != (ib, eb) or abs(d["mcnemar_exact_p"] - mcnemar_exact(ib, eb)) > 1e-12:
            agg_bad.append((b, "selection_discordant", (ib, eb), d))
    pooled = {}
    for r in rows:
        g = size_group(r["size_indep"])
        if g:
            pooled.setdefault(g, []).append(r)
    for g, rs in pooled.items():
        got = summary["pooled_by_set_size_all_budgets"].get(g, {})
        if got.get("n") != len(rs) or abs(np.mean([r["pa_indep"] - r["correct_indep"] for r in rs]) - got.get("overstatement_indep", 9)) > AGG_TOL:
            agg_bad.append(("pooled", g))
    if set(pooled) != set(summary["pooled_by_set_size_all_budgets"]):
        agg_bad.append(("pooled keys", sorted(pooled)))
    add("every summary.json point value and count recomputed from per_query.jsonl", not agg_bad,
        f"{len(agg_bad)} mismatches {agg_bad[:3]}")
    add(f"bootstrap bounds within {BOOT_TOL} of an independent percentile bootstrap (10,000 resamples)",
        boot_worst <= BOOT_TOL, f"max bound difference {boot_worst:.5f}")

    prim = [r for r in rows if r["budget"] == PRIMARY]
    raw_gap = []
    for r in prim:
        k = int(model.test_lab[r["i"]])
        ci = model.idx(r["set_indep"])
        raw_gap.append(model.pa_indep(k, ci) - model.vote(k, ci, model.test_correct[r["i"]]))
    est = float(np.mean(raw_gap))
    lo, hi = boot_ci(raw_gap)
    if lo > 0 and phi > 0:
        decision = "supported, below the practical margin" if hi <= MARGIN else "supported"
    elif -MARGIN <= lo and hi <= MARGIN and lo <= 0 <= hi:
        decision = "tie"
    elif hi < 0:
        decision = "refuted"
    else:
        decision = "inconclusive"
    s_prim = summary["per_budget"]["0.0001"]["overstatement_indep"]
    add("primary endpoint from raw data equals the reported point estimate", abs(est - s_prim[0]) < 1e-9,
        f"recomputed {est:.6f}, reported {s_prim[0]:.6f}")
    clusters_pos = sum(summary["per_budget"]["0.0001"]["by_cluster"][str(k)]["overstatement_indep"] > 0 for k in range(8))
    empty_1e5 = sum(1 for r in rows if r["budget"] == 1e-5 and r["size_indep"] == 0)
    recomputed.update({
        "primary_endpoint": est, "primary_ci95": [lo, hi], "primary_half_width": (hi - lo) / 2,
        "decision": decision, "mechanism_phi": phi, "correct_of_432_at_1e-4": float(np.sum([r["correct_indep"] for r in prim])),
        "clusters_positive_at_1e-4": clusters_pos, "empty_sets_at_1e-5": empty_1e5,
    })
    return checks, recomputed


def raw_status(model, train, test, hashes_expected, data_paths):
    got = {n: sha256(p) for n, p in data_paths.items()}
    bad = [n for n in got if got[n] != hashes_expected.get(n)]
    overlap = len({r["query_raw"] for r in train} & {r["query_raw"] for r in test})
    return {"ok": not bad, "detail": f"{len(got) - len(bad)} of {len(got)} match", "disjoint": overlap == 0,
            "overlap": overlap, "hashes": got}


def corruptions(rows, summary):
    """Each returns (name, rows, summary, model_patch) with one planted change."""
    out = []
    j = next(n for n, r in enumerate(rows) if r["budget"] == PRIMARY)
    r2 = copy.deepcopy(rows); r2[j], r2[j + 1] = r2[j + 1], r2[j]
    out.append(("reorder: swap two lines", r2, summary, None))
    r2 = copy.deepcopy(rows)
    a, b = j + 5, next(n for n in range(j + 6, j + 432) if rows[n]["pa_indep"] != rows[j + 5]["pa_indep"])
    r2[a]["i"], r2[b]["i"] = r2[b]["i"], r2[a]["i"]
    r2.sort(key=lambda r: (BUDGETS.index(r["budget"]), r["i"]))
    out.append(("reorder: swap the query ids of two primary-budget rows, then re-sort", r2, summary, None))
    r2 = copy.deepcopy(rows); r2[j + 7]["pa_indep"] += 0.01
    out.append(("score change: pa_indep + 0.01 on one row", r2, summary, None))
    s2 = copy.deepcopy(summary); s2["per_budget"]["0.0001"]["overstatement_indep"][0] += 0.001
    out.append(("score change: primary point estimate + 0.001 in summary.json", rows, s2, None))
    r2 = copy.deepcopy(rows)
    t = next(n for n in range(j, j + 432) if len(rows[n]["set_indep"]) >= 2)
    unused = next(m for m in MODELS if m not in rows[t]["set_indep"])
    r2[t]["set_indep"] = r2[t]["set_indep"][:-1] + [unused]
    out.append(("membership change: replace one model in a selected set", r2, summary, None))
    r2 = copy.deepcopy(rows); r2[j + 9]["cluster"] = (r2[j + 9]["cluster"] + 1) % 8
    out.append(("membership change: move one query to another cluster", r2, summary, None))
    r2 = copy.deepcopy(rows)
    tgt = rows[j + 11]
    src = next(r for r in rows[j:j + 432] if (r["cluster"], r["pa_indep"], r["correct_indep"]) != (tgt["cluster"], tgt["pa_indep"], tgt["correct_indep"]))
    r2[j + 11] = dict(copy.deepcopy(src), i=tgt["i"])
    out.append(("membership change: one query's result replaced by another query's", r2, summary, None))
    r2 = copy.deepcopy(rows)
    f = next(n for n in range(j, j + 432) if rows[n]["correct_indep"] == 1.0)
    r2[f]["correct_indep"] = 0.0
    out.append(("label flip: realized vote score 1 -> 0 on one row", r2, summary, None))
    out.append(("label flip: one test reference answer flipped in the raw data", rows, summary, "flip_test_label"))
    return out


MODELS = []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pkg")
    ap.add_argument("--run", default="results/extension-run")
    ap.add_argument("--out", default="results/extension-validation.json")
    a = ap.parse_args()
    run_dir = os.path.join(a.pkg, a.run)
    pq, sm = os.path.join(run_dir, "per_query.jsonl"), os.path.join(run_dir, "summary.json")
    proto = os.path.join(a.pkg, "PROTOCOL.md")
    rows = [json.loads(line) for line in open(pq)]
    summary = json.load(open(sm))
    train, test, emb = load_data()
    model = Model(train, test, emb)
    MODELS.extend(model.models)
    data_paths = {n: os.path.join(DATA, n) for n in FILES.values()}
    raw = raw_status(model, train, test, protocol_hashes(open(proto).read()), data_paths)

    checks, recomputed = run_checks(rows, summary, model, raw)
    passed = all(c["ok"] for c in checks)

    tests = []
    for name, r2, s2, patch in corruptions(rows, summary):
        m2 = model
        raw2 = raw
        if patch == "flip_test_label":
            m2 = copy.copy(model)
            m2.test_correct = model.test_correct.copy()
            q = next(r["i"] for r in rows if r["budget"] == PRIMARY and r["correct_indep"] == 1.0)
            m2.test_correct[q] = ~m2.test_correct[q]
            raw2 = dict(raw, ok=False, detail="test csv bytes changed, sha256 no longer matches PROTOCOL.md")
        c2, _ = run_checks(r2, s2, m2, raw2)
        failed = [c["name"] for c in c2 if not c["ok"]]
        tests.append({"name": name, "rejected": bool(failed), "caught_by": failed})

    rec = {
        "validator": "validate/validate_extension.py",
        "label": "separately implemented local validation",
        "inputs": {os.path.relpath(p, a.pkg): sha256(p) for p in (pq, sm, proto)},
        "data_inputs": raw["hashes"],
        "passed": passed and all(t["rejected"] for t in tests),
        "checks": checks,
        "corruption_tests": tests,
        "recomputed": recomputed,
        "not_covered": [
            "the selector itself: the validator checks the reported sets against the budget and rescores them, but does not re-derive which set the PA-greedy rule picks",
            "per-model call costs: token counts and Table 4 prices were not recomputed; costs are checked only against the budget and for equal sets",
        ],
    }
    out = os.path.join(a.pkg, a.out)
    with open(out, "x") as f:
        json.dump(rec, f, indent=1)
    print(json.dumps({"passed": rec["passed"], "failed_checks": [c for c in checks if not c["ok"]],
                      "corruptions_rejected": sum(t["rejected"] for t in tests), "of": len(tests),
                      "primary": recomputed["primary_endpoint"], "ci": recomputed["primary_ci95"],
                      "decision": recomputed["decision"]}, indent=1))
    return 0 if rec["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
