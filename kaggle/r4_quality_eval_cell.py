# ============================================================
# PRISM breadth study: the ISOLATED QUALITY EVALUATION of one finished MAIN-STUDY SHARD
# (harness/experiments/r4/breadth/QUALITY.md; AMENDMENTS.md, the breadth study's section 8). NOT the experiment's
# cell, and never run inside it. One Kaggle session per shard: set SHARD_ID (1-8) below; nothing else is to be edited.
#
# What it does: reads reports/r4/breadth_shard<K>/ as it is on the branch (score files, transcripts, final_state/
# records), rebuilds each run's START, FINAL and the reference (GOLD) states in temporary worktrees, runs the frozen
# deterministic checks (functional regression, code quality, security, agent behaviour, final response), and pushes
# its own folder reports/r4/breadth_shard<K>_quality/. It never writes into reports/r4/breadth_shard<K>/, never runs
# an agent, never re-scores, and changes no outcome. Every input file's sha256 is compared before and after
# (quality.json: inputs_unchanged).
#
# CPU only: no GPU, no model. Run it in its own Kaggle session (Accelerator: None), after the shard's results are
# pushed and validated. Settings: Internet ON, secret GITHUB_TOKEN. Paste this whole file into ONE notebook cell.
#
# Before anything is evaluated, the cell stops (nothing pushed) unless:
#   - the evaluator at EVAL_COMMIT has the frozen tree and the frozen r3 harness tree (QUALITY_FREEZE.json);
#   - the shard's results are complete: progress.json 24/24 at the main study's pinned commit and configuration,
#     every planned run's score file present, the health check passed, no STOPPED.json;
#   - the task file and the answer keys on the branch are the frozen ones (sha256; git tree);
#   - the shard has not already been evaluated completely (a complete evaluation is never repeated or overwritten);
# and it stops with a pushed STOPPED note (<STAGE>_quality_STOPPED/STOPPED.json, nothing evaluated) unless:
#   - the Python runtime is uv-managed CPython 3.12.13 only (r4/pyruntime.py; protocol note, 2026-11-30), for the
#     tools' environment and for every task environment A2 rebuilds through r3/pybuild.py;
#   - the tools installed from the hashed requirements.lock have the frozen versions;
#   - the evaluator's own freeze check (sources, harness dependencies, lock, tools, rules) gives `match`.
# After the evaluation: cell_run.json records `evaluation_complete` and, if not, why (an evaluator error, the
# deadline, a freeze or runtime difference, changed inputs, a different number of planned runs). An earlier
# incomplete evaluation of the shard is kept, copied into previous_attempts/<n>/ of the new folder.
#
# Status: prepared 2026-12-01, NOT approved to run. EVAL_COMMIT is the main study's frozen commit 394b44f3, whose
# harness/experiments/r4/quality tree is the frozen evaluator's (25c461f2, as at e5d7c021) and which has the Python
# pin; the evaluator itself is unchanged.
# ============================================================

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

# ---------- Config ----------
SHARD_ID = None                       # SET THIS: 1, 2, ..., 8 (one Kaggle session per shard)
BRANCH = "feature/option3-contract-axis"
EVAL_COMMIT = "394b44f39ad291c37b35affcb9de7396954092dc"   # the main study's frozen commit; quality tree 25c461f2
REPO_URL = "https://github.com/rohith-hash-stack/SCE.git"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
N_SHARDS, RUNS_PER_SHARD = 8, 24
STAGE = f"breadth_shard{SHARD_ID}"    # the results folder to evaluate: reports/r4/<STAGE>
TASKS = "harness/experiments/r4/breadth/tasks.json"
GOLD = "harness/experiments/r4/breadth/gold"
SHARD = str(SHARD_ID)                 # the shard's key in the task file's `shards`
# the main study's frozen identity (AMENDMENTS.md, the breadth study's sections 14-15)
TASKS_SHA = "ccd9641d46a05977c5997c41deb2faeb098680d319c780589ab8c9b45d9e4b93"
TASKS_FILE_SHA = "b4e4f4f4be8e50d870ee2f499a48402bffb8c15d94f459fd35950c746d583fe4"
GOLD_TREE = "4f732d6c4f66fcc0fc82a075805ff88f0e19c7e6"
MAIN_CODE_COMMIT = "394b44f39ad291c37b35affcb9de7396954092dc"
MAIN_CONFIG_SHA = "a874099875733b998c694bd9fe0852242929687c46c342b5ea9e618dd014d105"
FREEZE_RECORD = "harness/experiments/r4/breadth/QUALITY_FREEZE.json"
LOCK = "harness/experiments/r4/quality/requirements.lock"
TOOL_PYTHON = "3.12"                  # the frozen request (QUALITY_FREEZE.json tool_python); resolves to PYTHON_PINNED only
PYTHON_PINNED = "3.12.13"             # as the main study's task environments (r4/pyruntime.py)
UV_PINNED = "0.13.10"
DEADLINE_H = 3.0                      # checks not started by then are recorded as skipped (the evaluation incomplete)
WORK = "/kaggle/working"
SCE_DIR = f"{WORK}/SCE"
PUSH_WT = f"{WORK}/SCE_quality_push"
BIG = "/tmp/r4q"
PY_DIR = f"{BIG}/python"              # the managed interpreter's own install directory
INPUTS = f"{BIG}/inputs/{STAGE}"      # a read-only copy of the results folder, outside the checkout
OUT = f"{BIG}/out/{STAGE}_quality"
PREV = f"{BIG}/previous/{STAGE}_quality"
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


