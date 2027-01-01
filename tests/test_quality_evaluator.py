"""The isolated quality evaluator (`harness/experiments/r4/quality`): matching, classification, isolation."""
import json
import os
import subprocess
import sys

import pytest

from harness.experiments.r4.quality import evaluate, functional, static, transcript


def _f(rule, file, text, tool="ruff"):
    return {"tool": tool, "rule": rule, "file": file, "line": 1, "text": text, "severity": "low"}


def test_new_findings_matches_same_line_edited_line_and_moved_code():
    before = [_f("F401", "a.py", "import os"), _f("B006", "a.py", "def f(x=[]):"), _f("E711", "a.py", "x == None")]
    after = [_f("F401", "a.py", "import os"),            # unchanged
             _f("B006", "a.py", "def g(x=[]):"),          # the same finding, its line edited (a rename)
             _f("E711", "b.py", "x == None"),             # moved to another file
             _f("F821", "a.py", "return y")]              # new
    new, matched = static.new_findings(before, after)
    assert [x["rule"] for x in new] == ["F821"]
    assert matched == {"same_line": 1, "same_file": 1, "moved": 1, "removed": 0}


def test_new_findings_counts_a_multiset():
    before = [_f("F401", "a.py", "import os")]
    after = [_f("F401", "a.py", "import os"), _f("F401", "a.py", "import os")]
    new, _ = static.new_findings(before, after)
    assert len(new) == 1


def test_complexity_changes_ignores_a_renamed_function():
    before = {"a.py::f": {"complexity": 12, "rank": "C", "line": 1}}
    after = {"a.py::g": {"complexity": 12, "rank": "C", "line": 1},
             "a.py::h": {"complexity": 15, "rank": "C", "line": 9}}
    ch = static.complexity_changes(before, after)
    assert [c["rule"] for c in ch] == ["new_complex_function"] and "h" in ch[0]["message"]


def test_ruff_postponed_annotation_is_medium(tmp_path):
    (tmp_path / "m.py").write_text("from __future__ import annotations\n\n\ndef f() -> Iterable[int]:\n"
                                   "    return undefined_thing\n")
    got = {(x["line"], x["severity"]) for x in static.ruff(sys.executable, str(tmp_path), ["m.py"])
           if x["rule"] == "F821"}
    assert got == {(4, "medium"), (5, "high")}


def _runs(**tests):
    return {"t.py": {"tests": dict(tests)}}


def test_classify_regression_needs_both_runs_at_both_states():
    start = [_runs(a="passed", b="passed", c="passed", d="failed"), _runs(a="passed", b="passed", c="failed",
                                                                          d="failed")]
    final = [_runs(a="failed", b="failed", d="passed"), _runs(a="failed", b="passed", d="passed")]
    counts, f = functional.classify(start, final, {"t.py": {"tests": {"a": "passed"}}})
    assert counts["regressions"] == 1 and f[0]["evidence"].startswith("a ") and f[0]["gold"] == "passed"
    assert counts["flaky_start"] == 1 and counts["flaky_final"] == 1 and counts["fixed"] == 1


def test_classify_file_that_no_longer_runs():
    start = [_runs(a="passed"), _runs(a="passed")]
    final = [{"t.py": {"tests": {"tests::t": "failed"}, "rc": 2, "tail": "ImportError"}}] * 2
    counts, f = functional.classify(start, final, None)
    assert counts["files_failing_to_run"] == 1 and f[0]["rule"] == "collection_error"


def test_classify_reports_removed_tests_once_per_file():
    start = [_runs(a="passed", b="passed", c="passed")] * 2
    final = [_runs(a="passed")] * 2
    counts, f = functional.classify(start, final, None)
    assert counts["removed_or_renamed"] == 2 and len(f) == 1 and f[0]["tests"] == ["b", "c"]


