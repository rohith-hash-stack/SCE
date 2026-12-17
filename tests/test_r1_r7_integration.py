"""The R1-R7 roadmap's integrated lifecycle (`docs/R1_R7_IMPLEMENTATION.md`, "Integrated lifecycle"), on a real PRISM
index, the real shared tools, the gateway and the done gate, with harness version 2 and a scripted agent:
PRISM discovers -> the agent decides and edits through the harness -> the harness validates and keeps recovery state
-> PRISM re-indexes -> the next iteration. PRISM never edits a file; BASELINE_LSP never sees PRISM's information."""
import json
import os
import subprocess

import pytest

from harness.experiments.r3 import loop as L
from harness.experiments.r3.harness_version import V2

FILES = {
    "pkg/__init__.py": "",
    "pkg/a.py": "class Server:\n    def ping(self):\n        return 1\n\n\ndef make():\n    return Server()\n",
    "pkg/b.py": "from pkg.a import Server\n\n\ndef run(x):\n    s = Server()\n    return s\n",
}
PROMPT = ("Rename the class `Server` in `pkg/a.py` (it is defined at line 1) to `ServerImpl`. Update every use. "
          "When your changes are complete, call done.")


class _Env:
    def run_test(self, rel, ids=None):
        return {"file": rel, "rc": 0, "parsed": True, "passed": 1, "failed": 0, "skipped": 0,
                "tests": {f"{rel}::test_x": "passed"}, "tail": ""}


class _Scripted:
    def __init__(self, replies):
        self.replies = [json.dumps(r) for r in replies]
        self.prompts = []

    def __call__(self, msgs, seed):
        self.prompts.append(msgs)
        return {"text": self.replies.pop(0), "thinking": None, "prompt_tokens": 10, "answer_tokens": 2,
                "done_reason": None, "seconds": 0.0}


@pytest.fixture()
def repo(tmp_path):
    work = str(tmp_path / "work")
    for p, text in FILES.items():
        os.makedirs(os.path.dirname(os.path.join(work, p)), exist_ok=True)
        open(os.path.join(work, p), "w").write(text)
    (tmp_path / "work" / "tests").mkdir()
    (tmp_path / "work" / "tests" / "test_b.py").write_text("def test_x():\n    pass\n")
    for cmd in (["init", "-q"], ["add", "-A"], ["-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x"]):
        subprocess.run(["git", *cmd], cwd=work, check=True)
    return tmp_path, work


def _stack(tmp_path, work, gateway: bool):
    from harness.experiments.r3.runner import snapshot_tree
    from harness.experiments.r3.shared_tools import SharedTools
    from harness.experiments.r3.tools import ToolLayer
    from harness.experiments.r3.working_index import WorkingIndex
    from harness.experiments.r4.done_gate import DoneGate
    start = snapshot_tree(work)
    wi = WorkingIndex(work, str(tmp_path / "shadow"))
    shared = SharedTools(work, _Env(), ["tests/test_b.py"], explicit=True, feedback=True, guards=True, edit_fix=True,
                         edit_feedback=V2.edit_feedback, line_edit=V2.line_edit)
    layer = ToolLayer(wi, shared=shared)
    layer.no_git_history = V2.no_git_history
    gw = None
    if gateway:
        from prism.gateway import Gateway
        gw = Gateway(work, PROMPT, layer.reference_places, stall_on_refusal=False, uncertainty=True)
    gate = DoneGate({"id": "t", "family": "B", "visible_start_pass": {}}, work, _Env(), start, binding=True)
    return wi, shared, layer, gw, gate


def _files(work):
    return {p: open(os.path.join(work, p)).read() for p in FILES}


