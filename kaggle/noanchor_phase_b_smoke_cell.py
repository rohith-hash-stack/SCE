# ============================================================
# NO-ANCHOR PHASE B SMOKE TEST / PILOT KILL SWITCH (docs/r4/phase4/NO_ANCHOR_DESIGN.md §16.6, §16.8; approved by the
# user 2026-12-24: "go ahead and build the leak audit, anchor-discovery log, and 16-task Phase B smoke-test Kaggle cell
# (seed 910 ...)").
#
# 16 tasks (phase_b.smoke_tasks(): 8 bug-fix from 8 repositories, pydantic-ai, litestar and sqlglot among them, and 2
# of each refactor family) x 2 arms (BASE_IDE, PRISM_GW_U) = 32 runs, seed 910, one Kaggle session (about 5-6 h).
# A block runs both arms of a task back to back, the arm order alternating by block. Sequential: one Ollama server
# on both T4s, one request at a time (OLLAMA_NUM_PARALLEL=1).
# It checks plumbing, not efficacy: the outcomes decide nothing, and the full sweep reruns all 152 tasks on seed 911.
#
# Steps: the pinned code, the Qwen tokenizer, the managed Python, the dense index (the private dataset
# noanchor-index-jina-v2, checked) and its encoder (jina v2 fp32 ONNX on CPU, sha-checked against the index), the
# clones, the model (Ollama 0.34.0, devstral layers pinned, 2 x T4), the raw-template pre-flight for both menus, the
# workspace isolation audit of the 16 start states (isolation.py; the hidden tests must be unreachable), then the 32
# runs (harness/experiments/r4/noanchor/phase_b.py, one process per run, a failed run retried once), each with its
# wall time, peak CPU RAM and peak GPU memory sampled every 5 s; then the audit (smoke_audit.py: the six checks, the
# anchor-discovery log, the move audit, the measured cost projection).
# Results (resumable; pushed every 15 minutes and after every block) -> reports/task_general/phase4/noanchor/phase_b/
# smoke/: <run>.score.json / .jsonl / .json, pilot_runs.jsonl, isolation.json, preflight.json, environment.jsonl,
# python_runtime.jsonl, then smoke_audit.json, anchor_log.jsonl, SMOKE_AUDIT.md. A session stopped early continues
# when the cell is run again (finished runs are never repeated).
# Settings: Accelerator GPU T4 x2, Internet ON, secret GITHUB_TOKEN, input dataset noanchor-index-jina-v2.
# Paste this whole file into ONE cell. Nothing is to be edited.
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
CODE_COMMIT = "e372643615dac68f263044c11e715cd82bea70e5"
CODE_TREES = {"src": "04b21cd5fd068cba284d58bd480be254005eac65", "harness": "b685bffdec12929743cadbde270a4fba0c5922f5"}
REPO_URL = "https://github.com/rohith-hash-stack/SCE.git"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
HARNESS_VERSION = "3"
SEED = 910
ARMS = ("BASE_IDE", "PRISM_GW_U")
SMOKE_IDS = ["bf-cattrs-4c20ab73", "bf-pydantic-ai-26af64a2", "bf-packaging-5a7d3386", "bf-litestar-c5133fbd",
             "bf-instructor-e9d5b84c", "bf-pendulum-0a884dd3", "bf-sqlglot-b1528534", "bf-aiohttp-0373445e",
             "p3-hidden-10-na", "p3-hidden-07-na", "bd-delete-05", "bd-delete-08", "bd-signature-02",
             "bd-signature-03", "bd-move-05-na", "bd-move-07-na"]
FROZEN = "harness/experiments/r4/noanchor/frozen_prompts_v1.json"
FROZEN_SHA = "49bdd6146f49c9dba1055926120c7a32c4e5e7079131051898cf7bb3556a12a2"
MODEL = "devstral-small-2:24b-instruct-2512-q4_K_M"
MODEL_LAYERS = {"model": "sha256:c580819bed79c92d01a42227bd6d8fd66b9ec60d5329f5eb73f812f156af7807",
                "template": "sha256:580f051b6624bd17f29bb37554ec19feb4ab18cda4f948739016b6a5f300b026",
                "params": "sha256:e0daf17ff83eace4813f9e8554b262f6cc33ad880ff8df41a156ff9ef5522ddb"}
