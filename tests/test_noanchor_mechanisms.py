"""§16.21: the mechanism checklist's contract tests (`harness/experiments/r4/noanchor/mechanisms.py`). They pin what no
other test pinned: the inactive PRISM mechanisms are never called in PRISM_GW_U (run for real, with every one of them
wrapped to record a call), the live tools match the checklist, the pinned constants agree across the code and the
cells, the outcome is gated on done, possible references never block done, the frozen code is untouched, and the
checklist itself (every named test exists; the document is generated from the manifest; the post-run section is
printed). No GPU, no network; a few seconds."""
import json
import os
import re
import subprocess
import sys

import pytest

from harness.experiments.r4.noanchor import arms as AR
from harness.experiments.r4.noanchor import mechanisms as M
from harness.experiments.r4.noanchor import phase_b as B
from tests.test_noanchor_arms import A_SRC, B_SRC, COMMON, FakeEnv, Script, _edit
from tests.test_noanchor_phase_a1 import Fake, repo  # noqa: F401  (the fixture)

ROOT = M.ROOT


@pytest.fixture(autouse=True, scope="module")
def _loop_restored():
    yield
    AR.uninstall()


# ------------------------------------------------------------------------------------------------ the checklist
def test_manifest_tests_exist():
    assert M.missing_tests() == []
    ids = [it["id"] for it in M.ITEMS]
    assert len(ids) == len(set(ids)) and {i[0] for i in ids} == set(M.GROUPS)
    assert all(k in M.KINDS for it in M.ITEMS for k, _ in it["checks"])
    assert all(any(k != "manual" for k, _ in it["checks"]) for it in M.ITEMS if it["id"] not in ("P8", "A7"))


def test_checklist_doc_is_generated_from_the_manifest():
    doc = open(os.path.join(ROOT, M.DOC)).read()
    assert doc == M.render_doc(), "regenerate: python -m harness.experiments.r4.noanchor.mechanisms --write-doc"


def test_post_run_checklist_section():
    from harness.experiments.r4.noanchor import sweep as SW
    s = SW.summarize([], [{"task": "t", "seed": 911, "ok": False, "problems": ["the arms differ"]}])
    st = {"session": 1, "code": "c", "config_sha256": "d", "runs_done": 0, "runs_total": 432, "stopped": None,
          "given_up": [], "cell_seconds": 1, "session_summary": s, "cumulative": s,
          "checks_by_seed": {911: {"3_context": {"pass": True}, "4_leaks": {"pass": True},
                                   "5_gateway": {"pass": False, "runs_failing": ["r"]}}}}
    rows = {(r["id"], r["key"]): r["result"] for r in M.post_run_rows(st)}
    assert rows[("G1", "check_5")] == "FAIL" and rows[("H3", "check_3")] == "PASS"
    assert rows[("S4", "filter_parity")] == "FAIL" and rows[("A5", "given_up")] == "PASS"
    assert rows[("G2", "blocked_done_cap")] == "INFO"
    md = SW.status_markdown(st)
    assert "## Mechanism checklist (post-run" in md and "| G1 | `check_5` | FAIL |" in md
    from harness.experiments.r4.noanchor import smoke_audit as SA
    from harness.experiments.r4.noanchor.phase_b import smoke_tasks
    smoke = SA.audit(os.path.join(ROOT, "reports/task_general/phase4/noanchor/phase_b/smoke"), smoke_tasks(), 910,
                     write=False, v2=True)
    assert "| G1 | `check_5` | FAIL |" in SA.markdown(smoke)          # smoke 1's spurious ColorTriplet commit


# ------------------------------------------------------------------------------------------------ live vs inactive
def test_live_tools_match_the_checklist():
    for arm, tools in M.LIVE_TOOLS.items():
        assert list(AR.arm_docs(arm)) == tools
    assert set(M.LIVE_TOOLS["BASE_IDE"]) ^ set(M.LIVE_TOOLS["PRISM_GW_U"]) == {
        "find_references", "prism_find_references", "prism_change_context"}
    doc = open(os.path.join(ROOT, M.DOC)).read()
    assert all(f"`{t}`" in doc for t in M.LIVE_TOOLS["PRISM_GW_U"])