if SHARD_ID not in range(1, N_SHARDS + 1):
    abort(f"set SHARD_ID to one of 1..{N_SHARDS} (got {SHARD_ID!r})")
print("=" * 64)
print(f"PRISM breadth main study: quality evaluation of shard {SHARD_ID}/{N_SHARDS} -> {OUT_PATH}")
print("=" * 64, flush=True)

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


def rev(spec):
    return run(["git", "rev-parse", "-q", "--verify", spec], cwd=SCE_DIR, capture=True, check=False).stdout.strip()


def show(spec):
    r = subprocess.run(["git", "show", spec], cwd=SCE_DIR, capture_output=True)
    return r.stdout if r.returncode == 0 else None


quality_tree = rev("HEAD:harness/experiments/r4/quality")
freeze = json.load(open(os.path.join(SCE_DIR, FREEZE_RECORD)))
if quality_tree != freeze["tree"]:
    abort(f"the evaluator at {EVAL_COMMIT[:8]} (tree {quality_tree}) is not the frozen one ({freeze['tree']}); "
          "running another evaluator is a protocol deviation that needs the user's decision")
if rev("HEAD:harness/experiments/r3") != freeze["harness_r3_tree"]:
    abort(f"the harness (r3) at {EVAL_COMMIT[:8]} is not the frozen one ({freeze['harness_r3_tree']})")
TOOLS = freeze["tools"]
MAX_FILES, MYPY = freeze["settings"]["max_files"], freeze["settings"]["mypy"]     # the frozen settings
print(f"[ok] the frozen evaluator: tree {quality_tree}, r3 tree {freeze['harness_r3_tree']}", flush=True)

print(f"[check] shard {SHARD_ID}'s results are complete, and the frozen task file and answer keys", flush=True)
results_commit = rev(f"origin/{BRANCH}")
RES = f"origin/{BRANCH}:reports/r4/{STAGE}"
tasks_bytes = show(f"origin/{BRANCH}:{TASKS}") or b""
if hashlib.sha256(tasks_bytes).hexdigest() != TASKS_FILE_SHA:
    abort(f"the task file on the branch is not the frozen one ({TASKS_FILE_SHA[:12]})")
doc = json.loads(tasks_bytes)
if hashlib.sha256(json.dumps(doc["tasks"], sort_keys=True).encode()).hexdigest() != TASKS_SHA:
    abort("the task list on the branch is not the frozen one")
if rev(f"origin/{BRANCH}:{GOLD}") != GOLD_TREE:
    abort(f"the answer keys on the branch ({GOLD}) are not the frozen tree {GOLD_TREE}")
PLANNED = [f"{t}__{a}__{s}" for t, s, a in doc["shards"][SHARD]]
not_ready = []
progress = json.loads(show(f"{RES}/progress.json") or b"null")
if not progress:
    not_ready.append("no progress.json (the shard has not finished or not been pushed)")
else:
    if (progress.get("runs_done"), progress.get("runs_total")) != (RUNS_PER_SHARD, RUNS_PER_SHARD):
        not_ready.append(f"progress {progress.get('runs_done')}/{progress.get('runs_total')}")
    if progress.get("code") != MAIN_CODE_COMMIT or progress.get("config_sha256") != MAIN_CONFIG_SHA:
        not_ready.append(f"the results are not from the pinned main-study cell ({progress.get('code')}, "
                         f"{progress.get('config_sha256')})")
missing = [r for r in PLANNED if not rev(f"{RES}/{r}.score.json")]
if len(PLANNED) != RUNS_PER_SHARD or missing:
    not_ready.append(f"{len(missing)} of {len(PLANNED)} planned runs have no score file: {missing[:4]}")
