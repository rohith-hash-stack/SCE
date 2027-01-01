# ============================================================
# PRISM breadth study: the ISOLATED QUALITY EVALUATION of finished MAIN-STUDY SHARDS
# (harness/experiments/r4/breadth/QUALITY.md; AMENDMENTS.md, the breadth study's sections 8 and 16). NOT the
# experiment's cell, and never run inside it. Set SHARD_IDS below (a group of shards, evaluated one after another in
# this session, e.g. [1, 3, 4]); nothing else is to be edited.
#
# What it does, for each shard K of the group: reads reports/r4/breadth_shard<K>/ as it is on the branch (score files,
# transcripts, final_state/ records), rebuilds each run's START, FINAL and the reference (GOLD) states in temporary
# worktrees, runs the frozen deterministic checks (functional regression, code quality, security, agent behaviour,
# final response), and pushes its own folder reports/r4/breadth_shard<K>_quality/ before the next shard starts. It
# never writes into reports/r4/breadth_shard<K>/, never runs an agent, never re-scores, and changes no outcome. Every
# input file's sha256 is compared before and after (quality.json: inputs_unchanged).
#
# CPU only: no GPU, no model. Run it in its own Kaggle session (Accelerator: None), after the shards' results are
# pushed and validated. Settings: Internet ON, secret GITHUB_TOKEN. Paste this whole file into ONE notebook cell.
#
# Once for the session (on failure: a STOPPED note pushed for every shard of the group, nothing evaluated):
#   - the evaluator at EVAL_COMMIT has the frozen tree and the frozen r3 harness tree (QUALITY_FREEZE.json);
#   - the task file and the answer keys on the branch are the frozen ones (sha256; git tree);
#   - the Python runtime is uv-managed CPython 3.12.13 only (r4/pyruntime.py; protocol note, 2026-11-30), for the
#     tools' environment and for every task environment A2 rebuilds through r3/pybuild.py;
#   - the tools installed from the hashed requirements.lock have the frozen versions;
#   - the evaluator's own freeze check (sources, harness dependencies, lock, tools, rules) gives `match`.
# For each shard, in the order given; one shard's problem never changes another's results:
#   - skipped, nothing pushed, if its results are not complete (progress.json 24/24 at the main study's pinned commit
#     and configuration, every planned run's score file, the health check passed, no STOPPED.json), or if it already
#     has a complete evaluation (a complete evaluation is never repeated or overwritten);
#   - not started, and nor are the shards after it, if the session's time left is less than one shard's limit
#     (the frozen 3-hour deadline + 30 minutes): run the cell again with those shards;
#   - the Python runtime verified again; on a difference: its STOPPED note pushed, and the group stops;
#   - evaluated, then cell_run.json records `evaluation_complete` and, if not, why (an evaluator error, the deadline,
#     a freeze or runtime difference, changed inputs, a different number of planned runs), and the folder is pushed.
#     An earlier incomplete evaluation is kept, copied into previous_attempts/<n>/ of the new folder.
# At the end: one line per shard (evaluated complete / incomplete, skipped and why, not started, stopped), also
# written to reports/r4/breadth_quality_sessions/<time>/<time>.json. Before the set-up, the cell lists which shards of
# the group can be evaluated, and stops (nothing pushed) if none can.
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
SHARD_IDS = []                        # SET THIS: the shards of this session, e.g. [1, 3, 4] (at most 3 recommended)
BRANCH = "feature/option3-contract-axis"
EVAL_COMMIT = "394b44f39ad291c37b35affcb9de7396954092dc"   # the main study's frozen commit; quality tree 25c461f2
REPO_URL = "https://github.com/rohith-hash-stack/SCE.git"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
N_SHARDS, RUNS_PER_SHARD = 8, 24
TASKS = "harness/experiments/r4/breadth/tasks.json"
GOLD = "harness/experiments/r4/breadth/gold"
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
DEADLINE_H = 3.0                      # per shard: checks not started by then are skipped (the evaluation incomplete)
SESSION_HOURS = 11.5                  # Kaggle's session limit, with a margin
SHARD_LIMIT_H = DEADLINE_H + 0.5      # the most one shard can take (the evaluator's deadline + its process timeout)
WORK = "/kaggle/working"
SCE_DIR = f"{WORK}/SCE"
PUSH_WT = f"{WORK}/SCE_quality_push"
BIG = "/tmp/r4q"
PY_DIR = f"{BIG}/python"              # the managed interpreter's own install directory
TOOL_VENV = f"{BIG}/toolvenv"
GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")
T0 = time.time()


