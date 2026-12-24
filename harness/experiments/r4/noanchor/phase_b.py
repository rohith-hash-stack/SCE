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


def smoke_tasks(tasks: list[dict] | None = None) -> list[dict]:
    """The smoke test / pilot (§16.4): 8 bug-fix tasks (one per repository first, by a seeded draw) and 2 tasks of each
    refactor family, A1-scored, so that every tool path and every gateway family is exercised."""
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


# ------------------------------------------------------------------------------------------------ the runner
def run(task: dict, arm: str, seed: int, clone: str, out: str, cache: str, model, turn_cap: int, index_dir=None,
        encoder=None, score_run: bool = True, record_full: bool = False, hygiene: bool = False,
        compact: bool = False, feedback: bool = False, guards: bool = False, edit_fix: bool = False,
        record_final: bool = False, harness_version: int = 3, line_edit: bool | None = None,
        loop_mask: bool = False, env_factory=None) -> dict:
    """r3's `run_task` (`harness/experiments/r3/runner.py`) for BASE_IDE and PRISM_GW_U: the same stages, records and
    scoring; the arm decides only its reference tool(s) and PRISM_GW_U's gateway (the discovery tools are identical).
    `env_factory(clone, rev, work, cache)`: the test environment (default r3's `make_env`).

    No progress ledger (`r4/progress_ledger.py`) in either arm: its goal line names a delete task's target and it
    counts the hidden fail-to-pass tests (§2.4 rules 1 and 4)."""
    if arm not in ARMS:
        raise ValueError(f"not a no-anchor arm: {arm}")
    ARMS_MOD.install()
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
            shared = SharedTools(work, env, task.get("visible_tests", []), R.TOKENIZER,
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
                gateway = UGateway(work, layer.reference_places, static_guard=layer.static_check)
                layer.guard = StaticGuard(layer.wi.shadow, is_test=gateway.base.is_test)
                layer.pre_gateway = gateway.base
                stage = "loop"
            summary = AgentRun(task, arm, seed, model, shared, layer, R.TOKENIZER, turn_cap, gate=gate,
                               ledger=None, record_full=record_full, hygiene=hygiene, compact=compact,
                               feedback=feedback, guards=guards, gateway=gateway, harness=hv).run(out)
            result = dict(summary)
            result["arm_tools"] = sorted(ARMS_MOD.arm_docs(arm))
            if edit_fix:
                result["edit_fixes"] = shared.edit_fixes
            if snapshot is not None:
                result["history"] = R.history_record(snapshot)
                layer.history = snapshot = None
            if record_final:
                from harness.experiments.r4.final_state import record_or_note
                record_or_note(work, out, run_id, task, arm, seed, start_tree, env=env,
                               post_loop={k: result[k] for k in ("edit_fixes", "history") if k in result})
        final_tree = R.snapshot_tree(work) if task.get("family") == "delete" else None
        if score_run:
            stage = "review"
            try:
                from harness.experiments.r4.code_review import review
                result["review"] = review(task, work, start_tree)
            except Exception as exc:
                result["review"] = {"error": f"{type(exc).__name__}: {exc}"[:500]}
            stage = "scoring"
            result["score"] = R.score(task, work, env, start_tree)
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
    a = p.parse_args(argv)
    if a.guards:
        a.feedback = True
    ARMS_MOD.install()
    from harness.experiments.r3.harness_version import config as harness_config
    from harness.experiments.r3.loop import ANSWER_TOKENS, OllamaChat, native_tools
    line_edit = harness_config(a.harness_version).line_edit
    task = next(t for t in phase_b_tasks() if t["id"] == a.task) if not a.task.endswith(".json") else \
        json.load(open(a.task))
    if a.raw_tools:
        from harness.experiments.r3.mistral_raw import OllamaRawChat
        chat = OllamaRawChat(a.base_url, a.model, native_tools(a.arm, a.guards, line_edit), answer_tokens=ANSWER_TOKENS)
    else:
        chat = OllamaChat(a.base_url, a.model, answer_tokens=ANSWER_TOKENS, stream_cut=a.phase1)
    from harness.experiments.r4.noanchor.dense_index import Encoder
    enc = Encoder(os.path.join(a.model_dir, "onnx", "model.onnx"), os.path.join(a.model_dir, "tokenizer.json"),
                  ["CPUExecutionProvider"], model_file="onnx/model.onnx")
    res = run(task, a.arm, a.seed, os.path.abspath(a.clone), a.out, a.cache, chat, a.turn_cap, index_dir=a.index_dir,
              encoder=enc, hygiene=a.phase1, compact=a.phase1, feedback=a.feedback, guards=a.guards,
              edit_fix=a.edit_fix, record_final=a.record_final, harness_version=a.harness_version,
              loop_mask=a.loop_mask == "on")
    print(json.dumps({k: res.get(k) for k in ("run", "turns", "end", "used_tokens", "outcome")}, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
