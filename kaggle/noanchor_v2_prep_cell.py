# ============================================================
# NO-ANCHOR v2 PREP: BLIND PROMPTS -> GATE -> FREEZE 45 -> DENSE INDEX OF THE NEW STATES
# (docs/r4/phase4/NO_ANCHOR_DESIGN.md §16.18-§16.19). One unattended Kaggle session, GPU T4 x2, no external API.
#
# Order (pre-registered; no solver, no run outcome is ever seen):
#   A. Prompts first: the blind-prompt writer (WRITER on Ollama, both T4s) rewrites the 86 v2 candidates in pick
#      order (writer_inputs.jsonl, sha-pinned): v1's Pass 1 (one retry with the violations), then v1's Pass 2 on the
#      rejections (relaxed class rule, banned-word hint, at most 3 tries). No Pass 3, no hand-written prompt.
#      Meanwhile 2 CPU workers run each candidate's start-state gate, in pick order, independent of the prompts
#      (harness/experiments/r4/noanchor/v2_prep.py setup-gate): the workspace isolation audit, the Move Option (a)
#      dry check for moves, and the baseline set-up / start check on the pinned CPython 3.12.13 / uv 0.13.10 /
#      Rust 1.97.0 (it also writes the expected-test filter every Phase B run reads).
#   B. Freeze: v2_select.freeze walks the pick order and takes, per family (rename 12 hidden-first, signature 11,
#      move 11, delete 11), the first candidates whose prompt was accepted, names no hidden test or path, and whose
#      start-state gate passed. The 45 are written to frozen_prompts_v2.json + tasks_v2.json (in the results; v1 is
#      never touched).
#   C. The dense index of the new start states only (the frozen 45's states that noanchor-index-jina-v2 lacks), with
#      the same pinned encoder (jina-embeddings-v2-base-code @ 516f4baf, fp16 ONNX on CUDA), into
#      /kaggle/working/noanchor_index_v2: save the notebook output as a NEW dataset (e.g. noanchor-index-jina-v2-refactor),
#      never as a version of noanchor-index-jina-v2.
#
# Results: reports/task_general/phase4/noanchor/v2/kaggle_prep (pushed to GitHub at each checkpoint). A session stopped
# by its limit continues when the cell is run again (finished prompts, gates and index states are kept).
# Settings: Accelerator GPU T4 x2, Internet ON, secret GITHUB_TOKEN. No dataset input needed. Paste this whole file
# into ONE cell.
# ============================================================

import concurrent.futures as cf
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

# ---------- Config (pinned) ----------
BRANCH = "feature/option3-contract-axis"
CODE_COMMIT = "f9a595266c75cc5718a5f36b6024f04cc3e83f4e"
CODE_TREES = {"src": "04b21cd5fd068cba284d58bd480be254005eac65", "harness": "3ea0e63c869fcf3022532966341ad7b2c5579fea"}
REPO_URL = "https://github.com/rohith-hash-stack/SCE.git"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
WRITER = "gemma3:27b"        # v1's writer: Google, neither the solver's family (Mistral) nor the card writer's (Qwen)
WRITER_LAYERS = {"model": "sha256:3eb75691d2db8bb04109c517466bb10bc0e4f035227d1a46cbba2f1d8e6afa45",
                 "template": "sha256:e0a42594d802e5d31cdc786deb4823edb8adff66094d49de8fffe976d753e348",
                 "params": "sha256:3116c52250752e00dd06b16382e952bd33c34fd79fc4fe3a5d2c77cf7de1b14b"}
OLLAMA_VERSION = "0.34.0"
PORT = 11434
V2 = "reports/task_general/phase4/noanchor/v2"
CANDIDATES = f"{V2}/tasks_v2_candidates.json"
INPUTS_DIR = f"{V2}/inputs"
PINNED_SHA = {CANDIDATES: "6c4ea2a4e58f855c12be0c483861171afcab9b08599fcda9400469162bbdcf52",
              f"{INPUTS_DIR}/writer_inputs.jsonl": "ea2cc5fc2b66dc7b6ab9ba3d0928694c552a014a467765bca1e15c55da76a1b1",
              f"{INPUTS_DIR}/repo_definitions.json": "c4c382e1bf89cf74bb6379f314a20ab0cd2d60802f30e4d874ef591742e769ad",
              "harness/experiments/r4/noanchor/dense_plan.json":
                  "4e29ef6cbb75a4107c643972144b27b8e55badda3efb965d0e2bc9df469229f9"}
