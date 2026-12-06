"""Harness version 3: the shared loop breaker (`r3/loop_breaker.py`, `docs/r4/V3_LOOP_BREAKER_SPEC.md` revision 1).

No model is called: scripted model doubles only. Versions 1 and 2 must be unchanged (`test_poc2_guards`,
`test_r1_recovery` and the V2 checks here)."""
import json
from dataclasses import replace

import pytest

from harness.experiments.r3 import loop as L
from harness.experiments.r3.harness_version import V1, V2, V3, config, with_loop_mask
from harness.experiments.r3.loop_breaker import (EDIT_TOOLS, LoopBreaker, attempt_seed, canonical_key, mask_for,
                                                 prune_refusals, turns_lost_to_loops)

R = '{"tool": "read_file", "args": {"path": "a.py"}}'
PR = '{"tool": "prism_read", "args": {"path": "a.py", "start": 1}}'
G = '{"tool": "grep", "args": {"pattern": "x"}}'
G2 = '{"tool": "grep", "args": {"pattern": "y"}}'
E = '{"tool": "edit_file", "args": {"path": "a.py", "old": "a", "new": "b"}}'
EL = '{"tool": "edit_lines", "args": {"path": "a.py", "start": 1, "end": 1, "expected": "a", "new": "b"}}'
D = '{"tool": "done", "args": {"summary": "ok"}}'
V3M = with_loop_mask(V3, True)
TASK = {"id": "t", "prompt": "p"}


class Shared:
    """Tool double: identical answers for identical calls; `edit_file` with old "a" succeeds once per `grant`."""
    done_summary = None

    def __init__(self, edits_ok=0):
        self.calls, self.edits_ok = [], edits_ok

    def call(self, tool, **args):
        self.calls.append((tool, args))
        if tool == "done":
            return "done"
        if tool in EDIT_TOOLS:
            if self.edits_ok:
                self.edits_ok -= 1
                return f"edited {args['path']} at line 1: replaced 1 lines with 1"
            return f"error: the text to replace was not found in {args['path']}"
        return f"{tool} {json.dumps(args, sort_keys=True)}"


class Model:
    """Scripted model: `main` answers ordinary turns (no keyword arguments); `extra` answers V3's samples, which
    always carry a temperature. Records every call."""

    def __init__(self, main, extra=(), tools=None):
        self.main, self.extra, self.calls = list(main), list(extra), []
        if tools is not None:
            self.tools = tools

    def __call__(self, msgs, seed, **kw):
        self.calls.append({"msgs": msgs, "seed": seed, **kw})
        text = (self.extra if "temperature" in kw else self.main).pop(0)
        return {"text": text, "thinking": None, "prompt_tokens": 100, "answer_tokens": 5, "done_reason": "stop",
                "seconds": 0.1}


def run(tmp_path, model, harness=V3, version="BASELINE_LSP", shared=None, **kw):
    shared = shared or Shared()
    L.AgentRun(TASK, version, 42, model, shared, feedback=True, guards=True, compact=True, harness=harness,
               **kw).run(str(tmp_path))
    log = [json.loads(ln) for ln in open(tmp_path / f"t__{version}__42.jsonl")]
    summary = json.load(open(tmp_path / f"t__{version}__42.json"))
    return log, summary, shared


def tools_of(*names):
    return [{"type": "function", "function": {"name": n, "description": "", "parameters": {}}} for n in names]


# ---------------------------------------------------------------------------------------------- config
def test_versions_and_records():
    assert config(3) is V3 and V3.loop_resample and not V3.loop_mask and V3.version == 3
    assert V3.loop_threshold == 3 and V3.resample_temperatures == (0.7, 0.85, 1.0) and V3.resample_run_cap == 30
    assert V3.mask_temperature == 0.7 and V3.mask_samples == 1 and V3.mask_run_cap == 10
    # V3 = V2 plus the loop breaker: every V2 switch kept
    assert all(getattr(V3, k) == getattr(V2, k) for k in ("refusal_consistency", "recovery_note", "timeout_feedback",
                                                          "binding_check", "edit_feedback", "no_git_history"))
    assert V2.line_edit and not V3.line_edit              # revision 3: V3's base drops R5's edit_lines
    # versions 1 and 2 record exactly the fields they recorded before version 3 existed
    before = {"version", "refusal_consistency", "recovery_note", "timeout_feedback", "binding_check", "edit_feedback",
              "line_edit", "no_git_history", "no_progress_calls", "recovery_refusals", "recovery_window"}
    assert set(V1.record()) == before and set(V2.record()) == before
    assert V3.record()["resample_temperatures"] == [0.7, 0.85, 1.0] and V3M.record()["loop_mask"] is True


