"""Diagnosis for the R4 check (scratch): which part of V2's pytest command makes tests/test_serving.py finish on the
replayed bd-delete-08 final state, where V1's command ran into the 600 s timeout. Replicates pybuild.PyEnv.run_test's
command exactly for each variant (no harness code changed), with a 150 s cutoff, each variant twice, interleaved."""
import json, os, subprocess, sys, time
SCE = "/home/user/SCE"
sys.path[:0] = [SCE, os.path.join(SCE, "src")]
S, OUT = sys.argv[1], sys.argv[2]
from harness.experiments.r4 import pyruntime
os.environ["PATH"] = os.path.join(S, "tools", "bin") + os.pathsep + os.environ["PATH"]
pinned = pyruntime.child_env(os.path.join(S, "python"), dict(os.environ))
os.environ.clear(); os.environ.update(pinned)
from harness.experiments.r3.pybuild import PyEnv, PLUGIN_DIR, FAULTHANDLER_SECONDS
from harness.experiments.r3.jsbuild import _run
FS = os.path.join(SCE, "reports/r4/breadth_shard7/final_state")
rec = json.load(open(os.path.join(FS, "bd-delete-08__BASELINE_LSP__401.final.json")))
clone = os.path.abspath(os.path.join(S, "..", "..", "repos", "werkzeug"))
work = os.path.join(S, "work_diag")
subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, rec["parent"]], check=True)
res = []
try:
    env = PyEnv(clone, rec["parent"], work, os.path.join(S, "cache"))
    env.setup()
    subprocess.run(["git", "apply", "--binary", "--whitespace=nowarn", os.path.join(FS, rec["final_patch"]["file"])],
                   cwd=work, check=True)
    base = [env.py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-p", "no:randomly", "-o",
            f"addopts={env._addopts()}", f"--junitxml={os.path.join(work, '.r3-junit.xml')}", "tests/test_serving.py"]
    plug_env = dict(env.env, R3_RUNNING_TEST_FILE=os.path.join(work, ".r3-running-test"),
                    PYTHONPATH=os.pathsep.join(p for p in (PLUGIN_DIR, env.env.get("PYTHONPATH", "")) if p))
    fh = ["-o", f"faulthandler_timeout={FAULTHANDLER_SECONDS}"]
    variants = {"v1": (base, env.env),
                "plugin_only": (base[:3] + ["-p", "r3_running_test"] + base[3:], plug_env),
                "faulthandler_only": (base[:3] + fh + base[3:], env.env),
                "v2_full": (base[:3] + fh + ["-p", "r3_running_test"] + base[3:], plug_env)}
    for rep in (1, 2):
        for name, (cmd, e) in variants.items():
            rc, out, secs = _run(cmd, work, e, 150, keep_stderr=True)
            last = [l for l in out.splitlines() if l.strip()][-1:] if rc != 124 else [out[:120]]
            r = {"rep": rep, "variant": name, "rc": rc, "seconds": round(secs, 1), "last": last}
            res.append(r)
            print(json.dumps(r), flush=True)
finally:
    subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work])
    subprocess.run(["git", "-C", clone, "worktree", "prune"])
    json.dump(res, open(os.path.join(OUT, "r4_diag.json"), "w"), indent=1)