N_CANDIDATES = 86
N_FREEZE = 45
PYTHON_PINNED = "3.12.13"
UV_PINNED = "0.13.10"
RUST_TOOLCHAIN = "1.97.0"
RUSTUP_URL = "https://static.rust-lang.org/rustup/dist/x86_64-unknown-linux-gnu/rustup-init"
ENCODER_REPO = "jinaai/jina-embeddings-v2-base-code"
MODEL_REV = "516f4baf13dec4ddddda8631e019b5737c8bc250"
ENCODER_SHA = {"onnx/model.onnx": "63363fc178428b74620c6f3780cbc7191883fa5c7f84c0945c45eb5c4256733b",
               "onnx/model_fp16.onnx": "1aafc4fcd63d2e6899e88402ff731e7c646c2e435048294a3cbc908a40d45d7c",
               "tokenizer.json": "b01c78a902aa4facb2f47f95449f48e2f7bbfea5d2472ee2f6ce92323c6f86e5"}
REPO_URLS = {
    "aiohttp": "https://github.com/aio-libs/aiohttp.git", "arrow": "https://github.com/arrow-py/arrow.git",
    "cattrs": "https://github.com/python-attrs/cattrs.git", "fastmcp": "https://github.com/jlowin/fastmcp.git",
    "instructor": "https://github.com/567-labs/instructor.git",
    "litestar": "https://github.com/litestar-org/litestar.git",
    "marshmallow": "https://github.com/marshmallow-code/marshmallow.git",
    "packaging": "https://github.com/pypa/packaging.git", "pendulum": "https://github.com/sdispater/pendulum.git",
    "pydantic": "https://github.com/pydantic/pydantic.git", "pydantic-ai": "https://github.com/pydantic/pydantic-ai.git",
    "rich": "https://github.com/Textualize/rich.git", "scrapy": "https://github.com/scrapy/scrapy.git",
    "sqlglot": "https://github.com/tobymao/sqlglot.git", "werkzeug": "https://github.com/pallets/werkzeug.git"}
GATE_WORKERS = 2
GATE_LOOKAHEAD = 6                    # start-state gates run ahead of the freeze: quota + this many per family
SESSION_HOURS = 11.5
STOP_MARGIN_MIN = 30
CHECKPOINT_TASKS = 15
WORK = "/kaggle/working"
SCE_DIR = f"{WORK}/SCE"
PUSH_WT = f"{WORK}/SCE_results"
RESULTS_PATH = f"{V2}/kaggle_prep"
BIG = "/tmp/nbv2prep"
CACHE = f"{BIG}/cache"
PY_DIR = f"{BIG}/python"
CLONES = f"{BIG}/repos"                # the gate's worktrees
INDEX_CLONES = f"{BIG}/index_repos"   # dense_index.build checks revisions out in place: separate clones
HF_CACHE = f"{BIG}/hf"
INDEX_OUT = f"{WORK}/noanchor_index_v2"
CELL_START = time.time()
DEADLINE = CELL_START + SESSION_HOURS * 3600 - STOP_MARGIN_MIN * 60
GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")
OLLAMA_ENV = {"OLLAMA_NUM_PARALLEL": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0",
              "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_CONTEXT_LENGTH": "12288"}
CONFIG = {"code": CODE_COMMIT, "trees": CODE_TREES, "writer": WRITER, "writer_layers": WRITER_LAYERS,
          "ollama": OLLAMA_VERSION, "pinned_sha": PINNED_SHA, "n_candidates": N_CANDIDATES, "n_freeze": N_FREEZE,
          "python": PYTHON_PINNED, "uv": UV_PINNED, "rust": RUST_TOOLCHAIN, "encoder": ENCODER_REPO,
          "encoder_revision": MODEL_REV, "encoder_sha": ENCODER_SHA}
