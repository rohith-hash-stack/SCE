"""Harness V2 smoke test, the approved model-free R4 check (scratch; not in the repository).

Replays the recorded final state of bd-delete-08 / BASELINE_LSP / seed 401 (the agent's own edits, read-only from
reports/r4/breadth_shard7/final_state/) in a scratch worktree, builds its environment with the pinned CPython 3.12.13
(uv 0.13.10), and runs tests/test_serving.py through the shared `run_tests` tool twice: V2 (timeout_feedback on) and
V1 (off). No model, no agent, no application-code change beyond applying the recorded patch.

    python -B r4_replay.py SCRATCH OUTDIR
"""
import json, os, shutil, subprocess, sys, time, hashlib

SCE = "/home/user/SCE"
sys.path[:0] = [SCE, os.path.join(SCE, "src")]
S, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
FS = os.path.join(SCE, "reports/r4/breadth_shard7/final_state")
RUN = "bd-delete-08__BASELINE_LSP__401"
rec = json.load(open(os.path.join(FS, RUN + ".final.json")))
tasks = {t["id"]: t for t in json.load(open(os.path.join(SCE, "harness/experiments/r4/breadth/tasks.json")))["tasks"]}
task = tasks["bd-delete-08"]
log = {"run_replayed": RUN, "parent": rec["parent"], "task_parent": task["parent"]}


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def note(**kw):
    log.update(kw)
    json.dump(log, open(os.path.join(OUT, "r4_check.json"), "w"), indent=1, default=str)
    print(json.dumps(kw, default=str)[:600], flush=True)


# 0. the recorded patches are the recorded ones
note(final_patch_sha_ok=sha(os.path.join(FS, rec["final_patch"]["file"])) == rec["final_patch"]["sha256"],
     start_patch_bytes=rec["start_patch"]["bytes"], parent_matches_task=rec["parent"] == task["parent"])

# 1. the pinned Python (uv 0.13.10 in an isolated tools venv; CPython 3.12.13 in its own install dir)
tools = os.path.join(S, "tools")
if not os.path.exists(os.path.join(tools, "bin", "uv")):
    subprocess.run([sys.executable, "-m", "venv", tools], check=True)
    subprocess.run([os.path.join(tools, "bin", "pip"), "install", "-q", "uv==0.13.10"], check=True)
os.environ["PATH"] = os.path.join(tools, "bin") + os.pathsep + os.environ["PATH"]
from harness.experiments.r4 import pyruntime
pydir = os.path.join(S, "python")
runtime = pyruntime.prepare(pydir)
note(runtime=runtime)
pinned = pyruntime.child_env(pydir, dict(os.environ))       # uv restricted to the managed 3.12.13, as every run
os.environ.clear()
os.environ.update(pinned)

# 2. the recorded final state in a scratch worktree (the scratch werkzeug clone from the earlier offline survey)
clone = os.path.abspath(os.path.join(S, "..", "..", "repos", "werkzeug"))
work = os.path.join(S, "work")
if os.path.exists(work):
    subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work])
subprocess.run(["git", "-C", clone, "worktree", "prune"])
subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, rec["parent"]], check=True)
from harness.experiments.r3.runner import snapshot_tree
note(start_tree_ok=snapshot_tree(work) == rec["start_tree"])
from harness.experiments.r3.pybuild import PyEnv, TEST_TIMEOUT, FAULTHANDLER_SECONDS
from harness.experiments.r3.shared_tools import SharedTools
env = PyEnv(clone, rec["parent"], work, os.path.join(S, "cache"))
t0 = time.time()
env.setup()
note(setup_seconds=round(time.time() - t0), setup_steps=[{k: s[k] for k in ("step", "rc")} for s in env.log],
     python=env.py, test_timeout=TEST_TIMEOUT, faulthandler_seconds=FAULTHANDLER_SECONDS)
subprocess.run(["git", "apply", "--binary", "--whitespace=nowarn", os.path.join(FS, rec["final_patch"]["file"])],
               cwd=work, check=True)
note(final_tree_ok=snapshot_tree(work) == rec["final_tree"],
     changed=subprocess.run(["git", "status", "--short"], cwd=work, capture_output=True, text=True).stdout.split("\n"))

# 3. V2 then V1, the same tree, the same tool
for label, on in (("v2", True), ("v1", False)):
    env.timeout_feedback = on
    tools_ = SharedTools(work, env, ["tests/test_serving.py"], feedback=True, guards=True, edit_fix=True,
                         edit_feedback=on, line_edit=on)
    t0 = time.time()
    text = tools_._run_tests(["tests/test_serving.py"])
    r = tools_.last_results["tests/test_serving.py"]
    open(os.path.join(OUT, f"{label}_agent_text.txt"), "w").write(text)
    raw = {k: v for k, v in r.items() if k != "text"}
    json.dump(raw, open(os.path.join(OUT, f"{label}_result.json"), "w"), indent=1, default=str)
    note(**{label: {"seconds": round(time.time() - t0), "rc": r.get("rc"), "parsed": r.get("parsed"),
                    "timeout": r.get("timeout"), "running_test": r.get("running_test"),
                    "stack_lines": len((r.get("stack") or "").splitlines()), "text_head": text[:300]}})
note(final_tree_unchanged_after_tests=snapshot_tree(work) == rec["final_tree"])
subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work])
subprocess.run(["git", "-C", clone, "worktree", "prune"])
note(done=True)
