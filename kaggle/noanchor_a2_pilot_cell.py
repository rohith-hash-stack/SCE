# ============================================================
# NO-ANCHOR TRACK, PHASE A2 PILOT: v2 SUMMARY CARDS ON 9 REPOSITORIES (docs/r4/phase4/NO_ANCHOR_DESIGN.md §13).
#
# Step 1 (GPU): the locked v2 pipeline's own steps (prism.summaries.pipeline.summarize_batch, lint, repair;
#   qwen2.5-coder:14b-instruct-q8_0) over every unique v2 card of the 83 pilot start states (arrow, cattrs,
#   marshmallow, packaging, pendulum, rich, aiohttp, scrapy, sqlglot; non-test source functions). The cards were
#   built on CPU from PRISM's index (phase_a2.card_table) and are committed, sha-pinned, so the GPU never waits for
#   indexing; each card is summarized once. ONE Ollama server across both T4s: the 14B q8_0 model is 15.7 GB and does
#   not fit one 15 GB T4, so two independent workers are not possible with the locked model; 2 requests in parallel
#   (as the hono run measured at 0.90 summaries per second).
# Step 2 (CPU, Ollama stopped): the 91 pilot tasks ranked by bm25_src, dense_src, cards (BM25 and dense), the no-LLM
#   control (signature + docstring, BM25 and dense; jina-embeddings-v2-base-code fp32 on CPU), and the fusions; Top-1/5/
#   10/20/50, MRR, recall within 4K tokens; the pre-registered kill switch (combined_cards must beat dense_src,
#   combined and combined_doc: Top-5 sign test p < 0.10, Top-1 and MRR guardrails).
# Inputs: the card table (reports/task_general/phase4/noanchor/a2_pilot/table/, sha-pinned) and the private dataset
# noanchor-index-jina-v2 (attach it). Outputs pushed to reports/task_general/phase4/noanchor/a2_pilot/run/:
# summaries.jsonl (the checkpoint), eval.jsonl, phase_a2_pilot.json, PHASE_A2_PILOT.md, timing.json; the working copy
# stays in /kaggle/working/a2_cards. A session stopped early continues when the cell is run again.
# The 10 tasks Phase A1 could not score are not in the pilot (appendix: a2_prep/unscored_tags.json).
# Settings: Accelerator GPU T4 x2, Internet ON, secret GITHUB_TOKEN, input dataset noanchor-index-jina-v2.
# Expected: 13,888 cards / 0.90 per second = about 4.3 h of GPU, about 5 h in all (§13.4); one session.
# Paste this whole file into ONE cell.
# ============================================================

import glob
import gzip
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
CODE_COMMIT = "a8f16aa62c20d713e7605398b401445b48053b69"
REPO_URL = "https://github.com/rohith-hash-stack/SCE.git"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
FROZEN = "harness/experiments/r4/noanchor/frozen_prompts_v1.json"
FROZEN_SHA = "49bdd6146f49c9dba1055926120c7a32c4e5e7079131051898cf7bb3556a12a2"
SUMMARIZER = "qwen2.5-coder:14b-instruct-q8_0"
SUMMARIZER_LAYERS = {"model": "sha256:a77bf7065ecb150e9275d050fc27e5781caea978009e8f0b011f6b40c4ccce40",
                     "system": "sha256:66b9ea09bd5b7099cbb4fc820f31b575c0366fa439b08245566692c6784e281e",
                     "template": "sha256:1e65450c30670713aa47fe23e8b9662bdf4065e81cc8e3cbfaa98924fcc0d320"}
OLLAMA_VERSION = "0.34.0"
PORT = 11434
PARALLEL = 2
MODEL_REPO = "jinaai/jina-embeddings-v2-base-code"
MODEL_REV = "516f4baf13dec4ddddda8631e019b5737c8bc250"
EXPECT_STATES, EXPECT_VECTORS = 147, 281819
PILOT_REPOS = {"arrow": "https://github.com/arrow-py/arrow.git", "cattrs": "https://github.com/python-attrs/cattrs.git",
               "marshmallow": "https://github.com/marshmallow-code/marshmallow.git",
               "packaging": "https://github.com/pypa/packaging.git",
               "pendulum": "https://github.com/sdispater/pendulum.git", "rich": "https://github.com/Textualize/rich.git",
               "aiohttp": "https://github.com/aio-libs/aiohttp.git", "scrapy": "https://github.com/scrapy/scrapy.git",
               "sqlglot": "https://github.com/tobymao/sqlglot.git"}
