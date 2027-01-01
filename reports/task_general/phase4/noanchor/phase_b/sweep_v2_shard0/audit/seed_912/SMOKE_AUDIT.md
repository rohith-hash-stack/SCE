# Phase B smoke audit (seed 912, 18 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 18/144 scored; errors 0; model_error 0; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': ['lexical_search', 'go_to_definition', 'hover', 'get_errors'], 'PRISM_GW_U': ['lexical_search', 'go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 0, 'PRISM_GW_U': 0} |
| 3_context | PASS | BASE_IDE: max 15121, p50 5822, p95 14806, stubbed 0; PRISM_GW_U: max 22984, p50 7108, p95 22681, stubbed 0; over 30720: 0 runs; guard errors 0; Ollama log truncations 0; min server/harness ratio 0.9364 |
| 4_leaks | PASS | 0 runs failing; p2p naming an anchor 2; snoop attempts 0; original rule: 1 runs |
| 5_gateway | PASS | 9 U runs; 6 definition changes; 6 commits; failing 0; exceptions 0 |
| 6_cost | PASS | mean s/run {'BASE_IDE': 503.5, 'PRISM_GW_U': 913.7}; projected 59.8 GPU-h (6 sessions, 62.8 with setup); limit 70.0 |

## Re-smoke bar: **PASS**

- zero-edit runs 2 / 18 (at most 4)
- turn-cap runs 5 / 18 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 1 | 4 | 0 | 0 | 41 | 30 | 26 | 15 | 14 |
| PRISM_GW_U | 1 | 1 | 0 | 0 | 22 | 16 | 16 | 6 | 13 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bd-delete-08` (pre-step): 200 -> 200; dropped []
- `bd-move-02-na` (pre-step): 33 -> 33; dropped []
- `p3-hidden-11-na` (pre-step): 58 -> 58; dropped []
- `p3-hidden-12-na` (pre-step): 168 -> 168; dropped []
- `v2-delete-22` (pre-step): 113 -> 113; dropped []
- `v2-delete-23` (pre-step): 80 -> 80; dropped []
- `v2-move-07` (pre-step): 14 -> 14; dropped []
- `v2-signature-04` (pre-step): 109 -> 109; dropped []
- `v2-signature-10` (pre-step): 15 -> 15; dropped []

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 1737,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 1802,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 8,
  "query_seconds_mean": 0.165,
  "reembed_chunks": 2,
  "reembed_seconds": 0.77,
  "reembed_max_seconds": 0.412
 },
 "PRISM_GW_U": {
  "queries": 7,
  "query_seconds_mean": 0.168,
  "reembed_chunks": 2,
  "reembed_seconds": 0.71,
  "reembed_max_seconds": 0.409
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "workspace_symbol": {
   "calls": 14,
   "max_seconds": 1.6,
   "mean_seconds": 0.74
  },
  "find_references": {
   "calls": 14,
   "max_seconds": 2.0,
   "mean_seconds": 0.67
  },
  "semantic_search": {
   "calls": 8,
   "max_seconds": 0.5,
   "mean_seconds": 0.19
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 4,
   "max_seconds": 3.6,
   "mean_seconds": 1.43
  },
  "prism_find_references": {
   "calls": 41,
   "max_seconds": 1.8,
   "mean_seconds": 0.76
  },
  "prism_change_context": {
   "calls": 6,
   "max_seconds": 1.4,
   "mean_seconds": 0.73
  },
  "semantic_search": {
   "calls": 7,
   "max_seconds": 0.5,
   "mean_seconds": 0.19
  }
 }
}
```

## Move audit

PRISM_GW_U move runs: 2; delete-before-create: 0; done blocks after it: 0

```
[
 {
  "run": "bd-move-02-na__BASE_IDE__912",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "bd-move-02-na__PRISM_GW_U__912",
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
  "run": "v2-move-07__BASE_IDE__912",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "v2-move-07__PRISM_GW_U__912",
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
  "found_passed": 2,
  "found_failed": 7,
  "missed_passed": 0,
  "missed_failed": 0
 },
 "PRISM_GW_U": {
  "found_passed": 5,
  "found_failed": 4,
  "missed_passed": 0,
  "missed_failed": 0
 }
}
```

## Outcomes (descriptive; decide nothing)

```
{
 "BASE_IDE": {
  "resolved": 2,
  "stuck": 4,
  "unresolved": 3
 },
 "PRISM_GW_U": {
  "budget": 1,
  "resolved": 5,
  "stuck": 1,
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
