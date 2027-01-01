# ============================================================
# PRISM MENU STUDY, WAVE 2 ON THE SECOND PIN (docs/r4/main_menu/PLAN.md and AMENDMENT_1.md), one shard per session.
# 30 tasks (harness/experiments/r4/breadth/tasks_v4.json) x 3 seeds (901, 902, 903) x 2 arms (BASELINE_LSP,
# PRISM_GW_M) = 180 runs, in 6 shards of 15 (task, seed) blocks = 30 runs. THIS CELL RUNS WAVE 2 ONLY: shards 3, 4, 5
# and 6 (seeds 902 and 903, 120 runs). Wave 1 (shards 1-2, seed 901) ran with kaggle/r4_menu_wave1_cell.py on the same
# pin; its checkpoint passed (reports/r4/menu_main_wave1/wave1_check.json).
# This cell is kaggle/r4_menu_wave1_cell.py with only the accepted shards (WAVE, WAVE_SHARDS), these comments and the
# final message changed. The config (and its sha) is wave 1's, unchanged, and checked: the analysis requires every
# shard to record the same config.
# The plan is docs/r4/main_menu/plan.json at the code pin (sha-checked); a block runs both arms back to back, the arm
# order alternating (counterbalanced).
#
# Differences from kaggle/r4_v3_main_cell.py (the V3 main study), and only these:
#   1. the code: commit 4cf9279d (amendment 1), whose src and harness trees are 727926d3's (PRISM_GW_M with the
#      f-string fix, outline pointers, text mentions in the live worklist and pointer logging), plus the plan, the
#      frozen analysis and the wave 1 check (docs/r4/main_menu/). The first pin (b189a36a) ran into
#      reports/r4/menu_main_shard1..2: a pilot, never analysed.
#   2. the arms: BASELINE_LSP and PRISM_GW_M (the 3-tool menu and the live worklist) instead of PRISM_GW_C.
#   3. the tasks: tasks_v4.json (file and task list sha-checked) instead of the frozen tasks.json minus two.
#   4. the run plan: seeds 901-903, 6 shards of 30 runs, from docs/r4/main_menu/plan.json; this cell accepts shards
#      1 and 2 only.
#   5. results go to reports/r4/menu_main_p2_shard<SHARD_ID>.
# Everything else is the V3 main cell's: --harness-version 3, the model and its layers, Ollama 0.34.0 and its
# environment, 2 x T4, Python 3.12.13 / uv 0.13.10, the tokenizer, the flags (--ledger --phase1 --raw-tools --feedback
# --guards --edit-fix --gateway-families --record-final), turn cap 60, budget 1,000,000 tokens, the raw-template
# pre-flight (both arms), one process per run, checkpoint pushes every 15 minutes, and the shard health check.
#
# SET SHARD_ID (3, 4, 5 or 6) below; nothing else is to be edited. A session stopped by its limit continues when the cell is
# run again with the same SHARD_ID (finished runs are kept and never repeated; a run that exited with an error is
# retried). Approved by the user 2026-12-09 ("Approved—go ahead with this plan ... generate the Kaggle cells for
# Wave 1 (Shards 1 and 2) only"); amendment 1 approved 2026-12-10 ("Go ahead with Option 1: implement these changes,
# cut the new pin, and update the Wave 1 cell so I can re-run Seed 901 on Kaggle"); wave 2 approved 2026-12-11
# ("Approve Wave 2: Generate and push the Wave 2 Kaggle cell restricted to Shards 3-6 (Seeds 902 and 903, 120 runs) on
# pin 4cf9279d").
# Settings: Accelerator GPU T4 x2, Internet ON, secret GITHUB_TOKEN. Paste this whole file into ONE cell.
# ============================================================

import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

# ---------- Config (pinned) ----------
BRANCH = "feature/option3-contract-axis"
CODE_COMMIT = "4cf9279d3e57ec024f5cab6577b5c69d7254ed17"   # amendment 1; code trees = 727926d3 (the second pin)
CODE_TREES = {"src": "5ec793ac0850dc3b376c4f8c06dc35f4d64e2c3b", "harness": "4a2db9dec25248c84f05101157842819bcd70476"}
HARNESS_VERSION = "3"
REPO_URL = "https://github.com/rohith-hash-stack/SCE.git"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
SHARD_ID = None                       # SET THIS: 3, 4, 5 or 6 (one Kaggle session per shard)
WAVE = 2
WAVE_SHARDS = (3, 4, 5, 6)            # wave 2 only (wave 1, shards 1-2, is done)
STUDY_CONFIG_SHA = "fe51e3fe7740eab878c2392c111f3b2e4fc6666f898d87fe0b1281572d588121"   # wave 1's progress.json
N_SHARDS = 6
RUNS_PER_SHARD = 30
MAIN_RUNS = 180
SEEDS_EARLIER = [42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 401, 402, 403, 601, 602, 801, 802, 803]   # never reused
SEEDS_MAIN = [901, 902, 903]
EXCLUDED = ["bd-delete-07", "bd-signature-07"]   # docs/r4/TASK_FLAGS.md
PLAN = "docs/r4/main_menu/plan.json"
PLAN_SHA = "dadac5ca755b60bce4959a2e77c3768de34a0b028b7b91ae30167e0c3c39c2e9"   # amendment 1
STAGE = f"menu_main_p2_shard{SHARD_ID}"
ARMS = ("BASELINE_LSP", "PRISM_GW_M")
SUMMARIZER = "devstral-small-2:24b-instruct-2512-q4_K_M"
MODEL_FLAGS = ["--model", SUMMARIZER, "--ledger", "--phase1", "--raw-tools", "--feedback", "--guards", "--edit-fix",
               "--gateway-families", "--record-final", "--harness-version", HARNESS_VERSION]
