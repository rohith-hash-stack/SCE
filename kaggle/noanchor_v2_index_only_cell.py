# ============================================================
# NO-ANCHOR V2: THE DENSE INDEX ONLY (NO_ANCHOR_DESIGN.md §16.23; user, 2026-12-26: "a minimal index-only Kaggle cell
# that builds only the 11 new start states ... directly into /kaggle/working/noanchor_index_v2").
#
# Why: the prep job (kaggle/noanchor_v2_prep_cell.py) built this index completely (manifest pushed in af59ef5a), but
# its /kaggle/working was not kept as notebook output, so it could not be saved as a dataset. The prompts, the gate and
# the frozen 45 are done and on GitHub; this cell rebuilds only the index, the same way:
#   - the same plan (kaggle_prep/dense_plan_v2.json, sha-pinned): 11 start states of 7 repositories;
#   - the same code (dense_index.build and its chunker, unchanged since the prep job's f9a59526), at the sweep's pinned
#     commit d67c1d5b;
#   - the same encoder: jina-embeddings-v2-base-code @ 516f4baf, the three files the runs use sha-checked against
#     v1's index (noanchor-index-jina-v2), fp16 on CUDA for the index.
# Checks before it finishes (any failure raises, so a bad run is never saved quietly):
#   complete; 11 states, 97,893 chunks, 75,850 vectors, and every repository's vector count equal to the prep job's
#   manifest; the plan's sha256 equal to the one the sweep cell pins (V2_PLAN_SHA); fp16 vs fp32 cosine >= 0.999.
#   Everything but the index is built under /tmp, so /kaggle/working holds only the index (anything else is warned).
#
# Settings: Accelerator GPU T4 x2 (one is used), Internet ON. Secret GITHUB_TOKEN only if the repository is private
# (it is used to read, never to push). No input dataset. Paste this whole file into ONE cell, then
# "Save Version" -> "Save & Run All (Commit)" (an interactive run keeps no Output Data). About 20-25 min.
# When the version finishes: Output tab -> noanchor_index_v2 -> "New Dataset" (a NEW dataset, never a version of
# noanchor-index-jina-v2).
# ============================================================

import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

# ---------- Config (pinned) ----------
REPO_URL = "https://github.com/rohith-hash-stack/SCE.git"
BRANCH = "feature/option3-contract-axis"
CODE_COMMIT = "d67c1d5b26a5c8aea7b08add483535a55b44f071"            # the sweep cell's pin
CODE_TREES = {"src": "04b21cd5fd068cba284d58bd480be254005eac65", "harness": "bfcb1bcc61f9dac239f74940dfb71a69158d61a6"}
PREP = "reports/task_general/phase4/noanchor/v2/kaggle_prep"
PLAN = f"{PREP}/dense_plan_v2.json"
PLAN_SHA = "5e449f1892cc019df6d6eae1132880280b3f93a9274efb34ffdb57598060d9cb"
V2_PLAN_SHA = "b901b710e596e2d7509cd61ca56533a872b72f80ea21bd71eb546fb0be7b5a9e"     # sweep cell: V2_PLAN_SHA
V1_MANIFEST = "reports/task_general/phase4/noanchor/kaggle_run/dense/manifest.json"  # noanchor-index-jina-v2's
EXPECT = {"states": 11, "chunks": 97893, "embedded": 75850,
          "per_repo": {"aiohttp": 7146, "fastmcp": 18125, "litestar": 12575, "marshmallow": 1588, "pydantic": 8273,
                       "pydantic-ai": 18453, "sqlglot": 9690}}
ENCODER_REPO = "jinaai/jina-embeddings-v2-base-code"
MODEL_REV = "516f4baf13dec4ddddda8631e019b5737c8bc250"
ENCODER_SHA = {"onnx/model.onnx": "63363fc178428b74620c6f3780cbc7191883fa5c7f84c0945c45eb5c4256733b",
               "onnx/model_fp16.onnx": "1aafc4fcd63d2e6899e88402ff731e7c646c2e435048294a3cbc908a40d45d7c",
               "tokenizer.json": "b01c78a902aa4facb2f47f95449f48e2f7bbfea5d2472ee2f6ce92323c6f86e5"}
MIN_COSINE = 0.999
REPO_URLS = {
    "aiohttp": "https://github.com/aio-libs/aiohttp.git", "fastmcp": "https://github.com/jlowin/fastmcp.git",
    "litestar": "https://github.com/litestar-org/litestar.git",
    "marshmallow": "https://github.com/marshmallow-code/marshmallow.git",
    "pydantic": "https://github.com/pydantic/pydantic.git", "pydantic-ai": "https://github.com/pydantic/pydantic-ai.git",
    "sqlglot": "https://github.com/tobymao/sqlglot.git"}
