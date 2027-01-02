"""Phase B of the no-anchor track (docs/r4/phase4/NO_ANCHOR_DESIGN.md §5, §16): the tasks, the neutral done gate and
the runner for the two arms (`arms.py`: BASE_IDE, PRISM_GW_U).

- `phase_b_tasks()`: the 152 frozen blind prompts' tasks. Each keeps its original task (start state, hidden tests,
  scoring) with the prompt replaced by the frozen blind prompt, and the test-visibility rules of §2.4:
  - a bug-fix task's fail-to-pass tests are withheld from the start state (its `start_patch` becomes part of the
    hidden patch, applied only at scoring), and the tests the harness expects to pass are the pass-to-pass tests that
    exist at the start (`prepare`);
  - a refactor task's generated tests are already hidden.
  `a1_scored` marks the 142 tasks Phase A1 scored (the other 10: a module- or new-function-level anchor).
- `NoAnchorGate`: the done gate of every arm and family. It reports only visible pass-to-pass regressions and build
  failures, by test and file; never a task, target or hidden-test name (§2.4 rule 4). The harness's neutral binding
  check (harness version 2) stays as in every arm.
- `run(...)`: r3's `run_task` for these two arms (the same stages, records, scoring and outputs), with the arm's tool
  layer and, in PRISM_GW_U, its gateway.
- `smoke_tasks()`: the pre-registered smoke test / pilot (16 tasks: 8 bug-fix and 2 of each refactor family).

    python -m harness.experiments.r4.noanchor.phase_b TASK_ID ARM SEED --clone C --out O --cache K --index-dir I \\
        --model-dir M --model devstral-small-2:24b-instruct-2512-q4_K_M --turn-cap 60 --raw-tools --phase1 \\
        --feedback --guards --edit-fix --record-final --harness-version 3      (R3_BUDGET_TOKENS=1000000)
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import shutil
import sys
import tempfile

from harness.experiments.r4.noanchor import arms as ARMS_MOD
from harness.experiments.r4.noanchor.arms import ARM_U, ARMS

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
FROZEN = os.path.join(ROOT, "harness/experiments/r4/noanchor/frozen_prompts_v1.json")
A1_RESULTS = os.path.join(ROOT, "reports/task_general/phase4/noanchor/phase_a1/results.jsonl")
REFACTOR_FAMILIES = ("rename_hidden", "delete", "signature", "move")
SMOKE_SEED = 907
SCOPE = os.path.join(ROOT, "reports/task_general/phase4/noanchor/a2_prep/scope.json")
#: the smoke test's stress repository (user, 2026-12-24: "include large repos ... stress-test jedi latency, Jina
#: re-embedding on big files, and 32,768 context headroom"): the largest by far, 19,849 functions per start state
SMOKE_LARGE_REPO = "pydantic-ai"


def _a1_scored() -> set[str]:
    if not os.path.exists(A1_RESULTS):
        return set()
    return {r["id"] for r in map(json.loads, open(A1_RESULTS)) if r.get("n_anchors")}


def phase_b_tasks() -> list[dict]:
    fz = json.load(open(FROZEN))
    by_id = {}
    for rel in fz["task_files"].values():
        for t in json.load(open(os.path.join(ROOT, rel)))["tasks"]:
            by_id[t["id"]] = t
    scored = _a1_scored()
    out = []
    for p in fz["prompts"]:
        t = json.loads(json.dumps(by_id[p["id"]]))
        t["original_prompt_sha"] = __import__("hashlib").sha256(t["prompt"].encode()).hexdigest()
        t["prompt"] = p["prompt"]
        t["noanchor"] = {"family": p["family"], "prompt_pass": int(p["prompt_pass"]),
                         "banned_hint_shown": str(p["banned_hint_shown"]) == "True", "hint_label": p.get("hint_label"),
                         "class_word_subset": str(p.get("class_word_subset")) == "True",
                         "a1_scored": p["id"] in scored}
        t["a1_scored"] = p["id"] in scored
        if t.get("family") == "bugfix" and t.get("start_patch"):
            # §2.4 rule 1: the fail-to-pass tests stay hidden until scoring
            t["hidden_patch"] = (t.get("hidden_patch") or "") + t["start_patch"]
            t["start_patch"] = None
            t["noanchor_bugfix"] = True
        out.append(t)
    return out


def _test_names(text: str) -> set[str]:
    """The test functions and test classes a test file defines."""
    return {a or b for a, b in re.findall(r"^\s*(?:async\s+)?def\s+(test\w*)|^\s*class\s+(Test\w*)", text, re.M)}


def prepare(task: dict, clone: str) -> dict:
    """A bug-fix task's visible expectations at its start state (the parent, fail-to-pass tests withheld): the
    pass-to-pass test ids whose test function exists in the parent's file. Other tasks are returned as they are."""
    if not task.get("noanchor_bugfix"):
        return task
    import subprocess
    t = dict(task)
    keep: dict[str, list[str]] = {}
    for f, ids in (task.get("pass_to_pass") or {}).items():
        r = subprocess.run(["git", "-C", clone, "show", f"{task['parent']}:{f}"], capture_output=True, text=True)
        if r.returncode != 0:
            continue
        names = _test_names(r.stdout)
        ok = [i for i in ids if any(part.split("[", 1)[0] in names for part in re.split(r"::|\.", i)[-2:])]
        if ok:
            keep[f] = ok
    t["visible_start_pass"] = keep
    t["visible_tests"] = sorted(f for f in task.get("visible_tests", []) if f in keep or f in
                                (task.get("pass_to_pass") or {}))
    return t


