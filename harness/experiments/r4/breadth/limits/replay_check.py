"""Limitation 2's check: does the transcript's edit sequence, replayed through the real tool, reach the recorded final
tree? For every record in OUT/final_state: rebuild the start state; apply each recorded edit_file call (not those the
gateway blocked, which never ran) through SharedTools with the run's flags; compare each edit's reply with the
transcript's recorded head, and the end state's tree with the recorded final tree."""
import json
import os
import subprocess
import sys
import tempfile

from harness.experiments.r3.runner import TOKENIZER, snapshot_tree
from harness.experiments.r3.shared_tools import SharedTools

out, tasks_path = sys.argv[1], sys.argv[2]
clones = dict(a.split("=", 1) for a in sys.argv[3:])
tasks = {t["id"]: t for t in json.load(open(tasks_path))["tasks"]}
d = os.path.join(out, "final_state")
rows = []
for name in sorted(os.listdir(d)):
    if not name.endswith(".final.json"):
        continue
    rec = json.load(open(os.path.join(d, name)))
    task = tasks[rec["task"]]
    clone = os.path.abspath(clones[task["repo"]])
    tmp = tempfile.mkdtemp(prefix="replay_")
    work = os.path.join(tmp, "w")
    try:
        subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, rec["parent"]], check=True,
                       capture_output=True)
        sp = open(os.path.join(d, rec["start_patch"]["file"]), "rb").read()
        if sp:
            subprocess.run(["git", "apply", "--binary", "-"], cwd=work, input=sp, check=True, capture_output=True)
        start_ok = snapshot_tree(work) == rec["start_tree"]
        # the flags of the runs being checked: phase2_dryrun passes feedback=True, guards and edit_fix as given
        shared = SharedTools(work, None, task.get("visible_tests", []), TOKENIZER,
                             explicit=bool(task.get("explicit_tools")), expected={}, feedback=True, guards=True,
                             edit_fix=True)
        turns = [json.loads(x) for x in open(os.path.join(out, rec["run"] + ".jsonl"))]
        edits = blocked = 0
        mismatch = []
        for t in turns:
            if t.get("tool") != "edit_file":
                continue
            if t.get("gateway_blocked"):
                blocked += 1
                continue
            args = {k: v for k, v in (t.get("args") or {}).items() if k != "confirm"}
            reply = shared.call("edit_file", **args)
            edits += 1
            head = t.get("output_head", "")
            n = min(len(reply), len(head))
            if t.get("loop_refused"):          # executed, but its reply was replaced: nothing to compare
                continue
            if reply[:n] != head[:n]:
                mismatch.append(t["turn"])
        final_ok = snapshot_tree(work) == rec["final_tree"]
        rows.append({"run": rec["run"], "edits_replayed": edits, "edits_blocked": blocked, "start_ok": start_ok,
                     "replies_match": not mismatch, "mismatched_turns": mismatch, "final_tree_ok": final_ok})
    finally:
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
        subprocess.run(["rm", "-rf", tmp])
    print(json.dumps(rows[-1]), flush=True)
ok = sum(r["start_ok"] and r["replies_match"] and r["final_tree_ok"] for r in rows)
print(f"{ok} of {len(rows)} transcripts replay to their recorded final trees, every edit reply matching")