OLLAMA_VERSION = "0.34.0"
# the registry's manifest for SUMMARIZER, fetched 2026-11-26 (AMENDMENTS "Phase 3b note 1")
MODEL_LAYERS = {"model": "sha256:c580819bed79c92d01a42227bd6d8fd66b9ec60d5329f5eb73f812f156af7807",
                "template": "sha256:580f051b6624bd17f29bb37554ec19feb4ab18cda4f948739016b6a5f300b026",
                "params": "sha256:e0daf17ff83eace4813f9e8554b262f6cc33ad880ff8df41a156ff9ef5522ddb"}
PORT = 11434
GPU_GROUP = "0,1"
TOKENIZER_URL = "https://registry.npmjs.org/@lenml/tokenizer-qwen2_5/-/tokenizer-qwen2_5-3.7.2.tgz"
TOKENIZER_SHA = "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539"
TASKS = "harness/experiments/r4/breadth/tasks_v4.json"
TASKS_SHA = "fc84e680bc516c132a0760f8ae686e0c46b0d6b420bbba9f7ff7ba5095c9f850"        # sha256 of the task list
TASKS_FILE_SHA = "c4aaa233a28f028ef67e7ca6a50078359edc07293c1cb9b2a5394a65a6534174"   # the file
TURN_CAP = 60
PYTHON_PINNED = "3.12.13"             # every task's environment: uv-managed CPython 3.12.13 only (r4/pyruntime.py)
UV_PINNED = "0.13.10"                 # the uv the pilot ran; it fixes the interpreter build uv downloads
BUDGET_TOKENS = "1000000"
SESSION_HOURS = 11.5
STOP_MARGIN_MIN = 30                  # no run starts later than this before the session limit
DISK_CLEAN_GB = 5
DISK_STOP_GB = 2
CELL_START = time.time()
CHECKPOINT_MIN = 15
WORK = "/kaggle/working"
SCE_DIR = f"{WORK}/SCE"
PUSH_WT = f"{WORK}/SCE_results"
RESULTS_PATH = f"reports/r4/{STAGE}"
BIG = "/tmp/r4menu_p2"
CACHE = f"{BIG}/cache"
PY_DIR = f"{BIG}/python"              # the managed interpreter's own install directory (never cleared)
GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")
CONFIG = {"code": CODE_COMMIT, "trees": CODE_TREES, "harness_version": HARNESS_VERSION, "tasks": TASKS, "tasks_sha256": TASKS_SHA,
          "tasks_file_sha256": TASKS_FILE_SHA, "seeds": SEEDS_MAIN, "arms": ARMS, "plan": PLAN,
          "plan_sha256": PLAN_SHA, "excluded": EXCLUDED, "n_shards": N_SHARDS, "wave": 1, "amendment": 1,   # "wave": 1 as in the config wave 1 recorded (one study config)
          "model": SUMMARIZER, "model_flags": MODEL_FLAGS, "turn_cap": TURN_CAP, "budget_tokens": BUDGET_TOKENS,
          "ollama": OLLAMA_VERSION, "model_layers": MODEL_LAYERS,
          "python": PYTHON_PINNED, "uv": UV_PINNED,
          "ollama_env": {"OLLAMA_NUM_PARALLEL": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0",
                         "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_CONTEXT_LENGTH": "20480"}}
CONFIG_SHA = hashlib.sha256(json.dumps(CONFIG, sort_keys=True).encode()).hexdigest()
if CONFIG_SHA != STUDY_CONFIG_SHA:
    print(f"[ABORT] the config differs from the one wave 1 recorded: {CONFIG_SHA}", file=sys.stderr, flush=True)
    raise SystemExit(1)
print("=" * 64)
print(f"PRISM MENU STUDY (AMENDMENT 1) WAVE {WAVE}, HARNESS V{HARNESS_VERSION}, shard {SHARD_ID}/{N_SHARDS} ({SUMMARIZER}): {RUNS_PER_SHARD} runs, {len(ARMS)} arms "
      f"-> {RESULTS_PATH}")