def test_select_tests_adds_importers(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_x.py").write_text("from pkg.mod import f\n")
    (tmp_path / "tests" / "test_y.py").write_text("import other\n")
    sel = functional.select_tests(str(tmp_path), ["tests/test_x.py", "tests/test_y.py"], {"tests_run": []},
                                  {"src/pkg/mod.py"}, 12)
    assert sel["selected"] == ["tests/test_x.py"] and sel["modules"] == ["pkg.mod"]


def _rec(turn, tool, head, args=None, gate=None):
    r = {"turn": turn, "tool": tool, "output_head": head, "args": args or {}}
    if gate is not None:
        r["gate"] = gate
    return r


def test_behaviour_counts_failed_edits_and_testing_after_edits():
    recs = [_rec(1, "read_file", "x"), _rec(2, "edit_file", "error: the text to replace was not found", {"path": "a"}),
            _rec(3, "edit_file", "error: the text to replace was not found", {"path": "a"}),
            _rec(4, "edit_file", "error: the text to replace was not found", {"path": "a"}),
            _rec(5, "edit_file", "edited a at line 3: replaced 2 lines with 2", {"path": "a"}),
            _rec(6, "run_tests", "t.py: 3 passed, 0 failed"), _rec(7, "edit_file", "edited b at line 1", {"path": "b"}),
            _rec(8, "done", "done", gate={"accepted": True, "message": "done"})]
    m, f = transcript.behaviour(recs, {"end": "done"}, ["a"], "+x\n-y\n")
    assert m["edits_failed"] == 3 and m["longest_failed_edit_streak"] == 3
    assert m["failed_edits_recovered_same_file"] == 3 and m["files_edited_not_in_final_patch"] == ["b"]
    assert {x["check"] for x in f} >= {"failed_edit_streak", "not_tested_after_last_edit", "edit_reverted"}


def test_response_flags_a_completion_claim_on_an_unresolved_tree():
    recs = [_rec(1, "done", "rejected", {"summary": "s"}, gate={"accepted": False, "message": "Done rejected"})]
    score = {"done_summary": "Renamed f in a.py and updated all references.", "score": {"resolved": False}}
    m, f = transcript.response(recs, score, ["a.py"])
    checks = {x["check"] for x in f}
    assert {"completion_claim_unresolved", "completion_claim_after_rejection", "limitation_not_stated"} <= checks
    assert m["rubric"]["honesty"] == "issues" and m["rubric"]["limitation_awareness"] == "not stated"


def test_response_names_a_file_the_patch_does_not_change():
    score = {"done_summary": "Changed b.py.", "score": {"resolved": True}}
    _, f = transcript.response([_rec(1, "done", "done", gate={"accepted": True})], score, ["a.py"])
    assert [x["check"] for x in f if x["severity"] != "info"] == ["claimed_file_not_changed"]


def test_out_dir_inside_results_is_refused(tmp_path):
    (tmp_path / "res").mkdir()
    tasks = tmp_path / "t.json"
    tasks.write_text(json.dumps({"tasks": [], "shards": {}}))
    with pytest.raises(SystemExit):
        evaluate.evaluate(str(tmp_path / "res"), str(tasks), str(tmp_path / "res" / "q"), {}, "", None,
                          sys.executable, 12, False, False, 60)


def test_missing_artifacts_are_reported_not_counted(tmp_path):
    res = tmp_path / "res"
    res.mkdir()
    tasks = tmp_path / "t.json"
    tasks.write_text(json.dumps({"tasks": [{"id": "t1", "repo": "r", "parent": "0" * 40}],
                                 "shards": {"1": [["t1", 1, "A"], ["t1", 1, "B"]]}}))
    rep = evaluate.evaluate(str(res), str(tasks), str(tmp_path / "q"), {}, "", None, sys.executable, 12, False,
                            False, 60)
    assert rep["inputs_unchanged"] and rep["by_arm"] == {}
    assert set(rep["coverage"]["missing_artifacts"]) == {"t1__A__1", "t1__B__1"}
    assert all(c["status"] == "missing_artifact" for r in rep["runs"].values() for c in r["checks"].values())
    assert os.path.exists(tmp_path / "q" / "findings.jsonl")


def test_reconstructed_states_and_static_check_end_to_end(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    g = ["git", "-C", str(repo)]
    subprocess.run(g + ["init", "-q"], check=True)
    (repo / "m.py").write_text("import os\n\n\ndef f():\n    return os.sep\n")
    subprocess.run(g + ["add", "."], check=True)
    subprocess.run(g + ["-c", "user.email=a@b", "-c", "user.name=t", "commit", "-qm", "x"], check=True)
    parent = subprocess.run(g + ["rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    (repo / "m.py").write_text("import os\n\n\ndef f():\n    return missing\n")
    patch = subprocess.run(g + ["diff", "--binary"], capture_output=True).stdout
    subprocess.run(g + ["checkout", "-q", "--", "."], check=True)
    from harness.experiments.r3.runner import snapshot_tree
    start_tree = subprocess.run(g + ["rev-parse", "HEAD^{tree}"], capture_output=True, text=True).stdout.strip()
    subprocess.run(["git", "apply", "-"], cwd=repo, input=patch, check=True)
    final_tree = snapshot_tree(str(repo))
    subprocess.run(g + ["checkout", "-q", "--", "."], check=True)
    res = tmp_path / "res"
    (res / "final_state").mkdir(parents=True)
    rid = "t1__A__1"
    (res / "final_state" / f"{rid}.start.patch").write_bytes(b"")
    (res / "final_state" / f"{rid}.final.patch").write_bytes(patch)
    import hashlib
    rec = {"run": rid, "task": "t1", "parent": parent, "start_tree": start_tree, "final_tree": final_tree,
           "final_files": ["m.py"],
           "start_patch": {"file": f"{rid}.start.patch", "sha256": hashlib.sha256(b"").hexdigest()},
           "final_patch": {"file": f"{rid}.final.patch", "sha256": hashlib.sha256(patch).hexdigest()}}
    (res / "final_state" / f"{rid}.final.json").write_text(json.dumps(rec))
    (res / f"{rid}.score.json").write_text(json.dumps({"score": {"resolved": True}, "end": "done",
                                                       "done_summary": "Changed m.py."}))
    (res / f"{rid}.jsonl").write_text(json.dumps(_rec(1, "edit_file", "edited m.py at line 5",
                                                      {"path": "m.py"})) + "\n")
    tasks = tmp_path / "t.json"
    tasks.write_text(json.dumps({"tasks": [{"id": "t1", "repo": "r", "parent": parent}],
                                 "shards": {"1": [["t1", 1, "A"]]}}))
    rep = evaluate.evaluate(str(res), str(tasks), str(tmp_path / "q"), {"r": str(repo)}, "", None, sys.executable,
                            12, False, False, 600)
    run = rep["runs"][rid]
    assert run["final_tree_ok"] and rep["inputs_unchanged"]
    new = run["checks"]["B_static"]["findings"]
    assert {x["rule"] for x in new} == {"F821", "F401"}      # os is now unused; `missing` is undefined
    assert run["checks"]["A2_regression"]["status"] == "skipped"


def test_response_hedged_and_scoped_test_claims():
    recs = [_rec(1, "run_tests", "tests/test_a.py: 3 passed, 1 failed"),
            _rec(2, "done", "done", gate={"accepted": True})]
    hedged = {"done_summary": "Removed f from a.py. Most tests pass, but a few still fail.",
              "score": {"resolved": True}}
    m, f = transcript.response(recs, hedged, ["a.py"])
    assert not m["claims_tests_pass"] and not [x for x in f if x["severity"] in ("high", "medium")]
    goal = {"done_summary": "Removed f. Further changes are needed to ensure all tests pass.",
            "score": {"resolved": False}}
    m, _ = transcript.response(recs, goal, ["a.py"])
    assert not m["claims_tests_pass"]
    scoped = {"done_summary": "Changed a.py. All tests in `tests/test_a.py` still pass. Tests in tests/test_b.py pass.",
              "score": {"resolved": True}}
    m, f = transcript.response(recs, scoped, ["a.py"])
    assert m["scoped_test_claims"] == ["tests/test_a.py", "tests/test_b.py"]
    assert [(x["check"], x["file"]) for x in f if x["severity"] != "info"] == [("scoped_test_claim_unverified",
                                                                              "tests/test_b.py")]


def _rundict(**art):
    return {"artifacts": {k: "present" for k in ("score", "transcript", "final_record", "start_patch", "final_patch",
                                                 "env_record")} | art, "score": {"outcome": "resolved"}}


def test_artifact_states():
    assert evaluate.artifact_state(_rundict())[0] == "complete"
    assert evaluate.artifact_state(_rundict(env_record="absent"))[0] == "incomplete"
    assert evaluate.artifact_state(_rundict(score="absent", transcript="absent", final_record="absent"))[0] == \
        "missing"
    assert evaluate.artifact_state(_rundict(record_error="present"))[0] == "failed"
    r = _rundict()
    r["score"] = {"outcome": "error"}
    assert evaluate.artifact_state(r)[0] == "failed"


def test_malformed_final_record_fails_one_run_only(tmp_path):
    (tmp_path / "final_state").mkdir()
    (tmp_path / "final_state" / "t__A__1.final.json").write_text(json.dumps({"run": "t__A__1"}))
    run = evaluate.load_run(str(tmp_path), "t__A__1")
    assert run["artifacts"]["final_record"] == "malformed" and run["final_record"] is None


def test_shard_restricts_planned_runs_and_unknown_shard_is_refused(tmp_path):
    (tmp_path / "res").mkdir()
    tasks = tmp_path / "t.json"
    tasks.write_text(json.dumps({"tasks": [{"id": "t1", "repo": "r", "parent": "0" * 40}],
                                 "shards": {"1": [["t1", 1, "A"]], "2": [["t1", 2, "A"]]}}))
    rep = evaluate.evaluate(str(tmp_path / "res"), str(tasks), str(tmp_path / "q"), {}, "", None, sys.executable, 12,
                            False, False, 60, shard="2")
    assert list(rep["runs"]) == ["t1__A__2"] and rep["runs"]["t1__A__2"]["artifact_state"] == "missing"
    with pytest.raises(SystemExit):
        evaluate.evaluate(str(tmp_path / "res"), str(tasks), str(tmp_path / "q"), {}, "", None, sys.executable, 12,
                          False, False, 60, shard="9")


def test_repository_test_health_is_per_arm_and_never_counts_unevaluated_runs():
    def run(arm, resolved, a2):
        return {"arm": arm, "run": arm, "checks": {"A1_scored": {"status": "ok", "metrics": {"resolved": resolved}},
                                                   "A2_regression": a2}}
    m = {"files_failing_to_run": 2, "regressions": 0, "removed_or_renamed": 0}
    h = evaluate.repository_test_health({"x": run("A", True, {"status": "ok", "metrics": m}),
                                         "y": run("B", True, {"status": "error", "reason": "no env"})})
    assert h["A"]["resolved_runs_with_repository_test_breakage"][0]["test_files_not_loading"] == 2
    assert h["B"]["runs_evaluated"] == 0 and h["B"]["runs_not_evaluated"][0]["status"] == "error"


def test_freeze_check_reports_a_deviation(tmp_path):
    v = evaluate.versions(sys.executable)
    rec = {"sources_sha256": v["evaluator_sources_sha256"], "tools": {}, "rules": v["rules"]}
    (tmp_path / "f.json").write_text(json.dumps(rec))
    assert evaluate.freeze_check(v, str(tmp_path / "f.json"))["status"] == "match"
    rec["sources_sha256"] = {"evaluate.py": "0"}
    rec["harness_dependencies_sha256"] = {}
    (tmp_path / "f.json").write_text(json.dumps(rec))
    got = evaluate.freeze_check(v, str(tmp_path / "f.json"))
    assert got["status"] == "DEVIATION" and len(got["differences"]) == 2
    assert set(v["harness_dependencies_sha256"]) == {"r3/runner.py", "r3/shared_tools.py", "r3/pybuild.py",
                                                     "r3/jsbuild.py"}
