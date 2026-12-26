"""The bug-fix task file for T vs R (docs/r4/phase3/BUGFIX_TASKS.md): the benchmark's gradable bug-fix commits
packaged in the harness task format, gated, and checked for leakage. Local only, no model.

    python -B -m harness.experiments.r4.bugfix_tasks CLONES_DIR INSTANCES.jsonl SUITES.jsonl OUT_DIR \
        --cache DIR --scratch DIR [--jobs N]

Per gradable bug-fix instance (`task_general/suites.py`: the commit's tests fail on the parent and pass on the commit):

1. **The task.**
   - Start state: the parent, with the commit's test-file changes applied (`start_patch`), so the failing tests are
     in the working tree and visible.
   - Hidden patch: none. The scored tests are the start state's own: `restore_scored_tests` puts them back before
     scoring, as for the feature family.
   - Prompt: a fixed template naming only the failing test ids and their files. It carries no commit message, PR
     text or diff.
2. **The gate** (`r3/gate.py` `gate_one`, the R3/R4 gate):
   - each test file runs 3 times at the start and 3 times with the commit's files, and flaky tests are dropped;
   - fail-to-pass and pass-to-pass are classified;
   - the developer's patch must score resolved and the unchanged start unresolved, through `runner.score`.
3. **The done gate** (`r4/done_gate.py`): it must accept the developer's patch and reject the unchanged start.
4. **Leakage**, on the start state, in the arm's own code path:
   - arm T's two packets are built: `ToolLayer.task_packet`, and `failure_packet` from the `run_tests` answer at the
     start;
   - none of the prompt, the `run_tests` answer, the packets or the packet corpus may contain a line the fix added
     (a non-trivial `+` line absent from the parent), or the commit's subject or message lines;
   - the fix commit must not be in the start state's git history.
5. **Costs:**
   - peak RSS of the arm's index build, in a child process;
   - the visible tests' run time at the start.

`OUT_DIR/tasks_bugfix_v1.json`: the tasks (no `subject`: the commit message stays out of the task file).
`OUT_DIR/provenance.json`: each task's commit subject. `OUT_DIR/gate.jsonl`: one record per instance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import resource
import shutil
import subprocess
import sys
import time

PROMPT = ("Some tests in this repository fail:\n\n{tests}\n\nFind the cause in the source code and fix it, so that "
          "these tests pass and the other tests in their files still pass. Change the source code, not the tests. "
          "Run the tests with run_tests to see the failures.")
MAX_LISTED = 12
MIN_LEAK_LINE = 20


def _git(cwd, *args, check=False, input_text=None):
    return subprocess.run(["git", "-C", cwd, *args], capture_output=True, text=True, errors="replace",
                          input=input_text, check=check)


def prompt_for(f2p: dict[str, list[str]]) -> str:
    ids = [f"- {f}::{t}" for f, ts in sorted(f2p.items()) for t in ts]
    more = len(ids) - MAX_LISTED
    return PROMPT.format(tests="\n".join(ids[:MAX_LISTED]) + (f"\n- ... and {more} more" if more > 0 else ""))


def task_id(inst: dict) -> str:
    return f"bf-{inst['repo']}-{inst['commit'][:8]}"


def fix_lines(clone: str, inst: dict) -> list[str]:
    """Non-trivial lines the fix added to source files and that the parent does not contain anywhere."""
    tests = set(inst["test_files"])
    diff = _git(clone, "diff", "--no-renames", "-U0", inst["parent"], inst["commit"], "--",
                *[f":(exclude){t}" for t in tests]).stdout
    added = {ln[1:].strip() for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++")}
    added = {a for a in added if len(a) >= MIN_LEAK_LINE and not a.startswith(("#", '"""', "'''"))}
    if not added:
        return []
    present = set()
    for a in added:
        if _git(clone, "grep", "-q", "-F", "-e", a, inst["parent"], "--", "*.py").returncode == 0:
            present.add(a)
    return sorted(added - present)


def start_lines(task: dict) -> set[str]:
    """Lines the start state's own test changes add (the visible failing tests): not a leak when the fix repeats one,
    such as the import the new test needs."""
    return {ln[1:].strip() for ln in (task.get("start_patch") or "").splitlines()
            if ln.startswith("+") and not ln.startswith("+++")}