SESSION_HOURS = 11.5
STOP_MARGIN_MIN = 45          # leaves time for Step 2 (CPU) in the same session when Step 1 ends late
CHECKPOINT_BATCHES = 80                   # about 960 cards between pushes
WORK = "/kaggle/working"
SCE_DIR = f"{WORK}/SCE"
PUSH_WT = f"{WORK}/SCE_results"
RESULTS_PATH = "reports/task_general/phase4/noanchor/a2_pilot/run"
TABLE_PATH = "reports/task_general/phase4/noanchor/a2_pilot/table"
TABLE_SHA = {                             # sha256 of the committed card table (13,888 unique v2 card keys)
    "cards.jsonl.gz": "05f415f8a691a49a4c2265c88d095d5f69d557a38b5fa532a77a9ec0b49f2f41",
    "cards_meta.jsonl.gz": "2be9dd23308a1888c5caf812d42467592352f1944f539bb1e5c6d0a3c1acf480",
    "state_functions.jsonl.gz": "e806d7e948c64c926165ac82ad1702ff3e18c875dba99d7ce1fb55933dff4ccd"}
CARDS_DIR = f"{WORK}/a2_cards"            # the working copy (kept in the notebook output)
CLONES = "/tmp/a2/clones"
MODEL_DIR = "/tmp/a2/model"
CELL_START = time.time()
DEADLINE = CELL_START + SESSION_HOURS * 3600 - STOP_MARGIN_MIN * 60
GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")
OLLAMA_ENV = {"OLLAMA_NUM_PARALLEL": str(PARALLEL), "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0",
              "OLLAMA_MAX_LOADED_MODELS": "1"}
BIG = ()                                  # nothing large is pushed: the table is already on the branch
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


if CODE_COMMIT == "SET_AT_PIN" or TABLE_SHA == "SET_AT_PIN":
    abort("this cell is not pinned yet (CODE_COMMIT / TABLE_SHA); it is for review only")
OUT = os.path.join(SCE_DIR, RESULTS_PATH)


def sync_out():
    """The compact copy for GitHub: only the results (the card table is already on the branch)."""
    os.makedirs(OUT, exist_ok=True)
    for f in ("summaries.jsonl", "eval.jsonl", "phase_a2_pilot.json", "PHASE_A2_PILOT.md"):
        src = os.path.join(CARDS_DIR, f)
        if os.path.isfile(src):
            shutil.copy(src, os.path.join(OUT, f))


def push_results(message, max_attempts=8):
    sync_out()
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
    print(f"[push] FAILED - results are still in {CARDS_DIR}", flush=True)
    return False


# ---------- Setup: token, code, resume ----------
github_token = os.environ.get("GITHUB_TOKEN")
if not github_token:
    try:
        from kaggle_secrets import UserSecretsClient
        github_token = UserSecretsClient().get_secret("GITHUB_TOKEN")
    except Exception as exc:
        abort(f"GITHUB_TOKEN unavailable: {exc}")
os.environ["GITHUB_TOKEN"] = github_token = github_token.strip()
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
os.makedirs(CARDS_DIR, exist_ok=True)
for f, want in TABLE_SHA.items():                 # the card table: unpacked into the working directory
    src = os.path.join(SCE_DIR, TABLE_PATH, f)
    if sha256(src) != want:
        abort(f"{f} differs from the pinned card table")
    if f.endswith(".gz"):
        with gzip.open(src, "rb") as a, open(os.path.join(CARDS_DIR, f[:-3]), "wb") as b:
            shutil.copyfileobj(a, b)
if not os.path.exists(os.path.join(CARDS_DIR, "summaries.jsonl")) and run(
        ["git", "cat-file", "-e", f"origin/{BRANCH}:{RESULTS_PATH}/summaries.jsonl"], cwd=SCE_DIR,
        check=False).returncode == 0:              # a new session: resume from the pushed checkpoint
    run(f"git archive origin/{BRANCH} {RESULTS_PATH} | tar -x -C {SCE_DIR}", cwd=SCE_DIR, check=True)
    shutil.copy(os.path.join(OUT, "summaries.jsonl"), os.path.join(CARDS_DIR, "summaries.jsonl"))
    if os.path.exists(os.path.join(OUT, "timing.json")):
        timing["previous_sessions"] = json.load(open(os.path.join(OUT, "timing.json")))
    print(f"[resume] {sum(1 for _ in open(os.path.join(CARDS_DIR, 'summaries.jsonl')))} cards already summarized",
          flush=True)