CONFIG_SHA = hashlib.sha256(json.dumps(CONFIG, sort_keys=True).encode()).hexdigest()
timing = {"cell_start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(CELL_START)), "config_sha256": CONFIG_SHA}
print("=" * 64)
print(f"NO-ANCHOR v2 PREP: {N_CANDIDATES} candidates -> freeze {N_FREEZE} -> index the new states; config "
      f"{CONFIG_SHA[:12]}")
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


def mark(key, t0):
    timing[key] = round(time.time() - t0, 1)
    print(f"[time] {key}: {timing[key]} s", flush=True)


if CODE_COMMIT == "SET_AT_PIN" or "SET_AT_PIN" in (*CODE_TREES.values(), *PINNED_SHA.values()):
    abort("this cell is not pinned yet (CODE_COMMIT / CODE_TREES / input shas); it is for review only")

PUSH_LOCK = threading.Lock()


def push_results(message, max_attempts=10):
    with PUSH_LOCK:
        json.dump(timing, open(os.path.join(OUT, "timing.json"), "w"), indent=1)
        if os.path.exists(f"{WORK}/ollama.log"):
            shutil.copy(f"{WORK}/ollama.log", os.path.join(OUT, "ollama_server.log"))
        for attempt in range(max_attempts):
            run(["git", "fetch", "origin", BRANCH], cwd=SCE_DIR, check=False, env=GIT_ENV)
            run(["git", "checkout", "-q", "--detach", f"origin/{BRANCH}"], cwd=PUSH_WT, check=True)
            dst = os.path.join(PUSH_WT, RESULTS_PATH)
            shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(OUT, dst, ignore=shutil.ignore_patterns("*.tmp"))
            run(["git", "add", "-f", RESULTS_PATH], cwd=PUSH_WT)
            if run(["git", "diff", "--cached", "--quiet"], cwd=PUSH_WT, check=False).returncode == 0:
                return True
            run(["git", "-c", "user.email=kaggle@local", "-c", "user.name=Kaggle", "commit", "-q", "-m", message],
                cwd=PUSH_WT, check=True)
            r = run(["git", "push", "origin", f"HEAD:{BRANCH}"], cwd=PUSH_WT, check=False, capture=True, env=GIT_ENV)
            if r.returncode == 0:
                print("[push] ok", flush=True)
                return True
            print(f"[push] exit {r.returncode}: {mask((r.stderr or '') + (r.stdout or ''))[-600:]}", flush=True)
            time.sleep(min(2 ** (attempt + 1), 60))
        print(f"[push] FAILED - results are still in {OUT}", flush=True)
        return False


def stop(msg):
    json.dump({"stopped": msg, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
              open(os.path.join(OUT, "STOPPED.json"), "w"), indent=1)
    push_results(f"noanchor v2 prep: STOPPED: {msg[:120]} @ {CODE_COMMIT[:8]}")
    abort(msg)


# ---------- Setup: token, code, pins, resume ----------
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
for rel, want in PINNED_SHA.items():
    if sha256(os.path.join(SCE_DIR, rel)) != want:
        abort(f"{rel} differs from the pinned file")
if not os.path.isdir(PUSH_WT):
    run(["git", "worktree", "add", "-f", "--detach", PUSH_WT, f"origin/{BRANCH}"], cwd=SCE_DIR, check=True)
OUT = os.path.join(SCE_DIR, RESULTS_PATH)
os.makedirs(OUT, exist_ok=True)
if run(["git", "cat-file", "-e", f"origin/{BRANCH}:{RESULTS_PATH}"], cwd=SCE_DIR, check=False).returncode == 0:
    run(f"git archive origin/{BRANCH} {RESULTS_PATH} | tar -x -C {SCE_DIR}", cwd=SCE_DIR, check=True)
    if os.path.exists(os.path.join(OUT, "timing.json")):
        timing["previous_sessions"] = json.load(open(os.path.join(OUT, "timing.json")))
    print(f"[resume] restored {sorted(os.listdir(OUT))}", flush=True)
for f in glob.glob(os.path.join(OUT, "STOPPED.json")):
    os.remove(f)
json.dump(CONFIG, open(os.path.join(OUT, "config.json"), "w"), indent=1)

run([sys.executable, "-m", "pip", "install", "-q", "-e", ".", "tokenizers", f"uv=={UV_PINNED}", "packaging",
     "pyflakes==3.2.0", "jedi==0.19.2", "huggingface_hub", "numpy"], cwd=SCE_DIR, check=True)
child_env = dict(os.environ, PYTHONPATH=os.pathsep.join([SCE_DIR, os.path.join(SCE_DIR, "src")]),
                 PYTHONDONTWRITEBYTECODE="1",
                 PATH=os.pathsep.join([os.path.dirname(sys.executable), os.path.expanduser("~/.local/bin"),
                                       os.environ.get("PATH", "")]))
child_env.pop("GITHUB_TOKEN", None)
sys.path[:0] = [SCE_DIR, os.path.join(SCE_DIR, "src")]
from harness.experiments.r4 import pyruntime  # noqa: E402

if (pyruntime.PYTHON, pyruntime.UV) != (PYTHON_PINNED, UV_PINNED):
    abort(f"pyruntime pins Python {pyruntime.PYTHON} / uv {pyruntime.UV}, the cell {PYTHON_PINNED} / {UV_PINNED}")
try:
    PY_RUNTIME = pyruntime.prepare(PY_DIR, child_env)
except RuntimeError as exc:
    PY_RUNTIME = {"ok": False, "problems": [str(exc)]}
json.dump(PY_RUNTIME, open(os.path.join(OUT, "python_runtime.json"), "w"), indent=1)
if not PY_RUNTIME.get("ok"):
    stop(f"the Python runtime check failed: {PY_RUNTIME.get('problems')}")
child_env = pyruntime.child_env(PY_DIR, child_env)
os.makedirs(CACHE, exist_ok=True)


def install_rust():
    cargo_bin = os.path.expanduser("~/.cargo/bin")
    t0 = time.time()
    have = run([os.path.join(cargo_bin, "rustc"), "--version"], check=False, capture=True) \
        if os.path.exists(os.path.join(cargo_bin, "rustc")) else None
    if have is None or have.returncode or f"rustc {RUST_TOOLCHAIN} " not in have.stdout:
        urllib.request.urlretrieve(RUSTUP_URL, "/tmp/rustup-init")
        urllib.request.urlretrieve(RUSTUP_URL + ".sha256", "/tmp/rustup-init.sha256")
        if sha256("/tmp/rustup-init") != open("/tmp/rustup-init.sha256").read().split()[0]:
            abort("rustup-init does not match its published sha256")
        os.chmod("/tmp/rustup-init", 0o755)
        run(["/tmp/rustup-init", "-y", "--profile", "minimal", "--default-toolchain", RUST_TOOLCHAIN,
             "--no-modify-path"], check=True)
    v = {k: (run([os.path.join(cargo_bin, k), "--version"], check=False, capture=True).stdout or "").strip()
         for k in ("rustc", "cargo")}
    if not v["rustc"].startswith(f"rustc {RUST_TOOLCHAIN} "):
        abort(f"Rust is not the pinned toolchain: {v}")
    return cargo_bin, {"toolchain": RUST_TOOLCHAIN, **v, "install_seconds": round(time.time() - t0, 1)}


CARGO_BIN, RUST_INFO = install_rust()
child_env["PATH"] = CARGO_BIN + os.pathsep + child_env["PATH"]
json.dump(RUST_INFO, open(os.path.join(OUT, "rust.json"), "w"), indent=1)

from harness.experiments.r4.noanchor import prompts as P   # noqa: E402
from harness.experiments.r4.noanchor import v2_prep as VP  # noqa: E402
from harness.experiments.r4.noanchor import v2_select as VS  # noqa: E402

CANDS = VP.load_candidates(os.path.join(SCE_DIR, CANDIDATES))
if len(CANDS) != N_CANDIDATES:
    abort(f"{len(CANDS)} candidates, expected {N_CANDIDATES}")
BY_ID = {t["id"]: t for t in CANDS}
order_ids = [json.loads(x)["id"] for x in open(os.path.join(SCE_DIR, INPUTS_DIR, P.INPUTS))]
if order_ids != [t["id"] for t in CANDS]:
    abort("writer_inputs.jsonl is not in pick order")

# ---------- Clones ----------
t0 = time.time()
for base in (CLONES, INDEX_CLONES):
    os.makedirs(base, exist_ok=True)
for name in sorted({t["repo"] for t in CANDS}):
    path = os.path.join(CLONES, name)
    if not os.path.isdir(f"{path}/.git"):
        run(["git", "clone", "-q", REPO_URLS[name], path], check=True, env=GIT_ENV)
    need = {c for t in CANDS if t["repo"] == name for c in (t["parent"], t["commit"])}
    if any(run(["git", "-C", path, "cat-file", "-e", c + "^{commit}"], check=False).returncode for c in need):
        run(["git", "-C", path, "fetch", "-q", "origin"], check=True, env=GIT_ENV)
    missing = [c for c in need if run(["git", "-C", path, "cat-file", "-e", c + "^{commit}"], check=False).returncode]
    if missing:
        stop(f"{name}: commits not found after fetching: {missing}")
mark("clone_seconds", t0)

# ---------- The start-state gate (CPU workers, in pick order, beside the writer) ----------
GATE_ROWS = os.path.join(OUT, "setup_gate.jsonl")
EXP_DIR = os.path.join(OUT, "expected")
os.makedirs(EXP_DIR, exist_ok=True)
GATE_LOCK = threading.Lock()


def setup_results():
    out = {}
    if os.path.exists(GATE_ROWS):
        for x in open(GATE_ROWS):
            r = json.loads(x)
            out[r["id"]] = r                          # a later attempt replaces an earlier one
    return out


def run_setup_gate(tid):
    t = BY_ID[tid]
    r = subprocess.run([sys.executable, "-B", "-m", "harness.experiments.r4.noanchor.v2_prep", "setup-gate", tid,
                        "--tasks", os.path.join(SCE_DIR, CANDIDATES), "--clone", os.path.join(CLONES, t["repo"]),
                        "--cache", f"{CACHE}/py", "--expected-dir", EXP_DIR, "--out", GATE_ROWS + f".{tid}.tmp"],
                       cwd=SCE_DIR, env=child_env, capture_output=True, text=True, timeout=3600)
    part = GATE_ROWS + f".{tid}.tmp"
    rec = json.loads(open(part).read().strip().splitlines()[-1]) if os.path.exists(part) else \
        {"id": tid, "ok": False, "reason": f"setup-gate crashed: {(r.stdout + r.stderr)[-500:]}"}
    with GATE_LOCK:
        with open(GATE_ROWS, "a") as fh:
            fh.write(json.dumps(rec) + "\n")
    if os.path.exists(part):
        os.remove(part)
    print(f"[gate] {tid}: {'ok' if rec.get('ok') else rec.get('reason')} ({rec.get('seconds')} s)", flush=True)
    return rec


lookahead = []
per_family = {}
for t in CANDS:                                    # the first quota + GATE_LOOKAHEAD of each family, in pick order
    f = t["v2_family"]
    if per_family.get(f, 0) < VS.QUOTA[f] + GATE_LOOKAHEAD:
        lookahead.append(t["id"])
        per_family[f] = per_family.get(f, 0) + 1
done_gates = setup_results()
pool = cf.ThreadPoolExecutor(max_workers=GATE_WORKERS)
futures = [pool.submit(run_setup_gate, tid) for tid in lookahead if tid not in done_gates]
t_gate = time.time()

# ---------- A. The blind prompt writer (Pass 1, then Pass 2 on the rejections) ----------
P1_DIR = os.path.join(OUT, "pass1")
gen_final = os.path.join(OUT, "generated.jsonl")
inputs = os.path.join(SCE_DIR, INPUTS_DIR)
p1_path = os.path.join(P1_DIR, "generated.jsonl")
n_p1 = sum(1 for _ in open(p1_path)) if os.path.exists(p1_path) else 0
p2_done = os.path.exists(os.path.join(OUT, "pass2_complete.json"))
server = None
if not p2_done:
    print(f"\n[A] Ollama {OLLAMA_VERSION} + {WRITER} (Pass 1: {n_p1}/{N_CANDIDATES} done)", flush=True)
    t0 = time.time()
    run("apt-get update -qq && apt-get install -y -qq zstd curl", check=False)
    if shutil.which("zstd") is None:
        abort("zstd is not installed (apt-get failed); it is needed to unpack Ollama")
    if subprocess.run(["which", "ollama"], capture_output=True).returncode != 0:
        url = f"https://github.com/ollama/ollama/releases/download/v{OLLAMA_VERSION}/ollama-linux-amd64.tar.zst"
        tgz = "/tmp/ollama.tar.zst"
        for attempt in range(6):
            r = run(["curl", "-fL", "--retry", "3", "--retry-delay", "10", "--connect-timeout", "30", "-C", "-",
                     "-o", tgz, url], check=False, capture=True)
            listed = r.returncode == 0 and run(f"zstd -dc {tgz} | tar -t > /dev/null", check=False).returncode == 0
            if listed:
                break
            if r.returncode in (22, 33, 36) or r.returncode == 0:
                os.remove(tgz) if os.path.exists(tgz) else None
            time.sleep(min(20 * 2 ** attempt, 240))
        else:
            abort(f"could not download Ollama {OLLAMA_VERSION}")
        run(f"tar -I zstd -xf {tgz} -C /usr/local", check=True)
    env = dict(os.environ, OLLAMA_HOST=f"127.0.0.1:{PORT}", CUDA_VISIBLE_DEVICES="0,1", OLLAMA_KEEP_ALIVE="4h",
               **OLLAMA_ENV)
    server = subprocess.Popen(["ollama", "serve"], env=env, stdout=open(f"{WORK}/ollama.log", "a"),
                              stderr=subprocess.STDOUT)
    for _ in range(60):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/version", timeout=2) as r:
                timing["ollama_server"] = json.loads(r.read()).get("version")
            break
        except Exception:
            time.sleep(2)
    else:
        abort("ollama not responding (see /kaggle/working/ollama.log)")
    if timing["ollama_server"] != OLLAMA_VERSION:
        abort(f"Ollama server {timing['ollama_server']!r}, pinned {OLLAMA_VERSION}")
    first = dict(os.environ, OLLAMA_HOST=f"127.0.0.1:{PORT}")
    for attempt in range(8):
        if run(["ollama", "pull", WRITER], check=False, env=first).returncode == 0:
            break
        time.sleep(min(15 * 2 ** attempt, 240))
    else:
        abort(f"could not pull {WRITER}")
    name, tag = WRITER.split(":")
    models_dir = os.environ.get("OLLAMA_MODELS", os.path.expanduser("~/.ollama/models"))
    man = glob.glob(os.path.join(models_dir, "manifests", "*", "library", name, tag))
    layers = {x["mediaType"].rsplit(".", 1)[-1]: x["digest"] for x in json.load(open(man[0]))["layers"]} if man else {}
    if any(layers.get(k) != v for k, v in WRITER_LAYERS.items()):
        abort(f"the pulled {WRITER} differs from the pinned layers: {layers}")
    timing["writer"] = {"model": WRITER, "layers": layers, "options": P.OLLAMA_OPTIONS}
    mark("ollama_and_writer_seconds", t0)
    call = P.ollama_backend(WRITER, f"http://127.0.0.1:{PORT}")
    t_gen = time.time()
    while n_p1 < N_CANDIDATES and time.time() < DEADLINE:
        r = P.generate(inputs, P1_DIR, call, WRITER, deadline=DEADLINE, limit=CHECKPOINT_TASKS)
        n_p1 = r["generated"]
        timing["pass1"] = r
        push_results(f"noanchor v2 prompts, Pass 1: {r['generated']}/{N_CANDIDATES} ({r['accepted']} accepted) "
                     f"@ {CODE_COMMIT[:8]}")
        if r["new"] == 0:
            break
    if n_p1 < N_CANDIDATES:
        stop(f"Pass 1 stopped at {n_p1}/{N_CANDIDATES}: run the cell again to continue")
    while time.time() < DEADLINE:
        r = P.generate_pass2(inputs, p1_path, OUT, call, WRITER, deadline=DEADLINE, limit=CHECKPOINT_TASKS)
        timing["pass2"] = r
        push_results(f"noanchor v2 prompts, Pass 2: {r['pass2_done']}/{r['pass2_targets']} "
                     f"({r['pass2_accepted']} accepted) @ {CODE_COMMIT[:8]}")
        if r["pass2_done"] >= r["pass2_targets"] or r["new"] == 0:
            break
    if r["pass2_done"] < r["pass2_targets"]:
        stop("Pass 2 stopped at the session limit: run the cell again to continue")
    json.dump(r, open(os.path.join(OUT, "pass2_complete.json"), "w"), indent=1)
    timing["writer_seconds"] = round(time.time() - t_gen, 1)
    server.terminate()
    server.wait(timeout=60)
    time.sleep(5)
PROMPTS = {r["id"]: r for r in map(json.loads, open(gen_final))}
if set(PROMPTS) != set(BY_ID):
    stop(f"generated.jsonl holds {len(PROMPTS)} of {N_CANDIDATES} candidates")
print(f"[A] prompts: {sum(r['accepted'] for r in PROMPTS.values())} / {N_CANDIDATES} accepted", flush=True)

# ---------- B. Freeze the 45 (pick order; the gate is consumed only as far as needed) ----------
for fu in futures:
    fu.result()
pool.shutdown()
timing["setup_gate_wall_seconds"] = round(time.time() - t_gate, 1)
GATES = setup_results()
gate_log = []


def passed(cand):
    t = BY_ID[cand["id"]]
    if not VP.prompt_gate(t, PROMPTS.get(t["id"]))["ok"]:
        rec = VP.gate_one(t, PROMPTS.get(t["id"]), "", "", None, setup={"ok": False, "reason": "not run"})
    else:
        if t["id"] not in GATES:                    # beyond the lookahead: run now, still in pick order
            GATES[t["id"]] = run_setup_gate(t["id"])
        rec = VP.gate_one(t, PROMPTS[t["id"]], "", "", None, setup=GATES[t["id"]])
    gate_log.append({k: rec.get(k) for k in ("id", "family", "repo", "pick_rank", "ok", "reason")})
    return rec["ok"]


order = [{"id": t["id"], "family": t["v2_family"], "kind": t["family"], "repo": t["repo"],
          "pick_rank": t["pick_rank"]} for t in CANDS]
picked = VS.freeze(order, passed)
json.dump(gate_log, open(os.path.join(OUT, "freeze_gate.json"), "w"), indent=1)
by_fam = {f: sum(p["family"] == f for p in picked) for f in VS.FAMILY_ORDER}
timing["freeze"] = {"picked": len(picked), "by_family": by_fam, "gated": len(gate_log)}
if len(picked) != N_FREEZE:
    stop(f"only {len(picked)} candidates passed the gate ({by_fam}); nothing frozen, no index built")
frozen_tasks = [BY_ID[p["id"]] for p in picked]
fz = VP.freeze_files(frozen_tasks, PROMPTS, OUT, CODE_COMMIT, WRITER)   # into the results folder, never v1's files
for p in picked:                                    # the expected-test filters of the frozen 45, for the sweep
    if not os.path.exists(os.path.join(EXP_DIR, p["id"] + ".json")):
        stop(f"{p['id']}: no expected-test filter was written")
timing["frozen"] = fz
push_results(f"noanchor v2: froze {len(picked)} tasks {by_fam} (prompts sha {fz['prompt_list_sha256'][:12]}) "
             f"@ {CODE_COMMIT[:8]}")
print(f"[B] frozen: {by_fam}", flush=True)

# ---------- C. The dense index of the new start states only ----------
plan = VP.dense_plan_v2(frozen_tasks, os.path.join(SCE_DIR, "harness/experiments/r4/noanchor/dense_plan.json"))
plan_path = os.path.join(OUT, "dense_plan_v2.json")
json.dump(plan, open(plan_path, "w"), indent=1)
print(f"[C] {plan['n_states']} new start states: {plan['states']}", flush=True)
t0 = time.time()
run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "onnxruntime"], check=False)
run([sys.executable, "-m", "pip", "install", "-q", "onnxruntime-gpu", "tokenizers", "huggingface_hub", "numpy"],
    check=True)
