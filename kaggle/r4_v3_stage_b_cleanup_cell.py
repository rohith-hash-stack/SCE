# ============================================================
# V3 loop breaker, STAGE B CLEANUP: re-runs only the Stage B runs that crashed on the main pin (2e2acc93) with the
# find_references position bug, on pin 2 (db990918). Pin 1 -> pin 2 changes only harness/experiments/r3/lsp_tools.py
# (a bad position is the tool's ordinary error, not a crash); src is unchanged. See docs/r4/V3_STAGE_B_REPORT.md.
#
# The re-runs (RERUNS below) were collected after all 5 shards finished: one run, shard 1, V2,
# p3-hidden-05__BASELINE_LSP__601. Every other Stage B run completed on pin 1 and is not touched.
# Each re-run goes into its shard's own folder (reports/r4/v3_stage_b_shard<K>/<ARM>/). The crashed attempt's files
# (.jsonl, .error.json) are moved to <ARM>/attempts/<run>.<n>/ by the runner (r3/attempts.py: no loop summary ->
# a fresh re-run), so nothing is deleted. The re-run is recorded in rerun_pin2.json and in pilot_runs.jsonl ("code").
# Once the shard has all 18 runs, its per-config health logs are written (as the Stage B cell does at the end).
#
# Nothing is to be edited. Approved by the user 2026-12-07 ("fix the bug in lsp_tools.py ... re-run all affected runs
# together in one quick pass"). Settings: Accelerator GPU T4 x2, Internet ON, secret GITHUB_TOKEN.
# Paste this whole file into ONE cell. A session stopped early continues when the cell is run again.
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
CODE_COMMIT = "db99091810f4b0e71ef14aa237e4a9f0c02f6a02"   # pin 2: pin 1 + the lsp_tools.py position guard
MAIN_PIN = "2e2acc938963533a6b61b74a1ad5578ed8fd41a4"      # pin 1: every other Stage B run
CODE_TREES = {"src": "8948c7413b3b9fd7c3c82491dc676a04581416d0", "harness": "03118c3c36c52accc7945d4e49e3c5b93c3c4e9e"}
HARNESS_VERSION = "per arm (CONFIGS: V2 = 2, V3S1/V3S12 = 3)"
REPO_URL = "https://github.com/rohith-hash-stack/SCE.git"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
SHARD_ID = 1                          # the only shard with a crashed run
RERUNS = [("p3-hidden-05", 601, "V2")]   # (task, seed, config): crashed on pin 1 with the position bug
N_SHARDS = 5
STAGE_B_TASKS = ["bd-delete-01", "bd-delete-05", "bd-delete-06", "bd-delete-07", "bd-delete-08", "bd-move-02",
                 "bd-move-03", "bd-move-04", "bd-signature-04", "bd-signature-07", "p3-hidden-05", "p3-hidden-07",
                 "p3-hidden-10", "p3-hidden-12", "p3-hidden-14"]
STAGE_B_TASKS_FILE = "docs/r4/v3_stage_b/stage_b_tasks.json"   # the committed selection; must list the same tasks
# that file was committed after the code pin, so it is read from the commit that added it (never from the checkout)
STAGE_B_TASKS_COMMIT = "04e30df2a83e0ebd6e7574a300e9e2c5e72ddf6a"
STAGE_B_TASKS_FILE_SHA = "4370957b8c7ec2060a70bf9b7a254c3880b5951fac04569219bb10b39322db05"
SEEDS_B = [601, 602]
SEEDS_FROZEN = [401, 402, 403]        # the task file's own (breadth) seeds: checked, never run here
TOTAL_RUNS = 192                      # the task file's breadth plan size: checked only
STAGE = f"v3_stage_b_shard{SHARD_ID}"      # the shard's own folder: the re-runs go there
AGENT_ARM = "BASELINE_LSP"
ARMS = ("BASELINE_LSP", "PRISM_GW_C")    # the task file's arms: checked only; Stage B runs BASELINE_LSP
SUMMARIZER = "devstral-small-2:24b-instruct-2512-q4_K_M"
MODEL_FLAGS = ["--model", SUMMARIZER, "--ledger", "--phase1", "--raw-tools", "--feedback", "--guards", "--edit-fix",
               "--gateway-families", "--record-final"]
CONFIGS = {"V2": ["--harness-version", "2", "--line-edit", "off"],
           "V3S1": ["--harness-version", "3", "--line-edit", "off"],
           "V3S12": ["--harness-version", "3", "--line-edit", "off", "--loop-mask", "on"]}
