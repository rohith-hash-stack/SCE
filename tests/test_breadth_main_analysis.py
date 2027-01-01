"""breadth/main_analysis.py on synthetic data only (the decision rule, deduplication, tasks needed, the model)."""
import math
import random

from harness.experiments.r4.breadth import main_analysis as ma


def test_decision_rule():
    assert ma.decide(0.10, 0.001, 0.3) == "GO"
    assert ma.decide(0.10, 0.0, 0.3) == "INCONCLUSIVE"          # the lower bound must be above 0
    assert ma.decide(0.09, 0.01, 0.2) == "INCONCLUSIVE"         # the mean must reach +0.10
    assert ma.decide(0.0, -0.1, 0.099) == "NO-GO"
    assert ma.decide(0.0, -0.1, 0.10) == "INCONCLUSIVE"         # the upper bound must be below +0.10
    assert ma.decide(0.3, 0.2, 0.4) == "GO"


def test_tasks_needed():
    d = [0.05 + (0.3 if i % 2 else -0.3) for i in range(32)]   # mean 0.05, below +0.10: the NO-GO side
    r = ma.tasks_needed(d)
    assert r["side"].startswith("NO-GO") and r["n"] == math.floor((1.96 * r["sd"] / 0.05) ** 2) + 1
    r = ma.tasks_needed([0.2 + (0.5 if i % 2 else -0.5) for i in range(32)])
    assert r["side"].startswith("GO") and r["n"] == math.floor((1.96 * r["sd"] / r["mean"]) ** 2) + 1


def test_distinct_counts_identical_transcripts_once():
    runs = [{"seed": 401, "signature": "a", "state": "scored", "resolved": True},
            {"seed": 402, "signature": "a", "state": "scored", "resolved": True},
            {"seed": 403, "signature": "b", "state": "scored", "resolved": False}]
    d = ma.distinct(runs)
    assert len(d) == 2 and ma.share(d, "resolved") == 0.5 and ma.share(runs, "resolved") == 2 / 3
    missing = [{"seed": 401, "signature": None, "state": "missing", "resolved": False},
               {"seed": 402, "signature": None, "state": "missing", "resolved": False}]
    assert len(ma.distinct(missing)) == 2                        # no transcript: each counts on its own


def test_the_mixed_model_recovers_a_known_effect():
    rnd = random.Random(7)
    obs = []
    for t in range(60):
        u0 = rnd.gauss(0, 1.0)
        for arm in (0, 1):
            p = 1 / (1 + math.exp(-(0.0 + 1.0 * arm + u0)))
            obs += [(f"t{t}", arm, int(rnd.random() < p)) for _ in range(6)]
    r = ma.glmm(obs)
    assert r["converged"] and 0.4 < r["arm_log_odds"] < 1.7
    assert r["or_ci95_wald"][0] < math.exp(1.0) < r["or_ci95_wald"][1]