def _repo_functions() -> dict[str, int]:
    """Functions per start state (median) per repository (`a2_prep/scope.json`)."""
    if not os.path.exists(SCOPE):
        return {}
    return {r: v["functions_per_state_median"] for r, v in json.load(open(SCOPE))["per_repo"].items()}


def start_expected(task: dict, env, work: str) -> dict:
    """Phase B v2 (§16.13): the expected pass-to-pass tests intersected with the tests that ran and passed on this
    machine at the start state (each expected file run once). Never replaced wholesale: only tests of the prepared set
    are kept. Dropped tests are listed with their status (`missing`: absent at the start, e.g. a test or parameter case
    the withheld test edits add; `failed` etc.: present but not passing here)."""
    from harness.experiments.r3.runner import id_status
    before = task.get("visible_start_pass") or {}
    after, dropped, files = {}, [], []
    for f, ids in sorted(before.items()):
        r = env.run_test(f) if os.path.isfile(os.path.join(work, f)) else {"parsed": False}
        tests = r.get("tests") or {}
        st = {i: id_status(tests, i, work) for i in ids}
        keep = [i for i in ids if st[i] == "passed"]
        if keep:
            after[f] = keep
        dropped += [{"file": f, "id": i, "status": st[i]} for i in ids if st[i] != "passed"]
        files.append({"file": f, "parsed": bool(r.get("parsed")), "passed": r.get("passed"), "failed": r.get("failed")})
    return {"task": task["id"], "before": sum(map(len, before.values())), "after": sum(map(len, after.values())),
            "expected": after, "dropped": dropped, "files": files}


def apply_expected(task: dict, filt: dict) -> dict:
    """The task with `visible_start_pass` = the prepared set intersected with `filt["expected"]` (a subset, always)."""
    keep = {f: [i for i in ids if i in set((filt.get("expected") or {}).get(f, []))]
            for f, ids in (task.get("visible_start_pass") or {}).items()}
    return dict(task, visible_start_pass={f: ids for f, ids in keep.items() if ids})