def paths(k):
    """Shard k's names: STAGE, the task file's shard key, the read-only input copy, the output, the kept earlier
    attempt, and the pushed folder."""
    stage = f"breadth_shard{k}"
    return {"STAGE": stage, "SHARD": str(k), "INPUTS": f"{BIG}/inputs/{stage}", "OUT": f"{BIG}/out/{stage}_quality",
            "PREV": f"{BIG}/previous/{stage}_quality", "OUT_PATH": f"reports/r4/{stage}_quality"}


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


if not SHARD_IDS or any(k not in range(1, N_SHARDS + 1) for k in SHARD_IDS) or len(set(SHARD_IDS)) != len(SHARD_IDS):
    abort(f"set SHARD_IDS to distinct shards among 1..{N_SHARDS} (got {SHARD_IDS!r})")
print("=" * 64)
print(f"PRISM breadth main study: quality evaluation of shards {SHARD_IDS} (one after another)")
if len(SHARD_IDS) * SHARD_LIMIT_H > SESSION_HOURS:
    print(f"[note] {len(SHARD_IDS)} shards x up to {SHARD_LIMIT_H} h may exceed the session ({SESSION_HOURS} h): a "
          "shard is started only if it can finish; any not started are listed at the end", flush=True)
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

print("[check] the frozen task file and answer keys on the branch", flush=True)
tasks_bytes = show(f"origin/{BRANCH}:{TASKS}") or b""
if hashlib.sha256(tasks_bytes).hexdigest() != TASKS_FILE_SHA:
    abort(f"the task file on the branch is not the frozen one ({TASKS_FILE_SHA[:12]})")
doc = json.loads(tasks_bytes)
if hashlib.sha256(json.dumps(doc["tasks"], sort_keys=True).encode()).hexdigest() != TASKS_SHA:
    abort("the task list on the branch is not the frozen one")
if rev(f"origin/{BRANCH}:{GOLD}") != GOLD_TREE:
    abort(f"the answer keys on the branch ({GOLD}) are not the frozen tree {GOLD_TREE}")
TASK_BY_ID = {t["id"]: t for t in doc["tasks"]}
os.makedirs(BIG, exist_ok=True)
open(f"{BIG}/tasks.json", "wb").write(tasks_bytes)
shutil.rmtree(f"{BIG}/gold", ignore_errors=True)
run(f"mkdir -p {BIG}/gold && git archive origin/{BRANCH} {GOLD} | tar -x -C {BIG}/gold --strip-components=5",
    cwd=SCE_DIR)
print(f"[ok] task file {TASKS_FILE_SHA[:12]}, answer keys {GOLD_TREE[:12]}", flush=True)


def shard_ready(k):
    """Shard k's results: the reasons it is not ready for its quality evaluation (none: an empty list)."""
    res = f"origin/{BRANCH}:reports/r4/breadth_shard{k}"
    planned = [f"{t}__{a}__{s}" for t, s, a in doc["shards"][str(k)]]
    not_ready = []
    progress = json.loads(show(f"{res}/progress.json") or b"null")
    if not progress:
        not_ready.append("no progress.json (the shard has not finished or not been pushed)")
    else:
        if (progress.get("runs_done"), progress.get("runs_total")) != (RUNS_PER_SHARD, RUNS_PER_SHARD):
            not_ready.append(f"progress {progress.get('runs_done')}/{progress.get('runs_total')}")
        if progress.get("code") != MAIN_CODE_COMMIT or progress.get("config_sha256") != MAIN_CONFIG_SHA:
            not_ready.append(f"the results are not from the pinned main-study cell ({progress.get('code')}, "
                             f"{progress.get('config_sha256')})")
    missing = [r for r in planned if not rev(f"{res}/{r}.score.json")]
    if len(planned) != RUNS_PER_SHARD or missing:
        not_ready.append(f"{len(missing)} of {len(planned)} planned runs have no score file: {missing[:4]}")
    health = (show(f"{res}/health.log") or b"").decode(errors="replace").strip().splitlines()
    try:
        health_ok = json.loads(health[-1]).get("continue") is True
    except (ValueError, IndexError, AttributeError):
        health_ok = False
    if not health_ok:
        not_ready.append("the shard's health check is absent or did not pass")
    if rev(f"{res}/STOPPED.json"):
        not_ready.append("the shard has a STOPPED.json")
    return planned, not_ready


