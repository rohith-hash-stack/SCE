"""Which benchmark instances have a runnable, discriminating test suite (docs/r4/phase3/STUDY_PLAN.md): the commit's
own tests must fail on the parent's source and pass on the commit's. Local only; no model.

    python -B -m harness.experiments.task_general.suites CLONES_DIR INSTANCES.jsonl OUT.jsonl \
        --cache UV_CACHE_PARENT --scratch DIR [--parent-from TB.jsonl] [--jobs N]

Per instance with test files (`bugfix`: the test functions the commit added or changed, `-k`; `feature`: the commit's
test files whole; `field` instances have no test files and are reported as such):
- **commit side:** a worktree at the commit, its environment (`r3/pybuild.py` `PyEnv`, as `tracebacks.py`), pytest on
  the test files: `passes` when it exits 0 with at least one test run;
- **parent side:** the parent's source with the commit's test files over it (`tracebacks.py`'s run; `--parent-from`
  reuses its records for `bugfix`): `fails` when a test fails or collection errors.

`gradable` = environment built on both sides, fails on the parent, passes on the commit."""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
from multiprocessing import Pool


def _pytest(env, work, files, names, timeout):
    from harness.experiments.r3.jsbuild import _run
    cmd = [env.py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no:randomly", "-o",
           f"addopts={env._addopts()}", "--tb=line", "-rf", *files]
    if names:
        cmd += ["-k", " or ".join(names)]
    rc, out, secs = _run(cmd, work, env.env, timeout)
    m = re.search(r"(\d+) passed", out)
    failed = len(re.findall(r"^(FAILED|ERROR) ", out, re.M))
    return {"rc": rc, "passed": int(m.group(1)) if m else 0, "failed": failed, "seconds": round(secs, 1),
            "tail": out[-800:]}


def _side(clone, inst, rev, cache, scratch, tests_from=None):
    from harness.experiments.r3.jsbuild import SetupError
    from harness.experiments.r3.pybuild import TEST_TIMEOUT, PyEnv
    work = os.path.join(scratch, f"{inst['repo']}-{inst['commit'][:10]}-{rev[:7]}")
    shutil.rmtree(work, ignore_errors=True)
    subprocess.run(["git", "-C", clone, "worktree", "prune"], capture_output=True)
    subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, rev], check=True, capture_output=True)
    try:
        env = PyEnv(clone, rev, work, cache)
        try:
            env.setup()
        except (SetupError, Exception) as exc:  # noqa: BLE001 - recorded, not fatal
            return {"env": False, "reason": f"{type(exc).__name__}: {exc}"[:400]}
        files = inst["test_files"]
        if tests_from:
            files = [f for f in files if subprocess.run(["git", "-C", work, "checkout", tests_from, "--", f],
                                                        capture_output=True).returncode == 0]
        files = [f for f in files if os.path.isfile(os.path.join(work, f))]
        names = sorted({n.rsplit(".", 1)[-1] for f in files for n in (inst.get("test_functions") or {}).get(f, [])})
        return {"env": True, "files": files, **_pytest(env, work, files, names, TEST_TIMEOUT)}
    finally:
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
        shutil.rmtree(work, ignore_errors=True)


def _one(job: tuple) -> dict:
    clones, inst, cache, scratch, parent_rec = job
    clone = os.path.join(clones, inst["repo"])
    rec = {"repo": inst["repo"], "commit": inst["commit"], "track": inst["track"]}
    if not inst.get("test_files"):
        rec.update(gradable=False, reason="no test files in the commit")
        return rec
    try:
        commit = _side(clone, inst, inst["commit"], cache, scratch)
        rec["commit_side"] = commit
        if parent_rec is not None:
            parent = {"env": parent_rec.get("status") != "no_env", "from": "tracebacks.jsonl",
                      "status": parent_rec.get("status")}
            parent_fails = parent_rec.get("status") == "traceback"
        else:
            parent = _side(clone, inst, inst["parent"], cache, scratch, tests_from=inst["commit"])
            parent_fails = parent.get("env") and (parent.get("failed", 0) > 0 or parent.get("rc") in (1, 2))
        rec["parent_side"] = parent
        commit_passes = commit.get("env") and commit.get("rc") == 0 and commit.get("passed", 0) > 0
        rec.update(commit_passes=bool(commit_passes), parent_fails=bool(parent_fails),
                   gradable=bool(commit_passes and parent_fails and parent.get("env")))
    except Exception as exc:  # noqa: BLE001
        rec.update(gradable=False, error=f"{type(exc).__name__}: {exc}"[:400])
    return rec


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clones")
    ap.add_argument("instances")
    ap.add_argument("out")
    ap.add_argument("--cache", required=True)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--parent-from")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args(argv)
    insts = [json.loads(x) for x in open(a.instances)]
    prev = {}
    if a.parent_from:
        for x in open(a.parent_from):
            r = json.loads(x)
            prev[(r["repo"], r["commit"])] = r
    done = set()
    if os.path.exists(a.out):
        done = {(r["repo"], r["commit"]) for r in map(json.loads, open(a.out))}
    os.makedirs(a.scratch, exist_ok=True)
    jobs = [(os.path.abspath(a.clones), i, os.path.abspath(a.cache), os.path.abspath(a.scratch),
             prev.get((i["repo"], i["commit"])) if i["track"] == "bugfix" else None)
            for i in insts if (i["repo"], i["commit"]) not in done]
    with Pool(a.jobs, maxtasksperchild=1) as pool, open(a.out, "a") as fh:
        for rec in pool.imap_unordered(_one, jobs):
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            print(rec["repo"], rec["commit"][:10], rec["track"], rec.get("gradable"), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
