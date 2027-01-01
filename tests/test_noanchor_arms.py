"""The no-anchor Phase B arms (harness/experiments/r4/noanchor/arms.py, ugateway.py, phase_b.py): menu parity, the
shared discovery tools, PRISM_GW_U's mutable-target gateway, the neutral done gate, the task conversion, and both arms
end to end with a scripted model. No GPU, no network."""
import json
import subprocess

import numpy as np
import pytest

from harness.experiments.r4.noanchor import arms as AR
from harness.experiments.r4.noanchor import phase_b as B
from harness.experiments.r4.noanchor.ugateway import UGateway, classify
from tests.test_noanchor_phase_a1 import Fake, _vec, repo  # noqa: F401  (the fixture)


@pytest.fixture(autouse=True, scope="module")
def _loop_restored():
    """`install()` changes the agent loop of this process: put it back for the other test modules."""
    yield
    AR.uninstall()


# ------------------------------------------------------------------------------------------------ menus
def test_menus_differ_only_in_the_reference_tools():
    AR.install()
    from harness.experiments.r3 import loop
    ide = list(loop.shared_doc(AR.ARM_IDE, True, True)) + list(loop.index_doc(AR.ARM_IDE))
    u = list(loop.shared_doc(AR.ARM_U, True, True)) + list(loop.index_doc(AR.ARM_U))
    assert set(u) - set(ide) == {"prism_find_references", "prism_change_context"}
    assert set(ide) - set(u) == {"find_references"}
    common = [t for t in ide if t in u]
    assert common == [t for t in u if t in ide]                         # the same order
    assert {"semantic_search", "lexical_search", "outline", "go_to_definition", "hover", "workspace_symbol",
            "get_errors", "ast_search", "run_shell", "read_file", "grep", "edit_file", "edit_lines", "run_tests",
            "done"} <= set(common)
    pi, pu = (loop.system_prompt(a, False, True, True).splitlines() for a in (AR.ARM_IDE, AR.ARM_U))
    strip = lambda ls: [x for x in ls if not x.startswith(("- find_references", "- prism_"))]  # noqa: E731
    assert strip(pi) == strip(pu)                                       # only the tool lines differ
    for a, names in ((AR.ARM_IDE, ide), (AR.ARM_U, u)):
        nt = loop.native_tools(a, True, True)
        assert [t["function"]["name"] for t in nt] == names
        assert all(t["function"]["parameters"]["required"] or t["function"]["name"] in ("list_dir", "run_tests", "done")
                   for t in nt)


def test_other_arms_and_the_context_window():
    AR.install()
    from harness.experiments.r3 import loop, mistral_raw
    assert loop.index_doc("PRISM_GW_R") == loop.PRISM_MENU_DOC and loop.index_doc("BASELINE_LSP") == loop.LSP_DOC
    assert [t["function"]["name"] for t in loop.native_tools("PRISM_GW_R")][-3:] == list(loop.PRISM_MENU_DOC)
    assert loop.NUM_CTX == mistral_raw.NUM_CTX == AR.NUM_CTX == 32768
    AR.uninstall()
    assert loop.NUM_CTX == mistral_raw.NUM_CTX == 20480 and loop.index_doc(AR.ARM_IDE.replace("BASE_IDE", "X")) == \
        loop.BASELINE_DOC
    AR.install()


# ------------------------------------------------------------------------------------------------ discovery
def _dense(work, idx, rev):
    rows = [json.loads(x) for x in open(idx / "tiny" / f"chunks_{rev[:12]}.jsonl")]
    return AR.DenseSearch(str(work), rows, np.load(idx / "tiny" / "vectors.f16.npy"), _vec, Fake().encode)


@pytest.fixture
def work(repo, tmp_path):  # noqa: F811
    clones, idx, rev = repo
    w = tmp_path / "w"
    subprocess.run(["git", "-C", str(clones / "tiny"), "worktree", "add", "-q", "--detach", str(w), rev], check=True)
    return w, idx, rev


def test_semantic_search_ranks_files_best_first_with_labels_and_reembeds_edits(work):
    w, idx, rev = work
    d = _dense(w, idx, rev)
    out = d.query("daylight saving clock")
    lines = out.splitlines()
    assert lines[1].startswith("#1 pkg/clock.py (score ") and lines[2].startswith("#2 ")
    scores = [float(x.split("(score ")[1].split(")")[0]) for x in lines[1:]]
    assert scores == sorted(scores, reverse=True)
    (w / "pkg" / "net.py").write_text("def fetch(url):\n    # daylight saving clock over the network\n    return url\n")
    assert d.changed() == ["pkg/net.py"]
    assert "pkg/net.py" in d.query("daylight saving network").splitlines()[1]      # its new text is searched