def test_config_validation():
    with pytest.raises(ValueError):
        replace(V2, loop_mask=True)                       # Step 2 needs Step 1
    with pytest.raises(ValueError):
        replace(V3, loop_threshold=1)
    with pytest.raises(ValueError):
        with_loop_mask(V2, True)
    assert with_loop_mask(V2, False) is V2
    with pytest.raises(ValueError):                       # V3 builds on V2's guards
        L.AgentRun(TASK, "BASELINE_LSP", 42, Model([]), Shared(), feedback=True, guards=False, harness=V3)
    with pytest.raises(ValueError):                       # Step 2 needs a tool schema
        L.AgentRun(TASK, "BASELINE_LSP", 42, Model([]), Shared(), feedback=True, guards=True, harness=V3M)


def test_runner_flags():
    from harness.experiments.r3 import runner
    with pytest.raises(SystemExit):
        runner.main(["--task", "x", "--version", "BASELINE_LSP", "--seed", "1", "--clone", ".", "--out", ".",
                     "--cache", ".", "--harness-version", "2", "--loop-mask", "on"])


# ---------------------------------------------------------------------------------------------- units
def test_canonical_key_merges_the_read_tools():
    a = canonical_key("read_file", {"path": "a.py"})
    assert a == canonical_key("prism_read", {"path": "a.py", "start": 1}) == canonical_key("read_file", {"path": "a.py", "start": None})
    assert a != canonical_key("read_file", {"path": "a.py", "start": 2})
    assert canonical_key("grep", {"pattern": "x", "confirm": True}) == canonical_key("grep", {"pattern": "x"})
    assert canonical_key("grep", {"pattern": "x"}) == "grep|" + json.dumps({"pattern": "x"})


def test_attempt_seeds_are_deterministic_and_distinct():
    s = {attempt_seed(42, 7, a) for a in (1, 2, 3)} | {attempt_seed(42, 7, 1, "mask")}
    assert len(s) == 4 and all(0 <= x < 2 ** 31 for x in s)
    assert attempt_seed(42, 7, 1) == attempt_seed(42, 7, 1) != attempt_seed(42, 8, 1) != attempt_seed(43, 7, 1)


def test_mask_scope_and_guards():
    baseline = {"read_file", "grep", "list_dir", "edit_file", "edit_lines", "run_tests", "done"}
    prism = baseline | {"prism_read", "prism_read_code", "prism_find_references"}
    # revision 1: the read class is masked even when that leaves no read tool for the one sample
    assert mask_for("read_file", baseline) == (frozenset({"read_file"}), None)
    assert mask_for("prism_read", prism) == (frozenset({"read_file", "prism_read"}), None)
    assert mask_for("read_file", prism) == (frozenset({"read_file", "prism_read"}), None)
    assert mask_for("grep", prism) == (frozenset({"grep"}), None)
    assert mask_for("edit_file", baseline) == (frozenset({"edit_file"}), None)
    assert mask_for("edit_lines", baseline) == (frozenset({"edit_lines"}), None)
    # never zero edit tools, never zero tools
    assert mask_for("edit_file", baseline - {"edit_lines"}) == (frozenset(), "last_edit_path")
    assert mask_for("read_file", {"read_file", "done"}) == (frozenset(), "no_tools_left")
    assert mask_for("done", baseline)[1] == mask_for("run_tests", baseline)[1] == "not_maskable"


