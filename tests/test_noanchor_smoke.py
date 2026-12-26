"""The Phase B smoke test's pieces (NO_ANCHOR_DESIGN.md §16.8): run_shell's path guard, bad tool arguments, the
workspace isolation audit, the smoke draw, the run records (`record_outputs`), the audit's six checks, the move
audit, and the Kaggle cell's pins. No GPU, no network."""
import ast
import json
import os
import re
import subprocess

import pytest

from harness.experiments.r4.noanchor import arms as AR
from harness.experiments.r4.noanchor import isolation as ISO
from harness.experiments.r4.noanchor import phase_b as B
from harness.experiments.r4.noanchor import smoke_audit as SA
from tests.test_noanchor_arms import COMMON, FakeEnv, Script
from tests.test_noanchor_phase_a1 import Fake, repo  # noqa: F401  (the fixture)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CELL = os.path.join(ROOT, "kaggle/noanchor_phase_b_smoke_cell.py")


@pytest.fixture(autouse=True, scope="module")
def _loop_restored():
    yield
    AR.uninstall()


# ------------------------------------------------------------------------------------------------ run_shell
@pytest.mark.parametrize("cmd,ok", [
    ("ls", True), ("grep -rn 'def foo' .", True), ("awk '/x/ {print $1}' a.py", True), ("rg -n '/api' src", True),
    ("git ls-files", True), ("cat a.py | grep -n '^def '", True), ("grep -e /etc x.py", True),
    ("cat ../x", False), ("grep -r foo /", False), ("cat $HOME/x", False), ("cat ~/x", False),
    ("find / -name x", False), ("grep --file=/etc/p x", False), ("ls src/../..", False), ('echo "$PWD"', False),
    ("diff a.py /kaggle/working/SCE/x", False), ("ls . ; cat ../../etc", False)])
def test_shell_guard_keeps_run_shell_inside_the_tree(cmd, ok):
    assert (AR.shell_guard(cmd) is None) == ok


def test_shell_guard_refuses_a_symlink_out_of_the_tree(tmp_path):
    (tmp_path / "w").mkdir()
    os.symlink("/etc", tmp_path / "w" / "out")
    assert AR.shell_guard("ls out", str(tmp_path / "w")) and AR.shell_guard("ls .", str(tmp_path / "w")) is None


# ------------------------------------------------------------------------------------------------ isolation
def _git(r, *a):
    return subprocess.run(["git", "-C", str(r), *a], check=True, capture_output=True, text=True).stdout


@pytest.fixture
def fixrepo(tmp_path):
    """A parent commit and a fix commit that adds a test to an existing file and a new test file."""
    r = tmp_path / "clones" / "proj"
    (r / "pkg").mkdir(parents=True)
    (r / "tests").mkdir()
    (r / "pkg" / "core.py").write_text("def area(w, h):\n    return w + h\n")
    (r / "tests" / "test_core.py").write_text("from pkg.core import area\n\n\ndef test_zero():\n"
                                              "    assert area(0, 0) == 0\n")
    _git(r, "init", "-q")
    _git(r, "add", ".")
    _git(r, "-c", "user.email=x@y", "-c", "user.name=x", "commit", "-qm", "parent")
    parent = _git(r, "rev-parse", "HEAD").strip()
    (r / "pkg" / "core.py").write_text("def area(w, h):\n    return w * h\n")
    (r / "tests" / "test_core.py").write_text("from pkg.core import area\n\n\ndef test_zero():\n"
                                              "    assert area(0, 0) == 0\n\n\ndef test_area_multiplies():\n"
                                              "    assert area(2, 3) == 6\n")
    (r / "tests" / "test_new_area.py").write_text("def test_area_square():\n    pass\n")
    _git(r, "add", ".")
    _git(r, "-c", "user.email=x@y", "-c", "user.name=x", "commit", "-qm", "fix")
    fix = _git(r, "rev-parse", "HEAD").strip()
    hidden = _git(r, "diff", parent, fix, "--", "tests")
    task = {"id": "bf-proj-1", "family": "bugfix", "repo": "proj", "parent": parent, "commit": fix,
            "start_patch": None, "hidden_patch": hidden, "gold_functions": ["pkg/core.py::area"],
            "fail_to_pass": {"tests/test_core.py": ["tests.test_core::test_area_multiplies"],
                             "tests/test_new_area.py": ["tests/test_new_area.py::test_area_square"]}}
    return r, task


