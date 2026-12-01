"""The quality cell (`kaggle/r4_quality_eval_cell.py`), parts of it executed as written, with no GitHub, clone or
evaluation: the main study's pre-flight for the quality cell.

    python -B -m harness.experiments.r4.breadth.quality_cell_check PY_DIR WORK
    python -B -m harness.experiments.r4.breadth.quality_cell_check readiness WORK [SHARD ...]

Runtime mode: the cell's one-time set-up, from the harness set-up to the evaluator's freeze check (the pip install
of the harness and uv aside: uv 0.13.10 must be on PATH). PY_DIR is the install directory it prepares. With an install
holding only 3.12.13 it must pass, build the tools' environment on it and get `match` from the evaluator's own freeze
check; with anything else beside it (e.g. a 3.12.3), it must record a stop before building anything (the cell then
pushes a STOPPED note for each shard it would have evaluated). Exit 1 when it stopped.

`readiness`: the cell's frozen-input checks (evaluator and r3 trees, task file, answer keys) and its pre-set-up
listing of a group (default: shards 1-8), executed as written against this checkout's origin branch (read-only):
which shards the cell would evaluate, and why it skips the others."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
cell = os.path.join(ROOT, "kaggle", "r4_quality_eval_cell.py")
os.chdir(ROOT)
src = open(cell).read()


def section(start, end):
    i = src.index(start)
    return src[i:src.index(end, i)]


def run(cmd, cwd=None, check=True, env=None, capture=False, timeout=None):
    return subprocess.run(cmd, cwd=cwd, check=check, env=env, shell=isinstance(cmd, str), capture_output=capture,
                          text=True, timeout=timeout)


def abort(msg):
    raise SystemExit(f"ABORT {msg}")


def config(work, shard_ids):
    g = {"__name__": "sim"}
    exec("import os, time\n" + section("# ---------- Config", "GIT_ENV = ").replace(
        "SHARD_IDS = []", f"SHARD_IDS = {shard_ids!r}"), g)
    g.update(json=json, os=os, sys=sys, shutil=__import__("shutil"), subprocess=subprocess, run=run, abort=abort,
             hashlib=__import__("hashlib"), time=__import__("time"), SCE_DIR=ROOT, BIG=work, T0=0,
             print=lambda *a, **kw: None)
    exec(section("def paths(", "def mask("), g)
    return g


if sys.argv[1:2] == ["readiness"]:
    work = sys.argv[2]
    group = [int(x) for x in sys.argv[3:]] or list(range(1, 9))
    g = config(work, group)
    # the frozen inputs, the readiness function and the pre-set-up listing, as written
    exec(section("def rev(", "def push("), g)
    lines = []
    g["print"] = lambda *a, **kw: lines.append(" ".join(map(str, a)))
    try:
        exec(section('print("[check] which shards of the group', 'print("[setup] the harness'), g)
        verdict = {"to_evaluate": g["TO_EVALUATE"]}
    except SystemExit as exc:
        verdict = {"stopped": str(exc)[:300]}
    print(json.dumps({"group": group, **verdict, "listing": [x.strip() for x in lines]}, indent=1))
    sys.exit(0)

py_dir, work = sys.argv[1:3]
g = config(work, [1])
_freeze = json.load(open(os.path.join(ROOT, "harness/experiments/r4/breadth/QUALITY_FREEZE.json")))
g.update(PY_DIR=py_dir, TOOL_VENV=os.path.join(work, "toolvenv"), TOOLS=_freeze["tools"])
sect = section('print("[setup] the harness (for its environment builder', "if PENDING_STOP:\n    stopped, problems")
# the pip install of the harness and uv is the cell's; here uv 0.13.10 is already on PATH
sect = sect.replace('run([sys.executable, "-m", "pip", "install", "-q", "-e", ".", f"uv=={UV_PINNED}", "packaging"], '
                    'cwd=SCE_DIR)', 'pass')
assert "pass" in sect
exec(sect, g)
print(json.dumps({"pending_stop": g["PENDING_STOP"], "runtime_ok": g["PY_RUNTIME"].get("ok"),
                  "env_pinned": {k: g["env"].get(k) for k in ("UV_MANAGED_PYTHON", "UV_PYTHON_DOWNLOADS",
                                                              "UV_PYTHON_INSTALL_DIR")},
                  "tool_python": run([os.path.join(work, "toolvenv/bin/python"), "-c",
                                      "import platform;print(platform.python_version())"], capture=True,
                                     check=False).stdout.strip() if not g["PENDING_STOP"] else None,
                  "freeze_check_before": (g.get("FREEZE_BEFORE") or {}).get("status")}, indent=1, default=str))
sys.exit(1 if g["PENDING_STOP"] else 0)
