# Phase B smoke audit (seed 912, 10 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 10/144 scored; errors 0; model_error 0; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': ['lexical_search', 'go_to_definition', 'hover', 'get_errors'], 'PRISM_GW_U': ['lexical_search', 'go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 0, 'PRISM_GW_U': 0} |
| 3_context | PASS | BASE_IDE: max 12218, p50 7396, p95 11802, stubbed 0; PRISM_GW_U: max 14312, p50 6767, p95 13407, stubbed 0; over 30720: 0 runs; guard errors 0; Ollama log truncations 0; min server/harness ratio 0.9244 |
| 4_leaks | PASS | 0 runs failing; p2p naming an anchor 3; snoop attempts 0; original rule: 0 runs |
| 5_gateway | PASS | 5 U runs; 4 definition changes; 4 commits; failing 0; exceptions 0 |
| 6_cost | PASS | mean s/run {'BASE_IDE': 402.8, 'PRISM_GW_U': 443.1}; projected 35.7 GPU-h (4 sessions, 37.7 with setup); limit 70.0 |

## Re-smoke bar: **PASS**

- zero-edit runs 2 / 10 (at most 4)
- turn-cap runs 5 / 10 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 1 | 4 | 0 | 0 | 7 | 3 | 6 | 1 | 3 |
| PRISM_GW_U | 1 | 1 | 0 | 0 | 19 | 12 | 18 | 1 | 3 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bd-move-06-na` (pre-step): 1 -> 1; dropped []
- `bd-signature-03` (pre-step): 997 -> 997; dropped []
- `v2-rename-08` (pre-step): 6 -> 6; dropped []
- `v2-rename-09` (pre-step): 24 -> 24; dropped []
- `v2-signature-06` (pre-step): 31 -> 31; dropped []

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 1474,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 1579,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 4,
  "query_seconds_mean": 0.066,
  "reembed_chunks": 0,
  "reembed_seconds": 0.0,
  "reembed_max_seconds": 0.0
 },
 "PRISM_GW_U": {
  "queries": 4,
  "query_seconds_mean": 0.058,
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
  "workspace_symbol": {
   "calls": 1,
   "max_seconds": 0.8,
   "mean_seconds": 0.8
  },
  "find_references": {
   "calls": 3,
   "max_seconds": 12.6,
   "mean_seconds": 6.47
  },
  "semantic_search": {
   "calls": 4,
   "max_seconds": 0.1,
   "mean_seconds": 0.1
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 1,
   "max_seconds": 0.4,
   "mean_seconds": 0.4
  },
  "prism_find_references": {
   "calls": 5,
   "max_seconds": 1.6,
   "mean_seconds": 1.34
  },
  "prism_change_context": {
   "calls": 1,
   "max_seconds": 0.5,
   "mean_seconds": 0.5
  },
  "semantic_search": {
   "calls": 4,
   "max_seconds": 0.1,
   "mean_seconds": 0.1
  }
 }
}
```

## Move audit

PRISM_GW_U move runs: 1; delete-before-create: 0; done blocks after it: 0

```
[
 {
  "run": "bd-move-06-na__BASE_IDE__912",
  "final_families": [],
  "outcome": "stuck"
 },
 {
  "run": "bd-move-06-na__PRISM_GW_U__912",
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
  "found_passed": 0,
  "found_failed": 5,
  "missed_passed": 0,
  "missed_failed": 0
 },
 "PRISM_GW_U": {
  "found_passed": 3,
  "found_failed": 2,
  "missed_passed": 0,
  "missed_failed": 0
 }
}
```

## Outcomes (descriptive; decide nothing)

```
{
 "BASE_IDE": {
  "stuck": 4,
  "unresolved": 1
 },
 "PRISM_GW_U": {
  "resolved": 3,
  "stuck": 1,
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
| G1 | `check_5` | PASS | [] |
| G6 | `check_4` | PASS | 0 run(s) failing |
| A3 | `check_3` | PASS |  |
| A3 | `check_4` | PASS | 0 run(s) failing |
| A3 | `check_5` | PASS | [] |

0 failing row(s). Pre-run items are checked by the tests and the cell's pre-flight; manual items: P8, A7.
