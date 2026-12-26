"""§16.19: the v2 prep job's logic (the Kaggle cell `kaggle/noanchor_v2_prep_cell.py` calls it; tested locally).

**Order of operations (pre-registered):**
1. **Prompts first** (`prompts.generate`, then `prompts.generate_pass2` on its rejections, as v1's two passes; no
   Pass 3), for every one of the 86 candidates in pick order (`writer_inputs_v2.jsonl` is written in that order). The
   writer never sees a run, a gate result, or the index.
2. **The gate**, per candidate (`gate_one`), consumed in pick order by `v2_select.freeze`:
   - the prompt was accepted by the scrubber, and the task has no "reveals the target" flag (a requested name that
     contains the target's: v1 re-derived those; v2 skips them);
   - `prompt_leaks`: the prompt names no hidden test (a fail-to-pass test name, the generated test's file stem or
     function) and no start-state path;
   - the workspace isolation audit (`isolation.audit`): the hidden tests are unreachable at the start state;
   - the baseline set-up check (`env_check.check`, on the pinned CPython 3.12.13 / uv 0.13.10 / Rust 1.97.0): the
     environment installs, every visible test file parses, no expected start test fails; it also writes the
     expected-test filter each Phase B run reads (§16.13).
3. **Freeze** the 45 (`freeze_files`): `frozen_prompts_v2.json` (the 45 prompts) and `tasks_v2.json` (their records).
   v1's files are never written.
4. **The dense index of the new start states only** (`dense_plan_v2`): the (repository, revision) states of the 45
   frozen tasks that v1's index (`dense_plan.json`) does not hold, written to a new directory, uploaded as a new
   dataset (never a version of `noanchor-index-jina-v2`). A sweep reads v1's index for v1's tasks and this one for
   v2's (`index_dir_for`).

`move_dry_check`: Move Option (a) on a v2 move task's real hidden patch, for a destination the agent might pick
instead (a sibling module in the same package directory, `pydantic_ai_slim/pydantic_ai/` included).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
V2_DIR = os.path.join(ROOT, "reports/task_general/phase4/noanchor/v2")
CANDIDATES = os.path.join(V2_DIR, "tasks_v2_candidates.json")
INPUTS_DIR = os.path.join(V2_DIR, "inputs")
FROZEN_V2 = "harness/experiments/r4/noanchor/frozen_prompts_v2.json"
TASKS_V2 = "harness/experiments/r4/noanchor/tasks_v2.json"
DENSE_PLAN_V1 = os.path.join(ROOT, "harness/experiments/r4/noanchor/dense_plan.json")


def _sha(path: str) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def load_candidates(path: str = CANDIDATES) -> list[dict]:
    """The candidate records, in pick order."""
    return sorted(json.load(open(path))["tasks"], key=lambda t: t["pick_rank"])


# ------------------------------------------------------------------------------------------------ 1. writer inputs
def export(tasks: list[dict], clones: str, out_dir: str) -> dict:
    """`prompts.export` for the v2 candidates: `writer_inputs.jsonl` in pick order, `repo_definitions.json`."""
    from harness.experiments.r4.noanchor import prompts as P
    os.makedirs(out_dir, exist_ok=True)
    defs: dict[str, set] = {}
    with open(os.path.join(out_dir, P.INPUTS), "w") as fh:
        for t in tasks:
            clone = os.path.join(clones, t["repo"])
            req = P.writer_request(t, clone)
            defs.setdefault(t["repo"], set()).update(P.repo_definitions(clone, t["parent"]))
            row = {**req, "anchors": P.anchors_of(t), "gold_functions": t["gold_functions"],
                   "gold_files": t["gold_files"], "mechanical_flags": P.mechanical_flags(t, clone),
                   "source": "tasks_v2_candidates", "pick_rank": t["pick_rank"]}
            fh.write(json.dumps(row) + "\n")
    json.dump({k: sorted(v) for k, v in defs.items()}, open(os.path.join(out_dir, P.REPO_DEFS), "w"))
    rows = [json.loads(x) for x in open(os.path.join(out_dir, P.INPUTS))]
    orig = sum(not P.scrub_row(t["prompt"], r, defs[t["repo"]])["ok"] for t, r in zip(tasks, rows))
    summary = {"tasks": len(rows), "original_prompts_rejected": orig,
               "reveals_target_flags": sum(any(f.startswith("reveals the target") for f in r["mechanical_flags"])
                                           for r in rows),
               "inputs_sha256": _sha(os.path.join(out_dir, P.INPUTS)),
               "repo_definitions_sha256": _sha(os.path.join(out_dir, P.REPO_DEFS))}
    json.dump(summary, open(os.path.join(out_dir, "export.json"), "w"), indent=1)
    return summary


# ------------------------------------------------------------------------------------------------ 2. the gate
def hidden_names(task: dict) -> set[str]:
    """Names a blind prompt must never contain: every fail-to-pass test's function and class name, and the generated
    test's file stem (`test_phase2_<family>_<name>`)."""
    out = set()
    f2p = task.get("fail_to_pass") or {}
    for f, ids in (f2p.items() if isinstance(f2p, dict) else []):
        out.add(os.path.splitext(os.path.basename(f))[0])
        for i in ids:
            tail = i.split("::")[-1].split("[")[0]
            out.update(p for p in tail.split(".") if p.startswith(("test", "Test")))
    for f in set(task.get("tests_run") or []) - set(task.get("visible_tests") or []):
        out.add(os.path.splitext(os.path.basename(f))[0])
    return {n for n in out if len(n) > 4}