def test_lexical_outline_errors_and_lsp(work):
    from harness.experiments.r3.baseline_tools import BaselineTools
    w, _idx, _rev = work
    out = AR.lexical_search(str(w), BaselineTools(str(w)), "shift hours")
    assert out.splitlines()[1].startswith("#1 pkg/clock.py (score ")
    o = AR.outline(str(w), "pkg/clock.py")
    assert "1: class Clock" in o and "4: Clock.shift(self, hours)" in o and "9: advance(clock, hours)" in o
    assert "wall clock" not in o and "return" not in o                  # no docstrings, no bodies
    assert AR.outline(str(w), "nope.py").startswith("error")
    (w / "pkg" / "bad.py").write_text("import os\n\ndef f():\n    return undefined_name\n")
    e = AR.get_errors(str(w), "pkg/bad.py")
    assert "undefined name 'undefined_name'" in e and "'os' imported but unused" in e
    assert AR.get_errors(str(w), "pkg/clock.py").endswith("no problems found")
    lsp = AR.Lsp(str(w))
    assert lsp.go_to_definition("pkg.clock.advance").startswith("pkg/clock.py:9: function")
    assert "A wall clock." in lsp.hover("pkg.clock.Clock")
    assert "pkg/clock.py:4" in lsp.workspace_symbol("shift")


# ------------------------------------------------------------------------------------------------ U's gateway
A_SRC = "class Server:\n    pass\n\n\ndef make(a, b):\n    return Server()\n"
B_SRC = "from pkg.a import Server, make\n\n\ndef run():\n    s = Server()\n    return make(1, 2)\n"


def _refs_in(root):
    """`_refs`, with `path:line` read from the file as it is now (as PRISM's index resolves it)."""
    def refs(sym):
        if sym.startswith("pkg/a.py:"):
            line = (root / "pkg" / "a.py").read_text().splitlines()[int(sym.split(":")[1]) - 1]
            sym = "pkg.a.Server" if "class Server" in line else "pkg.a.make" if "def make" in line else sym
        return _refs(sym)
    return refs


def _refs(sym):
    if sym in ("pkg/a.py:1", "pkg.a.Server"):
        rows = {("pkg/a.py", 1, 6): ("definition", "pkg.a"), ("pkg/a.py", 6, 11): ("call", "pkg.a.make"),
                ("pkg/b.py", 1, 18): ("import", "<module>"), ("pkg/b.py", 5, 8): ("call", "pkg.b.run")}
        return {"target": "pkg.a.Server", "leaf": "Server", "rows": rows, "possible": {}, "file": "pkg/a.py"}
    if sym in ("pkg/a.py:5", "pkg.a.make"):
        rows = {("pkg/a.py", 5, 4): ("definition", "pkg.a"), ("pkg/b.py", 1, 26): ("import", "<module>"),
                ("pkg/b.py", 6, 11): ("call", "pkg.b.run")}
        return {"target": "pkg.a.make", "leaf": "make", "rows": rows, "possible": {}, "file": "pkg/a.py"}
    raise KeyError(sym)


@pytest.fixture
def grepo(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "a.py").write_text(A_SRC)
    (tmp_path / "pkg" / "b.py").write_text(B_SRC)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def _edit(gw, root, turn, path, old, new):
    args = {"path": path, "old": old, "new": new}
    d = gw.before(turn, "edit_file", args)
    if d.block:
        return d.message
    p = root / path
    p.write_text(new if old == "" else p.read_text().replace(old, new, 1))
    return gw.after(turn, "edit_file", args, f"edited {path} at line 1: replaced 1 lines with 1")


def test_classify_reads_the_family_from_the_edit():
    assert classify(A_SRC, A_SRC.replace("class Server:", "class Host:"))[0] == {
        "family": "rename", "qual": "Server", "line": 1, "new": "Host"}
    assert classify(A_SRC, A_SRC.replace("class Server:\n    pass\n\n\n", ""))[0]["family"] == "delete"
    assert classify(A_SRC, A_SRC.replace("def make(a, b):", "def make(a, *, b):"))[0] == {
        "family": "signature", "qual": "make", "line": 5, "param": "b"}
    assert classify(A_SRC, A_SRC.replace("return Server()", "return Server(1)")) == []      # a body edit
    moved = A_SRC.replace("\n\ndef make(a, b):\n    return Server()\n", "")
    assert classify(A_SRC, moved, lambda n: "pkg/c.py" if n == "make" else None)[0] == {
        "family": "move", "qual": "make", "line": 5, "new_file": "pkg/c.py"}


