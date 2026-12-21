# ============================================================
# NO-ANCHOR TRACK: BLIND PROMPTS + DENSE INDEXES (docs/r4/phase4/NO_ANCHOR_DESIGN.md §3, §2.3). One unattended
# Kaggle session, GPU T4 x2, no external API.
#
# Step A - the blind prompt writer: a local open model (WRITER, served by Ollama on both T4s) rewrites each of the
#   157 no-anchor tasks (tasks_v4_noanchor.json: 16 + 14 re-derived; tasks_bugfix_v2_all.json: 127) from the
#   pre-exported writer inputs (writer_inputs.jsonl, sha-pinned; the writer sees each change, never summary cards or
#   any engine output). Every answer goes through the scrubber (harness/experiments/r4/noanchor/prompts.py `scrub`):
#   one retry with the violations, then accepted or rejected. Each finished task is appended to generated.jsonl at
#   once (the checkpoint); results are pushed to GitHub every CHECKPOINT_TASKS tasks and at the end, with the review
#   files (review_sample.md: 25 accepted prompts, seed 907; review_flagged.md: every flagged or rejected task) and
#   timing.json (install, model pull, first load, per-task and total seconds).
# Step B - the dense indexes, after Step A has written its files and Ollama is stopped: the official
#   jinaai/jina-embeddings-v2-base-code ONNX export (onnx/model_fp16.onnx on CUDA; stops if CUDA is unavailable;
#   the CPU query encoder is onnx/model.onnx, fp32, and the fp16-vs-fp32 cosine is checked), over the chunks of BASELINE's
#   lexical tool, one index per task start state (repository, revision), deduplicated by chunk text
#   (harness/experiments/r4/noanchor/dense_index.py). The vectors stay in /kaggle/working/noanchor_index (save the
#   notebook's output as a Kaggle dataset: it is the reusable artifact); manifest.json and the ONNX-variant agreement
#   check are pushed to GitHub. No summary-card generation in this job (Phase A2 is separate).
#
# A session stopped by its limit continues when the cell is run again: finished tasks and finished start states are
# kept. Settings: Accelerator GPU T4 x2, Internet ON, secret GITHUB_TOKEN. Paste this whole file into ONE cell.
# Requested by the user 2026-12-21 ("generate all 157 blind no-anchor prompts on Kaggle GPU T4 x2 ... and knock out
# the Jina embedding index build in the same run").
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
CODE_COMMIT = "5d00c229c6655fcbcd492d4e289a32e964d937bf"
REPO_URL = "https://github.com/rohith-hash-stack/SCE.git"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
WRITER = "gemma3:27b"        # Google: neither the solver's family (Mistral) nor the card writer's (Qwen)
# the registry's manifest for WRITER, fetched 2026-12-21
WRITER_LAYERS = {"model": "sha256:3eb75691d2db8bb04109c517466bb10bc0e4f035227d1a46cbba2f1d8e6afa45",
                 "template": "sha256:e0a42594d802e5d31cdc786deb4823edb8adff66094d49de8fffe976d753e348",
                 "params": "sha256:3116c52250752e00dd06b16382e952bd33c34fd79fc4fe3a5d2c77cf7de1b14b"}
OLLAMA_VERSION = "0.34.0"
PORT = 11434
INPUTS_DIR = "reports/task_general/phase4/noanchor/inputs"
INPUTS_SHA = {"writer_inputs.jsonl": "50111408cee6a541c8006789d4e163c86683deaa4b403eda472add5f9185cfb5",
              "repo_definitions.json": "6057265c933fd102ff50220eeed568a444ee982aa38f166cd59313f16922496c"}
DENSE_PLAN = "harness/experiments/r4/noanchor/dense_plan.json"
DENSE_PLAN_SHA = "4e29ef6cbb75a4107c643972144b27b8e55badda3efb965d0e2bc9df469229f9"
N_TASKS = 157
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
SESSION_HOURS = 11.5
STOP_MARGIN_MIN = 20
CHECKPOINT_TASKS = 20
WORK = "/kaggle/working"
SCE_DIR = f"{WORK}/SCE"
PUSH_WT = f"{WORK}/SCE_results"
RESULTS_PATH = "reports/task_general/phase4/noanchor/kaggle_run"
INDEX_OUT = f"{WORK}/noanchor_index"
CLONES = "/tmp/noanchor_clones"
HF_CACHE = "/tmp/hf"
CELL_START = time.time()
DEADLINE = CELL_START + SESSION_HOURS * 3600 - STOP_MARGIN_MIN * 60
GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")
OLLAMA_ENV = {"OLLAMA_NUM_PARALLEL": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0",
              "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_CONTEXT_LENGTH": "12288"}