def refilter(rec: dict) -> dict:
    """A recorded leakage check with `start_lines` applied (records made before it was added)."""
    lk = dict(rec.get("leakage") or {})
    if "hits" not in lk:
        return lk
    own = start_lines(rec["task"])
    hits = {k: {"fix_lines": [a for a in v["fix_lines"] if a not in own], "message_lines": v["message_lines"]}
            for k, v in lk["hits"].items()}
    lk["hits"] = hits
    lk["leak_free"] = not lk.get("fix_commit_in_history") and not lk.get("error") and \
        all(not h["fix_lines"] and not h["message_lines"] for h in hits.values())
    return lk


def message_lines(clone: str, inst: dict) -> list[str]:
    body = _git(clone, "log", "-1", "--format=%B", inst["commit"]).stdout
    return [ln.strip() for ln in body.splitlines() if len(ln.strip()) >= MIN_LEAK_LINE]


def _rss_of_index(work: str) -> dict:
    """Peak RSS of the arm's index build (the working index's `build_pipeline`, lean, tags lazy), in a child process
    that reports its own peak."""
    code = ("import sys,time,resource; sys.path[:0]=['src','.']\n"
            "from prism.cli import build_pipeline\n"
            "t=time.time(); build_pipeline(sys.argv[1], use_cache=False, tag=False)\n"
            "print(round(time.time()-t,1), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)")
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    p = subprocess.run([sys.executable, "-c", code, work], cwd=root, capture_output=True, text=True)
    try:
        secs, kb = p.stdout.split()[-2:]
        return {"index_seconds": float(secs), "index_peak_rss_mb": round(int(kb) / 1024, 1)}
    except ValueError:
        return {"index_error": (p.stderr or p.stdout)[-300:]}


def leakage(task: dict, clone: str, inst: dict, cache: str, scratch: str) -> dict:
    """Arm T's packets on the start state, checked against the fix and the commit message."""
    from harness.experiments.r3.runner import TOKENIZER, apply_patch
    from harness.experiments.r3.shared_tools import SharedTools, make_env
    from harness.experiments.r3.tools import ToolLayer
    from harness.experiments.r3.working_index import WorkingIndex
    work, shadow = os.path.join(scratch, "lk-work"), os.path.join(scratch, "lk-shadow")
    for d in (work, shadow):
        shutil.rmtree(d, ignore_errors=True)
    _git(clone, "worktree", "prune")
    _git(clone, "worktree", "add", "-q", "--detach", work, task["parent"], check=True)
    out = {}
    wi = layer = None
    try:
        apply_patch(work, task["start_patch"])
        env = make_env(clone, task["parent"], work, cache)
        env.setup()
        t0 = time.time()
        shared = SharedTools(work, env, task["visible_tests"], TOKENIZER if os.path.exists(TOKENIZER or "") else None,
                             explicit=True)
        answer = shared._run_tests(None)
        out["visible_tests_seconds"] = round(time.time() - t0, 1)
        out.update(_rss_of_index(work))
        wi = WorkingIndex(work, shadow, incremental=True, lazy_tags=True)
        layer = ToolLayer(wi, TOKENIZER if os.path.exists(TOKENIZER or "") else None, lazy_install=True)
        layer.task_query = task["prompt"]
        block, rec = layer.task_packet()
        failure = layer.failure_packet(answer)
        corpus = layer._packet_corpus()
        out["task_packet_files"] = rec["files"]
        out["failure_packet_files"] = layer.packet_log[-1]["files"] if failure else []
        out["failure_slice_files"] = layer.packet_log[-1].get("slice_files", 0) if failure else 0
        out["run_tests_has_traceback"] = bool(re.search(r'File "|\.py:\d+', answer))
        from harness.experiments.r4.name_hints import classify
        out["run_tests_name_hint"] = classify(answer, task["gold_functions"], task["gold_files"])["label"]
        fix = [a for a in fix_lines(clone, inst) if a not in start_lines(task)]
        msg = message_lines(clone, inst) + [_git(clone, "log", "-1", "--format=%s", inst["commit"]).stdout.strip()]
        corpus_text = "\n".join(t for f, t in corpus.docs.items() if corpus.allowed(f))   # what a packet can show
        hits = {}
        for name, text in (("prompt", task["prompt"]), ("run_tests", answer), ("task_packet", block),
                           ("failure_packet", failure), ("corpus", corpus_text)):
            hits[name] = {"fix_lines": [a for a in fix if a in text][:5],
                          "message_lines": [m for m in msg if m and m in text][:5]}
        out["fix_lines_checked"] = len(fix)
        out["message_lines_checked"] = len(msg)
        out["hits"] = hits
        ancestor = _git(work, "merge-base", "--is-ancestor", inst["commit"], "HEAD").returncode == 0
        out["fix_commit_in_history"] = ancestor
        out["leak_free"] = (not ancestor and all(not h["fix_lines"] and not h["message_lines"]
                                                 for h in hits.values()))
    except Exception as exc:  # noqa: BLE001 - recorded
        out["error"] = f"{type(exc).__name__}: {exc}"[:500]
        out["leak_free"] = False
    finally:
        for x in (layer, wi):
            try:
                x and x.close()
            except Exception:  # noqa: BLE001
                pass
        _git(clone, "worktree", "remove", "--force", work)
        shutil.rmtree(work, ignore_errors=True)
        shutil.rmtree(shadow, ignore_errors=True)
    return out


