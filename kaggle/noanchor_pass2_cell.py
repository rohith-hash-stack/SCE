# ============================================================
# NO-ANCHOR TRACK: BLIND PROMPTS, PASS 2 (docs/r4/phase4/NO_ANCHOR_DESIGN.md §10). Prompts only: no dense index.
#
# Clones the branch fresh with GITHUB_TOKEN, checks out CODE_COMMIT, and loads, from that commit, the pre-exported
# writer inputs and Pass 1's generated.jsonl (both sha-pinned). The same writer as Pass 1 (gemma3:27b, the same layers,
# options and seed) rewrites:
#   - the 53 tasks Pass 1 rejected, and
#   - OVERRIDE_IDS: accepted Pass 1 prompts you flag in review (empty by default).
# The 104 other accepted Pass 1 prompts are not touched (only labelled `prompt_pass: 1` in the merged file).
# The scrubber is Pass 1's with one change, `class_rule="verbatim"`: a function or method's own name is banned as
# before (the name, every word of it, its words run together); enclosing class names are banned only as written
# (`DateTime`, `GenerateJsonSchema`), so domain words such as "date", "time" or "request" may be used.
# At most 3 tries per task: try 1 is Pass 1's request unchanged (no hint); tries 2-3 name the exact offending words
# and ask for the symptom, not the code. Each task records prompt_pass, retry_count and banned_hint_shown.
# Results go to reports/task_general/phase4/noanchor/kaggle_run_pass2/ (Pass 1's folder is not changed):
# pass2.jsonl (the checkpoint, one row per finished task), generated.jsonl (the merged 157), review_sample.md,
# review_flagged.md, review_pass2.md and timing.json; pushed every CHECKPOINT_TASKS tasks and at the end.
# A session stopped early continues when the cell is run again. Settings: Accelerator GPU T4 x2, Internet ON, secret
# GITHUB_TOKEN. Paste this whole file into ONE cell. Requested by the user 2026-12-21 ("Build a standalone Pass 2
# Kaggle cell (prompts only - zero dense-index dependency) ...").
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
CODE_COMMIT = "dcef324f82e00e8cacf59ab884c0640b98c444c4"
REPO_URL = "https://github.com/rohith-hash-stack/SCE.git"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
OVERRIDE_IDS = []            # accepted Pass 1 task ids to rewrite too, e.g. ["bf-cattrs-1234abcd"]
WRITER = "gemma3:27b"
WRITER_LAYERS = {"model": "sha256:3eb75691d2db8bb04109c517466bb10bc0e4f035227d1a46cbba2f1d8e6afa45",
                 "template": "sha256:e0a42594d802e5d31cdc786deb4823edb8adff66094d49de8fffe976d753e348",
                 "params": "sha256:3116c52250752e00dd06b16382e952bd33c34fd79fc4fe3a5d2c77cf7de1b14b"}
OLLAMA_VERSION = "0.34.0"
PORT = 11434
INPUTS_DIR = "reports/task_general/phase4/noanchor/inputs"
INPUTS_SHA = {"writer_inputs.jsonl": "50111408cee6a541c8006789d4e163c86683deaa4b403eda472add5f9185cfb5",
              "repo_definitions.json": "6057265c933fd102ff50220eeed568a444ee982aa38f166cd59313f16922496c"}
PASS1 = "reports/task_general/phase4/noanchor/kaggle_run/generated.jsonl"
PASS1_SHA = "4a3df97e91dcfff3347bacebf181deb75fc8881a513434aa6d46c684fd961163"
PASS1_REJECTED = 53
SESSION_HOURS = 11.5
STOP_MARGIN_MIN = 15
CHECKPOINT_TASKS = 10
WORK = "/kaggle/working"
SCE_DIR = f"{WORK}/SCE"
PUSH_WT = f"{WORK}/SCE_results"
RESULTS_PATH = "reports/task_general/phase4/noanchor/kaggle_run_pass2"
CELL_START = time.time()
DEADLINE = CELL_START + SESSION_HOURS * 3600 - STOP_MARGIN_MIN * 60
GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")
OLLAMA_ENV = {"OLLAMA_NUM_PARALLEL": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0",
              "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_CONTEXT_LENGTH": "12288"}