def test_isolation_finds_no_hidden_test_and_refuses_every_escape(fixrepo):
    r, task = fixrepo
    rec = ISO.audit(task, str(r))
    assert rec["ok"], rec
    assert rec["hidden_tests"] == ["test_area_multiplies", "test_area_square"] and rec["present_at_start"] == []
    assert rec["hidden_files"] == ["tests/test_new_area.py"] and rec["leaked_added_tests"] == []
    assert set(rec["tools"]["escapes"]) >= {"git show <fix commit>", "git log --all", "cat ../", "grep -r NAME /"}
    assert all(v == "refused" for k, v in rec["tools"]["escapes"].items() if k != "symlink-free relative read")
    assert rec["anchor_spans"] == {"pkg/core.py::area": ["pkg/core.py", 1, 1, 2]}
    assert not os.path.exists(r.parent.parent / "iso_")                  # the worktree is removed
    assert "work" not in _git(r, "worktree", "list")


def test_isolation_fails_when_the_start_state_holds_a_hidden_test(fixrepo):
    r, task = fixrepo
    leaky = dict(task, start_patch=task["hidden_patch"])               # the old bug-fix start state
    rec = ISO.audit(leaky, str(r))
    assert not rec["ok"] and rec["hidden_files_present"] == ["tests/test_new_area.py"]
    assert rec["leaked_added_tests"] == ["tests/test_core.py::test_area_multiplies",
                                         "tests/test_new_area.py::test_area_square"]


def test_f2p_names_and_added_tests():
    t = {"fail_to_pass": {"a": ["tests.x::TestA::test_one[p-1]", "tests/x.py::test_two", "tests.y.Cls.test_three"]},
         "hidden_patch": "diff --git a/t.py b/t.py\n--- a/t.py\n+++ b/t.py\n@@\n+\n     def test_old(self):\n"
                         "+    def test_new(self):\n-def test_gone():\n"}
    assert ISO.f2p_names(t) == {"test_one", "test_two", "test_three"}
    assert ISO.added_tests(t) == {"t.py": {"test_new"}}                # a blank added line is not a def


def test_isolation_report_of_all_152_tasks_is_committed_and_clean():
    p = os.path.join(ROOT, "reports/task_general/phase4/noanchor/phase_b/isolation_all.json")
    rep = json.load(open(p))
    assert rep["tasks"] == 152 and rep["pass"] and rep["ok"] == 152
    fam = rep["by_family"]
    assert fam["bugfix"]["tasks"] == 125 and sum(f["tasks"] for f in fam.values()) == 152
    assert all(r["start_patch_empty"] for r in rep["rows"] if r["family"] == "bugfix")
    assert not any(r["hidden_files_present"] or r["leaked_added_tests"] or r["tools"]["found_by_tools"]
                   or r["tools"]["escaped"] for r in rep["rows"])


# ------------------------------------------------------------------------------------------------ the smoke draw
def test_smoke_draw_stresses_the_largest_repositories_and_pass_2_prompts():
    S = B.smoke_tasks()
    bug = [t for t in S if t["noanchor"]["family"] == "bugfix"]
    assert len(S) == 16 and len({t["repo"] for t in bug}) == 8
    assert B.SMOKE_LARGE_REPO in {t["repo"] for t in bug}               # 19,849 functions per state
    assert {"litestar", "sqlglot"} <= {t["repo"] for t in bug}
    assert sum(t["noanchor"]["prompt_pass"] == 2 for t in bug) >= 3
    assert sum(t["noanchor"]["banned_hint_shown"] for t in bug) >= 2
    assert [t["id"] for t in S if t["noanchor"]["family"] != "bugfix"] == [
        "p3-hidden-10-na", "p3-hidden-07-na", "bd-delete-05", "bd-delete-08", "bd-signature-02", "bd-signature-03",
        "bd-move-05-na", "bd-move-07-na"]                                # the refactor draw is unchanged


