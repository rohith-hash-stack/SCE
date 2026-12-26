# ============================================================
# NO-ANCHOR TRACK: NAVIGATION ABLATION PROBE (docs/r4/phase4/NO_ANCHOR_DESIGN.md §14.3, §15; approved 2026-12-24).
#
# Does the v2 summary help the agent model pick the function to edit inside files it has already been shown?
# 91 pilot tasks x 3 outline variants of the SAME Top-5 files and neighbour list ((a) bare signatures, (b) + the
# docstring's first line, (c) + the v2 summary) x 2 file orders (Dense, reversed) = 546 calls to the agent model
# devstral-small-2:24b-instruct-2512-q4_K_M (temperature 0, seed 907, JSON reply, at most 3 candidates).
# The prompts are COMMITTED and sha-pinned (reports/task_general/phase4/noanchor/nav_probe/prompts.jsonl.gz, built
# by harness/experiments/r4/noanchor/nav_probe.py from the committed card table, summaries and A2 eval lists); this cell
# only sends them, so it needs no repository clones, no dataset and no card generation.
# Pre-registered go / no-go (nav_probe.GO_BAR): (c) beats (b) and (a) on Pick@1 by sign test p < 0.10, Pick@1(c) -
# Pick@1(b) >= 0.05, Pick@3(c) >= Pick@3(b) - 0.02, parse failures <= 5% per variant.
# Results (resumable; pushed every 40 calls) -> reports/task_general/phase4/noanchor/nav_probe/run/: results.jsonl,
# environment.json, timing.json, then nav_probe.json and NAV_PROBE.md. A session stopped early continues when the
# cell is run again. Expected: about 2.7 h of model time + about 15 minutes of setup.
# Settings: Accelerator GPU T4 x2, Internet ON, secret GITHUB_TOKEN. No input dataset.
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
CODE_COMMIT = "48f6c70c3b593892e18fd87aaa8ae2543d5b92c3"
REPO_URL = "https://github.com/rohith-hash-stack/SCE.git"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
PROBE_PATH = "reports/task_general/phase4/noanchor/nav_probe"
PROBE_SHA = {                                            # sha256 of the committed prompts and manifest
    "prompts.jsonl.gz": "a506a86d5b604b5dcf41ead02516fa368eaa6537f6111ff15703ab382bd31e07",
    "manifest.json": "c80f5483a0057ed69d880180ad79940ecd89b7ac2ca7ede237d20fa8bdc64a22"}
RESULTS_PATH = f"{PROBE_PATH}/run"
MODEL = "devstral-small-2:24b-instruct-2512-q4_K_M"      # the agent model (as the R4 confirmation study)
MODEL_LAYERS = {"model": "sha256:c580819bed79c92d01a42227bd6d8fd66b9ec60d5329f5eb73f812f156af7807",
                "template": "sha256:580f051b6624bd17f29bb37554ec19feb4ab18cda4f948739016b6a5f300b026",
                "params": "sha256:e0daf17ff83eace4813f9e8554b262f6cc33ad880ff8df41a156ff9ef5522ddb"}
OLLAMA_VERSION = "0.34.0"
PORT = 11434
NUM_CTX = 32768             # the outline cap is estimated at 4 characters per token; 32K leaves room for the real count
NUM_PREDICT = 200
OPTIONS = {"temperature": 0, "seed": 907, "num_ctx": NUM_CTX, "num_predict": NUM_PREDICT}
OLLAMA_ENV = {"OLLAMA_NUM_PARALLEL": "1", "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0",
              "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_CONTEXT_LENGTH": str(NUM_CTX)}
SESSION_HOURS = 11.5
STOP_MARGIN_MIN = 20
CHECKPOINT_CALLS = 40
CALL_TIMEOUT_S = 900
WORK = "/kaggle/working"
SCE_DIR = f"{WORK}/SCE"
PUSH_WT = f"{WORK}/SCE_results"
LOCAL = f"{WORK}/nav_probe"                               # the working copy (kept in the notebook output)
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


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


if CODE_COMMIT == "SET_AT_PIN" or PROBE_SHA == "SET_AT_PIN":
    abort("this cell is not pinned yet (CODE_COMMIT / PROBE_SHA); it is for review only")
OUT = os.path.join(SCE_DIR, RESULTS_PATH)


def push_results(message, max_attempts=8):
    os.makedirs(OUT, exist_ok=True)
    for f in ("results.jsonl", "environment.json", "nav_probe.json", "NAV_PROBE.md"):
        if os.path.isfile(os.path.join(LOCAL, f)):
            shutil.copy(os.path.join(LOCAL, f), os.path.join(OUT, f))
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
    print(f"[push] FAILED - results are still in {LOCAL}", flush=True)
    return False


