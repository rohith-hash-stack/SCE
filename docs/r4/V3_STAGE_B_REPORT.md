# V3 Stage B (screen): BASELINE_LSP, {V2, V3S1, V3S12}, `edit_lines` off

**Status:** all 5 shards finished on pin 1 (89 of 90 runs scored). The one crashed run is re-run on pin 2 by
`kaggle/r4_v3_stage_b_cleanup_cell.py`. This file currently records provenance only; the go/no-go analysis (spec §10)
is added once that re-run is in.

## Provenance: code pins

| Pin | Commit | Trees | Used for |
|---|---|---|---|
| **1 (main)** | `2e2acc938963533a6b61b74a1ad5578ed8fd41a4` | src `8948c741…`, harness `9bff1c46…` | every Stage B run, except the re-runs below. It is Stage A's pin, used by `kaggle/r4_v3_stage_b_cell.py` |
| **2 (crash fix)** | `db99091810f4b0e71ef14aa237e4a9f0c02f6a02` | src `8948c741…` (unchanged), harness `03118c3c…` | only the runs that crashed on pin 1 with the `find_references` position bug, re-run in one pass once shards 2, 4 and 5 finish |

**Code diff, pin 1 → pin 2:** `git diff --stat 2e2acc93 db990918 -- src harness`

```
 harness/experiments/r3/lsp_tools.py | 20 +++++++++++++++++---
 1 file changed, 17 insertions(+), 3 deletions(-)
```

The diff is limited to the `lsp_tools.py` guard (commit "lsp_tools: a bad find_references position is a tool error,
not a crash"):
- a column outside the line, or a line outside the file, given to BASELINE_LSP's `find_references`, now raises the
  tool's ordinary `LspError`;
- so does any `ValueError` from jedi's position check (`goto`, `get_references`);
- the agent then sees `error: ...` instead of the run crashing.

**Why it cannot change a completed run:** before the fix, every such position crashed its run outright. A run that
completed on pin 1 never reached this code path with a bad position. Unit tests are in `tests/test_hidden_tasks.py`.

## Crashed runs on pin 1

| Shard | Arm | Run | Cause |
|---|---|---|---|
| 1 | V2 | `p3-hidden-05__BASELINE_LSP__601` | turn 2: `find_references` on `src/fastmcp/server/transforms/__init__.py:68:0`. Column 0 became jedi column -1, and jedi's `ValueError` was uncaught. The V3S1 and V3S12 runs of the same block completed |

All five shards were checked after they finished, in `pilot_runs.jsonl` (`rc != 0`), `*.error.json` and the block
logs (tracebacks):

| Shard | Runs scored on pin 1 | Crashed |
|---|---|---|
| 1 | 17/18 | 1 (above) |
| 2 | 18/18 | 0 |
| 3 | 18/18 | 0 |
| 4 | 18/18 | 0 |
| 5 | 18/18 | 0 |

**The re-run on pin 2.** This is the one run in the table above. It is run by `kaggle/r4_v3_stage_b_cleanup_cell.py`,
a copy of the Stage B cell with these differences:
- pinned to pin 2;
- `RERUNS = [("p3-hidden-05", 601, "V2")]`;
- it runs only those runs, and stops unless the shard's other 17 runs are already scored and the re-run's pin-1
  attempt left an error record and no loop summary.

What it leaves behind:
- **Earlier attempt:** the runner's attempts rule (`r3/attempts.py`) moves the pin-1 attempt's `.jsonl` and
  `.error.json` to `V2/attempts/p3-hidden-05__BASELINE_LSP__601.1/`. They are kept, not deleted, and the run starts
  fresh.
- **Results:** they go into shard 1's own folder.
- **`pilot_runs.jsonl`:** it keeps the pin-1 line (`rc 1`) and gains a new line with `"code": "db990918…"`. The
  analysis uses each run's last line.
- **`rerun_pin2.json`:** records the re-run, its pin and the kept attempt.
- **`progress.json`:** `code` stays pin 1. It adds `code_reruns: {pin 2: [the run]}`, and the shard's own config sha
  (`main_config_sha256`) next to the re-run's.
- **Health logs:** shard 1's per-config logs are written once it has all 18 runs.

The block of this run (p3-hidden-05, seed 601) then has V2 on pin 2 and V3S1/V3S12 on pin 1. The two pins differ only
in the guard, which none of the three runs could reach without crashing. So the paired comparison is unaffected.