def smoke_tasks(tasks: list[dict] | None = None) -> list[dict]:
    """The smoke test / pilot (§16.6, §16.8): 8 bug-fix tasks, one per repository, by a seeded draw, and 2 tasks of each
    refactor family, all A1-scored, so that every tool path and every gateway family is exercised.

    The stress rule (user, 2026-12-24): the largest repository (`SMOKE_LARGE_REPO`) must be among the 8 bug-fix
    repositories; if the draw missed it, its first task in the draw's order replaces the draw's pick from the smallest
    repository (functions per state). The refactor draw is unchanged by this."""
    tasks = phase_b_tasks() if tasks is None else tasks
    rnd = random.Random(SMOKE_SEED)
    pool = [t for t in tasks if t["a1_scored"]]
    pick = []
    bug = sorted((t for t in pool if t["noanchor"]["family"] == "bugfix"), key=lambda t: t["id"])
    rnd.shuffle(bug)
    seen = set()
    for t in bug:
        if t["repo"] not in seen and len(pick) < 8:
            pick.append(t)
            seen.add(t["repo"])
    for t in bug:
        if len(pick) < 8 and t not in pick:
            pick.append(t)
    large = next((t for t in bug if t["repo"] == SMOKE_LARGE_REPO), None)
    if large is not None and SMOKE_LARGE_REPO not in seen:
        size = _repo_functions()
        smallest = min(range(len(pick)), key=lambda i: (size.get(pick[i]["repo"], 0), pick[i]["id"]))
        pick[smallest] = large
    for fam in REFACTOR_FAMILIES:
        c = sorted((t for t in pool if t["noanchor"]["family"] == fam), key=lambda t: t["id"])
        rnd.shuffle(c)
        pick += c[:2]
    return pick


# ------------------------------------------------------------------------------------------------ the done gate
def gate_class():
    from harness.experiments.r4.done_gate import DoneGate

    class NoAnchorGate(DoneGate):
        """§2.4 rule 4: only visible-test results and build problems; no target, task or hidden-test name."""

        def target_status(self):
            return None

        def changed_files(self):
            from harness.experiments.r4.noanchor.arms import is_scratch
            return [f for f in super().changed_files() if not is_scratch(f)]

        def check(self) -> tuple[bool, str]:
            if not self.changed_files():
                return False, "Done rejected: no file has been changed yet. Continue."
            err = self._build()
            problems = [f"the project does not build: {err}"] if err else \
                self.regressions(self.task.get("visible_start_pass") or {})
            if not problems and self.binding:
                challenge = self._binding_challenge()
                if challenge:
                    return False, challenge
            if not problems:
                return True, "done"
            return False, "Done rejected:\n" + "\n".join(f"- {p}" for p in problems) + "\nContinue."
    return NoAnchorGate


# ------------------------------------------------------------------------------------------------ the dense index
def dense_for(work: str, index_dir: str | None, repo: str, rev: str, encoder=None):
    """The arm-independent Dense_src search for one start state, or None when the index or encoder is missing."""
    if not index_dir or encoder is None:
        return None
    import numpy as np
    chunks = os.path.join(index_dir, repo, f"chunks_{rev[:12]}.jsonl")
    vecs = os.path.join(index_dir, repo, "vectors.f16.npy")
    if not (os.path.exists(chunks) and os.path.exists(vecs)):
        return None
    rows = [json.loads(x) for x in open(chunks)]
    return ARMS_MOD.DenseSearch(work, rows, np.load(vecs, mmap_mode="r"), lambda q: encoder.encode([q])[0],
                                encoder.encode)