OLLAMA_VERSION = "0.34.0"
# the registry's manifest for SUMMARIZER, fetched 2026-11-26 (AMENDMENTS "Phase 3b note 1")
MODEL_LAYERS = {"model": "sha256:c580819bed79c92d01a42227bd6d8fd66b9ec60d5329f5eb73f812f156af7807",
                "template": "sha256:580f051b6624bd17f29bb37554ec19feb4ab18cda4f948739016b6a5f300b026",
                "params": "sha256:e0daf17ff83eace4813f9e8554b262f6cc33ad880ff8df41a156ff9ef5522ddb"}
PORT = 11434
GPU_GROUP = "0,1"
TOKENIZER_URL = "https://registry.npmjs.org/@lenml/tokenizer-qwen2_5/-/tokenizer-qwen2_5-3.7.2.tgz"
TOKENIZER_SHA = "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539"
TASKS = "harness/experiments/r4/breadth/tasks.json"
TASKS_SHA = "ccd9641d46a05977c5997c41deb2faeb098680d319c780589ab8c9b45d9e4b93"        # the task list (frozen)
TASKS_FILE_SHA = "b4e4f4f4be8e50d870ee2f499a48402bffb8c15d94f459fd35950c746d583fe4"   # the file, with its shard plan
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
BIG = "/tmp/r4v3b"
CACHE = f"{BIG}/cache"
PY_DIR = f"{BIG}/python"              # the managed interpreter's own install directory (never cleared)
GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")
CONFIG = {"code": CODE_COMMIT, "trees": CODE_TREES, "harness_version": HARNESS_VERSION, "tasks": TASKS, "tasks_sha256": TASKS_SHA,
          "tasks_file_sha256": TASKS_FILE_SHA, "stage_b_tasks": STAGE_B_TASKS, "seeds": SEEDS_B, "agent_arm": AGENT_ARM,
          "configs": CONFIGS, "n_shards": N_SHARDS, "main_pin": MAIN_PIN, "reruns": RERUNS, "stage_b_tasks_file_sha256": STAGE_B_TASKS_FILE_SHA,
          "model": SUMMARIZER, "model_flags": MODEL_FLAGS, "turn_cap": TURN_CAP, "budget_tokens": BUDGET_TOKENS,
          "ollama": OLLAMA_VERSION, "model_layers": MODEL_LAYERS,
          "python": PYTHON_PINNED, "uv": UV_PINNED,
          "ollama_env": {"OLLAMA_NUM_PARALLEL": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0",
                         "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_CONTEXT_LENGTH": "20480"}}
