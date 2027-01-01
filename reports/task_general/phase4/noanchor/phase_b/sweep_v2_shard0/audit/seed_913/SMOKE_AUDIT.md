# Phase B smoke audit (seed 913, 22 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 22/144 scored; errors 0; model_error 0; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': ['get_errors'], 'PRISM_GW_U': ['go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 0, 'PRISM_GW_U': 0} |
| 3_context | PASS | BASE_IDE: max 22373, p50 6873, p95 21419, stubbed 0; PRISM_GW_U: max 16484, p50 6830, p95 15020, stubbed 0; over 30720: 0 runs; guard errors 0; Ollama log truncations 0; min server/harness ratio 0.9246 |
| 4_leaks | PASS | 0 runs failing; p2p naming an anchor 3; snoop attempts 0; original rule: 0 runs |
| 5_gateway | PASS | 11 U runs; 10 definition changes; 10 commits; failing 0; exceptions 0 |
| 6_cost | PASS | mean s/run {'BASE_IDE': 542.1, 'PRISM_GW_U': 600.6}; projected 48.2 GPU-h (5 sessions, 50.7 with setup); limit 70.0 |

## Re-smoke bar: **FAIL**

- zero-edit runs 4 / 22 (at most 4)
- turn-cap runs 13 / 22 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 3 | 8 | 0 | 0 | 49 | 32 | 32 | 17 | 9 |
| PRISM_GW_U | 1 | 5 | 0 | 0 | 29 | 9 | 21 | 8 | 18 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bd-move-08-na` (pre-step): 8 -> 8; dropped []
- `bd-signature-01` (pre-step): 388 -> 388; dropped []
- `v2-delete-10` (pre-step): 56 -> 56; dropped []
- `v2-move-02` (pre-step): 18 -> 18; dropped []
- `v2-move-14` (pre-step): 7 -> 7; dropped []
- `v2-rename-11` (pre-step): 32 -> 32; dropped []
- `v2-signature-05` (pre-step): 39 -> 39; dropped []
- `v2-signature-06` (pre-step): 31 -> 31; dropped []
- `v2-signature-07` (pre-step): 32 -> 32; dropped []
- `v2-signature-09` (pre-step): 24 -> 24; dropped []
- `v2-signature-17` (pre-step): 121 -> 121; dropped []

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 3277,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 1746,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 11,
  "query_seconds_mean": 0.088,
  "reembed_chunks": 1,
  "reembed_seconds": 0.32,
  "reembed_max_seconds": 0.323
 },
 "PRISM_GW_U": {
  "queries": 11,
  "query_seconds_mean": 0.093,
  "reembed_chunks": 1,
  "reembed_seconds": 0.35,
  "reembed_max_seconds": 0.354
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "go_to_definition": {
   "calls": 3,
   "max_seconds": 28.6,
   "mean_seconds": 9.93
  },
  "hover": {
   "calls": 1,
   "max_seconds": 1.1,
   "mean_seconds": 1.1
  },
  "workspace_symbol": {
   "calls": 16,
   "max_seconds": 6.3,
   "mean_seconds": 1.54
  },
  "find_references": {
   "calls": 3,
   "max_seconds": 1.8,
   "mean_seconds": 1.5
  },
  "semantic_search": {
   "calls": 11,
   "max_seconds": 0.4,
   "mean_seconds": 0.13
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 1,
   "max_seconds": 3.5,
   "mean_seconds": 3.5
  },
  "prism_find_references": {
   "calls": 13,
   "max_seconds": 4.4,
   "mean_seconds": 1.32
  },
  "prism_change_context": {
   "calls": 6,
   "max_seconds": 0.5,
   "mean_seconds": 0.32
  },
  "semantic_search": {
   "calls": 11,
   "max_seconds": 0.5,
   "mean_seconds": 0.13
  }
 }
}
```

## Move audit

PRISM_GW_U move runs: 3; delete-before-create: 0; done blocks after it: 0

```
[
 {
  "run": "bd-move-08-na__BASE_IDE__913",
  "final_families": [
   "move"
  ],
  "outcome": "stuck"
 },
 {
  "run": "bd-move-08-na__PRISM_GW_U__913",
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
  "run": "v2-move-02__BASE_IDE__913",
  "final_families": [],
  "outcome": "stuck"
 },
 {
  "run": "v2-move-02__PRISM_GW_U__913",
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
  "run": "v2-move-14__BASE_IDE__913",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "v2-move-14__PRISM_GW_U__913",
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
  "found_failed": 6,
  "missed_passed": 0,
  "missed_failed": 2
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
  "resolved": 3,
  "stuck": 8
 },
 "PRISM_GW_U": {
  "resolved": 3,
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