OLLAMA_VERSION = "0.34.0"
NUM_CTX = 32768
OLLAMA_ENV = {"OLLAMA_NUM_PARALLEL": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0",
              "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_CONTEXT_LENGTH": "32768"}
PORT = 11434
GPU_GROUP = "0,1"
TURN_CAP = 60
BUDGET_TOKENS = "1000000"
RUN_FLAGS = ["--raw-tools", "--phase1", "--feedback", "--guards", "--edit-fix", "--record-final", "--record-outputs",
             "--harness-version", "3", "--loop-mask", "off"]
TOKENIZER_URL = "https://registry.npmjs.org/@lenml/tokenizer-qwen2_5/-/tokenizer-qwen2_5-3.7.2.tgz"
TOKENIZER_SHA = "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539"
PYTHON_PINNED = "3.12.13"
UV_PINNED = "0.13.10"
ENCODER_REPO = "jinaai/jina-embeddings-v2-base-code"
MODEL_REV = "516f4baf13dec4ddddda8631e019b5737c8bc250"
EXPECT_STATES = 147
EXPECT_VECTORS = 281819
REPO_URLS = {
    "aiohttp": "https://github.com/aio-libs/aiohttp.git", "arrow": "https://github.com/arrow-py/arrow.git",
    "cattrs": "https://github.com/python-attrs/cattrs.git", "instructor": "https://github.com/567-labs/instructor.git",
    "litestar": "https://github.com/litestar-org/litestar.git",
    "packaging": "https://github.com/pypa/packaging.git", "pendulum": "https://github.com/sdispater/pendulum.git",
    "pydantic-ai": "https://github.com/pydantic/pydantic-ai.git", "rich": "https://github.com/Textualize/rich.git",
    "scrapy": "https://github.com/scrapy/scrapy.git", "sqlglot": "https://github.com/tobymao/sqlglot.git",
    "werkzeug": "https://github.com/pallets/werkzeug.git"}
SESSION_HOURS = 11.5
STOP_MARGIN_MIN = 40                  # no run starts later than this before the session limit
CHECKPOINT_MIN = 15
SAMPLE_S = 5
DISK_CLEAN_GB = 5
DISK_STOP_GB = 2
WORK = "/kaggle/working"
SCE_DIR = f"{WORK}/SCE"
PUSH_WT = f"{WORK}/SCE_results"
RESULTS_PATH = "reports/task_general/phase4/noanchor/phase_b/smoke"
BIG = "/tmp/nbsmoke"
CACHE = f"{BIG}/cache"
PY_DIR = f"{BIG}/python"
CLONES = f"{BIG}/repos"
ENC_DIR = f"{BIG}/encoder"
CELL_START = time.time()
DEADLINE = CELL_START + SESSION_HOURS * 3600 - STOP_MARGIN_MIN * 60
GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")
CONFIG = {"code": CODE_COMMIT, "trees": CODE_TREES, "harness_version": HARNESS_VERSION, "seed": SEED, "arms": ARMS,
          "tasks": SMOKE_IDS, "frozen_sha256": FROZEN_SHA, "model": MODEL, "model_layers": MODEL_LAYERS,
          "ollama": OLLAMA_VERSION, "ollama_env": OLLAMA_ENV, "num_ctx": NUM_CTX, "turn_cap": TURN_CAP,
          "budget_tokens": BUDGET_TOKENS, "run_flags": RUN_FLAGS, "python": PYTHON_PINNED, "uv": UV_PINNED,
          "encoder": ENCODER_REPO, "encoder_revision": MODEL_REV, "index": [EXPECT_STATES, EXPECT_VECTORS]}
CONFIG_SHA = hashlib.sha256(json.dumps(CONFIG, sort_keys=True).encode()).hexdigest()
print("=" * 64)
print(f"NO-ANCHOR PHASE B SMOKE: {len(SMOKE_IDS)} tasks x {len(ARMS)} arms, seed {SEED} -> {RESULTS_PATH}")
print(f"config sha {CONFIG_SHA[:12]}")
print("=" * 64, flush=True)


def mask(text):
    tok = os.environ.get("GITHUB_TOKEN")
    return text.replace(tok, "***") if tok else text


def run(cmd, cwd=None, check=True, env=None, capture=False, timeout=None):
    print(f"$ {mask(cmd if isinstance(cmd, str) else ' '.join(cmd))}", flush=True)
    return subprocess.run(cmd, cwd=cwd, check=check, env=env, shell=isinstance(cmd, str), capture_output=capture,
                          text=True, timeout=timeout)


