"""Scratch, read-only: the implemented binding check (harness/experiments/r4/binding_check.py) on the 48 recorded
move runs' final states (parent + recorded final patch)."""
import glob, json, os, shutil, subprocess, sys, tempfile
sys.path[:0] = ["/home/user/SCE", "/home/user/SCE/src"]
from harness.experiments.r4.binding_check import check_tree
S = sys.argv[1]; R = "/home/user/SCE/reports/harness_v2_smoke"
tasks = [t for t in json.load(open("/home/user/SCE/harness/experiments/r4/breadth/tasks.json"))["tasks"] if t["family"] == "move"]
out = []
for t in tasks:
    clone = f"{S}/repos/{t['repo']}"
    start_paths = subprocess.run(["git", "-C", clone, "ls-tree", "-r", "--name-only", t["parent"]], capture_output=True, text=True).stdout.split()
    def start_version(p, _c=clone, _r=t["parent"]):
        r = subprocess.run(["git", "-C", _c, "show", f"{_r}:{p}"], capture_output=True)
        return r.stdout.decode("utf8", "replace") if r.returncode == 0 else None
    for p in sorted(glob.glob(f"{R}/runs/final_state/{t['id']}__*.final.patch")):
        rid = os.path.basename(p)[: -len(".final.patch")]
        res = json.load(open(glob.glob(f"{R}/runs/{rid}.score.json")[0]))["score"]["resolved"]
        work = tempfile.mkdtemp(prefix="r3v_", dir=f"{S}/smoke_review"); shutil.rmtree(work)
        try:
            subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, t["parent"]], check=True, capture_output=True)
            data = open(p, "rb").read()
            if data:
                subprocess.run(["git", "apply", "--binary", "--whitespace=nowarn", "-"], cwd=work, input=data, check=True, capture_output=True)
            changed = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=work, capture_output=True, text=True).stdout.splitlines()
            changed = [c[3:] for c in changed]
            now = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=work, capture_output=True, text=True).stdout.split()
            f = check_tree(work, start_version, [c for c in changed if c.endswith(".py")], sorted(set(now) | set(start_paths)))
            out.append({"run": rid, "resolved": res, "findings": [x.__dict__ for x in f]})
            print(rid, res, [(x.kind, x.name, x.before, x.now) for x in f], flush=True)
        finally:
            subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
json.dump(out, open(f"{S}/smoke_review/r3_smoke_final_states.json", "w"), indent=1)