print(f"config sha {CONFIG_SHA[:12]}")
print("=" * 64, flush=True)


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


if CODE_COMMIT == "SET_AT_PIN" or "SET_AT_PIN" in CODE_TREES.values():
    abort("this cell is not pinned yet (CODE_COMMIT / CODE_TREES); it is for review only")
if SHARD_ID not in WAVE_SHARDS:
    abort(f"this is the wave {WAVE} cell: set SHARD_ID to one of {WAVE_SHARDS} (got {SHARD_ID!r})")


def push_results(message, max_attempts=10):
    for attempt in range(max_attempts):
        run(["git", "fetch", "origin", BRANCH], cwd=SCE_DIR, check=False, env=GIT_ENV)
        run(["git", "checkout", "-q", "--detach", f"origin/{BRANCH}"], cwd=PUSH_WT, check=True)
        dst = os.path.join(PUSH_WT, RESULTS_PATH)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(OUT, dst, ignore=shutil.ignore_patterns("*.sqlite", "*.tmp"))
        run(["git", "add", "-f", RESULTS_PATH], cwd=PUSH_WT)
        if run(["git", "diff", "--cached", "--quiet"], cwd=PUSH_WT, check=False).returncode == 0:
            print("[push] nothing new", flush=True)
            return True
        run(["git", "-c", "user.email=kaggle@local", "-c", "user.name=Kaggle", "commit", "-q", "-m", message],
            cwd=PUSH_WT, check=True)
        r = run(["git", "push", "origin", f"HEAD:{BRANCH}"], cwd=PUSH_WT, check=False, capture=True, env=GIT_ENV)
        if r.returncode == 0:
            print("[push] ok", flush=True)
            return True
        print(f"[push] exit {r.returncode}: {mask((r.stderr or '') + (r.stdout or ''))[-800:]}", flush=True)
        time.sleep(min(2 ** (attempt + 1), 60) + 3 * SHARD_ID)    # shards push their own folders: no conflicts
    print(f"[push] FAILED - results are still in {OUT}", flush=True)
    return False


def stop(msg):
    """A check failed after the results folder exists: write and push a STOPPED note, then abort."""
    with open(os.path.join(OUT, "STOPPED.json"), "w") as fh:
        json.dump({"shard": SHARD_ID, "stopped": msg, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   "runs_done": sum(f.endswith(".score.json") for f in os.listdir(OUT))}, fh, indent=1)
    push_results(f"r4 {STAGE}: STOPPED: {msg[:120]} @ {CODE_COMMIT[:8]}")
    abort(msg)


print("\n[setup] GitHub token", flush=True)
github_token = os.environ.get("GITHUB_TOKEN")
if not github_token:
    try:
        from kaggle_secrets import UserSecretsClient
        github_token = UserSecretsClient().get_secret("GITHUB_TOKEN")
    except Exception as exc:
        abort(f"GITHUB_TOKEN unavailable: {exc}")
if not github_token:
    abort("GITHUB_TOKEN not set")
os.environ["GITHUB_TOKEN"] = github_token
who = json.loads(run(["curl", "-s", "-H", f"Authorization: token {github_token}", "https://api.github.com/user"],
                     capture=True).stdout or "{}")
if who.get("login") != EXPECTED_GITHUB_USER:
    abort(f"token is {who.get('login')!r}")
print(f"[ok] token: {who['login']}", flush=True)

print("\n[setup] Clone and check out the code commit", flush=True)
clone_url = REPO_URL.replace("https://", f"https://x-access-token:{github_token}@")
if not os.path.isdir(f"{SCE_DIR}/.git"):
    run(["git", "clone", clone_url, SCE_DIR], check=True, env=GIT_ENV)
run(["git", "remote", "set-url", "origin", clone_url], cwd=SCE_DIR)
run(["git", "fetch", "origin", BRANCH], cwd=SCE_DIR, check=True, env=GIT_ENV)
run(["git", "checkout", "-q", "-f", "--detach", CODE_COMMIT], cwd=SCE_DIR, check=True)
run(["git", "clean", "-fdx", "-e", RESULTS_PATH], cwd=SCE_DIR, check=True)
got = {p: run(["git", "rev-parse", f"HEAD:{p}"], cwd=SCE_DIR, capture=True).stdout.strip() for p in CODE_TREES}
if got != CODE_TREES:
    abort(f"checked-out code differs from the reviewed commit: {got}")
print(f"[ok] code {CODE_COMMIT[:8]} {got}", flush=True)
if not os.path.isdir(PUSH_WT):
    run(["git", "worktree", "add", "-f", "--detach", PUSH_WT, f"origin/{BRANCH}"], cwd=SCE_DIR, check=True)