def prompt_leaks(task: dict, prompt: str) -> list[str]:
    low = prompt.lower()
    bad = [f"names hidden test `{n}`" for n in sorted(hidden_names(task)) if n.lower() in low]
    bad += [f"names a path `{m}`" for m in re.findall(r"[\w./-]+\.py\b", prompt)]
    return bad


def prompt_gate(task: dict, prompt_row: dict | None) -> dict:
    """The prompt half of the gate: accepted by the scrubber, and no leak (`prompt_leaks`)."""
    if prompt_row is None or not prompt_row.get("accepted"):
        return {"ok": False, "reason": "prompt not accepted" if prompt_row else "no prompt"}
    if any(f.startswith("reveals the target") for f in prompt_row.get("mechanical_flags") or []):
        return {"ok": False, "reason": "the requested name reveals the target"}     # v1's re-derive rule (§3)
    leaks = prompt_leaks(task, prompt_row["prompt"])
    return {"ok": not leaks, "reason": "prompt leak" if leaks else None, "prompt_leaks": leaks}


def setup_gate(task: dict, clone: str, cache: str, expected_dir: str | None, env_check=None, isolation=None) -> dict:
    """The start-state half (independent of the prompt, so the job runs it beside the writer): the isolation audit,
    the baseline set-up / start check, and for a move the Move Option (a) dry check. Injectable for tests."""
    rec: dict = {"id": task["id"]}
    if isolation is None:
        from harness.experiments.r4.noanchor.isolation import audit as isolation
    iso = isolation(task, clone)
    rec["isolation"] = {k: iso.get(k) for k in ("ok", "hidden_files", "hidden_files_present", "leaked_added_tests",
                                                "error") if k in iso}
    rec["isolation"]["tools_ok"] = (iso.get("tools") or {}).get("ok")
    if not iso.get("ok"):
        return {**rec, "ok": False, "reason": "isolation"}
    if task.get("family") == "move":
        mv = move_dry_check(task, clone)
        rec["move_dry_check"] = mv
        if not mv["ok"]:
            return {**rec, "ok": False, "reason": "move retarget dry check"}
    if env_check is None:
        from harness.experiments.r4.noanchor.env_check import check as env_check
    env = env_check(task, clone, cache, True, None, expected_dir)
    rec["env"] = {k: env.get(k) for k in ("ok", "setup_ok", "python", "strategy", "setup_seconds", "tests_seconds",
                                          "expected_filter", "dropped_present_failing", "setup_error", "error")}
    return {**rec, "ok": bool(env.get("ok")), "reason": None if env.get("ok") else "set-up / start check"}


def gate_one(task: dict, prompt_row: dict | None, clone: str, cache: str, expected_dir: str | None,
             env_check=None, isolation=None, setup: dict | None = None) -> dict:
    """One candidate's gate record: the prompt half first (a failed prompt costs no set-up), then the start-state half
    (`setup`, when the job already ran it)."""
    rec: dict = {"id": task["id"], "family": task["v2_family"], "repo": task["repo"], "pick_rank": task["pick_rank"]}
    pg = prompt_gate(task, prompt_row)
    rec.update(prompt=pg)
    if not pg["ok"]:
        return {**rec, "ok": False, "reason": pg["reason"]}
    sg = setup if setup is not None else setup_gate(task, clone, cache, expected_dir, env_check, isolation)
    return {**rec, "setup": sg, "ok": bool(sg["ok"]), "reason": sg.get("reason")}


# ------------------------------------------------------------------------------------------------ 3. freeze
def freeze_files(picked: list[dict], prompts: dict[str, dict], out_dir: str, code_commit: str,
                 writer: str) -> dict:
    """`frozen_prompts_v2.json` and `tasks_v2.json`, written into `out_dir` (the job's results folder). They are
    copied to `FROZEN_V2` / `TASKS_V2` in a reviewed local commit; v1's files are never written."""
    rows = [{"id": t["id"], "family": t["family"], "v2_family": t["v2_family"], "repo": t["repo"],
             "prompt": prompts[t["id"]]["prompt"], "prompt_pass": int(prompts[t["id"]].get("prompt_pass", 1)),
             "banned_hint_shown": bool(prompts[t["id"]].get("banned_hint_shown")),
             "class_rule": prompts[t["id"]].get("class_rule", "every_word"),
             "mechanical_flags": prompts[t["id"]].get("mechanical_flags", []), "pick_rank": t["pick_rank"]}
            for t in picked]
    blob = json.dumps(rows, sort_keys=True).encode()
    doc = {"version": "noanchor_prompts_v2", "n": len(rows), "prompts": rows,
           "prompt_list_sha256": hashlib.sha256(blob).hexdigest(), "writer": writer, "code": code_commit,
           "task_files": {"tasks_v2": TASKS_V2},
           "rules": "v1 untouched; prompts by v1's two passes only (no Pass 3, no change to the scrubber, no "
                    "hand-written prompts); the first passing candidates in pick order (v2_select.freeze)"}
    tasks = [{k: v for k, v in t.items()} for t in picked]
    tblob = json.dumps(tasks, sort_keys=True).encode()
    os.makedirs(out_dir, exist_ok=True)
    json.dump(doc, open(os.path.join(out_dir, os.path.basename(FROZEN_V2)), "w"), indent=1)
    json.dump({"tasks": tasks, "task_list_sha256": hashlib.sha256(tblob).hexdigest()},
              open(os.path.join(out_dir, os.path.basename(TASKS_V2)), "w"), indent=1)
    return {"n": len(rows), "prompt_list_sha256": doc["prompt_list_sha256"]}


