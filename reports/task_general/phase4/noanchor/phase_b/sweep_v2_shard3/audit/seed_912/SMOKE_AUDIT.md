# Phase B smoke audit (seed 912, 22 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 22/144 scored; errors 0; model_error 0; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': ['lexical_search', 'outline'], 'PRISM_GW_U': ['lexical_search', 'outline', 'go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 1, 'PRISM_GW_U': 0} |
| 3_context | PASS | BASE_IDE: max 18484, p50 4814, p95 17099, stubbed 0; PRISM_GW_U: max 15338, p50 5654, p95 13516, stubbed 0; over 30720: 0 runs; guard errors 0; Ollama log truncations 0; min server/harness ratio 0.9356 |
| 4_leaks | FAIL | 1 runs failing; p2p naming an anchor 5; snoop attempts 0; original rule: 1 runs |
| 5_gateway | PASS | 11 U runs; 11 definition changes; 11 commits; failing 0; exceptions 0 |
| 6_cost | PASS | mean s/run {'BASE_IDE': 439.5, 'PRISM_GW_U': 568.4}; projected 42.6 GPU-h (5 sessions, 45.1 with setup); limit 70.0 |

## Re-smoke bar: **PASS**

- zero-edit runs 2 / 22 (at most 4)
- turn-cap runs 6 / 22 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 1 | 4 | 0 | 0 | 20 | 7 | 18 | 2 | 7 |
| PRISM_GW_U | 1 | 2 | 0 | 0 | 11 | 3 | 8 | 3 | 2 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bd-move-08-na` (pre-step): 8 -> 8; dropped []
- `p3-hidden-14` (pre-step): 87 -> 87; dropped []
- `v2-delete-12` (pre-step): 721 -> 721; dropped []
- `v2-move-03` (pre-step): 75 -> 75; dropped []
- `v2-move-06` (pre-step): 117 -> 117; dropped []
- `v2-move-14` (pre-step): 7 -> 7; dropped []
- `v2-move-15` (pre-step): 1 -> 1; dropped []
- `v2-move-16` (pre-step): 4 -> 4; dropped []
- `v2-signature-07` (pre-step): 32 -> 32; dropped []
- `v2-signature-11` (pre-step): 17 -> 17; dropped []
- `v2-signature-16` (pre-step): 121 -> 121; dropped []

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 1612,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 2031,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 11,
  "query_seconds_mean": 0.109,
  "reembed_chunks": 2,
  "reembed_seconds": 0.6,
  "reembed_max_seconds": 0.305
 },
 "PRISM_GW_U": {
  "queries": 10,
  "query_seconds_mean": 0.143,
  "reembed_chunks": 2,
  "reembed_seconds": 0.76,
  "reembed_max_seconds": 0.448
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "go_to_definition": {
   "calls": 1,
   "max_seconds": 0.9,
   "mean_seconds": 0.9
  },
  "hover": {
   "calls": 2,
   "max_seconds": 0.9,
   "mean_seconds": 0.9
  },
  "workspace_symbol": {
   "calls": 5,
   "max_seconds": 6.9,
   "mean_seconds": 3.1
  },
  "find_references": {
   "calls": 4,
   "max_seconds": 13.6,
   "mean_seconds": 4.95
  },
  "semantic_search": {
   "calls": 11,
   "max_seconds": 0.4,
   "mean_seconds": 0.14
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 2,
   "max_seconds": 3.5,
   "mean_seconds": 2.7
  },
  "prism_find_references": {
   "calls": 17,
   "max_seconds": 2.2,
   "mean_seconds": 0.91
  },
  "prism_change_context": {
   "calls": 4,
   "max_seconds": 1.4,
   "mean_seconds": 0.8
  },
  "semantic_search": {
   "calls": 10,
   "max_seconds": 0.6,
   "mean_seconds": 0.17
  }
 }
}
```

## Move audit

PRISM_GW_U move runs: 6; delete-before-create: 0; done blocks after it: 0

```
[
 {
  "run": "bd-move-08-na__BASE_IDE__912",
  "final_families": [],
  "outcome": "stuck"
 },
 {
  "run": "bd-move-08-na__PRISM_GW_U__912",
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
  "run": "v2-move-03__BASE_IDE__912",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "v2-move-03__PRISM_GW_U__912",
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
  "run": "v2-move-06__BASE_IDE__912",
  "final_families": [
   "move",
   "move"
  ],
  "outcome": "stuck"
 },
 {
  "run": "v2-move-06__PRISM_GW_U__912",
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
  "run": "v2-move-14__BASE_IDE__912",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "v2-move-14__PRISM_GW_U__912",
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
  "run": "v2-move-15__BASE_IDE__912",
  "final_families": [],
  "outcome": "unresolved"
 },
 {
  "run": "v2-move-15__PRISM_GW_U__912",
  "final_families": [],
  "commit_families": [],
  "delete_before_create": false,
  "done_blocks": [],
  "blocks_after_dbc": [],
  "outcome": "stuck"
 },
 {
  "run": "v2-move-16__BASE_IDE__912",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "v2-move-16__PRISM_GW_U__912",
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
  "found_failed": 7,
  "missed_passed": 0,
  "missed_failed": 1
 },
 "PRISM_GW_U": {
  "found_passed": 5,
  "found_failed": 5,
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
  "stuck": 4,
  "unresolved": 4
 },
 "PRISM_GW_U": {
  "resolved": 5,
  "stuck": 2,
  "unresolved": 4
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