OUT = os.path.join(SCE_DIR, RESULTS_PATH)
os.makedirs(OUT, exist_ok=True)
if run(["git", "cat-file", "-e", f"origin/{BRANCH}:{RESULTS_PATH}"], cwd=SCE_DIR, check=False).returncode == 0:
    run(f"git archive origin/{BRANCH} {RESULTS_PATH} | tar -x -C {SCE_DIR}", cwd=SCE_DIR, check=True)
    print(f"[resume] restored {len(os.listdir(OUT))} files", flush=True)

print("\n[setup] Install prism, the tokenizer library and uv", flush=True)
run([sys.executable, "-m", "pip", "install", "-q", "-e", ".", "tokenizers", f"uv=={UV_PINNED}", "packaging",
     "pyflakes==3.2.0", "jedi==0.19.2", "ast-grep-cli==0.39.6"], cwd=SCE_DIR, check=True)
child_env = dict(os.environ, R3_BUDGET_TOKENS=BUDGET_TOKENS,
                 PYTHONPATH=os.pathsep.join([SCE_DIR, os.path.join(SCE_DIR, "src")]), PYTHONDONTWRITEBYTECODE="1",
                 PATH=os.pathsep.join([os.path.dirname(sys.executable), os.path.expanduser("~/.local/bin"),
                                       os.environ.get("PATH", "")]))
if shutil.which("uv", path=child_env["PATH"]) is None:
    abort("uv is not on PATH after installing it")
child_env.pop("GITHUB_TOKEN", None)

print(f"\n[setup] The Python interpreter: uv-managed CPython {PYTHON_PINNED} only, checked before any run", flush=True)
sys.path.insert(0, SCE_DIR)
from harness.experiments.r4 import pyruntime  # noqa: E402

if (pyruntime.PYTHON, pyruntime.UV) != (PYTHON_PINNED, UV_PINNED):
    abort(f"pyruntime pins Python {pyruntime.PYTHON} / uv {pyruntime.UV}, the cell {PYTHON_PINNED} / {UV_PINNED}")
try:
    PY_RUNTIME = pyruntime.prepare(PY_DIR, child_env)
except RuntimeError as exc:
    PY_RUNTIME = {"ok": False, "problems": [str(exc)]}
with open(os.path.join(OUT, "python_runtime.jsonl"), "a") as fh:      # one line per session of this shard
    fh.write(json.dumps(dict(PY_RUNTIME, shard=SHARD_ID, checked_at=time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                                                  time.gmtime()))) + "\n")
if not PY_RUNTIME.get("ok"):
    push_results(f"r4 {STAGE}: STOPPED by the Python runtime check @ {CODE_COMMIT[:8]}")
    abort(f"no run started. Expected uv-managed CPython {PYTHON_PINNED} (uv {UV_PINNED}) in {PY_DIR}; "
          + "; ".join(PY_RUNTIME["problems"]))
child_env = pyruntime.child_env(PY_DIR, child_env)    # every run inherits it: uv selects nothing but that interpreter
print(f"[ok] Python {PY_RUNTIME['python_version']} at {PY_RUNTIME['python_executable']} "
      f"(sha256 {PY_RUNTIME['python_executable_sha256'][:12]}), {PY_RUNTIME['uv']}; "
      f"refused: {', '.join(PY_RUNTIME['refused'])}", flush=True)
os.makedirs(CACHE, exist_ok=True)

print("\n[setup] The Qwen2.5 tokenizer (npm registry tarball, sha256-checked)", flush=True)
TOK_DIR = f"{WORK}/qwen-tokenizer"
TOKENIZER = f"{TOK_DIR}/package/models/tokenizer.json"
if not os.path.exists(TOKENIZER):
    import tarfile
    os.makedirs(TOK_DIR, exist_ok=True)
    tgz = f"{TOK_DIR}/pkg.tgz"
    urllib.request.urlretrieve(TOKENIZER_URL, tgz)
    with tarfile.open(tgz) as tar:
        tar.extract("package/models/tokenizer.json", TOK_DIR)
if hashlib.sha256(open(TOKENIZER, "rb").read()).hexdigest() != TOKENIZER_SHA:
    stop("the tokenizer is not the reviewed one")
child_env["R3_TOKENIZER"] = TOKENIZER
print(f"[ok] tokenizer {TOKENIZER_SHA[:12]}", flush=True)

print("\n[tasks] The reviewed task file (tasks_v4.json), the pre-registered plan, and this shard's runs", flush=True)
file_sha = hashlib.sha256(open(os.path.join(SCE_DIR, TASKS), "rb").read()).hexdigest()
if file_sha != TASKS_FILE_SHA:
    stop(f"the task file is not the reviewed tasks_v4.json: {file_sha}")
