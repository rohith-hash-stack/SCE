"""R3's run driver and scorer: one task, one version, one seed.

    python -m harness.experiments.r3.runner TASK.json VERSION SEED --clone CLONE --out DIR --cache DIR \
        --base-url URL [--turn-cap N]

**A task** (one JSON object):
- `id`, `family` (`B` or `N`), `repo`, `parent` (the start revision);
- `start_patch`: what is applied to `parent` to make the start state (Family B: the developer's change to the anchor;
  the qwen notice check: none);
- `prompt`;
- `visible_tests`: the test files `run_tests` runs by default;
- `hidden_patch`: the developer's test changes, applied only for scoring, never present during the run;
- `fail_to_pass` and `pass_to_pass`: `{file: [test ids]}`;
- `gold_files` and `gold_functions` (`file::qualified name`), for diff quality.
- An optional `after_index_patch` is applied after the index is built at the start. The qwen notice check uses it to
  leave a file broken, as an earlier agent edit would.

**Run:** the start state in a fresh worktree, the revision's environment (`make_env`), the WorkingIndex and
ToolLayer, the shared tools, then the loop (`AgentRun`).

**Score** (pre-registration, "Answer key and scoring"):
- **resolved:** the hidden patch applied on top of the final tree; every fail-to-pass and pass-to-pass test passes.
- **secondary:** F1 of the changed files and of the changed functions against the developer's commit, and the
  process measures from the run's summary.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

TOKENIZER = os.environ.get("R3_TOKENIZER", "/home/user/models/qwen2-tokenizer/tokenizer.json")


def _git(*args, cwd=None, input_text=None, check=True):
    return subprocess.run(["git", *args], cwd=cwd, input=input_text, capture_output=True, text=True, check=check)


# The gate's worktree (`tempfile.mkdtemp(prefix="r3gate_<family>_")` + "/w"). A test parametrized with an absolute
# path records it in its id, which then names a directory that exists only during the gate (R3a: r3a-B-71).
GATE_WORK = re.compile(r"/(?:[^/\[\]\s]+/)*?r3gate_\w+/w(?=/)")


def id_status(tests: dict, test_id: str, work: str) -> str:
    """The outcome of `test_id` in this run's results, with the gate's worktree path in the id read as `work`."""
    if test_id in tests:
        return tests[test_id]
    here = os.path.abspath(work)
    return tests.get(GATE_WORK.sub(lambda _m: here, test_id), "missing")


def apply_patch(work: str, patch: str | None) -> None:
    if patch:
        _git("apply", "--whitespace=nowarn", "-", cwd=work, input_text=patch)


def f1(got: set, gold: set) -> float | None:
    if not gold and not got:
        return None
    tp = len(got & gold)
    p = tp / len(got) if got else 0.0
    r = tp / len(gold) if gold else 0.0
    return round(2 * p * r / (p + r), 4) if p + r else 0.0


def changed_functions(work: str, base_rev: str, files: list[str]) -> set[str]:
    """`file::qualified name` of every function whose code differs between `base_rev` and the working tree."""
    from harness.experiments.change_history.mine import _normalized, _lang, functions
    out = set()
    for f in files:
        old = _git("show", f"{base_rev}:{f}", cwd=work, check=False)
        old_b = old.stdout.encode() if old.returncode == 0 else b""
        path = os.path.join(work, f)
        new_b = open(path, "rb").read() if os.path.exists(path) else b""
        fo, fn = functions(f, old_b) if old_b else {}, functions(f, new_b) if new_b else {}
        lang = _lang(f)
        for q in set(fo) | set(fn):
            a, b = fo.get(q, {}).get("code", ""), fn.get(q, {}).get("code", "")
            if _normalized(a, lang) != _normalized(b, lang):
                out.add(f"{f}::{q}")
    return out


def snapshot_tree(work: str) -> str:
    """A git tree of the working tree as it is now (tracked and untracked, ignored files and `.r3-*` left out), made
    with a temporary index, so nothing in the worktree changes."""
    fd, idx = tempfile.mkstemp(prefix="r3idx_")
    os.close(fd)
    os.remove(idx)
    env = dict(os.environ, GIT_INDEX_FILE=idx)
    try:
        subprocess.run(["git", "read-tree", "HEAD"], cwd=work, env=env, check=True, capture_output=True)
        subprocess.run(["git", "add", "-A", "--", ".", ":(glob,exclude)**/.r3-*"], cwd=work, env=env, check=True,
                       capture_output=True)
        return subprocess.run(["git", "write-tree"], cwd=work, env=env, check=True, capture_output=True,
                              text=True).stdout.strip()
    finally:
        if os.path.exists(idx):
            os.remove(idx)


def score(task: dict, work: str, env, start_tree: str | None = None) -> dict:
    """Score the final tree in `work` (it is modified: the hidden patch is applied).

    `start_tree` is the start state (`snapshot_tree` after the start patch). The agent's files and functions are what
    differs from it; the gold ones (`gold_files`, `gold_functions`) are what the developer changed beyond the start
    state. Without `start_tree`, the parent is the base and the start patch's own files and functions are left out.
    """
    if start_tree:
        final = snapshot_tree(work)
        agent_files = {f for f in _git("diff", "--name-only", "--no-renames", start_tree, final, cwd=work).stdout
                       .split("\n") if f}
        res = {"agent_files": sorted(agent_files)}
        base, drop_fns = start_tree, set()
    else:
        changed = [ln for ln in _git("diff", "--name-only", "HEAD", cwd=work).stdout.split() if ln]
        untracked = _git("ls-files", "--others", "--exclude-standard", cwd=work).stdout.split()
        agent_files = {f for f in changed + untracked if not f.startswith(".r3-")} - set(task.get("start_files", []))
        res = {"agent_files": sorted(agent_files)}
        base, drop_fns = task["parent"], set(task.get("start_functions", []))
    res["file_f1"] = f1(set(res["agent_files"]), set(task.get("gold_files", [])))
    try:
        fns = changed_functions(work, base, sorted(agent_files))
        res["agent_functions"] = sorted(fns - drop_fns)
        res["function_f1"] = f1(fns - drop_fns, set(task.get("gold_functions", [])))
    except Exception as exc:  # diff quality is secondary: recorded, never fatal
        res["function_f1"], res["function_error"] = None, f"{type(exc).__name__}: {exc}"
    if task.get("restore_scored_tests") and start_tree:
        # amendment R4-SANITY-2: the scored test files are the task's own. The files the hidden patch touches, and a
        # feature task's test files, are put back to the start state first, so the model's edits to them neither
        # block the hidden patch (the first sanity run's delete scorer bug) nor change what is scored.
        touched = re.findall(r"^diff --git a/(\S+) b/", task.get("hidden_patch") or "", re.M)
        _restore(work, start_tree, sorted(set(touched) | set(task.get("test_files") if task.get("family") in ("feature", "bugfix") else [])))
        res["scored_tests_restored"] = True
    try:
        apply_patch(work, task.get("hidden_patch"))
        res["hidden_patch_applied"] = True
    except subprocess.CalledProcessError as exc:
        res.update(hidden_patch_applied=False, resolved=False, reason=f"hidden tests do not apply: {exc.stderr[-300:]}")
        return res
    outcomes = {}
    ensure = getattr(env, "ensure_current_build", None)
    if ensure is not None:
        try:
            ensure()          # tests that use built output score the final tree, not the start state's build
        except Exception as exc:
            res.update(resolved=False, reason=f"the final tree does not build: {str(exc)[-300:]}")
            return res
    for group in ("fail_to_pass", "pass_to_pass"):
        for f, ids in (task.get(group) or {}).items():
            r = env.run_test(f)
            for t in ids:
                outcomes[f"{f}::{t}"] = (group, id_status(r.get("tests") or {}, t, work))
    res["tests"] = {k: v[1] for k, v in outcomes.items()}
    res["resolved"] = bool(outcomes) and all(s == "passed" for _g, s in outcomes.values())
    # R4's delete family (`r4/sanity_tasks.py`): the task is done only if the target is gone as well. R3's tasks never
    # carry this key, so their scoring is unchanged.
    absent = task.get("must_be_absent")
    if absent:
        f, q = absent.split("::", 1)
        path = os.path.join(work, f)
        from harness.experiments.change_history.mine import functions
        still = os.path.isfile(path) and q in functions(f, open(path, "rb").read())
        res["target_absent"] = not still
        res["resolved"] = res["resolved"] and not still
    # Phase E's derived tasks (`r4/derive_tasks.py`): the stated change must also be complete (`r4/derived_checks.py`,
    # against the gold tree's own counts). Other tasks never carry this key, so their scoring is unchanged.
    if task.get("derived"):
        from harness.experiments.r4.derived_checks import check
        chk = check(task["derived"], work)
        res["derived_check"] = {"ok": chk["ok"], "remaining": chk["remaining"], "problems": chk["problems"]}
        res["resolved"] = res["resolved"] and chk["ok"]
    # The next study's task version (`tasks_v4.json`, `r4/text_places.py`): code outside the Python files that names
    # the target (stubs, templates, code in strings) must change with it. Tasks without the key score as before.
    if task.get("text_places"):
        from harness.experiments.r4.text_places import check as text_check
        tchk = text_check(task, work)
        res["text_places_check"] = tchk
        res["resolved"] = res["resolved"] and tchk["ok"]
    res["fail_to_pass_passed"] = sum(1 for g, s in outcomes.values() if g == "fail_to_pass" and s == "passed")
    res["pass_to_pass_broken"] = sum(1 for g, s in outcomes.values() if g == "pass_to_pass" and s != "passed")
    return res


def outcome(result: dict) -> str:
    """The run's outcome, one of five (BUILD_PLAN section 4, criterion 6):
    - `resolved`: the agent called done, and the final tree passes every scored test;
    - `unresolved`: the agent called done, and the final tree does not pass (it tried and failed);
    - `stuck`: the turn cap was reached without done;
    - `budget`: the token budget ran out without done;
    - `error`: the model call failed (infrastructure).
    Only `resolved` counts as resolved: runs that stop at the cap or the budget count as unresolved
    (pre-registration, "Tests and decisions"), and they are reported apart."""
    stop = result.get("stop") or ("done" if result.get("end") == "done" else "stuck" if result.get("end") == "turn_cap"
                                  else "budget" if result.get("end") == "budget" else "error")
    if stop != "done":
        return stop          # stuck, budget, stuck_done (amendment R4-SANITY-2) or error
    return "resolved" if (result.get("score") or {}).get("resolved") else "unresolved"


def _gate(task: dict, work: str, env, start_tree: str):
    """Amendment R4-SANITY-2: the verification gate at done, for tasks that carry `done_gate` (R3a's do not)."""
    if not task.get("done_gate"):
        return None
    from harness.experiments.r4.done_gate import DoneGate
    return DoneGate(task, work, env, start_tree)


def _expected_tests(task: dict) -> dict[str, list[str]]:
    """The tests each visible file is known to run at the start: delete's `visible_start_pass`, or a feature task's
    listed tests (fail-to-pass and pass-to-pass). Empty for R3a's tasks."""
    if not task.get("explicit_tools"):
        return {}
    if task.get("visible_start_pass"):
        return task["visible_start_pass"]
    out: dict[str, list[str]] = {}
    for group in ("fail_to_pass", "pass_to_pass"):
        for f, ids in (task.get(group) or {}).items():
            out.setdefault(f, []).extend(ids)
    return out


def _restore(work: str, tree: str, files: list[str]) -> None:
    """These files as they are in `tree` (absent there: removed)."""
    present = set(_git("ls-tree", "-r", "--name-only", tree, "--", *files, cwd=work).stdout.split("\n")) if files else set()
    for f in files:
        if f in present:
            _git("checkout", tree, "--", f, cwd=work)
        elif os.path.exists(os.path.join(work, f)):
            os.remove(os.path.join(work, f))


#: POC 2 amendment 1: the only arms that construct PRISM's historical snapshot (and get `prism_find_references`'
#: fallback to it), on deletion tasks. Every POC 2 arm's end state is measured afterwards by a separate process
#: (`r4/history_eval.py`), the same way for all three; BASELINE_LSP's run never constructs or holds a snapshot.
HISTORY_ARMS = ("PRISM_LSP", "PRISM_GW", "PRISM_GW_C", "PRISM_GW_E", "PRISM_GW_M", "PRISM_GW_N", "PRISM_GW_P",
                "PRISM_GW_Q", "PRISM_GW_R", "PRISM_GW_S", "PRISM_GW_T")     # Phase 3b's variants are PRISM_GW here
HISTORY_MEASURED = ("BASELINE_LSP", "PRISM_LSP", "PRISM_GW", "PRISM_GW_C", "PRISM_GW_E", "PRISM_GW_M", "PRISM_GW_N",
                    "PRISM_GW_P", "PRISM_GW_Q", "PRISM_GW_R", "PRISM_GW_S", "PRISM_GW_T")


def history_record(snapshot) -> dict:
    """A PRISM arm's in-run snapshot record: its costs, its fingerprint check at the end, and the targets the agent got
    historical answers about. No end state: that is the separate evaluation's (`r4/history_eval.py`)."""
    out = {"given_to_agent": True, "snapshot": dict(snapshot.stats), "fingerprint_ok": True,
           "asked": sorted(snapshot.queried)}
    try:
        snapshot.verify()
    except Exception as exc:
        out["fingerprint_ok"] = False
        out["error"] = str(exc)
    out["snapshot"] = dict(snapshot.stats)
    return out


def menu_gateway(gateway) -> None:
    """The PRISM_GW_M arm's gateway: PRISM_GW_C's (the exact replacement after a refused edit) with the live worklist
    (docs/r4/TOOL_MENU_AUDIT.md). Every other arm's gateway is built as before."""
    gateway.exact_fix = True
    gateway.live_worklist = True


def loop_fix_gateway(gateway, layer) -> None:
    """The PRISM_GW_N arm (docs/r4/main_menu/LOOP_AUDIT.md): the menu arm's gateway and tools with F1-F4 on. The
    pre-edit snapshot is taken here, on the start state, before the agent's first call."""
    menu_gateway(gateway)
    gateway.loop_fixes = True
    gateway.capture_pre_snapshot()
    layer.fanout_compact = True
    layer.pre_gateway = gateway


def delete_packet_gateway(gateway, layer) -> None:
    """The PRISM_GW_P arm (docs/r4/delete_ablation/PLAN.md): PRISM_GW_N's gateway with the Delete packet D1-D3 on
    (docs/r4/confirm/DELETE_PACKET_OFFLINE_VERIFY.md), its facts taken from PRISM's index on the start state."""
    loop_fix_gateway(gateway, layer)
    gateway.delete_packet = True
    gateway.symbol_facts = layer.symbol_facts
    gateway.capture_delete_facts()


def timeout_warning_gateway(gateway, layer) -> None:
    """The PRISM_GW_Q arm (docs/r4/delete_ablation/REPORT.md): PRISM_GW_N's gateway with only D3, the test-timeout
    source-diff note; no Delete packet (D1/D2)."""
    loop_fix_gateway(gateway, layer)
    gateway.timeout_warning = True


def phase1_gateway(gateway, layer) -> None:
    """The PRISM_GW_R arm (docs/r4/phase1/PHASE1_VERIFY.md): PRISM_GW_Q's gateway with Phase 1 on: W1 (the change
    context resolves `path:line`), the post-edit static guardrail (Proposal 1) and the compact live worklist /
    reference pointers (Proposal 2). W2/W3 are the working index's and tool layer's (`run_task`)."""
    from prism.gateway.static_guard import StaticGuard
    timeout_warning_gateway(gateway, layer)
    layer.route_symbols = True
    layer.honest_impact = True                 # Option A: the impact line says what its walk covered
    layer.guard = StaticGuard(layer.wi.shadow, is_test=gateway.is_test)     # the index's paths
    gateway.static_guard = layer.static_check
    gateway.delta_status = True
    gateway.compact_references = True


def phase2_tools(layer) -> None:
    """Phase 2's tool-layer switches (docs/r4/phase2/PHASE2_VERIFY.md), also what the offline benchmark turns on."""
    layer.phase2 = True


def phase2_gateway(gateway, layer) -> None:
    """The PRISM_GW_S arm: PRISM_GW_R (`phase1_gateway`, applied first) with Phase 2: the change context's extra
    sections and `prism_find_references`' connected places (`ToolLayer.phase2`), and after a failing `run_tests`, the
    backward slice from its traceback (`Gateway.failure_slice`)."""
    phase2_tools(layer)
    gateway.failure_slice = layer.failure_slice


def arm_t_gateway(gateway, layer) -> None:
    """The PRISM_GW_T arm (docs/r4/phase3/ARM_T.md): PRISM_GW_R (`phase1_gateway`, applied first) with the retrieval
    packet after a failing `run_tests` (`ToolLayer.failure_packet`: BM25 with the traceback's identifiers and a capped
    backward slice). The packet in front of the task is the runner's (`run_task`). None of PRISM_GW_S's Phase 2 tool
    output: `ToolLayer.phase2` stays off, and the gateway's `failure_slice` is the packet, not S's slice list."""
    gateway.failure_slice = layer.failure_packet


def run_task(task: dict, version: str, seed: int, clone: str, out: str, cache: str, model, turn_cap: int,
             score_run: bool = True, plan: bool = False, ledger: bool = False, record_full: bool = False,
             hygiene: bool = False, compact: bool = False, feedback: bool = False, guards: bool = False,
             edit_fix: bool = False, gateway_families: bool = False, record_final: bool = False,
             harness_version: int = 1, loop_mask: bool = False, line_edit: bool | None = None) -> dict:
    from harness.experiments.r3.harness_version import config as harness_config, with_line_edit, with_loop_mask
    from harness.experiments.r3.loop import GW_ARMS, AgentRun
    hv = harness_config(harness_version)           # the R1-R7 roadmap: 1 = the breadth study's harness, unchanged
    hv = with_loop_mask(hv, loop_mask)             # version 3 only: Step 2 of the loop breaker
    hv = with_line_edit(hv, line_edit)             # versions 2 and 3: R5's edit_lines forced on/off (None: as the version)
    from harness.experiments.r3.shared_tools import SharedTools, make_env
    from harness.experiments.r3.tools import ToolLayer
    from harness.experiments.r3.working_index import WorkingIndex
    from tokenizers import Tokenizer
    run_id = f"{task['id']}__{version}__{seed}"
    final = os.path.join(out, run_id + ".score.json")
    if os.path.exists(final):
        return json.load(open(final))
    # the breadth study (r3/attempts.py): an earlier attempt's files are kept in OUT/attempts/; a run whose loop
    # finished is resumed from its final-state record, and refused without one: never scored on its start state
    from harness.experiments.r3.attempts import ResumeError, prepare
    try:
        start = prepare(out, run_id)
    except ResumeError as exc:
        with open(os.path.join(out, run_id + ".error.json"), "w") as fh:
            json.dump({"run": run_id, "task": task["id"], "version": version, "seed": seed, "stage": "resume",
                       "error": str(exc)[:2000]}, fh, indent=1)
        raise
    scratch = tempfile.mkdtemp(prefix="r3run_", dir=os.path.join(cache, "runs") if os.path.isdir(os.path.join(cache, "runs")) else None)
    work, shadow = os.path.join(scratch, "work"), os.path.join(scratch, "shadow")
    _git("-C", clone, "worktree", "add", "-q", "--detach", work, task["parent"])
    wi = layer = None
    stage = "start state"
    try:
        apply_patch(work, task.get("start_patch"))
        stage = "environment"
        env = make_env(clone, task["parent"], work, cache)
        env.setup()
        if hv.timeout_feedback:                           # R4 (version 2, every arm): name and locate a test that hangs
            env.timeout_feedback = True
        stage = "index"
        phase1 = version in ("PRISM_GW_R", "PRISM_GW_S", "PRISM_GW_T")  # W2/W3: lazy tags, incremental re-index
        wi = WorkingIndex(work, shadow, incremental=phase1, lazy_tags=phase1,
                          verify_parity=phase1 and os.environ.get("PRISM_VERIFY_PARITY") == "1")
        apply_patch(work, task.get("after_index_patch"))
        start_tree = snapshot_tree(work)      # the start state, after setup: what the agent changes is diffed from it
        if start["kind"] == "resume":                     # the loop finished in an earlier attempt (r3/attempts.py)
            stage = "resume"
            from harness.experiments.r4.final_state import restore
            restore(work, out, start["record"], start_tree)   # the recorded final state, checked, or an error
            result = {**json.load(open(os.path.join(out, run_id + ".json"))),
                      **(start["record"].get("post_loop") or {}),
                      "resumed": {"from": "final_state record", "kept": os.path.relpath(start["kept"], out)}}
        else:
            layer = ToolLayer(wi, TOKENIZER, lazy_install=phase1)
            layer.no_git_history = hv.no_git_history          # fairness (version 2): BASELINE_LSP's run_shell
            shared = SharedTools(work, env, task.get("visible_tests", []), TOKENIZER,
                                 explicit=bool(task.get("explicit_tools")),      # R4-SANITY-3
                                 expected=_expected_tests(task),                 # R4-SANITY-4 (bug 3)
                                 feedback=feedback,                              # Phase 2 C1-C2, every arm
                                 guards=guards,                                  # POC 2, every arm
                                 edit_fix=edit_fix,                              # the breadth study, every arm
                                 edit_feedback=hv.edit_feedback,                 # R5 (version 2), every arm
                                 line_edit=hv.line_edit)
            layer.shared = shared                             # Phase 2 D: prism_search / prism_read read the working files
            injected = None
            if version == "INJECTED":                         # the 3-arm re-baseline's Arm 3 (r4/inject.py)
                stage = "injection"
                from harness.experiments.r4.inject import injected_context
                block, injected = injected_context(task, layer)
                injected["tokens"] = len(Tokenizer.from_file(TOKENIZER).encode(block).ids) if TOKENIZER and \
                    os.path.exists(TOKENIZER) else len(block) // 4
            if version == "PRISM_GW_T":                       # arm T: the retrieval packet in front of the task
                stage = "retrieval"
                layer.task_query = task.get("prompt", "")
                block, injected = layer.task_packet()
            stage = "loop"
            gate = _gate(task, work, env, start_tree)
            if gate is not None and hv.binding_check:     # R3 (version 2, every arm): the neutral binding check at done
                gate.binding = True
            progress = None
            if ledger:                                        # R4-SANITY-4: the per-turn progress summary
                from harness.experiments.r4.progress_ledger import ProgressLedger
                progress = ProgressLedger(turn_cap, gate, task, shared)
            agent_task = {**task, "prompt": block + task["prompt"]} if injected is not None else task
            # POC 2 amendment 1: PRISM's historical snapshot of the start index, on deletion tasks, constructed only in the
            # PRISM arms (`prism_find_references`' fallback). BASELINE_LSP never constructs or holds one; the gateway never
            # reads it.
            snapshot = None
            if task.get("family") == "delete" and version in HISTORY_ARMS:
                stage = "snapshot"
                from prism.history import HistoricalGraph
                snapshot = HistoricalGraph(wi.builder, wi.shadow)
                layer.history = snapshot
            gateway = None
            if version in GW_ARMS:                            # POC 2: PRISM's gateway, built on the start state
                stage = "gateway"
                from prism.gateway import Gateway
                if version == "PRISM_GW":                     # arm A: exactly POC 2's call
                    gateway = Gateway(work, task["prompt"], layer.reference_places)
                else:                                         # Phase 3b: one switch on (arm C or arm E), never both
                    gateway = Gateway(work, task["prompt"], layer.reference_places,
                                      exact_fix=version == "PRISM_GW_C", keep_indent=version == "PRISM_GW_E")
                if gateway_families:                          # the breadth study: delete, signature, move places too
                    gateway.enable_families(task["prompt"])
                if hv.version >= 2:                           # R1/R2 (PRISM gateway arms only): see Gateway.__init__
                    gateway.stall_on_refusal, gateway.uncertainty = False, True
                if version == "PRISM_GW_M":                   # the tool-menu arm (`menu_gateway`)
                    menu_gateway(gateway)
                if version == "PRISM_GW_N":                   # the menu arm with the loop fixes (`loop_fix_gateway`)
                    loop_fix_gateway(gateway, layer)
                if version == "PRISM_GW_P":                   # PRISM_GW_N with the Delete packet (`delete_packet_gateway`)
                    delete_packet_gateway(gateway, layer)
                if version == "PRISM_GW_Q":                   # PRISM_GW_N with the timeout note only (`timeout_warning_gateway`)
                    timeout_warning_gateway(gateway, layer)
                if version in ("PRISM_GW_R", "PRISM_GW_S", "PRISM_GW_T"):   # PRISM_GW_Q with Phase 1
                    phase1_gateway(gateway, layer)
                if version == "PRISM_GW_S":                   # PRISM_GW_R with Phase 2 (`phase2_gateway`)
                    phase2_gateway(gateway, layer)
                if version == "PRISM_GW_T":                   # PRISM_GW_R with the retrieval packet (`arm_t_gateway`)
                    arm_t_gateway(gateway, layer)
                stage = "loop"
            layer.keep_indent = version == "PRISM_GW_E"       # Phase 3b arm E: PRISM's printed lines keep their indentation
            layer.menu = version == "PRISM_GW_M"              # the tool-menu arm: the 3 tools' outputs
            layer.menu = layer.menu or version in ("PRISM_GW_N", "PRISM_GW_P", "PRISM_GW_Q", "PRISM_GW_R",
                                                   "PRISM_GW_S", "PRISM_GW_T")   # the same menu
            summary = AgentRun(agent_task, version, seed, model, shared, layer, TOKENIZER, turn_cap, plan=plan,
                               gate=gate, ledger=progress, record_full=record_full, hygiene=hygiene,
                               compact=compact, feedback=feedback, guards=guards, gateway=gateway,
                               harness=hv).run(out)
            result = {**summary, **({"injected": injected} if injected is not None else {})}
            if version == "PRISM_GW_T":                       # arm T: every packet shown (task and failures)
                result["retrieval_packets"] = list(layer.packet_log)
            if edit_fix:                                      # the breadth study: how often the edit-fix rule applied
                result["edit_fixes"] = shared.edit_fixes
            if snapshot is not None:
                result["history"] = history_record(snapshot)
                layer.history = snapshot = None               # released: the agent's run is over
            if record_final:                                  # the breadth study: the final state, recording only
                # after the loop, before the review and scoring change the worktree; written to OUT/final_state/, never
                # into the score file (r4/final_state.py). With it: the environment (<run>.env.json), and the fields the
                # runner adds to the loop's summary, for a resume. Never fatal: a failure is written to
                # final_state/<run>.error.json, and the run is scored as always
                from harness.experiments.r4.final_state import record_or_note
                record_or_note(work, out, run_id, task, version, seed, start_tree, env=env,
                               post_loop={k: result[k] for k in ("injected", "edit_fixes", "history") if k in result})
        final_tree = None
        if task.get("family") == "delete" and version in HISTORY_MEASURED:
            final_tree = snapshot_tree(work)              # the agent's tree as the run ended, before review and scoring
        if score_run:
            stage = "review"
            # the code-review score (`r4/code_review.py`, descriptive): before `score`, which applies the hidden tests
            try:
                from harness.experiments.r4.code_review import review
                result["review"] = review(task, work, start_tree)
            except Exception as exc:   # secondary: recorded, never fatal
                result["review"] = {"error": f"{type(exc).__name__}: {exc}"[:500]}
            stage = "scoring"
            result["score"] = score(task, work, env, start_tree)
        result["outcome"] = outcome(result)
        if final_tree is not None:                        # POC 2 amendment 1: the end state, in its own process
            stage = "history_eval"
            from harness.experiments.r4.history_eval import run as history_eval
            result["history_eval"] = history_eval(task, clone, start_tree, final_tree)
        with open(final, "w") as fh:
            json.dump(result, fh, indent=1)
        err = os.path.join(out, run_id + ".error.json")
        if os.path.exists(err):
            os.remove(err)
        return result
    except Exception as exc:   # a harness or infrastructure death: recorded, never silently missing
        import traceback
        with open(os.path.join(out, run_id + ".error.json"), "w") as fh:
            json.dump({"run": run_id, "task": task["id"], "version": version, "seed": seed, "stage": stage,
                       "error": f"{type(exc).__name__}: {exc}"[:2000], "traceback": traceback.format_exc()[-4000:]},
                      fh, indent=1)
        raise
    finally:
        if layer is not None:
            layer.close()
        if wi is not None:
            wi.close()
        _git("-C", clone, "worktree", "remove", "--force", work, check=False)
        _git("-C", clone, "worktree", "prune", check=False)
        shutil.rmtree(scratch, ignore_errors=True)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    p.add_argument("task")
    p.add_argument("version", choices=("PRISM", "BASELINE", "INJECTED", "PRISM_ONLY", "BASELINE_LSP", "PRISM_LSP",
                                       "PRISM_GW", "PRISM_GW_C", "PRISM_GW_E", "PRISM_GW_M", "PRISM_GW_N",
                                       "PRISM_GW_P", "PRISM_GW_Q", "PRISM_GW_R", "PRISM_GW_S", "PRISM_GW_T"))
    p.add_argument("seed", type=int)
    p.add_argument("--clone", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--cache", required=True)
    p.add_argument("--base-url", default="http://127.0.0.1:11434")
    p.add_argument("--turn-cap", type=int, default=30)
    # the planning investigation (r4/PLANNING_INVESTIGATION.md); the defaults are R3a's
    p.add_argument("--model", default=None)
    p.add_argument("--plan", action="store_true", help="every reply states a one-sentence plan")
    p.add_argument("--think", choices=("on", "off"), default=None, help="Ollama's thinking mode (reasoning models)")
    p.add_argument("--answer-tokens", type=int, default=None, help="the answer limit, thinking included")
    p.add_argument("--no-json-format", action="store_true", help="do not constrain the answer to JSON")
    p.add_argument("--ledger", action="store_true", help="R4-SANITY-4: the per-turn progress summary")
    # Phase 0a: an OpenAI-compatible provider (gpt-oss-120b on Groq); the default stays R3a's Ollama
    p.add_argument("--provider", choices=("ollama", "openai"), default="ollama")
    p.add_argument("--api-key-env", default=None, help="the environment variable holding the API key (openai)")
    p.add_argument("--reasoning-effort", choices=("low", "medium", "high"), default=None)
    p.add_argument("--timeout", type=int, default=None, help="seconds per model call")
    p.add_argument("--native-tools", action="store_true",
                   help="the tools as native function schemas (openai; and ollama, Phase 1: JSON mode off)")
    # Phase 1 (r4/PHASE1_PLAN.md): items 2 and 3, both arms
    p.add_argument("--raw-tools", action="store_true",
                   help="ollama: native tool calling with the prompt rendered and the reply parsed by the harness "
                        "(r3/mistral_raw.py; devstral-small-2's template)")
    p.add_argument("--phase1", action="store_true",
                   help="ollama: stream and cut degenerate replies; hygiene (cut invalid replies in the history, count "
                        "replies without token counts); history compaction")
    p.add_argument("--feedback", action="store_true",
                   help="Phase 2 C1-C3 (r3/feedback.py), every arm: edit_file warns when an edit leaves a file that does "
                        "not parse; run_tests shows the first real error; a note on repeated identical calls")
    p.add_argument("--guards", action="store_true",
                   help="POC 2 (AMENDMENTS.md), every arm; implies --feedback: the third identical call with the identical "
                        "answer is not answered again; compaction keeps reference lists whole; edit_file takes "
                        "`occurrence`")
    p.add_argument("--edit-fix", action="store_true",
                   help="the breadth study, every arm: a one-line edit_file whose `old` matches one file line apart from "
                        "its leading whitespace is applied with the file's own indentation (shared_tools.whitespace_fix)")
    p.add_argument("--gateway-families", action="store_true",
                   help="the breadth study, the gateway arms: PRISM's gateway tracks delete, signature and move tasks' "
                        "places too (prism.gateway, families=True)")
    p.add_argument("--record-final", action="store_true",
                   help="the breadth study, every arm: save the run's start and final patches and tree hashes to "
                        "OUT/final_state/ after the loop (r4/final_state.py; recording only)")
    p.add_argument("--harness-version", type=int, choices=(1, 2, 3), default=1,
                   help="the R1-R7 roadmap (r3/harness_version.py): 1 = the breadth study's harness (default, unchanged); "
                        "2 = refusal consistency and the recovery note (R1), timeout feedback (R4), the binding check "
                        "at done (R3), edit feedback and edit_lines (R5), no git history in run_shell, in every arm; "
                        "the gateway arms also get R2's uncertainty report; 3 = version 2 plus the shared loop breaker "
                        "(r3/loop_breaker.py: a 4th identical call is re-sampled, not executed; needs --guards)")
    p.add_argument("--loop-mask", choices=("on", "off"), default="off",
                   help="harness version 3 only: Step 2 of the loop breaker (the stuck call's tool class hidden for one "
                        "sample); needs a tool schema (--raw-tools or --native-tools)")
    p.add_argument("--line-edit", choices=("on", "off"), default=None,
                   help="harness versions 2 and 3: R5's edit_lines tool on or off (default: the version's own setting: "
                        "on in 2, off in 3). Stage B of the V3 pilot runs every arm with it off")
    a = p.parse_args(argv)
    if a.loop_mask == "on" and a.harness_version != 3:
        p.error("--loop-mask on needs --harness-version 3")
    if a.line_edit is not None and a.harness_version < 2:
        p.error("--line-edit needs --harness-version 2 or 3")
    line_edit_override = None if a.line_edit is None else a.line_edit == "on"
    if a.guards:
        a.feedback = True
    from harness.experiments.r3.harness_version import config as harness_config, with_line_edit
    from harness.experiments.r3.loop import ANSWER_TOKENS, MODEL, OllamaChat, OpenAIChat
    from harness.experiments.r3.loop import native_tools as _native_tools
    line_edit = with_line_edit(harness_config(a.harness_version), line_edit_override).line_edit   # R5: tool list too
    native_tools = lambda version, guards: _native_tools(version, guards, line_edit)   # noqa: E731
    task = json.load(open(a.task))
    if a.provider == "openai":
        if not (a.model and a.api_key_env):
            p.error("--provider openai needs --model and --api-key-env")
        chat = OpenAIChat(a.base_url, a.model, a.api_key_env, timeout=a.timeout or 300,
                          answer_tokens=a.answer_tokens or ANSWER_TOKENS, reasoning_effort=a.reasoning_effort,
                          json_format=not a.no_json_format,
                          tools=native_tools(a.version, a.guards) if a.native_tools else None)
        if a.native_tools and a.plan:
            p.error("--native-tools cannot carry the plan field (it lives in the JSON text reply)")
    elif a.raw_tools:
        from harness.experiments.r3.mistral_raw import OllamaRawChat
        chat = OllamaRawChat(a.base_url, a.model or MODEL, native_tools(a.version, a.guards),
                             answer_tokens=a.answer_tokens or ANSWER_TOKENS, **({"timeout": a.timeout} if a.timeout else {}))
    else:
        chat = OllamaChat(a.base_url, a.model or MODEL, think=None if a.think is None else a.think == "on",
                          answer_tokens=a.answer_tokens or ANSWER_TOKENS, json_format=not a.no_json_format,
                          stream_cut=a.phase1, tools=native_tools(a.version, a.guards) if a.native_tools else None,
                          **({"timeout": a.timeout} if a.timeout else {}))
    res = run_task(task, a.version, a.seed, os.path.abspath(a.clone), a.out, a.cache, chat, a.turn_cap, plan=a.plan,
                   ledger=a.ledger, hygiene=a.phase1, compact=a.phase1, feedback=a.feedback, guards=a.guards,
                   edit_fix=a.edit_fix, gateway_families=a.gateway_families, record_final=a.record_final,
                   harness_version=a.harness_version, loop_mask=a.loop_mask == "on", line_edit=line_edit_override)
    print(json.dumps({k: res.get(k) for k in ("run", "turns", "end", "used_tokens")}, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