CONFIG_SHA = hashlib.sha256(json.dumps(CONFIG, sort_keys=True).encode()).hexdigest()
print("=" * 64)
print(f"V3 STAGE B CLEANUP ({SUMMARIZER}) on pin 2 {CODE_COMMIT[:8]}: re-running {RERUNS} -> {RESULTS_PATH}")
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
if SHARD_ID not in range(1, N_SHARDS + 1) or not RERUNS:
    abort(f"SHARD_ID {SHARD_ID!r} / RERUNS {RERUNS!r} are not a valid cleanup plan")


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
        json.dump({"stage": STAGE, "stopped": msg, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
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
    fh.write(json.dumps(dict(PY_RUNTIME, stage=STAGE, checked_at=time.strftime("%Y-%m-%dT%H:%M:%SZ",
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

print("\n[tasks] The frozen task file and this shard's Stage B runs", flush=True)
file_sha = hashlib.sha256(open(os.path.join(SCE_DIR, TASKS), "rb").read()).hexdigest()
if file_sha != TASKS_FILE_SHA:
    stop(f"the task file is not the frozen one: {file_sha}")
doc = json.load(open(os.path.join(SCE_DIR, TASKS)))
got_sha = hashlib.sha256(json.dumps(doc["tasks"], sort_keys=True).encode()).hexdigest()
if got_sha != TASKS_SHA or doc.get("tasks_sha256") != TASKS_SHA:
    stop(f"the task list is not the frozen one: {got_sha}")
if (doc.get("design") != "breadth_main" or tuple(doc.get("arms", ())) != ARMS or doc.get("seeds") != SEEDS_FROZEN
        or doc.get("expected_runs") != TOTAL_RUNS):
    stop("the task file is not the breadth main study's (2 arms, seeds 401-403, 192 runs)")
TASK_BY_ID = {t["id"]: t for t in doc["tasks"]}
_sel = run(["git", "show", f"{STAGE_B_TASKS_COMMIT}:{STAGE_B_TASKS_FILE}"], cwd=SCE_DIR, check=False, capture=True)
if _sel.returncode != 0 or hashlib.sha256(_sel.stdout.encode()).hexdigest() != STAGE_B_TASKS_FILE_SHA:
    stop(f"the committed Stage B task selection ({STAGE_B_TASKS_COMMIT[:8]}:{STAGE_B_TASKS_FILE}) is missing or changed")
selected = json.loads(_sel.stdout)["tasks"]
if sorted(selected) != sorted(STAGE_B_TASKS) or len(set(STAGE_B_TASKS)) != 15 or any(
        t not in TASK_BY_ID for t in STAGE_B_TASKS) or set(SEEDS_B) & set(SEEDS_FROZEN):
    stop("Stage B is the 15 committed tasks of the breadth task file, at seeds outside the breadth seeds")
ALL_BLOCKS = [(t, s) for t in STAGE_B_TASKS for s in SEEDS_B]                  # 30 (task, seed) blocks
MY_BLOCKS = ALL_BLOCKS[SHARD_ID - 1::N_SHARDS]                                  # 6 per shard, round robin
BLOCKS = [(t, s, list(CONFIGS)) for t, s in MY_BLOCKS]
FULL_SHARD = [(t, s, c) for t, s, cs in BLOCKS for c in cs]                     # the shard's 18 runs
if any(r not in FULL_SHARD for r in RERUNS) or len(set(RERUNS)) != len(RERUNS):
    stop(f"a re-run is not one of shard {SHARD_ID}'s runs: {RERUNS}")
SHARD = list(RERUNS)                                                            # what this cell runs
BLOCKS = [(t, s, [c for c in cs if (t, s, c) in RERUNS]) for t, s, cs in BLOCKS]
BLOCKS = [b for b in BLOCKS if b[2]]
SEEDS = sorted({s for _, s in MY_BLOCKS})
REPOS = doc["repo_urls"]
N_RUNS = len(FULL_SHARD)
if N_RUNS != 18 or sum(len(ALL_BLOCKS[k::N_SHARDS]) for k in range(N_SHARDS)) * len(CONFIGS) != 90:
    stop("the shard plan is not 5 shards of 18 runs (90 in all)")
for tid, seed, cs in BLOCKS:
    print(f"  {tid} seed {seed}: {' -> '.join(cs)}", flush=True)
print(f"[ok] {N_RUNS} runs, sha {got_sha[:12]}", flush=True)
for c in CONFIGS:
    os.makedirs(os.path.join(OUT, c, "tasks"), exist_ok=True)
os.makedirs(BIG, exist_ok=True)


def run_id(tid, seed, cfg):
    """The run's file name inside its config's folder (the runner names it by agent arm and seed)."""
    return f"{tid}__{AGENT_ARM}__{seed}"


def is_done(tid, seed, cfg):
    return os.path.exists(os.path.join(OUT, cfg, run_id(tid, seed, cfg) + ".score.json"))


def n_done():
    return sum(is_done(*x) for x in FULL_SHARD)


def check_python(runs, when):
    """Each finished run's environment record must show the verified interpreter; else push and stop the shard.
    `runs` are (task, seed, config) triples."""
    bad = {}
    for cfg in CONFIGS:
        finished = [run_id(t, s, c) for t, s, c in runs if c == cfg and is_done(t, s, c)]
        bad.update({f"{cfg}/{r}": p for r, p in pyruntime.check_records(os.path.join(OUT, cfg), PY_RUNTIME,
                                                                         finished).items() if p})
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
environment = {"stage": STAGE, "shard": SHARD_ID, "config_sha256": CONFIG_SHA, "config": CONFIG, "ollama_server": server_version,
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
                      "--versions", AGENT_ARM, "--guards"],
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


def run_block(task, seed, cfgs, clone, label):
    """pilot_run.py's loop for one task and seed (resume, deadline, one child process per run, pilot_runs.jsonl),
    for one (task, seed) block: the three configs, each with its own flags and results folder. Returns 0, 1 (a run exited with an error) or 3 (deadline)."""
    for c in CONFIGS:
        json.dump(task, open(os.path.join(OUT, c, "tasks", task["id"] + ".json"), "w"))
    task_path = os.path.join(OUT, "V2", "tasks", task["id"] + ".json")
    cache = f"{CACHE}/js" if task["language"] == "js" else f"{CACHE}/py"
    failed = 0
    for cfg in cfgs:
        rid = f"{cfg}/{run_id(task['id'], seed, cfg)}"
        out_dir = os.path.join(OUT, cfg)
        if is_done(task["id"], seed, cfg):
            continue
        if time.time() >= deadline:
            print(json.dumps({"stopped": "deadline", "next": rid}), flush=True)
            return 3
        if free_gb() < DISK_CLEAN_GB and subprocess.run(["pgrep", "-x", "npm|pnpm|yarn|uv|node"],
                                                        capture_output=True).returncode != 0:
            clear_caches("before a run")
        cmd = [sys.executable, "-B", "-m", "harness.experiments.r3.runner", task_path, AGENT_ARM, str(seed),
               "--clone", os.path.abspath(clone), "--out", out_dir, "--cache", cache,
               "--base-url", f"http://127.0.0.1:{PORT}", "--turn-cap", str(TURN_CAP), *MODEL_FLAGS, *CONFIGS[cfg]]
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
        rec = {"run": rid, "config": cfg, "code": CODE_COMMIT, "rc": proc.returncode, "seconds": round(time.time() - t0, 1), "leftovers": leftovers(),
               "stdout": out.strip()[-400:], "stderr_tail": err[-1500:] if proc.returncode else ""}
        failed += proc.returncode != 0
        with open(os.path.join(OUT, "pilot_runs.jsonl"), "a") as fh:
            fh.write(json.dumps(rec) + "\n")
        print(json.dumps({k: rec[k] for k in ("run", "rc", "seconds", "leftovers", "stdout")}), flush=True)
    return 1 if failed else 0
print(f"\n[runs] {n_done()}/{N_RUNS} runs done", flush=True)
_others = [x for x in FULL_SHARD if x not in RERUNS]
if not all(is_done(*x) for x in _others):
    stop("the shard's other runs are not all scored: this cell re-runs only the crashed ones")
for t, s, c in RERUNS:          # before the first re-run: the pin-1 crash left an error record and no loop summary
    base = os.path.join(OUT, c, run_id(t, s, c))
    if not is_done(t, s, c) and not glob.glob(os.path.join(OUT, c, "attempts", run_id(t, s, c) + ".*")):
        if os.path.exists(base + ".json") or not os.path.exists(base + ".error.json"):
            stop(f"{c}/{run_id(t, s, c)} is not a crashed attempt without a loop summary")
check_python(FULL_SHARD, "the runs restored from earlier sessions")
rc, failed = 0, False
for i, (tid, seed, arms) in enumerate(BLOCKS, 1):
    todo = [(tid, seed, c) for c in arms if not is_done(tid, seed, c)]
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
    r = run_block(task, seed, arms, clone, f"runs_cleanup_pin2_{i}")     # never appends to the pin-1 block logs
    check_python(todo, f"block {i}")
    if r == 3:
        rc = 3
        break
    failed = failed or r != 0
    push_results(f"r4 {STAGE}: {n_done()}/{N_RUNS} runs @ {CODE_COMMIT[:8]}")

if rc != 3 and n_done() == N_RUNS:          # recorded per config, not a stop (the go/no-go analysis reads them)
    for c in CONFIGS:
        hc = module([os.path.join(OUT, c), os.path.join(SCE_DIR, TASKS), "--health", "--seeds", *map(str, SEEDS)],
                    f"health_{c}", "harness.experiments.r4.rebaseline_report")
        print(f"[health] {c}: exit {hc} (recorded in health_{c}.log)", flush=True)
_prev = json.load(open(os.path.join(OUT, "progress.json"))) if os.path.exists(os.path.join(OUT, "progress.json")) else {}
MAIN_CONFIG_SHA = _prev.get("main_config_sha256", _prev.get("config_sha256"))   # the shard's own (pin-1) config sha
with open(os.path.join(OUT, "rerun_pin2.json"), "w") as fh:
    json.dump({"code": CODE_COMMIT, "trees": CODE_TREES, "main_pin": MAIN_PIN, "config_sha256": CONFIG_SHA,
               "reruns": [{"run": f"{c}/{run_id(t, s, c)}", "scored": is_done(t, s, c),
                           "earlier_attempts": sorted(os.path.relpath(p, OUT) for p in glob.glob(
                               os.path.join(OUT, c, "attempts", run_id(t, s, c) + ".*")))} for t, s, c in RERUNS],
               "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, fh, indent=1)
open(os.path.join(OUT, "progress.json"), "w").write(json.dumps({
    "stage": STAGE, "shard": SHARD_ID, "agent_arm": AGENT_ARM, "configs": CONFIGS, "runs_done": n_done(),
    "runs_total": N_RUNS, "seeds": SEEDS, "blocks": MY_BLOCKS, "code": MAIN_PIN,
    "code_reruns": {CODE_COMMIT: [f"{c}/{run_id(t, s, c)}" for t, s, c in RERUNS]},
    "config_sha256": MAIN_CONFIG_SHA, "main_config_sha256": MAIN_CONFIG_SHA, "rerun_config_sha256": CONFIG_SHA, "tasks_sha256": TASKS_SHA,
    "model": SUMMARIZER, "model_flags": MODEL_FLAGS,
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
    print(f"\n=== {STAGE} CLEANUP DONE: {len(RERUNS)} re-run(s), shard {N_RUNS}/{N_RUNS} ===", flush=True)
    print("Next: the go/no-go analysis (spec section 10) on all 5 shards.", flush=True)
