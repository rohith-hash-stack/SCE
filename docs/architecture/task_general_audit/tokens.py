"""Per-turn prompt composition over the 180 confirmation runs (read-only)."""
import json, glob, os, sys, collections, statistics as st
sys.path[:0] = ["/home/user/SCE", "/home/user/SCE/src"]
from tokenizers import Tokenizer
from harness.experiments.r3.loop import system_prompt, native_tools
from harness.experiments.r3.mistral_raw import render
tok = Tokenizer.from_file("/home/user/models/qwen2-tokenizer/tokenizer.json")
n = lambda s: len(tok.encode(s).ids) if s else 0
T = {t["id"]: t for t in json.load(open("/home/user/SCE/harness/experiments/r4/breadth/tasks_v4.json"))["tasks"]}
out = {}
for arm in ("BASELINE_LSP", "PRISM_GW_N"):
    sysp, tools = system_prompt(arm, guards=True), native_tools(arm, True, False)
    schema = n(render([{"role": "system", "content": sysp}], tools)) - n(render([{"role": "system", "content": sysp}], []))
    sys_only = n(render([{"role": "system", "content": sysp}], []))
    agg = collections.defaultdict(float); turns = 0
    by_tool_out = collections.Counter(); by_tool_calls = collections.Counter()
    repeat_reads = 0; read_tokens = 0; reread_tokens = 0
    ratio = []
    per_run = []
    for f in sorted(glob.glob(f"/home/user/SCE/reports/r4/confirm_shard[1-6]/*__{arm}__*.jsonl")):
        L = [json.loads(l) for l in open(f)]
        task = T[os.path.basename(f).split("__")[0]]
        static = n(render([{"role": "system", "content": sysp}, {"role": "user", "content": task["prompt"]}], tools))
        seen_reads = {}
        cum_out = 0
        for i, x in enumerate(L):
            P = int(x.get("prompt_tokens") or 0)
            W = n(x.get("gateway_status") or "")
            Lg = n(x.get("ledger") or "") if i else 0
            if i == 0:
                ratio.append(P / static if static else 1)
            agg["prompt"] += P; agg["static"] += static; agg["status"] += W; agg["ledger"] += Lg
            agg["cum_outputs_injected"] += cum_out
            turns += 1
            ot = int(x.get("output_tokens") or 0)
            t = x.get("tool") or "?"
            by_tool_out[t] += ot; by_tool_calls[t] += 1
            cum_out += ot + int(x.get("answer_tokens") or 0)
            if t in ("read_file", "prism_read_code", "prism_change_context", "grep", "find_references", "prism_find_references"):
                k = (t, json.dumps(x.get("args"), sort_keys=True))
                read_tokens += ot
                if k in seen_reads and not (x.get("output_head") or "").startswith("not answered"):
                    reread_tokens += ot; repeat_reads += 1
                seen_reads[k] = 1
            gw = sum(len(json.dumps(g)) for g in x.get("gateway") or [])
        per_run.append(len(L))
    r = st.median(ratio)
    out[arm] = {"turns": turns, "schema_tokens": schema, "system_tokens": sys_only,
                "model_to_harness_token_ratio_turn1": round(r, 3),
                "per_turn_logged_prompt": round(agg["prompt"] / turns),
                "per_turn_static_harness": round(agg["static"] / turns),
                "per_turn_status_tail_harness": round(agg["status"] / turns),
                "per_turn_ledger_harness": round(agg["ledger"] / turns),
                "per_turn_history_est_model": round(agg["prompt"] / turns - r * (agg["static"] + agg["status"] + agg["ledger"]) / turns),
                "output_tokens_by_tool": dict(by_tool_out.most_common()), "calls_by_tool": dict(by_tool_calls.most_common()),
                "output_tokens_per_call": {t: round(by_tool_out[t] / by_tool_calls[t]) for t in by_tool_calls},
                "read_like_output_tokens": read_tokens, "exact_repeat_read_tokens": reread_tokens, "exact_repeat_reads": repeat_reads}
json.dump(out, open(sys.argv[1], "w"), indent=1)
for a, v in out.items():
    print(a, {k: v[k] for k in v if not isinstance(v[k], dict)})
    print("   out/call", v["output_tokens_per_call"])
    print("   out total", v["output_tokens_by_tool"])
