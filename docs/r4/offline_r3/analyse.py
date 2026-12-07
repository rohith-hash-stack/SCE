"""Analysis of the offline R3 replay (docs/r4/OFFLINE_R3_REPLAY.md). Read-only.

    python -B docs/r4/offline_r3/analyse.py REPLAY.jsonl > docs/r4/offline_r3/summary.json

A finding is (kind, file, definition, name, now). Per run, each finding's episode runs from the edit after which it
first appears to the edit after which it is gone (transient), or to the run's end (persistent).
- transient, gone within SHORT turns: mid-refactor noise (an intermediate state the agent resolved itself);
- transient, longer: a real problem the agent fixed later on its own (an earlier alert could have saved turns);
- persistent in an unresolved run: a candidate catch (relevance checked by hand in the report);
- persistent in a resolved run: a false positive at the end (the task passed with it).
"""
import json, statistics, sys
DEFECTS = {"bd-signature-07", "bd-delete-07"}
SHORT = 5


def episodes(r):
    eps, open_ = [], {}
    prev = set()
    for e in r["edits"]:
        cur = {tuple(f) for f in e["findings"]}
        for k in cur - prev:
            open_[k] = e["turn"]
        for k in prev - cur:
            eps.append({"key": k, "start": open_.pop(k), "end": e["turn"], "persistent": False})
        prev = cur
    for k, s in open_.items():
        eps.append({"key": k, "start": s, "end": None, "persistent": True})
    return eps


def main():
    rows = [json.loads(l) for l in open(sys.argv[1])]
    ok = [r for r in rows if r.get("final_ok") and r.get("start_ok") and not r.get("replay_error")]
    out = {"replayed": len(rows), "fidelity_ok": len(ok),
           "fidelity_failed": [r["run"] for r in rows if r not in ok]}
    by = {}
    cands = []
    secs = []
    for r in ok:
        if r["task"] in DEFECTS:
            continue
        lab = r["set"] + (" BASELINE" if r["arm"] == "BASELINE_LSP" else " PRISM") if r["set"] == "v2_breadth" else r["set"]
        b = by.setdefault(lab, {"runs": 0, "unresolved": 0, "edits_checked": 0, "edits_with_new_finding": 0,
                                "runs_any_finding": 0, "episodes": 0, "noise_short": 0, "late_selffix": 0,
                                "persistent_unresolved": 0, "persistent_resolved": 0,
                                "runs_persistent_unresolved": 0, "runs_persistent_resolved": 0,
                                "runs_noise_only": 0, "r3_fired_at_done_runs": 0, "parse_fail_edits": 0})
        b["runs"] += 1
        b["unresolved"] += not r["resolved"]
        b["edits_checked"] += len(r["edits"])
        b["parse_fail_edits"] += sum(e["parses"] is False for e in r["edits"])
        b["r3_fired_at_done_runs"] += bool(r["r3_fired_at_done"])
        secs += [e["seconds"] for e in r["edits"]]
        prev = set()
        for e in r["edits"]:
            cur = {tuple(f) for f in e["findings"]}
            b["edits_with_new_finding"] += bool(cur - prev)
            prev = cur
        eps = episodes(r)
        b["episodes"] += len(eps)
        b["runs_any_finding"] += bool(eps)
        short = [x for x in eps if not x["persistent"] and x["end"] - x["start"] <= SHORT]
        late = [x for x in eps if not x["persistent"] and x["end"] - x["start"] > SHORT]
        pers = [x for x in eps if x["persistent"]]
        b["noise_short"] += len(short)
        b["late_selffix"] += len(late)
        if r["resolved"]:
            b["persistent_resolved"] += len(pers)
            b["runs_persistent_resolved"] += bool(pers)
        else:
            b["persistent_unresolved"] += len(pers)
            b["runs_persistent_unresolved"] += bool(pers)
        b["runs_noise_only"] += bool(eps) and not pers and not late
        end = (r["done_turns"][0] if r["done_turns"] else r["turns"])
        for x in pers:
            if not r["resolved"]:
                cands.append({"run": r["run"], "set": lab, "finding": list(x["key"]), "first_turn": x["start"],
                              "first_done_or_end": end, "turns_earlier": end - x["start"],
                              "end": r["end"]})
        for x in late:
            cands.append({"run": r["run"], "set": lab, "late_selffix": list(x["key"]), "first_turn": x["start"],
                          "fixed_turn": x["end"], "resolved": r["resolved"]})
    out["by_set"] = by
    out["latency_s"] = {"edits": len(secs), "median": round(statistics.median(secs), 3),
                        "p95": round(sorted(secs)[int(0.95 * len(secs)) - 1], 3), "max": round(max(secs), 3),
                        "mean": round(statistics.mean(secs), 3)}
    out["details"] = cands
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