def test_trigger_counts_per_state():
    br = LoopBreaker(V3, 42)
    for _ in range(3):
        assert not br.stuck("read_file", {"path": "a.py"})
        br.executed("read_file", {"path": "a.py"})
    assert br.stuck("read_file", {"path": "a.py"}) and br.stuck("prism_read", {"path": "a.py"})   # same lines
    assert not br.stuck("read_file", {"path": "b.py"})
    br.edited("b.py", b"x", b"x")                         # a no-op edit changes nothing
    assert br.stuck("read_file", {"path": "a.py"})
    for _ in range(3):
        br.executed("grep", {"pattern": "x"})
    assert br.stuck("grep", {"pattern": "x"})
    br.edited("b.py", b"x", b"y")                         # another file: the read stays stuck, the grep is fresh
    assert br.stuck("read_file", {"path": "a.py"}) and not br.stuck("grep", {"pattern": "x"})
    br.edited("a.py", b"x", b"y")
    assert not br.stuck("read_file", {"path": "a.py"})
    for t in ("done", "run_tests"):
        for _ in range(5):
            br.executed(t, {})
        assert not br.stuck(t, {})


def test_prune_refusals_keeps_the_pinned_first_refusal():
    def pair(turn, **flags):
        return [{"role": "assistant", "content": f"call {turn}"},
                {"role": "user", "content": f"out {turn}", "tool_output": True, "turn": turn, "v3_state": "k", **flags}]
    h = pair(1) + pair(2) + pair(3, refused=True, reshow=True) + pair(4, refused=True)
    assert prune_refusals(h, "k") == 4 and [m["turn"] for m in h if m.get("tool_output")] == [1, 2, 3]
    assert prune_refusals(h, "k") is None                 # the reshow (pinned) refusal is never removed
    assert prune_refusals(h + pair(5, refused=True), "other") is None


def test_turns_lost_to_loops():
    rec = lambda **k: k
    log = [rec(tool="read_file"), rec(loop_refused=True), rec(loop_refused=True), rec(tool="grep"),
           rec(loop_refused=True), rec(tool="edit_file", output_head="error: x"), rec(loop_refused=True),
           rec(tool="edit_file", output_head="edited a")]
    assert turns_lost_to_loops(log) == 3                  # a 2-streak does not count; the 3-streak does


# ---------------------------------------------------------------------------------------------- V2 untouched
def test_v2_never_uses_the_new_model_arguments(tmp_path):
    m = Model([R] * 6 + [D])
    log, summary, _ = run(tmp_path, m, harness=V2)
    assert all(set(c) == {"msgs", "seed"} for c in m.calls) and all(c["seed"] == 42 for c in m.calls)
    assert sum(1 for x in log if x.get("loop_refused")) == 4 and not any("v3" in x for x in log)
    assert not any(k.startswith("v3_") or k in ("harness_config", "turns_lost_to_loops") for k in summary)


# ---------------------------------------------------------------------------------------------- Step 1
def test_step1_recovers_without_executing_or_showing_the_stuck_call(tmp_path):
    m = Model([R, R, R, R, D], extra=[R, G])              # 4th read intercepted; sample 1 = same, sample 2 = grep
    log, s, shared = run(tmp_path, m)
    assert [x["tool"] for x in log] == ["read_file", "read_file", "read_file", "grep", "done"]
    assert log[2]["loop_refused"] and log[2]["reshow"]    # V2's first refusal, unchanged
    v3 = log[3]["v3"]
    assert v3["outcome"] == "step1" and v3["original_reply"] == R and v3["trigger"]["prior_count"] == 3
    assert [(x["temperature"], x["rejected"]) for x in v3["samples"]] == [(0.7, "same call"), (0.85, None)]
    assert [x["seed"] for x in v3["samples"]] == [attempt_seed(42, 4, 1), attempt_seed(42, 4, 2)]
    # the stuck call was never executed, and no turn was used for the samples
    assert [c[0] for c in shared.calls] == ["read_file"] * 3 + ["grep", "done"] and s["turns"] == 5
    # the samples saw the stuck prompt unchanged; the next prompt holds no discarded sample
    assert m.calls[4]["msgs"] == m.calls[3]["msgs"] == m.calls[5]["msgs"]
    nxt = m.calls[6]["msgs"]
    assert sum(1 for x in nxt if x["role"] == "assistant" and "read_file" in x["content"]) == 3
    assert s["v3_triggers"] == 1 and s["v3_step1_recoveries"] == 1 and s["v3_retries_spent"] == 2
    assert s["v3_extra_prompt_tokens"] == 200 and s["v3_extra_answer_tokens"] == 10
    assert log[3]["used_tokens"] == 4 * 105 + 210          # the samples' tokens count toward the budget
    assert s["harness_version"] == 3 and s["harness_config"]["loop_resample"] is True


