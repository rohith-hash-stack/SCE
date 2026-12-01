"""The quality cell's Python gate, executed as written (`kaggle/r4_quality_eval_cell.py`, from its harness set-up to
the task repositories), with no GitHub, clone or evaluation: the main study's pre-flight for the quality cell.

    python -B -m harness.experiments.r4.breadth.quality_cell_check PY_DIR WORK
    python -B -m harness.experiments.r4.breadth.quality_cell_check readiness WORK

`readiness`: the cell's evaluator, shard-readiness and earlier-evaluation checks for SHARD_ID 1-8, executed as written
against this checkout's origin branch (read-only): which shards the cell would evaluate, and why it refuses the others.

PY_DIR is the install directory the gate prepares (uv 0.13.10 must be on PATH). With an install holding only 3.12.13
the gate must pass, build the tools' environment on it and get `match` from the evaluator's own freeze check; with anything else beside it (e.g. a 3.12.3), it must stop
before building anything and write STOPPED.json. Prints what the cell decided; exit 1 when it stopped."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
cell = os.path.join(ROOT, "kaggle", "r4_quality_eval_cell.py")
os.chdir(ROOT)
if sys.argv[1:2] == ["readiness"]:
    # the cell's evaluator, readiness and earlier-evaluation checks, executed as written against this checkout's
    # origin/<branch> (fetched): read-only, nothing extracted except an earlier incomplete evaluation into WORK
    src = open(cell).read()
    sect = src[src.index("def rev("):src.index('print(f"[setup] the results to evaluate')]
    cfg = src[src.index("# ---------- Config"):src.index("GIT_ENV = ")]
    out = {}
    for k in range(1, 9):
        g = {"__name__": "sim"}
        exec("import os, time\n" + cfg.replace("SHARD_ID = None", f"SHARD_ID = {k}"), g)

        def run(cmd, cwd=None, check=True, env=None, capture=False, timeout=None):
            return subprocess.run(cmd, cwd=cwd, check=check, env=env, shell=isinstance(cmd, str),
                                  capture_output=capture, text=True, timeout=timeout)

        def abort(msg):
            raise SystemExit(f"ABORT {msg}")
        g.update(json=json, os=os, sys=sys, shutil=__import__("shutil"), subprocess=subprocess, run=run, abort=abort,
                 hashlib=__import__("hashlib"), SCE_DIR=ROOT, BIG=sys.argv[2], print=lambda *a, **kw: None,
                 PREV=os.path.join(sys.argv[2], f"previous/breadth_shard{k}_quality"))
        try:
            exec(sect, g)
            out[k] = {"ready": True, "planned": len(g["PLANNED"]), "earlier_incomplete_kept": os.path.isdir(g["PREV"])}
        except SystemExit as exc:
            out[k] = {"ready": False, "why": str(exc)[:400]}
    print(json.dumps(out, indent=1))
    sys.exit(0)
py_dir, work = sys.argv[1:3]
src = open(cell).read()
start = src.index('print("[setup] the harness (for its environment builder')
end = src.index('print("[setup] the task repositories"')
sect = src[start:end]
# the pip install of the harness and uv is the cell's; here uv 0.13.10 is already on PATH
sect = sect.replace('run([sys.executable, "-m", "pip", "install", "-q", "-e", ".", f"uv=={UV_PINNED}", "packaging"], '
                    'cwd=SCE_DIR)', 'pass')
assert "pass" in sect


def run(cmd, cwd=None, check=True, env=None, capture=False, timeout=None):
    return subprocess.run(cmd, cwd=cwd, check=check, env=env, shell=isinstance(cmd, str), capture_output=capture,
                          text=True, timeout=timeout)


def abort(msg):
    raise SystemExit(f"ABORT {msg}")


g = dict(__name__="sim", json=json, os=os, sys=sys, shutil=__import__("shutil"), subprocess=subprocess, run=run,
         abort=abort, SCE_DIR=os.getcwd(), EVAL_COMMIT="simulated", STAGE="sim", SHARD=None, BIG=work,
         PY_DIR=py_dir, OUT=os.path.join(work, "out"), OUT_PATH="reports/r4/sim_quality", PYTHON_PINNED="3.12.13",
         UV_PINNED="0.13.10", TOOL_PYTHON="3.12", LOCK="harness/experiments/r4/quality/requirements.lock",
         TOOLS=json.load(open("harness/experiments/r4/breadth/QUALITY_FREEZE.json"))["tools"],
         FREEZE_RECORD="harness/experiments/r4/breadth/QUALITY_FREEZE.json")
exec(sect, g)
print(json.dumps({"pending_stop": g["PENDING_STOP"], "runtime_ok": g["PY_RUNTIME"].get("ok"),
                  "env_pinned": {k: g["env"].get(k) for k in ("UV_MANAGED_PYTHON", "UV_PYTHON_DOWNLOADS",
                                                              "UV_PYTHON_INSTALL_DIR")},
                  "tool_python": run([os.path.join(work, "toolvenv/bin/python"), "-c",
                                      "import platform;print(platform.python_version())"], capture=True,
                                     check=False).stdout.strip() if not g["PENDING_STOP"] else None,
                  "freeze_check_before": (g.get("FREEZE_BEFORE") or {}).get("status"),
                  "stopped_file": os.path.exists(os.path.join(g["OUT"], "STOPPED.json"))}, indent=1))
sys.exit(1 if g["PENDING_STOP"] else 0)
