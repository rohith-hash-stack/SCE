# Phase B smoke audit (seed 911, 66 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 66/144 scored; errors 0; model_error 0; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': ['go_to_definition', 'hover', 'get_errors'], 'PRISM_GW_U': ['go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 1, 'PRISM_GW_U': 1} |
| 3_context | PASS | BASE_IDE: max 23795, p50 6442, p95 14129, stubbed 0; PRISM_GW_U: max 25712, p50 6756, p95 14865, stubbed 0; over 30720: 0 runs; guard errors 0; Ollama log truncations 0; min server/harness ratio 0.8946 |
| 4_leaks | PASS | 0 runs failing; p2p naming an anchor 8; snoop attempts 0; original rule: 2 runs |
| 5_gateway | PASS | 33 U runs; 30 definition changes; 30 commits; failing 0; exceptions 0 |
| 6_cost | PASS | mean s/run {'BASE_IDE': 599.3, 'PRISM_GW_U': 493.5}; projected 46.1 GPU-h (5 sessions, 48.6 with setup); limit 70.0 |

## Re-smoke bar: **FAIL**

- zero-edit runs 14 / 66 (at most 4)
- turn-cap runs 36 / 66 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 8 | 22 | 0 | 0 | 142 | 73 | 105 | 37 | 43 |
| PRISM_GW_U | 6 | 14 | 0 | 0 | 103 | 59 | 71 | 32 | 16 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bd-delete-01` (pre-step): 199 -> 199; dropped []
- `bd-delete-03` (pre-step): 197 -> 197; dropped []
- `bd-delete-04` (pre-step): 204 -> 204; dropped []
- `bd-delete-05` (pre-step): 6991 -> 6991; dropped []
- `bd-move-01-na` (pre-step): 61 -> 61; dropped []
- `bd-move-03-na` (pre-step): 18 -> 18; dropped []
- `bd-move-05-na` (pre-step): 17 -> 17; dropped []
- `bd-signature-01` (pre-step): 388 -> 388; dropped []
- `bd-signature-02` (pre-step): 499 -> 499; dropped []
- `bd-signature-04` (pre-step): 113 -> 113; dropped []
- `bd-signature-08` (pre-step): 7 -> 7; dropped []
- `p3-hidden-05-na` (pre-step): 94 -> 94; dropped []
- `p3-hidden-08` (pre-step): 97 -> 97; dropped []
- `p3-hidden-14` (pre-step): 87 -> 87; dropped []
- `v2-delete-01` (pre-step): 968 -> 968; dropped []
- `v2-delete-10` (pre-step): 56 -> 56; dropped []
- `v2-delete-11` (pre-step): 30 -> 30; dropped []
- `v2-delete-20` (pre-step): 56 -> 56; dropped []
- `v2-move-04` (pre-step): 7 -> 7; dropped []
- `v2-move-05` (pre-step): 12 -> 12; dropped []
- `v2-move-06` (pre-step): 117 -> 117; dropped []
- `v2-move-12` (pre-step): 23 -> 23; dropped []
- `v2-move-14` (pre-step): 7 -> 7; dropped []
- `v2-rename-01` (pre-step): 27 -> 27; dropped []
- `v2-rename-10` (pre-step): 9 -> 9; dropped []
- `v2-rename-13` (pre-step): 313 -> 313; dropped []
- `v2-rename-14` (pre-step): 51524 -> 51524; dropped []
- `v2-rename-16` (pre-step): 600 -> 600; dropped []
- `v2-rename-20` (pre-step): 51 -> 51; dropped []
- `v2-signature-05` (pre-step): 39 -> 39; dropped []
- `v2-signature-09` (pre-step): 24 -> 24; dropped []
- `v2-signature-14` (pre-step): 18 -> 18; dropped []
- `v2-signature-16` (pre-step): 121 -> 121; dropped []

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 2241,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 2489,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 31,
  "query_seconds_mean": 0.073,
  "reembed_chunks": 1,
  "reembed_seconds": 0.42,
  "reembed_max_seconds": 0.42
 },
 "PRISM_GW_U": {
  "queries": 28,
  "query_seconds_mean": 0.073,
  "reembed_chunks": 1,
  "reembed_seconds": 0.41,
  "reembed_max_seconds": 0.412
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "workspace_symbol": {
   "calls": 18,
   "max_seconds": 4.3,
   "mean_seconds": 1.6
  },
  "find_references": {
   "calls": 11,
   "max_seconds": 2.6,
   "mean_seconds": 0.98
  },
  "semantic_search": {
   "calls": 31,
   "max_seconds": 0.5,
   "mean_seconds": 0.11
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 24,
   "max_seconds": 4.9,
   "mean_seconds": 1.32
  },
  "prism_find_references": {
   "calls": 85,
   "max_seconds": 3.0,
   "mean_seconds": 1.13
  },
  "prism_change_context": {
   "calls": 30,
   "max_seconds": 1.5,
   "mean_seconds": 0.37
  },
  "semantic_search": {
   "calls": 28,
   "max_seconds": 0.5,
   "mean_seconds": 0.11
  }
 }
}
```

