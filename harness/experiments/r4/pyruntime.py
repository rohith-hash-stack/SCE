"""The breadth main study's Python interpreter: exactly CPython 3.12.13, installed and managed by uv, fail-closed.

    python -B -m harness.experiments.r4.pyruntime prepare DIR [--out RUNTIME.json]
    python -B -m harness.experiments.r4.pyruntime exec DIR [--out RUNTIME.json] -- COMMAND ...
    python -B -m harness.experiments.r4.pyruntime check-records OUT_DIR RUNTIME.json [RUN ...]

**Why** (2026-11-30, the user's Option 1): the environment builder (`r3/pybuild.py`) asks uv for `-p 3.12`, and uv
takes whichever 3.12 it finds first: a system interpreter when one is installed (Kaggle's and this container's
3.12.3), else a uv-managed one. The same task then runs on different interpreters on different machines, or even
within one session once a managed 3.12 appears. `bd-signature-01`'s pass-to-pass test
`test_body_part_reader_payload_write` passes on 3.12.13 and fails on 3.12.3 (a `unittest.mock` difference), so its
answer key resolved on 28 November and not on 30 November.

**How, without changing `pybuild.py`** (a dependency of the frozen quality evaluator, `QUALITY_FREEZE.json`): uv's own
interpreter discovery is restricted for every process the runs start, through the environment they inherit:
- `UV_PYTHON_INSTALL_DIR` = a directory of this study's own, holding only CPython 3.12.13 (`uv python install 3.12.13`,
  the one step that may download);
- `UV_MANAGED_PYTHON=1`: only uv-managed interpreters are ever selected; system interpreters are never considered;
- `UV_PYTHON_DOWNLOADS=never`: nothing else can be fetched during the runs;
- the variables that could steer discovery elsewhere (`UV_PYTHON`, `UV_SYSTEM_PYTHON`, `UV_NO_MANAGED_PYTHON`,
  `UV_PYTHON_PREFERENCE`) removed.
So `uv venv -p 3.12` (pybuild's first choice) resolves to the pinned interpreter, and every other request it can make
(3.11, 3.13, 3.10, a different 3.12 patch) fails: a run's environment set-up fails rather than use another Python.

**Verified, not assumed** (`verify`): uv's version is the pinned one; `uv python find 3.12` is the managed install;
a probe `uv venv -p 3.12` gives Python 3.12.13 whose real executable is inside DIR; `-p 3.12.3`, `-p 3.11`, `-p 3.13`
and `-p 3.10` are all refused; the interpreter's `sys.version` and its binary's sha256 are recorded. Any failure
raises `RuntimeError` with the expected and actual values; `exec` then starts nothing.

**Per run** (`check_records`): each run's environment record (`final_state/<run>.env.json`, `r4/final_state.py`) must
show Python 3.12.13, the managed interpreter's `sys.version` and, where recorded, its base executable inside DIR; the
main cell checks this after every block and stops the shard on any mismatch.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

PYTHON = "3.12.13"
UV = "0.13.10"                       # the uv the Kaggle pilot ran (its environment records); uv pins the build it fetches
REQUEST = "3.12"                     # what pybuild asks for first (PY_PREFERENCE[0])
REFUSED = ("3.12.3", "3.11", "3.13", "3.10")
PROBE = ("import json, os, platform, sys; print(json.dumps({'version': platform.python_version(), "
         "'sys_version': sys.version, 'base': os.path.realpath(sys._base_executable)}))")
CLEARED = ("UV_PYTHON", "UV_SYSTEM_PYTHON", "UV_NO_MANAGED_PYTHON", "UV_PYTHON_PREFERENCE", "UV_PYTHON_DOWNLOADS",
           "UV_MANAGED_PYTHON", "UV_PYTHON_INSTALL_DIR")


def child_env(install_dir: str, base: dict | None = None) -> dict:
    """The environment every run inherits: uv restricted to the managed interpreters in `install_dir`."""
    env = {k: v for k, v in (os.environ if base is None else base).items() if k not in CLEARED}
    env.update(UV_PYTHON_INSTALL_DIR=os.path.abspath(install_dir), UV_MANAGED_PYTHON="1", UV_PYTHON_DOWNLOADS="never")
    return env


def _run(cmd, env, cwd=None, stdout_only=False):
    """(exit status, output); `stdout_only` for output that is parsed (uv writes its warnings to stderr)."""
    r = subprocess.run(cmd, env=env, cwd=cwd, capture_output=True, text=True, timeout=900)
    out = r.stdout if stdout_only and r.returncode == 0 else r.stdout + r.stderr
    return r.returncode, out.strip()


def _sha(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def install(install_dir: str, base: dict | None = None) -> None:
    """`uv python install 3.12.13` into `install_dir` (downloads allowed for this step only)."""
    env = child_env(install_dir, base)
    env.pop("UV_PYTHON_DOWNLOADS")
    os.makedirs(install_dir, exist_ok=True)
    rc, out = _run(["uv", "python", "install", PYTHON], env)
    if rc != 0:
        raise RuntimeError(f"uv python install {PYTHON} failed: {out[-800:]}")


def verify(install_dir: str, base: dict | None = None) -> dict:
    """Every check above; the runtime record. Raises RuntimeError naming the expected and actual values."""
    env = child_env(install_dir, base)
    root = os.path.realpath(install_dir)
    rec = {"python_pinned": PYTHON, "uv_pinned": UV, "install_dir": root,
           "env": {k: env[k] for k in ("UV_PYTHON_INSTALL_DIR", "UV_MANAGED_PYTHON", "UV_PYTHON_DOWNLOADS")}}
    problems = []
    rc, out = _run(["uv", "--version"], env, stdout_only=True)
    rec["uv"] = out
    if rc != 0 or out.split()[1:2] != [UV]:
        problems.append(f"uv: expected {UV}, got {out!r}")
    # uv adds a minor-version link (cpython-3.12-...) to the install: allowed only if it resolves to the pinned one
    entries = sorted(d for d in os.listdir(root) if d.startswith("cpython-")) if os.path.isdir(root) else []
    installed = [d for d in entries if not os.path.islink(os.path.join(root, d))]
    links = {d: os.path.realpath(os.path.join(root, d)) for d in entries if d not in installed}
    rec["installed"], rec["links"] = installed, links
    if len(installed) != 1 or not installed[0].startswith(f"cpython-{PYTHON}-"):
        problems.append(f"install dir: expected only cpython-{PYTHON}-*, found {installed}")
    elif any(t != os.path.join(root, installed[0]) for t in links.values()):
        problems.append(f"install dir: a link not to cpython-{PYTHON}: {links}")
    rc, out = _run(["uv", "python", "find", REQUEST], env, stdout_only=True)
    rec["uv_python_find"] = out
    if rc != 0 or len(out.splitlines()) != 1 or not os.path.realpath(out).startswith(root + os.sep):
        problems.append(f"uv python find {REQUEST}: expected an interpreter inside {root}, got {out!r}")
    with tempfile.TemporaryDirectory() as tmp:
        venv = os.path.join(tmp, "probe")
        rc, out = _run(["uv", "venv", "-q", "-p", REQUEST, venv], env)
        if rc != 0:
            problems.append(f"uv venv -p {REQUEST} failed: {out[-400:]}")
        else:
            rc, out = _run([os.path.join(venv, "bin", "python"), "-c", PROBE], env, stdout_only=True)
            got = json.loads(out) if rc == 0 else {}
            rec.update(python_version=got.get("version"), sys_version=got.get("sys_version"),
                       python_executable=got.get("base"))
            if got.get("version") != PYTHON:
                problems.append(f"Python: expected {PYTHON}, got {got.get('version')!r} ({out[-300:]})")
            if not str(got.get("base", "")).startswith(root + os.sep):
                problems.append(f"interpreter: expected inside {root}, got {got.get('base')!r}")
            else:
                rec["python_executable_sha256"] = _sha(got["base"])
        refused = {}
        for req in REFUSED:
            d = os.path.join(tmp, "r" + req)
            rc, out = _run(["uv", "venv", "-q", "-p", req, d], env)
            refused[req] = rc != 0
            if rc == 0:
                problems.append(f"uv venv -p {req} was accepted: only {PYTHON} may be selectable")
        rec["refused"] = refused
    rec["ok"], rec["problems"] = not problems, problems
    if problems:
        raise RuntimeError("the Python runtime is not the pinned one: " + "; ".join(problems) +
                           f" [expected Python {PYTHON} managed by uv {UV} in {root}]")
    return rec


def prepare(install_dir: str, base: dict | None = None) -> dict:
    install(install_dir, base)
    return verify(install_dir, base)


def check_record(env_rec: dict, runtime: dict) -> list[str]:
    """One run's environment record against the verified runtime; the problems (none: an empty list)."""
    p = []
    if env_rec.get("python_executable_version") != PYTHON:
        p.append(f"Python {env_rec.get('python_executable_version')!r}, expected {PYTHON}")
    if env_rec.get("python") != runtime.get("sys_version"):
        p.append(f"sys.version {env_rec.get('python')!r}, expected {runtime.get('sys_version')!r}")
    base = env_rec.get("python_base_executable")
    if base is not None and base != runtime.get("python_executable"):
        p.append(f"interpreter {base!r}, expected {runtime.get('python_executable')!r}")
    return p