health = (show(f"{RES}/health.log") or b"").decode(errors="replace").strip().splitlines()
try:
    health_ok = json.loads(health[-1]).get("continue") is True
except (ValueError, IndexError, AttributeError):
    health_ok = False
if not health_ok:
    not_ready.append("the shard's health check is absent or did not pass")
if rev(f"{RES}/STOPPED.json"):
    not_ready.append("the shard has a STOPPED.json")
if not_ready:
    abort(f"shard {SHARD_ID} is not ready for its quality evaluation (nothing evaluated, nothing pushed): "
          + "; ".join(not_ready))
print(f"[ok] {STAGE}: {RUNS_PER_SHARD}/{RUNS_PER_SHARD} runs at {MAIN_CODE_COMMIT[:8]}, health passed; task file "
      f"{TASKS_FILE_SHA[:12]}, answer keys {GOLD_TREE[:12]}", flush=True)

print(f"[check] an earlier quality evaluation of {STAGE}", flush=True)
shutil.rmtree(PREV, ignore_errors=True)
earlier = json.loads(show(f"origin/{BRANCH}:{OUT_PATH}/cell_run.json") or b"null")
if earlier and earlier.get("evaluation_complete") is True:
    abort(f"{OUT_PATH} already holds a complete evaluation (results {str(earlier.get('results_commit'))[:8]}, "
          f"eval {str(earlier.get('eval_commit'))[:8]}); it is never repeated or overwritten. Nothing done.")
if rev(f"origin/{BRANCH}:{OUT_PATH}"):
    os.makedirs(PREV, exist_ok=True)
    run(f"git archive origin/{BRANCH} {OUT_PATH} | tar -x -C {PREV} --strip-components=3", cwd=SCE_DIR)
    print(f"[resume] an earlier, incomplete evaluation is kept in previous_attempts/ "
          f"({(earlier or {}).get('incomplete_reasons') or 'no cell_run.json'})", flush=True)
else:
    print("[ok] none", flush=True)

print(f"[setup] the results to evaluate: origin/{BRANCH}:reports/r4/{STAGE}", flush=True)
if os.path.isdir(INPUTS):
    run(["chmod", "-R", "u+w", INPUTS])