# ---------- Setup: token, code, the pinned prompts, resume ----------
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
run(["git", "worktree", "add", "-f", "--detach", PUSH_WT, f"origin/{BRANCH}"], cwd=SCE_DIR, check=True)
os.makedirs(LOCAL, exist_ok=True)
for f, want in PROBE_SHA.items():
    src = os.path.join(SCE_DIR, PROBE_PATH, f)
    if sha256(src) != want:
        abort(f"{f} differs from the pinned file")
    shutil.copy(src, os.path.join(LOCAL, f))
if not os.path.exists(os.path.join(LOCAL, "results.jsonl")) and run(
        ["git", "cat-file", "-e", f"origin/{BRANCH}:{RESULTS_PATH}/results.jsonl"], cwd=SCE_DIR,
        check=False).returncode == 0:                    # a new session: continue from the pushed checkpoint
    run(f"git archive origin/{BRANCH} {RESULTS_PATH} | tar -x -C {SCE_DIR}", cwd=SCE_DIR, check=True)
    shutil.copy(os.path.join(OUT, "results.jsonl"), os.path.join(LOCAL, "results.jsonl"))
    if os.path.exists(os.path.join(OUT, "timing.json")):
        timing["previous_sessions"] = json.load(open(os.path.join(OUT, "timing.json")))
run([sys.executable, "-m", "pip", "install", "-q", "-e", "."], cwd=SCE_DIR, check=True)
sys.path[:0] = [SCE_DIR, os.path.join(SCE_DIR, "src")]
from harness.experiments.r4.noanchor import nav_probe as N   # noqa: E402

prompts = [json.loads(x) for x in gzip.open(os.path.join(LOCAL, "prompts.jsonl.gz"), "rt")]
if len(prompts) != 546 or len({p["id"] for p in prompts}) != 546:
    abort(f"expected 546 distinct prompts, found {len(prompts)}")
done = {}
if os.path.exists(os.path.join(LOCAL, "results.jsonl")):
    for x in open(os.path.join(LOCAL, "results.jsonl")):
        r = json.loads(x)
        if not r.get("error"):                            # an errored call is retried in a later session
            done[r["id"]] = r
print(f"[resume] {len(done)}/546 calls already answered", flush=True)

# the schedule: task by task, both orders, the three variants rotated per task (time drift spreads over variants)
by_id = {p["id"]: p for p in prompts}
tasks = sorted({p["task"] for p in prompts})
schedule = []
for i, t in enumerate(tasks):
    vs = list(N.VARIANTS[i % 3:] + N.VARIANTS[:i % 3])
    for o in N.ORDERS:
        schedule += [f"{t}__{v}__{o}" for v in vs]
todo = [c for c in schedule if c not in done]

