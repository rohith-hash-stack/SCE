# ============================================================
# PRISM breadth study: the ISOLATED QUALITY EVALUATION of a finished results folder
# (harness/experiments/r4/breadth/QUALITY.md). NOT the experiment's cell, and never run inside it.
#
# What it does: reads reports/r4/<STAGE>/ as it is on the branch (score files, transcripts, final_state/ records),
# rebuilds each run's START, FINAL and the reference (GOLD) states in temporary worktrees, runs the deterministic
# checks (functional regression, code quality, security, agent behaviour, final response), and pushes its own folder
# reports/r4/<STAGE>_quality/. It never writes into reports/r4/<STAGE>/, never runs an agent, never re-scores, and
# changes no outcome. Every input file's sha256 is compared before and after (quality.json: inputs_unchanged).
#
# CPU only: no GPU, no model. Run it in its own Kaggle session (Accelerator: None), after the results are pushed.
# Settings: Internet ON, secret GITHUB_TOKEN. Paste this whole file into ONE Kaggle notebook cell and Run.
#
# Status: prepared, NOT pinned. EVAL_COMMIT must name a commit whose harness/experiments/r4/quality tree is the frozen
# one (breadth/QUALITY_FREEZE.json); the cell stops otherwise. The tools are installed from the frozen, hashed
# requirements.lock into their own environment, and their versions checked against the freeze record.
# For a main-study shard: STAGE = that shard's results folder, TASKS = the frozen main task file, GOLD = breadth/gold,
# SHARD = the shard's key in the task file's `shards` (QUALITY.md section 8).
# A failure of this cell (or of any check) leaves the experiment's results untouched; it is reported in its folder.
# Python (protocol note, 2026-11-30): every interpreter uv selects here -- the quality tools' environment and each
# task environment A2 rebuilds through r3/pybuild.py -- is the main study's uv-managed CPython 3.12.13
# (r4/pyruntime.py), checked before the evaluation; on any mismatch the cell stops before evaluating anything and
# pushes only a STOPPED note. The evaluator itself (harness/experiments/r4/quality) is unchanged.
# ============================================================

import json
import os
import shutil
import subprocess
import sys
import time

# ---------- Config ----------
BRANCH = "feature/option3-contract-axis"
EVAL_COMMIT = "SET_AT_USE"            # the commit with harness/experiments/r4/quality (QUALITY.md section 9)
REPO_URL = "https://github.com/rohith-hash-stack/SCE.git"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
STAGE = "breadth_pilot"               # the results folder to evaluate: reports/r4/<STAGE>
TASKS = "harness/experiments/r4/breadth/pilot.json"
GOLD = "harness/experiments/r4/breadth/pilot_gold"
SHARD = None                          # None: every planned run of TASKS; else one key of its `shards`
FREEZE_RECORD = "harness/experiments/r4/breadth/QUALITY_FREEZE.json"
LOCK = "harness/experiments/r4/quality/requirements.lock"
TOOL_PYTHON = "3.12"                  # the frozen request (QUALITY_FREEZE.json tool_python); resolves to PYTHON_PINNED only
PYTHON_PINNED = "3.12.13"             # as the main study's task environments (r4/pyruntime.py)
UV_PINNED = "0.13.10"
DEADLINE_H = 3.0                      # checks not started by then are recorded as skipped
WORK = "/kaggle/working"
SCE_DIR = f"{WORK}/SCE"
PUSH_WT = f"{WORK}/SCE_quality_push"
BIG = "/tmp/r4q"
PY_DIR = f"{BIG}/python"              # the managed interpreter's own install directory
INPUTS = f"{BIG}/inputs/{STAGE}"      # a read-only copy of the results folder, outside the checkout
OUT = f"{BIG}/out/{STAGE}_quality"
OUT_PATH = f"reports/r4/{STAGE}_quality"
GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")
T0 = time.time()


def mask(text):
    tok = os.environ.get("GITHUB_TOKEN")
    return text.replace(tok, "***") if tok else text


def run(cmd, cwd=None, check=True, env=None, capture=False, timeout=None):
    print(f"$ {mask(cmd if isinstance(cmd, str) else ' '.join(cmd))}", flush=True)
    return subprocess.run(cmd, cwd=cwd, check=check, env=env, shell=isinstance(cmd, str),
                          capture_output=capture, text=True, timeout=timeout)


