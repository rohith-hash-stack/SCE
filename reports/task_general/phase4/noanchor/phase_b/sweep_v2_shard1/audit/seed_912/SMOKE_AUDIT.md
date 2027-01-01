# Phase B smoke audit (seed 912, 18 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 18/144 scored; errors 0; model_error 0; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': [], 'PRISM_GW_U': ['go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 0, 'PRISM_GW_U': 0} |
| 3_context | PASS | BASE_IDE: max 16214, p50 5880, p95 15065, stubbed 0; PRISM_GW_U: max 16570, p50 5662, p95 16247, stubbed 0; over 30720: 0 runs; guard errors 0; Ollama log truncations 0; min server/harness ratio 0.9355 |
| 4_leaks | PASS | 0 runs failing; p2p naming an anchor 4; snoop attempts 0; original rule: 0 runs |
| 5_gateway | PASS | 9 U runs; 7 definition changes; 7 commits; failing 0; exceptions 0 |
| 6_cost | PASS | mean s/run {'BASE_IDE': 642.4, 'PRISM_GW_U': 432.5}; projected 45.4 GPU-h (5 sessions, 47.9 with setup); limit 70.0 |

## Re-smoke bar: **PASS**

- zero-edit runs 0 / 18 (at most 4)
- turn-cap runs 7 / 18 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 0 | 4 | 0 | 0 | 33 | 13 | 21 | 12 | 8 |
| PRISM_GW_U | 0 | 3 | 0 | 0 | 16 | 10 | 12 | 4 | 5 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bd-move-04-na` (pre-step): 2 -> 2; dropped []
- `bd-move-07-na` (pre-step): 4 -> 4; dropped []
- `bd-signature-01` (pre-step): 388 -> 388; dropped []
- `p3-hidden-10-na` (pre-step): 32 -> 32; dropped []
- `v2-delete-16` (pre-step): 217 -> 217; dropped []
- `v2-move-02` (pre-step): 18 -> 18; dropped []
- `v2-rename-16` (pre-step): 600 -> 600; dropped []
- `v2-rename-25` (pre-step): 21 -> 21; dropped []
- `v2-signature-17` (pre-step): 121 -> 121; dropped []

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 1773,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 1922,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 7,
  "query_seconds_mean": 0.05,
  "reembed_chunks": 0,
  "reembed_seconds": 0.0,
  "reembed_max_seconds": 0.0
 },
 "PRISM_GW_U": {
  "queries": 9,
  "query_seconds_mean": 0.094,
  "reembed_chunks": 1,
  "reembed_seconds": 0.35,
  "reembed_max_seconds": 0.351
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "go_to_definition": {
   "calls": 1,
   "max_seconds": 0.7,
   "mean_seconds": 0.7
  },
  "hover": {
   "calls": 1,
   "max_seconds": 0.7,
   "mean_seconds": 0.7
  },
  "workspace_symbol": {
   "calls": 3,
   "max_seconds": 6.4,
   "mean_seconds": 2.93
  },
  "semantic_search": {
   "calls": 7,
   "max_seconds": 0.1,
   "mean_seconds": 0.1
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 5,
   "max_seconds": 6.2,
   "mean_seconds": 1.98
  },
  "prism_find_references": {
   "calls": 12,
   "max_seconds": 2.0,
   "mean_seconds": 1.12
  },
  "prism_change_context": {
   "calls": 6,
   "max_seconds": 0.4,
   "mean_seconds": 0.24
  },
  "semantic_search": {
   "calls": 9,
   "max_seconds": 0.4,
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
  "run": "bd-move-04-na__BASE_IDE__912",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "bd-move-04-na__PRISM_GW_U__912",
  "final_families": [],
  "commit_families": [],
  "delete_before_create": false,
  "done_blocks": [],
  "blocks_after_dbc": [],
  "outcome": "stuck"
 },
 {
  "run": "bd-move-07-na__BASE_IDE__912",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "bd-move-07-na__PRISM_GW_U__912",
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
  "run": "v2-move-02__BASE_IDE__912",
  "final_families": [
   "move"
  ],
  "outcome": "stuck"
 },
 {
  "run": "v2-move-02__PRISM_GW_U__912",
  "final_families": [],
  "commit_families": [],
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
  "found_passed": 4,
  "found_failed": 3,
  "missed_passed": 0,
  "missed_failed": 2
 },
 "PRISM_GW_U": {
  "found_passed": 4,
  "found_failed": 3,
  "missed_passed": 0,
  "missed_failed": 2
 }
}
```

## Outcomes (descriptive; decide nothing)

```
{
 "BASE_IDE": {
  "resolved": 4,
  "stuck": 4,
  "unresolved": 1
 },
 "PRISM_GW_U": {
  "resolved": 4,
  "stuck": 3,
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