# ------------------------------------------------------------------------------------------------ smoke records
class HarnessLog:
    """Every harness text the agent is shown besides its tools' own answers, kept whole for the leak audit (check 4):
    the done gate's verdicts and, in PRISM_GW_U, the gateway's blocks, notes and live worklist (a worklist is kept
    when it changes). Wraps the gate's and gateway's methods on the instance; nothing they return changes."""

    def __init__(self):
        self.texts: list[dict] = []
        self.turn = 0
        self._last_status = None

    def add(self, source: str, text, turn=None):
        if isinstance(text, str) and text.strip():
            self.texts.append({"turn": self.turn if turn is None else turn, "source": source, "text": text})

    def wrap_gate(self, gate):
        check = gate.check

        def logged():
            ok, verdict = check()
            self.add("gate", verdict, self.turn)
            return ok, verdict
        gate.check = logged

    def wrap_gateway(self, gw):
        before, after, status, rejection = gw.before, gw.after, gw.status, gw.after_rejection

        def b(turn, tool, args):
            self.turn = turn
            d = before(turn, tool, args)
            if d.block:
                self.add("gateway_block", d.message, turn)
            return d

        def a(turn, tool, args, output, blocked=False):
            text = after(turn, tool, args, output, blocked)
            self.add("gateway_note", text, turn)
            return text

        def st():
            text = status()
            if text and text != self._last_status:
                self.add("gateway_status", text, self.turn + 1)
                self._last_status = text
            return text

        def rj(turn, verdict):
            text = rejection(turn, verdict)
            self.add("gateway_note", text, turn)
            return text
        gw.before, gw.after, gw.status, gw.after_rejection = b, a, st, rj


def final_def_changes(work: str, start_tree: str) -> list[dict]:
    """The definitions renamed, removed, moved or re-signed between the start and the final tree (`ugateway.classify`
    on every changed Python file; a move needs the new top-level definition in a file this run added or changed).
    Both arms; the smoke audit's check 5 compares PRISM_GW_U's commits with it, and the move audit reads it."""
    import subprocess
    from harness.experiments.r3.runner import snapshot_tree
    from harness.experiments.r4.noanchor.ugateway import classify
    from prism.gateway.gateway import _find_def, _tree
    final = snapshot_tree(work)
    r = subprocess.run(["git", "diff-tree", "-r", "--no-renames", "--name-status", start_tree, final], cwd=work,
                       capture_output=True, text=True, check=True)
    changed = [ln.split("\t", 1) for ln in r.stdout.splitlines() if "\t" in ln]
    from harness.experiments.r4.noanchor.arms import is_scratch
    py = [(st, f) for st, f in changed if f.endswith(".py") and not is_scratch(f)]

    def old(f):
        x = subprocess.run(["git", "show", f"{start_tree}:{f}"], cwd=work, capture_output=True, text=True,
                           errors="replace")
        return x.stdout if x.returncode == 0 else ""

    def new(f):
        p = os.path.join(work, f)
        return open(p, encoding="utf8", errors="replace").read() if os.path.isfile(p) else ""
    texts = {f: (old(f), new(f)) for _st, f in py}

    def created(this):
        def find(name):
            for f, (a, b) in sorted(texts.items()):
                if f != this and _find_def(_tree(b), name)[0] is not None and _find_def(_tree(a), name)[0] is None:
                    return f
            return None
        return find
    out = []
    for st, f in py:
        if st[0] in "MD":
            a, b = texts[f]
            out += [{**c, "file": f} for c in classify(a, b, created(f))]
    return out


def _strip_prompts(path: str) -> None:
    """A turn log recorded with full outputs keeps them, without the full prompt of every turn (size)."""
    if not os.path.exists(path):
        return
    rows = [json.loads(x) for x in open(path)]
    with open(path + ".tmp", "w") as fh:
        for r in rows:
            r.pop("prompt", None)
            fh.write(json.dumps(r) + "\n")
    os.replace(path + ".tmp", path)


# ------------------------------------------------------------------------------------------------ the runner
def start_text_reader(work: str, start_tree: str):
    """v2 fix 1 (§16.20): `rel -> the file's text in the start tree`, or None when `git show` fails (the file did not
    exist at the start, e.g. one the agent created). None never falls back to the gateway's `_orig` (`UGateway._in_start`),
    so a definition in a new file is never a start-tree definition."""
    import subprocess

    def start_text(rel: str) -> str | None:
        x = subprocess.run(["git", "-C", work, "show", f"{start_tree}:{rel}"], capture_output=True, text=True)
        return x.stdout if x.returncode == 0 else None
    return start_text


