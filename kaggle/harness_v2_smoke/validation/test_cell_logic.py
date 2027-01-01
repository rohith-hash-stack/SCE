"""Local validation of the cell's non-model logic (no model, no Kaggle, no runs): the cell's own function definitions
are executed in a sandbox namespace with the paths pointed at a temporary directory."""
import ast, json, os, shutil, sys, tarfile, tempfile
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(K, "harness_v2_smoke_cell.py")).read()
tree = ast.parse(src)
keep = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.Import, ast.ImportFrom))
        or (isinstance(n, ast.Assign) and all(isinstance(t, ast.Name) and t.id.isupper() for t in n.targets)
            and not any(isinstance(x, ast.Call) for x in ast.walk(n.value)))]
sys.path[:0] = ["/home/user/SCE", "/home/user/SCE/src"]
tmp = tempfile.mkdtemp(prefix="cellval_")
ns = {"__name__": "cellval"}
exec(compile(ast.Module(body=keep, type_ignores=[]), "cell", "exec"), ns)
OUT = os.path.join(tmp, "harness_v2_smoke")
ns.update(WORK=tmp, OUT=OUT, RUNS_DIR=f"{OUT}/runs", LOGS=f"{OUT}/logs", R4_DIR=f"{OUT}/r4_repeat",
          EV_DIR=f"{OUT}/evidence", SCE_DIR="/home/user/SCE", STATUS={"checks": {}, "runs": {}, "problems": []},
          _SECRETS=["ghp_FAKEsecretVALUE123", "ZmFrZWJhc2lj"])
for d in ("runs", "logs", "r4_repeat", "evidence", "tasks"):
    os.makedirs(f"{OUT}/{d}", exist_ok=True)
res = {}
# 1. redaction
res["redact"] = ns["redact"]("token ghp_FAKEsecretVALUE123 and ZmFrZWJhc2lj") == "token *** and ***"
# 2. skip existing output, never run
rid = "bd-move-02__BASELINE_LSP__501"
open(f"{OUT}/runs/{rid}.json", "w").write("{}")
ns["do_run"]("S1", "bd-move-02", "BASELINE_LSP", 501)
res["skip_existing"] = ns["STATUS"]["runs"]["S1"].get("skipped") == "output already exists"
# 3. S7 decision input
def jl(name, recs):
    with open(f"{OUT}/runs/{name}.jsonl", "w") as fh:
        fh.writelines(json.dumps(r) + "\n" for r in recs)
jl("bd-move-05__BASELINE_LSP__501", [{"turn": 9, "tool": "done", "gate": {"accepted": False, "message":
    ns["CHALLENGE_PREFIX"] + " are now bound differently than at the start:\n- x"}}])
jl("bd-move-05__PRISM_GW_C__501", [{"turn": 9, "tool": "done", "gate": {"accepted": False,
    "message": "Done rejected: the task is not complete.\n- tests fail"}}])
res["challenge_true"] = ns["challenged"]("bd-move-05__BASELINE_LSP__501") is True
res["challenge_false"] = ns["challenged"]("bd-move-05__PRISM_GW_C__501") is False
res["challenge_missing_none"] = ns["challenged"]("bd-delete-07__PRISM_GW_C__501") is None
# 4. integrity (read-only git on the real checkout) + secret removal + manifest + archive
open(f"{OUT}/logs/leak.log", "w").write("oops ghp_FAKEsecretVALUE123")
open(f"{OUT}/logs/clean.log", "w").write("fine")
ns["finish"]()
man = json.load(open(f"{OUT}/MANIFEST.json"))
res["secret_file_removed"] = man["removed_for_secrets"] == ["logs/leak.log"] and not os.path.exists(f"{OUT}/logs/leak.log")
res["manifest_lists_files"] = "logs/clean.log" in man["files"] and "smoke_status.json" in man["files"]
with tarfile.open(f"{tmp}/harness_v2_smoke.tar.gz") as tf:
    names = tf.getnames()
res["archive_has_manifest"] = "harness_v2_smoke/MANIFEST.json" in names
res["archive_no_leak"] = "harness_v2_smoke/logs/leak.log" not in names
integ = ns["STATUS"]["integrity"]
res["integrity_frozen_hashes"] = integ["tasks_file_sha256_frozen"] and integ["tasks_sha256_frozen"] and integ["answer_keys_tree_frozen"]
res["integrity_detail"] = {k: integ[k] for k in ("head", "head_is_approved", "git_status_porcelain",
                                                   "new_or_ignored_files_in_reports_or_breadth")}
status_txt = open(f"{OUT}/smoke_status.json").read()
res["status_has_no_secret"] = "ghp_FAKE" not in status_txt
print(json.dumps(res, indent=1))
shutil.rmtree(tmp)
sys.exit(0 if all(v for k, v in res.items() if k != "integrity_detail") else 1)
