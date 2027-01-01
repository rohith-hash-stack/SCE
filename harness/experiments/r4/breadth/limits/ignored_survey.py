"""Limitation 1 (and 4's environment record): for each distinct (repository, parent) of the 32 tasks, build the start
state as the runner does, then list the files git does not track, outside the harness's `.r3-*`:
- `ignored` (left out of the recorded trees) and `untracked` (in them), right after the environment's set-up;
- the same after one visible test file has run (tests can leave files behind);
and record the environment: Python version, install strategy, `uv pip freeze` and its sha256."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile

from harness.experiments.r3.runner import apply_patch
from harness.experiments.r3.shared_tools import make_env

tasks_path, cache, out = sys.argv[1], sys.argv[2], sys.argv[3]
clones = dict(a.split("=", 1) for a in sys.argv[4:])
tasks = json.load(open(tasks_path))["tasks"]
starts = {}
for t in tasks:
    starts.setdefault((t["repo"], t["parent"]), []).append(t)


def status(work):
    r = subprocess.run(["git", "status", "--porcelain", "--ignored", "--untracked-files=all"], cwd=work,
                       capture_output=True, text=True).stdout.splitlines()
    ign = sorted(x[3:] for x in r if x.startswith("!! ") and not x[3:].strip("\"").startswith(".r3-"))
    unt = sorted(x[3:] for x in r if x.startswith("?? ") and not x[3:].strip("\"").startswith(".r3-"))
    return ign, unt


def summarise(paths):
    """Top-level groups (first two path parts) with counts, so a thousand __pycache__ files read as one line."""
    groups = {}
    for p in paths:
        parts = p.split("/")
        key = "/".join(parts[:2]) if len(parts) > 2 else p
        if "__pycache__" in parts:
            key = "**/__pycache__/"
        groups[key] = groups.get(key, 0) + 1
    return dict(sorted(groups.items()))


rows = []
for (repo, parent), ts in sorted(starts.items()):
    clone = os.path.abspath(clones[repo])
    tmp = tempfile.mkdtemp(prefix="ign_")
    work = os.path.join(tmp, "w")
    row = {"repo": repo, "parent": parent, "tasks": [t["id"] for t in ts]}
    try:
        subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, parent], check=True,
                       capture_output=True)
        apply_patch(work, ts[0].get("start_patch"))
        env = make_env(clone, parent, work, cache)
        env.setup()
        apply_patch(work, ts[0].get("after_index_patch"))
        ign, unt = status(work)
        row.update(python=getattr(env, "python_version", None), strategy=getattr(env, "strategy", None),
                   after_setup={"ignored": summarise(ign), "untracked": unt})
        free = subprocess.run(["uv", "pip", "freeze", "-p", env.py], cwd=work, capture_output=True, text=True).stdout
        free = "\n".join(ln for ln in free.splitlines() if not ln.startswith("-e "))   # the checkout itself
        row["freeze_sha256"] = hashlib.sha256(free.encode()).hexdigest()
        row["packages"] = len(free.splitlines())
        vt = ts[0].get("visible_tests") or []
        if vt:
            env.run_test(vt[0])
            ign2, unt2 = status(work)
            row["after_one_test_file"] = {"test_file": vt[0], "new_ignored": summarise(sorted(set(ign2) - set(ign))),
                                          "new_untracked": sorted(set(unt2) - set(unt))}
        open(os.path.join(out, f"freeze_{repo}_{parent[:10]}.txt"), "w").write(free)
    except Exception as exc:
        row["error"] = f"{type(exc).__name__}: {exc}"[:500]
    finally:
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
        subprocess.run(["git", "-C", clone, "worktree", "prune"], capture_output=True)
        subprocess.run(["rm", "-rf", tmp])
    rows.append(row)
    print(json.dumps(row), flush=True)
