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