doc = json.load(open(os.path.join(SCE_DIR, TASKS)))
got_sha = hashlib.sha256(json.dumps(doc["tasks"], sort_keys=True).encode()).hexdigest()
if got_sha != TASKS_SHA:
    stop(f"the task list is not the reviewed one: {got_sha}")
# the file's header (arms, seeds, shards) is copied from tasks.json and is not used; the plan below is the run plan
if sorted(doc.get("v4", {}).get("excluded", [])) != sorted(EXCLUDED) or len(doc["tasks"]) != 30 \
        or {t["id"] for t in doc["tasks"]} & set(EXCLUDED):
    stop("the task file is not the 30 tasks of tasks_v4.json (the breadth tasks minus the flagged defects)")
TASK_BY_ID = {t["id"]: t for t in doc["tasks"]}
plan_raw = open(os.path.join(SCE_DIR, PLAN), "rb").read()
if hashlib.sha256(plan_raw).hexdigest() != PLAN_SHA:
    stop("the run plan is not the pre-registered one")
plan = json.loads(plan_raw)
if (plan.get("design") != "menu_main" or plan.get("seeds") != SEEDS_MAIN or tuple(plan.get("arms", ())) != ARMS
        or sorted(plan.get("excluded", [])) != sorted(EXCLUDED) or len(plan["tasks"]) != 30
        or set(plan["tasks"]) != set(TASK_BY_ID) or set(SEEDS_MAIN) & set(SEEDS_EARLIER)
        or plan.get("trees") != CODE_TREES or plan.get("tasks_file_sha256") != TASKS_FILE_SHA
        or plan.get("wave_of_shard", {}).get(str(SHARD_ID)) != WAVE
        or sorted(plan.get("shards", {})) != [str(k) for k in range(1, N_SHARDS + 1)]):
    stop("the plan is not 30 tasks (tasks_v4.json) x seeds 901-903 x 2 arms in 6 shards, or this shard is not wave 2")
ALL = [tuple(x) for v in plan["shards"].values() for x in v]
if len(ALL) != MAIN_RUNS or set(ALL) != {(t, s, a) for t in plan["tasks"] for s in SEEDS_MAIN for a in ARMS}:
    stop("the plan is not every task x seed x arm exactly once")
SHARD = [tuple(x) for x in plan["shards"][str(SHARD_ID)]]
if len(SHARD) != RUNS_PER_SHARD or len(set(SHARD)) != RUNS_PER_SHARD:
    stop(f"shard {SHARD_ID} is not {RUNS_PER_SHARD} distinct runs")
BLOCKS = [(t, s, list(order)) for t, s, order in plan["blocks"][str(SHARD_ID)]]
if [(t, s, a) for t, s, o in BLOCKS for a in o] != SHARD or any(sorted(o) != sorted(ARMS) for _, _, o in BLOCKS):
    stop("the shard's blocks do not match its runs, or a block does not run both arms once")
SEEDS = sorted({s for _, s, _ in SHARD})
REPOS = plan["repo_urls"]
N_RUNS = len(SHARD)
for tid, seed, arms in BLOCKS:
    print(f"  {tid} seed {seed}: {' -> '.join(arms)}", flush=True)
print(f"[ok] {N_RUNS} runs, sha {got_sha[:12]}", flush=True)
os.makedirs(BIG, exist_ok=True)


def run_id(tid, seed, arm):
    return f"{tid}__{arm}__{seed}"


def is_done(tid, seed, arm):
    return os.path.exists(os.path.join(OUT, run_id(tid, seed, arm) + ".score.json"))


def n_done():
    return sum(is_done(*x) for x in SHARD)


def check_python(runs, when):
    """Each finished run's environment record must show the verified interpreter; else push and stop the shard."""
    finished = [r for r in runs if os.path.exists(os.path.join(OUT, r + ".score.json"))]
    bad = {r: p for r, p in pyruntime.check_records(OUT, PY_RUNTIME, finished).items() if p}
    if bad:
        with open(os.path.join(OUT, "python_runtime.jsonl"), "a") as fh:
            fh.write(json.dumps({"ok": False, "when": when, "mismatches": bad}) + "\n")
        push_results(f"r4 {STAGE}: STOPPED, a run's Python is not the pinned one @ {CODE_COMMIT[:8]}")
        abort(f"{when}: expected CPython {PYTHON_PINNED} at {PY_RUNTIME['python_executable']}; " + json.dumps(bad))


def free_gb():
    return shutil.disk_usage(BIG).free / 2 ** 30


def clear_caches(why):
    for d in (f"{CACHE}/py/uv-cache", f"{CACHE}/js/pnpm-store", f"{CACHE}/js/pnpm-home",
              os.path.expanduser("~/.cache/uv"), os.path.expanduser("~/.local/share/pnpm/store")):
        shutil.rmtree(d, ignore_errors=True)
    print(f"[disk] {why}: cleared the download caches, {free_gb():.1f} GB free", flush=True)