timing = {"cell_start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(CELL_START))}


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


def mark(key, t0):
    timing[key] = round(time.time() - t0, 1)
    print(f"[time] {key}: {timing[key]} s", flush=True)


if "SET_AT_PIN" in (CODE_COMMIT, DENSE_PLAN_SHA, *INPUTS_SHA.values()):
    abort("this cell is not pinned yet (CODE_COMMIT / input shas); it is for review only")

OUT = os.path.join(SCE_DIR, RESULTS_PATH)


def push_results(message, max_attempts=8):
    json.dump(timing, open(os.path.join(OUT, "timing.json"), "w"), indent=1)
    for attempt in range(max_attempts):
        run(["git", "fetch", "origin", BRANCH], cwd=SCE_DIR, check=False, env=GIT_ENV)
        run(["git", "checkout", "-q", "--detach", f"origin/{BRANCH}"], cwd=PUSH_WT, check=True)
        dst = os.path.join(PUSH_WT, RESULTS_PATH)
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(OUT, dst)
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


# ---------- Setup ----------
print("\n[setup] GitHub token", flush=True)
github_token = os.environ.get("GITHUB_TOKEN")
if not github_token:
    try:
        from kaggle_secrets import UserSecretsClient
        github_token = UserSecretsClient().get_secret("GITHUB_TOKEN")
    except Exception as exc:
        abort(f"GITHUB_TOKEN unavailable: {exc}")
os.environ["GITHUB_TOKEN"] = github_token
who = json.loads(run(["curl", "-s", "-H", f"Authorization: token {github_token}", "https://api.github.com/user"],
                     capture=True).stdout or "{}")
if who.get("login") != EXPECTED_GITHUB_USER:
    abort(f"token is {who.get('login')!r}")

print("\n[setup] Clone and check out the code commit", flush=True)
clone_url = REPO_URL.replace("https://", f"https://x-access-token:{github_token}@")
if not os.path.isdir(f"{SCE_DIR}/.git"):
    run(["git", "clone", clone_url, SCE_DIR], check=True, env=GIT_ENV)
run(["git", "remote", "set-url", "origin", clone_url], cwd=SCE_DIR)
run(["git", "fetch", "origin", BRANCH], cwd=SCE_DIR, check=True, env=GIT_ENV)
run(["git", "checkout", "-q", "-f", "--detach", CODE_COMMIT], cwd=SCE_DIR, check=True)
run(["git", "clean", "-fdx", "-e", RESULTS_PATH], cwd=SCE_DIR, check=True)
for name, want in INPUTS_SHA.items():
    got = hashlib.sha256(open(os.path.join(SCE_DIR, INPUTS_DIR, name), "rb").read()).hexdigest()
    if got != want:
        abort(f"{name} differs from the pinned input: {got}")
if hashlib.sha256(open(os.path.join(SCE_DIR, DENSE_PLAN), "rb").read()).hexdigest() != DENSE_PLAN_SHA:
    abort("dense_plan.json differs from the pinned plan")
if not os.path.isdir(PUSH_WT):
    run(["git", "worktree", "add", "-f", "--detach", PUSH_WT, f"origin/{BRANCH}"], cwd=SCE_DIR, check=True)
os.makedirs(OUT, exist_ok=True)
if run(["git", "cat-file", "-e", f"origin/{BRANCH}:{RESULTS_PATH}"], cwd=SCE_DIR, check=False).returncode == 0:
    run(f"git archive origin/{BRANCH} {RESULTS_PATH} | tar -x -C {SCE_DIR}", cwd=SCE_DIR, check=True)
    if os.path.exists(os.path.join(OUT, "timing.json")):
        timing["previous_sessions"] = json.load(open(os.path.join(OUT, "timing.json")))
    print(f"[resume] restored {os.listdir(OUT)}", flush=True)
sys.path[:0] = [SCE_DIR, os.path.join(SCE_DIR, "src")]
gpu = run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], check=False, capture=True)
timing["gpus"] = [ln.strip() for ln in (gpu.stdout or "").splitlines() if ln.strip()]

