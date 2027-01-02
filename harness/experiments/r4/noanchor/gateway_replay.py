"""§16.20: replay a finished PRISM_GW_U run's tool calls through a fresh `UGateway` on the real PRISM index (CPU, no
model). Every lookup and edit of the turn log is replayed in order up to `until` (edits applied with the run's own
`SharedTools`, lookups answered by the run's tool layer); each `done` is asked of the gateway only (its block or not),
and, once the gateway lets it through, of the neutral gate's binding check (`DoneGate._binding_challenge`, no
environment needed). The model's later turns depended on what it was told, so a replay with `fixes=True` is exact up
to the first turn whose answer differs, and is reported per turn from there as "would".

    python -m harness.experiments.r4.noanchor.gateway_replay RUN.jsonl CLONE [--fixes] [--until N] [--pre-edit-start]
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile

from harness.experiments.r4.noanchor.ugateway import LOOKUP_TOOLS

EDITS = ("edit_file", "edit_lines")


def replay(log_path: str, clone: str, task: dict, fixes: bool, until: int | None = None,
           pre_edit_start: bool = False) -> dict:
    from harness.experiments.r3 import runner as R
    from harness.experiments.r3.shared_tools import SharedTools
    from harness.experiments.r3.working_index import WorkingIndex
    from harness.experiments.r4.done_gate import DoneGate
    from harness.experiments.r4.noanchor import arms as ARMS_MOD
    from harness.experiments.r4.noanchor.ugateway import UGateway
    from prism.gateway.static_guard import StaticGuard
    ARMS_MOD.install(v2=True)
    scratch = tempfile.mkdtemp(prefix="gwreplay_")
    work, shadow = os.path.join(scratch, "work"), os.path.join(scratch, "shadow")
    subprocess.run(["git", "-C", clone, "worktree", "add", "-q", "--detach", work, task["parent"]], check=True)
    rows, wi, layer = [], None, None
    try:
        wi = WorkingIndex(work, shadow, incremental=True, lazy_tags=True)
        start_tree = R.snapshot_tree(work)
        layer = ARMS_MOD.make_layer_class()(wi, R.TOKENIZER, lazy_install=True)
        shared = SharedTools(work, None, task.get("visible_tests", []), R.TOKENIZER, explicit=True, guards=True,
                             edit_fix=True, edit_feedback=True)
        layer.shared = shared
        layer.menu = layer.route_symbols = layer.honest_impact = layer.fanout_compact = True

        from harness.experiments.r4.noanchor.phase_b import start_text_reader
        gw = UGateway(work, layer.reference_places, static_guard=layer.static_check, fixes=fixes,
                      start_text=start_text_reader(work, start_tree) if fixes else None, pre_edit_start=pre_edit_start)
        layer.guard = StaticGuard(layer.wi.shadow, is_test=gw.base.is_test)
        layer.pre_gateway = gw.base
        gate = DoneGate(task, work, None, start_tree, binding=True)
        for line in open(log_path):
            e = json.loads(line)
            t, tool, args = e["turn"], e.get("tool"), e.get("args") or {}
            if until is not None and t > until:
                break
            if tool not in EDITS + LOOKUP_TOOLS + ("done",):
                continue
            d = gw.before(t, tool, args)
            row = {"turn": t, "tool": tool, "logged_blocked": bool(e.get("gateway_blocked")), "blocked": d.block}
            if tool == "done":
                if not d.block:
                    ch = gate._binding_challenge()
                    row["binding_challenge"] = (ch or "")[:200] or None
                gw.after(t, tool, args, d.message if d.block else "done", d.block)
            elif not d.block:
                out = shared.call(tool, **args) if tool in EDITS else layer.call(tool, **args)
                row["output_head"] = out[:80]
                gw.after(t, tool, args, out, False)
            else:
                gw.after(t, tool, args, d.message, True)
            row["events"] = [{k: v for k, v in x.items() if k in ("type", "target", "family", "qual", "status",
                                                                     "in_start", "blocks")}
                             for x in gw.new_interventions() if x.get("type") in (
                                 "tentative", "target_commit", "def_change", "target_drop", "target_unresolved",
                                 "blocked_done_cap", "block_done")]
            rows.append(row)
        return {"fixes": fixes, "rows": rows, "targets": [(x["q"], x["family"], x["turn"]) for x in gw.targets]}
    finally:
        if layer is not None:
            layer.close()
        if wi is not None:
            wi.close()
        subprocess.run(["git", "-C", clone, "worktree", "remove", "--force", work], capture_output=True)
        shutil.rmtree(scratch, ignore_errors=True)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("clone")
    ap.add_argument("--fixes", action="store_true")
    ap.add_argument("--until", type=int)
    ap.add_argument("--pre-edit-start", action="store_true", help="UGateway's Track B switch (ugateway module doc)")
    ap.add_argument("--out")
    a = ap.parse_args()
    from harness.experiments.r4.noanchor import sweep as SW
    from harness.experiments.r4.noanchor.phase_b import phase_b_tasks
    tid = os.path.basename(a.log).split("__")[0]
    task = next((t for t in phase_b_tasks() if t["id"] == tid), None) or \
        next(t for t in SW.sweep_tasks(SW.v1_tasks(), SW.v2_tasks()) if t["id"] == tid)
    res = replay(a.log, a.clone, task, a.fixes, a.until, pre_edit_start=a.pre_edit_start)
    if a.out:
        json.dump(res, open(a.out, "w"), indent=1)
    for r in res["rows"]:
        print(r["turn"], r["tool"], "blocked" if r["blocked"] else "-", "(logged blocked)" if r["logged_blocked"]
              else "", r.get("binding_challenge") or "", r["events"] or "")
    print("targets:", res["targets"])
    sys.exit(0)