def _record(monkeypatch, owner, name, calls, label):
    """Wrap `owner.name` (and every module-level alias of the same object) to record each call, then run it."""
    orig = getattr(owner, name)

    def wrapper(*a, **k):
        calls.append(label)
        return orig(*a, **k)
    monkeypatch.setattr(owner, name, wrapper)
    if not isinstance(owner, type):
        for m in list(sys.modules.values()):
            if m is not None and m is not owner and getattr(m, name, None) is orig:
                monkeypatch.setattr(m, name, wrapper)


def test_inactive_prism_mechanisms_are_never_called_in_u(repo, tmp_path, monkeypatch):  # noqa: F811
    import prism.impact.exemplar as EX
    import prism.mcp.server  # noqa: F401  (loads its by-name aliases before wrapping)
    import prism.packer.candidate_index as CI
    import prism.packer.submodular_knapsack as SK
    import prism.slicer.distance as DIST
    import prism.slicer.knapsack as KN
    import prism.tagger.engine as TE
    import prism.traversal.continuous_dijkstra as CD
    from harness.experiments.r3 import loop as LOOP
    from harness.experiments.r3 import tools as TOOLS  # noqa: F401
    from harness.experiments.r3 import working_index as WI
    from prism.gateway.gateway import Gateway
    off, on = [], []
    for owner, name in ((CD, "compute_topological_distances"), (CD, "build_causal_graph"),
                        (CD, "_dijkstra_path_lengths"), (SK, "pack_symbol_context"),
                        (SK, "pack_symbol_context_requested"), (SK, "select_submodular_context"),
                        (KN.ContextKnapsackPacker, "__init__"), (DIST.DistanceEngine, "__init__"),
                        (TE.TaggingEngine, "__init__"),
                        (EX, "exemplar_for"), (EX, "pick_exemplar"), (EX, "pack_exemplar"),
                        (Gateway, "capture_pre_snapshot")):
        _record(monkeypatch, owner, name, off, f"{getattr(owner, '__name__', owner)}.{name}")
    _record(monkeypatch, CI, "walk_callers", on, "walk_callers")
    seen = {}
    wi_init, agent_init = WI.WorkingIndex.__init__, LOOP.AgentRun.__init__

    def wi_spy(self, *a, **k):
        seen["lazy_tags"] = k.get("lazy_tags")
        return wi_init(self, *a, **k)

    def agent_spy(self, *a, **k):
        seen["ledger"] = k.get("ledger", "absent")
        return agent_init(self, *a, **k)
    monkeypatch.setattr(WI.WorkingIndex, "__init__", wi_spy)
    monkeypatch.setattr(LOOP.AgentRun, "__init__", agent_spy)
    clones, idx, rev = repo
    calls = COMMON + [("prism_find_references", {"symbol": "pkg.clock.advance"}),
                      ("prism_change_context", {"symbol": "pkg.clock.advance"}),
                      ("edit_file", {"path": "pkg/clock.py", "old": "def advance(clock, hours):",
                                     "new": "def advance_by(clock, hours):"}),
                      ("edit_file", {"path": "pkg/report.py", "old": "from pkg.clock import advance\n",
                                     "new": "from pkg.clock import advance_by\n"}),
                      ("edit_file", {"path": "pkg/report.py", "old": "return advance(clock, 1)",
                                     "new": "return advance_by(clock, 1)"}),
                      ("done", {"summary": "renamed"})]
    task = {"id": "t1", "repo": "tiny", "parent": rev, "family": "delete", "prompt": "the reading is off",
            "visible_tests": [], "explicit_tools": False}
    out = tmp_path / "out"
    out.mkdir()
    (tmp_path / "cache").mkdir()
    res = B.run(task, AR.ARM_U, 1, str(clones / "tiny"), str(out), str(tmp_path / "cache"), Script(calls), 30,
                index_dir=str(idx), encoder=Fake(), score_run=False, feedback=True, guards=True, harness_version=3,
                env_factory=FakeEnv, v2=True)
    log = [json.loads(x) for x in open(out / "t1__PRISM_GW_U__1.jsonl")]
    ctx = next(r for r in log if r.get("tool") == "prism_change_context")
    assert not (ctx.get("output_head") or "").startswith("error"), ctx
    assert res["end"] == "done" and res["arm_tools"] == sorted(M.LIVE_TOOLS["PRISM_GW_U"])
    assert off == [], f"inactive mechanisms ran in PRISM_GW_U: {sorted(set(off))}"
    assert "walk_callers" in on                                # the change context's callers: the 0-1 BFS
    assert seen == {"lazy_tags": True, "ledger": None}         # tags lazy (never read); no progress ledger