def _picker_config(layer, task: dict, work: str, start_tree) -> dict:
    """PRISM_GW_U's graph test picker (Track B, `test_picker.py`): the tool layer's live graph and test runner."""
    from prism.scanner.entrypoint_gate import is_test_file

    def run_file(rel):
        ensure = getattr(layer.shared.env, "ensure_current_build", None)
        if ensure is not None:
            ensure()
        return layer.shared.env.run_test(rel)
    return {"graph": layer._bld, "index_root": layer.wi.shadow, "is_test": lambda rel: is_test_file(rel, work),
            "start_text": start_text_reader(work, start_tree), "visible": list(task.get("visible_tests") or []),
            "run_file": run_file}


def run(task: dict, arm: str, seed: int, clone: str, out: str, cache: str, model, turn_cap: int, index_dir=None,
        encoder=None, score_run: bool = True, record_full: bool = False, hygiene: bool = False,
        compact: bool = False, feedback: bool = False, guards: bool = False, edit_fix: bool = False,
        record_final: bool = False, harness_version: int = 3, line_edit: bool | None = None,
        loop_mask: bool = False, env_factory=None, record_outputs: bool = False, v2: bool = False,
        expected_dir: str | None = None, finish_signal: str | None = None,
        graph_test_picker: str | None = None, edit_file_tolerant: bool = False) -> dict:
    """r3's `run_task` (`harness/experiments/r3/runner.py`) for BASE_IDE and PRISM_GW_U: the same stages, records and
    scoring; the arm decides only its reference tool(s) and PRISM_GW_U's gateway (the discovery tools are identical).
    `env_factory(clone, rev, work, cache)`: the test environment (default r3's `make_env`).
    `expected_dir` (v2, §16.13): `<task id>.json` written once per task before both arms (`env_check`'s pre-step,
    `start_expected`); without it, the filter is computed in this run and flagged `in_run`.
    `v2` (Phase B v2, §16.12; both arms): the window ceiling and the scratch-test line (`arms.install(v2=True)`), the
    cycle trigger on V3's loop breaker (`v2.CycleDetector`), scratch tests removed before review and scoring, and Move
    Option (a) at scoring (`v2.retarget_move`). The truncation guard is the model client's (`v2.guarded_chat_class`).
    `record_outputs` (the smoke test): every tool answer kept whole in the turn log (not the prompts), and the harness
    texts (`HarnessLog`), the final tree's definition changes and the dense search's latency in the result.

    No progress ledger (`r4/progress_ledger.py`) in either arm: its goal line names a delete task's target and it
    counts the hidden fail-to-pass tests (§2.4 rules 1 and 4)."""
    if arm not in ARMS:
        raise ValueError(f"not a no-anchor arm: {arm}")
    ARMS_MOD.install(v2=v2)
    from harness.experiments.r3 import runner as R
    from harness.experiments.r3.attempts import ResumeError, prepare as attempt_prepare
    from harness.experiments.r3.harness_version import config as harness_config, with_line_edit, with_loop_mask
    from harness.experiments.r3.loop import AgentRun
    from harness.experiments.r3.shared_tools import SharedTools, make_env
    from harness.experiments.r3.working_index import WorkingIndex
    hv = with_loop_mask(with_line_edit(harness_config(harness_version), line_edit), loop_mask)   # as `run_task`
    task = prepare(task, clone)
    run_id = f"{task['id']}__{arm}__{seed}"
    final = os.path.join(out, run_id + ".score.json")
    if os.path.exists(final):
        return json.load(open(final))
    try:
        start = attempt_prepare(out, run_id)
    except ResumeError as exc:
        with open(os.path.join(out, run_id + ".error.json"), "w") as fh:
            json.dump({"run": run_id, "task": task["id"], "version": arm, "seed": seed, "stage": "resume",
                       "error": str(exc)[:2000]}, fh, indent=1)
        raise
    scratch = tempfile.mkdtemp(prefix="nbrun_", dir=os.path.join(cache, "runs") if os.path.isdir(
        os.path.join(cache, "runs")) else None)
    work, shadow = os.path.join(scratch, "work"), os.path.join(scratch, "shadow")
    R._git("-C", clone, "worktree", "add", "-q", "--detach", work, task["parent"])
    wi = layer = None
    stage = "start state"
    try:
        R.apply_patch(work, task.get("start_patch"))
        stage = "environment"
        env = (env_factory or make_env)(clone, task["parent"], work, cache)
        env.setup()
        if hv.timeout_feedback:
            env.timeout_feedback = True
        efilter = None
        if v2 and task.get("visible_start_pass"):
            stage = "expected tests"
            pre = os.path.join(expected_dir, task["id"] + ".json") if expected_dir else None
            if pre and os.path.exists(pre):
                efilter = dict(json.load(open(pre)), source="pre-step")
            else:
                efilter = dict(start_expected(task, env, work), source="in_run")
            task = apply_expected(task, efilter)
        stage = "index"
        wi = WorkingIndex(work, shadow, incremental=True, lazy_tags=True)       # both arms: arm R's index settings
        R.apply_patch(work, task.get("after_index_patch"))
        start_tree = R.snapshot_tree(work)
        if start["kind"] == "resume":
            stage = "resume"
            from harness.experiments.r4.final_state import restore
            restore(work, out, start["record"], start_tree)
            result = {**json.load(open(os.path.join(out, run_id + ".json"))), **(start["record"].get("post_loop") or {}),
                      "resumed": {"from": "final_state record", "kept": os.path.relpath(start["kept"], out)}}
        else:
            Layer = ARMS_MOD.make_layer_class()
            layer = Layer(wi, R.TOKENIZER, lazy_install=True)
            layer.no_git_history = hv.no_git_history
            Tools = SharedTools
            if edit_file_tolerant:                              # Track B (tolerant_edit.py), off by default, all arms
                from harness.experiments.r4.noanchor.tolerant_edit import TolerantTools as Tools
            shared = Tools(work, env, task.get("visible_tests", []), R.TOKENIZER,
                                 explicit=bool(task.get("explicit_tools")), expected=R._expected_tests(task),
                                 feedback=feedback, guards=guards, edit_fix=edit_fix, edit_feedback=hv.edit_feedback,
                                 line_edit=hv.line_edit)
            layer.shared = shared
            stage = "dense index"
            layer.dense = dense_for(work, index_dir, task["repo"], task["parent"], encoder)
            stage = "loop"
            gate = gate_class()(task, work, env, start_tree) if task.get("done_gate") else None
            if gate is not None and hv.binding_check:
                gate.binding = True
            hlog = HarnessLog()
            if gate is not None:
                hlog.wrap_gate(gate)
            snapshot = gateway = None
            if arm == ARM_U:
                if task.get("family") == "delete":            # arm R's historical snapshot (pull only)
                    stage = "snapshot"
                    from prism.history import HistoricalGraph
                    snapshot = HistoricalGraph(wi.builder, wi.shadow)
                    layer.history = snapshot
                stage = "gateway"
                from prism.gateway.static_guard import StaticGuard
                from harness.experiments.r4.noanchor.ugateway import UGateway
                layer.menu = layer.route_symbols = layer.honest_impact = True    # arm R's menu outputs
                layer.fanout_compact = True
                gateway = UGateway(work, layer.reference_places, static_guard=layer.static_check, fixes=v2,
                                   start_text=start_text_reader(work, start_tree) if v2 else None,
                                   finish_signal=finish_signal, graph_test_picker=graph_test_picker,
                                   picker=_picker_config(layer, task, work, start_tree) if graph_test_picker else None)
                layer.guard = StaticGuard(layer.wi.shadow, is_test=gateway.base.is_test)
                layer.pre_gateway = gateway.base
                hlog.wrap_gateway(gateway)
                stage = "loop"
            elif finish_signal:                                 # Track B (finish_signal.py), off by default
                from harness.experiments.r4.noanchor.finish_signal import NeutralFinishGateway
                gateway = NeutralFinishGateway(finish_signal)
                hlog.wrap_gateway(gateway)
            agent = AgentRun(task, arm, seed, model, shared, layer, R.TOKENIZER, turn_cap, gate=gate,
                             ledger=None, record_full=record_full or record_outputs, hygiene=hygiene,
                             compact=compact, feedback=feedback, guards=guards, gateway=gateway, harness=hv)
            cycles = None
            if v2:
                if agent.breaker is None:
                    raise RuntimeError("Phase B v2 needs harness version 3's loop breaker")
                from harness.experiments.r4.noanchor.v2 import CycleDetector
                cycles = CycleDetector(agent)
            summary = agent.run(out)
            result = dict(summary)
            if efilter is not None:
                result["expected_filter"] = {k: efilter[k] for k in ("source", "before", "after", "dropped")}
            if cycles is not None:
                result["cycle"] = cycles.record()
            if getattr(model, "stats", None) is not None:
                result["prompt_guard"] = dict(model.stats)
            result["arm_tools"] = sorted(ARMS_MOD.arm_docs(arm))
            if record_outputs:
                if not record_full:
                    _strip_prompts(os.path.join(out, run_id + ".jsonl"))
                result["harness_texts"] = hlog.texts
                result["dense_stats"] = dict(layer.dense.stats) if layer.dense is not None else None
                stage = "definition changes"
                try:
                    result["def_changes"] = final_def_changes(work, start_tree)
                except Exception as exc:                # noqa: BLE001 - recorded; the audit counts it
                    result["def_changes_error"] = f"{type(exc).__name__}: {exc}"[:500]
            if edit_fix:
                result["edit_fixes"] = shared.edit_fixes
            if snapshot is not None:
                result["history"] = R.history_record(snapshot)
                layer.history = snapshot = None
            if record_final:
                from harness.experiments.r4.final_state import record_or_note
                record_or_note(work, out, run_id, task, arm, seed, start_tree, env=env,
                               post_loop={k: result[k] for k in ("edit_fixes", "history") if k in result})
        score_task = task
        if v2:
            from harness.experiments.r4.noanchor.v2 import remove_scratch, retarget_move
            stage = "scratch"
            result["scratch_removed"] = remove_scratch(work, start_tree)
            if task.get("family") == "move":
                stage = "move retarget"
                changes = result.get("def_changes")
                if changes is None:
                    changes = final_def_changes(work, start_tree)
                score_task, result["move_retarget"] = retarget_move(task, changes, work, start_tree)
        final_tree = R.snapshot_tree(work) if task.get("family") == "delete" else None
        if score_run:
            stage = "review"
            try:
                from harness.experiments.r4.code_review import review
                result["review"] = review(score_task, work, start_tree)
            except Exception as exc:
                result["review"] = {"error": f"{type(exc).__name__}: {exc}"[:500]}
            stage = "scoring"
            result["score"] = R.score(score_task, work, env, start_tree)
        result["outcome"] = R.outcome(result)
        if final_tree is not None and score_run:
            stage = "history_eval"
            from harness.experiments.r4.history_eval import run as history_eval
            result["history_eval"] = history_eval(task, clone, start_tree, final_tree)
        with open(final, "w") as fh:
            json.dump(result, fh, indent=1)
        err = os.path.join(out, run_id + ".error.json")
        if os.path.exists(err):
            os.remove(err)
        return result
    except Exception as exc:
        import traceback
        with open(os.path.join(out, run_id + ".error.json"), "w") as fh:
            json.dump({"run": run_id, "task": task["id"], "version": arm, "seed": seed, "stage": stage,
                       "error": f"{type(exc).__name__}: {exc}"[:2000], "traceback": traceback.format_exc()[-4000:]},
                      fh, indent=1)
        raise
    finally:
        if layer is not None:
            layer.close()
        if wi is not None:
            wi.close()
        R._git("-C", clone, "worktree", "remove", "--force", work, check=False)
        R._git("-C", clone, "worktree", "prune", check=False)
        shutil.rmtree(scratch, ignore_errors=True)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    p.add_argument("task")
    p.add_argument("arm", choices=ARMS)
    p.add_argument("seed", type=int)
    p.add_argument("--clone", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--cache", required=True)
    p.add_argument("--index-dir", required=True, help="the dense index (the noanchor-index-jina-v2 dataset folder)")
    p.add_argument("--model-dir", required=True, help="onnx/model.onnx (fp32) and tokenizer.json of the encoder")
    p.add_argument("--base-url", default="http://127.0.0.1:11434")
    p.add_argument("--model", required=True)
    p.add_argument("--turn-cap", type=int, default=30)
    p.add_argument("--raw-tools", action="store_true")
    p.add_argument("--phase1", action="store_true")
    p.add_argument("--feedback", action="store_true")
    p.add_argument("--guards", action="store_true")
    p.add_argument("--edit-fix", action="store_true")
    p.add_argument("--record-final", action="store_true")
    p.add_argument("--harness-version", type=int, choices=(2, 3), default=3)
    p.add_argument("--loop-mask", choices=("on", "off"), default="off")
    p.add_argument("--v2", action="store_true", help="Phase B v2 (§16.12): window ceiling, scratch tests, cycle trigger, "
                   "truncation guard, Move Option (a)")
    p.add_argument("--expected-dir", help="v2: the per-task expected-test filters written before both arms")
    p.add_argument("--record-outputs", action="store_true",
                   help="the smoke test: whole tool answers, harness texts, final definition changes, dense latency")
    a = p.parse_args(argv)
    if a.guards:
        a.feedback = True
    ARMS_MOD.install(v2=a.v2)
    from harness.experiments.r3.harness_version import config as harness_config
    from harness.experiments.r3.loop import ANSWER_TOKENS, OllamaChat, native_tools
    line_edit = harness_config(a.harness_version).line_edit
    task = next(t for t in phase_b_tasks() if t["id"] == a.task) if not a.task.endswith(".json") else \
        json.load(open(a.task))
    if a.raw_tools:
        from harness.experiments.r3.mistral_raw import OllamaRawChat
        if a.v2:
            from harness.experiments.r3.runner import TOKENIZER
            from tokenizers import Tokenizer
            from harness.experiments.r4.noanchor.v2 import guarded_chat_class
            tok = Tokenizer.from_file(TOKENIZER)
            chat = guarded_chat_class()(a.base_url, a.model, native_tools(a.arm, a.guards, line_edit),
                                        answer_tokens=ANSWER_TOKENS, count=lambda t: len(tok.encode(t).ids))
        else:
            chat = OllamaRawChat(a.base_url, a.model, native_tools(a.arm, a.guards, line_edit),
                                 answer_tokens=ANSWER_TOKENS)
    else:
        chat = OllamaChat(a.base_url, a.model, answer_tokens=ANSWER_TOKENS, stream_cut=a.phase1)
    from harness.experiments.r4.noanchor.dense_index import Encoder
    enc = Encoder(os.path.join(a.model_dir, "onnx", "model.onnx"), os.path.join(a.model_dir, "tokenizer.json"),
                  ["CPUExecutionProvider"], model_file="onnx/model.onnx")
    res = run(task, a.arm, a.seed, os.path.abspath(a.clone), a.out, a.cache, chat, a.turn_cap, index_dir=a.index_dir,
              encoder=enc, hygiene=a.phase1, compact=a.phase1, feedback=a.feedback, guards=a.guards,
              edit_fix=a.edit_fix, record_final=a.record_final, harness_version=a.harness_version,
              loop_mask=a.loop_mask == "on", record_outputs=a.record_outputs, v2=a.v2, expected_dir=a.expected_dir)
    print(json.dumps({k: res.get(k) for k in ("run", "turns", "end", "used_tokens", "outcome")}, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
