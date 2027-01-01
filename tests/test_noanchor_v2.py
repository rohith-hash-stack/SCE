"""Phase B v2 (NO_ANCHOR_DESIGN.md §16.12): the window ceiling and scratch-test line, the cycle trigger on V3's loop
breaker, the truncation guard, Move Option (a), scratch-test exclusions, the v2 audit and the re-smoke / env-check
cells. No GPU, no network."""
import ast
import json
import os
import re
import subprocess

import pytest

from harness.experiments.r4.noanchor import arms as AR
from harness.experiments.r4.noanchor import phase_b as B
from harness.experiments.r4.noanchor import smoke_audit as SA
from harness.experiments.r4.noanchor import v2 as V
from harness.experiments.r4.noanchor.ugateway import UGateway
from tests.test_noanchor_arms import COMMON, FakeEnv, Script, _refs_in
from tests.test_noanchor_phase_a1 import Fake, repo  # noqa: F401  (the fixture)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(autouse=True, scope="module")
def _loop_restored():
    yield
    AR.uninstall()


# ------------------------------------------------------------------------------------------------ window and prompt
def test_v2_window_ceiling_keeps_ollamas_num_ctx_and_adds_the_scratch_line_to_both_arms():
    AR.install(v2=True)
    from harness.experiments.r3 import loop, mistral_raw
    assert loop.NUM_CTX == AR.WINDOW_V2 == 28672 and mistral_raw.NUM_CTX == 32768
    for arm in AR.ARMS:
        assert loop.system_prompt(arm, False, True, False).endswith(AR.SCRATCH_NOTE)
    assert AR.SCRATCH_NOTE not in loop.system_prompt("PRISM_GW_R", False, True, False)
    pi, pu = (loop.system_prompt(a, False, True, False).splitlines() for a in AR.ARMS)
    strip = lambda ls: [x for x in ls if not x.startswith(("- find_references", "- prism_"))]  # noqa: E731
    assert strip(pi) == strip(pu)                                          # still only the tool lines differ
    AR.install()                                                           # v1 again: as the first smoke
    assert loop.NUM_CTX == 32768 and not loop.system_prompt(AR.ARM_IDE, False, True, False).endswith(AR.SCRATCH_NOTE)
    AR.uninstall()
    assert loop.NUM_CTX == 20480 and mistral_raw.NUM_CTX == 20480


@pytest.mark.parametrize("path,yes", [("tests/test_scratch_repro.py", True), ("test_scratch_x.py", True),
                                      ("pkg/tests/test_scratch_a.py", True), ("tests/test_scratchpad.py", False),
                                      ("tests/test_scratch_x.txt", False), ("src/test_scratch_x/mod.py", False)])
def test_is_scratch(path, yes):
    assert AR.is_scratch(path) == yes


# ------------------------------------------------------------------------------------------------ cycle trigger
class _Run:
    """The parts of `AgentRun` the detector touches: its breaker and `_break_loop`."""

    def __init__(self):
        from harness.experiments.r3.harness_version import config
        from harness.experiments.r3.loop_breaker import LoopBreaker
        self.breaker = LoopBreaker(config(3), 910)
        self.broke = []

    def _break_loop(self, msgs, turn, est, tool, args, reply0, rule=None):
        self.broke.append(turn)
        accepted = self.breaker.judge(("grep", {"pattern": "fresh"}), "x")
        return reply0, ("grep", {"pattern": "fresh"}) if accepted is None else None, {"outcome": "step1"}, 0


def _exec(cd, run, tool, args, turn=1):
    if run.breaker.stuck(tool, args):
        run._break_loop([], turn, 0, tool, args, {})
        return True
    run.breaker.executed(tool, args)
    return False


def test_cycle_trigger_fires_on_a_repeat_within_the_window_and_resets_on_an_edit():
    run = _Run()
    cd = V.CycleDetector(run)
    pages = [{"path": "a.py", "start": s, "end": s + 49} for s in range(1, 800, 50)]   # a 16-window sweep
    assert not any(_exec(cd, run, "read_file", p) for p in pages)                    # the first pass is new
    assert _exec(cd, run, "read_file", {"path": "a.py", "start": 1, "end": 50}, turn=17)   # the second pass: stuck
    t = cd.record()["triggers"][0]
    assert t["turn"] == 17 and t["calls_since_match"] == 16 and t["compacted"] and t["outcome"] == "step1"
    assert _exec(cd, run, "read_file", {"path": "a.py", "start": 10, "end": 20}, turn=18)  # covered by a wider read
    assert not _exec(cd, run, "read_file", {"path": "b.py", "start": 1, "end": 50})
    assert not _exec(cd, run, "grep", {"pattern": "log_request_data"})
    assert _exec(cd, run, "grep", {"pattern": "log_request_data"}, turn=20)          # V3 needed a 4th identical call
    run.breaker.executed("edit_file", {"path": "a.py"})
    run.breaker.edited("a.py", b"x", b"y")                                            # an applied edit: new window
    assert not _exec(cd, run, "read_file", {"path": "a.py", "start": 1, "end": 50})
    assert not _exec(cd, run, "run_tests", {}) and not _exec(cd, run, "run_tests", {})   # never stuck
    rec = cd.record()
    assert rec["fired"] == 3 and rec["step1"] == 3 and rec["on_compacted"] == 2     # both reads matched the 1st pass