def test_u_never_reads_the_prompt_and_commits_a_rename_from_the_edit(grepo):
    gw = UGateway(str(grepo), _refs_in(grepo))
    assert gw.targets == [] and gw.status() == "" and not gw.before(1, "done", {}).block
    gw.before(1, "prism_find_references", {"symbol": "pkg.a.Server"})
    note = gw.after(1, "prism_find_references", {"symbol": "pkg.a.Server"}, "`pkg.a.Server` ...")
    assert gw.tentative == "pkg.a.Server" and "will track every use" in note
    assert not gw.before(2, "done", {}).block                          # a tentative target never blocks
    e = _edit(gw, grepo, 3, "pkg/a.py", "class Server:", "class Host:")
    assert "this edit renames `pkg.a.Server`: PRISM now tracks every use of it (3 place(s) left" in e
    st = gw.status()                                                  # the full list first, then compact (R's delta)
    assert st.startswith("PRISM live worklist") and "pkg/b.py" in st and "compact" in gw.status()
    d = gw.before(4, "done", {})
    assert d.block and "3 of 4" in d.message
    for t, (path, old, new) in enumerate([("pkg/a.py", "return Server()", "return Host()"),
                                          ("pkg/b.py", "import Server", "import Host"),
                                          ("pkg/b.py", "s = Server()", "s = Host()")], 5):
        _edit(gw, grepo, t, path, old, new)
    assert gw.pending() == [] and not gw.before(9, "done", {}).block
    f = gw.finish()
    assert [x["family"] for x in f["targets"]] == ["rename"] and f["targets"][0]["finish"]
    assert [e["type"] for e in f["events"] if e["type"] != "def_change"] == ["tentative", "target_commit"]
    assert [(e["qual"], e["family"], e["status"]) for e in f["events"] if e["type"] == "def_change"] == \
        [("Server", "rename", "candidate")]                       # check 5's per-edit record


def test_u_signature_delete_drop_and_two_targets(grepo):
    gw = UGateway(str(grepo), _refs_in(grepo))
    e = _edit(gw, grepo, 1, "pkg/a.py", "def make(a, b):", "def make(a, *, b):")
    assert "changes the signature of `pkg.a.make`" in e and gw.pending() == [("pkg/b.py", 6)]
    assert gw.before(2, "done", {}).block
    e = _edit(gw, grepo, 3, "pkg/a.py", "def make(a, *, b):", "def make(a, b):")     # undone
    assert "`pkg.a.make`'s change was undone" in e and gw.targets == [] and not gw.before(4, "done", {}).block
    e = _edit(gw, grepo, 5, "pkg/a.py", "class Server:\n    pass\n\n\n", "")
    assert "this edit removes `pkg.a.Server`" in e and gw.targets[0]["family"] == "delete"
    e = _edit(gw, grepo, 6, "pkg/a.py", "def make(a, b):", "def make(a, *, b):")
    assert {t["family"] for t in gw.targets} == {"delete", "signature"}


def test_u_move_needs_the_new_definition(grepo):
    gw = UGateway(str(grepo), _refs_in(grepo))
    _edit(gw, grepo, 1, "pkg/c.py", "", "def make(a, b):\n    return None\n")
    e = _edit(gw, grepo, 2, "pkg/a.py", "\n\ndef make(a, b):\n    return Server()\n", "")
    assert "this edit moves `pkg.a.make`" in e and gw.targets[0]["family"] == "move"
    assert ("pkg/b.py", 1) in gw.pending()


# ------------------------------------------------------------------------------------------------ the gate
def test_gate_names_no_target_and_no_hidden_test(tmp_path, monkeypatch):
    G = B.gate_class()
    task = {"family": "delete", "must_be_absent": "pkg/a.py::secret_target", "visible_start_pass": {},
            "fail_to_pass": {"tests/test_secret_target.py": ["test_secret_target"]}}
    g = G(task, str(tmp_path), None, "HEAD")
    monkeypatch.setattr(g, "changed_files", lambda: [])
    ok, msg = g.check()
    assert not ok and "secret_target" not in msg and "no file has been changed" in msg
    monkeypatch.setattr(g, "changed_files", lambda: ["pkg/a.py"])
    monkeypatch.setattr(g, "_build", lambda: None)
    monkeypatch.setattr(g, "regressions", lambda sp: ["1 tests that passed at the start now fail: tests/t.py::test_x"])
    ok, msg = g.check()
    assert not ok and "test_x" in msg and "secret_target" not in msg
    monkeypatch.setattr(g, "regressions", lambda sp: [])
    assert g.check() == (True, "done")


