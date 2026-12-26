"""Offline replay check for the PRISM_GW_M arm (docs/r4/MENU_REPLAY.md). No model, no GPU.

    python -B docs/r4/output_audit/replay_menu.py CLONES_DIR OUT_DIR --arm PRISM_GW_M|PRISM_GW_C [--jobs N] [RUN ...]

Each logged PRISM_GW_C run of the V3 main study is replayed through the harness's own `run_task`, with the study's
flags, `record_full=True` and a scripted model that returns the recorded replies:
- `--arm PRISM_GW_C`: the replies unchanged (the old outputs; the reference for the same measurement);
- `--arm PRISM_GW_M`: each recorded call mapped onto the 3-tool menu (`prism_read` -> `read_file`, `prism_search` ->
  `grep`, `prism_digest` / `prism_blast_radius` -> `prism_change_context`, `prism_read_code(symbol)` ->
  `prism_read_code(target)`); every other call (edits included) as recorded.
So the agent's *actions* are held fixed and only what PRISM shows changes: the replay measures the new outputs' cost
and content, not a change of behaviour (that needs model runs).

Not rebuilt offline: the test environment. `run_tests` answers with the recorded answer's logged head, and the done
gate with its recorded verdict (the same in both arms). The loop breaker's extra samples are not redrawn (the scripted
model returns the recorded accepted reply).

Per turn, the prompt is measured as the model received it: `mistral_raw.render` of the messages with the arm's tool
schemas (the `[AVAILABLE_TOOLS]` block included), counted with the harness tokenizer.
"""
import glob, json, os, re, sys, tempfile
from multiprocessing import Pool

SCE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path[:0] = [SCE, os.path.join(SCE, "src")]
R4 = os.path.join(SCE, "reports", "r4")
TASKS = {t["id"]: t for t in json.load(open(os.path.join(SCE, "harness/experiments/r4/breadth/tasks.json")))["tasks"]}
TOKENIZER = os.environ.get("R3_TOKENIZER", "/home/user/models/qwen2-tokenizer/tokenizer.json")


def map_call(tool, args, arm):
    if arm != "PRISM_GW_M" or not isinstance(args, dict):
        return tool, args
    if tool == "prism_read":
        return "read_file", {k: v for k, v in args.items() if k in ("path", "start", "end")}
    if tool == "prism_search":
        return "grep", {k: v for k, v in args.items() if k in ("pattern", "path")}
    if tool == "prism_digest":
        syms = args.get("symbols") or [""]
        return "prism_change_context", {"symbol": syms[0] if isinstance(syms, list) and syms else str(syms)}
    if tool in ("prism_blast_radius", "prism_new_function_context", "prism_ask"):
        return "prism_change_context", {"symbol": args.get("symbol") or args.get("name") or args.get("question")}
    if tool == "prism_read_code":
        return tool, {"target": args.get("symbol", args.get("target"))}
    return tool, args


class Scripted:
    def __init__(self, recs, arm):
        from harness.experiments.r3.loop import parse_call
        self.replies, self.i, self.last = [], 0, None
        for r in recs:
            text = r["reply"]
            call = parse_call(text)
            if call is not None:
                tool, args = map_call(call[0], call[1], arm)
                if (tool, args) != call:
                    text = json.dumps({"tool": tool, "args": args})
            self.replies.append((text, r["answer_tokens"], r.get("done_reason")))

    def __call__(self, messages, seed, temperature=None, exclude_tools=None):
        if temperature is not None and self.last is not None:     # a loop-breaker draw: the accepted reply again
            text, ans, dr = self.last
        else:
            if self.i >= len(self.replies):
                raise RuntimeError("end of the recorded replies")
            text, ans, dr = self.last = self.replies[self.i]
            self.i += 1
        return {"text": text, "prompt_tokens": 1, "answer_tokens": ans, "done_reason": dr, "seconds": 0.0}


class NoEnv:
    timeout_feedback = False

    def setup(self):
        pass

    def __getattr__(self, name):
        raise RuntimeError(f"no test environment in the replay ({name})")