def done_gate_check(task: dict, clone: str, cache: str, scratch: str) -> dict:
    from harness.experiments.r3.gate import reset_to, set_files_to
    from harness.experiments.r3.runner import apply_patch, snapshot_tree
    from harness.experiments.r3.shared_tools import make_env
    from harness.experiments.r4.done_gate import DoneGate
    work = os.path.join(scratch, "dg-work")
    shutil.rmtree(work, ignore_errors=True)
    _git(clone, "worktree", "prune")
    _git(clone, "worktree", "add", "-q", "--detach", work, task["parent"], check=True)
    try:
        env = make_env(clone, task["parent"], work, cache)
        env.setup()
        apply_patch(work, task["start_patch"])
        start_tree = snapshot_tree(work)
        empty = DoneGate(task, work, env, start_tree).check()
        set_files_to(work, task["commit"], task["gold_files"])
        gold = DoneGate(task, work, env, start_tree).check()
        reset_to(work, task["parent"])
        return {"gold": bool(gold[0]), "empty": bool(empty[0]), "gold_message": "" if gold[0] else gold[1][:400]}
    except Exception as exc:  # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {exc}"[:400]}
    finally:
        _git(clone, "worktree", "remove", "--force", work)
        shutil.rmtree(work, ignore_errors=True)


def accept(rec: dict, max_start_seconds: float | None) -> tuple[bool, str]:
    """v2's acceptance (docs/r4/phase3/BUGFIX_TASKS_V2.md): the v1 checks, leakage re-filtered, and the start cutoff."""
    if not rec.get("passed"):
        return False, "gate: " + (rec.get("reason") or "")[:120]
    g = rec.get("gate_check") or {}
    if g.get("error") or not g.get("gold") or g.get("empty"):
        return False, "done gate: " + str(g)[:120]
    lk = refilter(rec)
    if lk.get("error"):
        return False, "leakage check error: " + lk["error"][:100]
    if not lk.get("leak_free"):
        return False, "leakage"
    secs = lk.get("visible_tests_seconds")
    if max_start_seconds is not None and (secs is None or secs > max_start_seconds):
        return False, f"start run_tests {secs} s > {max_start_seconds} s"
    return True, "accepted"