n_cards = sum(1 for _ in open(os.path.join(CARDS_DIR, "cards.jsonl")))
t0 = time.time()
run([sys.executable, "-m", "pip", "install", "-q", "-e", ".", "onnxruntime", "tokenizers", "huggingface_hub", "numpy"],
    cwd=SCE_DIR, check=True)
sys.path[:0] = [SCE_DIR, os.path.join(SCE_DIR, "src")]
mark("install_seconds", t0)
t0 = time.time()
os.makedirs(CLONES, exist_ok=True)
for repo, url in PILOT_REPOS.items():
    if not os.path.isdir(os.path.join(CLONES, repo, ".git")):
        run(["git", "clone", "-q", url, os.path.join(CLONES, repo)], check=True, env=GIT_ENV)
mark("clone_seconds", t0)

from harness.experiments.r4.noanchor import phase_a2 as P   # noqa: E402

n_done = sum(1 for _ in open(os.path.join(CARDS_DIR, "summaries.jsonl"))) \
    if os.path.exists(os.path.join(CARDS_DIR, "summaries.jsonl")) else 0
timing["cards"] = n_cards

# ---------- Step 1: the cards (GPU) ----------
if n_done < n_cards:
    t0 = time.time()
    run("apt-get update -qq && apt-get install -y -qq zstd curl", check=False)
    if shutil.which("zstd") is None:
        abort("zstd is not installed; it is needed to unpack Ollama")
    if subprocess.run(["which", "ollama"], capture_output=True).returncode != 0:
        url = f"https://github.com/ollama/ollama/releases/download/v{OLLAMA_VERSION}/ollama-linux-amd64.tar.zst"
        tgz = "/tmp/ollama.tar.zst"
        for attempt in range(6):
            r = run(["curl", "-fL", "--retry", "3", "--retry-delay", "10", "--connect-timeout", "30", "-C", "-",
                     "-o", tgz, url], check=False, capture=True)
            listed = r.returncode == 0 and run(f"zstd -dc {tgz} | tar -t > /dev/null", check=False).returncode == 0
            print(f"[ollama download] attempt {attempt + 1}: curl exit {r.returncode}; "
                  f"{'complete' if listed else 'incomplete'}", flush=True)
            if listed:
                break
            if r.returncode in (22, 33, 36) or (r.returncode == 0 and not listed):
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
        abort("ollama not responding")
    if timing["ollama_server"] != OLLAMA_VERSION:
        abort(f"Ollama {timing['ollama_server']!r}, pinned {OLLAMA_VERSION}")
    first = dict(os.environ, OLLAMA_HOST=f"127.0.0.1:{PORT}")
    for attempt in range(8):
        if run(["ollama", "pull", SUMMARIZER], check=False, env=first).returncode == 0:
            break
        time.sleep(min(15 * 2 ** attempt, 240))
    else:
        abort(f"could not pull {SUMMARIZER}")
    name, tag = SUMMARIZER.split(":")
    man = glob.glob(os.path.join(os.path.expanduser("~/.ollama/models"), "manifests", "*", "library", name, tag))
    layers = {l["mediaType"].rsplit(".", 1)[-1]: l["digest"] for l in json.load(open(man[0]))["layers"]} if man else {}
    if any(layers.get(k) != v for k, v in SUMMARIZER_LAYERS.items()):
        abort(f"the pulled {SUMMARIZER} differs from the pinned layers: {layers}")
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/chat", data=json.dumps(
        {"model": SUMMARIZER, "messages": [{"role": "user", "content": "Say ok."}], "stream": False}).encode(),
        headers={"Content-Type": "application/json"})
    urllib.request.urlopen(req, timeout=900).read()                      # load the model onto both GPUs
    mark("ollama_and_model_seconds", t0)
    timing["summarizer"] = {"model": SUMMARIZER, "layers": layers, "parallel": PARALLEL, "gpus": "0,1 (one server)"}
    t_sum = time.time()
    while True:
        r = P.summarize_cards(CARDS_DIR, CARDS_DIR, [f"http://127.0.0.1:{PORT}"], PARALLEL, deadline=DEADLINE,
                              max_batches=CHECKPOINT_BATCHES)
        n_done = r["done"]
        timing["step1_seconds_this_session"] = round(time.time() - t_sum, 1)
        timing.setdefault("step1_batches", []).append({k: r.get(k) for k in ("summarized", "repaired", "failed",
                                                                              "seconds", "calls")})
        push_results(f"noanchor A2 pilot: cards {n_done}/{n_cards} @ {CODE_COMMIT[:8]}")
        if n_done >= n_cards or time.time() > DEADLINE or not (r.get("summarized") or r.get("failed")):
            break
    done_rows = [json.loads(x) for x in open(os.path.join(CARDS_DIR, "summaries.jsonl"))]
    timing["summarize_counts"] = {"cards": n_cards, "done": len(done_rows),
                                  "failed": sum(bool(x.get("failed")) for x in done_rows),
                                  "repaired": sum(bool(x.get("repaired")) for x in done_rows)}
    timing["summaries_per_second"] = round(sum(b.get("summarized") or 0 for b in timing["step1_batches"]) /
                                           max(timing["step1_seconds_this_session"], 1), 3)
    server.terminate()
    if n_done < n_cards:
        push_results(f"noanchor A2 pilot: stopped at {n_done}/{n_cards} cards @ {CODE_COMMIT[:8]}")
        abort(f"Step 1 stopped at {n_done}/{n_cards} cards: run the cell again to continue")