def test_cycle_trigger_judges_resampled_candidates_and_leaves_old_calls_out_of_the_window():
    run = _Run()
    cd = V.CycleDetector(run, window=4)
    _exec(cd, run, "grep", {"pattern": "fresh"})
    for i in range(4):
        _exec(cd, run, "grep", {"pattern": f"p{i}"})
    assert not run.breaker.stuck("grep", {"pattern": "fresh"})                       # 5 calls ago: out of the window
    _exec(cd, run, "grep", {"pattern": "fresh"})
    cd.in_break = True                                                               # as inside `_break_loop`
    assert run.breaker.judge(("grep", {"pattern": "fresh"}), "other") == "another stuck call"
    assert run.breaker.judge(("grep", {"pattern": "brand new"}), "other") is None
    cd.in_break = False
    assert len(cd.triggers) == 0                                                     # judging records nothing


# ------------------------------------------------------------------------------------------------ truncation guard
def _guarded(monkeypatch, server_tokens):
    from harness.experiments.r3 import mistral_raw
    G = V.guarded_chat_class()
    monkeypatch.setattr(mistral_raw.OllamaRawChat, "__call__",
                        lambda self, m, s, temperature=None, exclude_tools=None: {"text": "{}", "prompt_tokens":
                                                                                  server_tokens, "answer_tokens": 1})
    return G("http://x", "m", [], count=lambda text: 1000)


def test_truncation_guard(monkeypatch):
    msgs = [{"role": "system", "content": "s"}, {"role": "user", "content": "hi"}]
    assert _guarded(monkeypatch, 1040)(msgs, 1)["prompt_tokens"] == 1040          # a normal 1.04 ratio
    g = _guarded(monkeypatch, 930)                                                 # §16.16: 0.93 at 1,000 tokens is
    assert g(msgs, 1)["prompt_tokens"] == 930 and g.stats["shortfall_ungated"] == 1  # no cut: counted, not raised
    g = _guarded(monkeypatch, 16390)
    g.count = lambda text: 33500                                                   # an over-long prompt cut to ~16.4K
    with pytest.raises(V.PromptShortfall, match="estimate 33500"):
        g(msgs, 1)
    g = _guarded(monkeypatch, 16390)
    g.count, g.prev_pt = (lambda text: 19000), 29000                               # estimate too low, but a sudden
    with pytest.raises(V.PromptShortfall, match="fell 29000 -> 16390"):           # drop into the cut band
        g(msgs, 1)
    g = _guarded(monkeypatch, 16390)
    g.count, g.prev_pt = (lambda text: 19000), 17000                               # no sudden drop: not a cut
    assert g(msgs, 1)["prompt_tokens"] == 16390
    g = _guarded(monkeypatch, 30721)
    g.count = None
    with pytest.raises(V.PromptOverflow):
        g(msgs, 1)
    assert V.PROMPT_HARD_MAX == SA.PROMPT_HARD_MAX == 30720 and V.SHORTFALL_RATIO == 0.95


# ------------------------------------------------------------------------------------------------ Move Option (a)
@pytest.fixture
def moved(tmp_path):
    r = tmp_path / "w"
    (r / "pkg").mkdir(parents=True)
    (r / "pkg" / "color.py").write_text("def blend(a):\n    return a\n")
    subprocess.run(["git", "init", "-q", str(r)], check=True)
    subprocess.run(["git", "-C", str(r), "add", "."], check=True)
    subprocess.run(["git", "-C", str(r), "-c", "user.email=x@y", "-c", "user.name=x", "commit", "-qm", "1"], check=True)
    start = subprocess.run(["git", "-C", str(r), "rev-parse", "HEAD^{tree}"], capture_output=True, text=True).stdout.strip()
    (r / "pkg" / "color.py").write_text("from pkg.mixing import blend\n")
    (r / "pkg" / "mixing.py").write_text("def blend(a):\n    return a\n")
    hidden = ("diff --git a/tests/test_m.py b/tests/test_m.py\nnew file mode 100644\n--- /dev/null\n+++ b/tests/test_m.py\n"
              "@@ -0,0 +1,3 @@\n+from pkg.relocated_ops import blend\n+import pkg.relocated_ops as relocated_ops\n"
              "+M = 'pkg/relocated_ops.py'\n diff context relocated_ops stays\n")
    task = {"id": "m", "family": "move", "hidden_patch": hidden,
            "derived": {"kind": "move", "file": "pkg/color.py", "name": "blend", "new_file": "pkg/relocated_ops.py"}}
    return r, start, task


def test_retarget_move_points_the_hidden_tests_and_the_move_check_at_the_agents_module(moved):
    r, start, task = moved
    changes = B.final_def_changes(str(r), start)
    assert changes == [{"family": "move", "qual": "blend", "line": 1, "new_file": "pkg/mixing.py", "file": "pkg/color.py"}]
    t, info = V.retarget_move(task, changes, str(r), start)
    assert info["retargeted"] and info["to"] == "pkg/mixing.py" and info["lines_rewritten"] == 3
    assert "+from pkg.mixing import blend" in t["hidden_patch"] and "+M = 'pkg/mixing.py'" in t["hidden_patch"]
    assert "+import pkg.mixing as mixing" in t["hidden_patch"]
    assert " diff context relocated_ops stays" in t["hidden_patch"]              # context lines are never changed
    assert t["derived"]["new_file"] == "pkg/mixing.py" and task["derived"]["new_file"] == "pkg/relocated_ops.py"


