"""The menu study's wave 1 checkpoint (docs/r4/main_menu/PLAN.md section 4.2): shards 1-2, seed 901, 60 runs.
Written and committed before any run. Descriptive: it decides nothing about the study's verdict, only whether
wave 2 is generated (the user decides, on this summary).

    python -B docs/r4/main_menu/wave1_check.py [--out reports/r4/menu_main_wave1/wave1_check.json]

Checks (each PASS / FAIL, with the numbers):
1. health, per shard (the cells' own rule): infrastructure deaths <= 2 and parse errors < 2% of turns;
2. completeness and crashes: 60 runs scored, none exited with an error on its last attempt (`pilot_runs.jsonl`), no
   STOPPED.json; PRISM_GW_M with 0 crashed runs;
3. PRISM_GW_M's budget against the offline replay: tokens per turn (all tokens a run used over its turns, pooled)
   within 15% of the replay's 7,085 (amendment 1; first pin 6,998), and 0 cut tool outputs (`outputs_cut`, and `prism_change_context` answers with
   `output_cut` in the turn log);
4. p3-hidden-07, seed 901, both arms: the grader's text-place check ran (`score.text_places_check`), naming the 6
   required places;
and, descriptive only: solved runs per arm and per family, run endings, tokens per run, and PRISM_GW_M's tool calls.

Amendment 1 (docs/r4/main_menu/AMENDMENT_1.md): the wave is re-run on the second pin into `menu_main_p2_shard1..2`
(`--stage`; the first pin's runs, `menu_main_shard1..2`, are a pilot). Added, descriptive (the hypothesis it informs
is the user's to decide): **pointer follow-through** - of the `file:line` pointers PRISM gave the model (outline
parts of `prism_read_code`, text mentions of `prism_find_references`, and the live worklist's text-mention section),
how many it then read (`read_file` with an overlapping range, or `prism_read_code` on a line in it), and how many it
edited without reading first or left untouched. Per pointer kind, per run, and in total.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "src")]
from harness.experiments.r4 import rebaseline_report as RR  # noqa: E402

PLAN = os.path.join(HERE, "plan.json")
SHARDS = (1, 2)
ARMS = ("BASELINE_LSP", "PRISM_GW_M")
REPLAY_TOKENS_PER_TURN = 7085          # AMENDMENT_1.md section 3, server scale, loop breaker included (first pin: 6998)
TOLERANCE = 0.15
TEXT_TASK, TEXT_PLACES = "p3-hidden-07", 6


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "reports", "r4", "menu_main_wave1", "wave1_check.json"))
    ap.add_argument("--results", default=os.path.join(ROOT, "reports", "r4"))
    ap.add_argument("--stage", default="menu_main_p2", help="the results folders' prefix (first pin: menu_main)")
    a = ap.parse_args(argv)
    plan = json.load(open(PLAN))
    tasks = {t["id"]: t for t in json.load(open(os.path.join(ROOT, plan["tasks_file"])))["tasks"]}
    dirs = {k: os.path.join(a.results, f"{a.stage}_shard{k}") for k in SHARDS}
    checks, rows = {}, []

    health = {}
    for k, d in dirs.items():
        ok, info = RR.health(d, os.path.join(ROOT, plan["tasks_file"]), [901]) if os.path.isdir(d) else (False, {})
        health[k] = info
        rows += RR.load_runs(d, tasks, [901]) if os.path.isdir(d) else []
    checks["1_health"] = {"pass": all(h.get("continue") for h in health.values()) and len(health) == 2,
                          "per_shard": health}

    planned = {tuple(x) for k in SHARDS for x in plan["shards"][str(k)]}
    seen = {(r["task"], r["seed"], r["arm"]) for r in rows}
    last_rc = {}
    for d in dirs.values():
        p = os.path.join(d, "pilot_runs.jsonl")
        for ln in open(p) if os.path.exists(p) else []:
            rec = json.loads(ln)
            last_rc[rec["run"]] = rec["rc"]
    crashed = {arm: sorted(r for r, rc in last_rc.items() if rc and f"__{arm}__" in r) for arm in ARMS}
    stopped = [k for k, d in dirs.items() if os.path.exists(os.path.join(d, "STOPPED.json"))]
    infra = {arm: sorted(r["run"] for r in rows if r["arm"] == arm and r["infra"]) for arm in ARMS}
    checks["2_complete_no_crashes"] = {
        "pass": seen == planned and not stopped and not any(crashed.values()) and not infra["PRISM_GW_M"],
        "scored": len(seen & planned), "planned": len(planned), "missing": sorted(map(list, planned - seen)),
        "last_attempt_crashed": crashed, "infrastructure_deaths": infra, "stopped_shards": stopped}

    budget = {}
    for arm in ARMS:
        rs = [r for r in rows if r["arm"] == arm]
        ss = [json.load(open(r["path"])) for r in rs]
        turns = sum(s.get("turns") or 0 for s in ss)
        cc_cut = 0
        for r in rs:
            log = r["path"].replace(".score.json", ".jsonl")
            cc_cut += sum(1 for t in map(json.loads, open(log)) if t.get("tool") == "prism_change_context"
                          and t.get("output_cut")) if os.path.exists(log) else 0
        budget[arm] = {"runs": len(ss), "tokens_per_turn": round(sum(s.get("used_tokens") or 0 for s in ss) / turns)
                       if turns else None,
                       "tokens_per_run": round(st.mean(s.get("used_tokens") or 0 for s in ss)) if ss else None,
                       "outputs_cut": sum(s.get("outputs_cut") or 0 for s in ss), "change_context_cut": cc_cut}
    m = budget["PRISM_GW_M"]
    checks["3_budget_PRISM_GW_M"] = {
        "pass": bool(m["tokens_per_turn"]) and abs(m["tokens_per_turn"] / REPLAY_TOKENS_PER_TURN - 1) <= TOLERANCE
        and m["outputs_cut"] == 0 and m["change_context_cut"] == 0,
        "replay_tokens_per_turn": REPLAY_TOKENS_PER_TURN, "tolerance": TOLERANCE, "per_arm": budget}

    tp = {}
    required = (tasks[TEXT_TASK].get("text_places") or {}).get("required", [])
    for arm in ARMS:
        r = next((x for x in rows if x["task"] == TEXT_TASK and x["arm"] == arm), None)
        chk = r["score_doc"].get("text_places_check") if r else None
        tp[arm] = {"run": r and r["run"], "resolved": r and bool(r["score_doc"].get("resolved")), "check": chk,
                   "places_updated": TEXT_PLACES - len(chk["remaining"]) if chk else None}
    # the check must have run on both arms' final trees, against the task's 6 required places; whether the model
    # updated them is an outcome (descriptive), not a pass condition
    checks["4_text_places_p3_hidden_07"] = {
        "pass": len(required) == TEXT_PLACES and all(v["check"] is not None for v in tp.values()),
        "required_places": [f"{p['file']}:{p['line']}" for p in required], "per_arm": tp}

    desc = {}
    for arm in ARMS:
        rs = [r for r in rows if r["arm"] == arm]
        fam = collections.defaultdict(lambda: [0, 0])
        for r in rs:
            fam[r["family"]][0] += bool(r["score_doc"].get("resolved"))
            fam[r["family"]][1] += 1
        tools = collections.Counter()
        for r in rs:
            tools.update(r["tool_calls"])
        desc[arm] = {"resolved": sum(bool(r["score_doc"].get("resolved")) for r in rs), "runs": len(rs),
                     "by_family": {f: f"{v[0]}/{v[1]}" for f, v in sorted(fam.items())},
                     "endings": dict(collections.Counter(str(r["end"]) for r in rs)),
                     "tool_calls": dict(tools.most_common())}
    follow = follow_through([r for r in rows if r["arm"] == "PRISM_GW_M"])
    rep = {"wave": 1, "stage": a.stage, "shards": list(SHARDS), "seed": 901,
           "all_checks_pass": all(c["pass"] for c in checks.values()),
           "checks": checks, "descriptive": desc, "pointer_follow_through": follow}
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    json.dump(rep, open(a.out, "w"), indent=1, default=str)
    print(json.dumps({"all_checks_pass": rep["all_checks_pass"],
                      **{k: v["pass"] for k, v in checks.items()},
                      "resolved": {arm: f"{d['resolved']}/{d['runs']}" for arm, d in desc.items()},
                      "pointer_follow_through": follow["total"],
                      "outline_calls_followed": f"{follow['outline_calls']['followed']}/{follow['outline_calls']['calls']}",
                      "text_mentions_by_kind": follow["text_mentions_by_kind"]}, indent=1))
    return 0


_WL_TITLE = "Text mentions (not resolved by code graph"
_WL_LINE = re.compile(r"^  (\S+?):(\d+) \[")
_EDIT_AT = re.compile(r"^edited (\S+) at line (\d+): replaced (\d+) lines? with (\d+)")


def pointers_of(turns: list[dict]) -> list[dict]:
    """Each `file:line` pointer PRISM gave, once, at the first turn it was given: {file, lo, hi, kind, turn}."""
    seen, out = set(), []
    for t in turns:
        given = [dict(p) for p in t.get("prism_pointers") or []]
        st_ = t.get("gateway_status") or ""
        if _WL_TITLE in st_:
            for ln in st_.split(_WL_TITLE, 1)[1].splitlines()[1:]:
                m = _WL_LINE.match(ln)
                if not m:
                    break
                given.append({"file": m.group(1), "lo": int(m.group(2)), "hi": int(m.group(2)),
                              "kind": "worklist_text_mention"})
        for p in given:
            key = (p["file"], p["lo"], p["hi"])
            if key in seen:
                continue
            seen.add(key)
            out.append({**p, "turn": t["turn"]})
    return out


def _read_range(t: dict):
    """(file, lo, hi) a turn read, or None: `read_file` (start/end; the whole file by default), `prism_read_code` on
    `path:line` (that line) or on a path (the whole file)."""
    a = t.get("args") or {}
    if t.get("tool") == "read_file" and a.get("path"):
        f = str(a["path"]).replace("\\", "/").removeprefix("./")
        return f, int(a.get("start") or 1), int(a["end"]) if a.get("end") else 10 ** 9
    if t.get("tool") == "prism_read_code":
        tg = str(a.get("target") or a.get("symbol") or "").strip("`")
        path, _, line = tg.rpartition(":")
        if path and line.isdigit():
            return path.removeprefix("./"), int(line), int(line)
        if "/" in tg or tg.endswith(".py"):
            return tg.removeprefix("./"), 1, 10 ** 9
    return None


def follow_through(rows: list[dict]) -> dict:
    """Per pointer kind and in total: pointers given; then read (`read_file` overlapping its lines, or
    `prism_read_code` on a line in it, at a later turn), edited without being read first (an applied edit whose line
    range overlaps it), or neither. Lines are compared as given; edits that shift lines are not tracked."""
    by_kind: dict = collections.defaultdict(lambda: collections.Counter())
    per_run = {}
    for r in rows:
        log = r["path"].replace(".score.json", ".jsonl")
        turns = [json.loads(x) for x in open(log)] if os.path.exists(log) else []
        ptrs = pointers_of(turns)
        c = collections.Counter()
        for p in ptrs:
            later = [t for t in turns if t["turn"] > p["turn"]]
            read_by = None
            for t in later:
                rr = _read_range(t)
                if rr and rr[0] == p["file"] and rr[1] <= p["hi"] and rr[2] >= p["lo"]:
                    read_by = t["tool"]
                    break
            edited = False
            for t in later:
                m = _EDIT_AT.match(str(t.get("output_head") or ""))
                if t.get("tool") == "edit_file" and m and m.group(1) == p["file"]:
                    a, n = int(m.group(2)), int(m.group(3))
                    if a <= p["hi"] and a + n - 1 >= p["lo"]:
                        edited = True
                        break
            outcome = (f"read_by_{read_by}" if read_by else "edited_without_reading" if edited else "not_followed")
            for k in (p["kind"], "total"):
                by_kind[k]["given"] += 1
                by_kind[k][outcome] += 1
            c["given"] += 1
            c[outcome] += 1
        if c:
            per_run[r["run"]] = dict(c)

    def shares(cn):
        g = cn["given"] or 1
        read = sum(v for k, v in cn.items() if k.startswith("read_by_"))
        return {**dict(cn), "read_share": round(read / g, 3),
                "followed_share": round((read + cn["edited_without_reading"]) / g, 3)}
    return {"total": shares(by_kind["total"]), "by_kind": {k: shares(v) for k, v in by_kind.items() if k != "total"},
            "runs_given_pointers": len(per_run), "per_run": per_run, "outline_calls": outline_calls(rows),
            "text_mentions_by_kind": mentions_by_kind(rows)}


_OUTLINE_HEAD = re.compile(r"^(\S+?):(\d+)-(\d+) \(.*too long to show whole")


def outline_calls(rows: list[dict]) -> dict:
    """Added after the second wave 1 (the per-pointer share undercounts an outline: it lists up to 40 parts and the
    model needs one, and a read of the definition's own header lines matches no listed part). Per `prism_read_code`
    answer that was an outline: followed when a later turn reads (`read_file` / `prism_read_code`) or edits any line of
    the outlined definition (its range from the answer's first line), and after how many turns."""
    calls = []
    for r in rows:
        log = r["path"].replace(".score.json", ".jsonl")
        turns = [json.loads(x) for x in open(log)] if os.path.exists(log) else []
        for t in turns:
            m = _OUTLINE_HEAD.match(str(t.get("output_head") or "")) if t.get("tool") == "prism_read_code" else None
            if not m:
                continue
            f, lo, hi = m.group(1), int(m.group(2)), int(m.group(3))
            how = None
            for u in turns:
                if u["turn"] <= t["turn"]:
                    continue
                rr = _read_range(u)
                e = _EDIT_AT.match(str(u.get("output_head") or "")) if u.get("tool") == "edit_file" else None
                if rr and rr[0] == f and rr[1] <= hi and rr[2] >= lo:
                    how = {"by": u["tool"], "after_turns": u["turn"] - t["turn"]}
                elif e and e.group(1) == f and lo <= int(e.group(2)) <= hi:
                    how = {"by": "edit_file", "after_turns": u["turn"] - t["turn"]}
                if how:
                    break
            calls.append({"run": r["run"], "turn": t["turn"], "outline": f"{f}:{lo}-{hi}",
                          "parts": len(t.get("prism_pointers") or []), "followed": how})
    n = len(calls)
    return {"calls": n, "followed": sum(1 for c in calls if c["followed"]),
            "followed_within_2_turns": sum(1 for c in calls if c["followed"] and c["followed"]["after_turns"] <= 2),
            "per_call": calls}


def mentions_by_kind(rows: list[dict]) -> dict:
    """Text mentions given (from the live worklist's section, which names each one's kind), by kind: read, edited
    (without reading first), or neither. Docs are optional in the task prompts; templates, strings and stubs are not."""
    out: dict = collections.defaultdict(collections.Counter)
    for r in rows:
        log = r["path"].replace(".score.json", ".jsonl")
        turns = [json.loads(x) for x in open(log)] if os.path.exists(log) else []
        kind = {}
        for t in turns:
            st_ = t.get("gateway_status") or ""
            if _WL_TITLE in st_:
                for ln in st_.split(_WL_TITLE, 1)[1].splitlines()[1:]:
                    m = re.match(r"^  (\S+?:\d+) \[([^\]]+)\]", ln)
                    if not m:
                        break
                    kind.setdefault(m.group(1), m.group(2))
        for p in pointers_of(turns):
            if p["kind"] == "outline":
                continue
            k = kind.get(f"{p['file']}:{p['lo']}", "not in the worklist")
            later = [t for t in turns if t["turn"] > p["turn"]]
            o = "neither"
            for t in later:
                rr = _read_range(t)
                if rr and rr[0] == p["file"] and rr[1] <= p["hi"] and rr[2] >= p["lo"]:
                    o = "read"
                    break
            if o == "neither":
                for t in later:
                    e = _EDIT_AT.match(str(t.get("output_head") or "")) if t.get("tool") == "edit_file" else None
                    if e and e.group(1) == p["file"] and int(e.group(2)) <= p["hi"] and \
                            int(e.group(2)) + int(e.group(3)) - 1 >= p["lo"]:
                        o = "edited"
                        break
            out[k][o] += 1
            out[k]["given"] += 1
    return {k: dict(v) for k, v in out.items()}


if __name__ == "__main__":
    sys.exit(main())