WORK = "/kaggle/working"
INDEX_OUT = f"{WORK}/noanchor_index_v2"          # the ONLY thing written under /kaggle/working
BIG = "/tmp/nbidx"
SCE_DIR = f"{BIG}/SCE"
CLONES = f"{BIG}/repos"
HF_CACHE = f"{BIG}/hf"
GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def plan_sha(states):
    return hashlib.sha256(json.dumps(states, sort_keys=True).encode()).hexdigest()


def verify(manifest, out, v1_manifest, fidelity):
    """Every check the finished index must pass; returns the list of problems (empty: good)."""
    problems = []
    st = manifest.get("stats", {})
    if not manifest.get("complete"):
        problems.append("the manifest is not complete")
    for k in ("states", "chunks", "embedded"):
        if st.get(k) != EXPECT[k]:
            problems.append(f"{k}: {st.get(k)}, expected {EXPECT[k]}")
    got = {r: v.get("vectors") for r, v in st.get("per_repo", {}).items()}
    if got != EXPECT["per_repo"]:
        problems.append(f"vectors per repository {got}, expected {EXPECT['per_repo']}")
    if plan_sha(manifest.get("plan", {}).get("states", {})) != V2_PLAN_SHA:
        problems.append("the plan differs from the one the sweep cell pins (V2_PLAN_SHA)")
    a, b = manifest.get("model", {}), v1_manifest["model"]
    for f, want in ENCODER_SHA.items():
        if a.get("sha256", {}).get(f) != want or b["sha256"].get(f) != want:
            problems.append(f"encoder file {f}: not the sha256 of v1's index")
    if a.get("revision") != MODEL_REV or b["revision"] != MODEL_REV:
        problems.append(f"encoder revision {a.get('revision')}, expected {MODEL_REV}")
    n_states = len(glob.glob(os.path.join(out, "*", "chunks_*.jsonl")))
    n_vec = sum(sum(1 for _ in open(p)) for p in glob.glob(os.path.join(out, "*", "texts.jsonl")))
    if (n_states, n_vec) != (EXPECT["states"], EXPECT["embedded"]):        # what the sweep cell counts
        problems.append(f"on disk: {n_states} states, {n_vec} vectors")
    if not fidelity.get("n") or fidelity.get("cosine_min", 0) < MIN_COSINE:
        problems.append(f"fp16 index vs fp32: {fidelity}")
    return problems


def stray(out):
    """What else sits beside the index in /kaggle/working (it would be saved as output too)."""
    return sorted(d for d in os.listdir(os.path.dirname(out)) if d != os.path.basename(out) and not d.startswith("."))


if os.environ.get("NOANCHOR_CELL_DEFS_ONLY"):         # local tests read the definitions above
    raise SystemExit(0)


def run(cmd, cwd=None, check=True):
    shown = " ".join(cmd) if isinstance(cmd, list) else cmd
    tok = os.environ.get("GITHUB_TOKEN")
    print("$", shown.replace(tok, "***") if tok else shown, flush=True)
    return subprocess.run(cmd, cwd=cwd, check=check, env=GIT_ENV, text=True, capture_output=not check)


T0 = time.time()
print("=" * 64 + f"\nNO-ANCHOR V2 INDEX ONLY -> {INDEX_OUT}\n" + "=" * 64, flush=True)
os.makedirs(BIG, exist_ok=True)

# ---------- The code (read only; under /tmp) ----------
token = os.environ.get("GITHUB_TOKEN")
if not token:
    try:
        from kaggle_secrets import UserSecretsClient
        token = UserSecretsClient().get_secret("GITHUB_TOKEN")
    except Exception:
        token = None
os.environ["GITHUB_TOKEN"] = token = (token or "").strip()
url = REPO_URL.replace("https://", f"https://x-access-token:{token}@") if token else REPO_URL
if not os.path.isdir(f"{SCE_DIR}/.git"):
    run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", url, SCE_DIR])
run(["git", "fetch", "-q", "origin", BRANCH], cwd=SCE_DIR)
run(["git", "checkout", "-q", "-f", "--detach", CODE_COMMIT], cwd=SCE_DIR)
got = {p: subprocess.run(["git", "rev-parse", f"HEAD:{p}"], cwd=SCE_DIR, capture_output=True, text=True).stdout.strip()
       for p in CODE_TREES}
if got != CODE_TREES:
    raise SystemExit(f"[ABORT] checked-out code differs from the pinned commit: {got}")
