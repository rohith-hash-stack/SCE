# ============================================================
# NO-ANCHOR V2 SWEEP, SHARDED FINISH: the 122 (task, seed) pairs = 244 runs that bc582b4f had not run (seed 912 from
# v2-move-12, and all of seed 913), in 6 shards run in parallel (NO_ANCHOR_DESIGN.md §16.27; user, 2026-12-31).
#
# What is the same as kaggle/noanchor_v2_sweep_cell.py (left byte-identical, pinned to d67c1d5b): the code commit and
# its trees, every pin (model, Ollama, runtime, encoder, indexes, frozen files), the run flags, the pre-flight checks,
# each run's command, the halts and quarantines, and the CONFIG block (so config_sha256 is the original's).
# What differs, and only this:
#   - SHARD_ID picks one shard of the frozen plan below (docs/r4/phase4/sweep_shards/shard_plan.json, sha-checked);
#     the cell checks at every start that the plan is exactly the pairs the base commit had not run, the shards
#     disjoint, and each pair's arm order the pre-registered schedule's;
#   - results go to this shard's own folder, phase_b/sweep_v2_shard<SHARD_ID>/ on the same branch, so shards never
#     touch each other's files or the base folder sweep_v2/ (the confirmation study's convention, r4_confirm_*_cell.py);
#   - the expected-test filters and the isolation report are copied from the base folder at bc582b4f (never
#     recomputed: both arms of every seed read the same filter files);
#   - shard id and Kaggle metadata are logged in sessions.jsonl, pilot_runs.jsonl and the status file (SHARD_STATUS.md);
#   - DRY_RUN = True stops after the plan checks, before any package, model or GPU step, and prints this shard's pairs.
# Order: inside a shard, schedule order (seed 912's pairs first). Across shards, seeds 912 and 913 run at the same time;
# runs are independent, so only wall-clock order changes, never what a run sees.
# Resume: run the cell again with the same SHARD_ID; finished runs are kept and never repeated (sweep.runs_to_do).
# Merge when all 6 are done: python3 scripts/merge_sweep_shards.py (432 runs, 0 duplicates, 0 missing, parity).
# Settings: Accelerator GPU T4 x2, Internet ON, secret GITHUB_TOKEN (a token of rohith-hash-stack), input datasets
# noanchor-index-jina-v2 AND noanchor-index-jina-v2-refactor (found by their manifests; any slug or owner).
# SET SHARD_ID (0-5) below; nothing else is to be edited.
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

# ---------- Config (pinned at review) ----------
BRANCH = "feature/option3-contract-axis"
CODE_COMMIT = "d67c1d5b26a5c8aea7b08add483535a55b44f071"
CODE_TREES = {"src": "04b21cd5fd068cba284d58bd480be254005eac65", "harness": "bfcb1bcc61f9dac239f74940dfb71a69158d61a6"}
REPO_URL = "https://github.com/rohith-hash-stack/SCE.git"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
HARNESS_VERSION = "3"
SEEDS = (911, 912, 913)
ARMS = ("BASE_IDE", "PRISM_GW_U")
N_TASKS = 72
FROZEN_V1 = "harness/experiments/r4/noanchor/frozen_prompts_v1.json"
FROZEN_V1_SHA = "49bdd6146f49c9dba1055926120c7a32c4e5e7079131051898cf7bb3556a12a2"
FROZEN_V2 = "harness/experiments/r4/noanchor/frozen_prompts_v2.json"
FROZEN_V2_SHA = "540280ff0f3af342d6558b00700d82e4c1e97641efcd779e21a01b0c7e9272b9"
TASKS_V2 = "harness/experiments/r4/noanchor/tasks_v2.json"
TASKS_V2_SHA = "edc91cb361972ae9cc56652a63891c196b9a37900c52a55f94587e67dba3dee3"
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
             "--harness-version", "3", "--loop-mask", "off", "--v2"]
RUST_TOOLCHAIN = "1.97.0"
RUSTUP_URL = "https://static.rust-lang.org/rustup/dist/x86_64-unknown-linux-gnu/rustup-init"
TOKENIZER_URL = "https://registry.npmjs.org/@lenml/tokenizer-qwen2_5/-/tokenizer-qwen2_5-3.7.2.tgz"
TOKENIZER_SHA = "c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539"
PYTHON_PINNED = "3.12.13"
UV_PINNED = "0.13.10"
ENCODER_REPO = "jinaai/jina-embeddings-v2-base-code"
MODEL_REV = "516f4baf13dec4ddddda8631e019b5737c8bc250"
V1_INDEX_DATASET = "noanchor-index-jina-v2"
V1_INDEX = (147, 281819)                       # states, vectors
V1_PLAN_SHA = "8a7bdd8836de9bd4539590f5364a7512716811e7ec1a6ae004045f009613c36a"                     # sha256 of each index manifest's plan: how the cell finds each
V2_PLAN_SHA = "b901b710e596e2d7509cd61ca56533a872b72f80ea21bd71eb546fb0be7b5a9e"                     # attached index, whatever the dataset's slug (sweep.identify_indexes)
V2_INDEX_DATASET = None                        # the NEW dataset's slug: not given yet (found by V2_PLAN_SHA)
V2_INDEX = (11, 75850)                        # states, vectors (from kaggle_prep/dense/manifest.json)
PREP_RESULTS = "reports/task_general/phase4/noanchor/v2/kaggle_prep"     # its expected/<id>.json: v2's filters
REPO_URLS = {
    "aiohttp": "https://github.com/aio-libs/aiohttp.git", "arrow": "https://github.com/arrow-py/arrow.git",
    "cattrs": "https://github.com/python-attrs/cattrs.git", "instructor": "https://github.com/567-labs/instructor.git",
    "litestar": "https://github.com/litestar-org/litestar.git", "fastmcp": "https://github.com/jlowin/fastmcp.git",
    "packaging": "https://github.com/pypa/packaging.git", "pendulum": "https://github.com/sdispater/pendulum.git",
    "pydantic-ai": "https://github.com/pydantic/pydantic-ai.git", "rich": "https://github.com/Textualize/rich.git",
    "scrapy": "https://github.com/scrapy/scrapy.git", "sqlglot": "https://github.com/tobymao/sqlglot.git",
    "werkzeug": "https://github.com/pallets/werkzeug.git", "marshmallow":
    "https://github.com/marshmallow-code/marshmallow.git", "pydantic": "https://github.com/pydantic/pydantic.git"}