def abort(msg):
    print(f"[ABORT] {msg}", file=sys.stderr, flush=True)
    raise SystemExit(1)


if EVAL_COMMIT == "SET_AT_USE":
    abort("EVAL_COMMIT is not set")

print("[setup] GitHub token", flush=True)
token = os.environ.get("GITHUB_TOKEN")
if not token:
    try:
        from kaggle_secrets import UserSecretsClient
        token = UserSecretsClient().get_secret("GITHUB_TOKEN")
    except Exception as exc:
        abort(f"GITHUB_TOKEN unavailable: {exc}")
os.environ["GITHUB_TOKEN"] = token
who = json.loads(run(["curl", "-s", "-H", f"Authorization: token {token}", "https://api.github.com/user"],
                     capture=True).stdout or "{}")
if who.get("login") != EXPECTED_GITHUB_USER:
    abort(f"token is {who.get('login')!r}")

print("[setup] the evaluator's code", flush=True)
url = REPO_URL.replace("https://", f"https://x-access-token:{token}@")
if not os.path.isdir(f"{SCE_DIR}/.git"):
    run(["git", "clone", "-q", url, SCE_DIR], env=GIT_ENV)
run(["git", "remote", "set-url", "origin", url], cwd=SCE_DIR)
run(["git", "fetch", "-q", "origin", BRANCH], cwd=SCE_DIR, env=GIT_ENV)
run(["git", "checkout", "-q", "-f", "--detach", EVAL_COMMIT], cwd=SCE_DIR)
quality_tree = run(["git", "rev-parse", "HEAD:harness/experiments/r4/quality"], cwd=SCE_DIR,
                   capture=True).stdout.strip()
freeze = json.load(open(os.path.join(SCE_DIR, FREEZE_RECORD)))
if quality_tree != freeze["tree"]:
    abort(f"the evaluator at {EVAL_COMMIT[:8]} (tree {quality_tree}) is not the frozen one ({freeze['tree']}); "
          "running another evaluator is a protocol deviation that needs the user's decision")
TOOLS = freeze["tools"]
MAX_FILES, MYPY = freeze["settings"]["max_files"], freeze["settings"]["mypy"]     # the frozen settings
print(f"[ok] the frozen evaluator: tree {quality_tree}", flush=True)

print(f"[setup] the results to evaluate: origin/{BRANCH}:reports/r4/{STAGE}", flush=True)
shutil.rmtree(INPUTS, ignore_errors=True)
os.makedirs(os.path.dirname(INPUTS), exist_ok=True)
results_commit = run(["git", "rev-parse", f"origin/{BRANCH}"], cwd=SCE_DIR, capture=True).stdout.strip()
run(f"git archive origin/{BRANCH} reports/r4/{STAGE} | tar -x -C {BIG}/inputs --strip-components=2", cwd=SCE_DIR)
# read-only; root ignores the bits, so the evaluator's before/after digests are the real check
run(["chmod", "-R", "a-w", INPUTS])
run(f"git show origin/{BRANCH}:{TASKS} > {BIG}/tasks.json", cwd=SCE_DIR)
run(f"mkdir -p {BIG}/gold && git archive origin/{BRANCH} {GOLD} | tar -x -C {BIG}/gold --strip-components=5",
    cwd=SCE_DIR)

print("[setup] the harness (for its environment builder and tree snapshot) and uv", flush=True)
run([sys.executable, "-m", "pip", "install", "-q", "-e", ".", f"uv=={UV_PINNED}", "packaging"], cwd=SCE_DIR)
env = dict(os.environ, PYTHONPATH=os.pathsep.join([SCE_DIR, os.path.join(SCE_DIR, "src")]),
           PYTHONDONTWRITEBYTECODE="1",
           PATH=os.pathsep.join([os.path.dirname(sys.executable), os.path.expanduser("~/.local/bin"),
                                 os.environ.get("PATH", "")]))
env.pop("GITHUB_TOKEN", None)


def stop_runtime(problems):
    """The interpreter is not the pinned one: push only a STOPPED note (no evaluation) and stop."""
    os.makedirs(OUT, exist_ok=True)
    note = {"stopped": "the Python runtime check failed; nothing was evaluated", "expected_python": PYTHON_PINNED,
            "expected_uv": UV_PINNED, "install_dir": PY_DIR, "problems": problems, "eval_commit": EVAL_COMMIT,
            "stage": STAGE, "shard": SHARD}
    json.dump(note, open(f"{OUT}/STOPPED.json", "w"), indent=1)
    PENDING_STOP.append(note)