# ------------------------------------------------------------------------------------------------ 4. the index
def dense_plan_v2(tasks: list[dict], v1_plan_path: str = DENSE_PLAN_V1) -> dict:
    """The start states of the frozen tasks that v1's index does not hold (the only states embedded)."""
    v1 = json.load(open(v1_plan_path))["states"]
    states: dict[str, set] = {}
    for t in tasks:
        if t["parent"] not in set(v1.get(t["repo"], [])):
            states.setdefault(t["repo"], set()).add(t["parent"])
    return {"states": {r: sorted(v) for r, v in sorted(states.items())}, "n_states": sum(map(len, states.values())),
            "task_files": [TASKS_V2], "excludes": "every state in harness/experiments/r4/noanchor/dense_plan.json"}


def index_dir_for(task: dict, dirs: list[str]) -> str | None:
    """The index directory (v1's, then v2's) holding this task's start state."""
    for d in dirs:
        if os.path.exists(os.path.join(d, task["repo"], f"chunks_{task['parent'][:12]}.jsonl")):
            return d
    return None


# ------------------------------------------------------------------------------------------------ Move Option (a)
def move_dry_check(task: dict, clone: str, alt: str = "sibling_ops") -> dict:
    """Retarget a v2 move task's real hidden patch to a destination the agent might choose instead (`alt`.py in the
    same package directory) and check: every hidden-patch line naming the expected module now names `alt`, nothing
    names the expected module any more, and the derived check points at the new file. No environment needed."""
    from harness.experiments.r4.noanchor.v2 import module_of, retarget_move
    d = task["derived"]
    new_file = os.path.join(os.path.dirname(d["new_file"]), alt + ".py")
    with tempfile.TemporaryDirectory() as tmp:
        work = os.path.join(tmp, "w")
        subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, task["parent"]], check=True)
        try:
            open(os.path.join(work, new_file), "w").write(f"def {d['name']}():\n    pass\n")
            exp_mod, alt_mod = module_of(d["new_file"], work), module_of(new_file, work)
            before = sum(exp_mod in ln for ln in task["hidden_patch"].split("\n") if ln.startswith("+"))
            t2, rec = retarget_move(task, [{"family": "move", "qual": d["name"], "new_file": new_file}], work,
                                    task["parent"])
        finally:
            subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
    added = [ln for ln in t2["hidden_patch"].split("\n") if ln.startswith("+") and not ln.startswith("+++")]
    left = [ln for ln in added if re.search(rf"(?<![\w.]){re.escape(exp_mod)}(?!\w)", ln)]
    return {"id": task["id"], "expected_module": exp_mod, "alt_module": alt_mod, "lines_naming_expected": before,
            "retarget": rec, "still_naming_expected": len(left),
            "ok": bool(rec and rec.get("retargeted")) and before > 0 and not left
            and t2["derived"]["new_file"] == new_file and any(alt_mod in ln for ln in added)}


def main(argv=None) -> int:
    """`setup-gate ID --tasks F --clone C --cache K --expected-dir E --out ROWS`: one candidate's start-state gate, as a
    subprocess of the Kaggle job (the pinned runtime's environment), appended to ROWS as one JSON line."""
    import argparse
    import sys
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("setup-gate",))
    ap.add_argument("id")
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--clone", required=True)
    ap.add_argument("--cache", required=True)
    ap.add_argument("--expected-dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 10000))
    task = next(t for t in json.load(open(a.tasks))["tasks"] if t["id"] == a.id)
    import time
    t0 = time.time()
    try:
        rec = setup_gate(task, a.clone, a.cache, a.expected_dir)
    except Exception as exc:                              # noqa: BLE001 - recorded as a failed gate
        rec = {"id": a.id, "ok": False, "reason": f"{type(exc).__name__}: {str(exc)[:300]}"}
    rec["seconds"] = round(time.time() - t0, 1)
    with open(a.out, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(json.dumps({k: rec.get(k) for k in ("id", "ok", "reason", "seconds")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
