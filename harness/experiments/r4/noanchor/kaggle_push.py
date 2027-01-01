"""Pushing a results folder from a Kaggle cell to the results branch (`git`), one folder at a time, so a cell can save
two outputs separately (the re-smoke cell: `phase_b/env_check2/` right after the re-check, then `phase_b/smoke2/`).

`push_dir` checks out the branch tip in a separate worktree, replaces only `results_path` there with `local_dir`,
commits and pushes, retrying on a moving tip; `restore_dir` copies a pushed folder back (resume). The same steps as the
earlier cells' inline `push_results`.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import time


def _git(args, cwd, env=None, check=True):
    return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=check)


def push_dir(sce_dir: str, push_wt: str, branch: str, local_dir: str, results_path: str, message: str,
             env: dict | None = None, attempts: int = 10, log=print, ignore=("*.sqlite", "*.tmp")) -> bool:
    for attempt in range(attempts):
        _git(["fetch", "-q", "origin", branch], sce_dir, env, check=False)
        _git(["checkout", "-q", "--detach", f"origin/{branch}"], push_wt, env)
        dst = os.path.join(push_wt, results_path)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(local_dir, dst, ignore=shutil.ignore_patterns(*ignore))
        _git(["add", "-f", results_path], push_wt, env)
        if _git(["diff", "--cached", "--quiet"], push_wt, env, check=False).returncode == 0:
            log(f"[push] {results_path}: nothing new")
            return True
        _git(["-c", "user.email=kaggle@local", "-c", "user.name=Kaggle", "commit", "-q", "-m", message], push_wt, env)
        r = _git(["push", "-q", "origin", f"HEAD:{branch}"], push_wt, env, check=False)
        if r.returncode == 0:
            log(f"[push] {results_path}: ok")
            return True
        log(f"[push] {results_path}: exit {r.returncode}")
        time.sleep(min(2 ** (attempt + 1), 60))
    log(f"[push] {results_path}: FAILED - the results are still in {local_dir}")
    return False


def restore_dir(sce_dir: str, branch: str, results_path: str, env: dict | None = None) -> bool:
    """The pushed `results_path` of the branch tip, extracted into `sce_dir` (True if it exists there)."""
    if _git(["cat-file", "-e", f"origin/{branch}:{results_path}"], sce_dir, env, check=False).returncode != 0:
        return False
    subprocess.run(f"git archive origin/{branch} {results_path} | tar -x -C {sce_dir}", shell=True, cwd=sce_dir,
                   env=env, check=True)
    return True