def fetch(name):
    path = f"{BIG}/repos/{name}"
    if not os.path.isdir(f"{path}/.git"):
        run(["git", "clone", "-q", REPOS[name], path], check=True, env=GIT_ENV)
    need = {TASK_BY_ID[tid]["commit"] for tid, _, _ in SHARD if TASK_BY_ID[tid]["repo"] == name}
    if any(run(["git", "-C", path, "cat-file", "-e", c + "^{commit}"], check=False).returncode for c in need):
        run(["git", "-C", path, "fetch", "-q", "origin"], check=True, env=GIT_ENV)
    missing = [c for c in need if run(["git", "-C", path, "cat-file", "-e", c + "^{commit}"], check=False).returncode]
    if missing:
        stop(f"{name}: commits not found after fetching: {missing}")
    return path


print("\n[setup] GPU check + apt", flush=True)
gpu = run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], check=False, capture=True)
gpu_lines = [ln.strip() for ln in (gpu.stdout or "").strip().splitlines() if ln.strip()]
run("apt-get update -qq && apt-get install -y -qq zstd curl git", check=False)

print("\n[setup] Ollama + the model", flush=True)
if subprocess.run(["which", "ollama"], capture_output=True).returncode != 0:
    run(f"curl -L https://github.com/ollama/ollama/releases/download/v{OLLAMA_VERSION}/ollama-linux-amd64.tar.zst "
        "-o /tmp/ollama.tar.zst", check=True)
    run("tar -I zstd -xf /tmp/ollama.tar.zst -C /usr/local", check=True)
    run("chmod 755 /usr/local/bin/ollama", check=True)
env = dict(os.environ, OLLAMA_HOST=f"127.0.0.1:{PORT}", CUDA_VISIBLE_DEVICES=GPU_GROUP, OLLAMA_KEEP_ALIVE="4h",
           **CONFIG["ollama_env"])
try:
    urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/version", timeout=2).close()
except Exception:
    subprocess.Popen(["ollama", "serve"], env=env, stdout=open(f"{WORK}/ollama_{PORT}.log", "a"),
                     stderr=subprocess.STDOUT)
time.sleep(10)
server_version = None
for _ in range(30):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/version", timeout=2) as r:
            server_version = json.loads(r.read()).get("version")
            break
    except Exception:
        time.sleep(2)
else:
    stop(f"ollama on port {PORT} not responding (see {WORK}/ollama_{PORT}.log)")
first = dict(os.environ, OLLAMA_HOST=f"127.0.0.1:{PORT}")
for attempt in range(8):
    if SUMMARIZER in (run(["ollama", "list"], capture=True, env=first).stdout or ""):
        break
    if run(["ollama", "pull", SUMMARIZER], check=False, env=first).returncode == 0:
        break
    wait = min(15 * 2 ** attempt, 240)
    print(f"[retry] pull failed (attempt {attempt + 1}/8), waiting {wait}s", flush=True)
    time.sleep(wait)
else:
    stop(f"could not pull {SUMMARIZER} after 8 attempts")

print("\n[env] The pinned environment (as Phase 3b: AMENDMENTS 'Phase 3b' section 8 and note 1)", flush=True)
name, tag = SUMMARIZER.split(":")
models_dir = os.environ.get("OLLAMA_MODELS", os.path.expanduser("~/.ollama/models"))
manifests = glob.glob(os.path.join(models_dir, "manifests", "*", "library", name, tag))
layers = {}
if len(manifests) == 1:
    for layer in json.load(open(manifests[0])).get("layers", []):
        layers[layer["mediaType"].rsplit(".", 1)[-1]] = layer["digest"]
with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/tags", timeout=30) as r:
    tag_digest = next((m.get("digest") for m in json.loads(r.read()).get("models", []) if m.get("name") == SUMMARIZER),
                      None)
environment = {"shard": SHARD_ID, "config_sha256": CONFIG_SHA, "config": CONFIG, "ollama_server": server_version,
               "model_manifest": manifests, "model_layers": layers, "model_tag_digest": tag_digest, "gpus": gpu_lines,
               "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
problems = []
if server_version != OLLAMA_VERSION:
    problems.append(f"Ollama server {server_version!r}, pinned {OLLAMA_VERSION}")
if layers != MODEL_LAYERS:
    problems.append(f"model layers {layers} (manifest {manifests}), pinned {MODEL_LAYERS}")
if len(gpu_lines) != 2 or not all("T4" in ln for ln in gpu_lines):
    problems.append(f"GPUs {gpu_lines}, pinned 2 x T4")
environment["ok"] = not problems
environment["problems"] = problems
with open(os.path.join(OUT, "environment.jsonl"), "a") as fh:     # one line per session of this shard
    fh.write(json.dumps(environment) + "\n")
if problems:
    push_results(f"r4 {STAGE}: STOPPED by the environment check @ {CODE_COMMIT[:8]}")
    abort("the environment differs from the pinned one: " + "; ".join(problems))
print(f"[ok] Ollama {server_version}, model layers pinned, GPUs {gpu_lines}, config {CONFIG_SHA[:12]}", flush=True)

req = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/chat", data=json.dumps({
    "model": SUMMARIZER, "messages": [{"role": "user", "content": "Reply with {\"ok\": true}"}], "format": "json",
    "stream": False, "options": {"num_predict": 10}}).encode(), headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=900) as r:
    print(f"[ok] model answers: {json.loads(r.read())['message']['content']!r}", flush=True)

