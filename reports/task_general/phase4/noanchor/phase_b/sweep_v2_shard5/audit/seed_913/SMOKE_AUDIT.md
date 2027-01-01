# Phase B smoke audit (seed 913, 30 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 30/144 scored; errors 0; model_error 0; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': ['go_to_definition', 'hover', 'get_errors'], 'PRISM_GW_U': ['go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 0, 'PRISM_GW_U': 0} |
| 3_context | PASS | BASE_IDE: max 16557, p50 7154, p95 15028, stubbed 0; PRISM_GW_U: max 26925, p50 7545, p95 20861, stubbed 16; over 30720: 0 runs; guard errors 0; Ollama log truncations 0; min server/harness ratio 0.9402 |
| 4_leaks | PASS | 0 runs failing; p2p naming an anchor 6; snoop attempts 0; original rule: 1 runs |
| 5_gateway | PASS | 15 U runs; 19 definition changes; 19 commits; failing 0; exceptions 0 |
| 6_cost | PASS | mean s/run {'BASE_IDE': 448.9, 'PRISM_GW_U': 795.0}; projected 52.5 GPU-h (5 sessions, 55.0 with setup); limit 70.0 |

## Re-smoke bar: **FAIL**

- zero-edit runs 4 / 30 (at most 4)
- turn-cap runs 13 / 30 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 3 | 8 | 0 | 0 | 60 | 41 | 47 | 13 | 17 |
| PRISM_GW_U | 1 | 5 | 0 | 0 | 41 | 17 | 33 | 8 | 13 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bd-delete-01` (pre-step): 199 -> 199; dropped []
- `bd-delete-03` (pre-step): 197 -> 197; dropped []
- `p3-hidden-07-na` (pre-step): 102 -> 102; dropped []
- `p3-hidden-10-na` (pre-step): 32 -> 32; dropped []
- `p3-hidden-11-na` (pre-step): 58 -> 58; dropped []
- `v2-delete-18` (pre-step): 162 -> 162; dropped []
- `v2-delete-20` (pre-step): 56 -> 56; dropped []
- `v2-move-01` (pre-step): 113 -> 113; dropped []
- `v2-move-12` (pre-step): 23 -> 23; dropped []
- `v2-rename-07` (pre-step): 29 -> 29; dropped []
- `v2-rename-10` (pre-step): 9 -> 9; dropped []
- `v2-rename-16` (pre-step): 600 -> 600; dropped []
- `v2-rename-20` (pre-step): 51 -> 51; dropped []
- `v2-signature-02` (pre-step): 5 -> 5; dropped []
- `v2-signature-04` (pre-step): 109 -> 109; dropped []

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 2471,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 2567,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 16,
  "query_seconds_mean": 0.083,
  "reembed_chunks": 1,
  "reembed_seconds": 0.39,
  "reembed_max_seconds": 0.394
 },
 "PRISM_GW_U": {
  "queries": 14,
  "query_seconds_mean": 0.086,
  "reembed_chunks": 1,
  "reembed_seconds": 0.41,
  "reembed_max_seconds": 0.406
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "workspace_symbol": {
   "calls": 8,
   "max_seconds": 1.9,
   "mean_seconds": 1.26
  },
  "find_references": {
   "calls": 7,
   "max_seconds": 4.5,
   "mean_seconds": 1.5
  },
  "semantic_search": {
   "calls": 16,
   "max_seconds": 0.5,
   "mean_seconds": 0.11
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 14,
   "max_seconds": 1.7,
   "mean_seconds": 0.8
  },
  "prism_find_references": {
   "calls": 40,
   "max_seconds": 5.1,
   "mean_seconds": 0.92
  },
  "prism_change_context": {
   "calls": 5,
   "max_seconds": 1.4,
   "mean_seconds": 0.58
  },
  "semantic_search": {
   "calls": 14,
   "max_seconds": 0.5,
   "mean_seconds": 0.11
  }
 }
}
```

## Move audit

PRISM_GW_U move runs: 2; delete-before-create: 0; done blocks after it: 0

```
[
 {
  "run": "v2-move-01__BASE_IDE__913",
  "final_families": [
   "move"
  ],
  "outcome": "stuck"
 },
 {
  "run": "v2-move-01__PRISM_GW_U__913",
  "final_families": [
   "move"
  ],
  "commit_families": [
   "move"
  ],
  "delete_before_create": false,
  "done_blocks": [],
  "blocks_after_dbc": [],
  "outcome": "resolved"
 },
 {
  "run": "v2-move-12__BASE_IDE__913",
  "final_families": [],
  "outcome": "stuck"
 },
 {
  "run": "v2-move-12__PRISM_GW_U__913",
  "final_families": [
   "move",
   "move",
   "move"
  ],
  "commit_families": [
   "move",
   "move",
   "move"
  ],
  "delete_before_create": false,
  "done_blocks": [],
  "blocks_after_dbc": [],
  "outcome": "unresolved"
 }
]
```

## Anchor discovery (2×2, descriptive)

```
{
 "BASE_IDE": {
  "found_passed": 3,
  "found_failed": 11,
  "missed_passed": 0,
  "missed_failed": 1
 },
 "PRISM_GW_U": {
  "found_passed": 5,
  "found_failed": 10,
  "missed_passed": 0,
  "missed_failed": 0
 }
}
```

## Outcomes (descriptive; decide nothing)

```
{
 "BASE_IDE": {
  "resolved": 3,
  "stuck": 8,
  "unresolved": 4
 },
 "PRISM_GW_U": {
  "budget": 2,
  "resolved": 5,
  "stuck": 5,
  "unresolved": 3
 }
}
```

## Mechanism checklist (post-run; `mechanisms.py`, `docs/r4/phase4/noanchor_mechanism_checklist.md`)

| item | audit | result | detail |
|---|---|---|---|
| F2 | `check_4` | PASS | 0 run(s) failing |
| F3 | `check_4` | PASS | 0 run(s) failing |
| F8 | `check_4` | PASS | 0 run(s) failing |
| H3 | `check_3` | PASS |  |
| G1 | `check_5` | PASS | [] |
| G6 | `check_4` | PASS | 0 run(s) failing |
| A3 | `check_3` | PASS |  |
| A3 | `check_4` | PASS | 0 run(s) failing |
| A3 | `check_5` | PASS | [] |

0 failing row(s). Pre-run items are checked by the tests and the cell's pre-flight; manual items: P8, A7.