def test_retarget_move_refuses_what_is_not_a_move_into_a_new_module(moved):
    r, start, task = moved
    assert V.retarget_move(task, [], str(r), start)[1] == {"retargeted": False, "reason": "the target was not moved",
                                                           "expected": "pkg/relocated_ops.py"}
    into_old = [{"family": "move", "qual": "blend", "new_file": "pkg/color.py"}]       # a module of the start tree
    assert V.retarget_move(task, into_old, str(r), start)[1]["reason"] == "moved into a module that already existed"
    same = [{"family": "move", "qual": "blend", "new_file": "pkg/relocated_ops.py"}]
    assert V.retarget_move(task, same, str(r), start)[0] is task
    assert V.retarget_move({"id": "b", "family": "bugfix"}, [], str(r), start) == ({"id": "b", "family": "bugfix"}, None)
    assert V.module_of("src/pendulum/shared_ops.py") == "pendulum.shared_ops" and V.module_of("a/b/__init__.py") == "a.b"


def test_move_option_a_verified_on_the_four_smoke_move_runs():
    rows = json.load(open(os.path.join(ROOT, "reports/task_general/phase4/noanchor/phase_b/v2_verify/moves.json")))
    assert len(rows) == 4 and all(all(r["reconstruct_ok"].values()) for r in rows)
    assert all(r["retarget"]["retargeted"] and not r["old"]["resolved"] and r["new"]["resolved"]
               and r["new"]["derived_check"]["ok"] for r in rows)


# ------------------------------------------------------------------------------------------------ scratch tests
def test_scratch_files_are_not_definitions_to_track(tmp_path):
    root = tmp_path / "g"
    (root / "pkg").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "pkg" / "__init__.py").write_text("")
    (root / "pkg" / "a.py").write_text("def area(w, h):\n    return w + h\n")
    gw = UGateway(str(root), _refs_in(root))
    src = "def test_repro():\n    assert True\n"
    for turn, (old, new, out) in enumerate([("", src, "created tests/test_scratch_r.py"),
                                            (src, "", "edited tests/test_scratch_r.py at line 1")], 1):
        args = {"path": "tests/test_scratch_r.py", "old": old, "new": new}
        d = gw.before(turn, "edit_file", args)
        (root / "tests" / "test_scratch_r.py").write_text(new)
        gw.after(turn, "edit_file", args, out, d.block)
    assert gw.finish()["events"] == [] and not gw.before(3, "done", {}).block


def test_scratch_tests_verified_on_four_layouts():
    rows = [json.loads(x) for x in open(os.path.join(ROOT, "reports/task_general/phase4/noanchor/phase_b/v2_verify/"
                                                           "scratch.jsonl"))]
    assert {r["task"].rsplit("-", 1)[0] for r in rows} == {"bf-pydantic-ai", "bf-cattrs", "bf-litestar", "bf-sqlglot"}
    for r in rows:
        assert r["run_tests"].endswith("1 passed, 0 failed, 0 skipped") and r["removed"] == ["tests/test_scratch_repro.py"]
        assert r["gate_changed"] == r["def_changes"] == r["review_files"] == r["grading_diff"] == []
        assert not r["exists_after"]


# ------------------------------------------------------------------------------------------------ end to end
EDITS = [("edit_file", {"path": "tests/test_scratch_repro.py", "old": "",
                        "new": "def test_repro():\n    assert True\n"}),
         ("run_tests", {"files": ["tests/test_scratch_repro.py"]}),
         ("done", {"summary": "only a scratch test"}),                           # nothing changed yet: rejected
         ("edit_file", {"path": "pkg/clock.py", "old": "def advance(clock, hours):",
                        "new": "def advance_by(clock, hours):"}),
         ("edit_file", {"path": "pkg/report.py", "old": "from pkg.clock import advance\n",
                        "new": "from pkg.clock import advance_by\n"}),
         ("edit_file", {"path": "pkg/report.py", "old": "return advance(clock, 1)",
                        "new": "return advance_by(clock, 1)"}),
         ("done", {"summary": "renamed"})]
LOOP = [("read_file", {"path": "pkg/clock.py", "start": 1, "end": 3}), ("grep", {"pattern": "hours"}),
        ("read_file", {"path": "pkg/clock.py", "start": 1, "end": 3})]          # the 2nd read: a cycle


