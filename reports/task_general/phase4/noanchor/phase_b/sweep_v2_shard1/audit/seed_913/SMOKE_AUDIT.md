# Phase B smoke audit (seed 913, 22 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 22/144 scored; errors 0; model_error 0; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': ['lexical_search', 'go_to_definition', 'hover', 'get_errors'], 'PRISM_GW_U': ['go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 0, 'PRISM_GW_U': 6} |
| 3_context | PASS | BASE_IDE: max 13906, p50 5789, p95 12742, stubbed 0; PRISM_GW_U: max 16703, p50 6804, p95 14729, stubbed 0; over 30720: 0 runs; guard errors 0; Ollama log truncations 0; min server/harness ratio 0.8936 |
| 4_leaks | PASS | 0 runs failing; p2p naming an anchor 4; snoop attempts 0; original rule: 0 runs |
| 5_gateway | PASS | 11 U runs; 9 definition changes; 9 commits; failing 0; exceptions 0 |
| 6_cost | PASS | mean s/run {'BASE_IDE': 400.1, 'PRISM_GW_U': 625.3}; projected 43.3 GPU-h (5 sessions, 45.8 with setup); limit 70.0 |

## Re-smoke bar: **FAIL**

- zero-edit runs 5 / 22 (at most 4)
- turn-cap runs 12 / 22 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 3 | 6 | 0 | 0 | 61 | 47 | 37 | 24 | 9 |
| PRISM_GW_U | 2 | 6 | 0 | 0 | 72 | 55 | 29 | 43 | 8 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bd-delete-06` (pre-step): 102 -> 102; dropped []
- `bd-delete-08` (pre-step): 200 -> 200; dropped []
- `bd-move-05-na` (pre-step): 17 -> 17; dropped []
- `bd-signature-02` (pre-step): 499 -> 499; dropped []
- `bd-signature-04` (pre-step): 113 -> 113; dropped []
- `bd-signature-08` (pre-step): 7 -> 7; dropped []
- `v2-delete-01` (pre-step): 968 -> 968; dropped []
- `v2-delete-07` (pre-step): 157 -> 157; dropped []
- `v2-delete-23` (pre-step): 80 -> 80; dropped []
- `v2-move-05` (pre-step): 12 -> 12; dropped []
- `v2-rename-08` (pre-step): 6 -> 6; dropped []

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 2838,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 2938,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 12,
  "query_seconds_mean": 0.085,
  "reembed_chunks": 1,
  "reembed_seconds": 0.37,
  "reembed_max_seconds": 0.371
 },
 "PRISM_GW_U": {
  "queries": 9,
  "query_seconds_mean": 0.095,
  "reembed_chunks": 1,
  "reembed_seconds": 0.4,
  "reembed_max_seconds": 0.396
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "workspace_symbol": {
   "calls": 3,
   "max_seconds": 2.0,
   "mean_seconds": 1.3
  },
  "find_references": {
   "calls": 2,
   "max_seconds": 1.8,
   "mean_seconds": 1.0
  },
  "semantic_search": {
   "calls": 12,
   "max_seconds": 0.5,
   "mean_seconds": 0.12
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 5,
   "max_seconds": 4.4,
   "mean_seconds": 1.56
  },
  "prism_find_references": {
   "calls": 11,
   "max_seconds": 2.9,
   "mean_seconds": 0.97
  },
  "prism_change_context": {
   "calls": 3,
   "max_seconds": 1.3,
   "mean_seconds": 0.8
  },
  "semantic_search": {
   "calls": 9,
   "max_seconds": 0.5,
   "mean_seconds": 0.12
  }
 }
}
```

## Move audit

PRISM_GW_U move runs: 2; delete-before-create: 0; done blocks after it: 0

```
[
 {
  "run": "bd-move-05-na__BASE_IDE__913",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "bd-move-05-na__PRISM_GW_U__913",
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
  "run": "v2-move-05__BASE_IDE__913",
  "final_families": [
   "move"
  ],
  "outcome": "unresolved"
 },
 {
  "run": "v2-move-05__PRISM_GW_U__913",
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
  "found_passed": 2,
  "found_failed": 9,
  "missed_passed": 0,
  "missed_failed": 0
 },
 "PRISM_GW_U": {
  "found_passed": 3,
  "found_failed": 7,
  "missed_passed": 0,
  "missed_failed": 1
 }
}
```

## Outcomes (descriptive; decide nothing)

```
{
 "BASE_IDE": {
  "resolved": 2,
  "stuck": 6,
  "unresolved": 3
 },
 "PRISM_GW_U": {
  "resolved": 3,
  "stuck": 6,
  "unresolved": 2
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
