"""Local validation of the cell's push and restore (no model, no Kaggle, no GitHub): `push_results` and
`restore_results` from the cell run against a throwaway local bare repository standing in for origin. Checks: only
RESULTS_PATH is committed; a file containing a secret is never pushed; a rejected push (origin moved) is fetched and
pushed again on top; a new session restores the folder without overwriting its own files; checkpoint pacing."""
import ast, json, os, shutil, subprocess, sys, tempfile
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = ["/home/user/SCE", "/home/user/SCE/src"]
tree = ast.parse(open(os.path.join(K, "harness_v2_smoke_cell.py")).read())
keep = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.Import, ast.ImportFrom))
        or (isinstance(n, ast.Assign) and all(isinstance(t, ast.Name) and t.id.isupper() for t in n.targets)
            and not any(isinstance(x, ast.Call) for x in ast.walk(n.value)))
        or (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "_LAST_PUSH" for t in n.targets))]
tmp = tempfile.mkdtemp(prefix="pushval_")
G = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
         GIT_COMMITTER_EMAIL="t@t")
def git(*a, cwd=None):
    return subprocess.run(["git", *a], cwd=cwd, env=G, check=True, capture_output=True, text=True).stdout
origin, seed = f"{tmp}/origin.git", f"{tmp}/seed"
git("init", "-q", "--bare", "-b", "main", origin)
git("clone", "-q", origin, seed)
os.makedirs(f"{seed}/reports/r4"); open(f"{seed}/reports/r4/frozen.txt", "w").write("frozen\n")
open(f"{seed}/.gitignore", "w").write("reports/*\n")
git("add", "-f", ".", cwd=seed); git("commit", "-q", "-m", "seed", cwd=seed); git("push", "-q", "origin", "HEAD:main", cwd=seed)

def session(name):
    ns = {"__name__": "pushval"}
    exec(compile(ast.Module(body=keep, type_ignores=[]), "cell", "exec"), ns)
    work = f"{tmp}/{name}"
    out = f"{work}/harness_v2_smoke"
    ns.update(BRANCH="main", WORK=work, OUT=out, SCE_DIR=f"{work}/SCE", PUSH_WT=f"{work}/SCE_results", BIG=f"{work}/big",
              LOGS=f"{out}/logs", RUNS_DIR=f"{out}/runs", GIT_AUTH=G, _SECRETS=["SECRETVALUE123"],
              STATUS={"checks": {}, "runs": {}, "problems": []})
    os.makedirs(f"{out}/logs"); os.makedirs(f"{out}/runs")
    git("clone", "-q", origin, ns["SCE_DIR"])
    git("worktree", "add", "-q", "-f", "--detach", ns["PUSH_WT"], "origin/main", cwd=ns["SCE_DIR"])
    return ns

res = {}
a = session("s1")
open(f"{a['OUT']}/runs/x__BASELINE_LSP__501.json", "w").write("{}")
open(f"{a['OUT']}/logs/leak.log", "w").write("token SECRETVALUE123")
res["first_push"] = a["push_results"]("smoke: test 1")
files = git("ls-tree", "-r", "--name-only", "main", cwd=origin).split()
res["only_results_path_and_seed"] = all(f.startswith("reports/harness_v2_smoke/") or f in (".gitignore", "reports/r4/frozen.txt") for f in files)
res["secret_file_not_pushed"] = "reports/harness_v2_smoke/logs/leak.log" not in files
res["run_file_pushed"] = "reports/harness_v2_smoke/runs/x__BASELINE_LSP__501.json" in files
res["frozen_untouched"] = git("show", "main:reports/r4/frozen.txt", cwd=origin) == "frozen\n"
# origin moves (another push), then a second push from the same session must land on top
git("pull", "-q", "origin", "main", cwd=seed); open(f"{seed}/other.txt", "w").write("x"); git("add", "other.txt", cwd=seed)
git("commit", "-q", "-m", "other", cwd=seed); git("push", "-q", "origin", "HEAD:main", cwd=seed)
open(f"{a['OUT']}/runs/x__BASELINE_LSP__501.jsonl", "w").write("{}\n")
res["push_after_origin_moved"] = a["push_results"]("smoke: test 2")
files = git("ls-tree", "-r", "--name-only", "main", cwd=origin).split()
res["other_commit_kept"] = "other.txt" in files and "reports/harness_v2_smoke/runs/x__BASELINE_LSP__501.jsonl" in files
res["nothing_new_is_ok"] = a["push_results"]("smoke: test 3") is True
res["pacing_timestamp_set"] = a["_LAST_PUSH"][0] > 0
# a new session restores, never overwriting its own files
b = session("s2")
open(f"{b['OUT']}/runs/x__BASELINE_LSP__501.json", "w").write('{"mine": 1}')
open(f"{a['OUT']}/smoke_status.json", "w").write("{}")
a["push_results"]("smoke: status")
git("fetch", "-q", "origin", "main", cwd=b["SCE_DIR"])
n = b["restore_results"]()
res["restored_some"] = n >= 1 and os.path.exists(f"{b['OUT']}/runs/x__BASELINE_LSP__501.jsonl")
res["own_file_not_overwritten"] = json.load(open(f"{b['OUT']}/runs/x__BASELINE_LSP__501.json")) == {"mine": 1}
res["previous_status_renamed"] = any(f.startswith("smoke_status.previous_") for f in os.listdir(b["OUT"]))
res["skip_restored_run"] = bool(b["run_outputs"]("x__BASELINE_LSP__501"))
print(json.dumps(res, indent=1))
shutil.rmtree(tmp)
sys.exit(0 if all(res.values()) else 1)