def test_equivalent_reread_with_the_other_tool_is_the_same_call(tmp_path):
    m = Model([R, R, R, R, D], extra=[PR, PR, G])
    log, _, _ = run(tmp_path, m, version="PRISM_GW_C")
    assert [x["rejected"] for x in log[3]["v3"]["samples"]] == ["same call", "same call", None]


def test_another_stuck_call_and_parse_errors_are_rejected(tmp_path):
    m = Model([G, G, G, R, R, R, R, D], extra=[G, "not a call", G2])
    log, _, _ = run(tmp_path, m)
    assert [x["rejected"] for x in log[6]["v3"]["samples"]] == ["another stuck call", "parse error", None]
    assert log[6]["tool"] == "grep" and log[6]["args"] == {"pattern": "y"}


def test_fallback_is_v2_refusal_with_pruning(tmp_path):
    m = Model([R] * 7 + [D], extra=[R] * 12)
    log, s, _ = run(tmp_path, m)
    assert [x["v3"]["outcome"] for x in log if "v3" in x] == ["fallback"] * 4
    assert all(x["loop_refused"] and x["v3"]["fallback_refused_by_v2"] for x in log[3:7])
    assert [x.get("v3_pruned_pair_of_turn") for x in log[3:7]] == [None, 4, 5, 6]
    # the last prompt holds the two answers, the pinned first refusal and only the newest refusal
    last = m.calls[-1]["msgs"]
    assert sum(1 for x in last if "not answered again" in x["content"]) == 2
    assert s["v3_fallbacks"] == 4 and s["v3_pruned_pairs"] == 3 and s["v3_fallback_refused_by_v2"] == 4
    assert s["refused_turns"] == 5 and s["turns_lost_to_loops"] == 5


def test_an_edit_to_the_file_resets_the_count(tmp_path):
    m = Model([R, R, R, E, R, D])
    log, s, _ = run(tmp_path, m, shared=Shared(edits_ok=1))
    assert not any("v3" in x for x in log) and s["v3_triggers"] == 0


def test_a_repeated_failing_edit_is_caught(tmp_path):
    m = Model([E, E, E, E, D], extra=[E, EL])
    log, _, shared = run(tmp_path, m, harness=replace(V3, line_edit=True))     # edit_lines available here
    assert log[3]["v3"]["outcome"] == "step1" and log[3]["tool"] == "edit_lines"
    assert [c[0] for c in shared.calls].count("edit_file") == 3


def test_run_cap_ends_step1_then_behaves_as_v2(tmp_path):
    m = Model([R] * 6 + [D], extra=[R, R])
    log, s, _ = run(tmp_path, m, harness=replace(V3, resample_run_cap=2))
    outcomes = [x["v3"]["outcome"] for x in log if "v3" in x]
    assert outcomes == ["fallback", "cap", "cap"] and len(log[3]["v3"]["samples"]) == 2
    assert s["v3_retries_spent"] == 2 and s["v3_cap_fallbacks"] == 2


# ---------------------------------------------------------------------------------------------- Step 2
BASELINE_TOOLS = tools_of("read_file", "grep", "edit_file", "edit_lines", "run_tests", "done")