from huggingface_hub import hf_hub_download  # noqa: E402

from harness.experiments.r4.noanchor import dense_index as DI  # noqa: E402

paths = {f: hf_hub_download(ENCODER_REPO, f, revision=MODEL_REV, cache_dir=HF_CACHE) for f in ENCODER_SHA}
bad = {f: sha256(p) for f, p in paths.items() if sha256(p) != ENCODER_SHA[f]}
if bad:
    stop(f"encoder files differ from the ones v1's index was built with: {bad}")
meta = {"repo": ENCODER_REPO, "revision": MODEL_REV, "paths": paths, "sha256": dict(ENCODER_SHA)}
enc = DI.Encoder(paths[DI.GPU_BUILD_FILE], paths["tokenizer.json"], ["CUDAExecutionProvider", "CPUExecutionProvider"],
                 model_file=DI.GPU_BUILD_FILE)
if "CUDAExecutionProvider" not in enc.providers:
    stop(f"onnxruntime is not using CUDA ({enc.providers}); the frozen set is pushed, the index not built")
for repo in plan["states"]:
    if not os.path.isdir(os.path.join(INDEX_CLONES, repo, ".git")):
        run(["git", "clone", "-q", os.path.join(CLONES, repo), os.path.join(INDEX_CLONES, repo)], check=True)