def test_prism_gateway_lifecycle(repo):
    tmp_path, work = repo
    wi, shared, layer, gw, gate = _stack(tmp_path, work, gateway=True)
    read_b = {"tool": "read_file", "args": {"path": "pkg/b.py"}}
    model = _Scripted([
        {"tool": "prism_find_references", "args": {"symbol": "pkg.a.Server"}},                       # 1 discover
        {"tool": "edit_lines", "args": {"path": "pkg/a.py", "start": 1, "end": 1, "expected": "class Server:",
                                        "new": "class ServerImpl:"}},                                  # 2 agent edit
        {"tool": "edit_file", "args": {"path": "pkg/a.py", "old": "return Server()", "new": "return ServerImpl()"}},
        {"tool": "edit_file", "args": {"path": "pkg/b.py", "old": "from pkg.a import Sever",
                                       "new": "from pkg.a import ServerImpl"}},                        # 4 a typo
        {"tool": "edit_file", "args": {"path": "pkg/b.py", "old": "from pkg.a import Server",
                                       "new": "from pkg.a import ServerImpl"}},
        read_b, read_b, read_b,                                                                       # 6-8 a loop
        {"tool": "edit_lines", "args": {"path": "pkg/b.py", "start": 5, "end": 5, "expected": "    s = Server()",
                                        "new": "    s = ServerImpl()"}},
        {"tool": "prism_find_references", "args": {"symbol": "pkg.a.ServerImpl"}},                   # 10 re-indexed
        {"tool": "run_tests", "args": {}},
        {"tool": "done", "args": {"summary": "renamed"}},
    ])
    before = _files(work)
    try:
        s = L.AgentRun({"id": "t", "prompt": PROMPT}, "PRISM_GW_C", 42, model, shared, layer, None, 30, gate=gate,
                       compact=True, feedback=True, guards=True, gateway=gw, harness=V2).run(str(tmp_path / "out"))
    finally:
        layer.close()
        wi.close()
    log = [json.loads(x) for x in open(tmp_path / "out" / "t__PRISM_GW_C__42.jsonl")]
    by = {x["turn"]: x for x in log}
    assert "pkg/b.py" in by[1]["output_head"]                                       # PRISM found the uses
    assert by[2]["output_head"].startswith("edited pkg/a.py at line 1")            # the agent's own edit applied
    assert any(iv["type"] == "worklist" and iv.get("possible_open") == 0 for iv in by[2]["gateway"])
    assert "[differs]" in by[4]["output_head"]                                      # an actionable edit failure
    assert by[8]["loop_refused"] and by[8]["reshow"]                                # refused, answer kept
    assert "ServerImpl" in by[10]["output_head"] and "pkg/b.py" in by[10]["output_head"]   # the new state's index
    assert by[11]["output_head"].startswith("tests/test_b.py: 1 passed")
    assert s["end"] == "done" and s["harness_version"] == 2 and s["gateway"]["pending_at_end"] == 0
    after = _files(work)
    assert after["pkg/b.py"] == FILES["pkg/b.py"].replace("Server", "ServerImpl")
    # every change came from one of the agent's own edit calls: replaying them on the start reproduces the files
    edits = [x for x in log if x.get("tool") in ("edit_file", "edit_lines") and x["output_head"].startswith("edited")]
    assert len(edits) == 4 and before != after
    worklist = next(iv for x in log for iv in x.get("gateway", []) if iv["type"] == "worklist")
    assert worklist["pending_at"] < 4


def test_baseline_lsp_gets_the_same_harness_and_no_prism_information(repo):
    tmp_path, work = repo
    wi, shared, layer, _gw, gate = _stack(tmp_path, work, gateway=False)
    read_b = {"tool": "read_file", "args": {"path": "pkg/b.py"}}
    model = _Scripted([read_b, read_b, read_b,
                       {"tool": "edit_lines", "args": {"path": "pkg/b.py", "start": 5, "end": 5,
                                                       "expected": "    s = Server()", "new": "    s = Server()"}},
                       {"tool": "run_shell", "args": {"command": "git log --oneline"}},
                       {"tool": "done", "args": {"summary": "x"}}])
    try:
        s = L.AgentRun({"id": "t", "prompt": PROMPT}, "BASELINE_LSP", 42, model, shared, layer, None, 30, gate=gate,
                       compact=True, feedback=True, guards=True, harness=V2).run(str(tmp_path / "out"))
    finally:
        layer.close()
        wi.close()
    log = [json.loads(x) for x in open(tmp_path / "out" / "t__BASELINE_LSP__42.jsonl")]
    assert log[2]["loop_refused"] and log[2]["reshow"]                              # the same R1 behaviour
    assert log[3]["output_head"].startswith("edited pkg/b.py at line 5")            # the same edit tool
    assert "repository history is not available" in log[4]["output_head"]
    text = json.dumps(log) + json.dumps(model.prompts)
    assert "PRISM" not in text and "possible reference" not in text and "prism_" not in text
    assert "gateway" not in s and s["harness_version"] == 2


def test_gateway_and_prism_tools_only_in_their_arms():
    assert "BASELINE_LSP" not in L.GW_ARMS and "PRISM_LSP" not in L.GW_ARMS
    assert not any(t.startswith("prism_") for t in L.index_doc("BASELINE_LSP"))
    assert any(t.startswith("prism_") for t in L.index_doc("PRISM_LSP"))
    assert set(L.shared_doc("BASELINE_LSP", True, True)) == set(L.shared_doc("PRISM_GW_C", True, True))


def test_no_prism_code_path_writes_source_files():
    """PRISM (graph and gateway) never edits application source. The gateway writes no file at all; the graph's only
    write is PRISM's own state under `.prism/` (`graph/guard.py`'s symbol fingerprints), never a source file."""
    import re
    write = re.compile(r"open\([^)]*['\"][wa]b?['\"]|write_text\(|\.write\(")
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    found = []
    for root in ("src/prism/gateway", "src/prism/graph"):
        for dirpath, _d, files in os.walk(os.path.join(here, root)):
            for f in files:
                if f.endswith(".py"):
                    src = open(os.path.join(dirpath, f)).read()
                    found += [(os.path.relpath(os.path.join(dirpath, f), here), m.group(0)) for m in write.finditer(src)]
    assert found == [("src/prism/graph/guard.py", "write_text(")]
    from prism.graph.guard import fingerprints_path
    assert fingerprints_path("/r").as_posix() == "/r/.prism/symbol_fingerprints.json"
