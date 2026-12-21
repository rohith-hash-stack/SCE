"""Re-derive the 14 `tasks_v4` tasks whose requested name reveals the target (docs/r4/phase4/NO_ANCHOR_DESIGN.md §3).

`tasks_v4.json` is never changed. The 6 hidden renames asked for `<old>Impl` and the 8 moves for
`<stem>_<function>.py`: in a no-anchor prompt the requested name would give the target away. Each is rebuilt by the
builder that made it, at the same revision, on the same target, with **only the new name or destination replaced**:

- the candidate record: for a hidden rename, the task's own stored record (target, line, places, files, test files);
  for a move, the original scout (`derive_scout.scout`) re-run at the task's revision;
- the new name is the first of a fixed list that shares no word and no 4-character substring (case ignored) with the
  target, its class, its module or its file path, and that `git grep -w` finds nowhere in the repository;
- a move's destination is a new module in the same package directory, named from a fixed list by the same rule;
- the gate is the original one (`hidden_tasks.build`, `derive_tasks.validate`): tests pass at the start (3 runs), the
  gold change passes the static check and every scored test (3 runs), the start fails both, nothing flaky; for hidden
  renames also jedi agreement and live places;
- then `make_tasks_v4`'s changes: the text-uses rule in the prompt, `text_places`, and p3-hidden-07's extra
  pass-to-pass tests.

    python -B -m harness.experiments.r4.noanchor.rederive CLONES OUT.json --cache DIR --scratch DIR [--only ID]

Task ids get the suffix `-na`. Output: the 14 records and, per task, what changed and the gate's verdict.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

from harness.experiments.r4 import derive_tasks as D
from harness.experiments.r4.name_hints import words

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
TASKS_V4 = os.path.join(ROOT, "harness/experiments/r4/breadth/tasks_v4.json")
REVEALING = ("p3-hidden-05", "p3-hidden-07", "p3-hidden-09", "p3-hidden-10", "p3-hidden-11", "p3-hidden-12",
             "bd-move-01", "bd-move-02", "bd-move-03", "bd-move-04", "bd-move-05", "bd-move-06", "bd-move-07",
             "bd-move-08")
CLASS_NAMES = ("Conduit", "Keystone", "Lattice", "Beacon", "Harbor", "Quarry", "Meridian", "Tessera", "Fulcrum",
               "Lantern")
FUNC_NAMES = ("perform_step", "run_stage", "handle_unit", "carry_out", "do_work")
MODULE_NAMES = ("relocated_ops", "shared_ops", "aux_ops", "extra_ops", "common_ops", "misc_ops")
SUFFIX = "-na"


def _sub4(a: str, b: str) -> bool:
    a, b = a.lower(), b.lower()
    return any(a[i:i + 4] in b for i in range(len(a) - 3))


def neutral(original: list[str], pool, taken) -> str | None:
    """The first name in `pool` sharing no word and no 4-character substring with any of `original`, and unused."""
    ow = {w for o in original for w in words(o)}
    for name in pool:
        if set(words(name)) & ow or any(_sub4(name, o) or _sub4(o, name) for o in original if len(o) >= 4):
            continue
        if not taken(name):
            return name
    return None


def _originals(task: dict) -> list[str]:
    path, _, qual = task["anchor"].partition("::")
    parts = [p for p in re.split(r"[/.]", path) if p and p != "py"]
    return [*qual.split("."), *parts]


def _candidate(task: dict, clone: str) -> dict:
    """The candidate record the original builder used.

    - A hidden rename: rebuilt from the task's own record (target, line, places, files, test files), which is the
      scout's record as the task stored it. Re-scouting is not used: `hidden_scout` scouts methods by default and these
      targets are classes; `hidden_tasks.build` re-checks the places anyway (jedi agreement, live places, the gate).
    - A move: re-scouted with `derive_scout` at the task's revision."""
    if task["family"] == "rename_hidden":
        path, _, qual = task["anchor"].partition("::")
        h = task["hidden"]
        return {"repo": task["repo"], "file": path, "qname": task["anchor_qname"], "leaf": qual.split(".")[-1],
                "kind": "class" if "." not in qual and qual[:1].isupper() else "method",
                "lines": [task["target_line"]], "places": task["places"], "files": h["files"],
                "test_files": h["test_files"], "lookalikes": h["lookalikes"], "grep_precision": h["grep_precision"],
                **{k: h[k] for k in ("n_places", "lookalike_files", "word_files", "same_name_defs") if k in h}}
    from harness.experiments.r4.derive_scout import scout
    rep = scout(task["repo"], clone, task["parent"])
    want = task.get("anchor_qname") or task["subject"].split(": ", 1)[-1]
    hits = [c for c in rep["candidates"] if c.get("qname") == want]
    if not hits:
        raise LookupError(f"the scout no longer finds {want} at {task['parent'][:8]}")
    return hits[0]


