"""Phase B v2 (NO_ANCHOR_DESIGN.md §16.13): a pinned CPython 3.11 for exactly the three bug-fix tasks the pool gated on
3.11, beside R4's 3.12.13 runtime (`r4/pyruntime.py`, unchanged). Fail-closed in the same way, in its own folder.

The three tasks (`TASKS_311`) are old rich / werkzeug revisions whose build back-end (an old `poetry-core`) imports
`six.moves` and fails on Python 3.12; their task records say `python_version: 3.11`, and the pool gated them on this
container's CPython 3.11.18. Every other task stays strictly on 3.12.13.

How: `install_dir` holds only CPython `PYTHON` (`uv python install 3.11.18`, the one step that may download). A run of one
of the three tasks gets `UV_PYTHON_INSTALL_DIR` = this folder (`env_for`); every other run keeps R4's 3.12.13-only
folder. pybuild asks for 3.12 first: here that is refused, so it takes 3.11 (its second choice), the pinned one.

Verified, not assumed (`verify`): uv's version is R4's pinned one; the folder holds only CPython 3.11.18; a probe `uv venv
-p 3.11` gives 3.11.18 whose executable is inside the folder; `-p 3.12`, `-p 3.13`, `-p 3.10` and `-p 3.11.17` are
refused; `sys.version` and the binary's sha256 are recorded.

    python -B -m harness.experiments.r4.noanchor.pyruntime311 DIR [--out RUNTIME.json]
"""
from __future__ import annotations

import json
import os
import sys
import tempfile

from harness.experiments.r4 import pyruntime as R4

PYTHON = "3.11.18"
REQUEST = "3.11"
REFUSED = ("3.12", "3.13", "3.10", "3.11.17")
TASKS_311 = ("bf-rich-5a999f49", "bf-rich-f7aa3fb7", "bf-werkzeug-eef696b1")


def install(install_dir: str, base: dict | None = None) -> None:
    env = R4.child_env(install_dir, base)
    env.pop("UV_PYTHON_DOWNLOADS")
    os.makedirs(install_dir, exist_ok=True)
    rc, out = R4._run(["uv", "python", "install", PYTHON], env)
    if rc != 0:
        raise RuntimeError(f"uv python install {PYTHON} failed: {out[-800:]}")


def verify(install_dir: str, base: dict | None = None) -> dict:
    env = R4.child_env(install_dir, base)
    root = os.path.realpath(install_dir)
    rec = {"python_pinned": PYTHON, "uv_pinned": R4.UV, "install_dir": root, "tasks": list(TASKS_311)}
    problems = []
    rc, out = R4._run(["uv", "--version"], env, stdout_only=True)
    rec["uv"] = out
    if rc != 0 or out.split()[1:2] != [R4.UV]:
        problems.append(f"uv: expected {R4.UV}, got {out!r}")
    entries = sorted(d for d in os.listdir(root) if d.startswith("cpython-")) if os.path.isdir(root) else []
    installed = [d for d in entries if not os.path.islink(os.path.join(root, d))]
    rec["installed"] = installed
    if len(installed) != 1 or not installed[0].startswith(f"cpython-{PYTHON}-"):
        problems.append(f"install dir: expected only cpython-{PYTHON}-*, found {installed}")
    with tempfile.TemporaryDirectory() as tmp:
        venv = os.path.join(tmp, "probe")
        rc, out = R4._run(["uv", "venv", "-q", "-p", REQUEST, venv], env)
        if rc != 0:
            problems.append(f"uv venv -p {REQUEST} failed: {out[-400:]}")
        else:
            rc, out = R4._run([os.path.join(venv, "bin", "python"), "-c", R4.PROBE], env, stdout_only=True)
            got = json.loads(out) if rc == 0 else {}
            rec.update(python_version=got.get("version"), sys_version=got.get("sys_version"),
                       python_executable=got.get("base"))
            if got.get("version") != PYTHON:
                problems.append(f"Python: expected {PYTHON}, got {got.get('version')!r}")
            if not str(got.get("base", "")).startswith(root + os.sep):
                problems.append(f"interpreter: expected inside {root}, got {got.get('base')!r}")
            else:
                rec["python_executable_sha256"] = R4._sha(got["base"])
        refused = {}
        for req in REFUSED:
            rc, _out = R4._run(["uv", "venv", "-q", "-p", req, os.path.join(tmp, "r" + req)], env)
            refused[req] = rc != 0
            if rc == 0:
                problems.append(f"uv venv -p {req} was accepted: only {PYTHON} may be selectable")
        rec["refused"] = refused
    rec["ok"], rec["problems"] = not problems, problems
    if problems:
        raise RuntimeError("the Python 3.11 runtime is not the pinned one: " + "; ".join(problems))
    return rec


def prepare(install_dir: str, base: dict | None = None) -> dict:
    install(install_dir, base)
    return verify(install_dir, base)


def env_for(task_id: str, env_312: dict, dir_311: str | None) -> dict:
    """The environment a task's run inherits: the 3.11 folder for the three tasks, R4's 3.12.13 one for every other."""
    if task_id not in TASKS_311:
        return env_312
    if not dir_311:
        raise RuntimeError(f"{task_id} needs the pinned CPython {PYTHON} (pyruntime311.prepare)")
    return dict(env_312, UV_PYTHON_INSTALL_DIR=os.path.abspath(dir_311))


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    out = argv[argv.index("--out") + 1] if "--out" in argv else None
    rec = prepare(argv[0])
    if out:
        json.dump(rec, open(out, "w"), indent=1)
    print(json.dumps(rec, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
