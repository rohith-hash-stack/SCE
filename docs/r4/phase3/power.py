"""Pre-registered power check for docs/r4/phase3/STUDY_PLAN.md, with within-task clustering. Deterministic (seeded).

    python docs/r4/phase3/power.py [OUT.json]

**Model.** K tasks, S seeds, both arms on every (task, seed).

- **Per task.** Each task draws its own outcome probabilities (only A solves, only B solves, both or neither) from a
  Dirichlet with mean (p10, p01, 1 − p10 − p01) and concentration κ = (1 − ρ) / ρ. Each indicator then has
  intra-task correlation ρ (the ICC; ρ = 0 is independent pairs).
- **Per seed.** Each seed draws its category from the task's probabilities.
- **Repetitions.** 4,000 per cell, NumPy seed 20261217.

**Tests, α = 0.05 two-sided** (`clustered.py`):

- **primary:** the task-level paired sign-flip permutation test on d_t = (c_t − b_t) / S, here with 2,000 random
  flips per replicate;
- **Obuchowski:** the cluster-adjusted McNemar test;
- **naive:** the exact McNemar test on all K × S pairs (secondary, descriptive), shown to make the clustering cost
  visible. Its type-I error rate under clustering is in the `size` rows.

**Fixed budgets** (`fixed_budget`): about 78 and 156 (task, seed) pairs, split as M tasks × K seeds (K = 1, 2, 3)
at ICC 0.25, 0.44 and 0.60. Each row gives N_eff = M·K / (1 + (K − 1)·ICC) and the primary's power for true gains of
+8, +10, +12 and +14 points at 20% discordance.

**Planning anchor, from the confirmation study.** PRISM_GW_N vs BASELINE_LSP, 30 tasks × 3 seeds:

- the ICC of "discordant" is **0.44**, and of "only N solves" 0.64;
- discordance is 12 / 90, with N winning 9 of the 12.
"""
from __future__ import annotations

import json
import sys
from math import comb

import numpy as np

ALPHA = 0.05
REPS = 4000
FLIPS = 2000
SEED = 20261217


def _naive_reject(B: np.ndarray, C: np.ndarray) -> np.ndarray:
    out = np.zeros(len(B), dtype=bool)
    cache: dict = {}
    for i, (b, c) in enumerate(zip(B.tolist(), C.tolist())):
        d, k = b + c, min(b, c)
        if d == 0:
            continue
        key = (d, k)
        if key not in cache:
            cache[key] = min(1.0, 2 * sum(comb(d, j) for j in range(k + 1)) / 2 ** d)
        out[i] = cache[key] <= ALPHA
    return out