def _places_key(places) -> list:
    return sorted((p.get("file"), p.get("line")) for p in places or [])


def rederive_one(task: dict, clone: str, cache: str, scratch: str) -> dict:
    from harness.experiments.r3.shared_tools import make_env
    work = os.path.join(scratch, "rederive_" + task["id"])
    shutil.rmtree(work, ignore_errors=True)
    D._git(clone, "worktree", "prune")
    subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, task["parent"]], check=True)
    try:
        c = _candidate(task, clone)
        env = make_env(clone, task["parent"], work, cache)
        env.setup()
        taken = lambda name: bool(D._git(work, "grep", "-l", "-w", name, "--").stdout.strip())   # noqa: E731
        orig = _originals(task)
        turns = int(re.search(r"You have (\d+) turns", task["prompt"]).group(1))
        if task["family"] == "rename_hidden":
            from harness.experiments.r4 import hidden_tasks as H
            pool = CLASS_NAMES if c["leaf"][:1].isupper() else FUNC_NAMES
            new = neutral(orig, pool, taken)
            if new is None:
                return {"id": task["id"], "rejected": "no neutral name free"}
            saved = D.new_name
            D.new_name = lambda old, taken_: new                         # only the name is replaced
            try:
                r = H.build(c, work, env, task["parent"])
            finally:
                D.new_name = saved
            if "rejected" in r:
                return {"id": task["id"], "rejected": r["rejected"], "new": new}
            prompt, display = H.prompt_for(c, r, turns)
            change = {"old_new_name": task["derived"]["new"], "new_name": new}
        else:
            from harness.experiments.r3.gate import reset_to
            reset_to(work, task["parent"])
            known = set(env.test_files())
            tests = [f for f in c["test_dependents"] if f in known][:D.MAX_TEST_FILES]
            mod = neutral(orig, MODULE_NAMES, lambda n: taken(n) or os.path.exists(
                os.path.join(work, os.path.dirname(c["file"]), n + ".py")))
            if mod is None or not tests:
                return {"id": task["id"], "rejected": "no neutral module name free" if tests else "no test file"}
            new_file = os.path.join(os.path.dirname(c["file"]), mod + ".py")
            changed = D.gold_move(work, c, new_file)
            if changed is None:
                return {"id": task["id"], "rejected": "not movable"}
            details = {"new_file": new_file, "new_module": D.importable(work, new_file)}
            derived = {"kind": "move", "file": c["file"], "name": c["leaf"], "new_file": new_file}
            gen_rel = os.path.join(os.path.dirname(tests[0]), f"test_phase2_move_{c['leaf']}.py")
            gen = D.generated_test("move", D.importable(work, c["file"]), D._qual(c), details)
            r = D.validate(changed, derived, details, tests, gen_rel, gen, work, env, task["parent"])
            if "rejected" in r:
                return {"id": task["id"], "rejected": r["rejected"], "new_file": new_file}
            prompt, display = D.prompt_for("move", c, r, turns)
            change = {"old_new_file": task["derived"]["new_file"], "new_file": new_file}
        rec = _record(task, c, r, prompt, display, work)
        rec["noanchor_rederived"] = {"from": task["id"], **change}
        return {"id": task["id"], "task": rec, "change": change}
    finally:
        D._git(clone, "worktree", "remove", "--force", work)
        shutil.rmtree(work, ignore_errors=True)


