"""Summarise the offline replay check (docs/r4/MENU_REPLAY.md) from `replay_menu.py`'s output.

    python -B docs/r4/output_audit/menu_report.py REPLAY_DIR > reports/r4/menu_replay/menu_report.json

Per arm (PRISM_GW_C replayed with its own outputs, PRISM_GW_M with the 3-tool menu), over the runs both arms
replayed to the end:
- tokens per turn: the rendered prompt (`mistral_raw.render` with the arm's tool schemas, harness tokenizer) plus the
  recorded answer; and the same scaled to the server's own counts with PRISM_GW_C's ratio (logged prompt tokens over
  its replayed prompt tokens, the same turns);
- the fixed part (turn 1's prompt), the gateway's text in the history, the live worklist, the most worklist copies
  in one prompt;
- `prism_change_context` answers cut at 4,000 tokens;
- by family.
The loop breaker's extra samples are not replayed (the logged figure is added back, unchanged, where said).
"""
import glob, json, os, statistics as st, sys
from collections import defaultdict

SCE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
R4 = os.path.join(SCE, "reports", "r4")
ARMS = ("PRISM_GW_C", "PRISM_GW_M")


def load(d):
    out = {}
    for arm in ARMS:
        for p in glob.glob(os.path.join(d, arm, "*.replay.json")):
            r = json.load(open(p))
            out[(r["run"], arm)] = r
    return out


def logged_extra(run):
    s = json.load(open(glob.glob(os.path.join(R4, "v3_main_shard[1-6]", run + ".json"))[0]))
    return s.get("v3_extra_prompt_tokens", 0) + s.get("v3_extra_answer_tokens", 0), s["used_tokens"], s["turns"]


def fidelity(d, run):
    """Turns of the PRISM_GW_C replay whose prompt is byte-identical to the logged one, up to the first run_tests or
    done-gate answer (the parts not rebuilt offline)."""
    orig = [json.loads(x) for x in open(glob.glob(os.path.join(R4, "v3_main_shard[1-6]", run + ".jsonl"))[0])]
    task, _a, seed = run.split("__")
    p = os.path.join(d, "PRISM_GW_C", f"{task}__PRISM_GW_C__{seed}.jsonl")
    if not os.path.exists(p):
        return None
    rep = [json.loads(x) for x in open(p)]
    same = upto = 0
    for a, b in zip(orig, rep):
        upto += 1
        same += a.get("prompt_sha") == b.get("prompt_sha")
        if a.get("tool") == "run_tests" or a.get("gate"):
            break
    return same, upto


def main():
    d = sys.argv[1]
    data = load(d)
    runs = sorted({r for r, _a in data})
    full = [r for r in runs if all((r, a) in data and not data[(r, a)]["error"]
                                   and data[(r, a)]["turns_replayed"] == data[(r, a)]["turns_logged"] for a in ARMS)]
    res = {"runs_replayed": {a: sum(1 for r in runs if (r, a) in data) for a in ARMS},
           "runs_complete_in_both": len(full),
           "incomplete": {f"{r} {a}": (data[(r, a)]["error"], data[(r, a)]["turns_replayed"], data[(r, a)]["turns_logged"])
                          for r in runs for a in ARMS if (r, a) in data and r not in full}}
    fid = [fidelity(d, r) for r in full]
    fid = [x for x in fid if x]
    res["fidelity_PRISM_GW_C"] = {"turns_identical": sum(x[0] for x in fid), "turns_compared": sum(x[1] for x in fid),
                                  "note": "prompts byte-identical to the Kaggle log, up to each run's first run_tests "
                                          "or done-gate answer"}
    logged = {r: sum(json.loads(x)["prompt_tokens"] for x in open(glob.glob(os.path.join(
        R4, "v3_main_shard[1-6]", r + ".jsonl"))[0])) for r in full}
    rep_c = {r: sum(x["prompt"] for x in data[(r, "PRISM_GW_C")]["rows"]) for r in full}
    ratio = sum(logged.values()) / max(1, sum(rep_c.values()))
    res["server_over_replay_ratio"] = round(ratio, 4)
    fam_of = {r: data[(r, ARMS[0])]["family"] for r in full}

    def block(rs, arm):
        rows = [x for r in rs for x in data[(r, arm)]["rows"]]
        turns = len(rows)
        prompt, ans = sum(x["prompt"] for x in rows), sum(x["answer"] for x in rows)
        extra = sum(logged_extra(r)[0] for r in rs)
        cc = [x for x in rows if x["tool"] == "prism_change_context"]
        return {"runs": len(rs), "turns": turns,
                "tokens_per_turn_replayed": round((prompt + ans) / turns),
                "tokens_per_turn_server_scale": round((prompt * ratio + ans) / turns),
                "tokens_per_turn_server_scale_with_loop_breaker": round((prompt * ratio + ans + extra) / turns),
                "fixed_turn1_prompt": round(st.mean(data[(r, arm)]["rows"][0]["prompt"] for r in rs)),
                "gateway_history_per_turn": round(sum(x["gateway_history"] for x in rows) / turns),
                "live_worklist_per_turn": round(sum(x["gateway_status"] for x in rows) / turns),
                "max_worklist_copies_in_one_prompt": max((x["worklist_copies"] for x in rows), default=0),
                "mean_worklist_copies": round(sum(x["worklist_copies"] for x in rows) / turns, 2),
                "change_context_calls": len(cc), "change_context_cut": sum(x["cut"] for x in cc),
                "change_context_mean_tokens": round(st.mean(x["output"] for x in cc)) if cc else None,
                "outputs_cut_any_tool": sum(x["cut"] for x in rows)}
    res["all"] = {a: block(full, a) for a in ARMS}
    res["by_family"] = {f: {a: block([r for r in full if fam_of[r] == f], a) for a in ARMS}
                        for f in sorted(set(fam_of.values()))}
    old = [logged_extra(r) for r in full]
    res["logged_PRISM_GW_C"] = {"tokens_per_turn": round(sum(x[1] for x in old) / sum(x[2] for x in old)),
                                "note": "the Kaggle runs' own count, loop-breaker samples included"}
    res["logged_BASELINE_LSP_tokens_per_turn"] = 5651
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
