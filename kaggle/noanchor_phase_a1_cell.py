# ============================================================
# NO-ANCHOR TRACK, PHASE A1: OFFLINE DISCOVERY AND EXPANSION (docs/r4/phase4/NO_ANCHOR_DESIGN.md §11). CPU only,
# no model call, no GPU.
#
# On the 152 frozen prompts (harness/experiments/r4/noanchor/frozen_prompts_v1.json), at each task's start state:
#   engines grep, bm25, dense (jina-embeddings-v2-base-code: the stored index; the query on CPU with the official
#   onnx/model.onnx, fp32), hybrid (bm25 + dense, RRF k=60) and prism_t (arm T's task packet; arm R = grep);
#   top-1, top-5, MRR and recall within 4,000 tokens (best chunk per file, and by chunk);
#   expansion from each engine's own top-1: plain name-based call graph vs PRISM references (resolved; and with
#   PRISM's `possible` calls), 2 hops, against each task's all-affected set;
#   splits: prompt_pass, banned_hint_shown, the 12-prompt class-word subset, family.
# Reads the private dataset noanchor-index-jina-v2 (attach it: Add Input -> Datasets -> noanchor-index-jina-v2), checks
# its tar's SHA-256, extracts it; downloads the two encoder files at the index's model revision and checks their sha256
# against the index manifest; clones the 15 upstream repositories. Results (results.jsonl, phase_a1.json, PHASE_A1.md,
# timing.json) go to reports/task_general/phase4/noanchor/phase_a1/ on the branch, pushed every CHECKPOINT_STATES start
# states and at the end. A session stopped early continues when the cell is run again.
# Phase A2 (v2 summary cards), arm PRISM_GW_U and the frozen R4 records are not touched.
# Settings: Accelerator None (CPU), Internet ON, secret GITHUB_TOKEN, input dataset noanchor-index-jina-v2.
# Paste this whole file into ONE cell.
# ============================================================

import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import time

