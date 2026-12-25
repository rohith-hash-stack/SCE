# ============================================================
# NO-ANCHOR PHASE B: CPU ENVIRONMENT CHECK OF THE 125 BUG-FIX TASKS (docs/r4/phase4/NO_ANCHOR_DESIGN.md §16.12;
# approved by the user 2026-12-25: "All-125 bug-fix CPU environment check: Yes, build it first (0 GPU, using the same
# pinned minimal Rust toolchain as Phase B so it tests the real Kaggle image)"). Run it BEFORE the re-smoke cell.
#
# No model, no GPU. The bug-fix v2 pool was gated in a local container that has Rust; no bug-fix task ran on Kaggle
# before the first smoke, where pendulum's maturin build failed. For each of the 125 bug-fix tasks this builds the
# start state exactly as a Phase B run does (worktree at the parent, the withheld start patch, the after-index patch),
# runs the task's environment set-up (r3's make_env / pybuild, the pinned uv and CPython), and runs each visible test
# file once: the pass-to-pass tests the done gate expects must pass at the start (harness/experiments/r4/noanchor/
# env_check.py). One process per task (40-minute limit). It prints per-repository and per-task pass / fail, set-up
# time and venv size, and the Rust install's time and disk.
# Results (resumable; pushed every 15 minutes) -> reports/task_general/phase4/noanchor/phase_b/env_check/: rows.jsonl,
# rust.json, python_runtime.jsonl, then env_check.json and ENV_CHECK.md. Expected: about 3-5 h of CPU.
# Settings: Accelerator NONE (CPU), Internet ON, secret GITHUB_TOKEN. No input dataset.
# Paste this whole file into ONE cell. Nothing is to be edited. A session stopped early continues when run again.
# ============================================================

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
CODE_COMMIT = "b11d427d62d8af84147594c5e4731ccb584e4f1b"
CODE_TREES = {"src": "04b21cd5fd068cba284d58bd480be254005eac65", "harness": "8d9826f4eea348f171ba2b6a7f984cab7eaa0cc4"}
REPO_URL = "https://github.com/rohith-hash-stack/SCE.git"
EXPECTED_GITHUB_USER = "rohith-hash-stack"
N_BUGFIX = 125
PYTHON_PINNED = "3.12.13"
UV_PINNED = "0.13.10"
RUST_TOOLCHAIN = "1.97.0"             # the same pin as kaggle/noanchor_phase_b_resmoke_cell.py
RUSTUP_URL = "https://static.rust-lang.org/rustup/dist/x86_64-unknown-linux-gnu/rustup-init"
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
TASK_TIMEOUT_S = 2400
SESSION_HOURS = 11.5
STOP_MARGIN_MIN = 45
CHECKPOINT_MIN = 15
DISK_CLEAN_GB = 8
WORK = "/kaggle/working"
SCE_DIR = f"{WORK}/SCE"
PUSH_WT = f"{WORK}/SCE_results"
RESULTS_PATH = "reports/task_general/phase4/noanchor/phase_b/env_check"
BIG = "/tmp/nbenv"
CACHE = f"{BIG}/cache/py"
PY_DIR = f"{BIG}/python"
CLONES = f"{BIG}/repos"
CELL_START = time.time()
DEADLINE = CELL_START + SESSION_HOURS * 3600 - STOP_MARGIN_MIN * 60
GIT_ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0")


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
        print(f"[push] exit {r.returncode}: {mask((r.stderr or '') + (r.stdout or ''))[-800:]}", flush=True)
        time.sleep(min(2 ** (attempt + 1), 60))
    print(f"[push] FAILED - results are still in {OUT}", flush=True)
    return False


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
if not os.path.isdir(PUSH_WT):
    run(["git", "worktree", "add", "-f", "--detach", PUSH_WT, f"origin/{BRANCH}"], cwd=SCE_DIR, check=True)
OUT = os.path.join(SCE_DIR, RESULTS_PATH)
os.makedirs(OUT, exist_ok=True)
if run(["git", "cat-file", "-e", f"origin/{BRANCH}:{RESULTS_PATH}"], cwd=SCE_DIR, check=False).returncode == 0:
    run(f"git archive origin/{BRANCH} {RESULTS_PATH} | tar -x -C {SCE_DIR}", cwd=SCE_DIR, check=True)
ROWS = os.path.join(OUT, "rows.jsonl")

run([sys.executable, "-m", "pip", "install", "-q", "-e", ".", "tokenizers", f"uv=={UV_PINNED}", "packaging"],
    cwd=SCE_DIR, check=True)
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
with open(os.path.join(OUT, "python_runtime.jsonl"), "a") as fh:
    fh.write(json.dumps(dict(PY_RUNTIME, checked_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))) + "\n")
if not PY_RUNTIME.get("ok"):
    push_results(f"noanchor env check: STOPPED by the Python runtime check @ {CODE_COMMIT[:8]}")
    abort(f"the Python runtime check failed: {PY_RUNTIME.get('problems')}")
child_env = pyruntime.child_env(PY_DIR, child_env)