# ---------- Step 1: the model (GPU) ----------
if todo:
    t0 = time.time()
    gpu = run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], check=False, capture=True)
    gpus = [ln.strip() for ln in (gpu.stdout or "").splitlines() if ln.strip()]
    run("apt-get update -qq && apt-get install -y -qq zstd curl", check=False)
    if subprocess.run(["which", "ollama"], capture_output=True).returncode != 0:
        url = f"https://github.com/ollama/ollama/releases/download/v{OLLAMA_VERSION}/ollama-linux-amd64.tar.zst"
        tgz = "/tmp/ollama.tar.zst"
        for attempt in range(6):
            r = run(["curl", "-fL", "--retry", "3", "--retry-delay", "10", "--connect-timeout", "30", "-C", "-",
                     "-o", tgz, url], check=False, capture=True)
            ok = r.returncode == 0 and run(f"zstd -dc {tgz} | tar -t > /dev/null", check=False).returncode == 0
            print(f"[ollama download] attempt {attempt + 1}: curl exit {r.returncode}; {'complete' if ok else 'incomplete'}",
                  flush=True)
            if ok:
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
    version = None
    for _ in range(60):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/version", timeout=2) as r:
                version = json.loads(r.read()).get("version")
            break
        except Exception:
            time.sleep(2)
    first = dict(os.environ, OLLAMA_HOST=f"127.0.0.1:{PORT}")
    for attempt in range(8):
        if run(["ollama", "pull", MODEL], check=False, env=first).returncode == 0:
            break
        time.sleep(min(15 * 2 ** attempt, 240))
    else:
        abort(f"could not pull {MODEL}")
    name, tag = MODEL.split(":")
    man = glob.glob(os.path.join(os.path.expanduser("~/.ollama/models"), "manifests", "*", "library", name, tag))
    layers = {l["mediaType"].rsplit(".", 1)[-1]: l["digest"] for l in json.load(open(man[0]))["layers"]} if man else {}
    problems = []
    if version != OLLAMA_VERSION:
        problems.append(f"Ollama {version!r}, pinned {OLLAMA_VERSION}")
    if any(layers.get(k) != v for k, v in MODEL_LAYERS.items()):
        problems.append(f"model layers {layers}, pinned {MODEL_LAYERS}")
    if len(gpus) != 2 or not all("T4" in g for g in gpus):
        problems.append(f"GPUs {gpus}, pinned 2 x T4")
    environment = {"ollama": version, "model": MODEL, "layers": layers, "gpus": gpus, "options": OPTIONS,
                   "ollama_env": OLLAMA_ENV, "code": CODE_COMMIT, "probe_sha": PROBE_SHA, "problems": problems,
                   "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    json.dump(environment, open(os.path.join(LOCAL, "environment.json"), "w"), indent=1)
    if problems:
        push_results(f"noanchor nav probe: STOPPED by the environment check @ {CODE_COMMIT[:8]}")
        abort("; ".join(problems))
    warm = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/chat", data=json.dumps(
        {"model": MODEL, "messages": [{"role": "user", "content": 'Reply with {"ok": true}'}], "format": "json",
         "stream": False, "options": {"num_predict": 10, "num_ctx": NUM_CTX}}).encode(),
        headers={"Content-Type": "application/json"})
    urllib.request.urlopen(warm, timeout=900).read()
    timing["setup_seconds"] = round(time.time() - t0, 1)

    def call(p):
        body = json.dumps({"model": MODEL, "stream": False, "format": "json", "options": OPTIONS, "keep_alive": "4h",
                           "messages": [{"role": "system", "content": p["system"]},
                                        {"role": "user", "content": p["user"]}]}).encode()
        last = None
        for attempt in range(3):
            t1 = time.time()
            try:
                req = urllib.request.Request(f"http://127.0.0.1:{PORT}/api/chat", data=body,
                                             headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=CALL_TIMEOUT_S) as r:
                    d = json.loads(r.read())
                pe = d.get("prompt_eval_count") or 0
                return {"id": p["id"], "reply": (d.get("message") or {}).get("content", ""), "prompt_eval_count": pe,
                        "eval_count": d.get("eval_count"), "done_reason": d.get("done_reason"),
                        "truncated": pe >= NUM_CTX - NUM_PREDICT, "seconds": round(time.time() - t1, 2),
                        "attempt": attempt + 1}
            except Exception as exc:
                last = repr(exc)[:300]
                time.sleep(10 * (attempt + 1))
        return {"id": p["id"], "reply": None, "error": last, "seconds": None, "attempt": 3}

    t_run, n_new = time.time(), 0
    with open(os.path.join(LOCAL, "results.jsonl"), "a") as fh:
        for cid in todo:
            if time.time() > DEADLINE:
                break
            r = call(by_id[cid])
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            n_new += 1
            if not r.get("error"):
                done[cid] = r
            if n_new % 10 == 0:
                print(f"[probe] {len(done)}/546 answered; last {r.get('seconds')} s, "
                      f"{r.get('prompt_eval_count')} prompt tokens", flush=True)
            if n_new % CHECKPOINT_CALLS == 0:
                timing["calls_seconds_this_session"] = round(time.time() - t_run, 1)
                push_results(f"noanchor nav probe: {len(done)}/546 calls @ {CODE_COMMIT[:8]}")
    timing["calls_seconds_this_session"] = round(time.time() - t_run, 1)
    timing["calls_this_session"] = n_new
    server.terminate()
    if len(done) < 546:
        push_results(f"noanchor nav probe: stopped at {len(done)}/546 calls @ {CODE_COMMIT[:8]}")
        abort(f"stopped at {len(done)}/546 calls (errors are retried): run the cell again to continue")

# ---------- Step 2: the report (CPU) ----------
# results.jsonl may hold an errored attempt and its later retry: keep the last answered row per call
rows = {}
for x in open(os.path.join(LOCAL, "results.jsonl")):
    r = json.loads(x)
    if r["id"] not in rows or not r.get("error"):
        rows[r["id"]] = r
with open(os.path.join(LOCAL, "results_final.jsonl"), "w") as fh:
    fh.writelines(json.dumps(rows[p["id"]]) + "\n" for p in prompts if p["id"] in rows)
os.replace(os.path.join(LOCAL, "results.jsonl"), os.path.join(LOCAL, "results_all_attempts.jsonl"))
os.replace(os.path.join(LOCAL, "results_final.jsonl"), os.path.join(LOCAL, "results.jsonl"))
res = N.report(LOCAL)
timing["total_seconds"] = round(time.time() - CELL_START, 1)
push_results(f"noanchor nav probe: {'GO' if res['go'] else 'NO-GO'} ({res['calls_answered']}/546) @ {CODE_COMMIT[:8]}")
print(open(os.path.join(LOCAL, "NAV_PROBE.md")).read()[:6000], flush=True)