SAMPLE_S = 5
DISK_CLEAN_GB = 5
DISK_STOP_GB = 2
WORK = "/kaggle/working"
SCE_DIR = f"{WORK}/SCE"
PUSH_WT = f"{WORK}/SCE_results"
RESULTS_PATH = "reports/task_general/phase4/noanchor/phase_b/sweep_v2"
BIG = "/tmp/nbsweep"
CACHE = f"{BIG}/cache"
PY_DIR = f"{BIG}/python"
CLONES = f"{BIG}/repos"
ENC_DIR = f"{BIG}/encoder"
CELL_START = time.time()
GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")
CONFIG = {"code": CODE_COMMIT, "trees": CODE_TREES, "harness_version": HARNESS_VERSION, "seeds": SEEDS, "arms": ARMS,
          "n_tasks": N_TASKS, "frozen_v1_sha256": FROZEN_V1_SHA, "frozen_v2_sha256": FROZEN_V2_SHA,
          "tasks_v2_sha256": TASKS_V2_SHA, "model": MODEL, "model_layers": MODEL_LAYERS, "ollama": OLLAMA_VERSION,
          "ollama_env": OLLAMA_ENV, "num_ctx": NUM_CTX, "turn_cap": TURN_CAP, "budget_tokens": BUDGET_TOKENS,
          "run_flags": RUN_FLAGS, "python": PYTHON_PINNED, "uv": UV_PINNED, "rust": RUST_TOOLCHAIN,
          "encoder": ENCODER_REPO, "encoder_revision": MODEL_REV, "index_v1": [V1_INDEX_DATASET, *V1_INDEX],
          "index_v2": [V2_INDEX_DATASET, *V2_INDEX],
          "index_plans": [V1_PLAN_SHA, V2_PLAN_SHA]}
CONFIG_SHA = hashlib.sha256(json.dumps(CONFIG, sort_keys=True).encode()).hexdigest()