@pytest.mark.parametrize("arm", AR.ARMS)
def test_v2_end_to_end(repo, tmp_path, arm):  # noqa: F811
    clones, idx, rev = repo
    out = tmp_path / "out"
    out.mkdir()
    (tmp_path / "cache").mkdir()
    task = {"id": "t1", "repo": "tiny", "parent": rev, "family": "rename_hidden", "prompt": "the reading is off",
            "visible_tests": [], "explicit_tools": False, "done_gate": True, "noanchor": {"family": "rename_hidden"},
            "anchor": "pkg/clock.py::advance", "anchor_qname": "pkg.clock.advance"}
    res = B.run(task, arm, 910, str(clones / "tiny"), str(out), str(tmp_path / "cache"), Script(COMMON + LOOP + EDITS),
                40, index_dir=str(idx), encoder=Fake(), score_run=False, feedback=True, guards=True,
                harness_version=3, env_factory=FakeEnv, record_outputs=True, v2=True)
    from harness.experiments.r3 import loop
    assert loop.NUM_CTX == 28672
    log = [json.loads(x) for x in open(out / f"t1__{arm}__910.jsonl")]
    dones = [r for r in log if r.get("tool") == "done"]
    assert dones[0]["output"].startswith("Done rejected: no file has been changed yet")   # a scratch file is no change
    assert res["cycle"]["fired"] >= 1 and res["cycle"]["triggers"][0]["tool"] == "read_file"
    assert res["scratch_removed"] == ["tests/test_scratch_repro.py"]
    assert not (clones / "tiny" / "tests" / "test_scratch_repro.py").exists()
    assert [c["qual"] for c in res["def_changes"]] == ["advance"]
    if arm == AR.ARM_U:
        assert not [e for e in res["gateway"]["events"] if "scratch" in json.dumps(e)]
    json.dump({"rows": [{"id": "t1", "hidden_tests": [], "hidden_files": [], "anchors": ["pkg/clock.py::advance"],
                         "anchor_spans": {"pkg/clock.py::advance": ["pkg/clock.py", 9, 9, 10]}}]},
              open(out / "isolation.json", "w"))
    open(out / SA.OLLAMA_LOG, "w").write("time=x level=INFO msg=load\n")
    rep = SA.audit(str(out), [task], 910, arms=(arm,), v2=True)
    v = rep["v2"][arm]
    assert v["scratch_created"] == 1 and v["scratch_runs"] == 1 and v["cycle_fired"] >= 1
    assert v["zero_edit_runs"] == 0 and rep["checks"]["3_context"]["ollama_log_truncations"] == 0
    assert rep["checks"]["2_tools"]["pass"] and rep["checks"]["3_context"]["pass"] and rep["checks"]["4_leaks"]["pass"]


def test_v2_audit_fails_on_truncation_in_the_ollama_log_and_on_the_bar(tmp_path):
    for i, arm in enumerate(("BASE_IDE", "PRISM_GW_U")):
        for k in range(5):
            json.dump({"turns": 60, "end": "turn_cap", "outcome": "stuck", "seconds": 600.0},
                      open(tmp_path / f"t{k}__{arm}__910.score.json", "w"))
            (tmp_path / f"t{k}__{arm}__910.jsonl").write_text(json.dumps(
                {"turn": 1, "tool": "read_file", "args": {"path": "a.py"}, "output": "a.py (lines 1-2 of 2)",
                 "prompt_tokens": 1000}) + "\n")
    (tmp_path / SA.OLLAMA_LOG).write_text('level=WARN msg="truncating input prompt" limit=16386 prompt=33000\n')
    tasks = [{"id": f"t{k}", "repo": "r", "noanchor": {"family": "bugfix"}} for k in range(5)]
    rep = SA.audit(str(tmp_path), tasks, 910, write=False, v2=True)
    assert rep["checks"]["3_context"]["ollama_log_truncations"] == 1 and not rep["checks"]["3_context"]["pass"]
    assert rep["v2"]["bar"] == {"zero_edit_runs": 10, "zero_edit_max": 4, "turn_cap_runs": 10, "turn_cap_max": 8,
                                "runs": 10, "expected_filter_identical": True, "pass": False}
    assert not rep["pass"]


def test_refined_leak_rule_clears_the_smoke_false_positive_and_logs_the_original():
    rep = SA.audit(os.path.join(ROOT, "reports/task_general/phase4/noanchor/phase_b/smoke"), B.smoke_tasks(), 910,
                   write=False)
    assert rep["checks"]["4_leaks"]["pass"]
    assert rep["checks"]["4_leaks"]["runs_failing_original_rule"] == ["p3-hidden-07-na__PRISM_GW_U__910"]