# ---------- Step A: the blind prompt writer ----------
from harness.experiments.r4.noanchor import prompts as P   # noqa: E402

gen_path = os.path.join(OUT, "generated.jsonl")
n_done = sum(1 for _ in open(gen_path)) if os.path.exists(gen_path) else 0
if n_done < N_TASKS:
    print(f"\n[A] Ollama {OLLAMA_VERSION} + {WRITER} ({n_done}/{N_TASKS} tasks already done)", flush=True)
    t0 = time.time()
    run("apt-get update -qq && apt-get install -y -qq zstd curl", check=False)
    if shutil.which("zstd") is None:
        abort("zstd is not installed (apt-get failed); it is needed to unpack Ollama")
    if subprocess.run(["which", "ollama"], capture_output=True).returncode != 0:
        url = f"https://github.com/ollama/ollama/releases/download/v{OLLAMA_VERSION}/ollama-linux-amd64.tar.zst"
        tgz = "/tmp/ollama.tar.zst"
        for attempt in range(6):                     # about 1.4 GB: resume a cut transfer instead of failing
            r = run(["curl", "-fL", "--retry", "3", "--retry-delay", "10", "--connect-timeout", "30", "-C", "-",
                     "-o", tgz, url], check=False, capture=True)
            size = os.path.getsize(tgz) if os.path.exists(tgz) else 0
            listed = r.returncode == 0 and run(f"zstd -dc {tgz} | tar -t > /dev/null", check=False).returncode == 0
            print(f"[ollama download] attempt {attempt + 1}: curl exit {r.returncode}, {size / 1e9:.2f} GB, "
                  f"archive {'complete' if listed else 'incomplete'}; {(r.stderr or '').strip()[-300:]}", flush=True)
            if listed:
                break
            if r.returncode in (22, 33, 36) or (r.returncode == 0 and not listed):
                os.remove(tgz) if os.path.exists(tgz) else None      # an HTTP error or a bad file: start over
            time.sleep(min(20 * 2 ** attempt, 240))
        else:
            abort(f"could not download Ollama {OLLAMA_VERSION} from {url} (see the attempts above)")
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
    mark("ollama_install_seconds", t0)
    t0 = time.time()
    first = dict(os.environ, OLLAMA_HOST=f"127.0.0.1:{PORT}")
    for attempt in range(8):
        if run(["ollama", "pull", WRITER], check=False, env=first).returncode == 0:
            break
        time.sleep(min(15 * 2 ** attempt, 240))
    else:
        abort(f"could not pull {WRITER}")
    mark("model_pull_seconds", t0)
    name, tag = WRITER.split(":")
    models_dir = os.environ.get("OLLAMA_MODELS", os.path.expanduser("~/.ollama/models"))
    man = glob.glob(os.path.join(models_dir, "manifests", "*", "library", name, tag))
    layers = {l["mediaType"].rsplit(".", 1)[-1]: l["digest"] for l in json.load(open(man[0]))["layers"]} if man else {}
    if any(layers.get(k) != v for k, v in WRITER_LAYERS.items()):
        abort(f"the pulled {WRITER} differs from the pinned layers: {layers}")
    timing["writer"] = {"model": WRITER, "layers": layers, "options": P.OLLAMA_OPTIONS}
    t0 = time.time()
    call = P.ollama_backend(WRITER, f"http://127.0.0.1:{PORT}")
    _raw, meta = call([{"role": "user", "content": 'Answer with JSON: {"ok": true}'}])
    mark("first_load_and_reply_seconds", t0)
    timing["first_load_duration_ns"] = meta.get("load_duration")
    t_gen = time.time()
    inputs = os.path.join(SCE_DIR, INPUTS_DIR)
    while time.time() < DEADLINE:
        r = P.generate(inputs, OUT, call, WRITER, deadline=DEADLINE, limit=CHECKPOINT_TASKS)
        timing["generation_seconds"] = round(time.time() - t_gen + timing.get("generation_seconds_before", 0), 1)
        timing["generate_status"] = r
        push_results(f"noanchor prompts: {r['generated']}/{N_TASKS} ({r['accepted']} accepted) @ {CODE_COMMIT[:8]}")
        if r["generated"] >= N_TASKS or r["new"] == 0:
            break
    rows = [json.loads(x) for x in open(gen_path)]
    secs = sorted(x["seconds"] for x in rows)
    timing["per_task_seconds"] = {"median": secs[len(secs) // 2], "max": secs[-1], "n": len(secs)} if secs else {}
    server.terminate()
    server.wait(timeout=60)
    time.sleep(5)                                    # the GPUs are free for Step B
    if len(rows) < N_TASKS:
        push_results(f"noanchor prompts: stopped at {len(rows)}/{N_TASKS} (session limit) @ {CODE_COMMIT[:8]}")
        abort(f"Step A stopped at {len(rows)}/{N_TASKS}: run the cell again to continue")

# ---------- Step B: the dense indexes ----------
print("\n[B] jina-embeddings-v2-base-code (official ONNX) indexes", flush=True)
t0 = time.time()
run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "onnxruntime"], check=False)   # the CPU build would shadow it
run([sys.executable, "-m", "pip", "install", "-q", "onnxruntime-gpu", "tokenizers", "huggingface_hub", "numpy"],
    check=True)