def abort(msg):
    print(f"[ABORT] {msg}", file=sys.stderr, flush=True)
    raise SystemExit(1)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


if CODE_COMMIT == "SET_AT_PIN" or "SET_AT_PIN" in CODE_TREES.values():
    abort("this cell is not pinned yet (CODE_COMMIT / CODE_TREES); it is for review only")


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
        time.sleep(min(2 ** (attempt + 1), 60))
    print(f"[push] FAILED - results are still in {OUT}", flush=True)
    return False


def stop(msg):
    with open(os.path.join(OUT, "STOPPED.json"), "w") as fh:
        json.dump({"stopped": msg, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, fh, indent=1)
    push_results(f"noanchor smoke: STOPPED: {msg[:120]} @ {CODE_COMMIT[:8]}")
    abort(msg)


# ---------- Setup: token, code, resume ----------
github_token = os.environ.get("GITHUB_TOKEN")
if not github_token:
    try:
        from kaggle_secrets import UserSecretsClient
        github_token = UserSecretsClient().get_secret("GITHUB_TOKEN")
    except Exception as exc:
        abort(f"GITHUB_TOKEN unavailable: {exc}")
os.environ["GITHUB_TOKEN"] = github_token = (github_token or "").strip()
who = json.loads(run(["curl", "-s", "-H", f"Authorization: token {github_token}", "https://api.github.com/user"],
                     capture=True).stdout or "{}")
if who.get("login") != EXPECTED_GITHUB_USER:
    abort(f"token is {who.get('login')!r}")
clone_url = REPO_URL.replace("https://", f"https://x-access-token:{github_token}@")
if not os.path.isdir(f"{SCE_DIR}/.git"):
    run(["git", "clone", "-q", clone_url, SCE_DIR], check=True, env=GIT_ENV)
run(["git", "remote", "set-url", "origin", clone_url], cwd=SCE_DIR)
run(["git", "fetch", "-q", "origin", BRANCH], cwd=SCE_DIR, check=True, env=GIT_ENV)
run(["git", "checkout", "-q", "-f", "--detach", CODE_COMMIT], cwd=SCE_DIR, check=True)
run(["git", "clean", "-fdxq", "-e", RESULTS_PATH], cwd=SCE_DIR, check=True)
got = {p: run(["git", "rev-parse", f"HEAD:{p}"], cwd=SCE_DIR, capture=True).stdout.strip() for p in CODE_TREES}
if got != CODE_TREES:
    abort(f"checked-out code differs from the reviewed commit: {got}")
if sha256(os.path.join(SCE_DIR, FROZEN)) != FROZEN_SHA:
    abort("the frozen prompts differ from the pinned file")
if not os.path.isdir(PUSH_WT):
    run(["git", "worktree", "add", "-f", "--detach", PUSH_WT, f"origin/{BRANCH}"], cwd=SCE_DIR, check=True)
OUT = os.path.join(SCE_DIR, RESULTS_PATH)
os.makedirs(OUT, exist_ok=True)
if run(["git", "cat-file", "-e", f"origin/{BRANCH}:{RESULTS_PATH}"], cwd=SCE_DIR, check=False).returncode == 0:
    run(f"git archive origin/{BRANCH} {RESULTS_PATH} | tar -x -C {SCE_DIR}", cwd=SCE_DIR, check=True)
    print(f"[resume] restored {len(os.listdir(OUT))} files", flush=True)
for f in glob.glob(os.path.join(OUT, "STOPPED.json")):
    os.remove(f)

run([sys.executable, "-m", "pip", "install", "-q", "-e", ".", "tokenizers", f"uv=={UV_PINNED}", "packaging",
     "pyflakes==3.2.0", "jedi==0.19.2", "ast-grep-cli==0.39.6", "onnxruntime", "huggingface_hub", "numpy", "psutil"],
    cwd=SCE_DIR, check=True)
import psutil  # noqa: E402

child_env = dict(os.environ, R3_BUDGET_TOKENS=BUDGET_TOKENS,
                 PYTHONPATH=os.pathsep.join([SCE_DIR, os.path.join(SCE_DIR, "src")]), PYTHONDONTWRITEBYTECODE="1",
                 PATH=os.pathsep.join([os.path.dirname(sys.executable), os.path.expanduser("~/.local/bin"),
                                       os.environ.get("PATH", "")]))
child_env.pop("GITHUB_TOKEN", None)
if shutil.which("uv", path=child_env["PATH"]) is None:
    abort("uv is not on PATH after installing it")
sys.path[:0] = [SCE_DIR, os.path.join(SCE_DIR, "src")]
from harness.experiments.r4 import pyruntime  # noqa: E402

if (pyruntime.PYTHON, pyruntime.UV) != (PYTHON_PINNED, UV_PINNED):
    abort(f"pyruntime pins Python {pyruntime.PYTHON} / uv {pyruntime.UV}, the cell {PYTHON_PINNED} / {UV_PINNED}")
try:
    PY_RUNTIME = pyruntime.prepare(PY_DIR, child_env)
except RuntimeError as exc:
    PY_RUNTIME = {"ok": False, "problems": [str(exc)]}
with open(os.path.join(OUT, "python_runtime.jsonl"), "a") as fh:
    fh.write(json.dumps(dict(PY_RUNTIME, checked_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))) + "\n")