# ---------- The shard (set SHARD_ID; everything else is pinned) ----------
SHARD_ID = None                       # SET THIS: 0, 1, 2, 3, 4 or 5 (one Kaggle session per shard)
NUM_SHARDS = 6
DRY_RUN = False                       # True: check the plan, print this shard's pairs, stop (no GPU, no packages)
BASE_COMMIT = "bc582b4f742e2c7cff08d73c51e3259a29ef4cff"
BASE_RESULTS = RESULTS_PATH           # the base folder (sweep_v2/): read only, never pushed to
SHARD_PLAN_SHA = "1d91a1d2787983b436638afcb69a978657bc62f9ba00399b455d5e5a1ad8914f"
SHARD_PLAN = {
    "0": [
        {"seed": 912, "task": "v2-move-07", "family": "move", "repo": "litestar", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "p3-hidden-11-na", "family": "rename", "repo": "aiohttp", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "v2-signature-04", "family": "signature", "repo": "cattrs", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "bd-move-02-na", "family": "move", "repo": "cattrs", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "v2-signature-10", "family": "signature", "repo": "instructor", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "p3-hidden-12-na", "family": "rename", "repo": "aiohttp", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "v2-delete-22", "family": "delete", "repo": "sqlglot", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "v2-delete-23", "family": "delete", "repo": "sqlglot", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "bd-delete-08", "family": "delete", "repo": "werkzeug", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-signature-05", "family": "signature", "repo": "fastmcp", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-signature-09", "family": "signature", "repo": "instructor", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-delete-10", "family": "delete", "repo": "instructor", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "bd-signature-01", "family": "signature", "repo": "aiohttp", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-move-14", "family": "move", "repo": "scrapy", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-signature-06", "family": "signature", "repo": "fastmcp", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-rename-11", "family": "rename", "repo": "litestar", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-signature-17", "family": "signature", "repo": "werkzeug", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "bd-move-08-na", "family": "move", "repo": "sqlglot", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-signature-07", "family": "signature", "repo": "fastmcp", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-move-02", "family": "move", "repo": "cattrs", "arms": ["PRISM_GW_U", "BASE_IDE"]},
    ],
    "1": [
        {"seed": 912, "task": "v2-rename-16", "family": "rename", "repo": "pendulum", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "bd-signature-01", "family": "signature", "repo": "aiohttp", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "bd-move-07-na", "family": "move", "repo": "sqlglot", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "p3-hidden-10-na", "family": "rename", "repo": "werkzeug", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "bd-move-04-na", "family": "move", "repo": "pendulum", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "v2-signature-17", "family": "signature", "repo": "werkzeug", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "v2-rename-25", "family": "rename", "repo": "werkzeug", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "v2-delete-16", "family": "delete", "repo": "pydantic", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "v2-move-02", "family": "move", "repo": "cattrs", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "bd-signature-02", "family": "signature", "repo": "arrow", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "bd-signature-04", "family": "signature", "repo": "cattrs", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-move-05", "family": "move", "repo": "litestar", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "bd-signature-08", "family": "signature", "repo": "packaging", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "bd-move-05-na", "family": "move", "repo": "rich", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-delete-01", "family": "delete", "repo": "aiohttp", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "bd-delete-06", "family": "delete", "repo": "werkzeug", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-delete-07", "family": "delete", "repo": "fastmcp", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-rename-08", "family": "rename", "repo": "instructor", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-delete-23", "family": "delete", "repo": "sqlglot", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "bd-delete-08", "family": "delete", "repo": "werkzeug", "arms": ["PRISM_GW_U", "BASE_IDE"]},
    ],
    "2": [
        {"seed": 912, "task": "v2-delete-11", "family": "delete", "repo": "litestar", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "v2-delete-21", "family": "delete", "repo": "sqlglot", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "bd-delete-06", "family": "delete", "repo": "werkzeug", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "p3-hidden-07-na", "family": "rename", "repo": "scrapy", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "v2-signature-02", "family": "signature", "repo": "arrow", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "v2-rename-11", "family": "rename", "repo": "litestar", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "v2-delete-07", "family": "delete", "repo": "fastmcp", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "v2-move-01", "family": "move", "repo": "cattrs", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "bd-move-01-na", "family": "move", "repo": "cattrs", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-move-04", "family": "move", "repo": "instructor", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "p3-hidden-08", "family": "rename", "repo": "instructor", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-rename-14", "family": "rename", "repo": "packaging", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-signature-14", "family": "signature", "repo": "pydantic-ai", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-move-06", "family": "move", "repo": "litestar", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "bd-move-07-na", "family": "move", "repo": "sqlglot", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "bd-move-02-na", "family": "move", "repo": "cattrs", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "bd-move-04-na", "family": "move", "repo": "pendulum", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "bd-move-06-na", "family": "move", "repo": "rich", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "p3-hidden-12-na", "family": "rename", "repo": "aiohttp", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-rename-25", "family": "rename", "repo": "werkzeug", "arms": ["PRISM_GW_U", "BASE_IDE"]},
    ],
    "3": [
        {"seed": 912, "task": "v2-move-14", "family": "move", "repo": "scrapy", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "p3-hidden-14", "family": "rename", "repo": "pydantic-ai", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "v2-signature-16", "family": "signature", "repo": "werkzeug", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "v2-move-06", "family": "move", "repo": "litestar", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "v2-delete-12", "family": "delete", "repo": "marshmallow", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "v2-move-15", "family": "move", "repo": "scrapy", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "bd-move-08-na", "family": "move", "repo": "sqlglot", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "v2-signature-07", "family": "signature", "repo": "fastmcp", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "v2-signature-11", "family": "signature", "repo": "instructor", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "v2-move-16", "family": "move", "repo": "sqlglot", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "v2-move-03", "family": "move", "repo": "cattrs", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-rename-01", "family": "rename", "repo": "cattrs", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "bd-delete-04", "family": "delete", "repo": "marshmallow", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "p3-hidden-05-na", "family": "rename", "repo": "fastmcp", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-delete-11", "family": "delete", "repo": "litestar", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "bd-signature-03", "family": "signature", "repo": "arrow", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "bd-delete-10", "family": "delete", "repo": "marshmallow", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-delete-21", "family": "delete", "repo": "sqlglot", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-signature-15", "family": "signature", "repo": "pydantic-ai", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-delete-16", "family": "delete", "repo": "pydantic", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-rename-09", "family": "rename", "repo": "instructor", "arms": ["PRISM_GW_U", "BASE_IDE"]},
    ],
    "4": [
        {"seed": 912, "task": "v2-move-12", "family": "move", "repo": "pydantic-ai", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "v2-delete-20", "family": "delete", "repo": "sqlglot", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "bd-delete-01", "family": "delete", "repo": "pydantic", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "v2-rename-20", "family": "rename", "repo": "rich", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "bd-delete-10", "family": "delete", "repo": "marshmallow", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "v2-delete-18", "family": "delete", "repo": "pydantic-ai", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "v2-rename-07", "family": "rename", "repo": "instructor", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "v2-signature-15", "family": "signature", "repo": "pydantic-ai", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-rename-13", "family": "rename", "repo": "marshmallow", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "bd-move-03-na", "family": "move", "repo": "pendulum", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "bd-delete-05", "family": "delete", "repo": "packaging", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "p3-hidden-14", "family": "rename", "repo": "pydantic-ai", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-signature-16", "family": "signature", "repo": "werkzeug", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-move-07", "family": "move", "repo": "litestar", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-signature-10", "family": "signature", "repo": "instructor", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-delete-12", "family": "delete", "repo": "marshmallow", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-move-15", "family": "move", "repo": "scrapy", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-delete-22", "family": "delete", "repo": "sqlglot", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-signature-11", "family": "signature", "repo": "instructor", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-move-16", "family": "move", "repo": "sqlglot", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-move-03", "family": "move", "repo": "cattrs", "arms": ["BASE_IDE", "PRISM_GW_U"]},
    ],
    "5": [
        {"seed": 912, "task": "bd-signature-03", "family": "signature", "repo": "arrow", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "v2-signature-06", "family": "signature", "repo": "fastmcp", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 912, "task": "bd-move-06-na", "family": "move", "repo": "rich", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "v2-rename-08", "family": "rename", "repo": "instructor", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 912, "task": "v2-rename-09", "family": "rename", "repo": "instructor", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "bd-delete-03", "family": "delete", "repo": "fastmcp", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-rename-10", "family": "rename", "repo": "litestar", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-move-12", "family": "move", "repo": "pydantic-ai", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-rename-16", "family": "rename", "repo": "pendulum", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-delete-20", "family": "delete", "repo": "sqlglot", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "bd-delete-01", "family": "delete", "repo": "pydantic", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-rename-20", "family": "rename", "repo": "rich", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "p3-hidden-10-na", "family": "rename", "repo": "werkzeug", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "v2-delete-18", "family": "delete", "repo": "pydantic-ai", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "p3-hidden-11-na", "family": "rename", "repo": "aiohttp", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-signature-04", "family": "signature", "repo": "cattrs", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-rename-07", "family": "rename", "repo": "instructor", "arms": ["PRISM_GW_U", "BASE_IDE"]},
        {"seed": 913, "task": "p3-hidden-07-na", "family": "rename", "repo": "scrapy", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-signature-02", "family": "signature", "repo": "arrow", "arms": ["BASE_IDE", "PRISM_GW_U"]},
        {"seed": 913, "task": "v2-move-01", "family": "move", "repo": "cattrs", "arms": ["PRISM_GW_U", "BASE_IDE"]},
    ],
}
SHARD_KEYS = ("seed", "task", "family", "repo", "arms")


def plan_sha(shards):
    return hashlib.sha256(json.dumps(shards, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def plan_problems(shards, schedule, base_done, num_shards=NUM_SHARDS):
    """Everything that must hold before a shard runs: the plan is exactly the schedule's pairs with no run finished at
    the base commit, every pair in one shard only, each pair as the schedule has it (both arms, its arm order)."""
    rid = lambda p, a: f"{p['task']}__{a}__{p['seed']}"                                    # noqa: E731
    out = []
    if sorted(shards) != [str(k) for k in range(num_shards)]:
        out.append(f"shards {sorted(shards)}, expected 0..{num_shards - 1}")
    sched = {(p["task"], p["seed"]): p for p in schedule}
    remaining = {k for k, p in sched.items() if not any(rid(p, a) in base_done for a in p["arms"])}
    half = [k for k, p in sched.items() if 0 < sum(rid(p, a) in base_done for a in p["arms"]) < len(p["arms"])]
    if half:
        out.append(f"half-finished pairs at the base commit: {half}")
    seen = {}
    for k, pairs in shards.items():
        for x in pairs:
            key = (x["task"], x["seed"])
            if key in seen:
                out.append(f"{key} in shards {seen[key]} and {k}")
            seen[key] = k
            p = sched.get(key)
            if p is None:
                out.append(f"{key} is not in the schedule")
            elif any(x[f] != p[f] for f in SHARD_KEYS):
                out.append(f"{key} differs from the schedule (arms / family / repo)")
    if set(seen) != remaining:
        out.append(f"plan vs remaining: {len(set(seen) - remaining)} extra, {len(remaining - set(seen))} missing")
    if len(base_done) + 2 * len(seen) != 2 * len(schedule):
        out.append(f"{len(base_done)} finished + {2 * len(seen)} planned != {2 * len(schedule)} runs")
    return out


if os.environ.get("NOANCHOR_CELL_DEFS_ONLY"):         # local tests read the definitions above
    raise SystemExit(0)
if SHARD_ID not in range(NUM_SHARDS):
    print(f"[ABORT] set SHARD_ID to one of 0..{NUM_SHARDS - 1} (got {SHARD_ID!r})", file=sys.stderr, flush=True)
    raise SystemExit(1)
if plan_sha(SHARD_PLAN) != SHARD_PLAN_SHA:
    print("[ABORT] the shard plan in this cell was edited (sha mismatch)", file=sys.stderr, flush=True)
    raise SystemExit(1)
RESULTS_PATH = f"{BASE_RESULTS}_shard{SHARD_ID}"
SHARD_META = {"shard_id": SHARD_ID, "num_shards": NUM_SHARDS, "shard_plan_sha256": SHARD_PLAN_SHA,
              "base_commit": BASE_COMMIT, "kaggle_kernel_run_type": os.environ.get("KAGGLE_KERNEL_RUN_TYPE"),
              "kaggle_url_base": os.environ.get("KAGGLE_URL_BASE"), "host": os.uname().nodename}
print("=" * 64)
print(f"NO-ANCHOR V2 SWEEP, SHARD {SHARD_ID}/{NUM_SHARDS}: {len(SHARD_PLAN[str(SHARD_ID)])} pairs -> {RESULTS_PATH}")
print(f"config sha {CONFIG_SHA[:12]} (the original cell's), plan sha {SHARD_PLAN_SHA[:12]}")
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


def unpinned(cfg):
    return [k for k, v in cfg.items() if "SET_AT_PIN" in json.dumps(v)]


if unpinned(CONFIG):
    abort(f"this cell is not pinned yet ({unpinned(CONFIG)}); it is for review only")

OLLAMA_LOG = None                     # set when the server starts; copied into the results at every push
SESSION = None


def push_results(message, max_attempts=10):
    if OLLAMA_LOG and os.path.exists(OLLAMA_LOG) and SESSION is not None:
        os.makedirs(os.path.join(OUT, "ollama"), exist_ok=True)       # one log per session, never overwritten
        shutil.copy(OLLAMA_LOG, os.path.join(OUT, "ollama", f"server_session{SESSION}.log"))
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
        time.sleep(min(2 ** (attempt + 1), 60) + 5 * SHARD_ID)   # shards push their own folders: no conflicts
    print(f"[push] FAILED - results are still in {OUT}", flush=True)
    return False


def stop(msg):
    with open(os.path.join(OUT, "STOPPED.json"), "w") as fh:
        json.dump({"stopped": msg, "session": SESSION, **SHARD_META,
                   "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, fh, indent=1)
    push_results(f"noanchor sweep v2 shard {SHARD_ID}: STOPPED: {msg[:120]} @ {CODE_COMMIT[:8]}")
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
if not github_token:
    abort("the GITHUB_TOKEN secret is empty: Add-ons -> Secrets -> GITHUB_TOKEN (attached to this notebook)")
_r = run(["curl", "-s", "-m", "20", "-w", "\n%{http_code}", "-H", f"Authorization: token {github_token}",
          "https://api.github.com/user"], check=False, capture=True)
_body, _, _code = (_r.stdout or "").rpartition("\n")
try:
    who = json.loads(_body or "{}")
except ValueError:
    who = {}
if who.get("login") != EXPECTED_GITHUB_USER:          # say why, never the token itself
    if _r.returncode != 0 or _code in ("", "000"):
        why = (f"no answer from api.github.com (curl exit {_r.returncode}): turn Internet ON in the notebook's "
               "settings (the account must be phone-verified)")
    elif _code == "401":
        why = (f"GitHub refused the token (401 {who.get('message')!r}): it is expired, revoked or mistyped; make a new "
               f"one for {EXPECTED_GITHUB_USER} with access to the SCE repository and save it as GITHUB_TOKEN")
    elif who.get("login"):
        why = f"the token belongs to {who['login']!r}, not {EXPECTED_GITHUB_USER!r}"
    else:
        why = f"GitHub answered HTTP {_code}: {str(who.get('message'))[:200]!r}"
    abort(f"GITHUB_TOKEN check failed: {why} (token length {len(github_token)}, starts {github_token[:4]!r})")
print(f"[ok] GitHub token of {who['login']}", flush=True)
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
for path, want in ((FROZEN_V1, FROZEN_V1_SHA), (FROZEN_V2, FROZEN_V2_SHA), (TASKS_V2, TASKS_V2_SHA)):
    if sha256(os.path.join(SCE_DIR, path)) != want:
        abort(f"{path} differs from the pinned file")
if not os.path.isdir(PUSH_WT):
    run(["git", "worktree", "add", "-f", "--detach", PUSH_WT, f"origin/{BRANCH}"], cwd=SCE_DIR, check=True)
OUT = os.path.join(SCE_DIR, RESULTS_PATH)
os.makedirs(OUT, exist_ok=True)
if run(["git", "cat-file", "-e", f"origin/{BRANCH}:{RESULTS_PATH}"], cwd=SCE_DIR, check=False).returncode == 0:
    run(f"git archive origin/{BRANCH} {RESULTS_PATH} | tar -x -C {SCE_DIR}", cwd=SCE_DIR, check=True)
    print(f"[resume] restored {len(os.listdir(OUT))} files", flush=True)
for f in glob.glob(os.path.join(OUT, "STOPPED.json")):
    os.remove(f)
if os.path.exists(os.path.join(OUT, "HALT.json")):     # sticky: a check-3 halt waits for a person (§16.22)
    abort(f"a halt is recorded in {RESULTS_PATH}/HALT.json: {open(os.path.join(OUT, 'HALT.json')).read()[:600]} "
          f"-- review it, and remove HALT.json from the branch to continue")

# ---------- The base commit and the shard plan (CPU, no packages) ----------
run(["git", "fetch", "-q", "origin", BASE_COMMIT], cwd=SCE_DIR, check=False, env=GIT_ENV)
if run(["git", "cat-file", "-e", BASE_COMMIT + "^{commit}"], cwd=SCE_DIR, check=False).returncode:
    abort(f"the base commit {BASE_COMMIT[:8]} is not in the repository")
_ls = run(["git", "ls-tree", "--name-only", f"{BASE_COMMIT}:{BASE_RESULTS}"], cwd=SCE_DIR, capture=True).stdout.split()
BASE_DONE = {n[: -len(".score.json")] for n in _ls if n.endswith(".score.json")}
sys.path[:0] = [SCE_DIR, os.path.join(SCE_DIR, "src")]
from harness.experiments.r4.noanchor import sweep as SW  # noqa: E402

_tasks = SW.sweep_tasks(SW.v1_tasks(), SW.v2_tasks(os.path.join(SCE_DIR, FROZEN_V2), os.path.join(SCE_DIR, TASKS_V2)))
_probs = plan_problems(SHARD_PLAN, SW.schedule(_tasks, SEEDS, ARMS), BASE_DONE)
if _probs:
    abort(f"the shard plan does not match the base commit: {_probs[:8]}")
MY_PAIRS = [dict(x) for x in SHARD_PLAN[str(SHARD_ID)]]
_here = [SW.run_id(p["task"], a, p["seed"]) for p in MY_PAIRS for a in p["arms"]]
print(f"[plan] ok: {sum(len(v) for v in SHARD_PLAN.values())} pairs in {NUM_SHARDS} disjoint shards = exactly the pairs "
      f"{BASE_COMMIT[:8]} had not run ({len(BASE_DONE)} runs finished there); this shard: {len(MY_PAIRS)} pairs, "
      f"{len(_here)} runs, {sum(r in SW.done_runs(OUT) for r in _here)} already done here", flush=True)
for i, p in enumerate(MY_PAIRS, 1):
    print(f"  {i:2d}. seed {p['seed']} {p['task']} ({p['family']}, {p['repo']}): {' -> '.join(p['arms'])}", flush=True)
if DRY_RUN:
    print(f"\n=== DRY RUN: shard {SHARD_ID} checked; nothing installed, run or pushed. Set DRY_RUN = False to run. ===",
          flush=True)
    raise SystemExit(0)
os.makedirs(f"{BIG}/base", exist_ok=True)
for sub in ("expected", "isolation.json"):            # the base's filters and isolation report, never recomputed
    if not os.path.exists(os.path.join(OUT, sub)):
        run(f"git archive {BASE_COMMIT} {BASE_RESULTS}/{sub} | tar -x -C {BIG}/base", cwd=SCE_DIR, check=True)
        src_p = os.path.join(BIG, "base", BASE_RESULTS, sub)
        if os.path.isdir(src_p):
            shutil.copytree(src_p, os.path.join(OUT, sub))
        else:
            shutil.copy(src_p, os.path.join(OUT, sub))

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
from harness.experiments.r4.noanchor import sweep as SW  # noqa: E402

SESSION = SW.start_session(OUT, {"code": CODE_COMMIT, "config_sha256": CONFIG_SHA, **SHARD_META})
DEADLINE_KILL = CELL_START + SW.KILL_H * 3600
print(f"[session {SESSION}] {len(SW.done_runs(OUT))} runs already done", flush=True)

if (pyruntime.PYTHON, pyruntime.UV) != (PYTHON_PINNED, UV_PINNED):
    abort(f"pyruntime pins Python {pyruntime.PYTHON} / uv {pyruntime.UV}, the cell {PYTHON_PINNED} / {UV_PINNED}")
try:
    PY_RUNTIME = pyruntime.prepare(PY_DIR, child_env)
except RuntimeError as exc:
    PY_RUNTIME = {"ok": False, "problems": [str(exc)]}
with open(os.path.join(OUT, "python_runtime.jsonl"), "a") as fh:
    fh.write(json.dumps(dict(PY_RUNTIME, session=SESSION, shard_id=SHARD_ID,
                             checked_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))) + "\n")
if not PY_RUNTIME.get("ok"):
    stop(f"the Python runtime check failed: {PY_RUNTIME.get('problems')}")
child_env = pyruntime.child_env(PY_DIR, child_env)
os.makedirs(CACHE, exist_ok=True)


# ---------- Rust (pinned minimal toolchain; pendulum's maturin build) ----------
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
    info = {"toolchain": RUST_TOOLCHAIN, **v, "install_seconds": round(time.time() - t0, 1)}
    if not v["rustc"].startswith(f"rustc {RUST_TOOLCHAIN} "):
        abort(f"Rust is not the pinned toolchain: {v}")
    return cargo_bin, info


CARGO_BIN, RUST_INFO = install_rust()
child_env["PATH"] = CARGO_BIN + os.pathsep + child_env["PATH"]
print(f"[ok] Rust {RUST_INFO}", flush=True)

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

# ---------- The tasks and the schedule ----------
try:
    TASK_LIST = SW.sweep_tasks(SW.v1_tasks(), SW.v2_tasks(os.path.join(SCE_DIR, FROZEN_V2),
                                                          os.path.join(SCE_DIR, TASKS_V2)))
except SW.SweepError as exc:
    stop(f"the task set: {exc}")
TASKS = {t["id"]: t for t in TASK_LIST}
SCHEDULE = SW.schedule(TASK_LIST, SEEDS, ARMS)
_by = {(p["task"], p["seed"]): p for p in SCHEDULE}
PAIRS = [_by[(x["task"], x["seed"])] for x in MY_PAIRS]      # this shard's pairs, the schedule's own entries
TASK_DIR = os.path.join(BIG, "tasks")                      # each task's record, for `phase_b TASK.json`
os.makedirs(TASK_DIR, exist_ok=True)
for t in TASK_LIST:
    json.dump(t, open(os.path.join(TASK_DIR, t["id"] + ".json"), "w"))
json.dump({"pairs": PAIRS, "config_sha256": CONFIG_SHA, **SHARD_META}, open(os.path.join(OUT, "shard_pairs.json"), "w"),
          indent=1)
N_RUNS = len(PAIRS) * len(ARMS)
print(f"[tasks] {len(TASKS)} tasks, {len(PAIRS)} pairs, {N_RUNS} runs; {len(SW.done_runs(OUT))} done", flush=True)

# ---------- The two dense indexes (CPU; every start state resolved before the model loads) ----------
IDX_V1, IDX_V2 = None, None


def dataset_of(path):
    """`<owner>/<slug>` (or `<slug>`) of a folder under /kaggle/input, whichever layout Kaggle mounted."""
    parts = os.path.relpath(path, "/kaggle/input").split(os.sep)
    if parts[0] == "datasets" and len(parts) >= 3:
        return f"{parts[1]}/{parts[2]}"
    if parts[0] == "d" and len(parts) >= 3:
        return f"{parts[1]}/{parts[2]}"
    return parts[0]


INPUTS = sorted({dataset_of(p) for p in glob.glob("/kaggle/input/*/*/*") + glob.glob("/kaggle/input/*")
                 if os.path.isdir(p)} - {"datasets", "d"})
FOUND = SW.index_dirs()
print(f"[inputs] /kaggle/input holds: {INPUTS}", flush=True)
print(f"[inputs] dense-index folders found (manifest.json beside <repo>/vectors.f16.npy): {FOUND}", flush=True)
try:
    IDX_V1, IDX_V2 = SW.identify_indexes(FOUND, V1_PLAN_SHA, V2_PLAN_SHA)
except SW.SweepError as exc:
    stop(f"{exc} -- attach both noanchor-index-jina-v2 and noanchor-index-jina-v2-refactor (inputs seen: {INPUTS})")
print(f"[inputs] v1 index: {dataset_of(IDX_V1)} at {IDX_V1}\n[inputs] v2 index: {dataset_of(IDX_V2)} at {IDX_V2}",
      flush=True)
with open(os.path.join(OUT, "environment.jsonl"), "a") as fh:
    fh.write(json.dumps({"session": SESSION, "shard_id": SHARD_ID, "kaggle_inputs": INPUTS, "index_dirs_found": FOUND,
                         "index_v1": [dataset_of(IDX_V1), IDX_V1], "index_v2": [dataset_of(IDX_V2), IDX_V2],
                         "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
mans = {}
for d, (n_st, n_vec) in ((IDX_V1, V1_INDEX), (IDX_V2, V2_INDEX)):
    man = mans[d] = json.load(open(os.path.join(d, "manifest.json")))
    got_st = len(glob.glob(os.path.join(d, "*", "chunks_*.jsonl")))
    got_vec = sum(sum(1 for _ in open(p)) for p in glob.glob(os.path.join(d, "*", "texts.jsonl")))
    if not man.get("complete") or man["model"]["revision"] != MODEL_REV or (got_st, got_vec) != (n_st, n_vec):
        stop(f"unexpected index {d}: {got_st} states, {got_vec} vectors, revision {man['model']['revision']}")
if SW.encoder_mismatch(mans[IDX_V1], mans[IDX_V2]):          # the files the runs use; not v1's unused quantized one
    stop(f"the two indexes were built with different encoder files: {SW.encoder_mismatch(mans[IDX_V1], mans[IDX_V2])}")
try:
    INDEX_FOR = SW.resolve_indexes(TASK_LIST, [IDX_V1, IDX_V2])
except SW.SweepError as exc:
    stop(str(exc))
json.dump({t: os.path.basename(d) for t, d in INDEX_FOR.items()}, open(os.path.join(OUT, "index_for.json"), "w"),
          indent=1)
from huggingface_hub import hf_hub_download  # noqa: E402

for fname in ("onnx/model.onnx", "tokenizer.json"):
    pth = hf_hub_download(ENCODER_REPO, fname, revision=MODEL_REV, cache_dir=f"{BIG}/hf")
    if sha256(pth) != mans[IDX_V1]["model"]["sha256"][fname]:
        stop(f"{fname} differs from the file the index was built with")
    os.makedirs(os.path.dirname(os.path.join(ENC_DIR, fname)), exist_ok=True)
    shutil.copy(pth, os.path.join(ENC_DIR, fname))
print(f"[index] all {len(TASKS)} start states resolved: "
      f"{sum(d == IDX_V1 for d in INDEX_FOR.values())} in v1's, {sum(d == IDX_V2 for d in INDEX_FOR.values())} in v2's",
      flush=True)


# ---------- The clones ----------
def free_gb():
    return shutil.disk_usage(BIG).free / 2 ** 30


def clear_caches(why):
    for d in (f"{CACHE}/py/uv-cache", os.path.expanduser("~/.cache/uv")):
        shutil.rmtree(d, ignore_errors=True)
    print(f"[disk] {why}: cleared the download caches, {free_gb():.1f} GB free", flush=True)


os.makedirs(CLONES, exist_ok=True)
for name in sorted({t["repo"] for t in TASK_LIST}):
    path = os.path.join(CLONES, name)
    if not os.path.isdir(f"{path}/.git"):
        run(["git", "clone", "-q", REPO_URLS[name], path], check=True, env=GIT_ENV)
    need = {c for t in TASK_LIST if t["repo"] == name for c in (t["parent"], t["commit"])}
    if any(run(["git", "-C", path, "cat-file", "-e", c + "^{commit}"], check=False).returncode for c in need):
        run(["git", "-C", path, "fetch", "-q", "origin"], check=True, env=GIT_ENV)
    missing = [c for c in need if run(["git", "-C", path, "cat-file", "-e", c + "^{commit}"], check=False).returncode]
    if missing:
        stop(f"{name}: commits not found after fetching: {missing}")

# ---------- Workspace isolation of the 72 start states (CPU) ----------
iso_path = os.path.join(OUT, "isolation.json")
if not os.path.exists(iso_path) or not json.load(open(iso_path)).get("pass"):
    from harness.experiments.r4.noanchor import isolation as ISO  # noqa: E402
    rep = ISO.run(TASK_LIST, CLONES, iso_path)
    if not rep["pass"]:
        stop(f"the isolation audit failed: {[r['id'] for r in rep['failures']]}")
print(f"[ok] isolation: the hidden tests are unreachable in all {len(TASKS)} start states", flush=True)

# ---------- The expected-test filter: once per task, before either arm (CPU) ----------
from harness.experiments.r4.noanchor import pyruntime311  # noqa: E402

EXP_DIR = os.path.join(OUT, "expected")                 # copied from the base commit above
MISSING = SW.collect_expected(TASK_LIST, EXP_DIR, [])
if MISSING:                                    # a shard never computes a filter: every seed reads the base's files
    stop(f"expected-test filters missing from the base commit's copy: {MISSING}")
for tid in MISSING:
    tj = os.path.join(TASK_DIR, tid + ".json")
    r = subprocess.run([sys.executable, "-B", "-m", "harness.experiments.r4.noanchor.env_check", tj, "--clone",
                        os.path.join(CLONES, TASKS[tid]["repo"]), "--cache", f"{CACHE}/py", "--out",
                        os.path.join(EXP_DIR, "rows.jsonl"), "--expected-dir", EXP_DIR], cwd=SCE_DIR,
                       env=pyruntime311.env_for(tid, child_env, None), capture_output=True, text=True, timeout=2400)
    print(r.stdout.strip()[-300:], flush=True)
    if not os.path.exists(os.path.join(EXP_DIR, tid + ".json")):
        stop(f"{tid}: the expected-test filter could not be computed: {(r.stdout + r.stderr)[-800:]}")
if SW.collect_expected(TASK_LIST, EXP_DIR, []):
    stop("a task has no expected-test filter")
print(f"[expected] {len(TASKS)} filters ({len(MISSING)} computed this session)", flush=True)
if MISSING:                                    # pushed now, so later sessions restore them instead of recomputing
    push_results(f"noanchor sweep v2: {len(MISSING)} expected-test filters (session {SESSION}) @ {CODE_COMMIT[:8]}")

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
OLLAMA_LOG = f"{WORK}/ollama_{PORT}.log"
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
environment = {"session": SESSION, "config_sha256": CONFIG_SHA, "config": CONFIG, "ollama_server": server_version,
               "model_layers": layers, "rust": RUST_INFO, "gpus": gpu_lines, "cpu_count": os.cpu_count(),
               "ram_gb": round(psutil.virtual_memory().total / 2 ** 30, 1), "index_dirs": [IDX_V1, IDX_V2],
               "problems": problems, "ok": not problems, "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                                                                   time.gmtime())}
with open(os.path.join(OUT, "environment.jsonl"), "a") as fh:
    fh.write(json.dumps(environment) + "\n")
if problems:
    stop("the environment differs from the pinned one: " + "; ".join(problems))
warm = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/chat", data=json.dumps(
    {"model": MODEL, "messages": [{"role": "user", "content": 'Reply with {"ok": true}'}], "format": "json",
     "stream": False, "options": {"num_predict": 10, "num_ctx": NUM_CTX}}).encode(),
    headers={"Content-Type": "application/json"})
urllib.request.urlopen(warm, timeout=900).read()


def record_ps(when):
    ps = run(["ollama", "ps"], check=False, capture=True, env=first)
    with open(os.path.join(OUT, "environment.jsonl"), "a") as fh:      # the loaded model's size, GPU split, context
        fh.write(json.dumps({"session": SESSION, "when": when, "ollama_ps": (ps.stdout or "").strip(),
                             "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")
    return ps.stdout or ""


print(f"[ok] Ollama {server_version}, model layers pinned, GPUs {gpu_lines}\n{record_ps('after load')}", flush=True)

pf = subprocess.run([sys.executable, "-B", "-m", "harness.experiments.r4.noanchor.preflight", "--base-url",
                     f"http://127.0.0.1:{PORT}", "--model", MODEL, "--out", os.path.join(OUT, "preflight.json"),
                     "--versions", *ARMS, "--guards", "--v2"], cwd=SCE_DIR, env=child_env, capture_output=True, text=True)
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


def kill_tree(proc):
    try:
        p = psutil.Process(proc.pid)
        for c in p.children(recursive=True):
            c.kill()
        p.kill()
    except psutil.Error:
        pass


def one_run(tid, arm, seed):
    rid = SW.run_id(tid, arm, seed)
    cmd = [sys.executable, "-B", "-m", "harness.experiments.r4.noanchor.phase_b",
           os.path.join(TASK_DIR, tid + ".json"), arm, str(seed),
           "--clone", os.path.join(CLONES, TASKS[tid]["repo"]), "--out", OUT, "--cache", f"{CACHE}/py",
           "--index-dir", INDEX_FOR[tid], "--model-dir", ENC_DIR, "--base-url", f"http://127.0.0.1:{PORT}",
           "--model", MODEL, "--turn-cap", str(TURN_CAP), *RUN_FLAGS, "--expected-dir", EXP_DIR]
    print(f"$ {' '.join(cmd)}", flush=True)
    t0 = time.time()
    peak = {"rss": 0.0, "sys": 0.0, "vram": 0}
    killed = False
    o_path, e_path = os.path.join(BIG, "run_stdout.txt"), os.path.join(BIG, "run_stderr.txt")
    with open(o_path, "w") as o_fh, open(e_path, "w") as e_fh:
        proc = subprocess.Popen(cmd, cwd=SCE_DIR, env=pyruntime311.env_for(tid, child_env, None), stdout=o_fh,
                                stderr=e_fh)
        while proc.poll() is None:
            time.sleep(SAMPLE_S)
            peak["rss"] = max(peak["rss"], tree_rss_mb(proc.pid) or 0)
            peak["sys"] = max(peak["sys"], psutil.virtual_memory().used / 2 ** 20)
            peak["vram"] = max(peak["vram"], gpu_used_mb() or 0)
            if time.time() > DEADLINE_KILL:                     # the soft stop's last resort
                kill_tree(proc)
                proc.wait()
                killed = True
    out, err = open(o_path, errors="replace").read(), open(e_path, errors="replace").read()
    with open(os.path.join(OUT, "runs.log"), "a") as log:
        log.write(f"$ {' '.join(cmd)}\n{out[-5000:]}\n{err[-5000:]}\n")
    rec = {"run": rid, "rc": proc.returncode, "killed": killed, "session": SESSION, "shard_id": SHARD_ID,
           "seconds": round(time.time() - t0, 1),
           "peak_rss_mb": round(peak["rss"]), "peak_system_ram_mb": round(peak["sys"]), "peak_vram_mb": peak["vram"],
           "stdout": out.strip()[-400:], "stderr_tail": err[-1500:] if proc.returncode else "",
           "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with open(os.path.join(OUT, "pilot_runs.jsonl"), "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(json.dumps({k: rec[k] for k in ("run", "rc", "killed", "seconds", "peak_rss_mb", "peak_vram_mb")}),
          flush=True)
    return rec


SESSION_RUNS = []
stopped_why = None
model_errors_in_a_row = 0
TRUNC_AT_START = SW.truncations(OLLAMA_LOG)


def halt(msg):
    """Check 3 failed for real: record a sticky HALT.json, push, and stop loudly (no retry, never "given up")."""
    with open(os.path.join(OUT, "HALT.json"), "w") as fh:
        json.dump({"halt": msg, "session": SESSION, **SHARD_META,
                   "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}, fh, indent=1)
    stop(msg)


def after_run(rec):
    """A finished run that must not count as done: check 3's guard (halt), another model error (quarantined; two in a
    row stop the session), or a `truncating input prompt` in Ollama's log (halt)."""
    global model_errors_in_a_row
    kind, end = SW.run_failure(OUT, rec["run"])
    if kind == "guard":
        dest = SW.quarantine(OUT, rec["run"], "check3_guard")
        halt(f"check 3: {rec['run']} ended with the truncation guard ({end[:300]}); its files are in {dest}")
    if SW.truncations(OLLAMA_LOG) > TRUNC_AT_START:
        halt(f"check 3: Ollama logged `truncating input prompt` during {rec['run']}")
    if kind == "model":
        dest = SW.quarantine(OUT, rec["run"], "model_error")
        model_errors_in_a_row += 1
        print(f"[model error] {rec['run']}: {end[:300]} (quarantined in {dest}; runs again)", flush=True)
        if model_errors_in_a_row >= 2:
            stop(f"two model errors in a row (Ollama failing?): last {rec['run']}: {end[:300]}")
    elif rec["rc"] == 0:
        model_errors_in_a_row = 0
todo = SW.runs_to_do(PAIRS, OUT)
pairs_todo = []
for p, a in todo:
    if not pairs_todo or pairs_todo[-1][0] is not p:
        pairs_todo.append((p, []))
    pairs_todo[-1][1].append(a)
for i, (p, arms) in enumerate(pairs_todo, 1):
    elapsed = time.time() - CELL_START
    est = SW.run_estimate(OUT)
    if not SW.may_start(elapsed, len(arms), est):
        stopped_why = f"soft stop at {elapsed / 3600:.2f} h (slowest run so far {est / 60:.0f} min)"
        break
    if free_gb() < DISK_CLEAN_GB:
        clear_caches(f"before pair {i}")
    if free_gb() < DISK_STOP_GB:
        stopped_why = f"{free_gb():.1f} GB free"
        break
    print(f"\n[pair {i}/{len(pairs_todo)}] seed {p['seed']} {p['task']} ({p['family']}): {' -> '.join(arms)}",
          flush=True)
    for arm in arms:
        rec = one_run(p["task"], arm, p["seed"])
        SESSION_RUNS.append(rec["run"])
        if rec["killed"]:
            stopped_why = "a run was still going at the kill deadline"
            break
        after_run(rec)
        att = SW.attempts(OUT).get(rec["run"], [])
        if rec["rc"] != 0 and SW.failed(att) < SW.MAX_ATTEMPTS and time.time() < DEADLINE_KILL:
            print(f"[retry] {rec['run']} exited with an error: one re-run", flush=True)
            after_run(one_run(p["task"], arm, p["seed"]))
        push_results(f"noanchor sweep v2 shard {SHARD_ID}: {len(SW.done_runs(OUT))}/{N_RUNS} runs (session {SESSION}) @ "
                     f"{CODE_COMMIT[:8]}")                 # after every run: a finished arm is never lost
    par = SW.filter_parity(OUT, EXP_DIR, p["task"], p["seed"], ARMS)
    with open(os.path.join(OUT, "filter_parity.jsonl"), "a") as fh:
        fh.write(json.dumps(dict(par, session=SESSION, shard_id=SHARD_ID)) + "\n")
    if not par["ok"]:
        print(f"[parity] {p['task']} seed {p['seed']}: {par['problems']}", flush=True)
    push_results(f"noanchor sweep v2 shard {SHARD_ID}: {len(SW.done_runs(OUT))}/{N_RUNS} runs (session {SESSION}) @ "
                 f"{CODE_COMMIT[:8]}")
    if stopped_why:
        break
record_ps("end of session")


# ---------- The audit and the diagnostics (CPU) ----------
from harness.experiments.r4.noanchor import smoke_audit as SA  # noqa: E402

if OLLAMA_LOG and os.path.exists(OLLAMA_LOG):                  # this session's log, then every session's joined
    os.makedirs(os.path.join(OUT, "ollama"), exist_ok=True)
    shutil.copy(OLLAMA_LOG, os.path.join(OUT, "ollama", f"server_session{SESSION}.log"))
print(f"[audit] Ollama logs of {SW.merge_ollama_logs(OUT, SA.OLLAMA_LOG)} session(s) joined", flush=True)
audits = {}
for seed in SEEDS:
    if any(r.endswith(f"__{seed}") for r in SW.done_runs(OUT)):
        rep = SA.audit(OUT, TASK_LIST, seed, v2=True, report_dir=os.path.join(OUT, "audit", f"seed_{seed}"))
        audits[seed] = {k: {"pass": rep["checks"][k]["pass"]} for k in ("3_context", "4_leaks", "5_gateway")}
        audits[seed]["5_gateway"]["runs_failing"] = [x["run"] for x in rep["checks"]["5_gateway"]["runs_failing"]]
        audits[seed]["4_leaks"]["runs_failing"] = [x["run"] for x in rep["checks"]["4_leaks"]["runs_failing"]]
parity = [json.loads(x) for x in open(os.path.join(OUT, "filter_parity.jsonl"))] \
    if os.path.exists(os.path.join(OUT, "filter_parity.jsonl")) else []
done_now = sorted(SW.done_runs(OUT))
status = {"session": SESSION, **SHARD_META, "code": CODE_COMMIT, "config_sha256": CONFIG_SHA, "runs_done": len(done_now),
          "runs_total": N_RUNS, "stopped": stopped_why, "given_up": SW.given_up(PAIRS, OUT),
          "cell_seconds": round(time.time() - CELL_START, 1), "checks_by_seed": audits,
          "session_summary": SW.summarize([x for x in (SW.run_record(OUT, r) for r in SESSION_RUNS) if x],
                                          [p for p in parity if p.get("session") == SESSION]),
          "cumulative": SW.summarize([x for x in (SW.run_record(OUT, r) for r in done_now) if x], parity)}
with open(os.path.join(OUT, "sweep_status.jsonl"), "a") as fh:
    fh.write(json.dumps(status, default=str) + "\n")
open(os.path.join(OUT, "SHARD_STATUS.md"), "w").write(f"# Shard {SHARD_ID} of {NUM_SHARDS} (plan {SHARD_PLAN_SHA[:12]}, "
                                                    f"base {BASE_COMMIT[:8]})\n\n" + SW.status_markdown(status))
push_results(f"noanchor sweep v2 shard {SHARD_ID}: session {SESSION} end, {len(done_now)}/{N_RUNS} runs @ "
             f"{CODE_COMMIT[:8]}")
print(open(os.path.join(OUT, "SHARD_STATUS.md")).read()[:8000], flush=True)
if len(done_now) + len(status["given_up"]) < N_RUNS:
    print(f"\n=== shard {SHARD_ID}: {len(done_now)}/{N_RUNS} runs: run the cell again with the same SHARD_ID to continue "
          f"(finished runs are kept) ===", flush=True)
else:
    print(f"\n=== SHARD {SHARD_ID} DONE: {len(done_now)}/{N_RUNS} runs ({len(status['given_up'])} given up). When all "
          f"6 are done: python3 scripts/merge_sweep_shards.py ===", flush=True)