def test_capture_pre_snapshot_is_not_wired():
    d = os.path.join(ROOT, "harness/experiments/r4/noanchor")
    hits = [f for f in os.listdir(d) if f.endswith(".py") and f != "mechanisms.py"
            and "capture_pre_snapshot(" in open(os.path.join(d, f)).read()]
    assert hits == []


def test_static_guard_skips_uncertain_edges():
    """`src/prism` is frozen, so its source is a stable contract: the arity check reads confident CALLS edges only,
    and the guard never returns a blocking decision."""
    src = open(os.path.join(ROOT, "src/prism/gateway/static_guard.py")).read()
    assert re.search(r'relation"\) == "CALLS" and d\.get\("kind"\) != "TENTATIVE_CALL" and d\.get\("via"\) != '
                     r'"name_match"', src)
    assert "INSTANTIATES" not in src and "Decision(True" not in src


def test_possible_references_never_block_done(tmp_path):
    from harness.experiments.r4.noanchor.ugateway import UGateway
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "a.py").write_text(A_SRC)
    (tmp_path / "pkg" / "b.py").write_text(B_SRC)
    (tmp_path / "pkg" / "c.py").write_text("def other(x):\n    return x.make(1, 2)\n")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)

    def refs(sym):
        if sym in ("pkg/a.py:5", "pkg.a.make"):
            rows = {("pkg/a.py", 5, 4): ("definition", "pkg.a"), ("pkg/b.py", 1, 26): ("import", "<module>"),
                    ("pkg/b.py", 6, 11): ("call", "pkg.b.run")}
            return {"target": "pkg.a.make", "leaf": "make", "rows": rows, "file": "pkg/a.py",
                    "possible": {("pkg/c.py", 2, 13): ("call", "pkg.c.other")},
                    "possible_reasons": {("pkg/c.py", 2): "an untyped receiver matched by name"}}
        raise KeyError(sym)
    gw = UGateway(str(tmp_path), refs, fixes=True)
    _edit(gw, tmp_path, 1, "pkg/a.py", "def make(a, b):", "def build(a, b):")
    assert [t["family"] for t in gw.targets] == ["rename"]
    d = gw.before(2, "done", {})
    assert d.block and "pkg/b.py" in d.message                 # the resolved places still block
    _edit(gw, tmp_path, 3, "pkg/b.py", "from pkg.a import Server, make", "from pkg.a import Server, build")
    _edit(gw, tmp_path, 4, "pkg/b.py", "return make(1, 2)", "return build(1, 2)")
    d = gw.before(5, "done", {})
    assert not d.block                                         # pkg/c.py's possible use is listed, never blocking
    assert "x.make(1, 2)" in (tmp_path / "pkg" / "c.py").read_text()