if not PY_RUNTIME.get("ok"):
    stop(f"the Python runtime check failed: {PY_RUNTIME.get('problems')}")
child_env = pyruntime.child_env(PY_DIR, child_env)
os.makedirs(CACHE, exist_ok=True)

TOK_DIR = f"{WORK}/qwen-tokenizer"
TOKENIZER = f"{TOK_DIR}/package/models/tokenizer.json"
if not os.path.exists(TOKENIZER):
    import tarfile
    os.makedirs(TOK_DIR, exist_ok=True)
    urllib.request.urlretrieve(TOKENIZER_URL, f"{TOK_DIR}/pkg.tgz")
    with tarfile.open(f"{TOK_DIR}/pkg.tgz") as tar:
        tar.extract("package/models/tokenizer.json", TOK_DIR)
if sha256(TOKENIZER) != TOKENIZER_SHA:
    stop("the tokenizer is not the reviewed one")
child_env["R3_TOKENIZER"] = TOKENIZER

# ---------- The tasks ----------
from harness.experiments.r4.noanchor import phase_b as PB  # noqa: E402

TASKS = {t["id"]: t for t in PB.smoke_tasks()}
if list(TASKS) != SMOKE_IDS:
    stop(f"phase_b.smoke_tasks() is not the pinned smoke set: {list(TASKS)}")
BLOCKS = [(tid, list(ARMS) if i % 2 == 0 else list(reversed(ARMS))) for i, tid in enumerate(SMOKE_IDS)]
RUNS = [(tid, a) for tid, arms in BLOCKS for a in arms]


def run_id(tid, arm):
    return f"{tid}__{arm}__{SEED}"


def is_done(tid, arm):
    return os.path.exists(os.path.join(OUT, run_id(tid, arm) + ".score.json"))


def n_done():
    return sum(is_done(*x) for x in RUNS)


print(f"[tasks] {len(SMOKE_IDS)} tasks, {len(RUNS)} runs; {n_done()} done", flush=True)

# ---------- The dense index (the private dataset) and the encoder ----------
dirs = sorted({os.path.dirname(m) for m in glob.glob("/kaggle/input/**/manifest.json", recursive=True)
               if glob.glob(os.path.join(os.path.dirname(m), "*", "vectors.f16.npy"))})
if len(dirs) != 1:
    stop(f"attach the dataset noanchor-index-jina-v2 (Add Input -> Datasets); found {dirs}")
INDEX_DIR = dirs[0]
man = json.load(open(os.path.join(INDEX_DIR, "manifest.json")))
n_states = len(glob.glob(os.path.join(INDEX_DIR, "*", "chunks_*.jsonl")))
n_vec = sum(sum(1 for _ in open(p)) for p in glob.glob(os.path.join(INDEX_DIR, "*", "texts.jsonl")))
if not man.get("complete") or man["model"]["revision"] != MODEL_REV or (n_states, n_vec) != (EXPECT_STATES,
                                                                                              EXPECT_VECTORS):
    stop(f"unexpected index: {n_states} states, {n_vec} vectors, revision {man['model']['revision']}")
from huggingface_hub import hf_hub_download  # noqa: E402

