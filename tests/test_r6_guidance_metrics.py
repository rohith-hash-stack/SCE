"""R6: one measurement standard (L1-L4, L5 as context) for every gateway message, computed offline from run logs
(`harness/experiments/r4/guidance_metrics.py`; `docs/R1_R7_IMPLEMENTATION.md`, R6)."""
import json

from harness.experiments.r4.guidance_metrics import measure_dir, measure_run, summarise


def T(turn, tool, args=None, head="x", **flags):
    return {"turn": turn, "tool": tool, "args": args or {}, "output_head": head, **flags}


def IV(turn, kind, pending=None, outcome="followed"):
    return {"turn": turn, "type": kind, "pending_at": pending, "outcome": outcome}


def test_message_on_the_last_turn_is_not_computable():
    turns = [T(1, "read_file"), T(2, "done", head="PRISM gateway: not finished yet")]
    r = measure_run(turns, [IV(2, "block_done", 3, "prevented")], resolved=False)[0]
    assert r["not_computable"].startswith("last turn")
    assert all(r[k] is None for k in ("L1_next_action_new", "L2_state_changed", "L3_pending_decreased",
                                      "L4_validation_improved"))
    assert r["legacy_outcome"] == "prevented"                       # kept for comparison only


def test_a_block_is_not_a_success_for_not_being_overridden():
    turns = [T(1, "done", head="blocked"), T(2, "read_file", {"path": "a"}), T(3, "read_file", {"path": "a"},
                                                                                     loop_refused=True)]
    r = measure_run(turns, [IV(1, "block_done", 2, "prevented")])[0]
    assert r["L1_next_action_new"] is True and r["L2_state_changed"] is False and r["L3_pending_decreased"] is False


def test_an_applied_edit_without_less_pending_is_l2_not_l3():
    turns = [T(1, "edit_file", head="edited a.py at line 1"), T(2, "edit_file", head="edited b.py at line 3"),
             T(3, "read_file")]
    ivs = [IV(1, "worklist", 4), IV(2, "worklist", 4)]
    r = measure_run(turns, ivs)[0]
    assert r["L2_state_changed"] is True and r["L3_pending_decreased"] is False


def test_pending_decrease_and_refused_repeat():
    turns = [T(1, "read_file", {"p": 1}), T(2, "read_file", {"p": 1}, loop_refused=True),
             T(3, "edit_file", head="edited a.py at line 2"), T(4, "read_file")]
    ivs = [IV(1, "stall", 3), IV(3, "worklist", 2)]
    r = measure_run(turns, ivs)[0]
    assert r["L1_next_action_new"] is False and r["refused_repeat_in_window"] is True
    assert r["L2_state_changed"] is True and r["L3_pending_decreased"] is True


def test_l4_needs_a_baseline_and_a_later_run():
    turns = [T(1, "run_tests", head="t.py: 5 passed, 3 failed, 0 skipped"), T(2, "edit_file", head="edited a.py"),
             T(3, "run_tests", head="t.py: 7 passed, 1 failed, 0 skipped"), T(4, "read_file")]
    ivs = [IV(2, "worklist", 1), IV(1, "suggest_tool", 1)]
    by = {r["type"]: r for r in measure_run(turns, ivs)}
    assert by["worklist"]["L4_validation_improved"] is True
    assert by["suggest_tool"]["L4_validation_improved"] is None        # no test run before it


def test_zero_pending_is_not_computable_for_l3():
    turns = [T(1, "edit_file", head="edited a.py"), T(2, "done")]
    r = measure_run(turns, [IV(1, "worklist", 0)])[0]
    assert r["L3_pending_decreased"] is None


def test_summary_counts_yes_over_computable():
    turns = [T(1, "edit_file", head="edited a.py"), T(2, "edit_file", head="edited a.py"), T(3, "read_file")]
    recs = measure_run(turns, [IV(1, "worklist", 2), IV(2, "worklist", 1), IV(3, "stall", 1)], resolved=True)
    s = summarise(recs)
    assert s["worklist"]["n"] == 2 and s["worklist"]["L2_state_changed_yes"] == 1
    assert s["worklist"]["L2_state_changed_computable"] == 2 and s["stall"]["not_computable_last_turn"] == 1
    assert s["worklist"]["in_resolved_runs"] == 2


def test_measure_dir_is_reproducible(tmp_path):
    turns = [T(1, "edit_file", head="edited a.py"), T(2, "read_file"), T(3, "done")]
    (tmp_path / "r__PRISM_GW_C__1.jsonl").write_text("\n".join(json.dumps(t) for t in turns) + "\n")
    (tmp_path / "r__PRISM_GW_C__1.score.json").write_text(json.dumps(
        {"run": "r__PRISM_GW_C__1", "score": {"resolved": True}, "gateway": {"log": [IV(1, "worklist", 1)]}}))
    a, b = measure_dir(str(tmp_path)), measure_dir(str(tmp_path))
    assert a == b and len(a) == 1 and a[0]["run"] == "r__PRISM_GW_C__1"