def simulate(K: int, S: int, p10: float, p01: float, rho: float, rng: np.random.Generator,
             null_tasks: int = 0) -> dict:
    """Rejection rates of the three tests. `null_tasks` of the K tasks have no effect (p10 = p01 = their mean)."""
    probs = np.array([p10, p01, 1 - p10 - p01])
    base = np.tile(probs, (K, 1))
    if null_tasks:
        m = (p10 + p01) / 2
        base[K - null_tasks:] = [m, m, 1 - 2 * m]
    if rho > 0:
        kappa = (1 - rho) / rho
        alpha = np.maximum(base * kappa, 1e-9)                       # (K, 3)
        g = rng.gamma(alpha[None, :, :], 1.0, size=(REPS, K, 3))
        P = g / g.sum(axis=2, keepdims=True)
    else:
        P = np.broadcast_to(base, (REPS, K, 3))
    u = rng.random((REPS, K, S))
    cum0, cum1 = P[..., 0:1], P[..., 0:1] + P[..., 1:2]
    b = (u < cum0).sum(axis=2)                                       # only A
    c = ((u >= cum0) & (u < cum1)).sum(axis=2)                       # only B
    diff = (c - b).astype(float)                                     # (REPS, K)
    # primary: sign-flip permutation on per-task differences
    flips = rng.choice([-1.0, 1.0], size=(FLIPS, K))
    obs = np.abs(diff.sum(axis=1))
    null = np.abs(diff @ flips.T)                                    # (REPS, FLIPS)
    p_perm = (1 + (null >= obs[:, None] - 1e-9).sum(axis=1)) / (FLIPS + 1)
    rej_perm = (p_perm <= ALPHA) & (obs > 0)
    # Obuchowski
    D = diff.sum(axis=1)
    V = K / (K - 1) * ((diff - D[:, None] / K) ** 2).sum(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        stat = np.where(V > 0, D * D / V, 0.0)
    from math import erfc, sqrt
    p_obu = np.array([erfc(sqrt(s / 2)) for s in stat])
    rej_obu = (p_obu <= ALPHA) & (V > 0)
    rej_naive = _naive_reject(b.sum(axis=1), c.sum(axis=1))
    return {"primary_sign_flip": round(float(rej_perm.mean()), 3), "obuchowski": round(float(rej_obu.mean()), 3),
            "naive_mcnemar": round(float(rej_naive.mean()), 3)}


def n_eff(m: int, k: int, icc: float) -> float:
    """Effective number of independent pairs for M tasks x K seeds at intra-task correlation ICC (design effect)."""
    return m * k / (1 + (k - 1) * icc)


#: The fixed-budget comparison (STUDY_PLAN.md §4c): the same number of (task, seed) pairs split as M tasks x K seeds.
BUDGETS = {"~78 pairs (~33 GPU-h, ~1 Kaggle week)": 78, "~156 pairs (~65 GPU-h, ~2 Kaggle weeks)": 156}
FIXED_K = (1, 2, 3)
FIXED_ICC = (0.25, 0.44, 0.60)
FIXED_GAINS = (0.08, 0.10, 0.12, 0.14)
FIXED_DISCORDANCE = 0.20          # share of pairs where the arms disagree; the gain sets how they split


def fixed_budget(rng: np.random.Generator) -> dict:
    out = {"discordance": FIXED_DISCORDANCE, "rows": []}
    for label, pairs in BUDGETS.items():
        for k in FIXED_K:
            m = pairs // k
            for icc in FIXED_ICC:
                row = {"budget": label, "pairs": m * k, "K_seeds": k, "M_tasks": m, "ICC": icc,
                       "N_eff": round(n_eff(m, k, icc), 1)}
                for g in FIXED_GAINS:
                    p01 = (FIXED_DISCORDANCE + g) / 2
                    p10 = (FIXED_DISCORDANCE - g) / 2
                    row[f"power_+{round(g * 100)}pp"] = simulate(m, k, p10, p01, icc, rng)["primary_sign_flip"]
                out["rows"].append(row)
    return out


V2_DESIGNS = ((81, 1), (127, 1), (81, 2))    # tasks_bugfix_v2.json (81), with its 46 reserve tasks (127), K seeds


def v2_pool(rng: np.random.Generator) -> dict:
    """Power of the primary on the v2 bug-fix pool (BUGFIX_TASKS_V2.md), at the fixed-budget discordance."""
    rows = []
    for m, k in V2_DESIGNS:
        for icc in FIXED_ICC:
            row = {"M_tasks": m, "K_seeds": k, "pairs": m * k, "ICC": icc, "N_eff": round(n_eff(m, k, icc), 1)}
            for g in FIXED_GAINS:
                p01, p10 = (FIXED_DISCORDANCE + g) / 2, (FIXED_DISCORDANCE - g) / 2
                row[f"power_+{round(g * 100)}pp"] = simulate(m, k, p10, p01, icc, rng)["primary_sign_flip"]
            rows.append(row)
            if k == 1:
                break                                  # with one seed the ICC does not enter
    return {"discordance": FIXED_DISCORDANCE, "rows": rows}


NO_ANCHOR_TASKS = (157, 250, 400)        # tasks_v4 (30) + bug-fix v2 (127); and what more tasks would buy
NO_ANCHOR_DISCORDANCE = (0.13, 0.20)    # R4's observed 12 / 90, and the fixed-budget assumption
NO_ANCHOR_GAINS = (0.04, 0.06, 0.08, 0.10)


def no_anchor(rng: np.random.Generator) -> dict:
    """docs/r4/phase4/NO_ANCHOR_DESIGN.md §5: one seed, the primary sign-flip test. With one seed the ICC does not
    enter. A net gain cannot exceed the discordance (every discordant pair going one way)."""
    rows = []
    for d in NO_ANCHOR_DISCORDANCE:
        for m in NO_ANCHOR_TASKS:
            row = {"M_tasks": m, "K_seeds": 1, "discordance": d}
            for g in NO_ANCHOR_GAINS:
                row[f"power_+{round(g * 100)}pp"] = (simulate(m, 1, (d - g) / 2, (d + g) / 2, 0.0, rng)
                                                     ["primary_sign_flip"] if g < d else None)
            rows.append(row)
    return {"rows": rows}


def main() -> None:
    rng = np.random.default_rng(SEED)
    rhos = (0.0, 0.1, 0.2, 0.44, 0.6)
    out: dict = {"model": __doc__.split("\n\n")[1], "alpha": ALPHA, "reps": REPS, "flips": FLIPS, "seed": SEED}

    # 1. size (type-I error) under clustering: no effect, 20% discordance
    out["size_27_tasks"] = {f"S={S}, ICC={r}": simulate(27, S, 0.10, 0.10, r, rng) for S in (3, 6, 9) for r in rhos}

    # 2. T vs R: 27 bug-fix tasks
    effects = {"disc 0.15, T wins 75% (net +0.075)": (0.0375, 0.1125),
               "disc 0.20, T wins 75% (net +0.10)": (0.05, 0.15),
               "disc 0.20, T wins 85% (net +0.14)": (0.03, 0.17),
               "disc 0.30, T wins 75% (net +0.15)": (0.075, 0.225)}
    grid = {}
    for name, (p10, p01) in effects.items():
        for S in (3, 6, 9):
            for r in rhos:
                grid[f"{name} | S={S} | ICC={r}"] = simulate(27, S, p10, p01, r, rng)
    out["T_vs_R_27_tasks"] = grid

    # 3. the 10 gradable feature tasks added (37 tasks): same effect, or no effect on them (T's packet there is the
    #    start packet only, with no traceback)
    add = {}
    for name in ("disc 0.20, T wins 75% (net +0.10)", "disc 0.20, T wins 85% (net +0.14)"):
        p10, p01 = effects[name]
        for S in (3, 6, 9):
            for r in (0.2, 0.44):
                add[f"{name} | S={S} | ICC={r} | 37 tasks, same effect"] = simulate(37, S, p10, p01, r, rng)
                add[f"{name} | S={S} | ICC={r} | 37 tasks, none on the 10"] = simulate(37, S, p10, p01, r, rng, 10)
    out["T_vs_R_37_tasks"] = add

    # 4. R vs BASELINE_LSP on tasks_v4 (30 tasks), at the confirmation study's rates
    rb = {}
    for S in (3, 6, 9):
        for r in (0.0, 0.2, 0.44, 0.6):
            rb[f"S={S} | ICC={r}"] = simulate(30, S, 3 / 90, 9 / 90, r, rng)
    out["R_vs_BASELINE_LSP_30_tasks"] = rb
    # 5. how power grows with tasks rather than seeds (realistic clustering)
    kg = {}
    for name in ("disc 0.20, T wins 75% (net +0.10)", "disc 0.20, T wins 85% (net +0.14)"):
        p10, p01 = effects[name]
        for r in (0.2, 0.44):
            for S in (3, 6):
                for K in (27, 40, 60, 80, 120):
                    kg[f"{name} | ICC={r} | S={S} | K={K}"] = simulate(K, S, p10, p01, r, rng)
    out["tasks_vs_seeds"] = kg

    # 6. fixed budgets: the same pairs as M tasks x K seeds (K = 1, 2, 3), N_eff and the primary's power
    out["fixed_budget"] = fixed_budget(rng)
    out["v2_pool"] = v2_pool(rng)
    out["no_anchor"] = no_anchor(rng)
    text = json.dumps(out, indent=1)
    if len(sys.argv) > 1:
        open(sys.argv[1], "w").write(text)
    print(text)


if __name__ == "__main__":
    main()
