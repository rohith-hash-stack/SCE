# Phase B smoke audit (seed 912, 16 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 16/144 scored; errors 0; model_error 0; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': ['go_to_definition', 'hover', 'get_errors'], 'PRISM_GW_U': ['lexical_search', 'outline', 'go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 2, 'PRISM_GW_U': 0} |
| 3_context | PASS | BASE_IDE: max 20484, p50 6550, p95 16060, stubbed 0; PRISM_GW_U: max 19411, p50 6653, p95 18546, stubbed 0; over 30720: 0 runs; guard errors 0; Ollama log truncations 0; min server/harness ratio 0.9426 |
| 4_leaks | PASS | 0 runs failing; p2p naming an anchor 3; snoop attempts 0; original rule: 1 runs |
| 5_gateway | FAIL | 8 U runs; 7 definition changes; 6 commits; failing 1; exceptions 0 |
| 6_cost | PASS | mean s/run {'BASE_IDE': 633.4, 'PRISM_GW_U': 855.0}; projected 62.8 GPU-h (6 sessions, 65.8 with setup); limit 70.0 |

## Re-smoke bar: **PASS**

- zero-edit runs 3 / 16 (at most 4)
- turn-cap runs 8 / 16 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 2 | 4 | 1 | 2 | 44 | 28 | 22 | 22 | 2 |
| PRISM_GW_U | 1 | 4 | 0 | 0 | 18 | 10 | 12 | 6 | 9 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bd-delete-06` (pre-step): 102 -> 102; dropped []
- `p3-hidden-07-na` (pre-step): 102 -> 102; dropped []
- `v2-delete-07` (pre-step): 157 -> 157; dropped []
- `v2-delete-11` (pre-step): 30 -> 30; dropped []
- `v2-delete-21` (pre-step): 166 -> 166; dropped []
- `v2-move-01` (pre-step): 113 -> 113; dropped []
- `v2-rename-11` (pre-step): 32 -> 32; dropped []
- `v2-signature-02` (pre-step): 5 -> 5; dropped []

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 2811,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 2986,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 8,
  "query_seconds_mean": 0.14,
  "reembed_chunks": 1,
  "reembed_seconds": 0.39,
  "reembed_max_seconds": 0.39
 },
 "PRISM_GW_U": {
  "queries": 9,
  "query_seconds_mean": 0.146,
  "reembed_chunks": 1,
  "reembed_seconds": 0.62,
  "reembed_max_seconds": 0.621
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "workspace_symbol": {
   "calls": 5,
   "max_seconds": 1.4,
   "mean_seconds": 1.12
  },
  "find_references": {
   "calls": 4,
   "max_seconds": 1.9,
   "mean_seconds": 1.25
  },
  "semantic_search": {
   "calls": 8,
   "max_seconds": 0.5,
   "mean_seconds": 0.16
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 39,
   "max_seconds": 8.4,
   "mean_seconds": 1.63
  },
  "prism_find_references": {
   "calls": 7,
   "max_seconds": 2.4,
   "mean_seconds": 1.16
  },
  "prism_change_context": {
   "calls": 3,
   "max_seconds": 0.7,
   "mean_seconds": 0.57
  },
  "semantic_search": {
   "calls": 9,
   "max_seconds": 0.8,
   "mean_seconds": 0.19
  }
 }
}
```

## Move audit

PRISM_GW_U move runs: 1; delete-before-create: 0; done blocks after it: 0

```
[
 {
  "run": "v2-move-01__BASE_IDE__912",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "v2-move-01__PRISM_GW_U__912",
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
  "found_failed": 2,
  "missed_passed": 0,
  "missed_failed": 2
 },
 "PRISM_GW_U": {
  "found_passed": 3,
  "found_failed": 4,
  "missed_passed": 0,
  "missed_failed": 1
 }
}
```

## Outcomes (descriptive; decide nothing)

```
{
 "BASE_IDE": {
  "resolved": 4,
  "stuck": 4
 },
 "PRISM_GW_U": {
  "resolved": 3,
  "stuck": 4,
  "unresolved": 1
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
| G1 | `check_5` | FAIL | ['v2-delete-11__PRISM_GW_U__912'] |
| G6 | `check_4` | PASS | 0 run(s) failing |
| A3 | `check_3` | PASS |  |
| A3 | `check_4` | PASS | 0 run(s) failing |
| A3 | `check_5` | FAIL | ['v2-delete-11__PRISM_GW_U__912'] |

2 failing row(s). Pre-run items are checked by the tests and the cell's pre-flight; manual items: P8, A7.
