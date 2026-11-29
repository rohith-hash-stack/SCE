"""Limitations 2 and 4 on real model runs: Phase 3b's BASELINE_LSP and PRISM_GW_C runs (Kaggle, 2026-11-26/27).

Per run, as the runner builds a run: a worktree at `parent`, the start patch, the environment set up here, the
after-index patch, the start tree. Then every edit_file call of the transcript that the gateway did not block, through
SharedTools with Phase 3b's flags (feedback and guards on, edit-fix off). Compared:
- each edit's reply with the transcript's recorded head (300 characters);
- the files the replay changed with the score file's `agent_files` (Phase 3b recorded no tree);
- the runner's `score` on the replayed state with the score file's `score`: `resolved`, the outcome, and each test's
  status (fail-to-pass and pass-to-pass), so a difference can be traced to its tests.
"""
import glob
import json
import os
import subprocess
import sys
import tempfile

from harness.experiments.r3.runner import TOKENIZER, apply_patch, outcome, score, snapshot_tree
from harness.experiments.r3.shared_tools import SharedTools, make_env

results_glob, tasks_path, cache = sys.argv[1], sys.argv[2], sys.argv[3]
clones = dict(a.split("=", 1) for a in sys.argv[4:])
tasks = {t["id"]: t for t in json.load(open(tasks_path))["tasks"]}
ARMS = ("BASELINE_LSP", "PRISM_GW_C")
for sc_path in sorted(glob.glob(os.path.join(results_glob, "*.score.json"))):
    s = json.load(open(sc_path))
    if s["version"] not in ARMS or s["task"] not in tasks:
        continue
    task = tasks[s["task"]]
    clone = os.path.abspath(clones[task["repo"]])
    tmp = tempfile.mkdtemp(prefix="p3brs_")
    work = os.path.join(tmp, "w")
    row = {"run": s["run"], "original_outcome": s.get("outcome"),
           "original_resolved": (s.get("score") or {}).get("resolved")}
    try:
        subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, task["parent"]], check=True,
                       capture_output=True)
        apply_patch(work, task.get("start_patch"))
        env = make_env(clone, task["parent"], work, cache)
        env.setup()
        apply_patch(work, task.get("after_index_patch"))
        start = snapshot_tree(work)
        shared = SharedTools(work, env, task.get("visible_tests", []), TOKENIZER,
                             explicit=bool(task.get("explicit_tools")), expected={}, feedback=True, guards=True,
                             edit_fix=False)
        turns = [json.loads(x) for x in open(sc_path[:-len(".score.json")] + ".jsonl")]
        n = blocked = 0
        mismatch = []
        for t in turns:
            if t.get("tool") != "edit_file":
                continue
            if t.get("gateway_blocked"):
                blocked += 1
                continue
            reply = shared.call("edit_file", **{k: v for k, v in (t.get("args") or {}).items() if k != "confirm"})
            n += 1
            head = t.get("output_head", "")
            k = min(len(reply), len(head))
            if not t.get("loop_refused") and reply[:k] != head[:k]:
                mismatch.append(t["turn"])
        final = snapshot_tree(work)
        files = sorted(f for f in subprocess.run(["git", "diff", "--name-only", "--no-renames", start, final],
                                                 cwd=work, capture_output=True, text=True).stdout.split("\n") if f)
        row.update(edits=n, blocked=blocked, replies_match=not mismatch, mismatched_turns=mismatch,
                   files_equal=files == (s.get("score") or {}).get("agent_files"))
        if not row["files_equal"]:
            row["files_replayed"], row["files_original"] = files, (s.get("score") or {}).get("agent_files")
        again = score(task, work, env, start)
        orig = s.get("score") or {}
        row.update(resolved=again.get("resolved"), resolved_equal=again.get("resolved") == orig.get("resolved"),
                   outcome_equal=outcome({**s, "score": again}) == s.get("outcome"), score_equal=again == orig)
        ot, nt = orig.get("tests") or {}, again.get("tests") or {}
        row["tests_differing"] = sorted(t for t in set(ot) | set(nt) if ot.get(t) != nt.get(t))[:20]
        if not row["score_equal"]:
            row["score_fields_differing"] = sorted(k for k in set(again) | set(orig) if again.get(k) != orig.get(k))
    except Exception as exc:
        row["error"] = f"{type(exc).__name__}: {exc}"[:500]
    finally:
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
        subprocess.run(["git", "-C", clone, "worktree", "prune"], capture_output=True)
        subprocess.run(["rm", "-rf", tmp])
    print(json.dumps(row), flush=True)