def test_step2_masks_for_one_sample_then_restores(tmp_path):
    m = Model([R, R, R, R, R, D], extra=[R, R, R, G, R, R, R, R], tools=BASELINE_TOOLS)
    log, s, _ = run(tmp_path, m, harness=V3M)
    v3 = log[3]["v3"]
    assert v3["outcome"] == "step2" and log[3]["tool"] == "grep"
    assert v3["samples"][-1]["masked"] == ["read_file"] and v3["samples"][-1]["temperature"] == 0.7
    assert v3["samples"][-1]["seed"] == attempt_seed(42, 4, 1, "mask")
    masked_calls = [c for c in m.calls if "exclude_tools" in c]
    assert [set(c["exclude_tools"]) for c in masked_calls] == [{"read_file"}, {"read_file"}]
    # the mask lasts one sample: ordinary turns and Step 1 samples never carry it
    assert all("exclude_tools" not in c for c in m.calls if c.get("temperature") in (None, 0.85, 1.0))
    assert s["v3_step2_recoveries"] == 1 and s["v3_mask_samples"] == 2


def test_step2_masks_both_read_tools_in_the_prism_arm(tmp_path):
    tools = BASELINE_TOOLS + tools_of("prism_read", "prism_read_code")
    m = Model([PR, PR, PR, PR, D], extra=[PR, R, PR, G], tools=tools)
    log, _, _ = run(tmp_path, m, harness=V3M, version="PRISM_GW_C", index_tools=Shared())
    v3 = log[3]["v3"]
    assert v3["outcome"] == "step2" and v3["samples"][-1]["masked"] == ["prism_read", "read_file"]
    assert set(m.calls[-2]["exclude_tools"]) == {"prism_read", "read_file"}


def test_mask_violation_goes_straight_to_the_v2_refusal(tmp_path):
    m = Model([R, R, R, R, D], extra=[R, R, R, R, G], tools=BASELINE_TOOLS)
    log, s, _ = run(tmp_path, m, harness=replace(V3M, mask_samples=2))
    v3 = log[3]["v3"]
    assert v3["outcome"] == "fallback" and v3["samples"][-1]["rejected"] == "mask violation"
    assert len([x for x in v3["samples"] if x["step"] == 2]) == 1          # no second masked sample
    assert log[3]["loop_refused"] and log[3]["tool"] == "read_file" and s["v3_mask_violations"] == 1
    assert m.extra == [G]                                                   # never drawn


def test_no_mask_that_would_remove_the_last_edit_tool(tmp_path):
    m = Model([E, E, E, E, D], extra=[E, E, E], tools=tools_of("read_file", "edit_file", "done"))
    log, s, _ = run(tmp_path, m, harness=replace(V3M, line_edit=False))
    assert log[3]["v3"]["mask_skipped"] == "last_edit_path" and log[3]["v3"]["outcome"] == "fallback"
    assert s["v3_mask_skipped"] == 1 and not any("exclude_tools" in c for c in m.calls)


def test_step2_off_in_plain_v3(tmp_path):
    m = Model([R, R, R, R, D], extra=[R, R, R], tools=BASELINE_TOOLS)
    log, _, _ = run(tmp_path, m)
    assert log[3]["v3"]["outcome"] == "fallback" and not any("exclude_tools" in c for c in m.calls)


# ---------------------------------------------------------------------------------------------- clients
def test_raw_client_hides_masked_tools_but_parses_all(monkeypatch):
    from harness.experiments.r3 import mistral_raw as M
    seen = {}

    class Resp:
        def __init__(self, body):
            self.body = body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps({"response": 'read_file{"path": "a.py"}', "prompt_eval_count": 1, "eval_count": 1}).encode()

    def fake_open(req, timeout=None):
        seen["body"] = json.loads(req.data)
        return Resp(req.data)
    monkeypatch.setattr(M.urllib.request, "urlopen", fake_open)
    tools = tools_of("read_file", "grep")
    c = M.OllamaRawChat("http://x", "m", tools)
    out = c([{"role": "system", "content": "s"}, {"role": "user", "content": "u"}], 1)
    assert "tools_offered" not in out["meta"]              # unmasked calls (and V1/V2): reply metadata unchanged
    base = seen["body"]
    assert base["options"]["temperature"] == L.TEMPERATURE and '"read_file"' in base["prompt"]
    out = c([{"role": "system", "content": "s"}, {"role": "user", "content": "u"}], 2, temperature=0.7,
            exclude_tools=frozenset({"read_file"}))
    assert seen["body"]["options"]["temperature"] == 0.7
    assert '"read_file"' not in seen["body"]["prompt"] and '"grep"' in seen["body"]["prompt"]
    assert L.parse_call(out["text"])[0] == "read_file"   # recognised, so the loop breaker can discard it
    assert out["meta"]["tools_offered"] == ["grep"]       # Stage A checks the dual read mask from this


