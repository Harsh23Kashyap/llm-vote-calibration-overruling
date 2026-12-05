"""Correctness probability of an LLM ensemble on binary classification, two ways.

Written for this package from the method description in arXiv 2501.04901v4 (Sections 2 and 3). No code
from the authors' repository is copied. The paper's estimate PA(S) assumes the models err independently.
The alternative here scores the same weighted vote on the historical queries of the query's cluster, so
it keeps whatever correlation the errors have.
"""
import csv
import hashlib
import itertools
import json
import sys

import numpy as np
from sklearn.cluster import KMeans

# Table 4 of the paper: USD per 1M input and output tokens, keyed by the column names in the answer table.
PRICE = {
    "gpt-4o-mini": (0.15, 0.6), "gpt-4o": (5.0, 15.0), "gemini-1.5-flash-002": (0.075, 0.3),
    "gemini-1.5-pro-002": (3.5, 10.5), "gemini-1.0-pro": (0.5, 1.5), "Phi-3-mini-4k-instruct": (0.13, 0.52),
    "Phi-3.5-mini-instruct": (0.13, 0.52), "Phi-3-small-8k-instruct": (0.15, 0.6),
    "Phi-3-medium-4k-instruct": (0.17, 0.68), "llama-3-8B": (0.055, 0.055), "llama-3-70B": (0.35, 0.4),
    "mixtral-8x7B": (0.24, 0.24),
}
P_CLIP = 1e-6
_PATTERNS = {}


def read_table(path):
    """Rows of the answer table as (query_raw, correct flags per model), plus the model names.

    An answer outside {yes, no} after removing spaces and newlines counts as wrong.
    """
    csv.field_size_limit(sys.maxsize)
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    header = rows[0]
    models = header[3:]
    queries, correct = [], []
    for r in rows[1:]:
        ref = r[2].replace("\n", "").replace(" ", "")
        answers = [a.replace("\n", "").replace(" ", "") for a in r[3:]]
        queries.append(r[0])
        correct.append([a == ref for a in answers])
    return queries, np.array(correct, dtype=bool), models


def dev_split(queries):
    """Development evaluation rows: int(sha256(query_raw), 16) % 5 == 0."""
    return np.array([int(hashlib.sha256(q.encode()).hexdigest(), 16) % 5 == 0 for q in queries])


def embedding_key(query_raw):
    return query_raw.split("\n")[0].replace("Context:", "")


def load_embeddings(path, queries):
    with open(path) as f:
        table = json.load(f)
    return np.array([table[embedding_key(q)] for q in queries], dtype=float)


def query_costs(queries, models, encoder):
    """Cost of one call per model: input tokens of query_raw at the input price plus one output token."""
    n_in = np.array([len(encoder.encode(q)) for q in queries], dtype=float)
    pin = np.array([PRICE[m][0] for m in models]) / 1e6
    pout = np.array([PRICE[m][1] for m in models]) / 1e6
    return n_in[:, None] * pin[None, :] + pout[None, :]


class Clusters:
    """k-means over historical embeddings; per-cluster success probability of every model."""

    def __init__(self, emb, correct, n_clusters=8, seed=191):
        self.km = KMeans(n_clusters=n_clusters, random_state=seed, n_init="auto").fit(emb)
        self.labels = self.km.labels_
        self.correct = correct
        self.p = np.vstack([correct[self.labels == c].mean(axis=0) for c in range(n_clusters)])
        self.p = np.clip(self.p, P_CLIP, 1 - P_CLIP)

    def assign(self, emb):
        d = ((emb[:, None, :] - self.km.cluster_centers_[None, :, :]) ** 2).sum(axis=2)
        return d.argmin(axis=1)


def vote_score(correct_rows, w):
    """Per row: 1 if the weighted vote is right, 0.5 on a tie, 0 if wrong (binary case)."""
    margin = (np.where(correct_rows, 1.0, -1.0) * w).sum(axis=1)
    return np.where(np.isclose(margin, 0.0, atol=1e-12), 0.5, (margin > 0).astype(float))


def weights(p):
    return np.log(p / (1 - p))


def pa_independent(p):
    """Exact PA(S) for K = 2 when errors are independent: enumerate all 2^|S| correctness patterns."""
    p = np.asarray(p, dtype=float)
    if p.size == 0:
        return 0.0
    if p.size not in _PATTERNS:
        _PATTERNS[p.size] = np.array(list(itertools.product([True, False], repeat=p.size)))
    patterns = _PATTERNS[p.size]
    prob = np.where(patterns, p, 1 - p).prod(axis=1)
    return float((prob * vote_score(patterns, weights(p))).sum())


def pa_empirical(rows_correct, p):
    """Share of the cluster's historical queries on which the same weighted vote is right (ties 0.5)."""
    if rows_correct.shape[1] == 0 or rows_correct.shape[0] == 0:
        return 0.0
    return float(vote_score(rows_correct, weights(np.asarray(p, dtype=float))).mean())


def select(p, cost, budget, pa):
    """Budgeted greedy on marginal PA gain per unit cost, guarded by the best single affordable model.

    Models whose cost exceeds the remaining budget are skipped. A model with zero marginal gain may be
    added, because with two classes the second model of a pair never changes the vote on its own.
    Returns the chosen model indices in the order they were added.
    """
    affordable = [i for i in range(len(p)) if cost[i] <= budget]
    if not affordable:
        return []
    single = max(affordable, key=lambda i: (p[i], -cost[i]))
    chosen, spent, current = [], 0.0, 0.0
    while True:
        best, best_key = None, None
        for i in range(len(p)):
            if i in chosen or spent + cost[i] > budget:
                continue
            gain = pa(chosen + [i]) - current
            if gain < -1e-12:
                continue
            key = (gain / cost[i], p[i])
            if best_key is None or key > best_key:
                best, best_key = i, key
        if best is None:
            break
        chosen.append(best)
        spent += cost[best]
        current = pa(chosen)
    return chosen if current >= p[single] else [single]


def answer_correct(correct_row, members, p):
    """Realized correctness of the weighted vote of `members` on one query (ties 0.5)."""
    return float(vote_score(correct_row[members][None, :], weights(p[members]))[0])


def error_phi(correct):
    """Mean and matrix of pairwise phi coefficients between the models' error indicators."""
    err = (~correct).astype(float)
    sd = err.std(axis=0)
    keep = sd > 0
    m = np.corrcoef(err[:, keep].T)
    iu = np.triu_indices(m.shape[0], k=1)
    return float(m[iu].mean()), m


def bootstrap_mean_ci(values, n_boot, seed, level=0.95):
    rng = np.random.default_rng(seed)
    values = np.asarray(values, dtype=float)
    idx = rng.integers(0, len(values), size=(n_boot, len(values)))
    means = values[idx].mean(axis=1)
    lo, hi = np.quantile(means, [(1 - level) / 2, 1 - (1 - level) / 2])
    return float(values.mean()), float(lo), float(hi)
