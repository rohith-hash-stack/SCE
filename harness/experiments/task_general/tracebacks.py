"""Real failing-test tracebacks for the `bugfix` track (docs/r4/phase2/PHASE2_VERIFY.md): for each instance, the
commit's own test files are run against the *parent's* source, so the tests the fix added fail the way a user's bug
report would, and their tracebacks become the anchors of the traceback-anchored backward slice.

    python -B -m harness.experiments.task_general.tracebacks CLONES_DIR INSTANCES.jsonl OUT.jsonl \
        --cache UV_CACHE_PARENT --scratch DIR [--jobs N]

Per `bugfix` instance:
1. a worktree of the clone at the parent commit; its Python environment from `harness/experiments/r3/pybuild.py`
   (`PyEnv`, the R3/R4 builder: uv, the revision's own requirements, resolved as of the commit's date);
2. the commit's versions of its test files checked out over the parent's (source files stay at the parent);
3. pytest on those files, restricted (`-k`) to the test functions the commit added or changed, `--tb=short`.

The record keeps pytest's output (the failure sections, capped), the failing test ids and the run's status. An
instance whose environment cannot be built, or whose tests do not fail at the parent, has no traceback: the slicer
then starts from the test's own source instead (stated per instance in the benchmark output). Deterministic up to
the tests themselves; nothing here is used by any arm at run time.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from multiprocessing import Pool

MAX_TEXT = 24_000


def _one(job: tuple) -> dict:
    from harness.experiments.r3.jsbuild import SetupError, _run
    from harness.experiments.r3.pybuild import TEST_TIMEOUT, PyEnv
    clones, inst, cache, scratch = job
    clone = os.path.join(clones, inst["repo"])
    work = os.path.join(scratch, f"{inst['repo']}-{inst['commit'][:10]}")
    rec = {"repo": inst["repo"], "commit": inst["commit"], "status": None}
    shutil.rmtree(work, ignore_errors=True)
    subprocess.run(["git", "-C", clone, "worktree", "prune"], capture_output=True)
    subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, inst["parent"]], check=True,
                   capture_output=True)
    try:
        env = PyEnv(clone, inst["parent"], work, cache)
        try:
            env.setup()
        except SetupError as exc:
            rec.update(status="no_env", reason=str(exc)[:600])
            return rec
        except Exception as exc:  # noqa: BLE001 - an environment that cannot be built is recorded, not fatal
            rec.update(status="no_env", reason=f"{type(exc).__name__}: {exc}"[:600])
            return rec
        files = [f for f in inst["test_files"] if subprocess.run(
            ["git", "-C", work, "checkout", inst["commit"], "--", f], capture_output=True).returncode == 0]
        names = sorted({n.rsplit(".", 1)[-1] for f in files for n in inst["test_functions"].get(f, [])})
        cmd = [env.py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no:randomly", "-o",
               f"addopts={env._addopts()}", "--tb=short", "-rf", *files]
        if names:
            cmd += ["-k", " or ".join(names)]
        rc, out, secs = _run(cmd, work, env.env, TEST_TIMEOUT)
        failed = [ln.split(" ", 2)[1] for ln in out.splitlines() if ln.startswith(("FAILED ", "ERROR "))
                  and len(ln.split(" ", 2)) > 1]
        rec.update(rc=rc, seconds=round(secs, 1), python=getattr(env, "python_version", None), failed=failed,
                   status="traceback" if failed or rc == 2 else "passes_at_parent" if rc == 0 else "other")
        start = out.find("= FAILURES =")
        if start < 0:
            start = out.find("= ERRORS =")
        rec["text"] = (out[start:] if start >= 0 else out)[:MAX_TEXT]
        return rec
    finally:
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
        shutil.rmtree(work, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("clones")
    ap.add_argument("instances")
    ap.add_argument("out")
    ap.add_argument("--cache", required=True)
    ap.add_argument("--scratch", required=True)
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args(argv)
    insts = [json.loads(x) for x in open(a.instances)]
    jobs = [(os.path.abspath(a.clones), i, os.path.abspath(a.cache), os.path.abspath(a.scratch))
            for i in insts if i["track"] == "bugfix"]
    os.makedirs(a.scratch, exist_ok=True)
    done = {}
    if os.path.exists(a.out):
        for x in open(a.out):
            r = json.loads(x)
            done[(r["repo"], r["commit"])] = r
    jobs = [j for j in jobs if (j[1]["repo"], j[1]["commit"]) not in done]
    with Pool(a.jobs, maxtasksperchild=1) as pool, open(a.out, "a") as fh:
        for rec in pool.imap_unordered(_one, jobs):
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            print(rec["repo"], rec["commit"][:10], rec["status"], len(rec.get("failed") or []), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