def test_chat_clients_unchanged_without_the_new_arguments(monkeypatch):
    tools = tools_of("read_file", "grep")
    o = L.OpenAIChat("http://x", "m", "K", tools=tools)
    assert o.payload([], 1) == o.payload([], 1, None, None) and o.payload([], 1)["temperature"] == L.TEMPERATURE
    assert o.payload([], 1)["tools"] is tools
    p = o.payload([], 1, 0.85, frozenset({"grep"}))
    assert p["temperature"] == 0.85 and [t["function"]["name"] for t in p["tools"]] == ["read_file"]
    seen = {}

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps({"message": {"content": "x"}}).encode()

    monkeypatch.setattr(L.urllib.request, "urlopen", lambda req, timeout=None: seen.update(b=json.loads(req.data)) or Resp())
    c = L.OllamaChat("http://x", "m", tools=tools)
    c([{"role": "user", "content": "u"}], 1)
    assert seen["b"]["options"]["temperature"] == L.TEMPERATURE and seen["b"]["tools"] == tools
    c([{"role": "user", "content": "u"}], 1, temperature=1.0, exclude_tools=frozenset({"read_file"}))
    assert seen["b"]["options"]["temperature"] == 1.0 and [t["function"]["name"] for t in seen["b"]["tools"]] == ["grep"]


def test_v1_v2_logs_identical_to_pre_v3_commit():
    """Spec 9.3.1 at unit level: scripted V1 and V2 runs (both arms; loops, failed edits, refusals, parse errors)
    produce the same prompt hashes, outputs and summaries as at commit 7fb09952, before version 3 existed."""
    import os
    import sys
    here = os.path.join(os.path.dirname(__file__), "fixtures", "v3")
    sys.path.insert(0, here)
    try:
        import gen_v1v2_golden
    finally:
        sys.path.remove(here)
    golden = json.load(open(os.path.join(here, "v1v2_golden.json")))
    now = json.loads(json.dumps(gen_v1v2_golden.scenario_logs(), sort_keys=True))
    assert now == golden


def test_real_shared_tools_fingerprints_follow_file_bytes(tmp_path):
    """With the harness's real SharedTools: a no-op edit (old = new, loop type C) leaves a read stuck; a real edit to
    the file frees it."""
    from harness.experiments.r3.shared_tools import SharedTools
    from tests.test_r5_edit_reliability import _Env
    work = tmp_path / "w"
    work.mkdir()
    (work / "a.py").write_text("a = 1\nb = 2\n")
    tools = SharedTools(str(work), _Env(), [], guards=True, edit_fix=True, edit_feedback=True, line_edit=True)
    noop = '{"tool": "edit_file", "args": {"path": "a.py", "old": "a = 1", "new": "a = 1"}}'
    real = '{"tool": "edit_file", "args": {"path": "a.py", "old": "b = 2", "new": "b = 3"}}'
    rd = '{"tool": "read_file", "args": {"path": "a.py"}}'
    out = tmp_path / "o"
    m = Model([rd, rd, rd, noop, rd, real, rd, D], extra=[rd, rd, rd])
    L.AgentRun(TASK, "BASELINE_LSP", 42, m, tools, feedback=True, guards=True, compact=True,
               harness=V3).run(str(out))
    log = [json.loads(ln) for ln in open(out / "t__BASELINE_LSP__42.jsonl")]
    assert log[3]["tool"] == "edit_file" and "v3" not in log[3]
    assert log[4]["v3"]["outcome"] == "fallback"          # after the no-op edit the read is still the 4th one
    assert "v3" not in log[6] and log[6]["tool"] == "read_file"   # after the real edit it is fresh
    assert (work / "a.py").read_text() == "a = 1\nb = 3\n"