# ---------- Rust (the same pinned minimal toolchain as the re-smoke cell) ----------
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
    du = run(["du", "-sm", os.path.expanduser("~/.rustup"), os.path.expanduser("~/.cargo")], check=False,
             capture=True).stdout.split()
    info = {"toolchain": RUST_TOOLCHAIN, **v, "install_seconds": round(time.time() - t0, 1),
            "disk_mb": sum(int(x) for x in du[::2] if x.isdigit())}
    if not v["rustc"].startswith(f"rustc {RUST_TOOLCHAIN} "):
        abort(f"Rust is not the pinned toolchain: {v}")
    return cargo_bin, info


CARGO_BIN, RUST_INFO = install_rust()
child_env["PATH"] = CARGO_BIN + os.pathsep + child_env["PATH"]
json.dump(RUST_INFO, open(os.path.join(OUT, "rust.json"), "w"), indent=1)
print(f"[ok] Rust {RUST_INFO}", flush=True)

# ---------- The tasks and clones ----------
from harness.experiments.r4.noanchor.phase_b import phase_b_tasks  # noqa: E402

TASKS = sorted((t for t in phase_b_tasks() if t["noanchor"]["family"] == "bugfix"), key=lambda t: (t["repo"], t["id"]))
if len(TASKS) != N_BUGFIX:
    abort(f"expected {N_BUGFIX} bug-fix tasks, found {len(TASKS)}")
os.makedirs(CLONES, exist_ok=True)
os.makedirs(CACHE, exist_ok=True)
for name in sorted({t["repo"] for t in TASKS}):
    path = os.path.join(CLONES, name)
    if not os.path.isdir(f"{path}/.git"):
        run(["git", "clone", "-q", REPO_URLS[name], path], check=True, env=GIT_ENV)
    need = {t["parent"] for t in TASKS if t["repo"] == name}
    if any(run(["git", "-C", path, "cat-file", "-e", c + "^{commit}"], check=False).returncode for c in need):
        run(["git", "-C", path, "fetch", "-q", "origin"], check=True, env=GIT_ENV)
done = set()
if os.path.exists(ROWS):
    done = {json.loads(x)["id"] for x in open(ROWS)}
print(f"[tasks] {len(TASKS)} bug-fix tasks; {len(done)} already checked", flush=True)


def free_gb():
    return shutil.disk_usage(BIG).free / 2 ** 30


# ---------- The check, one process per task ----------
last_push = time.time()
for i, t in enumerate(TASKS, 1):
    if t["id"] in done:
        continue
    if time.time() > DEADLINE:
        print("[deadline] stopping: run the cell again to continue", flush=True)
        break
    if free_gb() < DISK_CLEAN_GB:
        shutil.rmtree(f"{CACHE}/uv-cache", ignore_errors=True)
        shutil.rmtree(os.path.expanduser("~/.cache/uv"), ignore_errors=True)
    cmd = [sys.executable, "-B", "-m", "harness.experiments.r4.noanchor.env_check", t["id"], "--clone",
           os.path.join(CLONES, t["repo"]), "--cache", CACHE, "--out", ROWS]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=SCE_DIR, env=child_env, capture_output=True, text=True, timeout=TASK_TIMEOUT_S)
        line = (r.stdout.strip().splitlines() or [""])[-1]
        if r.returncode != 0:
            with open(ROWS, "a") as fh:
                fh.write(json.dumps({"id": t["id"], "repo": t["repo"], "ok": False,
                                     "error": f"exit {r.returncode}: {r.stderr[-1200:]}",
                                     "seconds": round(time.time() - t0, 1)}) + "\n")
    except subprocess.TimeoutExpired:
        line = "timeout"
        with open(ROWS, "a") as fh:
            fh.write(json.dumps({"id": t["id"], "repo": t["repo"], "ok": False,
                                 "error": f"timeout after {TASK_TIMEOUT_S} s", "seconds": TASK_TIMEOUT_S}) + "\n")
    print(f"[{i}/{len(TASKS)}] {t['id']}: {line} ({time.time() - t0:.0f} s, {free_gb():.0f} GB free)", flush=True)
    if time.time() - last_push > CHECKPOINT_MIN * 60:
        push_results(f"noanchor env check: {sum(1 for _ in open(ROWS))}/{N_BUGFIX} tasks @ {CODE_COMMIT[:8]}")
        last_push = time.time()

# ---------- The report ----------
from harness.experiments.r4.noanchor.env_check import report  # noqa: E402

n_rows = len({json.loads(x)["id"] for x in open(ROWS)}) if os.path.exists(ROWS) else 0
rep = report(ROWS, OUT, extra={"rust": RUST_INFO, "code": CODE_COMMIT, "rows": n_rows, "of": N_BUGFIX,
                               "cell_seconds": round(time.time() - CELL_START, 1)})
push_results(f"noanchor env check: {rep['ok']}/{rep['tasks']} ready ({n_rows}/{N_BUGFIX} checked) @ {CODE_COMMIT[:8]}")
print(open(os.path.join(OUT, "ENV_CHECK.md")).read()[:8000], flush=True)
if n_rows < N_BUGFIX:
    print(f"\n=== {n_rows}/{N_BUGFIX} checked: run the cell again to continue ===", flush=True)
else:
    print(f"\n=== ENV CHECK DONE: {rep['ok']}/{N_BUGFIX} ready; report back before the re-smoke ===", flush=True)
