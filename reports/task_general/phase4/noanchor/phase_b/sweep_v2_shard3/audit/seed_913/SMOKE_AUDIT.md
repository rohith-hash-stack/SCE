# Phase B smoke audit (seed 913, 20 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 20/144 scored; errors 0; model_error 0; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': ['go_to_definition', 'hover', 'get_errors'], 'PRISM_GW_U': ['go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 0, 'PRISM_GW_U': 0} |
| 3_context | PASS | BASE_IDE: max 27199, p50 6517, p95 26963, stubbed 15; PRISM_GW_U: max 17703, p50 6863, p95 14651, stubbed 0; over 30720: 0 runs; guard errors 0; Ollama log truncations 0; min server/harness ratio 0.9494 |
| 4_leaks | PASS | 0 runs failing; p2p naming an anchor 2; snoop attempts 0; original rule: 0 runs |
| 5_gateway | PASS | 10 U runs; 9 definition changes; 9 commits; failing 0; exceptions 0 |
| 6_cost | FAIL | mean s/run {'BASE_IDE': 1123.9, 'PRISM_GW_U': 684.7}; projected 76.4 GPU-h (8 sessions, 80.4 with setup); limit 70.0 |

## Re-smoke bar: **PASS**

- zero-edit runs 1 / 20 (at most 4)
- turn-cap runs 8 / 20 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 0 | 4 | 0 | 0 | 27 | 12 | 16 | 11 | 10 |
| PRISM_GW_U | 1 | 4 | 1 | 9 | 8 | 1 | 3 | 5 | 3 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bd-delete-04` (pre-step): 204 -> 204; dropped []
- `bd-delete-10` (pre-step): 745 -> 745; dropped []
- `bd-signature-03` (pre-step): 997 -> 997; dropped []
- `p3-hidden-05-na` (pre-step): 94 -> 94; dropped []
- `v2-delete-11` (pre-step): 30 -> 30; dropped []
- `v2-delete-16` (pre-step): 217 -> 217; dropped []
- `v2-delete-21` (pre-step): 166 -> 166; dropped []
- `v2-rename-01` (pre-step): 27 -> 27; dropped []
- `v2-rename-09` (pre-step): 24 -> 24; dropped []
- `v2-signature-15` (pre-step): 25 -> 25; dropped []

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 2070,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 2784,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 9,
  "query_seconds_mean": 0.094,
  "reembed_chunks": 1,
  "reembed_seconds": 0.39,
  "reembed_max_seconds": 0.39
 },
 "PRISM_GW_U": {
  "queries": 9,
  "query_seconds_mean": 0.096,
  "reembed_chunks": 1,
  "reembed_seconds": 0.38,
  "reembed_max_seconds": 0.38
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "workspace_symbol": {
   "calls": 2,
   "max_seconds": 0.3,
   "mean_seconds": 0.3
  },
  "find_references": {
   "calls": 3,
   "max_seconds": 1.9,
   "mean_seconds": 1.0
  },
  "semantic_search": {
   "calls": 9,
   "max_seconds": 0.5,
   "mean_seconds": 0.11
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 3,
   "max_seconds": 2.4,
   "mean_seconds": 1.27
  },
  "prism_find_references": {
   "calls": 10,
   "max_seconds": 1.7,
   "mean_seconds": 1.27
  },
  "prism_change_context": {
   "calls": 4,
   "max_seconds": 0.6,
   "mean_seconds": 0.45
  },
  "semantic_search": {
   "calls": 9,
   "max_seconds": 0.5,
   "mean_seconds": 0.13
  }
 }
}
```

## Move audit

PRISM_GW_U move runs: 0; delete-before-create: 0; done blocks after it: 0

```
[]
```

## Anchor discovery (2×2, descriptive)

```
{
 "BASE_IDE": {
  "found_passed": 2,
  "found_failed": 7,
  "missed_passed": 0,
  "missed_failed": 1
 },
 "PRISM_GW_U": {
  "found_passed": 2,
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
  "budget": 1,
  "resolved": 2,
  "stuck": 4,
  "unresolved": 3
 },
 "PRISM_GW_U": {
  "resolved": 2,
  "stuck": 4,
  "unresolved": 4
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