# ------------------------------------------------------------------------------------------------ the cells
def _consts(path):
    g = {}
    for node in ast.parse(open(path).read()).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                g[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass
    return g


def test_resmoke_cell():
    p = os.path.join(ROOT, "kaggle/noanchor_phase_b_resmoke_cell.py")
    src, g = open(p).read(), _consts(p)
    bug = [t["id"] for t in B.smoke_tasks() if t["noanchor"]["family"] == "bugfix"]
    assert g["SMOKE_IDS"] == bug and len(bug) == 8 and "bf-pendulum-0a884dd3" in bug
    assert g["SEED"] == 910 and g["ARMS"] == ("BASE_IDE", "PRISM_GW_U") and g["TURN_CAP"] == 60
    assert "--v2" in g["RUN_FLAGS"] and "--ledger" not in g["RUN_FLAGS"]
    assert g["RESULTS_PATH"].endswith("phase_b/smoke2") and g["OLLAMA_ENV"]["OLLAMA_NUM_PARALLEL"] == "1"
    assert g["OLLAMA_ENV"]["OLLAMA_CONTEXT_LENGTH"] == "32768" and g["RUST_TOOLCHAIN"] == "1.97.0"
    assert "ollama_server.log" in src and "ollama\", \"ps\"" in src and '"shift"' not in src
    assert re.search(r"CODE_COMMIT = \"([0-9a-f]{40}|SET_AT_PIN)\"", src)
    assert not re.search(r"print\([^\n]*github_token", src)


def test_env_check_cell():
    p = os.path.join(ROOT, "kaggle/noanchor_env_check_cell.py")
    src, g = open(p).read(), _consts(p)
    assert g["RUST_TOOLCHAIN"] == _consts(os.path.join(ROOT, "kaggle/noanchor_phase_b_resmoke_cell.py"))[
        "RUST_TOOLCHAIN"]
    assert g["PYTHON_PINNED"] == "3.12.13" and g["UV_PINNED"] == "0.13.10"
    assert g["RESULTS_PATH"].endswith("phase_b/env_check") and g["N_BUGFIX"] == 125
    assert "harness.experiments.r4.noanchor.env_check" in src and "nvidia-smi" not in src
    assert not re.search(r"print\([^\n]*github_token", src)


# ------------------------------------------------------------------------------------------------ §16.13
class _StatusEnv:
    """run_test answers from a fixed table: {file: {test id: status}}."""

    def __init__(self, table):
        self.table = table

    def run_test(self, f):
        t = self.table.get(f)
        return {"parsed": t is not None, "tests": t or {}, "passed": sum(v == "passed" for v in (t or {}).values()),
                "failed": sum(v == "failed" for v in (t or {}).values())}


def test_start_expected_only_intersects_and_logs_every_drop(tmp_path):
    (tmp_path / "t.py").write_text("")
    task = {"id": "x", "visible_start_pass": {"t.py": ["a::ok", "a::case[new]", "a::bad"], "gone.py": ["g::x"]}}
    env = _StatusEnv({"t.py": {"a::ok": "passed", "a::bad": "failed", "a::extra": "passed"}})
    f = B.start_expected(task, env, str(tmp_path))
    assert f["before"] == 4 and f["after"] == 1 and f["expected"] == {"t.py": ["a::ok"]}       # never adds a::extra
    assert sorted((d["id"], d["status"]) for d in f["dropped"]) == [("a::bad", "failed"), ("a::case[new]", "missing"),
                                                                     ("g::x", "missing")]
    t2 = B.apply_expected(task, f)
    assert t2["visible_start_pass"] == {"t.py": ["a::ok"]} and task["visible_start_pass"]["t.py"][1] == "a::case[new]"
    assert B.apply_expected(task, {"expected": {"t.py": ["a::ok", "zzz"]}})["visible_start_pass"] == {"t.py": ["a::ok"]}


def test_absent_ids_feed_the_leak_check():
    res = {"expected_filter": {"dropped": [
        {"id": "tests.test_r.TestP::test_v[===x , != 1.0]", "status": "missing"},
        {"id": "tests.test_r.TestP::test_failing", "status": "failed"}]}}
    assert SA.absent_ids(res) == ["test_v[===x , != 1.0]", "tests.test_r.TestP::test_v[===x , != 1.0]"]
    assert SA.absent_ids({}, ["m.T::test_new"]) == ["m.T::test_new"]                   # a plain one: its full id only


def test_widened_leak_check_catches_the_first_smokes_packaging_rejection():
    rows = {json.loads(x)["id"]: json.loads(x) for x in open(os.path.join(
        ROOT, "reports/task_general/phase4/noanchor/phase_b/env_check/rows.jsonl"))}
    extra = {i: [t for f in r.get("visible_files", []) if f["failed"] == 0 for t in f["expected_not_passing"]]
             for i, r in rows.items()}
    rep = SA.audit(os.path.join(ROOT, "reports/task_general/phase4/noanchor/phase_b/smoke"), B.smoke_tasks(), 910,
                   write=False, extra_hidden=extra)
    fail = {r["run"]: r for r in rep["checks"]["4_leaks"]["runs_failing"]}
    assert set(fail) == {"bf-packaging-5a7d3386__PRISM_GW_U__910"}
    hits = fail["bf-packaging-5a7d3386__PRISM_GW_U__910"]["hidden_hits"]
    assert {h[1] for h in hits} >= {"run_tests", "done"}                            # the warning and the gate verdict
    assert all("test_nonempty_arbitrary_version[===arbitrarystring , != 1.0]" in h[2] for h in hits)


def test_the_filter_clears_the_packaging_leak_on_its_real_start_state():
    v = json.load(open(os.path.join(ROOT, "reports/task_general/phase4/noanchor/phase_b/v2_verify/"
                                          "expected_filter_packaging.json")))
    assert v["before_patch"]["gate_names_case"] and v["before_patch"]["run_tests_names_case"]
    assert not v["before_patch"]["gate_accepted"]
    assert v["after_patch"]["gate_accepted"] and not v["after_patch"]["gate_names_case"]
    assert not v["after_patch"]["run_tests_names_case"]
    assert (v["filter"]["before"], v["filter"]["after"]) == (1487, 1486)
    assert [d["status"] for d in v["filter"]["dropped"]] == ["missing"]


@pytest.mark.parametrize("arm", AR.ARMS)
def test_v2_run_reads_the_pre_step_filter_or_flags_its_own(repo, tmp_path, arm):  # noqa: F811
    clones, idx, rev = repo
    for pre in (True, False):
        out = tmp_path / f"out{pre}"
        out.mkdir()
        (tmp_path / "cache").mkdir(exist_ok=True)
        task = {"id": "t1", "repo": "tiny", "parent": rev, "family": "rename_hidden", "prompt": "p", "visible_tests": [],
                "explicit_tools": False, "noanchor": {"family": "rename_hidden"},
                "visible_start_pass": {"tests/test_x.py": ["tests.test_x::test_old", "tests.test_x::test_new[a]"]}}
        exp = tmp_path / "expected"
        if pre:
            exp.mkdir(exist_ok=True)
            json.dump({"task": "t1", "before": 2, "after": 1, "expected": {"tests/test_x.py": ["tests.test_x::test_old"]},
                       "dropped": [{"file": "tests/test_x.py", "id": "tests.test_x::test_new[a]", "status": "missing"}]},
                      open(exp / "t1.json", "w"))
        res = B.run(task, arm, 910, str(clones / "tiny"), str(out), str(tmp_path / "cache"), Script([("done", {})]), 3,
                    index_dir=str(idx), encoder=Fake(), score_run=False, feedback=True, guards=True,
                    harness_version=3, env_factory=FakeEnv, v2=True, expected_dir=str(exp) if pre else None)
        ef = res["expected_filter"]
        assert ef["source"] == ("pre-step" if pre else "in_run")
        assert ef["after"] == (1 if pre else 0) and ef["before"] == 2


def test_python_311_routing_is_only_for_the_three_tasks():
    from harness.experiments.r4.noanchor import pyruntime311 as P
    assert P.PYTHON == "3.11.18" and set(P.TASKS_311) == {"bf-rich-5a999f49", "bf-rich-f7aa3fb7", "bf-werkzeug-eef696b1"}
    env = {"UV_PYTHON_INSTALL_DIR": "/py312", "X": "1"}
    assert P.env_for("bf-cattrs-4c20ab73", env, "/py311") is env
    assert P.env_for("bf-rich-5a999f49", env, "/py311")["UV_PYTHON_INSTALL_DIR"] == "/py311"
    with pytest.raises(RuntimeError):
        P.env_for("bf-werkzeug-eef696b1", env, None)
    T = {t["id"]: t for t in B.phase_b_tasks()}
    assert [i for i, t in T.items() if (t.get("env") or {}).get("python_version") == "3.11"] == list(P.TASKS_311) or \
        sorted(i for i, t in T.items() if (t.get("env") or {}).get("python_version") == "3.11") == sorted(P.TASKS_311)
    v = json.load(open(os.path.join(ROOT, "reports/task_general/phase4/noanchor/phase_b/v2_verify/env_recheck_local/"
                                          "env_check.json")))
    assert v["tasks"] == 15 and v["ok"] == 14 and [f["id"] for f in v["failures"]] == ["bf-litestar-90f5e710"]


def test_recheck_cell_and_resmoke_pre_step():
    p = os.path.join(ROOT, "kaggle/noanchor_env_recheck_cell.py")
    src, g = open(p).read(), _consts(p)
    assert len(g["RECHECK_IDS"]) == 15 and g["PYTHON_311"] == "3.11.18" and g["RESULTS_PATH"].endswith("env_check2")
    assert g["RUST_TOOLCHAIN"] == "1.97.0" and "pyruntime311.env_for" in src and "--expected-dir" in src
    r = open(os.path.join(ROOT, "kaggle/noanchor_phase_b_resmoke_cell.py")).read()
    assert '*RUN_FLAGS, "--expected-dir", EXP_DIR' in r and "harness.experiments.r4.noanchor.env_check" in r
    assert "env_check/" not in r.replace("env_check.py", "")        # Step 2 reads nothing from the env-check folders


# ------------------------------------------------------------------------------------------------ §16.14: one execution
def _rc_tasks():
    from harness.experiments.r4.noanchor import env_recheck as RC
    return [t for t in B.phase_b_tasks() if t["id"] in RC.RECHECK_IDS]


def _row(tid, **kw):
    from harness.experiments.r4.noanchor.pyruntime311 import TASKS_311
    r = {"id": tid, "repo": "r", "ok": True, "setup_ok": True, "visible_ok": True, "visible_files": [],
         "python": "3.11" if tid in TASKS_311 else "3.12", "dropped_present_failing": [], "expected_filter": {}}
    r.update(kw)
    return r


LIT = "bf-litestar-90f5e710"
LIT_ROW = dict(ok=False, visible_ok=False, dropped_present_failing=[
    {"file": "tests/unit/test_testing/test_test_client.py", "status": "failed",
     "id": "tests.unit.test_testing.test_test_client::test_client_warns_not_initialized_async"}],
    visible_files=[{"file": "tests/unit/test_testing/test_test_client.py", "parsed": True, "failed": 17}])


def _fake(rows_by_id, calls):
    def check_one(task, env, rows, expected):
        calls.append((task["id"], env.get("UV_PYTHON_INSTALL_DIR")))
        with open(rows, "a") as fh:
            fh.write(json.dumps(rows_by_id[task["id"]]) + "\n")
    return check_one


def _first_rows(tmp_path):
    from harness.experiments.r4.noanchor import env_recheck as RC
    return os.path.join(ROOT, RC.FIRST_ROWS)


def test_stage1_fail_fast_stops_at_the_first_unexpected_failure(tmp_path):
    from harness.experiments.r4.noanchor import env_recheck as RC
    tasks = _rc_tasks()
    order = sorted(RC.RECHECK_IDS, key=lambda i: ({t["id"]: t for t in tasks}[i]["repo"], i))
    rows = {i: _row(i) for i in order}
    rows[LIT] = _row(LIT, **LIT_ROW)
    bad = order[4]
    rows[bad] = _row(bad, ok=False, setup_ok=False, setup_error="SetupError: install failed")
    calls = []
    with pytest.raises(RC.RecheckFailed, match=bad):
        RC.run(str(tmp_path / "e2"), tasks, "c", "k", {"UV_PYTHON_INSTALL_DIR": "/py312"}, "/py311",
               _first_rows(tmp_path), ROOT, check_one=_fake(rows, calls), log=lambda m: None)
    assert [c[0] for c in calls] == order[:5]                                   # nothing after the failure ran
    assert not os.path.exists(tmp_path / "e2" / RC.VERDICT)
    # an unexpected second failure in litestar's own file is not the documented exception
    two = dict(LIT_ROW, dropped_present_failing=LIT_ROW["dropped_present_failing"] + [
        {"file": "x.py", "id": "x::y", "status": "failed"}])
    assert RC.judge(_row(LIT, **two)) == (False, None) and RC.judge(_row(LIT, **LIT_ROW)) == (True, LIT)
    assert RC.judge(_row("bf-rich-5a999f49", python="3.12")) == (False, None)       # a 3.11 task on 3.12: refused


def test_stage1_completes_routes_python_311_and_resumes(tmp_path):
    from harness.experiments.r4.noanchor import env_recheck as RC
    tasks = _rc_tasks()
    rows = {i: _row(i) for i in RC.RECHECK_IDS}
    rows[LIT] = _row(LIT, **LIT_ROW)
    out = tmp_path / "e2"
    out.mkdir()
    keep = sorted(RC.RECHECK_IDS)[:3]                                            # a stopped earlier attempt
    with open(out / "rows.jsonl", "w") as fh:
        for i in keep:
            fh.write(json.dumps(rows[i]) + "\n")
        fh.write(json.dumps(_row("bf-scrapy-0778a741", ok=False, setup_ok=False)) + "\n")   # its failure: re-run
    calls = []
    v = RC.run(str(out), tasks, "c", "k", {"UV_PYTHON_INSTALL_DIR": "/py312"}, "/py311", _first_rows(tmp_path), ROOT,
               check_one=_fake(rows, calls), log=lambda m: None)
    assert not set(keep) & {c[0] for c in calls} and "bf-scrapy-0778a741" in {c[0] for c in calls}
    assert {c[0]: c[1] for c in calls}["bf-werkzeug-eef696b1"] == "/py311"
    assert {c[0]: c[1] for c in calls}["bf-sqlglot-0c79658d"] == "/py312"
    assert (v["clean"], v["joined_ready"], v["joined_tasks"], v["exceptions"]) == (14, 124, 125, [LIT])
    assert v["litestar_baseline_failure"]["confirmed"] and v["litestar_baseline_failure"]["status_at_start"] == ["failed"]
    assert RC.completed(str(out)) and os.path.exists(out / "ENV_CHECK.md")
    again = RC.run(str(out), tasks, "c", "k", {}, "/py311", _first_rows(tmp_path), ROOT,
                   check_one=lambda *a: pytest.fail("a completed stage 1 must be skipped"), log=lambda m: None)
    assert again["joined_ready"] == 124


def test_both_output_folders_push_separately_and_restore(tmp_path):
    from harness.experiments.r4.noanchor import env_recheck as RC
    from harness.experiments.r4.noanchor import kaggle_push as KP
    remote, sce, wt = tmp_path / "remote.git", tmp_path / "SCE", tmp_path / "wt"
    run = lambda *a, cwd=None: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True)  # noqa: E731
    run("init", "-q", "--bare", str(remote))
    run("clone", "-q", str(remote), str(sce))
    (sce / "README").write_text("x")
    run("add", ".", cwd=sce)
    run("-c", "user.email=x@y", "-c", "user.name=x", "commit", "-qm", "1", cwd=sce)
    run("push", "-q", "origin", "HEAD:feat", cwd=sce)
    run("fetch", "-q", "origin", "feat", cwd=sce)
    run("worktree", "add", "-q", "--detach", str(wt), "origin/feat", cwd=sce)
    e2, s2 = "reports/x/env_check2", "reports/x/smoke2"
    (sce / e2).mkdir(parents=True)
    (sce / e2 / "ENV_CHECK.md").write_text("# 124 / 125")
    json.dump({"complete": True, "ok": True}, open(sce / e2 / RC.VERDICT, "w"))
    assert KP.push_dir(str(sce), str(wt), "feat", str(sce / e2), e2, "stage 1", log=lambda m: None)
    (sce / s2).mkdir(parents=True)
    (sce / s2 / "SMOKE_AUDIT.md").write_text("# audit")
    assert KP.push_dir(str(sce), str(wt), "feat", str(sce / s2), s2, "stage 2", log=lambda m: None)
    tip = subprocess.run(["git", "--git-dir", str(remote), "ls-tree", "-r", "--name-only", "feat"], capture_output=True,
                         text=True).stdout.split()
    assert f"{e2}/ENV_CHECK.md" in tip and f"{e2}/{RC.VERDICT}" in tip and f"{s2}/SMOKE_AUDIT.md" in tip
    log = subprocess.run(["git", "--git-dir", str(remote), "log", "--format=%s", "feat"], capture_output=True,
                         text=True).stdout.split("\n")
    assert log[:2] == ["stage 2", "stage 1"]                                     # env_check2 pushed first
    shutil_rm = __import__("shutil").rmtree
    shutil_rm(sce / "reports")
    assert KP.restore_dir(str(sce), "feat", e2) and RC.completed(str(sce / e2))       # the resume skip, from GitHub
    assert not KP.restore_dir(str(sce), "feat", "reports/x/none")