## Move audit

PRISM_GW_U move runs: 8; delete-before-create: 0; done blocks after it: 0

```
[
 {
  "run": "bd-move-01-na__BASE_IDE__911",
  "final_families": [
   "move"
  ],
  "outcome": "unresolved"
 },
 {
  "run": "bd-move-01-na__PRISM_GW_U__911",
  "final_families": [
   "move"
  ],
  "commit_families": [
   "move"
  ],
  "delete_before_create": false,
  "done_blocks": [],
  "blocks_after_dbc": [],
  "outcome": "unresolved"
 },
 {
  "run": "bd-move-03-na__BASE_IDE__911",
  "final_families": [],
  "outcome": "stuck"
 },
 {
  "run": "bd-move-03-na__PRISM_GW_U__911",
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
  "run": "bd-move-05-na__BASE_IDE__911",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "bd-move-05-na__PRISM_GW_U__911",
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
  "run": "v2-move-04__BASE_IDE__911",
  "final_families": [
   "move"
  ],
  "outcome": "unresolved"
 },
 {
  "run": "v2-move-04__PRISM_GW_U__911",
  "final_families": [
   "move"
  ],
  "commit_families": [
   "move"
  ],
  "delete_before_create": false,
  "done_blocks": [],
  "blocks_after_dbc": [],
  "outcome": "stuck"
 },
 {
  "run": "v2-move-05__BASE_IDE__911",
  "final_families": [
   "move"
  ],
  "outcome": "stuck"
 },
 {
  "run": "v2-move-05__PRISM_GW_U__911",
  "final_families": [
   "move"
  ],
  "commit_families": [
   "move"
  ],
  "delete_before_create": false,
  "done_blocks": [],
  "blocks_after_dbc": [],
  "outcome": "unresolved"
 },
 {
  "run": "v2-move-06__BASE_IDE__911",
  "final_families": [
   "move",
   "move"
  ],
  "outcome": "unresolved"
 },
 {
  "run": "v2-move-06__PRISM_GW_U__911",
  "final_families": [
   "move",
   "move"
  ],
  "commit_families": [
   "move",
   "move"
  ],
  "delete_before_create": false,
  "done_blocks": [],
  "blocks_after_dbc": [],
  "outcome": "resolved"
 },
 {
  "run": "v2-move-12__BASE_IDE__911",
  "final_families": [],
  "outcome": "stuck"
 },
 {
  "run": "v2-move-12__PRISM_GW_U__911",
  "final_families": [],
  "commit_families": [],
  "delete_before_create": false,
  "done_blocks": [],
  "blocks_after_dbc": [],
  "outcome": "stuck"
 },
 {
  "run": "v2-move-14__BASE_IDE__911",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "v2-move-14__PRISM_GW_U__911",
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
  "found_passed": 4,
  "found_failed": 27,
  "missed_passed": 0,
  "missed_failed": 2
 },
 "PRISM_GW_U": {
  "found_passed": 7,
  "found_failed": 22,
  "missed_passed": 0,
  "missed_failed": 4
 }
}
```

## Outcomes (descriptive; decide nothing)

```
{
 "BASE_IDE": {
  "resolved": 4,
  "stuck": 22,
  "unresolved": 7
 },
 "PRISM_GW_U": {
  "budget": 2,
  "resolved": 7,
  "stuck": 14,
  "unresolved": 10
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