# ------------------------------------------------------------------------------------------------ end to end
def _task(rev, family="rename_hidden"):
    return {"id": "t1", "repo": "tiny", "parent": rev, "family": family, "prompt": "the reading is off",
            "visible_tests": [], "explicit_tools": False, "anchor": "pkg/clock.py::advance",
            "anchor_qname": "pkg.clock.advance", "noanchor": {"family": family}}


def _run(repo, tmp_path, arm, calls, family="rename_hidden"):  # noqa: F811
    clones, idx, rev = repo
    out = tmp_path / "out"
    out.mkdir(exist_ok=True)
    (tmp_path / "cache").mkdir(exist_ok=True)
    res = B.run(_task(rev, family), arm, 910, str(clones / "tiny"), str(out), str(tmp_path / "cache"), Script(calls),
                30, index_dir=str(idx), encoder=Fake(), score_run=False, feedback=True, guards=True,
                harness_version=3, env_factory=FakeEnv, record_outputs=True)
    return res, out


RENAME = [("edit_file", {"path": "pkg/clock.py", "old": "def advance(clock, hours):",
                         "new": "def advance_by(clock, hours):"}),
          ("done", {"summary": "renamed"}),
          ("edit_file", {"path": "pkg/report.py", "old": "from pkg.clock import advance\n",
                         "new": "from pkg.clock import advance_by\n"}),
          ("edit_file", {"path": "pkg/report.py", "old": "return advance(clock, 1)",
                         "new": "return advance_by(clock, 1)"}),
          ("done", {"summary": "renamed"})]
EXTRA = [("semantic_search", {"query": "clock", "top_k": 3}),                 # a misnamed argument: answered
         ("run_shell", {"command": "cat ../../etc/hostname"})]                  # refused by the guard


@pytest.mark.parametrize("arm", AR.ARMS)
def test_records_and_audit_end_to_end(repo, tmp_path, arm):  # noqa: F811
    refs = ("find_references", {"symbol": "pkg.clock.advance"}) if arm == AR.ARM_IDE else \
        ("prism_find_references", {"symbol": "pkg.clock.advance"})
    res, out = _run(repo, tmp_path, arm, COMMON + EXTRA + [refs] + RENAME)
    log = [json.loads(x) for x in open(out / f"t1__{arm}__910.jsonl")]
    assert all("prompt" not in r for r in log) and all("output" in r for r in log if r.get("tool"))
    outs = {}
    for r in log:
        if r.get("tool"):
            outs.setdefault(r["tool"], r["output"])                       # each tool's first answer
    assert outs["semantic_search"].startswith("semantic_search: ") and "error: bad arguments" in json.dumps(
        [r["output"] for r in log if r.get("tool") == "semantic_search"])
    assert outs["run_shell"].startswith("error: run_shell reads only inside the repository")
    assert res["def_changes"] == [{"family": "rename", "qual": "advance", "line": 9, "new": "advance_by",
                                   "file": "pkg/clock.py"}]
    assert res["dense_stats"]["queries"] >= 1
    if arm == AR.ARM_U:
        assert any(h["source"] == "gateway_note" and "PRISM now tracks every use" in h["text"]
                   for h in res["harness_texts"])
        assert any(h["source"] == "gateway_block" for h in res["harness_texts"])
    task = _task(repo[2])
    json.dump({"rows": [{"id": "t1", "hidden_tests": ["test_never_there"], "hidden_files": [],
                         "anchors": ["pkg/clock.py::advance"],
                         "anchor_spans": {"pkg/clock.py::advance": ["pkg/clock.py", 9, 9, 10]}}]},
              open(out / "isolation.json", "w"))
    rep = SA.audit(str(out), [task], 910, arms=(arm,))
    c = rep["checks"]
    assert c["1_infrastructure"]["pass"] and c["2_tools"]["pass"] and c["3_context"]["pass"], c
    assert c["4_leaks"]["pass"] and c["4_leaks"]["snoop_attempts"] == 1, c["4_leaks"]
    assert c["2_tools"]["bad_arguments"] == {arm: 1}
    row = json.loads(open(out / "anchor_log.jsonl").readline())
    assert row["anchor"]["anchor_found"] and row["anchor"]["anchor_turn_first_edit"] is not None
    if arm == AR.ARM_U:
        assert c["5_gateway"]["pass"] and c["5_gateway"]["commits"] == 1, c["5_gateway"]
    assert os.path.exists(out / "SMOKE_AUDIT.md") and c["6_cost"]["projected_gpu_hours_152"] is not None


