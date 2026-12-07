# V3 Stage B (screen): BASELINE_LSP, {V2, V3S1, V3S12}, `edit_lines` off

**Status:** runs in progress. This file currently records provenance only. The go/no-go analysis (spec §10) will be
added once all 5 shards are in.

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

Shards 2, 4 and 5 are checked for the same failure when they finish. All affected runs are then re-run together on
pin 2.