def one(args):
    clones, out_root, run, arm = args
    from harness.experiments.r3 import runner, shared_tools
    from harness.experiments.r3.loop import native_tools
    from harness.experiments.r3.mistral_raw import render
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(TOKENIZER)
    n = lambda s: len(tok.encode(s).ids)
    src = glob.glob(os.path.join(R4, "v3_main_shard[1-6]", run + ".json"))[0]
    recs = [json.loads(x) for x in open(src[:-5] + ".jsonl")]
    task_id, _arm0, seed = run.split("__")
    task = TASKS[task_id]
    tests = [r.get("output_head", "") for r in recs if r.get("tool") == "run_tests"]
    gates = [r["gate"] for r in recs if r.get("gate")]
    shared_tools.make_env = lambda *a, **k: NoEnv()
    shared_tools.SharedTools._run_tests = lambda self, files=None: (tests.pop(0) if tests else "(no recorded answer)")
    real_gate = runner._gate

    def fake_gate(task_, work, env, start_tree):
        g = real_gate(task_, work, env, start_tree)
        if g is not None:
            g.check = lambda: ((gates[0]["accepted"], gates.pop(0)["message"]) if gates else (True, "accepted"))
        return g
    runner._gate = fake_gate
    out = os.path.join(out_root, arm)
    os.makedirs(out, exist_ok=True)
    new_id = f"{task_id}__{arm}__{seed}"
    for ext in (".json", ".jsonl", ".score.json"):
        if os.path.exists(os.path.join(out, new_id + ext)):
            os.remove(os.path.join(out, new_id + ext))
    cache = tempfile.mkdtemp(prefix="menu_cache_")
    err = None
    try:
        runner.run_task(task, arm, int(seed), os.path.join(clones, task["repo"]), out, cache, Scripted(recs, arm), 60,
                        score_run=False, ledger=True, record_full=True, hygiene=True, compact=True, feedback=True,
                        guards=True, edit_fix=True, gateway_families=True, harness_version=3)
    except Exception as exc:  # noqa: BLE001
        err = f"{type(exc).__name__}: {str(exc)[:200]}"
    tools = native_tools(arm, True, False)
    rows = []
    logp = os.path.join(out, new_id + ".jsonl")
    for r in (json.loads(x) for x in open(logp)) if os.path.exists(logp) else []:
        prompt = r.get("prompt") or []
        rendered = n(render(prompt, tools)) if prompt else 0
        gw_hist = sum(n(m["content"][m["content"].find("PRISM gateway:"):]) for m in prompt[2:-1]
                      if m["role"] == "user" and "PRISM gateway:" in m["content"])
        status = n(r["gateway_status"]) if r.get("gateway_status") else 0
        copies = sum(len(re.findall(r"PRISM gateway: \d+ of \d+ ", m["content"])) for m in prompt if m["role"] == "user")
        rows.append({"turn": r["turn"], "tool": r.get("tool"), "prompt": rendered, "answer": r["answer_tokens"],
                     "output": r.get("output_tokens"), "cut": bool(r.get("output_cut")), "gateway_history": gw_hist,
                     "gateway_status": status, "worklist_copies": copies})
        # keep the full prompt only for the record of the run's last turn (disk)
    for p in (logp,):
        if os.path.exists(p):                     # drop the full prompts from the stored log, keep the rest
            keep = []
            for x in open(p):
                r = json.loads(x)
                r.pop("prompt", None)
                keep.append(json.dumps(r))
            open(p, "w").write("\n".join(keep) + "\n")
    logged = sum(r["prompt_tokens"] for r in recs[: len(rows)])
    res = {"run": run, "arm": arm, "task": task_id, "family": task["family"], "turns_logged": len(recs),
           "turns_replayed": len(rows), "error": err, "logged_prompt_tokens": logged, "rows": rows}
    with open(os.path.join(out, new_id + ".replay.json"), "w") as fh:
        json.dump(res, fh)
    return run, arm, len(rows), len(recs), err


def main():
    a = sys.argv[1:]
    clones, out_root = a[0], a[1]
    arm = a[a.index("--arm") + 1]
    jobs = int(a[a.index("--jobs") + 1]) if "--jobs" in a else 1
    rest = [x for i, x in enumerate(a[2:], 2) if not x.startswith("--") and a[i - 1] not in ("--arm", "--jobs")]
    runs = rest or sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(R4, "v3_main_shard[1-6]",
                                                                                     "*__PRISM_GW_C__*.json"))
                          if not p.endswith(".score.json"))
    with Pool(jobs, maxtasksperchild=1) as pool:
        for run, arm_, got, want, err in pool.imap_unordered(one, [(clones, out_root, r, arm) for r in runs]):
            print(f"{run} {arm_}: {got}/{want} turns" + (f" ({err})" if err else ""), flush=True)


if __name__ == "__main__":
    main()