# ------------------------------------------------------------------------------------------------ constants
def test_pinned_constants():
    from harness.experiments.r3 import compaction, harness_version, loop
    from harness.experiments.r4 import pyruntime
    from harness.experiments.r4.noanchor import pyruntime311, sweep, ugateway, v2
    assert (pyruntime.PYTHON, pyruntime.UV) == ("3.12.13", "0.13.10")
    cells = {c: open(os.path.join(ROOT, "kaggle", c)).read() for c in
             ("noanchor_v2_prep_cell.py", "noanchor_v2_sweep_cell.py")}
    for name, src in cells.items():
        assert 'PYTHON_PINNED = "3.12.13"' in src and 'UV_PINNED = "0.13.10"' in src, name
        assert 'RUST_TOOLCHAIN = "1.97.0"' in src, name
    sw = cells["noanchor_v2_sweep_cell.py"]
    assert '"OLLAMA_NUM_PARALLEL": "1"' in sw and "TURN_CAP = 60" in sw and "NUM_CTX = 32768" in sw
    assert compaction.KEEP_RECENT == 6 and set(compaction.REFERENCE_TOOLS) >= {"find_references",
                                                                               "prism_find_references"}
    assert (AR.NUM_CTX, AR.WINDOW_V2) == (32768, 28672)
    assert AR.WINDOW_V2 + 1250 + loop.ANSWER_TOKENS <= AR.NUM_CTX + 1250       # schemas sit in the 4,096 headroom
    assert AR.NUM_CTX - AR.WINDOW_V2 == loop.ANSWER_TOKENS == 4096
    assert (v2.PROMPT_HARD_MAX, v2.CUT_BAND, v2.CUT_DROP, v2.CUT_POSSIBLE_EST) == (30720, 600, 2048, 20000)
    assert v2.CYCLE_WINDOW == 24
    assert harness_version.RESAMPLE_TEMPERATURES == (0.7, 0.85, 1.0) and harness_version.RESAMPLE_RUN_CAP == 30
    assert loop.TEMPERATURE == 0.2 and loop.STUCK_DONE_REJECTIONS == 3 and ugateway.DONE_BLOCK_CAP == 3
    cfg = harness_version.config(3)
    assert not cfg.loop_mask and not cfg.line_edit
    assert sweep.SEEDS == (911, 912, 913) and not set(pyruntime311.TASKS_311) & {
        t["id"] for t in sweep.v1_tasks()}                                   # no 3.11 task in the sweep


# ------------------------------------------------------------------------------------------------ scoring
def test_outcome_is_gated_on_done():
    from harness.experiments.r3.runner import outcome
    ok = {"score": {"resolved": True}}
    assert outcome(dict(ok, stop="done")) == "resolved"
    assert outcome(dict(ok, end="turn_cap")) == "stuck"                  # a passing tree at the cap is not resolved
    assert outcome(dict(ok, stop="stuck_done")) == "stuck_done"
    assert outcome({"stop": "done", "score": {"resolved": False}}) == "unresolved"


# ------------------------------------------------------------------------------------------------ frozen code
FROZEN_BASE = "15589d85"


def test_frozen_code_is_untouched():
    git = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)  # noqa: E731
    if git("cat-file", "-e", FROZEN_BASE + "^{commit}").returncode != 0:
        pytest.skip("the frozen base commit is not in this clone")
    bug = git("ls-files", "*tasks_bugfix_v1.json").stdout.split()
    r = git("diff", "--quiet", FROZEN_BASE, "--", "harness/experiments/r3", "src/prism", "docs/r4/confirm",
            "reports/r4", "harness/experiments/r4/pyruntime.py", *bug)
    assert r.returncode == 0, "frozen code changed since " + FROZEN_BASE
    v1 = ["harness/experiments/r4/noanchor/" + f for f in ("frozen_prompts_v1.json", "tasks_v4_noanchor.json",
                                                            "dense_plan.json")]
    for f in v1:                                               # each unchanged since the commit that added it
        first = git("log", "--diff-filter=A", "--format=%H", "--", f).stdout.split()
        assert first and git("diff", "--quiet", first[-1], "HEAD", "--", f).returncode == 0, f
        assert git("diff", "--quiet", "HEAD", "--", f).returncode == 0, f