if sha256(os.path.join(SCE_DIR, PLAN)) != PLAN_SHA:
    raise SystemExit("[ABORT] the plan differs from the pinned dense_plan_v2.json")
plan = json.load(open(os.path.join(SCE_DIR, PLAN)))
if plan["n_states"] != EXPECT["states"] or sorted(plan["states"]) != sorted(EXPECT["per_repo"]):
    raise SystemExit(f"[ABORT] unexpected plan: {plan['states']}")
v1_manifest = json.load(open(os.path.join(SCE_DIR, V1_MANIFEST)))
sys.path[:0] = [SCE_DIR, os.path.join(SCE_DIR, "src")]
print(f"[ok] code {CODE_COMMIT[:8]}, plan {PLAN_SHA[:12]}: {plan['states']}", flush=True)

# ---------- Packages and the encoder (sha-checked) ----------
run([sys.executable, "-m", "pip", "uninstall", "-y", "-q", "onnxruntime"], check=False)
run([sys.executable, "-m", "pip", "install", "-q", "onnxruntime-gpu", "tokenizers", "huggingface_hub", "numpy"])
from huggingface_hub import hf_hub_download  # noqa: E402

from harness.experiments.r4.noanchor import dense_index as DI  # noqa: E402

paths = {f: hf_hub_download(ENCODER_REPO, f, revision=MODEL_REV, cache_dir=HF_CACHE) for f in ENCODER_SHA}
bad = {f: sha256(p) for f, p in paths.items() if sha256(p) != ENCODER_SHA[f]}
if bad:
    raise SystemExit(f"[ABORT] encoder files differ from the ones v1's index was built with: {bad}")
meta = {"repo": ENCODER_REPO, "revision": MODEL_REV, "paths": paths, "sha256": dict(ENCODER_SHA)}
enc = DI.Encoder(paths[DI.GPU_BUILD_FILE], paths["tokenizer.json"], ["CUDAExecutionProvider", "CPUExecutionProvider"],
                 model_file=DI.GPU_BUILD_FILE)
if "CUDAExecutionProvider" not in enc.providers:
    raise SystemExit(f"[ABORT] onnxruntime is not using CUDA ({enc.providers}): turn on the GPU accelerator")
print(f"[ok] encoder {MODEL_REV[:8]} sha-checked; providers {enc.providers}", flush=True)

# ---------- The 7 repositories, at the 11 revisions (under /tmp) ----------
os.makedirs(CLONES, exist_ok=True)
for repo, revs in plan["states"].items():
    path = os.path.join(CLONES, repo)
    if not os.path.isdir(f"{path}/.git"):
        run(["git", "clone", "-q", REPO_URLS[repo], path])
    for rev in revs:
        if subprocess.run(["git", "-C", path, "cat-file", "-e", rev + "^{commit}"]).returncode:
            run(["git", "-C", path, "fetch", "-q", "origin", rev])
        if subprocess.run(["git", "-C", path, "cat-file", "-e", rev + "^{commit}"]).returncode:
            raise SystemExit(f"[ABORT] {repo}: revision {rev} not found")

# ---------- Build (fresh) and verify ----------
shutil.rmtree(INDEX_OUT, ignore_errors=True)                  # always a fresh build
plan_path = os.path.join(BIG, "dense_plan_v2.json")
shutil.copy(os.path.join(SCE_DIR, PLAN), plan_path)
manifest = DI.build(plan_path, CLONES, INDEX_OUT, enc, meta)
fidelity = DI.index_fidelity(meta, INDEX_OUT)
print(f"[built] {manifest['stats']}\n[fidelity] {fidelity}", flush=True)
problems = verify(manifest, INDEX_OUT, v1_manifest, fidelity)
subprocess.run(["ls", "-lh", INDEX_OUT])
subprocess.run(["du", "-sh", INDEX_OUT])
subprocess.run(["ls", "-la", WORK])
if stray(INDEX_OUT):
    print(f"[warning] /kaggle/working also holds {stray(INDEX_OUT)}: it is saved as output too", flush=True)
if problems:
    raise SystemExit("[FAILED] the index does not match the prep job's:\n  - " + "\n  - ".join(problems))
print(f"\n=== INDEX OK: {EXPECT['states']} states, {EXPECT['embedded']} vectors, plan {V2_PLAN_SHA[:12]} (the sweep "
      f"cell's V2_PLAN_SHA), {time.time() - T0:.0f} s. When this version is saved: Output -> noanchor_index_v2 -> New "
      f"Dataset (not a version of noanchor-index-jina-v2). ===", flush=True)
