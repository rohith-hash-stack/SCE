"""§16.16: replay the gated truncation guard (`v2.cut_suspected`) on the finished smoke logs (0 GPU).

- The 4 re-smoke runs the ungated guard killed: their last (server, estimate) pair comes from the run's end message,
  the previous server count from the run's log. The gated guard must not raise on any of them.
- Every logged call of both smokes: how often the gate would open (estimate unknown per call, so the server count
  stands in for it, and the drop-into-the-cut-band rule is checked on the server sequence).
- Synthetic cuts (an over-long prompt cut to num_ctx/2) must still raise, as must > 30,720.
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys

from harness.experiments.r4.noanchor import v2 as V

KILLED = re.compile(r"counted (\d+) prompt tokens, [\d.]+ of the (\d+) sent")


def _server_counts(jsonl: str) -> list[int]:
    out = []
    for line in open(jsonl):
        e = json.loads(line)
        if e.get("prompt_tokens"):
            out.append(int(e["prompt_tokens"]))
    return out


def replay(phase_b_dir: str) -> dict:
    killed, sweep = [], {"calls": 0, "gate_open_by_size": 0, "band_drops": 0, "max_server": 0}
    for d in ("smoke", "smoke2"):
        for f in sorted(glob.glob(os.path.join(phase_b_dir, d, "*__910.json"))):
            r = json.load(open(f))
            seq = _server_counts(f[:-5] + ".jsonl")
            prev = None
            for pt in seq:
                sweep["calls"] += 1
                sweep["max_server"] = max(sweep["max_server"], pt)
                sweep["gate_open_by_size"] += pt >= V.CUT_POSSIBLE_EST
                sweep["band_drops"] += prev is not None and V.cut_suspected(pt, 0, prev) is not None
                prev = pt
            m = KILLED.search(str(r.get("end")))
            if m:
                pt, est = int(m.group(1)), int(m.group(2))
                why = V.cut_suspected(pt, est, seq[-1] if seq else None)
                killed.append({"run": r["run"], "server": pt, "estimate": est, "ratio": round(pt / est, 3),
                               "previous_server": seq[-1] if seq else None, "gate": why,
                               "would_raise": why is not None and pt / est < V.SHORTFALL_RATIO})
    synthetic = []
    for est, pt, prev in ((33500, 16390, 30100), (34200, 16386, 16386), (19000, 16400, 29000), (24000, 25000, 21000)):
        why = V.cut_suspected(pt, est, prev)
        synthetic.append({"estimate": est, "server": pt, "previous_server": prev, "gate": why,
                          "would_raise": why is not None and pt / est < V.SHORTFALL_RATIO})
    ok = (len(killed) == 4 and not any(k["would_raise"] for k in killed)
          and [s["would_raise"] for s in synthetic] == [True, True, True, False])
    return {"killed_runs": killed, "all_calls": sweep, "synthetic": synthetic, "pass": ok,
            "constants": {"CUT_POSSIBLE_EST": V.CUT_POSSIBLE_EST, "CUT_TARGET": V.CUT_TARGET,
                          "CUT_BAND": V.CUT_BAND, "CUT_DROP": V.CUT_DROP, "PROMPT_HARD_MAX": V.PROMPT_HARD_MAX}}


if __name__ == "__main__":
    out = replay(sys.argv[1] if len(sys.argv) > 1 else "reports/task_general/phase4/noanchor/phase_b")
    if len(sys.argv) > 2:
        json.dump(out, open(sys.argv[2], "w"), indent=1)
    print(json.dumps(out, indent=1))