for fname in ("onnx/model.onnx", "tokenizer.json"):
    pth = hf_hub_download(ENCODER_REPO, fname, revision=MODEL_REV, cache_dir=f"{BIG}/hf")
    if sha256(pth) != man["model"]["sha256"][fname]:
        stop(f"{fname} differs from the file the index was built with")
    os.makedirs(os.path.dirname(os.path.join(ENC_DIR, fname)), exist_ok=True)
    shutil.copy(pth, os.path.join(ENC_DIR, fname))
for tid in SMOKE_IDS:
    t = TASKS[tid]
    if not os.path.exists(os.path.join(INDEX_DIR, t["repo"], f"chunks_{t['parent'][:12]}.jsonl")):
        stop(f"{tid}: the index has no state {t['repo']}@{t['parent'][:12]}")
print(f"[index] {INDEX_DIR}: {n_states} states, {n_vec} vectors; encoder sha-checked", flush=True)


# ---------- The clones ----------
def free_gb():
    return shutil.disk_usage(BIG).free / 2 ** 30


def clear_caches(why):
    for d in (f"{CACHE}/py/uv-cache", os.path.expanduser("~/.cache/uv")):
        shutil.rmtree(d, ignore_errors=True)
    print(f"[disk] {why}: cleared the download caches, {free_gb():.1f} GB free", flush=True)


os.makedirs(CLONES, exist_ok=True)
for name in sorted({TASKS[t]["repo"] for t in SMOKE_IDS}):
    path = os.path.join(CLONES, name)
    if not os.path.isdir(f"{path}/.git"):
        run(["git", "clone", "-q", REPO_URLS[name], path], check=True, env=GIT_ENV)
    need = {c for t in SMOKE_IDS if TASKS[t]["repo"] == name for c in (TASKS[t]["parent"], TASKS[t]["commit"])}
    if any(run(["git", "-C", path, "cat-file", "-e", c + "^{commit}"], check=False).returncode for c in need):
        run(["git", "-C", path, "fetch", "-q", "origin"], check=True, env=GIT_ENV)
    missing = [c for c in need if run(["git", "-C", path, "cat-file", "-e", c + "^{commit}"], check=False).returncode]
    if missing:
        stop(f"{name}: commits not found after fetching: {missing}")

# ---------- Workspace isolation of the 16 start states (CPU, before any GPU time) ----------
iso_path = os.path.join(OUT, "isolation.json")
if not os.path.exists(iso_path) or not json.load(open(iso_path)).get("pass"):
    from harness.experiments.r4.noanchor import isolation as ISO  # noqa: E402
    rep = ISO.run([TASKS[t] for t in SMOKE_IDS], CLONES, iso_path)
    if not rep["pass"]:
        stop(f"the isolation audit failed: {[r['id'] for r in rep['failures']]}")
print("[ok] isolation: the hidden tests are unreachable in all 16 start states", flush=True)

# ---------- The model ----------
gpu = run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], check=False, capture=True)
gpu_lines = [ln.strip() for ln in (gpu.stdout or "").splitlines() if ln.strip()]
run("apt-get update -qq && apt-get install -y -qq zstd curl git", check=False)
if subprocess.run(["which", "ollama"], capture_output=True).returncode != 0:
    url = f"https://github.com/ollama/ollama/releases/download/v{OLLAMA_VERSION}/ollama-linux-amd64.tar.zst"
    for attempt in range(6):
        r = run(["curl", "-fL", "--retry", "3", "--retry-delay", "10", "-C", "-", "-o", "/tmp/ollama.tar.zst", url],
                check=False, capture=True)
        if r.returncode == 0 and run("zstd -dc /tmp/ollama.tar.zst | tar -t > /dev/null", check=False).returncode == 0:
            break
        if r.returncode in (22, 33, 36) and os.path.exists("/tmp/ollama.tar.zst"):
            os.remove("/tmp/ollama.tar.zst")
        time.sleep(min(20 * 2 ** attempt, 240))
    else:
        stop(f"could not download Ollama {OLLAMA_VERSION}")
    run("tar -I zstd -xf /tmp/ollama.tar.zst -C /usr/local", check=True)
env = dict(os.environ, OLLAMA_HOST=f"127.0.0.1:{PORT}", CUDA_VISIBLE_DEVICES=GPU_GROUP, OLLAMA_KEEP_ALIVE="4h",
           **OLLAMA_ENV)
