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


# ---------------------------------------------------------------- fixed budgets, name hints, v2 acceptance
def _power():
    spec = importlib.util.spec_from_file_location("power", os.path.join(ROOT, "docs", "r4", "phase3", "power.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_n_eff_design_effect():
    pw = _power()
    assert pw.n_eff(78, 1, 0.44) == 78
    assert abs(pw.n_eff(39, 2, 0.44) - 78 / 1.44) < 1e-9
    assert abs(pw.n_eff(26, 3, 0.6) - 78 / 2.2) < 1e-9


def test_fixed_budget_power_is_valid_and_k1_beats_k3_at_fixed_pairs():
    import numpy as np
    pw = _power()
    rng = np.random.default_rng(1)
    k1 = pw.simulate(78, 1, 0.03, 0.17, 0.44, rng)["primary_sign_flip"]
    k3 = pw.simulate(26, 3, 0.03, 0.17, 0.44, rng)["primary_sign_flip"]
    null = pw.simulate(26, 3, 0.10, 0.10, 0.44, rng)["primary_sign_flip"]
    assert k1 > k3 and null <= 0.06


def test_name_hint_labels():
    from harness.experiments.r4.name_hints import classify
    g = ["rich/console.py::Console.render_lines"]
    assert classify("- tests/test_console.py::test_render_lines_height", g, ["rich/console.py"])["label"] == \
        "exact_symbol"
    assert classify("- t.py::test_invalid_timedelta_field", ["src/m/fields.py::TimeDelta._deserialize"],
                    ["src/m/fields.py"])["label"] == "exact_symbol"
    assert classify("- tests/test_tags.py::test_no_abi3_in_threaded_interpreter",
                    ["src/packaging/tags.py::_is_threaded_cpython"], ["src/packaging/tags.py"])["label"] == \
        "partial_hint"
    assert classify("- tests/test_wrappers.py::TestJSON::test_bad_content_type",
                    ["src/werkzeug/wrappers/request.py::Request.on_json_loading_failed"],
                    ["src/werkzeug/wrappers/request.py"])["label"] == "no_hint"


def test_v2_acceptance_rule():
    from harness.experiments.r4.bugfix_tasks import accept
    task = {"start_patch": "+++ b/t.py\n+from pkg import helper\n"}
    ok = {"passed": True, "gate_check": {"gold": True, "empty": False}, "task": task,
          "leakage": {"leak_free": False, "visible_tests_seconds": 3.0, "fix_commit_in_history": False,
                      "hits": {"run_tests": {"fix_lines": ["from pkg import helper"], "message_lines": []}}}}
    assert accept(ok, 60) == (True, "accepted")            # the visible test's own line is not a leak
    slow = {**ok, "leakage": {**ok["leakage"], "visible_tests_seconds": 61.0}}
    assert not accept(slow, 60)[0] and "61.0 s > 60" in accept(slow, 60)[1]
    leak = {**ok, "leakage": {**ok["leakage"], "hits": {"prompt": {"fix_lines": ["x = fixed_value()"],
                                                                    "message_lines": []}}}}
    assert accept(leak, 60) == (False, "leakage")
    assert not accept({**ok, "gate_check": {"gold": True, "empty": True}}, 60)[0]
    assert accept({"passed": False, "reason": "no fail-to-pass test"}, 60)[1].startswith("gate:")


def test_v2_task_file_invariants():
    """tasks_bugfix_v2.json (BUGFIX_TASKS_V2.md): cap, cutoff, metadata, and the v1 tasks unchanged inside it."""
    import json
    d = os.path.join(ROOT, "harness", "experiments", "r4", "bugfix")
    v2 = json.load(open(os.path.join(d, "tasks_bugfix_v2.json")))["tasks"]
    v1 = {t["id"]: t for t in json.load(open(os.path.join(d, "tasks_bugfix_v1.json")))["tasks"]}
    excluded = set(json.load(open(os.path.join(d, "exclusions_v1.json")))["excluded"])
    per_repo: dict = {}
    for t in v2:
        per_repo[t["repo"]] = per_repo.get(t["repo"], 0) + 1
        m = t["v2_meta"]
        assert m["start_run_tests_seconds"] <= 60
        assert m["name_hint"] in ("exact_symbol", "partial_hint", "no_hint")
        assert t["fail_to_pass"] and t["done_gate"] and t["restore_scored_tests"]
        if t["id"] in v1:
            a = v1[t["id"]]
            assert (a["prompt"], a["fail_to_pass"], a["gold_files"]) == (t["prompt"], t["fail_to_pass"], t["gold_files"])
    assert max(per_repo.values()) <= 7
    assert len({t["id"] for t in v2}) == len(v2)
    assert not excluded & {t["id"] for t in v2}


def test_option_c_shard_manifest():
    """plan_option_c.json (STUDY_PLAN §8): 127 distinct tasks, capped 81 first, <= 10 pairs per shard, regenerable."""
    import json
    from harness.experiments.r4.bugfix_shards import build, MAX_PAIRS
    d = os.path.join(ROOT, "harness", "experiments", "r4", "bugfix")
    capped = json.load(open(os.path.join(d, "tasks_bugfix_v2.json")))["tasks"]
    all_tasks = json.load(open(os.path.join(d, "tasks_bugfix_v2_all.json")))["tasks"]
    plan = json.load(open(os.path.join(d, "plan_option_c.json")))
    assert json.loads(json.dumps(build(capped, all_tasks))) == plan
    ids = [p["task_id"] for s in plan["shards"] for p in s["pairs"]]
    assert len(ids) == len(set(ids)) == len(all_tasks) == 127
    cap = {t["id"] for t in capped}
    first = [p["task_id"] for s in plan["shards"] if s["group"] == "capped_81" for p in s["pairs"]]
    assert set(first) == cap and ids[:len(cap)] == first
    assert all(len(s["pairs"]) <= MAX_PAIRS and s["slowest_decile_hours"] < 12 for s in plan["shards"])
    assert all(w["gpu_hours_if_35pct_slower"] <= 30 for w in plan["weeks"].values())
    assert "bf-pydantic-ai-d2863ab2" not in ids
    for t in all_tasks:
        assert t["v2_meta"]["start_run_tests_seconds"] <= 60
