"""Second-stage classification of the replay's finding episodes (docs/r4/OFFLINE_R3_REPLAY.md). Read-only.

    python -B docs/r4/offline_r3/classify.py REPLAY.jsonl > docs/r4/offline_r3/classified.json

An episode is **on-target** when its free name is the task's own target (the name being renamed, removed or moved,
or its new name): the expected intermediate state of the task in progress, already tracked by the task statement and
(PRISM arm) the gateway's worklist. Otherwise it is **off-target**: a side effect of an edit on some other name. Each
is split as in analyse.py: transient short (gone within 5 turns), transient long, persistent (still there at the end).
Defect tasks and runs that fail replay fidelity are excluded.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyse import episodes, DEFECTS, SHORT  # noqa: E402
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
T = {t["id"]: t for t in json.load(open(os.path.join(ROOT, "harness/experiments/r4/breadth/tasks.json")))["tasks"]}


def target_names(t):
    d = t.get("derived") or {}
    s = {d.get(k) for k in ("name", "old", "new") if d.get(k)}
    if t.get("anchor"):
        s.add(t["anchor"].split("::")[-1].split(".")[-1])
    if t.get("must_be_absent"):
        s.add(t["must_be_absent"].split("::")[-1].split(".")[-1])
    return {x for x in s if x}


def main():
    rows = [json.loads(l) for l in open(sys.argv[1])]
    out, items = {}, []
    for r in rows:
        if not (r.get("final_ok") and r.get("start_ok")) or r["task"] in DEFECTS:
            continue
        lab = (f"v2_breadth {'BASELINE' if r['arm'] == 'BASELINE_LSP' else 'PRISM'}" if r["set"] == "v2_breadth"
               else r["set"])
        b = out.setdefault(lab, {"runs": 0, "unresolved": 0, "edits": 0})
        b["runs"] += 1
        b["unresolved"] += not r["resolved"]
        b["edits"] += len(r["edits"])
        tn = target_names(T[r["task"]])
        end = r["done_turns"][0] if r["done_turns"] else r["turns"]
        runflags = set()
        for x in episodes(r):
            side = "on" if x["key"][3] in tn else "off"
            life = "persistent" if x["persistent"] else ("short" if x["end"] - x["start"] <= SHORT else "long")
            k = f"{side}_{life}"
            b[k] = b.get(k, 0) + 1
            runflags.add(k)
            if side == "off" and (life != "short"):
                items.append({"set": lab, "run": r["run"], "resolved": r["resolved"], "life": life,
                              "kind": x["key"][0], "file": x["key"][1], "def": x["key"][2], "name": x["key"][3],
                              "before": x["key"][4], "now": x["key"][5], "first_turn": x["start"],
                              "gone_turn": x["end"], "first_done_or_end": end})
        for k in runflags:
            b["runs_" + k] = b.get("runs_" + k, 0) + 1
            if not r["resolved"]:
                b["unresolved_runs_" + k] = b.get("unresolved_runs_" + k, 0) + 1
    print(json.dumps({"by_set": out, "off_target_items": items}, indent=1))


if __name__ == "__main__":
    main()
