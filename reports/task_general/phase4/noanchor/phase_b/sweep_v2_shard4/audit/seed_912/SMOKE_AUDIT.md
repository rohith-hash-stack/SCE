# Phase B smoke audit (seed 912, 16 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 16/144 scored; errors 0; model_error 0; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': ['lexical_search', 'go_to_definition', 'hover', 'get_errors'], 'PRISM_GW_U': ['lexical_search', 'go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 0, 'PRISM_GW_U': 0} |
| 3_context | PASS | BASE_IDE: max 14448, p50 6971, p95 13923, stubbed 0; PRISM_GW_U: max 26272, p50 8203, p95 25818, stubbed 10; over 30720: 0 runs; guard errors 0; Ollama log truncations 0; min server/harness ratio 0.9156 |
| 4_leaks | PASS | 0 runs failing; p2p naming an anchor 1; snoop attempts 0; original rule: 0 runs |
| 5_gateway | PASS | 8 U runs; 13 definition changes; 13 commits; failing 0; exceptions 0 |
| 6_cost | FAIL | mean s/run {'BASE_IDE': 611.3, 'PRISM_GW_U': 1117.9}; projected 73.0 GPU-h (7 sessions, 76.5 with setup); limit 70.0 |

## Re-smoke bar: **FAIL**

- zero-edit runs 2 / 16 (at most 4)
- turn-cap runs 9 / 16 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 1 | 6 | 0 | 0 | 43 | 28 | 34 | 9 | 16 |
| PRISM_GW_U | 1 | 3 | 0 | 0 | 10 | 4 | 9 | 1 | 3 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bd-delete-01` (pre-step): 199 -> 199; dropped []
- `bd-delete-10` (pre-step): 745 -> 745; dropped []
- `v2-delete-18` (pre-step): 162 -> 162; dropped []
- `v2-delete-20` (pre-step): 56 -> 56; dropped []
- `v2-move-12` (pre-step): 23 -> 23; dropped []
- `v2-rename-07` (pre-step): 29 -> 29; dropped []
- `v2-rename-20` (pre-step): 51 -> 51; dropped []
- `v2-signature-15` (pre-step): 25 -> 25; dropped []

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 2477,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 2599,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 8,
  "query_seconds_mean": 0.104,
  "reembed_chunks": 1,
  "reembed_seconds": 0.38,
  "reembed_max_seconds": 0.383
 },
 "PRISM_GW_U": {
  "queries": 7,
  "query_seconds_mean": 0.116,
  "reembed_chunks": 1,
  "reembed_seconds": 0.38,
  "reembed_max_seconds": 0.379
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "workspace_symbol": {
   "calls": 7,
   "max_seconds": 7.3,
   "mean_seconds": 1.89
  },
  "find_references": {
   "calls": 4,
   "max_seconds": 2.7,
   "mean_seconds": 1.73
  },
  "semantic_search": {
   "calls": 8,
   "max_seconds": 0.5,
   "mean_seconds": 0.15
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 9,
   "max_seconds": 2.2,
   "mean_seconds": 0.65
  },
  "prism_find_references": {
   "calls": 19,
   "max_seconds": 2.7,
   "mean_seconds": 0.96
  },
  "prism_change_context": {
   "calls": 3,
   "max_seconds": 0.6,
   "mean_seconds": 0.47
  },
  "semantic_search": {
   "calls": 7,
   "max_seconds": 0.5,
   "mean_seconds": 0.14
  }
 }
}
```

## Move audit

PRISM_GW_U move runs: 1; delete-before-create: 0; done blocks after it: 0

```
[
 {
  "run": "v2-move-12__BASE_IDE__912",
  "final_families": [],
  "outcome": "stuck"
 },
 {
  "run": "v2-move-12__PRISM_GW_U__912",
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
 }
]
```

## Anchor discovery (2×2, descriptive)

```
{
 "BASE_IDE": {
  "found_passed": 1,
  "found_failed": 6,
  "missed_passed": 0,
  "missed_failed": 1
 },
 "PRISM_GW_U": {
  "found_passed": 1,
  "found_failed": 4,
  "missed_passed": 0,
  "missed_failed": 3
 }
}
```

## Outcomes (descriptive; decide nothing)

```
{
 "BASE_IDE": {
  "resolved": 1,
  "stuck": 6,
  "unresolved": 1
 },
 "PRISM_GW_U": {
  "budget": 1,
  "resolved": 1,
  "stuck": 3,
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