def check_records(out_dir: str, runtime: dict, runs: list[str] | None = None) -> dict:
    """The environment records in OUT_DIR/final_state/ (or only `runs`): {run: problems}, a missing record a problem."""
    d = os.path.join(out_dir, "final_state")
    names = runs if runs is not None else sorted(f[:-len(".env.json")] for f in os.listdir(d) if f.endswith(".env.json"))
    res = {}
    for r in names:
        path = os.path.join(d, f"{r}.env.json")
        if not os.path.exists(path):
            res[r] = ["no environment record"]
            continue
        try:
            rec = json.load(open(path))
        except (OSError, ValueError) as exc:
            res[r] = [f"unreadable environment record: {exc}"]
            continue
        res[r] = check_record(rec, runtime)
    return res


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(__doc__)
        return 2
    cmd = argv.pop(0)
    if cmd == "check-records":
        out_dir, rt = argv[0], json.load(open(argv[1]))
        res = check_records(out_dir, rt, argv[2:] or None)
        bad = {k: v for k, v in res.items() if v}
        print(json.dumps({"checked": len(res), "mismatches": bad}, indent=1))
        return 1 if bad else 0
    rest = argv[argv.index("--") + 1:] if "--" in argv else []
    argv = argv[:argv.index("--")] if "--" in argv else argv
    install_dir = argv[0]
    out = argv[argv.index("--out") + 1] if "--out" in argv else None
    try:
        rec = prepare(install_dir)
    except RuntimeError as exc:
        print(f"[pyruntime] STOP: {exc}", file=sys.stderr, flush=True)
        return 1
    if out:
        with open(out, "w") as fh:
            json.dump(rec, fh, indent=1)
    print(f"[pyruntime] ok: Python {rec['python_version']} at {rec['python_executable']} "
          f"(sha256 {rec['python_executable_sha256'][:12]}), {rec['uv']}; refused {sorted(rec['refused'])}",
          file=sys.stderr, flush=True)
    if cmd == "exec":
        if not rest:
            return 2
        exe = shutil.which(rest[0]) or rest[0]
        os.execvpe(exe, rest, child_env(install_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