def _record(task: dict, c: dict, r: dict, prompt: str, display: str, work: str) -> dict:
    """The original record with the rebuilt fields, then `make_tasks_v4`'s changes."""
    from harness.experiments.r4.breadth import make_tasks_v4 as V4
    from harness.experiments.r4.text_places import derive
    t = {k: v for k, v in task.items() if k not in ("text_places", "v4_changes", "scoring_check", "gate_check")}
    t.update(id=task["id"] + SUFFIX, prompt=prompt, target_display=display, hidden_patch=r["hidden_patch"],
             visible_tests=r["tests"], tests_run=r["tests"] + [r["generated_test"]], fail_to_pass=r["fail_to_pass"],
             pass_to_pass=r["pass_to_pass"], visible_start_pass=r["visible_start_pass"], gold_files=r["gold_files"],
             gold_functions=r["gold_functions"], derived=r["derived"],
             gold_patch_sha=hashlib.sha256(r["gold_patch"].encode()).hexdigest())
    if "probes" in r:
        t["probes"] = r["probes"]
    changes = []
    tp = derive(t, work)
    head, sep, tail = t["prompt"].partition("\n\nWhen your changes are complete")
    t["prompt"] = head.rstrip() + V4.TEXT_RULE + sep + tail
    changes.append("prompt: the text-uses rule")
    t["text_places"] = tp
    if tp["required"]:
        t["gold_files"] = sorted(set(t["gold_files"]) | {p["file"] for p in tp["required"]})
        changes.append(f"text_places: {len(tp['required'])} required")
    if task["id"] == "p3-hidden-07":
        p2p = dict(t["pass_to_pass"])
        p2p[V4.P3H07_P2P_FILE] = V4._p3h07_ids()
        t["pass_to_pass"] = p2p
        t["tests_run"] = sorted(set(t["tests_run"]) | {V4.P3H07_P2P_FILE})
        changes.append("pass_to_pass: test_command_parse.py (as tasks_v4)")
    t["v4_changes"] = changes
    t["_gold_patch"] = r["gold_patch"]
    return t


OUT_TASKS = os.path.join(ROOT, "harness/experiments/r4/noanchor/tasks_v4_noanchor.json")


def compose(state_path: str, out: str = OUT_TASKS) -> dict:
    """`tasks_v4_noanchor.json`: the 16 tasks of `tasks_v4.json` that reveal nothing, unchanged, and the 14 re-derived
    ones (`-na`), in `tasks_v4`'s order. Gold patches go to `noanchor/gold/<id>.patch`. Refuses if any of the 14
    failed."""
    state = json.load(open(state_path))
    bad = {k: v.get("rejected") for k, v in state["results"].items() if "task" not in v}
    if bad or len(state["results"]) != len(REVEALING):
        raise SystemExit(f"not every task was re-derived: {bad or sorted(set(REVEALING) - set(state['results']))}")
    src = json.load(open(TASKS_V4))
    gold = os.path.join(os.path.dirname(out), "gold")
    os.makedirs(gold, exist_ok=True)
    tasks = []
    for t in src["tasks"]:
        if t["id"] in REVEALING:
            t = dict(state["results"][t["id"]]["task"])
            with open(os.path.join(gold, t["id"] + ".patch"), "w") as fh:
                fh.write(t.pop("_gold_patch"))
        tasks.append(t)
    blob = json.dumps(tasks, sort_keys=True).encode()
    doc = {"tasks": tasks, "task_list_sha256": hashlib.sha256(blob).hexdigest(),
           "source": {"tasks_v4.json": hashlib.sha256(open(TASKS_V4, "rb").read()).hexdigest(),
                      "rederived": sorted(REVEALING), "suffix": SUFFIX,
                      "script": "harness/experiments/r4/noanchor/rederive.py"}}
    json.dump(doc, open(out, "w"), indent=1)
    return {"tasks": len(tasks), "rederived": len(REVEALING), "sha256": doc["task_list_sha256"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clones")
    ap.add_argument("out")
    ap.add_argument("--cache", required=True)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--only")
    ap.add_argument("--compose", action="store_true", help="write tasks_v4_noanchor.json from OUT.json")
    a = ap.parse_args(argv)
    if a.compose:
        print(json.dumps(compose(a.out)))
        return 0
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 10000))
    tasks = {t["id"]: t for t in json.load(open(TASKS_V4))["tasks"]}
    state = json.load(open(a.out)) if os.path.exists(a.out) else {"source": "tasks_v4.json", "results": {}}
    for tid in REVEALING:
        if (a.only and a.only != tid) or tid in state["results"] and "task" in state["results"][tid]:
            continue
        t = tasks[tid]
        try:
            res = rederive_one(t, os.path.join(a.clones, t["repo"]), a.cache, a.scratch)
        except Exception as exc:                            # reported, never silently dropped
            res = {"id": tid, "rejected": f"{type(exc).__name__}: {str(exc)[:300]}"}
        state["results"][tid] = res
        json.dump(state, open(a.out, "w"), indent=1)
        print(tid, res.get("rejected") or res["change"], flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