print("\n[preflight] the harness renders devstral's template as Ollama does (both arms)", flush=True)
_pf = subprocess.run([sys.executable, "-m", "harness.experiments.r4.raw_preflight", "--base-url",
                      f"http://127.0.0.1:{PORT}", "--model", SUMMARIZER, "--out", os.path.join(OUT, "preflight.json"),
                      "--versions", *ARMS, "--guards"],
                     cwd=SCE_DIR, env=child_env, capture_output=True, text=True)
print(_pf.stdout[-3000:], _pf.stderr[-2000:], flush=True)
if _pf.returncode != 0:
    push_results(f"r4 {STAGE}: STOPPED by the raw-template pre-flight @ {CODE_COMMIT[:8]}")
    abort("the pre-flight found a prompt mismatch (or failed) - see preflight.json; report back")
print("[ok] pre-flight: prompt token counts match", flush=True)


def module(args, label, name, push_while=False):
    cmd = [sys.executable, "-m", name, *args]
    print(f"$ {' '.join(cmd)}", flush=True)
    start = time.time()
    with open(os.path.join(OUT, f"{label}.log"), "a") as log:
        proc = subprocess.Popen(cmd, cwd=SCE_DIR, env=child_env, stdout=log, stderr=subprocess.STDOUT)
        last_push = time.time()
        while proc.poll() is None:
            time.sleep(30)
            if free_gb() < DISK_CLEAN_GB and subprocess.run(["pgrep", "-x", "npm|pnpm|yarn|uv|node"],
                                                            capture_output=True).returncode != 0:
                clear_caches("during runs")
            if push_while and time.time() - last_push > CHECKPOINT_MIN * 60:
                push_results(f"r4 {STAGE}: {label} checkpoint @ {CODE_COMMIT[:8]}")
                last_push = time.time()
    print(open(os.path.join(OUT, f"{label}.log")).read()[-1500:], flush=True)
    print(f"[{label}] exit {proc.returncode} after {(time.time() - start) / 60:.0f} min", flush=True)
    return proc.returncode


deadline = CELL_START + SESSION_HOURS * 3600 - STOP_MARGIN_MIN * 60
os.makedirs(os.path.join(OUT, "tasks"), exist_ok=True)
sys.path.insert(0, SCE_DIR)
from harness.experiments.r3.memtest import leftovers  # noqa: E402


def run_block(task, seed, arms, clone, label):
    """pilot_run.py's loop for one task and seed (resume, deadline, one child process per run, pilot_runs.jsonl),
    with --harness-version 3 on the runner's command line. Returns 0, 1 (a run exited with an error) or 3 (deadline)."""
    task_path = os.path.join(OUT, "tasks", task["id"] + ".json")
    json.dump(task, open(task_path, "w"))
    cache = f"{CACHE}/js" if task["language"] == "js" else f"{CACHE}/py"
    failed = 0
    for arm in arms:
        rid = run_id(task["id"], seed, arm)
        if is_done(task["id"], seed, arm):
            continue
        if time.time() >= deadline:
            print(json.dumps({"stopped": "deadline", "next": rid}), flush=True)
            return 3
        if free_gb() < DISK_CLEAN_GB and subprocess.run(["pgrep", "-x", "npm|pnpm|yarn|uv|node"],
                                                        capture_output=True).returncode != 0:
            clear_caches("before a run")
        cmd = [sys.executable, "-B", "-m", "harness.experiments.r3.runner", task_path, arm, str(seed),
               "--clone", os.path.abspath(clone), "--out", OUT, "--cache", cache,
               "--base-url", f"http://127.0.0.1:{PORT}", "--turn-cap", str(TURN_CAP), *MODEL_FLAGS]
        print(f"$ {' '.join(cmd)}", flush=True)
        t0 = time.time()
        o_path, e_path = os.path.join(BIG, "run_stdout.txt"), os.path.join(BIG, "run_stderr.txt")
        with open(o_path, "w") as o_fh, open(e_path, "w") as e_fh:      # files, not pipes: a chatty run never blocks
            proc = subprocess.Popen(cmd, cwd=SCE_DIR, env=child_env, stdout=o_fh, stderr=e_fh)
            last_push = time.time()
            while proc.poll() is None:
                time.sleep(10)
                if time.time() - last_push > CHECKPOINT_MIN * 60:
                    push_results(f"r4 {STAGE}: checkpoint during {rid} @ {CODE_COMMIT[:8]}")
                    last_push = time.time()
        out, err = open(o_path, errors="replace").read(), open(e_path, errors="replace").read()
        with open(os.path.join(OUT, f"{label}.log"), "a") as log:
            log.write(f"$ {' '.join(cmd)}\n{out[-5000:]}\n{err[-5000:]}\n")
        time.sleep(2)
        rec = {"run": rid, "rc": proc.returncode, "seconds": round(time.time() - t0, 1), "leftovers": leftovers(),
               "stdout": out.strip()[-400:], "stderr_tail": err[-1500:] if proc.returncode else ""}
        failed += proc.returncode != 0
        with open(os.path.join(OUT, "pilot_runs.jsonl"), "a") as fh:
            fh.write(json.dumps(rec) + "\n")
        print(json.dumps({k: rec[k] for k in ("run", "rc", "seconds", "leftovers", "stdout")}), flush=True)
    return 1 if failed else 0