PENDING_STOP = []
print(f"[setup] the Python interpreter: uv-managed CPython {PYTHON_PINNED} only, checked before the evaluation",
      flush=True)
if not os.path.exists(os.path.join(SCE_DIR, "harness/experiments/r4/pyruntime.py")):
    abort(f"EVAL_COMMIT {EVAL_COMMIT[:8]} has no harness/experiments/r4/pyruntime.py (the Python pin)")
sys.path.insert(0, SCE_DIR)
from harness.experiments.r4 import pyruntime  # noqa: E402
if (pyruntime.PYTHON, pyruntime.UV) != (PYTHON_PINNED, UV_PINNED):
    abort(f"pyruntime pins Python {pyruntime.PYTHON} / uv {pyruntime.UV}, the cell {PYTHON_PINNED} / {UV_PINNED}")
shutil.rmtree(OUT, ignore_errors=True)
try:
    PY_RUNTIME = pyruntime.prepare(PY_DIR, env)
except Exception as exc:
    PY_RUNTIME = {"ok": False, "problems": [f"{type(exc).__name__}: {exc}"]}
if not PY_RUNTIME.get("ok"):
    stop_runtime(PY_RUNTIME["problems"])
else:
    env = pyruntime.child_env(PY_DIR, env)        # uv (tools venv, pybuild's rebuilds) selects only that interpreter
    print(f"[ok] Python {PY_RUNTIME['python_version']} at {PY_RUNTIME['python_executable']} "
          f"(sha256 {PY_RUNTIME['python_executable_sha256'][:12]}), {PY_RUNTIME['uv']}; "
          f"refused: {', '.join(PY_RUNTIME['refused'])}", flush=True)

TOOL_VENV = f"{BIG}/toolvenv"
if not PENDING_STOP:
    print("[setup] the quality tools, pinned, in their own environment", flush=True)
    shutil.rmtree(TOOL_VENV, ignore_errors=True)
    run(["uv", "venv", "-q", "-p", TOOL_PYTHON, TOOL_VENV], env=env)
    run(["uv", "pip", "install", "-q", "-p", f"{TOOL_VENV}/bin/python", "--require-hashes", "-r",
         os.path.join(SCE_DIR, LOCK)], env=env)
    for k, v in TOOLS.items():
        got = run([f"{TOOL_VENV}/bin/python", "-m", k, "--version"], capture=True, check=False).stdout
        if v not in (got or ""):
            abort(f"{k}: expected {v}, got {got!r}")
    probe = run([f"{TOOL_VENV}/bin/python", "-c", pyruntime.PROBE], capture=True, check=False).stdout
    got = json.loads(probe) if probe else {}
    if got.get("version") != PYTHON_PINNED or got.get("base") != PY_RUNTIME["python_executable"]:
        stop_runtime([f"the tools' environment: Python {got.get('version')!r} at {got.get('base')!r}, expected "
                      f"{PYTHON_PINNED} at {PY_RUNTIME['python_executable']}"])

print("[setup] the task repositories", flush=True)
doc = json.load(open(f"{BIG}/tasks.json"))
clones = []
for name in sorted({t["repo"] for t in doc["tasks"]}):
    path = f"{BIG}/repos/{name}"
    if not os.path.isdir(f"{path}/.git"):
        run(["git", "clone", "-q", doc["repo_urls"][name], path], env=GIT_ENV)
    clones.append(f"{name}={path}")

t = time.time()
rc = "not run"
if PENDING_STOP:
    print(f"[STOPPED] expected uv-managed CPython {PYTHON_PINNED} (uv {UV_PINNED}); nothing evaluated: "
          + "; ".join(PENDING_STOP[0]["problems"]), file=sys.stderr, flush=True)
    OUT_PATH = f"{OUT_PATH}_STOPPED"