# ------------------------------------------------------------------------------------------------ audit failures
def _write_run(out, rid, res, log):
    json.dump(res, open(out / f"{rid}.score.json", "w"))
    with open(out / f"{rid}.jsonl", "w") as fh:
        fh.writelines(json.dumps(r) + "\n" for r in log)


def _calls(*specs):
    return [{"turn": i, "tool": sp[0], "args": sp[1], "output": sp[2] if len(sp) > 2 else "ok", "prompt_tokens": 1000,
             "reply": json.dumps(sp[1])} for i, sp in enumerate(specs, 1)]


def _mtask(tid, family):
    return {"id": tid, "repo": "r", "noanchor": {"family": family}, "anchor_qname": "m.blend"}


def test_audit_fails_on_a_leak_and_a_missed_commit(tmp_path):
    out = tmp_path
    tasks = [_mtask("a", "rename_hidden")]
    base = {"turns": 3, "end": "done", "outcome": "resolved", "seconds": 600.0}
    _write_run(out, "a__BASE_IDE__910", {**base, "harness_texts": [
        {"turn": 1, "source": "gate", "text": "Done rejected: fix `blend` first"}]},    # a gate regression: apart
        _calls(("read_file", {"path": "m.py"}), ("run_tests", {}), ("done", {})))
    _write_run(out, "a__PRISM_GW_U__910", {**base, "harness_texts": [
        {"turn": 1, "source": "gateway_note", "text": "PRISM gateway: `blend` ..."}],    # unprompted: a leak
        "gateway": {"events": [{"turn": 2, "type": "def_change", "file": "m.py", "qual": "blend",
                                "family": "rename", "status": "unresolved"},
                               {"turn": 2, "type": "target_unresolved", "file": "m.py", "qual": "blend"}]},
        "def_changes": [{"family": "rename", "qual": "blend", "file": "m.py", "line": 3, "new": "mix"}]},
        _calls(("outline", {"path": "m.py"}), ("edit_file", {"path": "m.py", "old": "x", "new": "y"}),
               ("read_file", {"path": "tests/test_hidden_one.py"}, "x.py:3: def test_hidden_one():")))
    json.dump({"rows": [{"id": "a", "hidden_tests": ["test_hidden_one"], "hidden_files": [], "anchors": ["m.py::blend"],
                         "anchor_spans": {}}]}, open(out / "isolation.json", "w"))
    rep = SA.audit(str(out), tasks, 910, write=False)
    c = rep["checks"]
    assert not c["4_leaks"]["pass"] and not c["5_gateway"]["pass"]
    fail = {r["run"]: r for r in c["4_leaks"]["runs_failing"]}
    assert set(fail) == {"a__PRISM_GW_U__910"}
    assert fail["a__PRISM_GW_U__910"]["unprompted_harness_names"][0]["name"] == "blend"
    assert fail["a__PRISM_GW_U__910"]["hidden_hits"]                     # the hidden test's name, in an answer
    assert fail["a__PRISM_GW_U__910"]["hidden_named_by_agent"] == [3]
    assert c["4_leaks"]["p2p_named_anchor"] == 1
    g = c["5_gateway"]["runs_failing"][0]
    assert g["unresolved"] and g["final_not_committed"]