try:
    urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/version", timeout=2).close()
except Exception:
    subprocess.Popen(["ollama", "serve"], env=env, stdout=open(f"{WORK}/ollama_{PORT}.log", "a"),
                     stderr=subprocess.STDOUT)
server_version = None
for _ in range(60):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/version", timeout=2) as r:
            server_version = json.loads(r.read()).get("version")
            break
    except Exception:
        time.sleep(2)
first = dict(os.environ, OLLAMA_HOST=f"127.0.0.1:{PORT}")
for attempt in range(8):
    if MODEL in (run(["ollama", "list"], capture=True, env=first).stdout or ""):
        break
    if run(["ollama", "pull", MODEL], check=False, env=first).returncode == 0:
        break
    time.sleep(min(15 * 2 ** attempt, 240))
else:
    stop(f"could not pull {MODEL}")
name, tag = MODEL.split(":")
manifests = glob.glob(os.path.join(os.environ.get("OLLAMA_MODELS", os.path.expanduser("~/.ollama/models")),
                                   "manifests", "*", "library", name, tag))
layers = {}
if len(manifests) == 1:
    for layer in json.load(open(manifests[0])).get("layers", []):
        layers[layer["mediaType"].rsplit(".", 1)[-1]] = layer["digest"]
problems = []
if server_version != OLLAMA_VERSION:
    problems.append(f"Ollama server {server_version!r}, pinned {OLLAMA_VERSION}")
if layers != MODEL_LAYERS:
    problems.append(f"model layers {layers}, pinned {MODEL_LAYERS}")
if len(gpu_lines) != 2 or not all("T4" in ln for ln in gpu_lines):
    problems.append(f"GPUs {gpu_lines}, pinned 2 x T4")
environment = {"config_sha256": CONFIG_SHA, "config": CONFIG, "ollama_server": server_version, "model_layers": layers,
               "gpus": gpu_lines, "cpu_count": os.cpu_count(), "ram_gb": round(psutil.virtual_memory().total / 2 ** 30, 1),
               "index_dir": INDEX_DIR, "problems": problems, "ok": not problems,
               "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
with open(os.path.join(OUT, "environment.jsonl"), "a") as fh:
    fh.write(json.dumps(environment) + "\n")
if problems:
    stop("the environment differs from the pinned one: " + "; ".join(problems))
warm = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/chat", data=json.dumps(
    {"model": MODEL, "messages": [{"role": "user", "content": 'Reply with {"ok": true}'}], "format": "json",
     "stream": False, "options": {"num_predict": 10, "num_ctx": NUM_CTX}}).encode(),
    headers={"Content-Type": "application/json"})
urllib.request.urlopen(warm, timeout=900).read()
print(f"[ok] Ollama {server_version}, model layers pinned, GPUs {gpu_lines}", flush=True)

pf = subprocess.run([sys.executable, "-B", "-m", "harness.experiments.r4.noanchor.preflight", "--base-url",
                     f"http://127.0.0.1:{PORT}", "--model", MODEL, "--out", os.path.join(OUT, "preflight.json"),
                     "--versions", *ARMS, "--guards"], cwd=SCE_DIR, env=child_env, capture_output=True, text=True)
print(pf.stdout[-3000:], pf.stderr[-2000:], flush=True)
if pf.returncode != 0:
    stop("the raw-template pre-flight found a prompt mismatch (or failed): see preflight.json")
print("[ok] pre-flight: both menus render as Ollama renders them", flush=True)


# ---------- The runs ----------
def gpu_used_mb():
    r = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                       capture_output=True, text=True)
    try:
        return sum(int(x) for x in r.stdout.split())
    except ValueError:
        return None


def tree_rss_mb(pid):
    try:
        p = psutil.Process(pid)
        return sum(x.memory_info().rss for x in [p] + p.children(recursive=True)) / 2 ** 20
    except psutil.Error:
        return None


