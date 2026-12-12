"""Read-only audit (docs/r4/OUTPUT_AUDIT.md): where each arm's tokens go, from the main study's turn logs.

    python -B docs/r4/output_audit/token_budget.py > reports/r4/output_audit/token_budget.json

A run's tokens (`used_tokens`) are, exactly: the prompt of every turn + the answers + the loop breaker's extra samples.
Every turn's prompt re-sends the whole conversation, so the prompt of turn t is split into:
  - fixed: the system prompt (with the tool docs) and the task (turn 1's prompt, which has no history);
  - ledger: the progress ledger appended to the newest message (`rec["ledger"]`, tokenised);
  - history: everything else = earlier replies and tool outputs, as compaction and the window rule left them.
The logs keep only the first 300 characters of each output, so the history of a turn is shared out over the earlier
outputs in proportion to the size each one had then (an estimate): full size for the newest 6 outputs and for reference
lists (kept whole by compaction), and min(size, OLD) for older ones (compaction keeps a one-line or 12-line summary).
Within an output, the gateway's text (`chars` of the turn's gateway interventions) is split off at the output's own
characters-per-token ratio, measured on its logged head.
"""
import glob, json, os, sys
from collections import defaultdict

SCE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
R4 = os.path.join(SCE, "reports", "r4")
TASKS = {t["id"]: t for t in json.load(open(os.path.join(SCE, "harness/experiments/r4/breadth/tasks.json")))["tasks"]}
KEEP_RECENT, OLD = 6, 150
WHOLE = ("find_references", "prism_find_references")
try:
    from tokenizers import Tokenizer
    TOK = Tokenizer.from_file(os.environ.get("R3_TOKENIZER", "/home/user/models/qwen2-tokenizer/tokenizer.json"))
    ntok = lambda s: len(TOK.encode(s).ids)
except Exception:  # noqa: BLE001
    ntok = lambda s: len(s) // 4


def kind(r):
    if r.get("loop_refused"):
        return "harness: loop refusal"
    if r.get("gateway_blocked"):
        return "gateway: blocked call"
    t = r.get("tool")
    return t or "parse error"


def one(score_path):
    s = json.load(open(score_path))
    base = score_path[: -len(".score.json")]
    summ = json.load(open(base + ".json"))
    L = [json.loads(x) for x in open(base + ".jsonl")]
    fixed = L[0]["prompt_tokens"] if L else 0
    out = defaultdict(float)
    items = []                     # (tool-kind, own tokens, gateway tokens, reply tokens, turn index)
    for i, r in enumerate(L):
        led = ntok(r["ledger"]) if r.get("ledger") else 0
        hist = max(0, r["prompt_tokens"] - fixed - led)
        out["prompt: fixed (system, tools, task)"] += min(fixed, r["prompt_tokens"])
        out["prompt: progress ledger"] += led
        # share the history over the items present, by their size at this turn
        tool_idx = [j for j, it in enumerate(items) if it[0] != "parse error"]
        recent = set(tool_idx[-KEEP_RECENT:])
        w = []
        for j, (k, own, gw, rep, _) in enumerate(items):
            full = own + gw
            size = full if (j in recent or k in WHOLE) else min(full, OLD)
            w.append((k, own / full * size if full else 0, gw / full * size if full else 0, rep))
        tot = sum(a + b + c for _, a, b, c in w)
        if tot and hist:
            f = hist / tot
            for k, a, b, c in w:
                out[f"history: {k}"] += a * f
                out["history: gateway text"] += b * f
                out["history: model replies"] += c * f
        out["answers"] += r["answer_tokens"]
        o = r.get("output_tokens") or 0
        gwc = sum(x.get("chars") or 0 for x in r.get("gateway") or [])
        head = r.get("output_head") or ""
        cpt = (len(head) / max(1, ntok(head))) if head else 3.5
        gw = min(o, gwc / cpt) if not r.get("gateway_blocked") else o
        items.append((kind(r), o - gw, gw if not r.get("gateway_blocked") else 0,
                      ntok(r.get("reply") or "") if r.get("reply") else r["answer_tokens"], i))
        if r.get("gateway_blocked"):
            items[-1] = ("gateway: blocked call", 0, o, items[-1][3], i)
        out[f"new output: {kind(r)}"] += o - (gw if not r.get("gateway_blocked") else 0)
        if gw:
            out["new output: gateway text"] += gw
    out["loop breaker extra samples"] = summ.get("v3_extra_prompt_tokens", 0) + summ.get("v3_extra_answer_tokens", 0)
    check = sum(r["prompt_tokens"] + r["answer_tokens"] for r in L) + out["loop breaker extra samples"]
    return {"run": summ["run"], "task": s["task"], "arm": s["version"], "family": TASKS[s["task"]]["family"],
            "turns": summ["turns"], "used": summ["used_tokens"], "check": check, "parts": dict(out)}


def main():
    rows = [one(p) for p in sorted(glob.glob(os.path.join(R4, "v3_main_shard[1-6]", "*.score.json")))]
    bad = [r["run"] for r in rows if r["used"] != r["check"]]
    agg = {}
    for scope in ("all", "rename_hidden", "signature", "move", "delete"):
        agg[scope] = {}
        for arm in ("BASELINE_LSP", "PRISM_GW_C"):
            rs = [r for r in rows if r["arm"] == arm and (scope == "all" or r["family"] == scope)]
            turns, used = sum(r["turns"] for r in rs), sum(r["used"] for r in rs)
            parts = defaultdict(float)
            for r in rs:
                for k, v in r["parts"].items():
                    if not k.startswith("new output"):
                        parts[k] += v
            new = defaultdict(float)
            for r in rs:
                for k, v in r["parts"].items():
                    if k.startswith("new output"):
                        new[k[len("new output: "):]] += v
            agg[scope][arm] = {
                "runs": len(rs), "turns": turns, "tokens": used, "tokens_per_turn": round(used / turns),
                "share_pct": {k: round(100 * v / used, 1) for k, v in sorted(parts.items(), key=lambda x: -x[1])},
                "per_turn": {k: round(v / turns) for k, v in sorted(parts.items(), key=lambda x: -x[1])},
                "new_output_tokens_per_call": {k: round(v / max(1, sum(1 for r in rs for _ in [0]))) for k, v in []},
                "new_output_total": {k: round(v) for k, v in sorted(new.items(), key=lambda x: -x[1])}}
    print(json.dumps({"reconcile_mismatches": bad, "aggregate": agg}, indent=1))


if __name__ == "__main__":
    main()
