"""Local validation of the approved single re-run rule (no model, no runs): `pre_loop_failure` from the cell allows a
re-run only when a run's sole output is an error record from before the model loop and it was never re-run."""
import ast, json, os, shutil, sys, tempfile
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = ["/home/user/SCE", "/home/user/SCE/src"]
tree = ast.parse(open(os.path.join(K, "harness_v2_smoke_cell.py")).read())
keep = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.Import, ast.ImportFrom))
        or (isinstance(n, ast.Assign) and all(isinstance(t, ast.Name) and t.id.isupper() for t in n.targets)
            and not any(isinstance(x, ast.Call) for x in ast.walk(n.value)))]
ns = {"__name__": "rerunval"}
exec(compile(ast.Module(body=keep, type_ignores=[]), "cell", "exec"), ns)
tmp = tempfile.mkdtemp(prefix="rerunval_")
R = f"{tmp}/runs"
os.makedirs(f"{R}/final_state")
ns["RUNS_DIR"] = R
def err(rid, stage):
    json.dump({"run": rid, "stage": stage, "error": "x"}, open(f"{R}/{rid}.error.json", "w"))
res = {}
err("a__BASELINE_LSP__501", "index")                                  # the Kaggle case: tokenizer missing
res["index_error_only_rerun"] = ns["pre_loop_failure"]("a__BASELINE_LSP__501") == "index"
err("b__PRISM_GW_C__501", "loop")                                     # failed inside the loop: the model was called
res["loop_error_not_rerun"] = ns["pre_loop_failure"]("b__PRISM_GW_C__501") is None
err("c__PRISM_GW_C__501", "environment"); open(f"{R}/c__PRISM_GW_C__501.jsonl", "w").write("{}\n")
res["turn_log_present_not_rerun"] = ns["pre_loop_failure"]("c__PRISM_GW_C__501") is None
err("d__PRISM_GW_C__501", "index"); os.makedirs(f"{R}/attempts/d__PRISM_GW_C__501.1")
res["already_rerun_once_not_rerun"] = ns["pre_loop_failure"]("d__PRISM_GW_C__501") is None
err("e__PRISM_GW_C__501", "scoring")
res["scoring_error_not_rerun"] = ns["pre_loop_failure"]("e__PRISM_GW_C__501") is None
err("f__PRISM_GW_C__501", "index"); open(f"{R}/final_state/f__PRISM_GW_C__501.env.json", "w").write("{}")
res["final_state_present_not_rerun"] = ns["pre_loop_failure"]("f__PRISM_GW_C__501") is None
res["no_output_none"] = ns["pre_loop_failure"]("g__PRISM_GW_C__501") is None
res["pre_loop_stages"] = list(ns["PRE_LOOP_STAGES"]) == ["start state", "environment", "index", "injection", "snapshot", "gateway"]
print(json.dumps(res, indent=1))
shutil.rmtree(tmp)
sys.exit(0 if all(res.values()) else 1)