print(f"\n[runs] {n_done()}/{N_RUNS} runs done", flush=True)
check_python([run_id(*x) for x in SHARD], "the runs restored from earlier sessions")
rc, failed = 0, False
for i, (tid, seed, arms) in enumerate(BLOCKS, 1):
    todo = [a for a in arms if not is_done(tid, seed, a)]
    if not todo:
        continue
    if time.time() > deadline:
        rc = 3
        break
    if free_gb() < DISK_CLEAN_GB:
        clear_caches(f"before block {i}")
    if free_gb() < DISK_STOP_GB:
        print(f"[disk] {free_gb():.1f} GB free after clearing: stopping the session before block {i}", flush=True)
        rc = 3
        break
    task = TASK_BY_ID[tid]
    clone = fetch(task["repo"])
    print(f"\n[block {i}/{len(BLOCKS)}] {tid} seed {seed}: {' -> '.join(arms)}", flush=True)
    r = run_block(task, seed, arms, clone, f"runs_block{i}")
    check_python([run_id(tid, seed, a) for a in todo], f"block {i}")
    if r == 3:
        rc = 3
        break
    failed = failed or r != 0
    push_results(f"r4 {STAGE}: {n_done()}/{N_RUNS} runs @ {CODE_COMMIT[:8]}")

if rc != 3 and n_done() == N_RUNS:          # the shard's health check, once its runs are done
    hc = module([OUT, os.path.join(SCE_DIR, TASKS), "--health", "--seeds", *map(str, SEEDS)], "health",
                "harness.experiments.r4.rebaseline_report")
    if hc == 4:
        push_results(f"r4 {STAGE}: FAILED the health check @ {CODE_COMMIT[:8]}")
        abort(f"shard {SHARD_ID} failed the health check (infrastructure deaths > 2 or parse errors >= 2%) - see "
              f"{RESULTS_PATH}/health.log; report back")
open(os.path.join(OUT, "progress.json"), "w").write(json.dumps({
    "stage": STAGE, "shard": SHARD_ID, "arms": ARMS, "runs_done": n_done(), "runs_total": N_RUNS, "seeds": SEEDS,
    "code": CODE_COMMIT, "config_sha256": CONFIG_SHA, "tasks_sha256": TASKS_SHA, "plan_sha256": PLAN_SHA,
    "model": SUMMARIZER, "harness_version": HARNESS_VERSION,
    "model_flags": MODEL_FLAGS,
    "run_hours": round(sum(json.loads(l)["seconds"] for l in open(os.path.join(OUT, "pilot_runs.jsonl"))) / 3600, 2)
    if os.path.exists(os.path.join(OUT, "pilot_runs.jsonl")) else None}, indent=1))
push_results(f"r4 {STAGE}: {n_done()}/{N_RUNS} runs @ {CODE_COMMIT[:8]} ({SUMMARIZER})")
print(f"\n[runs] {n_done()}/{N_RUNS} runs done", flush=True)
if rc == 3:
    print(f"\n=== SESSION LIMIT: {STAGE} is not finished; run the cell again ===", flush=True)
elif failed:
    abort("some runs exited with an error - see pilot_runs.jsonl; run the cell again to retry them")
elif n_done() < N_RUNS:
    abort("runs are missing - run the cell again")
else:
    print(f"\n=== {STAGE} DONE ({N_RUNS} runs, health check passed) ===", flush=True)
    print("Next: the other wave 2 shards; once shards 3-6 are done: python -B docs/r4/main_menu/analysis.py "
          "(the frozen analysis of all 180 runs).", flush=True)
