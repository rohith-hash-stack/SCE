# Phase B smoke audit (seed 912, 44 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 44/144 scored; errors 0; model_error 0; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': ['hover', 'get_errors'], 'PRISM_GW_U': ['go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 1, 'PRISM_GW_U': 0} |
| 3_context | PASS | BASE_IDE: max 19172, p50 6621, p95 13611, stubbed 0; PRISM_GW_U: max 18837, p50 6899, p95 14313, stubbed 0; over 30720: 0 runs; guard errors 0; Ollama log truncations 0; min server/harness ratio 0.932 |
| 4_leaks | FAIL | 1 runs failing; p2p naming an anchor 10; snoop attempts 0; original rule: 2 runs |
| 5_gateway | PASS | 22 U runs; 18 definition changes; 18 commits; failing 0; exceptions 0 |
| 6_cost | PASS | mean s/run {'BASE_IDE': 451.6, 'PRISM_GW_U': 509.5}; projected 40.6 GPU-h (4 sessions, 42.6 with setup); limit 70.0 |

## Re-smoke bar: **FAIL**

- zero-edit runs 10 / 44 (at most 4)
- turn-cap runs 22 / 44 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 5 | 13 | 0 | 0 | 125 | 91 | 77 | 48 | 25 |
| PRISM_GW_U | 5 | 9 | 0 | 0 | 48 | 24 | 37 | 11 | 14 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bd-delete-03` (pre-step): 197 -> 197; dropped []
- `bd-delete-04` (pre-step): 204 -> 204; dropped []
- `bd-delete-05` (pre-step): 6991 -> 6991; dropped []
- `bd-move-01-na` (pre-step): 61 -> 61; dropped []
- `bd-move-03-na` (pre-step): 18 -> 18; dropped []
- `bd-move-05-na` (pre-step): 17 -> 17; dropped []
- `bd-signature-02` (pre-step): 499 -> 499; dropped []
- `bd-signature-04` (pre-step): 113 -> 113; dropped []
- `bd-signature-08` (pre-step): 7 -> 7; dropped []
- `p3-hidden-05-na` (pre-step): 94 -> 94; dropped []
- `p3-hidden-08` (pre-step): 97 -> 97; dropped []
- `v2-delete-01` (pre-step): 968 -> 968; dropped []
- `v2-delete-10` (pre-step): 56 -> 56; dropped []
- `v2-move-04` (pre-step): 7 -> 7; dropped []
- `v2-move-05` (pre-step): 12 -> 12; dropped []
- `v2-rename-01` (pre-step): 27 -> 27; dropped []
- `v2-rename-10` (pre-step): 9 -> 9; dropped []
- `v2-rename-13` (pre-step): 313 -> 313; dropped []
- `v2-rename-14` (pre-step): 51524 -> 51524; dropped []
- `v2-signature-05` (pre-step): 39 -> 39; dropped []
- `v2-signature-09` (pre-step): 24 -> 24; dropped []
- `v2-signature-14` (pre-step): 18 -> 18; dropped []

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 1687,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 1816,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 19,
  "query_seconds_mean": 0.054,
  "reembed_chunks": 0,
  "reembed_seconds": 0.0,
  "reembed_max_seconds": 0.0
 },
 "PRISM_GW_U": {
  "queries": 20,
  "query_seconds_mean": 0.049,
  "reembed_chunks": 0,
  "reembed_seconds": 0.0,
  "reembed_max_seconds": 0.0
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "go_to_definition": {
   "calls": 2,
   "max_seconds": 1.6,
   "mean_seconds": 1.2
  },
  "workspace_symbol": {
   "calls": 13,
   "max_seconds": 3.7,
   "mean_seconds": 1.32
  },
  "find_references": {
   "calls": 7,
   "max_seconds": 1.8,
   "mean_seconds": 0.86
  },
  "semantic_search": {
   "calls": 19,
   "max_seconds": 0.1,
   "mean_seconds": 0.07
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 11,
   "max_seconds": 4.7,
   "mean_seconds": 1.33
  },
  "prism_find_references": {
   "calls": 26,
   "max_seconds": 1.8,
   "mean_seconds": 0.93
  },
  "prism_change_context": {
   "calls": 10,
   "max_seconds": 3.4,
   "mean_seconds": 0.67
  },
  "semantic_search": {
   "calls": 20,
   "max_seconds": 0.1,
   "mean_seconds": 0.07
  }
 }
}
```

## Move audit

PRISM_GW_U move runs: 5; delete-before-create: 0; done blocks after it: 0

```
[
 {
  "run": "bd-move-01-na__BASE_IDE__912",
  "final_families": [],
  "outcome": "unresolved"
 },
 {
  "run": "bd-move-01-na__PRISM_GW_U__912",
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
  "run": "bd-move-03-na__BASE_IDE__912",
  "final_families": [],
  "outcome": "stuck"
 },
 {
  "run": "bd-move-03-na__PRISM_GW_U__912",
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
  "run": "bd-move-05-na__BASE_IDE__912",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "bd-move-05-na__PRISM_GW_U__912",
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
  "run": "v2-move-04__BASE_IDE__912",
  "final_families": [
   "move"
  ],
  "outcome": "unresolved"
 },
 {
  "run": "v2-move-04__PRISM_GW_U__912",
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
  "run": "v2-move-05__BASE_IDE__912",
  "final_families": [
   "move"
  ],
  "outcome": "unresolved"
 },
 {
  "run": "v2-move-05__PRISM_GW_U__912",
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
 }
]
```

## Anchor discovery (2×2, descriptive)

```
{
 "BASE_IDE": {
  "found_passed": 4,
  "found_failed": 16,
  "missed_passed": 0,
  "missed_failed": 2
 },
 "PRISM_GW_U": {
  "found_passed": 8,
  "found_failed": 11,
  "missed_passed": 0,
  "missed_failed": 3
 }
}
```

## Outcomes (descriptive; decide nothing)

```
{
 "BASE_IDE": {
  "resolved": 4,
  "stuck": 13,
  "unresolved": 5
 },
 "PRISM_GW_U": {
  "resolved": 8,
  "stuck": 9,
  "unresolved": 5
 }
}
```

## Mechanism checklist (post-run; `mechanisms.py`, `docs/r4/phase4/noanchor_mechanism_checklist.md`)

| item | audit | result | detail |
|---|---|---|---|
| F2 | `check_4` | FAIL | 1 run(s) failing |
| F3 | `check_4` | FAIL | 1 run(s) failing |
| F8 | `check_4` | FAIL | 1 run(s) failing |
| H3 | `check_3` | PASS |  |
| G1 | `check_5` | PASS | [] |
| G6 | `check_4` | FAIL | 1 run(s) failing |
| A3 | `check_3` | PASS |  |
| A3 | `check_4` | FAIL | 1 run(s) failing |
| A3 | `check_5` | PASS | [] |

5 failing row(s). Pre-run items are checked by the tests and the cell's pre-flight; manual items: P8, A7.
