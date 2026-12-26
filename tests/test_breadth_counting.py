"""The breadth study's primary counting rule (`harness/experiments/r4/breadth/counting.py`)."""
import json
import os

from harness.experiments.r4.breadth.counting import count


def _w(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(obj if isinstance(obj, str) else json.dumps(obj))


def _score(out, run, outcome, resolved, **extra):
    _w(f"{out}/{run}.score.json", {"run": run, "outcome": outcome, "end": extra.pop("end", "done"),
                                   "score": {"resolved": resolved}, **extra})
    _w(f"{out}/{run}.jsonl", '{"turn": 1}\n')


def _attempt(out, run, n, kind, reason="loop"):
    _w(f"{out}/attempts/{run}.{n}/attempt.json", {"run": run, "n": n, "kind": kind, "reason": reason, "files": []})


def test_every_planned_run_counts_once_at_its_last_attempt(tmp_path):
    out = str(tmp_path / "shard1")
    B, P = "BASELINE_LSP", "PRISM_GW_C"
    plan = {"shards": {"1": [["t1", 1, B], ["t1", 1, P], ["t1", 2, B], ["t1", 2, P],
                             ["t2", 1, B], ["t2", 1, P], ["t2", 2, B], ["t2", 2, P]]}}
    _score(out, f"t1__{B}__1", "resolved", True)                                   # completed, resolved
    _score(out, f"t1__{P}__1", "unresolved", False)                                # completed, not resolved
    _attempt(out, f"t1__{B}__2", 1, "rerun")                                       # retried once, then resolved
    _score(out, f"t1__{B}__2", "resolved", True)
    _score(out, f"t1__{P}__2", "error", False, end="model_error: timeout")         # the model call failed
    _w(f"{out}/t2__{B}__1.error.json", {"stage": "environment"})                  # died, never re-run
    _attempt(out, f"t2__{P}__1", 1, "rerun")                                       # re-run, died again
    _w(f"{out}/t2__{P}__1.error.json", {"stage": "index"})
    _w(f"{out}/t2__{B}__2.jsonl", '{"turn": 1}\n')                                # cut off mid-loop
    #  t2__P__2: never started (no file at all)
    rep = count(plan, [out])
    st = {r["run"]: r for r in rep["runs"]}
    assert len(rep["runs"]) == 8 and len(st) == 8                                 # each planned run once

    assert (st[f"t1__{B}__1"]["state"], st[f"t1__{B}__1"]["resolved"], st[f"t1__{B}__1"]["model_attempts"]) == \
        ("scored", True, 1)
    assert (st[f"t1__{P}__1"]["state"], st[f"t1__{P}__1"]["resolved"]) == ("scored", False)
    assert (st[f"t1__{B}__2"]["resolved"], st[f"t1__{B}__2"]["model_attempts"]) == (True, 2)
    assert not st[f"t1__{B}__2"]["protocol_deviation"]
    assert (st[f"t1__{P}__2"]["state"], st[f"t1__{P}__2"]["resolved"], st[f"t1__{P}__2"]["in_sensitivity"]) == \
        ("error", False, False)
    assert (st[f"t2__{B}__1"]["state"], st[f"t2__{B}__1"]["reason"], st[f"t2__{B}__1"]["resolved"]) == \
        ("missing", "environment", False)
    assert (st[f"t2__{P}__1"]["state"], st[f"t2__{P}__1"]["model_attempts"]) == ("missing", 2)
    assert st[f"t2__{B}__2"]["reason"] == "cut off (a transcript, no error record)"
    assert (st[f"t2__{B}__2"]["state"], st[f"t2__{B}__2"]["model_attempts"]) == ("missing", 1)
    assert (st[f"t2__{P}__2"]["state"], st[f"t2__{P}__2"]["reason"], st[f"t2__{P}__2"]["model_attempts"]) == \
        ("missing", "never started", 0)

    # primary: over every planned run; error and missing count as not resolved
    assert rep["per_task"]["t1"][B]["primary_rate"] == 1.0 and rep["per_task"]["t1"][P]["primary_rate"] == 0.0
    assert rep["per_task"]["t2"][B]["primary_rate"] == 0.0 and rep["per_task"]["t2"][P]["primary_rate"] == 0.0
    # sensitivity: error and missing runs left out; t2 has none left in either arm, so it is left out and listed
    assert rep["per_task"]["t1"][P]["sensitivity_n"] == 1 and rep["per_task"]["t1"][P]["sensitivity_rate"] == 0.0
    assert rep["sensitivity_tasks_left_out"] == ["t2"]
    assert rep["by_arm_state"] == {B: {"scored": 2, "error": 0, "missing": 2}, P: {"scored": 1, "error": 1, "missing": 2}}


def test_a_resume_is_not_a_new_attempt_and_is_listed(tmp_path):
    out = str(tmp_path)
    run = "t__PRISM_GW_C__1"
    _attempt(out, run, 1, "resume", reason="scoring")
    _score(out, run, "resolved", True, resumed={"from": "final_state record"})
    rep = count({"shards": {"1": [["t", 1, "PRISM_GW_C"]]}}, [out])
    r = rep["runs"][0]
    assert (r["model_attempts"], r["resumes"], r["resumed"], r["resolved"]) == (1, 1, True, True)
    assert rep["resumed_runs"] == [run]


def test_more_than_the_permitted_re_run_is_a_listed_deviation(tmp_path):
    out = str(tmp_path)
    run = "t__BASELINE_LSP__1"
    _attempt(out, run, 1, "rerun")
    _attempt(out, run, 2, "rerun")
    _score(out, run, "resolved", True)
    rep = count({"shards": {"1": [["t", 1, "BASELINE_LSP"]]}}, [out])
    assert rep["runs"][0]["model_attempts"] == 3 and rep["protocol_deviations"] == [run]
    assert rep["runs"][0]["resolved"]                                              # still counted, and listed


def test_runs_are_found_across_shard_folders(tmp_path):
    a, b = str(tmp_path / "s1"), str(tmp_path / "s2")
    _score(a, "t__BASELINE_LSP__1", "resolved", True)
    _score(b, "t__PRISM_GW_C__1", "unresolved", False)
    rep = count({"shards": {"1": [["t", 1, "BASELINE_LSP"]], "2": [["t", 1, "PRISM_GW_C"]]}}, [a, b])
    assert [r["state"] for r in rep["runs"]] == ["scored", "scored"]


# ------------------------------------------------------------------ the secondary outcome (Option A, 2026-11-29)
def _run(out, run, end, resolved, outcome=None):
    outcome = outcome or ("error" if end.startswith("model_error") else
                          {"done": "resolved" if resolved else "unresolved", "turn_cap": "stuck",
                           "budget": "budget", "stuck_done": "stuck_done"}[end])
    _score(out, run, outcome, resolved, end=end)


def test_the_secondary_metric_in_the_four_cases_and_never_the_primary(tmp_path):
    out = str(tmp_path)
    B = "BASELINE_LSP"
    _run(out, f"t__{B}__1", "done", True)            # 1. resolved, done accepted: both
    _run(out, f"t__{B}__2", "turn_cap", True)        # 2. resolved, no accepted done: primary only
    _run(out, f"t__{B}__3", "done", False)           # 3. not resolved, done accepted: neither
    _run(out, f"t__{B}__4", "turn_cap", False)       # 4. not resolved, no done: neither
    rep = count({"shards": {"1": [["t", s, B] for s in (1, 2, 3, 4)]}}, [out])
    got = {r["seed"]: (r["resolved"], r["resolved_and_completed"], r["ending"]) for r in rep["runs"]}
    assert got == {1: (True, True, "done_accepted"), 2: (True, False, "turn_cap"),
                   3: (False, False, "done_accepted"), 4: (False, False, "turn_cap")}
    assert rep["by_arm"][B] == {"planned": 4, "resolved": 2, "resolved_and_completed": 1}
    assert rep["per_task"]["t"][B]["primary_rate"] == 0.5 and rep["per_task"]["t"][B]["secondary_rate"] == 0.25


def test_error_and_missing_runs_are_unresolved_in_both_metrics_even_with_a_resolved_tree(tmp_path):
    out = str(tmp_path)
    P = "PRISM_GW_C"
    _run(out, f"t__{P}__1", "model_error: TimeoutError", True)       # 5a. error, its tree resolved
    _w(f"{out}/t__{P}__2.error.json", {"stage": "loop"})            # 5b. missing
    rep = count({"shards": {"1": [["t", 1, P], ["t", 2, P]]}}, [out])
    r = {x["seed"]: x for x in rep["runs"]}
    assert (r[1]["state"], r[1]["ending"], r[1]["resolved"], r[1]["resolved_and_completed"], r[1]["tree_resolved"]) \
        == ("error", "error", False, False, True)
    assert (r[2]["state"], r[2]["ending"], r[2]["resolved"], r[2]["resolved_and_completed"]) == \
        ("missing", "missing", False, False)
    assert rep["by_arm_ending"][P]["error"] == {"runs": 1, "resolved": 0, "tree_resolved": 1}
    assert rep["by_arm_ending"][P]["missing"] == {"runs": 1, "resolved": 0, "tree_resolved": 0}


def test_retried_and_resumed_runs_count_once_in_both_metrics(tmp_path):
    out = str(tmp_path)
    B, P = "BASELINE_LSP", "PRISM_GW_C"
    _attempt(out, f"t__{B}__1", 1, "rerun")                                    # 6a. retried, then done and resolved
    _run(out, f"t__{B}__1", "done", True)
    _attempt(out, f"t__{P}__1", 1, "resume", reason="scoring")                # 6b. resumed after its scoring stopped
    _score(out, f"t__{P}__1", "resolved", True, end="done", resumed={"from": "final_state record"})
    rep = count({"shards": {"1": [["t", 1, B], ["t", 1, P]]}}, [out])
    assert len(rep["runs"]) == 2
    for r in rep["runs"]:
        assert (r["resolved"], r["resolved_and_completed"], r["ending"]) == (True, True, "done_accepted")
    assert {r["arm"]: r["model_attempts"] for r in rep["runs"]} == {B: 2, P: 1}
    assert rep["by_arm"] == {B: {"planned": 1, "resolved": 1, "resolved_and_completed": 1},
                             P: {"planned": 1, "resolved": 1, "resolved_and_completed": 1}}


def test_every_ending_is_named_as_the_runner_names_it(tmp_path):
    from harness.experiments.r4.breadth.counting import ending
    assert [ending({"end": e}) for e in ("done", "turn_cap", "budget", "stuck_done", "model_error: X", None)] == \
        ["done_accepted", "turn_cap", "budget", "stuck_done", "error", "error"]
    assert ending(None) == "missing"


def test_the_pilot_report_agrees_with_the_counting_rule(tmp_path):
    from harness.experiments.r4.breadth.pilot_report import report
    out = str(tmp_path / "res")
    B, P = "BASELINE_LSP", "PRISM_GW_C"
    plan = {"design": "breadth_pilot", "tasks_sha256": "x", "seeds": [1], "arms": [B, P],
            "tasks": [{"id": "t", "family": "rename"}, {"id": "u", "family": "delete"}],
            "shards": {"1": [["t", 1, B], ["t", 1, P], ["u", 1, B], ["u", 1, P]]}}
    _run(out, f"t__{B}__1", "turn_cap", True)
    _run(out, f"t__{P}__1", "done", True)
    _run(out, f"u__{B}__1", "done", False)
    _run(out, f"u__{P}__1", "model_error: X", True)
    for f in os.listdir(out):
        if f.endswith(".score.json"):
            d = json.load(open(f"{out}/{f}"))
            t, a, s = f[:-len(".score.json")].split("__")
            d.update(task=t, version=a, seed=int(s), turns=3, parse_errors=0)
            json.dump(d, open(f"{out}/{f}", "w"))
    p = str(tmp_path / "plan.json")
    json.dump(plan, open(p, "w"))
    rep = report(out, p, None, 2)
    c = count(plan, [out])
    for arm in (B, P):
        assert rep["per_arm"][arm]["resolved_and_completed"] == c["by_arm"][arm]["resolved_and_completed"]
        assert rep["per_arm"][arm]["endings"] == {e: v["runs"] for e, v in c["by_arm_ending"][arm].items()}
    assert rep["resolution"]["by_arm"] == c["by_arm"]
    assert rep["resolution"]["by_arm"][B] == {"planned": 2, "resolved": 1, "resolved_and_completed": 0}
    assert rep["resolution"]["by_arm"][P] == {"planned": 2, "resolved": 1, "resolved_and_completed": 1}
    # the pilot's own tree count is kept as before; the error run's resolved tree is the listed difference
    assert rep["per_arm"][P]["resolved"] == 2 and rep["resolution"]["primary_differs_from_tree"] == {P: 1}