def test_resmoke_cell_runs_stage_1_first():
    s = open(os.path.join(ROOT, "kaggle/noanchor_phase_b_resmoke_cell.py")).read()
    order = [s.index("CARGO_BIN, RUST_INFO = install_rust()"), s.index("RC.run(ENV2"),
             s.index('f"noanchor env re-check: {VERDICT'), s.index("TOKENIZER_URL, f"), s.index("hf_hub_download("),
             s.index("ollama-linux-amd64"), s.index('"ollama", "pull"'), s.index('noanchor.phase_b", tid')]
    assert order == sorted(order)
    assert "if RC.completed(ENV2):" in s and "KP.restore_dir(SCE_DIR, BRANCH, ENV2_PATH" in s
    assert 'stop(f"stage 1 (the 15-task re-check) failed: {exc}")' in s
    g = _consts(os.path.join(ROOT, "kaggle/noanchor_phase_b_resmoke_cell.py"))
    assert g["ENV2_PATH"].endswith("phase_b/env_check2") and g["RESULTS_PATH"].endswith("phase_b/smoke2")
    assert g["PYTHON_311"] == "3.11.18" and "fastmcp" in g["REPO_URLS"]


def test_guard_replay_on_smoke_logs():
    """§16.16: the gated guard clears the 4 re-smoke runs the ungated one killed and still raises on synthetic cuts."""
    import os
    from harness.experiments.r4.noanchor import guard_replay
    d = "reports/task_general/phase4/noanchor/phase_b"
    if not os.path.isdir(os.path.join(d, "smoke2")):
        pytest.skip("smoke logs not present")
    out = guard_replay.replay(d)
    assert out["pass"] and len(out["killed_runs"]) == 4


