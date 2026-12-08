"""The frozen quality evaluation, run locally (CPU) on the V3 main study's shards (docs/r4/main_v3/PLAN.md section 6).
A copy of docs/r4/v2_report/quality_local.py with only these changes: the main study's code and config are checked
instead of V2's; 30 runs per shard; results reports/r4/v3_main_shard<K>; and the evaluator's task file is the frozen
breadth task file with its `shards` key replaced by the main study's plan (docs/r4/main_v3/plan.json, sha-checked):
the frozen evaluator reads the planned runs from that key; the task list itself is unchanged (sha-checked).

    python -B docs/r4/main_v3/quality_local.py SCE_DIR CLONES_DIR WORK_DIR PY_DIR SHARD [SHARD ...]

The V2 copy's description, which otherwise applies:

The same evaluation as kaggle/r4_quality_eval_cell.py, step for step, without Kaggle or GitHub:
- the frozen evaluator: a worktree of EVAL_COMMIT (394b44f3), its quality tree and r3 tree checked against
  QUALITY_FREEZE.json; the tools from the hashed requirements.lock in their own uv environment, versions checked; the
  evaluator's own freeze check must give `match`;
- the Python runtime: uv-managed CPython 3.12.13 only (r4/pyruntime.py), verified before and after each shard;
- the frozen task file and answer keys (sha256; git tree), from the branch;
- per shard, readiness as the cell's `shard_ready`, but for the V2 cell: progress 24/24 at the V2 commit 6518539d
  and configuration f5ebbe4d, every planned score file, the health check passed, no STOPPED.json;
- the shard's results copied read-only from the branch commit (`git archive`), then the evaluator's exact command
  (settings from the freeze record, deadline 3 h); the verdict as the cell's; a `cell_run.json` with the same fields
  plus `"where": "local"`.
Output: SCE_DIR/reports/r4/v2_breadth_shard<K>_quality/ (committed and pushed separately). Nothing else is written
into the repository.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

SCE, CLONES, WORK, PY_DIR = (os.path.abspath(x) for x in sys.argv[1:5])
# "--waive-health K" (repeatable): the user accepted shard K although its health check failed, so its missing
# progress.json and failed health check do not block the evaluation. The waiver is recorded in cell_run.json.
_rest, WAIVED = sys.argv[5:], set()
while "--waive-health" in _rest:
    i = _rest.index("--waive-health")
    WAIVED.add(int(_rest[i + 1]))
    del _rest[i:i + 2]
SHARD_IDS = [int(x) for x in _rest]
BRANCH = "origin/feature/option3-contract-axis"
EVAL_COMMIT = "394b44f39ad291c37b35affcb9de7396954092dc"
MAIN_CODE = "966e0e158cbbe6c89175df41d3b588e2163c9068"
PLAN = "docs/r4/main_v3/plan.json"
PLAN_SHA = "5669a4ef7a571bd784db1f7aac247bbb0fac0d4ed8bdf8dedca884252a07e508"
MAIN_CONFIG_SHA = None                # read from shard 1 and required equal in every shard
TASKS = "harness/experiments/r4/breadth/tasks.json"
GOLD = "harness/experiments/r4/breadth/gold"
TASKS_SHA = "ccd9641d46a05977c5997c41deb2faeb098680d319c780589ab8c9b45d9e4b93"
TASKS_FILE_SHA = "b4e4f4f4be8e50d870ee2f499a48402bffb8c15d94f459fd35950c746d583fe4"
GOLD_TREE = "4f732d6c4f66fcc0fc82a075805ff88f0e19c7e6"
FREEZE_RECORD = "harness/experiments/r4/breadth/QUALITY_FREEZE.json"
LOCK = "harness/experiments/r4/quality/requirements.lock"
TOOL_PYTHON, PYTHON_PINNED, UV_PINNED = "3.12", "3.12.13", "0.13.10"
DEADLINE_H, RUNS_PER_SHARD = 4.0, 30
EVAL_DIR = os.path.join(WORK, "evaluator")
TOOL_VENV = os.path.join(WORK, "toolvenv")
T0 = time.time()


def run(cmd, cwd=None, check=True, env=None, capture=False, timeout=None):
    print(f"$ {cmd if isinstance(cmd, str) else ' '.join(cmd)}", flush=True)
    return subprocess.run(cmd, cwd=cwd, check=check, env=env, shell=isinstance(cmd, str), capture_output=capture,
                          text=True, timeout=timeout)


def rev(spec, cwd=SCE):
    return run(["git", "rev-parse", "-q", "--verify", spec], cwd=cwd, capture=True, check=False).stdout.strip()


def show(spec):
    r = subprocess.run(["git", "show", spec], cwd=SCE, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def abort(msg):
    raise SystemExit(f"[ABORT] {msg}")


os.makedirs(WORK, exist_ok=True)
run(["git", "fetch", "-q", "origin", BRANCH.split("/", 1)[1]], cwd=SCE)
if not os.path.isdir(EVAL_DIR):
    run(["git", "worktree", "add", "-q", "--detach", EVAL_DIR, EVAL_COMMIT], cwd=SCE)
if rev("HEAD", EVAL_DIR) != EVAL_COMMIT:
    abort(f"the evaluator worktree is not at {EVAL_COMMIT}")
freeze = json.load(open(os.path.join(EVAL_DIR, FREEZE_RECORD)))
quality_tree = rev("HEAD:harness/experiments/r4/quality", EVAL_DIR)
if quality_tree != freeze["tree"] or rev("HEAD:harness/experiments/r3", EVAL_DIR) != freeze["harness_r3_tree"]:
    abort("the evaluator or its r3 harness is not the frozen one")
TOOLS, MAX_FILES, MYPY = freeze["tools"], freeze["settings"]["max_files"], freeze["settings"]["mypy"]
print(f"[ok] the frozen evaluator: tree {quality_tree}", flush=True)

tasks_bytes = show(f"{BRANCH}:{TASKS}") or b""
if hashlib.sha256(tasks_bytes).hexdigest() != TASKS_FILE_SHA:
    abort("the task file on the branch is not the frozen one")
doc = json.loads(tasks_bytes)
if hashlib.sha256(json.dumps(doc["tasks"], sort_keys=True).encode()).hexdigest() != TASKS_SHA:
    abort("the task list is not the frozen one")
if rev(f"{BRANCH}:{GOLD}") != GOLD_TREE:
    abort("the answer keys are not the frozen tree")
TASK_BY_ID = {t["id"]: t for t in doc["tasks"]}
plan_bytes = show(f"{BRANCH}:{PLAN}") or b""
if hashlib.sha256(plan_bytes).hexdigest() != PLAN_SHA:
    abort("the main study's plan on the branch is not the pre-registered one")
plan = json.loads(plan_bytes)
doc["shards"] = plan["shards"]                       # the evaluator's planned runs: the main study's
json.dump(doc, open(f"{WORK}/tasks.json", "w"))
MAIN_CONFIG_SHA = json.loads(show(f"{BRANCH}:reports/r4/v3_main_shard1/progress.json"))["config_sha256"]
shutil.rmtree(f"{WORK}/gold", ignore_errors=True)
run(f"mkdir -p {WORK}/gold && git archive {BRANCH} {GOLD} | tar -x -C {WORK}/gold --strip-components=5", cwd=SCE)

env = dict(os.environ, PYTHONPATH=os.pathsep.join([EVAL_DIR, os.path.join(EVAL_DIR, "src")]),
           PYTHONDONTWRITEBYTECODE="1")
if shutil.which("uv", path=env["PATH"]) is None:
    abort("uv is not on PATH")
sys.path.insert(0, EVAL_DIR)
from harness.experiments.r4 import pyruntime  # noqa: E402
if (pyruntime.PYTHON, pyruntime.UV) != (PYTHON_PINNED, UV_PINNED):
    abort("pyruntime pins differ")
PY_RUNTIME = pyruntime.prepare(PY_DIR, env)
if not PY_RUNTIME.get("ok"):
    abort(f"Python runtime: {PY_RUNTIME.get('problems')}")
env = pyruntime.child_env(PY_DIR, env)
print(f"[ok] Python {PY_RUNTIME['python_version']} ({PY_RUNTIME['python_executable_sha256'][:12]})", flush=True)
if not os.path.exists(f"{TOOL_VENV}/bin/python"):
    run(["uv", "venv", "-q", "-p", TOOL_PYTHON, TOOL_VENV], env=env)
    run(["uv", "pip", "install", "-q", "-p", f"{TOOL_VENV}/bin/python", "--require-hashes", "-r",
         os.path.join(EVAL_DIR, LOCK)], env=env)
for k_, v_ in TOOLS.items():
    if v_ not in (run([f"{TOOL_VENV}/bin/python", "-m", k_, "--version"], capture=True, check=False).stdout or ""):
        abort(f"{k_} is not {v_}")
probe = json.loads(run([f"{TOOL_VENV}/bin/python", "-c", pyruntime.PROBE], capture=True).stdout)
if probe.get("version") != PYTHON_PINNED or probe.get("base") != PY_RUNTIME["python_executable"]:
    abort(f"the tools' Python is {probe}")
from harness.experiments.r4.quality import evaluate as quality_evaluate  # noqa: E402
FREEZE_BEFORE = quality_evaluate.freeze_check(quality_evaluate.versions(f"{TOOL_VENV}/bin/python"),
                                              os.path.join(EVAL_DIR, FREEZE_RECORD))
if FREEZE_BEFORE.get("status") != "match":
    abort(f"freeze check: {FREEZE_BEFORE}")
print("[ok] freeze check: match", flush=True)


def shard_ready(k):
    res = f"{BRANCH}:reports/r4/v3_main_shard{k}"
    planned = [f"{t}__{a}__{s}" for t, s, a in doc["shards"][str(k)]]
    why = []
    progress = json.loads(show(f"{res}/progress.json") or b"null")
    if not progress:
        if k not in WAIVED:
            why.append("no progress.json")
    else:
        if (progress.get("runs_done"), progress.get("runs_total")) != (RUNS_PER_SHARD, RUNS_PER_SHARD):
            why.append(f"progress {progress.get('runs_done')}/{progress.get('runs_total')}")
        if progress.get("code") != MAIN_CODE or progress.get("config_sha256") != MAIN_CONFIG_SHA:
            why.append(f"not the main study cell's results ({progress.get('code')}, {progress.get('config_sha256')})")
    missing = [r for r in planned if not rev(f"{res}/{r}.score.json")]
    if missing:
        why.append(f"{len(missing)} planned runs without a score file")
    try:
        ok = json.loads((show(f"{res}/health.log") or b"").decode().strip().splitlines()[-1]).get("continue") is True
    except (ValueError, IndexError):
        ok = False
    if not ok and k not in WAIVED:
        why.append("health check absent or not passed")
    if rev(f"{res}/STOPPED.json"):
        why.append("STOPPED.json")
    return planned, why


def verdict(out, rc, problems):
    incomplete, statuses, states = [], None, None
    if rc != 0:
        incomplete.append(f"evaluator exit status {rc}")
    if os.path.exists(f"{out}/evaluator_error.txt"):
        incomplete.append("evaluator_error.txt")
    if problems:
        incomplete.append("runtime mismatch")
    try:
        q = json.load(open(f"{out}/quality.json"))
        if (q.get("freeze_check") or {}).get("status") != "match":
            incomplete.append("freeze check")
        if q.get("inputs_unchanged") is not True:
            incomplete.append("inputs changed during the evaluation")
        if q.get("planned_runs") != RUNS_PER_SHARD:
            incomplete.append(f"planned runs {q.get('planned_runs')}")
        statuses = {}
        for r in (q.get("runs") or {}).values():
            for c in (r.get("checks") or {}).values():
                statuses[c.get("status")] = statuses.get(c.get("status"), 0) + 1
        if statuses.get("skipped"):
            incomplete.append(f"{statuses['skipped']} checks skipped (deadline)")
        states = (q.get("coverage") or {}).get("artifact_states")
    except (OSError, ValueError) as exc:
        incomplete.append(f"no readable quality.json ({type(exc).__name__})")
    return incomplete, statuses, states


for k in SHARD_IDS:
    stage = f"v3_main_shard{k}"
    out_path = os.path.join(SCE, "reports", "r4", f"{stage}_quality")
    planned, why = shard_ready(k)
    if why:
        print(f"[skip] shard {k}: {'; '.join(why)}", flush=True)
        continue
    if os.path.exists(f"{out_path}/cell_run.json") and json.load(open(f"{out_path}/cell_run.json")).get(
            "evaluation_complete"):
        print(f"[skip] shard {k}: already evaluated completely", flush=True)
        continue
    again = pyruntime.verify(PY_DIR, env)
    if again["python_executable_sha256"] != PY_RUNTIME["python_executable_sha256"]:
        abort("the interpreter changed")
    results_commit = rev(BRANCH)
    inputs = f"{WORK}/inputs/{stage}"
    shutil.rmtree(inputs, ignore_errors=True)
    os.makedirs(os.path.dirname(inputs), exist_ok=True)
    run(f"git archive {results_commit} reports/r4/{stage} | tar -x -C {WORK}/inputs --strip-components=2", cwd=SCE)
    clones = []
    for name in sorted({TASK_BY_ID[r.split("__")[0]]["repo"] for r in planned}):
        path = os.path.join(CLONES, name)
        need = {TASK_BY_ID[r.split("__")[0]]["commit"] for r in planned if TASK_BY_ID[r.split("__")[0]]["repo"] == name}
        if any(run(["git", "-C", path, "cat-file", "-e", c + "^{commit}"], check=False).returncode for c in need):
            run(["git", "-C", path, "fetch", "-q", "origin"])
        clones.append(f"{name}={path}")
    out = f"{WORK}/out/{stage}_quality"
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    t = time.time()
    cmd = [sys.executable, "-B", "-m",
           "harness.experiments.r4.quality.evaluate", inputs, f"{WORK}/tasks.json", out, *clones,
           "--cache", f"{WORK}/cache", "--gold", f"{WORK}/gold", "--tool-python", f"{TOOL_VENV}/bin/python",
           "--max-files", str(MAX_FILES), "--deadline", str(int(DEADLINE_H * 3600)), *(["--mypy"] if MYPY else []),
           "--shard", str(k), "--freeze-record", os.path.join(EVAL_DIR, FREEZE_RECORD)]
    try:
        rc = subprocess.run(cmd, cwd=EVAL_DIR, env=env, timeout=int(DEADLINE_H * 3600) + 1800).returncode
    except subprocess.TimeoutExpired:
        rc = "timeout"
    after = pyruntime.verify(PY_DIR, env)
    problems = [] if after["python_executable_sha256"] == PY_RUNTIME["python_executable_sha256"] else \
        ["the interpreter changed during the evaluation"]
    if os.path.exists(f"{out}/quality.json"):
        tpv = json.load(open(f"{out}/quality.json"))["versions"].get("tool_python_version")
        if tpv != PYTHON_PINNED:
            problems.append(f"tool_python_version {tpv!r}")
    incomplete, statuses, states = verdict(out, rc, problems)
    json.dump({"where": "local (CPU, this repository's session; not Kaggle)", "eval_commit": EVAL_COMMIT,
               "quality_tree": quality_tree, "results_commit": results_commit, "stage": stage, "shard": str(k),
               "planned_runs": planned, "tools": TOOLS, "tool_python": TOOL_PYTHON, "max_files": MAX_FILES,
               "mypy": MYPY, "deadline_h": DEADLINE_H,
               "python_runtime": {kk: PY_RUNTIME.get(kk) for kk in ("ok", "python_version", "python_executable_sha256",
                                                                   "uv")},
               "python_runtime_after": {"ok": not problems, "problems": problems},
               "freeze_check_before": FREEZE_BEFORE,
               "main_results": {"code": MAIN_CODE, "config_sha256": MAIN_CONFIG_SHA, "plan_sha256": PLAN_SHA,
                                "tasks_sha256": TASKS_SHA,
                                "tasks_file_sha256": TASKS_FILE_SHA, "gold_tree": GOLD_TREE},
               "health_waived": (k in WAIVED and {
                   "health_log": (show(f"{BRANCH}:reports/r4/{stage}/health.log") or b"").decode().strip(),
                   "accepted_by": "user decision: failed health check accepted as-is (parse errors from one run's "
                                  "malformed tool calls; 0 infrastructure deaths)"}) or None,
               "rc": rc, "evaluation_complete": not incomplete, "incomplete_reasons": incomplete,
               "check_status": statuses, "artifact_states": states, "seconds": round(time.time() - t, 1)},
              open(f"{out}/cell_run.json", "w"), indent=1)
    shutil.rmtree(out_path, ignore_errors=True)
    shutil.copytree(out, out_path)
    print(f"[shard {k}] rc {rc} in {time.time() - t:.0f}s; {statuses}; "
          f"{'COMPLETE' if not incomplete else 'INCOMPLETE: ' + '; '.join(incomplete)}", flush=True)