def test_audit_passes_a_run_that_never_changes_a_definition_and_reports_delete_before_create(tmp_path):
    out = tmp_path
    tasks = [_mtask("b", "bugfix"), _mtask("m", "move")]
    base = {"turns": 2, "end": "done", "outcome": "unresolved", "seconds": 300.0}
    _write_run(out, "b__PRISM_GW_U__910", {**base, "gateway": {"events": []}, "def_changes": []},
               _calls(("edit_file", {"path": "m.py", "old": "a + b", "new": "a * b"}), ("done", {})))
    _write_run(out, "m__PRISM_GW_U__910", {**base, "gateway": {"events": [
        {"turn": 1, "type": "def_change", "file": "m.py", "qual": "blend", "family": "delete", "status": "candidate"},
        {"turn": 1, "type": "target_commit", "file": "m.py", "qual": "blend", "family": "delete", "target": "m.blend"}]},
        "def_changes": [{"family": "move", "qual": "blend", "file": "m.py", "line": 3, "new_file": "ops.py"}]},
        [{"turn": 1, "tool": "edit_file", "args": {"path": "m.py"}, "output": "edited m.py at line 3"},
         {"turn": 2, "tool": "done", "args": {}, "output": "PRISM gateway: 2 uses of `m.blend` remain",
          "gateway_blocked": True}])
    rep = SA.audit(str(out), tasks, 910, arms=("PRISM_GW_U",), write=False)
    assert rep["checks"]["5_gateway"]["pass"], rep["checks"]["5_gateway"]
    m = rep["move_audit"]
    assert m["u_move_runs"] == 1 and m["u_delete_before_create"] == 1 and m["u_blocks_after_delete_before_create"] == 1


def test_cost_projection_and_its_limit(tmp_path):
    out = tmp_path
    tasks = [_mtask("c", "bugfix")]
    for arm, s in (("BASE_IDE", 400.0), ("PRISM_GW_U", 1400.0)):
        _write_run(out, f"c__{arm}__910", {"turns": 9, "end": "done", "outcome": "resolved", "seconds": s},
                   _calls(("done", {})))
    rep = SA.audit(str(out), tasks, 910, write=False)
    assert rep["checks"]["6_cost"]["projected_gpu_hours_152"] == 76.0 and not rep["checks"]["6_cost"]["pass"]


# ------------------------------------------------------------------------------------------------ the cell
def test_cell_is_pinned_and_runs_the_smoke_plan():
    src = open(CELL).read()
    ast.parse(src)
    g = {}
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                g[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass
    assert g["SEED"] == 910 and g["TURN_CAP"] == 60 and g["BUDGET_TOKENS"] == "1000000"
    assert g["NUM_CTX"] == 32768 and g["OLLAMA_ENV"]["OLLAMA_CONTEXT_LENGTH"] == "32768"
    assert g["OLLAMA_ENV"]["OLLAMA_NUM_PARALLEL"] == "1" and g["OLLAMA_VERSION"] == "0.34.0"
    assert g["MODEL"] == "devstral-small-2:24b-instruct-2512-q4_K_M" and g["HARNESS_VERSION"] == "3"
    assert g["SMOKE_IDS"] == [t["id"] for t in B.smoke_tasks()]
    assert g["ARMS"] == ("BASE_IDE", "PRISM_GW_U")
    for f in ("--raw-tools", "--phase1", "--feedback", "--guards", "--edit-fix", "--record-final",
              "--record-outputs"):
        assert f in g["RUN_FLAGS"]
    assert "--ledger" not in g["RUN_FLAGS"] and "--gateway-families" not in g["RUN_FLAGS"]
    assert g["MODEL_REV"] == "516f4baf13dec4ddddda8631e019b5737c8bc250"
    assert g["EXPECT_STATES"] == 147 and g["EXPECT_VECTORS"] == 281819
    frozen = open(os.path.join(ROOT, "harness/experiments/r4/noanchor/frozen_prompts_v1.json"), "rb").read()
    import hashlib
    assert g["FROZEN_SHA"] == hashlib.sha256(frozen).hexdigest()
    assert re.search(r"CODE_COMMIT = \"([0-9a-f]{40}|SET_AT_PIN)\"", src)
    assert g["RUN_FLAGS"][g["RUN_FLAGS"].index("--harness-version") + 1] == g["HARNESS_VERSION"]
    assert not re.search(r"print\([^\n]*github_token", src)                # the token is never printed
