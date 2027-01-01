# Phase B smoke audit (seed 913, 26 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 26/144 scored; errors 0; model_error 0; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': ['go_to_definition', 'hover', 'get_errors'], 'PRISM_GW_U': ['go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 1, 'PRISM_GW_U': 0} |
| 3_context | PASS | BASE_IDE: max 13816, p50 6054, p95 13375, stubbed 0; PRISM_GW_U: max 15923, p50 5184, p95 14534, stubbed 0; over 30720: 0 runs; guard errors 0; Ollama log truncations 0; min server/harness ratio 0.9338 |
| 4_leaks | PASS | 0 runs failing; p2p naming an anchor 7; snoop attempts 0; original rule: 1 runs |
| 5_gateway | PASS | 13 U runs; 12 definition changes; 12 commits; failing 0; exceptions 0 |
| 6_cost | PASS | mean s/run {'BASE_IDE': 440.4, 'PRISM_GW_U': 388.5}; projected 35.0 GPU-h (4 sessions, 37.0 with setup); limit 70.0 |

## Re-smoke bar: **FAIL**

- zero-edit runs 3 / 26 (at most 4)
- turn-cap runs 11 / 26 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 2 | 7 | 0 | 0 | 49 | 29 | 40 | 9 | 15 |
| PRISM_GW_U | 1 | 4 | 0 | 0 | 13 | 3 | 11 | 2 | 6 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bd-delete-05` (pre-step): 6991 -> 6991; dropped []
- `bd-move-03-na` (pre-step): 18 -> 18; dropped []
- `p3-hidden-14` (pre-step): 87 -> 87; dropped []
- `v2-delete-12` (pre-step): 721 -> 721; dropped []
- `v2-delete-22` (pre-step): 113 -> 113; dropped []
- `v2-move-03` (pre-step): 75 -> 75; dropped []
- `v2-move-07` (pre-step): 14 -> 14; dropped []
- `v2-move-15` (pre-step): 1 -> 1; dropped []
- `v2-move-16` (pre-step): 4 -> 4; dropped []
- `v2-rename-13` (pre-step): 313 -> 313; dropped []
- `v2-signature-10` (pre-step): 15 -> 15; dropped []
- `v2-signature-11` (pre-step): 17 -> 17; dropped []
- `v2-signature-16` (pre-step): 121 -> 121; dropped []

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 1913,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 1877,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 12,
  "query_seconds_mean": 0.089,
  "reembed_chunks": 1,
  "reembed_seconds": 0.4,
  "reembed_max_seconds": 0.395
 },
 "PRISM_GW_U": {
  "queries": 12,
  "query_seconds_mean": 0.109,
  "reembed_chunks": 2,
  "reembed_seconds": 0.59,
  "reembed_max_seconds": 0.301
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "workspace_symbol": {
   "calls": 2,
   "max_seconds": 0.3,
   "mean_seconds": 0.25
  },
  "find_references": {
   "calls": 6,
   "max_seconds": 3.0,
   "mean_seconds": 1.33
  },
  "semantic_search": {
   "calls": 12,
   "max_seconds": 0.5,
   "mean_seconds": 0.12
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 18,
   "max_seconds": 1.7,
   "mean_seconds": 0.45
  },
  "prism_find_references": {
   "calls": 26,
   "max_seconds": 2.2,
   "mean_seconds": 0.94
  },
  "prism_change_context": {
   "calls": 6,
   "max_seconds": 1.3,
   "mean_seconds": 0.58
  },
  "semantic_search": {
   "calls": 12,
   "max_seconds": 0.4,
   "mean_seconds": 0.15
  }
 }
}
```

## Move audit

PRISM_GW_U move runs: 5; delete-before-create: 0; done blocks after it: 0

```
[
 {
  "run": "bd-move-03-na__BASE_IDE__913",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "bd-move-03-na__PRISM_GW_U__913",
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
  "run": "v2-move-03__BASE_IDE__913",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "v2-move-03__PRISM_GW_U__913",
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
  "run": "v2-move-07__BASE_IDE__913",
  "final_families": [
   "move"
  ],
  "outcome": "stuck"
 },
 {
  "run": "v2-move-07__PRISM_GW_U__913",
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
  "run": "v2-move-15__BASE_IDE__913",
  "final_families": [],
  "outcome": "stuck"
 },
 {
  "run": "v2-move-15__PRISM_GW_U__913",
  "final_families": [],
  "commit_families": [
   "delete"
  ],
  "delete_before_create": false,
  "done_blocks": [],
  "blocks_after_dbc": [],
  "outcome": "stuck"
 },
 {
  "run": "v2-move-16__BASE_IDE__913",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "v2-move-16__PRISM_GW_U__913",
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
 }
]
```

## Anchor discovery (2×2, descriptive)

```
{
 "BASE_IDE": {
  "found_passed": 3,
  "found_failed": 9,
  "missed_passed": 0,
  "missed_failed": 1
 },
 "PRISM_GW_U": {
  "found_passed": 4,
  "found_failed": 8,
  "missed_passed": 0,
  "missed_failed": 1
 }
}
```

## Outcomes (descriptive; decide nothing)

```
{
 "BASE_IDE": {
  "resolved": 3,
  "stuck": 7,
  "unresolved": 3
 },
 "PRISM_GW_U": {
  "resolved": 4,
  "stuck": 4,
  "unresolved": 5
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