# ---------- Config (pinned) ----------
BRANCH = "feature/option3-contract-axis"
CODE_COMMIT = "63028d62859088ded0ff24f46206463a7d330056"
REPO_URL = "https://github.com/rohith-hash-stack/SCE.git"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
FROZEN = "harness/experiments/r4/noanchor/frozen_prompts_v1.json"
FROZEN_SHA = "49bdd6146f49c9dba1055926120c7a32c4e5e7079131051898cf7bb3556a12a2"
INDEX_TAR = "noanchor_index_516f4baf.tar"
INDEX_TAR_SHA = "f30c77a3826000954f0fc65dec06ecb9c3924679496c4fdb3dcde5c481071b24"
MODEL_REPO = "jinaai/jina-embeddings-v2-base-code"
MODEL_REV = "516f4baf13dec4ddddda8631e019b5737c8bc250"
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
CHECKPOINT_STATES = 15
WORK = "/kaggle/working"
SCE_DIR = f"{WORK}/SCE"
PUSH_WT = f"{WORK}/SCE_results"
RESULTS_PATH = "reports/task_general/phase4/noanchor/phase_a1"
INDEX_DIR = "/tmp/a1/noanchor_index"
MODEL_DIR = "/tmp/a1/model"
CLONES = "/tmp/a1/clones"
CELL_START = time.time()
DEADLINE = CELL_START + SESSION_HOURS * 3600 - STOP_MARGIN_MIN * 60
GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")
timing = {"cell_start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(CELL_START))}


def mask(text):
    tok = os.environ.get("GITHUB_TOKEN")
    return text.replace(tok, "***") if tok else text


def run(cmd, cwd=None, check=True, env=None, capture=False):
    print(f"$ {mask(cmd if isinstance(cmd, str) else ' '.join(cmd))}", flush=True)
    return subprocess.run(cmd, cwd=cwd, check=check, env=env, shell=isinstance(cmd, str), capture_output=capture,
                          text=True)


def abort(msg):
    print(f"[ABORT] {msg}", file=sys.stderr, flush=True)
    raise SystemExit(1)


def mark(key, t0):
    timing[key] = round(time.time() - t0, 1)
    print(f"[time] {key}: {timing[key]} s", flush=True)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


if "SET_AT_PIN" in (CODE_COMMIT, FROZEN_SHA):
    abort("this cell is not pinned yet (CODE_COMMIT / FROZEN_SHA); it is for review only")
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


# ---------- Setup: token, code, the frozen prompts ----------
github_token = os.environ.get("GITHUB_TOKEN")
if not github_token:
    try:
        from kaggle_secrets import UserSecretsClient
        github_token = UserSecretsClient().get_secret("GITHUB_TOKEN")
    except Exception as exc:
        abort(f"GITHUB_TOKEN unavailable: {exc}")
os.environ["GITHUB_TOKEN"] = github_token.strip()
github_token = os.environ["GITHUB_TOKEN"]
who = json.loads(run(["curl", "-s", "-H", f"Authorization: token {github_token}", "https://api.github.com/user"],
                     capture=True).stdout or "{}")
if who.get("login") != EXPECTED_GITHUB_USER:
    abort(f"token is {who.get('login')!r}")
clone_url = REPO_URL.replace("https://", f"https://x-access-token:{github_token}@")
shutil.rmtree(SCE_DIR, ignore_errors=True)
shutil.rmtree(PUSH_WT, ignore_errors=True)
run(["git", "clone", "-q", "--branch", BRANCH, clone_url, SCE_DIR], check=True, env=GIT_ENV)
run(["git", "checkout", "-q", "-f", "--detach", CODE_COMMIT], cwd=SCE_DIR, check=True)
if sha256(os.path.join(SCE_DIR, FROZEN)) != FROZEN_SHA:
    abort("frozen_prompts_v1.json differs from the pinned file")
run(["git", "worktree", "add", "-f", "--detach", PUSH_WT, f"origin/{BRANCH}"], cwd=SCE_DIR, check=True)
os.makedirs(OUT, exist_ok=True)
if run(["git", "cat-file", "-e", f"origin/{BRANCH}:{RESULTS_PATH}/results.jsonl"], cwd=SCE_DIR,
       check=False).returncode == 0:                  # resume from the pushed checkpoint
    run(f"git archive origin/{BRANCH} {RESULTS_PATH} | tar -x -C {SCE_DIR}", cwd=SCE_DIR, check=True)
    if os.path.exists(os.path.join(OUT, "timing.json")):
        timing["previous_sessions"] = json.load(open(os.path.join(OUT, "timing.json")))
    print(f"[resume] {sum(1 for _ in open(os.path.join(OUT, 'results.jsonl')))} tasks already scored", flush=True)

t0 = time.time()
run([sys.executable, "-m", "pip", "install", "-q", "-e", ".", "onnxruntime", "tokenizers", "huggingface_hub",
     "numpy"], cwd=SCE_DIR, check=True)
sys.path[:0] = [SCE_DIR, os.path.join(SCE_DIR, "src")]
mark("install_seconds", t0)

# ---------- The index (the private dataset), checked ----------
t0 = time.time()
EXPECT_STATES, EXPECT_VECTORS = 147, 281819
tars = glob.glob(f"/kaggle/input/**/{INDEX_TAR}", recursive=True)
# Kaggle unpacks an uploaded .tar into a folder: the index is then the folder holding manifest.json and the
# per-repository vectors (used in place, read-only)
dirs = sorted({os.path.dirname(m) for m in glob.glob("/kaggle/input/**/manifest.json", recursive=True)
               if glob.glob(os.path.join(os.path.dirname(m), "*", "vectors.f16.npy"))})
if tars:
    if sha256(tars[0]) != INDEX_TAR_SHA:
        abort(f"{INDEX_TAR} differs from the uploaded archive (sha256)")
    if not os.path.exists(os.path.join(INDEX_DIR, "manifest.json")):
        os.makedirs(os.path.dirname(INDEX_DIR), exist_ok=True)
        with tarfile.open(tars[0]) as tf:
            tf.extractall(os.path.dirname(INDEX_DIR))
    timing["index_source"] = {"tar": tars[0], "sha256_checked": True}
elif len(dirs) == 1:
    INDEX_DIR = dirs[0]
    timing["index_source"] = {"folder": INDEX_DIR, "sha256_checked": False,
                              "why": "Kaggle unpacked the uploaded tar; checked by manifest and counts instead"}
else:
    abort(f"attach the dataset noanchor-index-jina-v2 (Add Input -> Datasets); found tars {tars}, folders {dirs}")
man = json.load(open(os.path.join(INDEX_DIR, "manifest.json")))
if not man.get("complete") or man["model"]["revision"] != MODEL_REV:
    abort(f"unexpected index manifest: complete {man.get('complete')}, revision {man['model']['revision']}")
n_states = len(glob.glob(os.path.join(INDEX_DIR, "*", "chunks_*.jsonl")))
n_vectors = 0
for d in sorted(glob.glob(os.path.join(INDEX_DIR, "*", "texts.jsonl"))):
    with open(d) as fh:
        rows = sum(1 for _ in fh)
    vec = os.path.join(os.path.dirname(d), "vectors.f16.npy")
    import numpy as np                                  # noqa: E402
    if np.load(vec, mmap_mode="r").shape != (rows, 768):
        abort(f"{vec} does not match its texts.jsonl ({rows} rows)")
    n_vectors += rows
top = [m for m in glob.glob("/kaggle/input/**/manifest.json", recursive=True)
       if os.path.dirname(m) != INDEX_DIR and not glob.glob(os.path.join(os.path.dirname(m), "*", "vectors.f16.npy"))]
same_top = all(json.load(open(m)) == man for m in top)
timing["index_check"] = {"states": n_states, "vectors": n_vectors, "dataset_manifest_matches": same_top}
print(f"[index] {INDEX_DIR}: {timing['index_check']}", flush=True)
if n_states != EXPECT_STATES or n_vectors != EXPECT_VECTORS or not same_top:
    abort(f"the attached index differs from the one built: {timing['index_check']}")
mark("index_extract_seconds", t0)

# ---------- The query encoder: the official fp32 ONNX file at the index's revision ----------
t0 = time.time()
from huggingface_hub import hf_hub_download   # noqa: E402

for name in ("onnx/model.onnx", "tokenizer.json"):
    p = hf_hub_download(MODEL_REPO, name, revision=MODEL_REV, cache_dir="/tmp/a1/hf")
    if sha256(p) != man["model"]["sha256"][name]:
        abort(f"{name} differs from the file the index was built with")
    os.makedirs(os.path.dirname(os.path.join(MODEL_DIR, name)), exist_ok=True)
    shutil.copy(p, os.path.join(MODEL_DIR, name))
mark("encoder_download_seconds", t0)

# ---------- The repositories ----------
t0 = time.time()
os.makedirs(CLONES, exist_ok=True)
for repo, url in REPO_URLS.items():
    if not os.path.isdir(os.path.join(CLONES, repo, ".git")):
        run(["git", "clone", "-q", url, os.path.join(CLONES, repo)], check=True, env=GIT_ENV)
mark("clone_seconds", t0)

# ---------- Phase A1 ----------
from harness.experiments.r4.noanchor import phase_a1 as A   # noqa: E402

timing["config"] = {"code": CODE_COMMIT, "frozen_sha256": FROZEN_SHA, "index_tar_sha256": INDEX_TAR_SHA,
                    "model_revision": MODEL_REV, "engines": list(A.ENGINES), "budget_tokens": A.BUDGET_TOKENS,
                    "rrf_k": A.RRF_K, "hop2_seeds": A.HOP2_SEEDS}
encode = A.onnx_encoder(MODEL_DIR)
t_run = time.time()
while True:
    r = A.run(CLONES, INDEX_DIR, OUT, encode, prism=True, deadline=DEADLINE, max_states=CHECKPOINT_STATES)
    timing["scoring_seconds_this_session"] = round(time.time() - t_run, 1)
    timing["status"] = r
    rep = A.report(OUT)
    push_results(f"noanchor phase A1: {r['done']}/{r['total']} tasks scored @ {CODE_COMMIT[:8]}")
    if r["done"] >= r["total"] or r["new"] == 0 or time.time() > DEADLINE:
        break
timing["total_seconds"] = round(time.time() - CELL_START, 1)
push_results(f"noanchor phase A1: done, {r['done']}/{r['total']} @ {CODE_COMMIT[:8]}")
print(open(os.path.join(OUT, "PHASE_A1.md")).read()[:4000], flush=True)
if r["done"] < r["total"]:
    abort(f"stopped at {r['done']}/{r['total']}: run the cell again to continue")