mark("index_setup_seconds", t0)
t0 = time.time()
manifest = DI.build(plan_path, INDEX_CLONES, INDEX_OUT, enc, meta, deadline=DEADLINE)
mark("index_build_seconds", t0)
try:
    fidelity = DI.index_fidelity(meta, INDEX_OUT)
except Exception as exc:                              # reported, never fatal
    fidelity = {"error": f"{type(exc).__name__}: {exc}"}
os.makedirs(os.path.join(OUT, "dense"), exist_ok=True)
json.dump(fidelity, open(os.path.join(OUT, "dense", "fp16_index_vs_fp32.json"), "w"), indent=1)
shutil.copy(os.path.join(INDEX_OUT, "manifest.json"), os.path.join(OUT, "dense", "manifest.json"))
timing["index_bytes"] = sum(os.path.getsize(f) for f in glob.glob(f"{INDEX_OUT}/**/*", recursive=True)
                            if os.path.isfile(f))
timing["total_seconds"] = round(time.time() - CELL_START, 1)
push_results(f"noanchor v2 index: {'complete' if manifest['complete'] else 'partial'}, {plan['n_states']} new states, "
             f"{manifest['stats']['embedded']} vectors @ {CODE_COMMIT[:8]}")
if not manifest["complete"]:
    abort("the index stopped at the session limit: run the cell again to continue")
print(f"\n[done] frozen {len(picked)} tasks ({by_fam}); index {INDEX_OUT} ({timing['index_bytes'] / 1e6:.0f} MB, "
      f"{plan['n_states']} new states). Save the notebook output as a NEW dataset (not a version of "
      f"noanchor-index-jina-v2).", flush=True)