def push(out, out_path, message, k):
    if not os.path.isdir(PUSH_WT):
        run(["git", "worktree", "add", "-f", "--detach", PUSH_WT, f"origin/{BRANCH}"], cwd=SCE_DIR)
    for attempt in range(8):
        run(["git", "fetch", "-q", "origin", BRANCH], cwd=SCE_DIR, check=False, env=GIT_ENV)
        run(["git", "checkout", "-q", "--detach", f"origin/{BRANCH}"], cwd=PUSH_WT)
        dst = os.path.join(PUSH_WT, out_path)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(out, dst)
        run(["git", "add", "-f", out_path], cwd=PUSH_WT)          # only this quality folder is ever staged
        if run(["git", "diff", "--cached", "--quiet"], cwd=PUSH_WT, check=False).returncode == 0:
            return True
        run(["git", "-c", "user.email=kaggle@local", "-c", "user.name=Kaggle", "commit", "-q", "-m", message],
            cwd=PUSH_WT)
        if run(["git", "push", "origin", f"HEAD:{BRANCH}"], cwd=PUSH_WT, check=False, env=GIT_ENV).returncode == 0:
            print(f"[push] ok: {out_path}", flush=True)
            return True
        time.sleep(min(2 ** (attempt + 1), 60) + 3 * k)
    print(f"[push] FAILED - {out_path} is still in {out}", flush=True)
    return False