shutil.rmtree(INPUTS, ignore_errors=True)
os.makedirs(os.path.dirname(INPUTS), exist_ok=True)
run(f"git archive {results_commit} reports/r4/{STAGE} | tar -x -C {BIG}/inputs --strip-components=2", cwd=SCE_DIR)
# read-only; root ignores the bits, so the evaluator's before/after digests are the real check
run(["chmod", "-R", "a-w", INPUTS])
open(f"{BIG}/tasks.json", "wb").write(tasks_bytes)
shutil.rmtree(f"{BIG}/gold", ignore_errors=True)
run(f"mkdir -p {BIG}/gold && git archive {results_commit} {GOLD} | tar -x -C {BIG}/gold --strip-components=5",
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

FREEZE_BEFORE = None
if not PENDING_STOP:
    print("[check] the evaluator's own freeze check, before the evaluation", flush=True)
    from harness.experiments.r4.quality import evaluate as quality_evaluate  # noqa: E402
    FREEZE_BEFORE = quality_evaluate.freeze_check(quality_evaluate.versions(f"{TOOL_VENV}/bin/python"),
                                                  os.path.join(SCE_DIR, FREEZE_RECORD))
    if FREEZE_BEFORE.get("status") != "match":
        stop_runtime([f"the evaluator's freeze check: {FREEZE_BEFORE.get('status')} "
                      f"{FREEZE_BEFORE.get('differences') or FREEZE_BEFORE.get('reason')}"])
        PENDING_STOP[-1]["stopped"] = "the evaluator's freeze check did not match; nothing was evaluated"
        json.dump(PENDING_STOP[-1], open(f"{OUT}/STOPPED.json", "w"), indent=1)
    else:
        print("[ok] freeze check: match (sources, harness dependencies, lock, tools, rules)", flush=True)

print("[setup] the task repositories", flush=True)
TASK_BY_ID = {t["id"]: t for t in doc["tasks"]}
clones = []
for name in sorted({TASK_BY_ID[r.split("__")[0]]["repo"] for r in PLANNED}):     # this shard's repositories only
    path = f"{BIG}/repos/{name}"
    if not os.path.isdir(f"{path}/.git"):
        run(["git", "clone", "-q", doc["repo_urls"][name], path], env=GIT_ENV)
    clones.append(f"{name}={path}")

t = time.time()
rc = "not run"
if PENDING_STOP:
    print("[STOPPED] nothing evaluated: " + "; ".join(PENDING_STOP[0]["problems"]), file=sys.stderr, flush=True)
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
PY_RUNTIME_AFTER, incomplete = None, []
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
    # is the evaluation complete? (findings themselves are never judged here)
    if rc != 0:
        incomplete.append(f"evaluator exit status {rc}")
    if os.path.exists(f"{OUT}/evaluator_error.txt"):
        incomplete.append("evaluator_error.txt")
    if problems:
        incomplete.append("runtime mismatch")
    try:
        q = json.load(open(f"{OUT}/quality.json"))
        if (q.get("freeze_check") or {}).get("status") != "match":
            incomplete.append(f"freeze check {(q.get('freeze_check') or {}).get('status')}")
        if q.get("inputs_unchanged") is not True:
            incomplete.append("inputs changed during the evaluation")
        if q.get("planned_runs") != RUNS_PER_SHARD:
            incomplete.append(f"planned runs {q.get('planned_runs')}, expected {RUNS_PER_SHARD}")
        statuses = {}
        for run_rec in (q.get("runs") or {}).values():
            for c in (run_rec.get("checks") or {}).values():
                statuses[c.get("status")] = statuses.get(c.get("status"), 0) + 1
        if statuses.get("skipped"):
            incomplete.append(f"{statuses['skipped']} checks skipped (deadline)")
        CHECK_STATUS = statuses
        ARTIFACT_STATES = (q.get("coverage") or {}).get("artifact_states")
    except (OSError, ValueError) as exc:
        incomplete.append(f"no readable quality.json ({type(exc).__name__})")
        CHECK_STATUS = ARTIFACT_STATES = None
else:
    CHECK_STATUS = ARTIFACT_STATES = None
os.makedirs(OUT, exist_ok=True)
if os.path.isdir(PREV) and not PENDING_STOP:      # an earlier, incomplete evaluation: kept, never discarded
    kept = os.path.join(PREV, "previous_attempts")
    n = 1 + max([int(d) for d in os.listdir(kept) if d.isdigit()] if os.path.isdir(kept) else [0])
    dst = os.path.join(OUT, "previous_attempts")
    if os.path.isdir(kept):
        shutil.copytree(kept, dst, dirs_exist_ok=True)
    shutil.copytree(PREV, os.path.join(dst, str(n)), ignore=shutil.ignore_patterns("previous_attempts"))
json.dump({"eval_commit": EVAL_COMMIT, "quality_tree": quality_tree, "results_commit": results_commit,
           "stage": STAGE, "shard": SHARD, "planned_runs": PLANNED, "tools": TOOLS, "tool_python": TOOL_PYTHON,
           "max_files": MAX_FILES, "mypy": MYPY, "deadline_h": DEADLINE_H, "python_runtime": PY_RUNTIME,
           "python_runtime_after": PY_RUNTIME_AFTER, "freeze_check_before": FREEZE_BEFORE,
           "main_results": {"code": MAIN_CODE_COMMIT, "config_sha256": MAIN_CONFIG_SHA, "tasks_sha256": TASKS_SHA,
                            "tasks_file_sha256": TASKS_FILE_SHA, "gold_tree": GOLD_TREE},
           "rc": rc, "evaluation_complete": not PENDING_STOP and not incomplete,
           "incomplete_reasons": ["stopped before the evaluation"] if PENDING_STOP else incomplete,
           "check_status": CHECK_STATUS, "artifact_states": ARTIFACT_STATES,
           "seconds": round(time.time() - t, 1), "cell_seconds": round(time.time() - T0, 1)},
          open(f"{OUT}/cell_run.json", "w"), indent=1)
print(f"[run] rc {rc} in {time.time() - t:.0f}s; check status {CHECK_STATUS}; artifact states {ARTIFACT_STATES}",
      flush=True)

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
    time.sleep(min(2 ** (attempt + 1), 60) + 3 * SHARD_ID)
else:
    print(f"[push] FAILED - the evaluation is still in {OUT}", flush=True)

if PENDING_STOP:
    abort("STOPPED before the evaluation: " + "; ".join(PENDING_STOP[0]["problems"]))
elif incomplete:
    abort(f"the evaluation of {STAGE} is INCOMPLETE ({'; '.join(incomplete)}); it is pushed and marked so in "
          f"cell_run.json. Run the cell again with the same SHARD_ID to repeat it (this attempt is kept).")
print(f"\n=== {STAGE} quality evaluation COMPLETE ({RUNS_PER_SHARD} runs): {OUT_PATH} ===", flush=True)