# ---------- Step 2: evaluation (CPU) ----------
t0 = time.time()
dirs = sorted({os.path.dirname(m) for m in glob.glob("/kaggle/input/**/manifest.json", recursive=True)
               if glob.glob(os.path.join(os.path.dirname(m), "*", "vectors.f16.npy"))})
if len(dirs) != 1:
    abort(f"attach the dataset noanchor-index-jina-v2 (Add Input -> Datasets); found {dirs}")
INDEX_DIR = dirs[0]
man = json.load(open(os.path.join(INDEX_DIR, "manifest.json")))
n_states = len(glob.glob(os.path.join(INDEX_DIR, "*", "chunks_*.jsonl")))
n_vec = sum(sum(1 for _ in open(p)) for p in glob.glob(os.path.join(INDEX_DIR, "*", "texts.jsonl")))
if not man.get("complete") or man["model"]["revision"] != MODEL_REV or (n_states, n_vec) != (EXPECT_STATES,
                                                                                              EXPECT_VECTORS):
    abort(f"unexpected index: {n_states} states, {n_vec} vectors, revision {man['model']['revision']}")
from huggingface_hub import hf_hub_download   # noqa: E402

for fname in ("onnx/model.onnx", "tokenizer.json"):
    pth = hf_hub_download(MODEL_REPO, fname, revision=MODEL_REV, cache_dir="/tmp/a2/hf")
    if sha256(pth) != man["model"]["sha256"][fname]:
        abort(f"{fname} differs from the file the index was built with")
    os.makedirs(os.path.dirname(os.path.join(MODEL_DIR, fname)), exist_ok=True)
    shutil.copy(pth, os.path.join(MODEL_DIR, fname))
from harness.experiments.r4.noanchor.dense_index import Encoder   # noqa: E402

enc = Encoder(os.path.join(MODEL_DIR, "onnx", "model.onnx"), os.path.join(MODEL_DIR, "tokenizer.json"),
              ["CPUExecutionProvider"], model_file="onnx/model.onnx")
res = P.evaluate(CLONES, INDEX_DIR, CARDS_DIR, lambda q: enc.encode([q])[0], enc.encode)
mark("step2_seconds", t0)
timing["total_seconds"] = round(time.time() - CELL_START, 1)
ks = res["kill_switch"]
push_results(f"noanchor A2 pilot: evaluated {res['tasks']} tasks, kill switch {'PASS' if ks['pass'] else 'FAIL'} "
             f"@ {CODE_COMMIT[:8]}")
print(open(os.path.join(CARDS_DIR, "PHASE_A2_PILOT.md")).read()[:5000], flush=True)