def push_stopped(k, problems, stopped):
    """A STOPPED note for shard k (nothing evaluated): reports/r4/breadth_shard<k>_quality_STOPPED/STOPPED.json."""
    p = paths(k)
    out = p["OUT"] + "_STOPPED"
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    json.dump({"stopped": stopped, "expected_python": PYTHON_PINNED, "expected_uv": UV_PINNED, "install_dir": PY_DIR,
               "problems": problems, "eval_commit": EVAL_COMMIT, "stage": p["STAGE"], "shard": p["SHARD"],
               "group": SHARD_IDS, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
              open(f"{out}/STOPPED.json", "w"), indent=1)
    return push(out, p["OUT_PATH"] + "_STOPPED", f"r4 {p['STAGE']}: quality evaluation STOPPED @ {EVAL_COMMIT[:8]}",
                k)


print("[check] which shards of the group can be evaluated (before the set-up)", flush=True)
TO_EVALUATE = []
for k in SHARD_IDS:
    _, why = shard_ready(k)
    done = json.loads(show(f"origin/{BRANCH}:{paths(k)['OUT_PATH']}/cell_run.json") or b"null")
    state = "not ready: " + "; ".join(why) if why else \
        ("already evaluated completely" if done and done.get("evaluation_complete") is True else "to evaluate")
    print(f"  shard {k}: {state}", flush=True)
    if state == "to evaluate":
        TO_EVALUATE.append(k)
if not TO_EVALUATE:
    abort(f"no shard of {SHARD_IDS} can be evaluated now (nothing done, nothing pushed); see above")

print("[setup] the harness (for its environment builder and tree snapshot) and uv", flush=True)
run([sys.executable, "-m", "pip", "install", "-q", "-e", ".", f"uv=={UV_PINNED}", "packaging"], cwd=SCE_DIR)
env = dict(os.environ, PYTHONPATH=os.pathsep.join([SCE_DIR, os.path.join(SCE_DIR, "src")]),
           PYTHONDONTWRITEBYTECODE="1",
           PATH=os.pathsep.join([os.path.dirname(sys.executable), os.path.expanduser("~/.local/bin"),
                                 os.environ.get("PATH", "")]))
env.pop("GITHUB_TOKEN", None)
PENDING_STOP = []
print(f"[setup] the Python interpreter: uv-managed CPython {PYTHON_PINNED} only, checked before the evaluation",
      flush=True)
if not os.path.exists(os.path.join(SCE_DIR, "harness/experiments/r4/pyruntime.py")):
    abort(f"EVAL_COMMIT {EVAL_COMMIT[:8]} has no harness/experiments/r4/pyruntime.py (the Python pin)")
sys.path.insert(0, SCE_DIR)
from harness.experiments.r4 import pyruntime  # noqa: E402
if (pyruntime.PYTHON, pyruntime.UV) != (PYTHON_PINNED, UV_PINNED):
    abort(f"pyruntime pins Python {pyruntime.PYTHON} / uv {pyruntime.UV}, the cell {PYTHON_PINNED} / {UV_PINNED}")
try:
    PY_RUNTIME = pyruntime.prepare(PY_DIR, env)
except Exception as exc:
    PY_RUNTIME = {"ok": False, "problems": [f"{type(exc).__name__}: {exc}"]}
if not PY_RUNTIME.get("ok"):
    PENDING_STOP.append(("the Python runtime check failed; nothing was evaluated", PY_RUNTIME["problems"]))
else:
    env = pyruntime.child_env(PY_DIR, env)        # uv (tools venv, pybuild's rebuilds) selects only that interpreter
    print(f"[ok] Python {PY_RUNTIME['python_version']} at {PY_RUNTIME['python_executable']} "
          f"(sha256 {PY_RUNTIME['python_executable_sha256'][:12]}), {PY_RUNTIME['uv']}; "
          f"refused: {', '.join(PY_RUNTIME['refused'])}", flush=True)

if not PENDING_STOP:
    print("[setup] the quality tools, pinned, in their own environment", flush=True)
    shutil.rmtree(TOOL_VENV, ignore_errors=True)
    run(["uv", "venv", "-q", "-p", TOOL_PYTHON, TOOL_VENV], env=env)
    run(["uv", "pip", "install", "-q", "-p", f"{TOOL_VENV}/bin/python", "--require-hashes", "-r",
         os.path.join(SCE_DIR, LOCK)], env=env)
    for k_, v_ in TOOLS.items():
        got = run([f"{TOOL_VENV}/bin/python", "-m", k_, "--version"], capture=True, check=False).stdout
        if v_ not in (got or ""):
            abort(f"{k_}: expected {v_}, got {got!r}")
    probe = run([f"{TOOL_VENV}/bin/python", "-c", pyruntime.PROBE], capture=True, check=False).stdout
    got = json.loads(probe) if probe else {}
    if got.get("version") != PYTHON_PINNED or got.get("base") != PY_RUNTIME["python_executable"]:
        PENDING_STOP.append(("the Python runtime check failed; nothing was evaluated",
                             [f"the tools' environment: Python {got.get('version')!r} at {got.get('base')!r}, "
                              f"expected {PYTHON_PINNED} at {PY_RUNTIME['python_executable']}"]))

FREEZE_BEFORE = None
if not PENDING_STOP:
    print("[check] the evaluator's own freeze check, before the evaluation", flush=True)
    from harness.experiments.r4.quality import evaluate as quality_evaluate  # noqa: E402
    FREEZE_BEFORE = quality_evaluate.freeze_check(quality_evaluate.versions(f"{TOOL_VENV}/bin/python"),
                                                  os.path.join(SCE_DIR, FREEZE_RECORD))
    if FREEZE_BEFORE.get("status") != "match":
        PENDING_STOP.append(("the evaluator's freeze check did not match; nothing was evaluated",
                             [f"freeze check: {FREEZE_BEFORE.get('status')} "
                              f"{FREEZE_BEFORE.get('differences') or FREEZE_BEFORE.get('reason')}"]))
    else:
        print("[ok] freeze check: match (sources, harness dependencies, lock, tools, rules)", flush=True)

if PENDING_STOP:
    stopped, problems = PENDING_STOP[0]
    for k in TO_EVALUATE:                      # the shards that would have been evaluated
        push_stopped(k, problems, stopped)
    abort(f"STOPPED before any evaluation ({stopped}): " + "; ".join(problems))


def verdict(out, rc, problems):
    """Is the evaluation complete? (findings themselves are never judged here)"""
    incomplete = []
    if rc != 0:
        incomplete.append(f"evaluator exit status {rc}")
    if os.path.exists(f"{out}/evaluator_error.txt"):
        incomplete.append("evaluator_error.txt")
    if problems:
        incomplete.append("runtime mismatch")
    statuses = states = None
    try:
        q = json.load(open(f"{out}/quality.json"))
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
        states = (q.get("coverage") or {}).get("artifact_states")
    except (OSError, ValueError) as exc:
        incomplete.append(f"no readable quality.json ({type(exc).__name__})")
    return incomplete, statuses, states


def evaluate_shard(k):
    """Shard k, end to end; its line of the session summary."""
    p = paths(k)
    STAGE, SHARD, INPUTS, OUT, PREV, OUT_PATH = (p[x] for x in ("STAGE", "SHARD", "INPUTS", "OUT", "PREV",
                                                                  "OUT_PATH"))
    print(f"\n{'-' * 64}\n[shard {k}] {STAGE} -> {OUT_PATH}\n{'-' * 64}", flush=True)
    run(["git", "fetch", "-q", "origin", BRANCH], cwd=SCE_DIR, env=GIT_ENV)
    planned, not_ready = shard_ready(k)
    if not_ready:
        print(f"[skip] shard {k} is not ready (nothing evaluated, nothing pushed): {'; '.join(not_ready)}", flush=True)
        return {"shard": k, "status": "skipped: not ready", "why": not_ready}
    earlier = json.loads(show(f"origin/{BRANCH}:{OUT_PATH}/cell_run.json") or b"null")
    if earlier and earlier.get("evaluation_complete") is True:
        print(f"[skip] {OUT_PATH} already holds a complete evaluation; never repeated or overwritten", flush=True)
        return {"shard": k, "status": "skipped: already complete", "results_commit": earlier.get("results_commit")}
    left_h = SESSION_HOURS - (time.time() - T0) / 3600
    if left_h < SHARD_LIMIT_H:
        print(f"[not started] {left_h:.1f} h left in the session, a shard may take {SHARD_LIMIT_H} h", flush=True)
        return {"shard": k, "status": "not started: session time", "hours_left": round(left_h, 2)}
    try:                                           # the Python runtime again, before every shard
        again = pyruntime.verify(PY_DIR, env)
        rt_problems = [] if again["python_executable_sha256"] == PY_RUNTIME["python_executable_sha256"] else \
            ["the interpreter's binary changed"]
    except Exception as exc:
        rt_problems = [f"{type(exc).__name__}: {exc}"]
    if rt_problems:
        push_stopped(k, rt_problems, "the Python runtime check before this shard failed; nothing was evaluated")
        return {"shard": k, "status": "STOPPED: Python runtime", "why": rt_problems, "stop_group": True}

    shutil.rmtree(PREV, ignore_errors=True)
    if rev(f"origin/{BRANCH}:{OUT_PATH}"):
        os.makedirs(PREV, exist_ok=True)
        run(f"git archive origin/{BRANCH} {OUT_PATH} | tar -x -C {PREV} --strip-components=3", cwd=SCE_DIR)
        print(f"[resume] an earlier, incomplete evaluation is kept in previous_attempts/ "
              f"({(earlier or {}).get('incomplete_reasons') or 'no cell_run.json'})", flush=True)
    results_commit = rev(f"origin/{BRANCH}")
    print(f"[setup] the results to evaluate: {results_commit[:8]}:reports/r4/{STAGE}", flush=True)
    if os.path.isdir(INPUTS):
        run(["chmod", "-R", "u+w", INPUTS])
    shutil.rmtree(INPUTS, ignore_errors=True)
    os.makedirs(os.path.dirname(INPUTS), exist_ok=True)
    run(f"git archive {results_commit} reports/r4/{STAGE} | tar -x -C {BIG}/inputs --strip-components=2",
        cwd=SCE_DIR)
    run(["chmod", "-R", "a-w", INPUTS])    # root ignores the bits: the evaluator's before/after digests are the check
    clones = []
    for name in sorted({TASK_BY_ID[r.split("__")[0]]["repo"] for r in planned}):     # this shard's repositories only
        path = f"{BIG}/repos/{name}"
        if not os.path.isdir(f"{path}/.git"):
            run(["git", "clone", "-q", doc["repo_urls"][name], path], env=GIT_ENV)
        clones.append(f"{name}={path}")

    print("[run] the evaluation", flush=True)
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    t = time.time()
    cmd = [sys.executable, "-B", "-m", "harness.experiments.r4.quality.evaluate", INPUTS, f"{BIG}/tasks.json", OUT,
           *clones, "--cache", f"{BIG}/cache", "--gold", f"{BIG}/gold", "--tool-python", f"{TOOL_VENV}/bin/python",
           "--max-files", str(MAX_FILES), "--deadline", str(int(DEADLINE_H * 3600)), *(["--mypy"] if MYPY else []),
           "--shard", SHARD, "--freeze-record", os.path.join(SCE_DIR, FREEZE_RECORD)]
    try:
        rc = subprocess.run(cmd, cwd=SCE_DIR, env=env, timeout=int(DEADLINE_H * 3600) + 1800).returncode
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
    if problems:
        print(f"[RUNTIME MISMATCH] {problems}: this evaluation is not valid for the main study", file=sys.stderr,
              flush=True)
        json.dump({"ok": False, "problems": problems, "expected_python": PYTHON_PINNED},
                  open(f"{OUT}/RUNTIME_MISMATCH.json", "w"), indent=1)
    incomplete, statuses, states = verdict(OUT, rc, problems)
    if os.path.isdir(PREV):                        # an earlier, incomplete evaluation: kept, never discarded
        kept = os.path.join(PREV, "previous_attempts")
        n = 1 + max([int(d) for d in os.listdir(kept) if d.isdigit()] if os.path.isdir(kept) else [0])
        dst = os.path.join(OUT, "previous_attempts")
        if os.path.isdir(kept):
            shutil.copytree(kept, dst, dirs_exist_ok=True)
        shutil.copytree(PREV, os.path.join(dst, str(n)), ignore=shutil.ignore_patterns("previous_attempts"))
    json.dump({"eval_commit": EVAL_COMMIT, "quality_tree": quality_tree, "results_commit": results_commit,
               "stage": STAGE, "shard": SHARD, "group": SHARD_IDS, "planned_runs": planned, "tools": TOOLS,
               "tool_python": TOOL_PYTHON, "max_files": MAX_FILES, "mypy": MYPY, "deadline_h": DEADLINE_H,
               "python_runtime": PY_RUNTIME, "python_runtime_after": {"ok": not problems, "problems": problems},
               "freeze_check_before": FREEZE_BEFORE,
               "main_results": {"code": MAIN_CODE_COMMIT, "config_sha256": MAIN_CONFIG_SHA, "tasks_sha256": TASKS_SHA,
                                "tasks_file_sha256": TASKS_FILE_SHA, "gold_tree": GOLD_TREE},
               "rc": rc, "evaluation_complete": not incomplete, "incomplete_reasons": incomplete,
               "check_status": statuses, "artifact_states": states, "seconds": round(time.time() - t, 1),
               "cell_seconds": round(time.time() - T0, 1)}, open(f"{OUT}/cell_run.json", "w"), indent=1)
    print(f"[shard {k}] rc {rc} in {time.time() - t:.0f}s; check status {statuses}; "
          f"{'COMPLETE' if not incomplete else 'INCOMPLETE: ' + '; '.join(incomplete)}", flush=True)
    pushed = push(OUT, OUT_PATH, f"r4 {STAGE}: quality evaluation @ {EVAL_COMMIT[:8]}", k)
    return {"shard": k, "status": "evaluated: complete" if not incomplete else "evaluated: INCOMPLETE",
            "why": incomplete, "pushed": pushed, "seconds": round(time.time() - t, 1), "check_status": statuses,
            "stop_group": bool(problems)}


SUMMARY = []
for i, k in enumerate(SHARD_IDS):
    line = evaluate_shard(k)
    SUMMARY.append(line)
    if line.get("stop_group"):
        SUMMARY += [{"shard": j, "status": "not started: the group stopped (Python runtime)"} for j in SHARD_IDS[i + 1:]]
        break
    if line["status"] == "not started: session time":
        SUMMARY += [{"shard": j, "status": "not started: session time"} for j in SHARD_IDS[i + 1:]]
        break

print(f"\n{'=' * 64}\nQuality evaluation session: shards {SHARD_IDS}", flush=True)
for line in SUMMARY:
    print(f"  shard {line['shard']}: {line['status']}" + (f" ({'; '.join(map(str, line['why']))})"
                                                         if line.get("why") else ""), flush=True)
session = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
SESSION_DIR = f"{BIG}/out/breadth_quality_sessions"
os.makedirs(SESSION_DIR, exist_ok=True)
for f in os.listdir(SESSION_DIR):
    os.remove(os.path.join(SESSION_DIR, f))
json.dump({"group": SHARD_IDS, "eval_commit": EVAL_COMMIT, "summary": SUMMARY,
           "cell_seconds": round(time.time() - T0, 1)}, open(f"{SESSION_DIR}/{session}.json", "w"), indent=1)
push(SESSION_DIR, f"reports/r4/breadth_quality_sessions/{session}", f"r4 breadth quality: session summary {SHARD_IDS}",
     0)
bad = [x for x in SUMMARY if not x["status"].startswith(("evaluated: complete", "skipped: already complete"))]
if bad:
    abort("not every shard of the group is evaluated completely: "
          + "; ".join(f"shard {x['shard']} {x['status']}" for x in bad) + ". Run the cell again for those shards.")
print("=== every shard of the group is evaluated completely ===", flush=True)
