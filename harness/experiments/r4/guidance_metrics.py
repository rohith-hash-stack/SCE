"""R6: one measurement standard for gateway (and harness) messages, computed offline from existing run logs.

    python -B -m harness.experiments.r4.guidance_metrics RUN_DIR [RUN_DIR ...] [--out FILE]

Every message is measured the same way, over the `WINDOW` calls after the call it was attached to
(`docs/R1_R7_IMPLEMENTATION.md`, R6):

| level | yes when | not computable (`None`) when |
|---|---|---|
| L1 next action new | the next call is answered (not a refused repeat) and differs from the message's call and the 3 calls before it | there is no next call |
| L2 state changed | an edit is applied (not blocked, answered "edited"/"created") | there is no next call |
| L3 pending decreased | the gateway's pending count recorded in the window is below the count at the message | the message had no pending count, or it was 0 |
| L4 validation improved | a test run in the window fails fewer tests than the last test run before the message | no earlier test run, or no test run in the window |
| L5 run resolved | context only: the run's outcome, never attributed to one message | no score |

Rules: a message on the run's last turn is not computable at any level (no action could follow it), so "prevented"
can never be credited to it; a block is never a success just because it was not overridden; an edit that is applied
counts for L2, but only a pending decrease counts for L3. The gateway's own outcome is kept as `legacy_outcome` for
comparison with earlier reports. L3 uses the gateway's own record: pending changes only through applied edits to
Python files, and the gateway records the pending count after every such edit (its `worklist`), so a window without an
applied edit has an unchanged count.

Nothing here changes a gateway or a run: it reads `<run>.jsonl` (turn log) and `<run>.score.json` (gateway log, score).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from collections import defaultdict

WINDOW = 3
LEVELS = ("L1_next_action_new", "L2_state_changed", "L3_pending_decreased", "L4_validation_improved")
_COUNTS = re.compile(r"(\d+) passed, (\d+) failed")


def call_key(rec: dict) -> str:
    return f"{rec.get('tool')}|{json.dumps(rec.get('args') or {}, sort_keys=True, default=str)}"


def failing(output_head: str) -> int | None:
    m = _COUNTS.findall(output_head or "")
    return sum(int(b) for _a, b in m) if m else None


def applied_edit(rec: dict) -> bool:
    return (rec.get("tool") in ("edit_file", "edit_lines") and not rec.get("gateway_blocked")
            and not rec.get("loop_refused") and str(rec.get("output_head", "")).startswith(("edited", "created")))


def measure_run(turns: list[dict], interventions: list[dict], resolved: bool | None = None,
                window: int = WINDOW) -> list[dict]:
    """One record per intervention: its type, turn, the four levels (True / False / None) and L5 context."""
    turns = [t for t in turns if "tool" in t]
    by_turn = {t["turn"]: t for t in turns}
    last_turn = max(by_turn) if by_turn else 0
    pend = sorted((iv["turn"], iv["pending_at"]) for iv in interventions if iv.get("pending_at") is not None)
    last_fail, before = None, {}
    for t in turns:
        before[t["turn"]] = last_fail
        if t.get("tool") == "run_tests" and not t.get("loop_refused"):
            f = failing(t.get("output_head", ""))
            last_fail = f if f is not None else last_fail
    out = []
    for iv in interventions:
        c = iv["turn"]
        rec = {"type": iv["type"], "turn": c, "legacy_outcome": iv.get("outcome"), "L5_run_resolved": resolved}
        win = [by_turn[c + j] for j in range(1, window + 1) if c + j in by_turn]
        if c >= last_turn or not win:
            rec.update({k: None for k in LEVELS}, not_computable="last turn: no action could follow")
            out.append(rec)
            continue
        recent = {call_key(by_turn[c - j]) for j in range(4) if c - j in by_turn}
        nxt = win[0]
        rec["L1_next_action_new"] = not nxt.get("loop_refused") and call_key(nxt) not in recent
        rec["L2_state_changed"] = any(applied_edit(w) for w in win)
        p0 = iv.get("pending_at")
        if not p0:
            rec["L3_pending_decreased"] = None
        else:
            later = [p for t, p in pend if c < t <= c + window]
            rec["L3_pending_decreased"] = bool(later) and min(later) < p0
        base = before.get(c)
        runs = [failing(w.get("output_head", "")) for w in win if w.get("tool") == "run_tests" and not w.get("loop_refused")]
        runs = [f for f in runs if f is not None]
        rec["L4_validation_improved"] = None if base is None or not runs else min(runs) < base
        rec["refused_repeat_in_window"] = any(w.get("loop_refused") for w in win)
        out.append(rec)
    return out


def summarise(records: list[dict]) -> dict:
    """Per message type: n, and for each level yes / computable; legacy outcomes; L5 context."""
    agg: dict[str, dict] = defaultdict(lambda: defaultdict(int))
    for r in records:
        a = agg[r["type"]]
        a["n"] += 1
        a[f"legacy_{r['legacy_outcome']}"] += 1
        for k in LEVELS:
            if r.get(k) is not None:
                a[f"{k}_computable"] += 1
                a[f"{k}_yes"] += bool(r[k])
        a["not_computable_last_turn"] += "not_computable" in r
        a["refused_repeat_in_window"] += bool(r.get("refused_repeat_in_window"))
        if r.get("L5_run_resolved") is not None:
            a["in_resolved_runs"] += bool(r["L5_run_resolved"])
    return {t: dict(sorted(v.items())) for t, v in sorted(agg.items())}


def measure_dir(run_dir: str) -> list[dict]:
    out = []
    for sp in sorted(glob.glob(os.path.join(run_dir, "*.score.json"))):
        with open(sp) as fh:
            score = json.load(fh)
        gw = (score.get("gateway") or {}).get("log") or []
        lp = sp[: -len(".score.json")] + ".jsonl"
        if not gw or not os.path.exists(lp):
            continue
        with open(lp) as fh:
            turns = [json.loads(ln) for ln in fh]
        resolved = (score.get("score") or {}).get("resolved")
        for r in measure_run(turns, gw, resolved):
            out.append({"run": score.get("run"), **r})
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    ap.add_argument("run_dirs", nargs="+")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    records = [r for d in a.run_dirs for r in measure_dir(d)]
    res = {"window": WINDOW, "messages": len(records), "by_type": summarise(records)}
    text = json.dumps(res, indent=1)
    if a.out:
        with open(a.out, "w") as fh:
            fh.write(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
