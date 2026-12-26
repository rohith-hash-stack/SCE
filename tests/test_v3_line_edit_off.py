"""V3 revision 3: R5's `edit_lines` off in V3's base, and `--line-edit` for V2/V3 (`V3_LOOP_BREAKER_SPEC.md` §2a).

No model is called: scripted model doubles only."""
import json
from dataclasses import replace

import pytest

from harness.experiments.r3 import loop as L
from harness.experiments.r3.harness_version import V1, V2, V3, VERSIONS, with_line_edit, with_loop_mask
from harness.experiments.r3.loop_breaker import EDIT_TOOLS, mask_for

R = '{"tool": "read_file", "args": {"path": "a.py"}}'
E = '{"tool": "edit_file", "args": {"path": "a.py", "old": "a", "new": "b"}}'
EL = '{"tool": "edit_lines", "args": {"path": "a.py", "start": 1, "end": 1, "expected": "a", "new": "b"}}'
G = '{"tool": "grep", "args": {"pattern": "x"}}'
D = '{"tool": "done", "args": {"summary": "ok"}}'
TASK = {"id": "t", "prompt": "p"}
V3M = with_loop_mask(V3, True)


class Shared:
    done_summary = None

    def __init__(self):
        self.calls = []

    def call(self, tool, **args):
        self.calls.append((tool, args))
        if tool == "done":
            return "done"
        if tool in EDIT_TOOLS:
            return f"error: the text to replace was not found in {args['path']}"
        return f"{tool} {json.dumps(args, sort_keys=True)}"


class Model:
    def __init__(self, main, extra=(), tools=None):
        self.main, self.extra, self.calls = list(main), list(extra), []
        if tools is not None:
            self.tools = tools

    def __call__(self, msgs, seed, **kw):
        self.calls.append({"msgs": msgs, "seed": seed, **kw})
        text = (self.extra if "temperature" in kw else self.main).pop(0)
        return {"text": text, "thinking": None, "prompt_tokens": 100, "answer_tokens": 5, "done_reason": "stop",
                "seconds": 0.1}


def run(tmp_path, model, harness, version="BASELINE_LSP"):
    shared = Shared()
    r = L.AgentRun(TASK, version, 42, model, shared, feedback=True, guards=True, compact=True, harness=harness)
    r.run(str(tmp_path))
    log = [json.loads(ln) for ln in open(tmp_path / f"t__{version}__42.jsonl")]
    return r, log, json.load(open(tmp_path / f"t__{version}__42.json")), shared


def test_config():
    assert VERSIONS[2] is V2 and V2.line_edit                 # V2's frozen defaults are unchanged
    assert not V3.line_edit and V3.edit_feedback               # R5's edit feedback stays; only edit_lines goes
    assert with_line_edit(V2, None) is V2 and with_line_edit(V3, False) is V3
    assert with_line_edit(V2, False) == replace(V2, line_edit=False) and with_line_edit(V3, True).line_edit
    with pytest.raises(ValueError):
        with_line_edit(V1, False)                              # version 1 is the frozen breadth harness


def test_tool_lists_without_edit_lines():
    for arm in ("BASELINE_LSP", "PRISM_GW_C"):
        names = {t["function"]["name"] for t in L.native_tools(arm, True, V3.line_edit)}
        assert "edit_file" in names and "edit_lines" not in names
        assert "edit_lines" in {t["function"]["name"] for t in L.native_tools(arm, True, V2.line_edit)}
        assert "edit_lines" not in L.system_prompt(arm, guards=True, line_edit=V3.line_edit)


def test_v3_run_has_no_edit_lines(tmp_path):
    r, log, s, shared = run(tmp_path, Model([EL, E, D]), V3)
    assert "edit_lines" not in r.allowed and "edit_lines" not in r.recovery.edit_tools
    assert log[0]["output_head"].startswith("error: unknown tool 'edit_lines'") and shared.calls[0][0] == "edit_file"
    assert s["harness_config"]["line_edit"] is False


def test_step2_skips_masking_the_only_edit_tool(tmp_path):
    assert mask_for("edit_file", {"read_file", "grep", "edit_file", "done"}) == (frozenset(), "last_edit_path")
    tools = [{"type": "function", "function": {"name": n, "description": "", "parameters": {}}}
             for n in ("read_file", "grep", "edit_file", "run_tests", "done")]
    m = Model([E, E, E, E, D], extra=[E, E, E], tools=tools)
    _, log, s, _ = run(tmp_path, m, V3M)
    v3 = log[3]["v3"]
    assert v3["mask_skipped"] == "last_edit_path" and v3["outcome"] == "fallback" and len(v3["samples"]) == 3
    assert not any("exclude_tools" in c for c in m.calls)     # no masked sample was drawn
    # a stuck read is still masked (read/grep loops are Step 2's target)
    m = Model([R, R, R, R, D], extra=[R, R, R, G], tools=tools)
    _, log, _, _ = run(tmp_path / "r", m, V3M)
    assert log[3]["v3"]["outcome"] == "step2" and log[3]["v3"]["samples"][-1]["masked"] == ["read_file"]


def test_v2_with_line_edit_off_records_its_config(tmp_path):
    r, log, s, _ = run(tmp_path, Model([EL, D]), with_line_edit(V2, False))
    assert s["harness_version"] == 2 and s["harness_config"]["line_edit"] is False and r.breaker is None
    _, _, s2, _ = run(tmp_path / "v2", Model([R, D]), V2)
    assert "harness_config" not in s2                         # the registered V2's summary is unchanged


def test_runner_line_edit_flag():
    from harness.experiments.r3 import runner
    with pytest.raises(SystemExit):
        runner.main(["--task", "x", "--version", "BASELINE_LSP", "--seed", "1", "--clone", ".", "--out", ".",
                     "--cache", ".", "--harness-version", "1", "--line-edit", "off"])