def test_refactor_inventory_bins_and_table():
    """§16.17: caller bins and the per-family table (validated subset)."""
    from harness.experiments.r4.noanchor import refactor_inventory as RI
    assert [RI.caller_bin(n) for n in (0, 1, 2, 4, 5, 9)] == ["0", "1", "2-4", "2-4", "5+", "5+"]
    assert len(RI.PILOT) == 9 and len(RI.HELD_OUT) == 6 and not set(RI.PILOT) & set(RI.HELD_OUT)
    rows = [{"repo": "cattrs", "family": "move", "qname": "a", "callers": 3},
            {"repo": "fastmcp", "family": "move", "qname": "b", "callers": 1}]
    t = RI.table(rows, {("cattrs", "move", "a")})
    assert t["move"]["pilot"] == {"2-4": 1} and t["move"]["held_out"] == {}


def test_module_of_vs_import_root():
    """§16.17: Move Option (a)'s module_of matches the import path for src/ and flat layouts, not nested ones."""
    assert V.module_of("src/cattrs/relocated_ops.py") == "cattrs.relocated_ops"
    assert V.module_of("rich/relocated_ops.py") == "rich.relocated_ops"
    assert V.module_of("pydantic_ai_slim/pydantic_ai/relocated_ops.py") != "pydantic_ai.relocated_ops"   # no tree


