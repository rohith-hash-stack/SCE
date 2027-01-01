# Phase B smoke audit (seed 913, 24 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 24/144 scored; errors 0; model_error 0; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': ['lexical_search', 'go_to_definition', 'hover', 'get_errors'], 'PRISM_GW_U': ['lexical_search', 'go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 1, 'PRISM_GW_U': 0} |
| 3_context | PASS | BASE_IDE: max 15979, p50 5879, p95 11431, stubbed 0; PRISM_GW_U: max 13617, p50 6387, p95 11676, stubbed 0; over 30720: 0 runs; guard errors 0; Ollama log truncations 0; min server/harness ratio 0.9302 |
| 4_leaks | PASS | 0 runs failing; p2p naming an anchor 2; snoop attempts 0; original rule: 0 runs |
| 5_gateway | PASS | 12 U runs; 12 definition changes; 12 commits; failing 0; exceptions 0 |
| 6_cost | PASS | mean s/run {'BASE_IDE': 669.9, 'PRISM_GW_U': 483.8}; projected 48.7 GPU-h (5 sessions, 51.2 with setup); limit 70.0 |

## Re-smoke bar: **PASS**

- zero-edit runs 0 / 24 (at most 4)
- turn-cap runs 5 / 24 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 0 | 4 | 0 | 0 | 17 | 7 | 11 | 6 | 8 |
| PRISM_GW_U | 0 | 1 | 0 | 0 | 3 | 0 | 2 | 1 | 3 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bd-move-01-na` (pre-step): 61 -> 61; dropped []
- `bd-move-02-na` (pre-step): 33 -> 33; dropped []
- `bd-move-04-na` (pre-step): 2 -> 2; dropped []
- `bd-move-06-na` (pre-step): 1 -> 1; dropped []
- `bd-move-07-na` (pre-step): 4 -> 4; dropped []
- `p3-hidden-08` (pre-step): 97 -> 97; dropped []
- `p3-hidden-12-na` (pre-step): 168 -> 168; dropped []
- `v2-move-04` (pre-step): 7 -> 7; dropped []
- `v2-move-06` (pre-step): 117 -> 117; dropped []
- `v2-rename-14` (pre-step): 51524 -> 51524; dropped []
- `v2-rename-25` (pre-step): 21 -> 21; dropped []
- `v2-signature-14` (pre-step): 18 -> 18; dropped []

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 1622,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 1845,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 11,
  "query_seconds_mean": 0.084,
  "reembed_chunks": 1,
  "reembed_seconds": 0.34,
  "reembed_max_seconds": 0.339
 },
 "PRISM_GW_U": {
  "queries": 11,
  "query_seconds_mean": 0.094,
  "reembed_chunks": 1,
  "reembed_seconds": 0.34,
  "reembed_max_seconds": 0.345
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "workspace_symbol": {
   "calls": 4,
   "max_seconds": 1.7,
   "mean_seconds": 0.88
  },
  "find_references": {
   "calls": 6,
   "max_seconds": 202.8,
   "mean_seconds": 34.27
  },
  "semantic_search": {
   "calls": 11,
   "max_seconds": 0.4,
   "mean_seconds": 0.1
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 4,
   "max_seconds": 1.3,
   "mean_seconds": 0.8
  },
  "prism_find_references": {
   "calls": 20,
   "max_seconds": 1.5,
   "mean_seconds": 0.79
  },
  "prism_change_context": {
   "calls": 3,
   "max_seconds": 0.5,
   "mean_seconds": 0.43
  },
  "semantic_search": {
   "calls": 11,
   "max_seconds": 0.4,
   "mean_seconds": 0.13
  }
 }
}
```

## Move audit

PRISM_GW_U move runs: 7; delete-before-create: 0; done blocks after it: 0

```
[
 {
  "run": "bd-move-01-na__BASE_IDE__913",
  "final_families": [
   "move"
  ],
  "outcome": "unresolved"
 },
 {
  "run": "bd-move-01-na__PRISM_GW_U__913",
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
  "run": "bd-move-02-na__BASE_IDE__913",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "bd-move-02-na__PRISM_GW_U__913",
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
  "run": "bd-move-04-na__BASE_IDE__913",
  "final_families": [
   "move"
  ],
  "outcome": "stuck"
 },
 {
  "run": "bd-move-04-na__PRISM_GW_U__913",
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
  "run": "bd-move-06-na__BASE_IDE__913",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "bd-move-06-na__PRISM_GW_U__913",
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
  "run": "bd-move-07-na__BASE_IDE__913",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "bd-move-07-na__PRISM_GW_U__913",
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
  "run": "v2-move-04__BASE_IDE__913",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "v2-move-04__PRISM_GW_U__913",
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
  "run": "v2-move-06__BASE_IDE__913",
  "final_families": [
   "move",
   "move"
  ],
  "outcome": "budget"
 },
 {
  "run": "v2-move-06__PRISM_GW_U__913",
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
  "found_passed": 5,
  "found_failed": 6,
  "missed_passed": 0,
  "missed_failed": 1
 },
 "PRISM_GW_U": {
  "found_passed": 8,
  "found_failed": 3,
  "missed_passed": 0,
  "missed_failed": 1
 }
}
```

## Outcomes (descriptive; decide nothing)

```
{
 "BASE_IDE": {
  "budget": 1,
  "resolved": 5,
  "stuck": 4,
  "unresolved": 2
 },
 "PRISM_GW_U": {
  "resolved": 8,
  "stuck": 1,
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