else:
    print("[run] the evaluation", flush=True)
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT, exist_ok=True)
cmd = [sys.executable, "-B", "-m", "harness.experiments.r4.quality.evaluate", INPUTS, f"{BIG}/tasks.json", OUT,
       *clones, "--cache", f"{BIG}/cache", "--gold", f"{BIG}/gold", "--tool-python", f"{TOOL_VENV}/bin/python",
       "--max-files", str(MAX_FILES), "--deadline", str(int(DEADLINE_H * 3600)), *(["--mypy"] if MYPY else []),
       *(["--shard", str(SHARD)] if SHARD is not None else []),
       "--freeze-record", os.path.join(SCE_DIR, FREEZE_RECORD)]
if not PENDING_STOP:
    try:
        r = subprocess.run(cmd, cwd=SCE_DIR, env=env, timeout=int(DEADLINE_H * 3600) + 1800)
        rc = r.returncode
    except subprocess.TimeoutExpired:
        rc = "timeout"
    # after: the install still holds only the pinned interpreter, and the evaluator saw it as the tools' Python
    try:
        after = pyruntime.verify(PY_DIR, env)
        problems = [] if after["python_executable_sha256"] == PY_RUNTIME["python_executable_sha256"] else \
            ["the interpreter's binary changed during the evaluation"]
    except Exception as exc:
        problems = [f"{type(exc).__name__}: {exc}"]
    if os.path.exists(f"{OUT}/quality.json"):      # absent when the evaluator failed (evaluator_error.txt)
        try:
            tpv = json.load(open(f"{OUT}/quality.json"))["versions"].get("tool_python_version")
        except (OSError, ValueError, KeyError) as exc:
            tpv = f"unreadable: {exc}"
        if tpv != PYTHON_PINNED:
            problems.append(f"quality.json tool_python_version {tpv!r}, expected {PYTHON_PINNED}")
    PY_RUNTIME_AFTER = {"ok": not problems, "problems": problems}
    if problems:
        print(f"[RUNTIME MISMATCH] {problems}: this evaluation is not valid for the main study", file=sys.stderr,
              flush=True)
        json.dump(dict(PY_RUNTIME_AFTER, expected_python=PYTHON_PINNED), open(f"{OUT}/RUNTIME_MISMATCH.json", "w"),
                  indent=1)
os.makedirs(OUT, exist_ok=True)
json.dump({"eval_commit": EVAL_COMMIT, "quality_tree": quality_tree, "results_commit": results_commit,
           "stage": STAGE, "shard": SHARD, "tools": TOOLS, "tool_python": TOOL_PYTHON, "max_files": MAX_FILES,
           "mypy": MYPY, "python_runtime": PY_RUNTIME,
           "python_runtime_after": None if PENDING_STOP else PY_RUNTIME_AFTER,
           "rc": rc, "seconds": round(time.time() - t, 1), "cell_seconds": round(time.time() - T0, 1)},
          open(f"{OUT}/cell_run.json", "w"), indent=1)
print(f"[run] rc {rc} in {time.time() - t:.0f}s", flush=True)

print(f"[push] {OUT_PATH}", flush=True)
if not os.path.isdir(PUSH_WT):
    run(["git", "worktree", "add", "-f", "--detach", PUSH_WT, f"origin/{BRANCH}"], cwd=SCE_DIR)
for attempt in range(8):
    run(["git", "fetch", "-q", "origin", BRANCH], cwd=SCE_DIR, check=False, env=GIT_ENV)
    run(["git", "checkout", "-q", "--detach", f"origin/{BRANCH}"], cwd=PUSH_WT)
    dst = os.path.join(PUSH_WT, OUT_PATH)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(OUT, dst)
    run(["git", "add", "-f", OUT_PATH], cwd=PUSH_WT)          # only the quality folder is ever staged
    if run(["git", "diff", "--cached", "--quiet"], cwd=PUSH_WT, check=False).returncode == 0:
        break
    run(["git", "-c", "user.email=kaggle@local", "-c", "user.name=Kaggle", "commit", "-q", "-m",
         f"r4 {STAGE}: quality evaluation @ {EVAL_COMMIT[:8]}"], cwd=PUSH_WT)
    if run(["git", "push", "origin", f"HEAD:{BRANCH}"], cwd=PUSH_WT, check=False, env=GIT_ENV).returncode == 0:
        print("[push] ok", flush=True)
        break
    time.sleep(min(2 ** (attempt + 1), 60))
else:
    print(f"[push] FAILED - the evaluation is still in {OUT}", flush=True)