def test_module_of_nested_layout(tmp_path):
    """§16.18: with the working tree, a nested layout imports from its package root; src/ and flat layouts unchanged."""
    for d in ("pydantic_ai_slim/pydantic_ai/profiles", "src/cattrs", "rich"):
        (tmp_path / d).mkdir(parents=True)
    for d in ("pydantic_ai_slim/pydantic_ai", "pydantic_ai_slim/pydantic_ai/profiles", "src/cattrs", "rich"):
        (tmp_path / d / "__init__.py").write_text("")
    w = str(tmp_path)
    assert V.module_of("pydantic_ai_slim/pydantic_ai/relocated_ops.py", w) == "pydantic_ai.relocated_ops"
    assert V.module_of("pydantic_ai_slim/pydantic_ai/profiles/x_ops.py", w) == "pydantic_ai.profiles.x_ops"
    assert V.module_of("src/cattrs/relocated_ops.py", w) == V.module_of("src/cattrs/relocated_ops.py") == \
        "cattrs.relocated_ops"
    assert V.module_of("rich/relocated_ops.py", w) == V.module_of("rich/relocated_ops.py") == "rich.relocated_ops"


def test_v2_pick_order_balances_families_and_repos():
    """§16.18: round-robin over the 4 families, alternating pilot / held-out repositories within a family."""
    from harness.experiments.r4.noanchor import v2_select as VS
    rows = [{"repo": r, "family": f, "kind": f, "target": f"{r}.{f}.{i}", "callers": 2}
            for f in VS.FAMILY_ORDER for r in ("cattrs", "fastmcp", "rich", "werkzeug") for i in range(2)]
    order = VS.pick_order(rows)
    assert [r["family"] for r in order[:8]] == list(VS.FAMILY_ORDER) * 2
    first_moves = [r["repo"] for r in order if r["family"] == "move"][:4]
    assert first_moves[0] in ("cattrs", "rich") and first_moves[1] in ("fastmcp", "werkzeug")
    assert len({(r["repo"], r["target"]) for r in order}) == len(rows)
