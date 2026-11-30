"""The quality cell's Python gate, executed as written (`kaggle/r4_quality_eval_cell.py`, from its harness set-up to
the task repositories), with no GitHub, clone or evaluation: the main study's pre-flight for the quality cell.

    python -B -m harness.experiments.r4.breadth.quality_cell_check PY_DIR WORK

PY_DIR is the install directory the gate prepares (uv 0.13.10 must be on PATH). With an install holding only 3.12.13
the gate must pass and build the tools' environment on it; with anything else beside it (e.g. a 3.12.3), it must stop
before building anything and write STOPPED.json. Prints what the cell decided; exit 1 when it stopped."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
cell = os.path.join(ROOT, "kaggle", "r4_quality_eval_cell.py")
py_dir, work = sys.argv[1:3]
os.chdir(ROOT)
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
         TOOLS=json.load(open("harness/experiments/r4/breadth/QUALITY_FREEZE.json"))["tools"])
exec(sect, g)
print(json.dumps({"pending_stop": g["PENDING_STOP"], "runtime_ok": g["PY_RUNTIME"].get("ok"),
                  "env_pinned": {k: g["env"].get(k) for k in ("UV_MANAGED_PYTHON", "UV_PYTHON_DOWNLOADS",
                                                              "UV_PYTHON_INSTALL_DIR")},
                  "tool_python": run([os.path.join(work, "toolvenv/bin/python"), "-c",
                                      "import platform;print(platform.python_version())"], capture=True,
                                     check=False).stdout.strip() if not g["PENDING_STOP"] else None,
                  "stopped_file": os.path.exists(os.path.join(g["OUT"], "STOPPED.json"))}, indent=1))
sys.exit(1 if g["PENDING_STOP"] else 0)