def one_run(tid, arm):
    rid = run_id(tid, arm)
    cmd = [sys.executable, "-B", "-m", "harness.experiments.r4.noanchor.phase_b", tid, arm, str(SEED),
           "--clone", os.path.join(CLONES, TASKS[tid]["repo"]), "--out", OUT, "--cache", f"{CACHE}/py",
           "--index-dir", INDEX_DIR, "--model-dir", ENC_DIR, "--base-url", f"http://127.0.0.1:{PORT}",
           "--model", MODEL, "--turn-cap", str(TURN_CAP), *RUN_FLAGS]
    print(f"$ {' '.join(cmd)}", flush=True)
    t0 = time.time()
    peak = {"rss": 0.0, "sys": 0.0, "vram": 0}
    o_path, e_path = os.path.join(BIG, "run_stdout.txt"), os.path.join(BIG, "run_stderr.txt")
    with open(o_path, "w") as o_fh, open(e_path, "w") as e_fh:
        proc = subprocess.Popen(cmd, cwd=SCE_DIR, env=child_env, stdout=o_fh, stderr=e_fh)
        last_push = time.time()
        while proc.poll() is None:
            time.sleep(SAMPLE_S)
            rss = tree_rss_mb(proc.pid)
            peak["rss"] = max(peak["rss"], rss or 0)
            peak["sys"] = max(peak["sys"], psutil.virtual_memory().used / 2 ** 20)
            peak["vram"] = max(peak["vram"], gpu_used_mb() or 0)
            if time.time() - last_push > CHECKPOINT_MIN * 60:
                push_results(f"noanchor smoke: checkpoint during {rid} @ {CODE_COMMIT[:8]}")
                last_push = time.time()
    out, err = open(o_path, errors="replace").read(), open(e_path, errors="replace").read()
    with open(os.path.join(OUT, "runs.log"), "a") as log:
        log.write(f"$ {' '.join(cmd)}\n{out[-5000:]}\n{err[-5000:]}\n")
    rec = {"run": rid, "rc": proc.returncode, "seconds": round(time.time() - t0, 1),
           "peak_rss_mb": round(peak["rss"]), "peak_system_ram_mb": round(peak["sys"]), "peak_vram_mb": peak["vram"],
           "stdout": out.strip()[-400:], "stderr_tail": err[-1500:] if proc.returncode else "",
           "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with open(os.path.join(OUT, "pilot_runs.jsonl"), "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(json.dumps({k: rec[k] for k in ("run", "rc", "seconds", "peak_rss_mb", "peak_vram_mb")}), flush=True)
    return proc.returncode


stopped = False
for i, (tid, arms) in enumerate(BLOCKS, 1):
    if all(is_done(tid, a) for a in arms):
        continue
    if free_gb() < DISK_CLEAN_GB:
        clear_caches(f"before block {i}")
    if free_gb() < DISK_STOP_GB:
        print(f"[disk] {free_gb():.1f} GB free: stopping before block {i}", flush=True)
        stopped = True
        break
    print(f"\n[block {i}/{len(BLOCKS)}] {tid}: {' -> '.join(arms)}", flush=True)
    for arm in arms:
        if is_done(tid, arm):
            continue
        if time.time() > DEADLINE:
            stopped = True
            break
        if one_run(tid, arm) != 0 and time.time() < DEADLINE:      # one infrastructure re-run (check 1)
            print(f"[retry] {run_id(tid, arm)} exited with an error: one re-run", flush=True)
            one_run(tid, arm)
    push_results(f"noanchor smoke: {n_done()}/{len(RUNS)} runs @ {CODE_COMMIT[:8]}")
    if stopped:
        break

# ---------- The audit (CPU) ----------
from harness.experiments.r4.noanchor import smoke_audit as SA  # noqa: E402

rep = SA.audit(OUT, [TASKS[t] for t in SMOKE_IDS], SEED)
json.dump({"runs_done": n_done(), "runs_total": len(RUNS), "code": CODE_COMMIT, "config_sha256": CONFIG_SHA,
           "cell_seconds": round(time.time() - CELL_START, 1)},
          open(os.path.join(OUT, "progress.json"), "w"), indent=1)
verdict = "PASS" if rep["pass"] else "FAIL"
push_results(f"noanchor smoke: {n_done()}/{len(RUNS)} runs, audit {verdict} @ {CODE_COMMIT[:8]}")
print(open(os.path.join(OUT, "SMOKE_AUDIT.md")).read()[:6000], flush=True)
if n_done() < len(RUNS):
    print(f"\n=== {n_done()}/{len(RUNS)} runs: run the cell again to continue (finished runs are kept) ===", flush=True)
else:
    print(f"\n=== SMOKE TEST DONE: {len(RUNS)} runs, audit {verdict}; report back before the full sweep ===",
          flush=True)