# ------------------------------------------------------------------------------------------------ the tasks
def test_phase_b_tasks_hide_fail_to_pass_and_keep_the_blind_prompt():
    T = B.phase_b_tasks()
    assert len(T) == 152 and sum(t["a1_scored"] for t in T) == 142
    fz = {p["id"]: p["prompt"] for p in json.load(open(B.FROZEN))["prompts"]}
    assert all(t["prompt"] == fz[t["id"]] for t in T)
    bug = [t for t in T if t["family"] == "bugfix"]
    assert len(bug) == 125 and all(t["start_patch"] is None and t["hidden_patch"] for t in bug)
    S = B.smoke_tasks(T)
    fams = [t["noanchor"]["family"] for t in S]
    assert len(S) == 16 and fams.count("bugfix") == 8 and all(fams.count(f) == 2 for f in B.REFACTOR_FAMILIES)
    assert len({t["repo"] for t in S if t["noanchor"]["family"] == "bugfix"}) == 8
    assert [t["id"] for t in S] == [t["id"] for t in B.smoke_tasks(T)]   # fixed


# ------------------------------------------------------------------------------------------------ end to end
class FakeEnv:
    timeout_feedback = False

    def __init__(self, *a):
        pass

    def setup(self):
        pass

    def run_test(self, f):
        return {"tests": {}, "text": "", "tail": ""}


class Script:
    """A scripted model: one JSON tool call per turn."""
    tools = None

    def __init__(self, calls):
        self.calls, self.seen = list(calls), []

    def __call__(self, messages, seed, temperature=None, exclude_tools=None):
        self.seen.append(messages)
        tool, args = self.calls.pop(0) if self.calls else ("done", {"summary": "x"})
        return {"text": json.dumps({"tool": tool, "args": args}), "thinking": None, "prompt_tokens": 100,
                "answer_tokens": 10, "done_reason": "stop", "seconds": 0.0}


COMMON = [("semantic_search", {"query": "daylight saving clock"}), ("lexical_search", {"query": "shift hours"}),
          ("outline", {"path": "pkg/clock.py"}), ("go_to_definition", {"symbol": "pkg.clock.advance"}),
          ("hover", {"symbol": "pkg.clock.Clock"}), ("workspace_symbol", {"query": "advance"}),
          ("get_errors", {"path": "pkg/clock.py"})]


@pytest.mark.parametrize("arm", AR.ARMS)
def test_both_arms_end_to_end(repo, tmp_path, arm):  # noqa: F811
    clones, idx, rev = repo
    refs_call = ("find_references", {"symbol": "pkg.clock.advance"}) if arm == AR.ARM_IDE else \
        ("prism_find_references", {"symbol": "pkg.clock.advance"})
    edits = [("edit_file", {"path": "pkg/clock.py", "old": "def advance(clock, hours):",
                            "new": "def advance_by(clock, hours):"}),
             ("done", {"summary": "renamed"}),
             ("edit_file", {"path": "pkg/report.py", "old": "from pkg.clock import advance\n",
                            "new": "from pkg.clock import advance_by\n"}),
             ("edit_file", {"path": "pkg/report.py", "old": "return advance(clock, 1)",
                            "new": "return advance_by(clock, 1)"}),
             ("done", {"summary": "renamed"})]
    model = Script(COMMON + [refs_call] + edits)
    task = {"id": "t1", "repo": "tiny", "parent": rev, "family": "rename_hidden", "prompt": "the reading is off",
            "visible_tests": [], "explicit_tools": False}
    out = tmp_path / "out"
    out.mkdir()
    (tmp_path / "cache").mkdir()
    res = B.run(task, arm, 1, str(clones / "tiny"), str(out), str(tmp_path / "cache"), model, 30, index_dir=str(idx),
                encoder=Fake(), score_run=False, feedback=True, guards=True, harness_version=3,
                env_factory=FakeEnv)
    log = [json.loads(x) for x in open(out / "t1__{}__1.jsonl".format(arm))]
    outs = {r["tool"]: r.get("output_head", "") for r in log if r.get("tool")}
    assert outs["semantic_search"].startswith("semantic_search: ") and "#1 " in outs["semantic_search"]
    assert outs["lexical_search"].startswith("lexical_search: ") and outs["outline"].startswith("pkg/clock.py (")
    assert not any(v.startswith("error: unknown tool") for v in outs.values())
    system = model.seen[0][0]["content"]
    assert ("prism_find_references" in system) == (arm == AR.ARM_U) and ("- find_references" in system) == (
        arm == AR.ARM_IDE)
    assert res["arm_tools"] == sorted(AR.arm_docs(arm))
    dones = [r for r in log if r.get("tool") == "done"]
    if arm == AR.ARM_U:                                             # the first done is blocked: report.py still uses it
        g = res["gateway"]
        assert [t["family"] for t in g["targets"]] == ["rename"] and g["targets"][0]["target"] == "pkg.clock.advance"
        assert "PRISM now tracks every use" in " ".join(r.get("output_head", "") for r in log)
        assert len(dones) == 2 and res["end"] == "done"
    else:
        assert "gateway" not in res and res["end"] == "done" and len(dones) == 1
