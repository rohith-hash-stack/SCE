"""Phase 3 plan (docs/r4/phase3/STUDY_PLAN.md): the clustered paired tests and the bug-fix task prompt."""
from __future__ import annotations

import importlib.util
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _clustered():
    spec = importlib.util.spec_from_file_location("clustered", os.path.join(ROOT, "docs", "r4", "phase3",
                                                                            "clustered.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _pairs(per_task):
    """per_task: list of (b_t, c_t, both_t, neither_t) -> (task, a, b) pairs."""
    out = []
    for i, (b, c, both, neither) in enumerate(per_task):
        out += [(i, True, False)] * b + [(i, False, True)] * c + [(i, True, True)] * both + [(i, False, False)] * neither
    return out


def test_sign_flip_exact_and_symmetric():
    cl = _clustered()
    r = cl.sign_flip_test([1, 1, 1, 1, 1])
    assert r["exact"] and abs(r["p"] - 2 / 32) < 1e-12
    assert cl.sign_flip_test([0, 0])["p"] == 1.0
    assert abs(cl.sign_flip_test([1, -1, 2])["p"] - cl.sign_flip_test([-1, 1, -2])["p"]) < 1e-12


def test_confirmation_study_numbers():
    """The confirmation study's 30 tasks x 3 seeds: 8 tasks discordant (N +3, +3, +1, +1, +1; BASELINE -1 x3)."""
    cl = _clustered()
    per_task = [(0, 3, 0, 0)] * 2 + [(0, 1, 2, 0)] * 3 + [(1, 0, 2, 0)] * 3 + [(0, 0, 3, 0)] * 22
    res = cl.analyse(_pairs(per_task))
    assert (res["tasks"], res["pairs"], res["only_A"], res["only_B"]) == (30, 90, 3, 9)
    assert abs(res["secondary_naive_mcnemar"]["p"] - 0.1460) < 1e-3
    assert res["primary_sign_flip"]["exact"] and abs(res["primary_sign_flip"]["p"] - 0.34375) < 1e-9
    assert abs(res["durkalski"]["stat"] - 36 / 24) < 1e-9
    se = res["clustered_se"]
    assert se["se_clustered"] > se["se_naive"]                  # clustering widens the interval
    assert se["ci95"][0] < 0 < se["ci95"][1]


def test_obuchowski_zero_variance():
    cl = _clustered()
    assert cl.obuchowski([0, 0], [0, 0])["p"] == 1.0


def test_bugfix_prompt_names_only_tests():
    from harness.experiments.r4.bugfix_tasks import MAX_LISTED, prompt_for
    p = prompt_for({"tests/test_a.py": ["tests.test_a::test_x", "tests.test_a::test_y"]})
    assert "- tests/test_a.py::tests.test_a::test_x" in p and "Change the source code, not the tests." in p
    many = prompt_for({"t.py": [f"t::test_{i}" for i in range(MAX_LISTED + 3)]})
    assert "and 3 more" in many
