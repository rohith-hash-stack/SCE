"""Pre-registered power check for the paired comparisons of docs/r4/phase3/STUDY_PLAN.md: the exact (conditional)
McNemar test, two-sided, alpha 0.05, on paired (task, seed) outcomes. Pure Python; deterministic.

    python docs/r4/phase3/power.py

Power for n pairs with discordance probabilities p10 (only arm A solves) and p01 (only arm B solves) is computed
exactly: sum over the number of discordant pairs d ~ Binomial(n, p10 + p01) of the power of the exact binomial test
of k ~ Binomial(d, p01 / (p10 + p01)) against 1/2."""
from __future__ import annotations

import json
from functools import lru_cache
from math import comb

ALPHA = 0.05


@lru_cache(maxsize=None)
def _reject_set(d: int) -> tuple[int, ...]:
    """The k (of d discordant pairs) for which the two-sided exact McNemar test rejects at ALPHA."""
    if d == 0:
        return ()
    pmf = [comb(d, k) / 2 ** d for k in range(d + 1)]
    out = []
    for k in range(d + 1):
        lo = sum(pmf[:min(k, d - k) + 1])
        if min(1.0, 2 * lo) <= ALPHA:
            out.append(k)
    return tuple(out)


def power(n: int, p10: float, p01: float) -> float:
    pd = p10 + p01
    if pd <= 0:
        return 0.0
    q = p01 / pd
    total = 0.0
    for d in range(n + 1):
        wd = comb(n, d) * pd ** d * (1 - pd) ** (n - d)
        if wd < 1e-12:
            continue
        rej = _reject_set(d)
        total += wd * sum(comb(d, k) * q ** k * (1 - q) ** (d - k) for k in rej)
    return total


def n_for(p10: float, p01: float, target: float = 0.8, cap: int = 2000) -> int | None:
    lo = None
    for n in range(10, cap + 1, 5):
        if power(n, p10, p01) >= target:
            lo = n
            break
    return lo


def main() -> None:
    rows = {}
    # 1. R vs BASELINE_LSP on tasks_v4 (30 tasks x 3 seeds = 90 pairs). Planning values: the confirmation study's
    #    PRISM_GW_N vs BASELINE_LSP pairs (seeds 904-906): 72 both, 6 neither, 3 BASELINE_LSP only, 9 N only.
    obs = (3 / 90, 9 / 90)
    rows["R_vs_BASELINE_LSP"] = {
        "planning_values": "confirmation study, PRISM_GW_N vs BASELINE_LSP: p10 = 3/90, p01 = 9/90",
        "power_at_n": {n: round(power(n, *obs), 3) for n in (90, 120, 150, 180, 240, 270, 300)},
        "n_for_80pct": n_for(*obs),
        "hidden_renames_only (24 pairs: 0 / 9 observed)": {n: round(power(n, 0.0, 9 / 24), 3) for n in (24, 36, 48)},
    }
    # 2. T vs R: no paired data yet. A grid of discordance (total) and the share won by T.
    grid = {}
    for disc in (0.10, 0.15, 0.20, 0.30):
        for share in (0.65, 0.75, 0.85):
            p01, p10 = disc * share, disc * (1 - share)
            grid[f"disc={disc:.2f}, T share={share:.2f}"] = {
                "net_gain": round(p01 - p10, 3),
                "power_at_n": {n: round(power(n, p10, p01), 3) for n in (81, 108, 162)},
                "n_for_80pct": n_for(p10, p01)}
    rows["T_vs_R_grid"] = grid
    print(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