timing = {"cell_start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(CELL_START)), "override_ids": OVERRIDE_IDS}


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


if "SET_AT_PIN" in (CODE_COMMIT, PASS1_SHA):
    abort("this cell is not pinned yet (CODE_COMMIT / PASS1_SHA); it is for review only")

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

print("\n[setup] Fresh clone, the code commit, the pinned inputs", flush=True)
clone_url = REPO_URL.replace("https://", f"https://x-access-token:{github_token}@")
shutil.rmtree(SCE_DIR, ignore_errors=True)
shutil.rmtree(PUSH_WT, ignore_errors=True)
run(["git", "clone", "-q", "--branch", BRANCH, clone_url, SCE_DIR], check=True, env=GIT_ENV)
run(["git", "checkout", "-q", "-f", "--detach", CODE_COMMIT], cwd=SCE_DIR, check=True)
for rel, want in [*((os.path.join(INPUTS_DIR, k), v) for k, v in INPUTS_SHA.items()), (PASS1, PASS1_SHA)]:
    got = hashlib.sha256(open(os.path.join(SCE_DIR, rel), "rb").read()).hexdigest()
    if got != want:
        abort(f"{rel} differs from the pinned file: {got}")
p1 = [json.loads(x) for x in open(os.path.join(SCE_DIR, PASS1))]
if sum(not r["accepted"] for r in p1) != PASS1_REJECTED:
    abort("Pass 1's file does not have the expected rejected tasks")
missing = sorted(set(OVERRIDE_IDS) - {r["id"] for r in p1})
if missing:
    abort(f"OVERRIDE_IDS not in Pass 1: {missing}")
run(["git", "worktree", "add", "-f", "--detach", PUSH_WT, f"origin/{BRANCH}"], cwd=SCE_DIR, check=True)
os.makedirs(OUT, exist_ok=True)
if run(["git", "cat-file", "-e", f"origin/{BRANCH}:{RESULTS_PATH}/pass2.jsonl"], cwd=SCE_DIR,
       check=False).returncode == 0:                  # resume an earlier Pass 2 session from its pushed checkpoint
    run(f"git archive origin/{BRANCH} {RESULTS_PATH} | tar -x -C {SCE_DIR}", cwd=SCE_DIR, check=True)
    if os.path.exists(os.path.join(OUT, "timing.json")):
        timing["previous_sessions"] = json.load(open(os.path.join(OUT, "timing.json")))
    print(f"[resume] {sum(1 for _ in open(os.path.join(OUT, 'pass2.jsonl')))} tasks already done", flush=True)
sys.path[:0] = [SCE_DIR, os.path.join(SCE_DIR, "src")]
gpu = run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], check=False, capture=True)
timing["gpus"] = [ln.strip() for ln in (gpu.stdout or "").splitlines() if ln.strip()]

# ---------- Ollama + the writer ----------
print(f"\n[writer] Ollama {OLLAMA_VERSION} + {WRITER}", flush=True)
t0 = time.time()
run("apt-get update -qq && apt-get install -y -qq zstd curl", check=False)
if shutil.which("zstd") is None:
    abort("zstd is not installed (apt-get failed); it is needed to unpack Ollama")
if subprocess.run(["which", "ollama"], capture_output=True).returncode != 0:
    url = f"https://github.com/ollama/ollama/releases/download/v{OLLAMA_VERSION}/ollama-linux-amd64.tar.zst"
    tgz = "/tmp/ollama.tar.zst"
    for attempt in range(6):                         # about 1.4 GB: resume a cut transfer instead of failing
        r = run(["curl", "-fL", "--retry", "3", "--retry-delay", "10", "--connect-timeout", "30", "-C", "-",
                 "-o", tgz, url], check=False, capture=True)
        size = os.path.getsize(tgz) if os.path.exists(tgz) else 0
        listed = r.returncode == 0 and run(f"zstd -dc {tgz} | tar -t > /dev/null", check=False).returncode == 0
        print(f"[ollama download] attempt {attempt + 1}: curl exit {r.returncode}, {size / 1e9:.2f} GB, "
              f"archive {'complete' if listed else 'incomplete'}; {(r.stderr or '').strip()[-300:]}", flush=True)
        if listed:
            break
        if r.returncode in (22, 33, 36) or (r.returncode == 0 and not listed):
            os.remove(tgz) if os.path.exists(tgz) else None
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

from harness.experiments.r4.noanchor import prompts as P   # noqa: E402

timing["writer"] = {"model": WRITER, "layers": layers, "options": P.OLLAMA_OPTIONS, "class_rule": "verbatim",
                    "max_tries": P.PASS2_MAX_TRIES}
t0 = time.time()
call = P.ollama_backend(WRITER, f"http://127.0.0.1:{PORT}")
_raw, meta = call([{"role": "user", "content": 'Answer with JSON: {"ok": true}'}])
mark("first_load_and_reply_seconds", t0)

# ---------- Pass 2 ----------
t_gen = time.time()
inputs = os.path.join(SCE_DIR, INPUTS_DIR)
while True:
    r = P.generate_pass2(inputs, os.path.join(SCE_DIR, PASS1), OUT, call, WRITER, override_ids=OVERRIDE_IDS,
                         deadline=DEADLINE, limit=CHECKPOINT_TASKS)
    timing["pass2_seconds_this_session"] = round(time.time() - t_gen, 1)
    timing["status"] = r
    push_results(f"noanchor pass 2: {r['pass2_done']}/{r['pass2_targets']} ({r['pass2_accepted']} accepted), "
                 f"{r['accepted']}/157 in total @ {CODE_COMMIT[:8]}")
    if r["pass2_done"] >= r["pass2_targets"] or r["new"] == 0 or time.time() > DEADLINE:
        break
rows = [json.loads(x) for x in open(os.path.join(OUT, "pass2.jsonl"))]
secs = sorted(x["seconds"] for x in rows)
timing["per_task_seconds"] = {"median": secs[len(secs) // 2], "max": secs[-1], "n": len(secs)} if secs else {}
timing["tries"] = {str(k): sum(len(x["attempts"]) == k for x in rows) for k in range(1, P.PASS2_MAX_TRIES + 1)}
timing["total_seconds"] = round(time.time() - CELL_START, 1)
server.terminate()
push_results(f"noanchor pass 2: done, {r['accepted']}/157 accepted @ {CODE_COMMIT[:8]}")
print(f"\n[done] Pass 2: {r['pass2_accepted']}/{r['pass2_targets']} accepted; {r['accepted']}/157 in total. "
      f"Review {RESULTS_PATH}/review_pass2.md", flush=True)
if r["pass2_done"] < r["pass2_targets"]:
    abort(f"stopped at {r['pass2_done']}/{r['pass2_targets']}: run the cell again to continue")
