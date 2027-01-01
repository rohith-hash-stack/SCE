"""Paired tests for (task, seed) outcomes that are clustered by task (docs/r4/phase3/STUDY_PLAN.md §3). Deterministic.

Each task t is run under both arms on the same S seeds. Per task:
- b_t = seeds where only arm A solved;
- c_t = seeds where only arm B solved;
- d_t = (c_t − b_t) / S, the task's paired win-rate difference.

Pairs from one task share the task's difficulty, so they are not independent. All the tests here treat **the task**
as the unit.

| Function | What it is | Role in the plan |
|---|---|---|
| `sign_flip_test` | paired permutation (sign-flip) test of mean d_t over tasks; exact when at most 20 tasks have d_t ≠ 0, else 200,000 random flips (seed 0) | **primary** |
| `obuchowski` | cluster-adjusted McNemar (Obuchowski 1998): (C − B)² / V, V = K/(K−1) Σ_t ((c_t − b_t) − (C − B)/K)², χ²₁ | reported with the primary |
| `durkalski` | cluster-adjusted McNemar (Durkalski et al. 2003): (C − B)² / Σ_t (c_t − b_t)², χ²₁, the large-sample form of the sign-flip test | reported with the primary |
| `clustered_se` | the paired difference in solve rate with a clustered standard error (Miller 2024, "Adding error bars to evals": the per-question differences summed within each cluster), and its 95% CI | reported with the primary |
| `mcnemar_exact` | the naive exact McNemar on all (task, seed) pairs as if independent | secondary, descriptive only |
"""
from __future__ import annotations

import itertools
import math
import random
from math import comb

ALPHA = 0.05
EXACT_MAX = 20
N_FLIPS = 200_000


def per_task(pairs) -> dict:
    """`pairs`: iterable of (task, a_solved, b_solved). Returns {task: (b_t, c_t, n_t)}."""
    out: dict = {}
    for t, a, b in pairs:
        bt, ct, nt = out.get(t, (0, 0, 0))
        out[t] = (bt + (bool(a) and not bool(b)), ct + (bool(b) and not bool(a)), nt + 1)
    return out


def sign_flip_test(d: list[float], seed: int = 0, n_flips: int = N_FLIPS) -> dict:
    """Two-sided paired permutation test of mean(d) = 0 by flipping the sign of each task's difference."""
    nz = [x for x in d if x != 0]
    obs = abs(sum(nz))
    if not nz:
        return {"p": 1.0, "mean": 0.0, "exact": True, "nonzero_tasks": 0}
    if len(nz) <= EXACT_MAX:
        hit = total = 0
        for signs in itertools.product((1, -1), repeat=len(nz)):
            total += 1
            hit += abs(sum(s * x for s, x in zip(signs, nz))) >= obs - 1e-12
        p, exact = hit / total, True
    else:
        rng = random.Random(seed)
        hit = sum(abs(sum(x if rng.random() < 0.5 else -x for x in nz)) >= obs - 1e-12 for _ in range(n_flips))
        p, exact = (hit + 1) / (n_flips + 1), False
    return {"p": p, "mean": sum(d) / len(d), "exact": exact, "nonzero_tasks": len(nz)}


def _chi2_sf1(x: float) -> float:
    return math.erfc(math.sqrt(max(x, 0.0) / 2))


def obuchowski(b: list[int], c: list[int]) -> dict:
    K = len(b)
    diffs = [ci - bi for bi, ci in zip(b, c)]
    D = sum(diffs)
    V = K / (K - 1) * sum((x - D / K) ** 2 for x in diffs) if K > 1 else 0.0
    if V == 0:
        return {"stat": 0.0 if D == 0 else float("inf"), "p": 1.0 if D == 0 else 0.0}
    stat = D * D / V
    return {"stat": stat, "p": _chi2_sf1(stat)}


def durkalski(b: list[int], c: list[int]) -> dict:
    diffs = [ci - bi for bi, ci in zip(b, c)]
    V = sum(x * x for x in diffs)
    D = sum(diffs)
    if V == 0:
        return {"stat": 0.0, "p": 1.0}
    stat = D * D / V
    return {"stat": stat, "p": _chi2_sf1(stat)}


def clustered_se(b: list[int], c: list[int], n: list[int]) -> dict:
    """Difference in solve rate (B − A) over all pairs, its clustered SE (pairs summed within each task), 95% CI."""
    N = sum(n)
    diffs = [ci - bi for bi, ci in zip(b, c)]
    mean = sum(diffs) / N
    var = sum((x - mean * nt) ** 2 for x, nt in zip(diffs, n)) / N ** 2
    se = math.sqrt(var)
    naive = math.sqrt(sum(bi + ci for bi, ci in zip(b, c)) / N ** 2 - mean ** 2 / N) if N else 0.0
    return {"diff": mean, "se_clustered": se, "se_naive": naive, "ci95": (mean - 1.96 * se, mean + 1.96 * se)}


def mcnemar_exact(B: int, C: int) -> dict:
    d = B + C
    if d == 0:
        return {"p": 1.0}
    k = min(B, C)
    p = min(1.0, 2 * sum(comb(d, i) for i in range(k + 1)) / 2 ** d)
    return {"p": p}


def analyse(pairs) -> dict:
    """The pre-registered analysis of one comparison: arm A vs arm B over (task, seed) pairs."""
    pt = per_task(pairs)
    tasks = sorted(pt)
    b = [pt[t][0] for t in tasks]
    c = [pt[t][1] for t in tasks]
    n = [pt[t][2] for t in tasks]
    d = [(ci - bi) / ni for bi, ci, ni in zip(b, c, n)]
    return {"tasks": len(tasks), "pairs": sum(n), "only_A": sum(b), "only_B": sum(c),
            "primary_sign_flip": sign_flip_test(d), "obuchowski": obuchowski(b, c), "durkalski": durkalski(b, c),
            "clustered_se": clustered_se(b, c, n), "secondary_naive_mcnemar": mcnemar_exact(sum(b), sum(c))}