def start_precheck(task: dict, clone: str, cache: str, scratch: str, cutoff: float) -> dict:
    """v2: one run of the visible test files on the start state, each capped at `cutoff` + 30 s, before the full gate
    (which runs them 3 times). A start state slower than the cutoff is rejected here, cheaply."""
    from harness.experiments.r3 import pybuild
    from harness.experiments.r3.runner import apply_patch
    from harness.experiments.r3.shared_tools import make_env
    work = os.path.join(scratch, "pre-work")
    shutil.rmtree(work, ignore_errors=True)
    _git(clone, "worktree", "prune")
    _git(clone, "worktree", "add", "-q", "--detach", work, task["parent"], check=True)
    saved = pybuild.TEST_TIMEOUT
    try:
        apply_patch(work, task["start_patch"])
        env = make_env(clone, task["parent"], work, cache)
        try:
            env.setup()
        except Exception as exc:  # noqa: BLE001
            return {"ok": False, "reason": f"setup: {type(exc).__name__}: {str(exc)[:200]}"}
        pybuild.TEST_TIMEOUT = int(cutoff) + 30
        t0 = time.time()
        files = [f for f in task["test_files"] if os.path.isfile(os.path.join(work, f))]
        for f in files:
            env.run_test(f)
        secs = round(time.time() - t0, 1)
        return {"ok": secs <= cutoff, "seconds": secs, "files": files,
                "reason": "" if secs <= cutoff else f"start run_tests {secs} s > {cutoff} s (pre-check)"}
    finally:
        pybuild.TEST_TIMEOUT = saved
        _git(clone, "worktree", "remove", "--force", work)
        shutil.rmtree(work, ignore_errors=True)