mark("dense_install_seconds", t0)
from harness.experiments.r4.noanchor import dense_index as DI   # noqa: E402

plan = json.load(open(os.path.join(SCE_DIR, DENSE_PLAN)))
t0 = time.time()
os.makedirs(CLONES, exist_ok=True)
for repo in plan["states"]:
    if not os.path.isdir(os.path.join(CLONES, repo, ".git")):
        run(["git", "clone", "-q", REPO_URLS[repo], os.path.join(CLONES, repo)], check=True, env=GIT_ENV)
mark("clone_seconds", t0)
t0 = time.time()
meta = DI.fetch_model(HF_CACHE)
mark("encoder_download_seconds", t0)
enc = DI.Encoder(meta["paths"][DI.GPU_BUILD_FILE], meta["paths"]["tokenizer.json"],
                 ["CUDAExecutionProvider", "CPUExecutionProvider"], model_file=DI.GPU_BUILD_FILE)
timing["encoder"] = {"revision": meta["revision"], "sha256": meta["sha256"], "providers": enc.providers,
                     "index_file": DI.GPU_BUILD_FILE}
if "CUDAExecutionProvider" not in enc.providers:      # about 230k chunks: hours on CPU, so stop instead
    push_results(f"noanchor dense index: CUDA unavailable, not built @ {CODE_COMMIT[:8]}")
    abort(f"onnxruntime is not using CUDA ({enc.providers}); Step A's results are pushed, Step B not run")
t0 = time.time()
manifest = DI.build(os.path.join(SCE_DIR, DENSE_PLAN), CLONES, INDEX_OUT, enc, meta, deadline=DEADLINE)
mark("index_build_seconds", t0)
queries = [json.loads(x)["prompt"] for x in open(gen_path)]
queries = [q for q in queries if q][:200]
t0 = time.time()
try:
    agree = DI.agreement(meta, queries, INDEX_OUT)
except Exception as exc:                              # reported, never fatal: the fp32 index is the artifact
    agree = {"error": f"{type(exc).__name__}: {exc}"}
mark("agreement_seconds", t0)
t0 = time.time()
try:
    fidelity = DI.index_fidelity(meta, INDEX_OUT)
except Exception as exc:
    fidelity = {"error": f"{type(exc).__name__}: {exc}"}
mark("fidelity_seconds", t0)
os.makedirs(os.path.join(OUT, "dense"), exist_ok=True)
json.dump(fidelity, open(os.path.join(OUT, "dense", "fp16_index_vs_fp32.json"), "w"), indent=1)
shutil.copy(os.path.join(INDEX_OUT, "manifest.json"), os.path.join(OUT, "dense", "manifest.json"))
json.dump(agree, open(os.path.join(OUT, "dense", "onnx_variant_agreement.json"), "w"), indent=1)
size = sum(os.path.getsize(f) for f in glob.glob(f"{INDEX_OUT}/**/*", recursive=True) if os.path.isfile(f))
timing["index_bytes"] = size
timing["total_seconds"] = round(time.time() - CELL_START, 1)
push_results(f"noanchor dense index: {'complete' if manifest['complete'] else 'partial'}, "
             f"{manifest['stats']['embedded']} vectors @ {CODE_COMMIT[:8]}")
print(f"\n[done] prompts: {OUT}; index: {INDEX_OUT} ({size / 1e6:.0f} MB) - save the notebook output as a dataset",
      flush=True)
if not manifest["complete"]:
    abort("the index stopped at the session limit: run the cell again to continue")
