"""Pilot B selection (docs/r4/POST_EDIT_DELTA_OFFLINE_PLAN.md, section 7), fixed before any replay.

    python -I select_pilot.py SCE_DIR > pilot_runs.json

Per (family, arm): unresolved runs first by run id (at most 2), then resolved runs by run id, to 3 per cell.
Resolution status is the frozen primary's (`failure_attribution.json` mirrors it).
"""
import collections, json, os, sys

SCE = sys.argv[1]
runs = json.load(open(os.path.join(SCE, "reports/r4/retrospective_audit/failure_attribution.json")))["runs"]
cells = collections.defaultdict(lambda: {"unresolved": [], "resolved": []})
for r in runs:
    cells[(r["family"], r["arm"])]["resolved" if r["resolved"] else "unresolved"].append(r["run"])
out, notes = [], []
for (fam, arm), c in sorted(cells.items()):
    un, re_ = sorted(c["unresolved"]), sorted(c["resolved"])
    pick = un[:2] + re_[:3 - len(un[:2])]
    if len(un) < 2:
        notes.append(f"{fam}/{arm}: only {len(un)} unresolved; filled with resolved")
    out += [{"run": r, "family": fam, "arm": arm, "resolved": r in re_} for r in pick]
json.dump({"rule": "per (family, arm): unresolved by run id up to 2, then resolved by run id, 3 per cell",
           "runs": out, "notes": notes}, sys.stdout, indent=1)