def build_one(job: tuple) -> dict:
    clones, inst, cache, scratch = job[:4]
    from harness.experiments.r3.gate import gate_one
    clone = os.path.join(clones, inst["repo"])
    scratch = os.path.join(scratch, task_id(inst))
    os.makedirs(scratch, exist_ok=True)
    tests = inst["test_files"]
    start_patch = _git(clone, "diff", "--no-renames", "--binary", inst["parent"], inst["commit"], "--", *tests).stdout
    cand = {"family": "bugfix", "repo": inst["repo"], "language": "python", "commit": inst["commit"],
            "parent": inst["parent"], "start_patch": start_patch, "after_index_patch": None, "hidden_patch": None,
            "start_files": [], "start_functions": [], "test_files": tests}
    t0 = time.time()
    cutoff = job[5] if len(job) > 5 else None
    if cutoff is not None:
        pre = start_precheck(cand, clone, cache, scratch, cutoff)
        if not pre["ok"]:
            shutil.rmtree(scratch, ignore_errors=True)
            return {"id": task_id(inst), "repo": inst["repo"], "commit": inst["commit"], "passed": False,
                    "reason": pre["reason"], "precheck": pre, "total_seconds": round(time.time() - t0, 1)}
    rec = gate_one(cand, clone, cache, scratch)
    rec["id"] = task_id(inst)
    if not rec.get("passed"):
        return rec
    task = rec.pop("task")
    task.update(id=task_id(inst), visible_tests=list(rec["test_files_run"]), tests_run=list(rec["test_files_run"]),
                prompt=prompt_for(task["fail_to_pass"]), done_gate=True, explicit_tools=True,
                restore_scored_tests=True, env=rec.get("env"),
                gold_patch_sha=hashlib.sha256(_git(clone, "diff", inst["parent"], inst["commit"]).stdout.encode())
                .hexdigest())
    task["test_files"] = sorted(set(tests) | set(rec["test_files_run"]))
    rec["gate_check"] = task["gate_check"] = done_gate_check(task, clone, cache, scratch)
    rec["leakage"] = leakage(task, clone, inst, cache, scratch)
    from harness.experiments.r4.name_hints import classify
    hint = classify(task["prompt"], task["gold_functions"], task["gold_files"])
    rec["name_hint"] = hint
    if len(job) > 4:                                # v2: per-task metadata the study stratifies by
        lk = refilter({**rec, "task": task})
        task["v2_meta"] = {"name_hint": hint["label"], "run_tests_name_hint": lk.get("run_tests_name_hint"),
                           "start_run_tests_seconds": lk.get("visible_tests_seconds"),
                           "traceback_in_first_run_tests": lk.get("run_tests_has_traceback"),
                           "failure_packet_slice_files": lk.get("failure_slice_files"),
                           "index_peak_rss_mb": lk.get("index_peak_rss_mb"),
                           "n_fail_to_pass": rec.get("n_f2p"), "n_pass_to_pass": rec.get("n_p2p")}
    rec["task"] = task
    rec["subject"] = _git(clone, "log", "-1", "--format=%s", inst["commit"]).stdout.strip()
    rec["total_seconds"] = round(time.time() - t0, 1)
    shutil.rmtree(scratch, ignore_errors=True)
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clones")
    ap.add_argument("instances")
    ap.add_argument("suites")
    ap.add_argument("out_dir")
    ap.add_argument("--cache", required=True)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--only")
    ap.add_argument("--candidates", help="v2: mined candidates (bugfix_mine_v2.py) instead of the suites filter")
    ap.add_argument("--out-name", default="tasks_bugfix_v1.json")
    ap.add_argument("--max-start-seconds", type=float, default=None, help="v2: the start run_tests cutoff")
    ap.add_argument("--finalize", action="store_true", help="write the task file from gate.jsonl without gating more")
    ap.add_argument("--cap-per-repo", type=int, default=None,
                    help="v2: keep at most N accepted tasks per repository, newest first")
    a = ap.parse_args(argv)
    os.makedirs(a.out_dir, exist_ok=True)
    gradable = {(r["repo"], r["commit"]) for r in map(json.loads, open(a.suites))
                if r.get("track") == "bugfix" and r.get("gradable")}
    insts = [i for i in map(json.loads, open(a.instances)) if (i["repo"], i["commit"]) in gradable]
    if a.candidates:
        insts = [json.loads(x) for x in open(a.candidates)]
    if a.only:
        insts = [i for i in insts if i["repo"] == a.only or i["commit"].startswith(a.only)]
    log = os.path.join(a.out_dir, "gate.jsonl")
    done = {r["id"]: r for r in map(json.loads, open(log))} if os.path.exists(log) else {}
    if a.candidates:                                 # v2: round-robin over repositories, newest first in each
        by_repo: dict[str, list] = {}
        for i in insts:
            by_repo.setdefault(i["repo"], []).append(i)
        insts = [r[k] for k in range(max(map(len, by_repo.values()), default=0)) for r in by_repo.values()
                 if k < len(r)]
    jobs = [(os.path.abspath(a.clones), i, os.path.abspath(a.cache), os.path.abspath(a.scratch))
            + ((True, a.max_start_seconds) if a.candidates else ()) for i in insts if task_id(i) not in done]
    from multiprocessing import Pool
    with Pool(a.jobs, maxtasksperchild=1) as pool, open(log, "a") as fh:
        jobs = [] if a.finalize else jobs
        for rec in pool.imap_unordered(build_one, jobs):
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            done[rec["id"]] = rec
            print(rec["id"], rec.get("passed"), rec.get("reason", "")[:80],
                  (rec.get("leakage") or {}).get("leak_free"), flush=True)
    order = [task_id(i) for i in insts]
    if a.candidates:                                 # v2: the acceptance rule, with the reason for every rejection
        verdicts = {k: accept(done[k], a.max_start_seconds) for k in order if k in done}
        kept: dict[str, int] = {}
        for k in order:                              # `order` is newest first within each repository
            if k in verdicts and verdicts[k][0]:
                repo = done[k]["repo"]
                if a.cap_per_repo is not None and kept.get(repo, 0) >= a.cap_per_repo:
                    verdicts[k] = (False, f"accepted, over the cap of {a.cap_per_repo} per repository (reserve)")
                    continue
                kept[repo] = kept.get(repo, 0) + 1
        tasks = [done[k]["task"] for k in order if k in verdicts and verdicts[k][0]]
        json.dump({k: v[1] for k, v in verdicts.items()}, open(os.path.join(a.out_dir, "verdicts.json"), "w"), indent=1)
    else:
        tasks = [done[k]["task"] for k in order if k in done and done[k].get("passed")]
    blob = json.dumps(tasks, sort_keys=True).encode()
    json.dump({"tasks": tasks, "task_list_sha256": hashlib.sha256(blob).hexdigest(),
               "source": "harness/experiments/r4/bugfix_tasks.py"}, open(os.path.join(a.out_dir, a.out_name), "w"),
              indent=1)
    json.dump({k: done[k].get("subject") for k in order if k in done},
              open(os.path.join(a.out_dir, "provenance.json"), "w"), indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
