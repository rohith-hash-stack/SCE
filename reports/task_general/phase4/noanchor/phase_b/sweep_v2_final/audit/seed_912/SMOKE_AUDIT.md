# Phase B smoke audit (seed 912, 144 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | PASS | 144/144 scored; errors 0; model_error 0; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': [], 'PRISM_GW_U': ['go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 4, 'PRISM_GW_U': 0} |
| 3_context | PASS | BASE_IDE: max 20484, p50 6250, p95 14806, stubbed 0; PRISM_GW_U: max 26272, p50 6676, p95 18546, stubbed 10; over 30720: 0 runs; guard errors 0; Ollama log truncations 0; min server/harness ratio 0.9156 |
| 4_leaks | FAIL | 2 runs failing; p2p naming an anchor 28; snoop attempts 0; original rule: 5 runs |
| 5_gateway | FAIL | 72 U runs; 66 definition changes; 65 commits; failing 1; exceptions 0 |
| 6_cost | PASS | mean s/run {'BASE_IDE': 514.6, 'PRISM_GW_U': 660.8}; projected 49.6 GPU-h (5 sessions, 52.1 with setup); limit 70.0 |

## Re-smoke bar: **FAIL**

- zero-edit runs 21 / 144 (at most 4)
- turn-cap runs 62 / 144 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 11 | 39 | 1 | 2 | 313 | 200 | 204 | 109 | 75 |
| PRISM_GW_U | 10 | 23 | 0 | 0 | 144 | 79 | 112 | 32 | 49 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bd-delete-01` (pre-step): 199 -> 199; dropped []
- `bd-delete-03` (pre-step): 197 -> 197; dropped []
- `bd-delete-04` (pre-step): 204 -> 204; dropped []
- `bd-delete-05` (pre-step): 6991 -> 6991; dropped []
- `bd-delete-06` (pre-step): 102 -> 102; dropped []
- `bd-delete-08` (pre-step): 200 -> 200; dropped []
- `bd-delete-10` (pre-step): 745 -> 745; dropped []
- `bd-move-01-na` (pre-step): 61 -> 61; dropped []
- `bd-move-02-na` (pre-step): 33 -> 33; dropped []
- `bd-move-03-na` (pre-step): 18 -> 18; dropped []
- `bd-move-04-na` (pre-step): 2 -> 2; dropped []
- `bd-move-05-na` (pre-step): 17 -> 17; dropped []
- `bd-move-06-na` (pre-step): 1 -> 1; dropped []
- `bd-move-07-na` (pre-step): 4 -> 4; dropped []
- `bd-move-08-na` (pre-step): 8 -> 8; dropped []
- `bd-signature-01` (pre-step): 388 -> 388; dropped []
- `bd-signature-02` (pre-step): 499 -> 499; dropped []
- `bd-signature-03` (pre-step): 997 -> 997; dropped []
- `bd-signature-04` (pre-step): 113 -> 113; dropped []
- `bd-signature-08` (pre-step): 7 -> 7; dropped []
- `p3-hidden-05-na` (pre-step): 94 -> 94; dropped []
- `p3-hidden-07-na` (pre-step): 102 -> 102; dropped []
- `p3-hidden-08` (pre-step): 97 -> 97; dropped []
- `p3-hidden-10-na` (pre-step): 32 -> 32; dropped []
- `p3-hidden-11-na` (pre-step): 58 -> 58; dropped []
- `p3-hidden-12-na` (pre-step): 168 -> 168; dropped []
- `p3-hidden-14` (pre-step): 87 -> 87; dropped []
- `v2-delete-01` (pre-step): 968 -> 968; dropped []
- `v2-delete-07` (pre-step): 157 -> 157; dropped []
- `v2-delete-10` (pre-step): 56 -> 56; dropped []
- `v2-delete-11` (pre-step): 30 -> 30; dropped []
- `v2-delete-12` (pre-step): 721 -> 721; dropped []
- `v2-delete-16` (pre-step): 217 -> 217; dropped []
- `v2-delete-18` (pre-step): 162 -> 162; dropped []
- `v2-delete-20` (pre-step): 56 -> 56; dropped []
- `v2-delete-21` (pre-step): 166 -> 166; dropped []
- `v2-delete-22` (pre-step): 113 -> 113; dropped []
- `v2-delete-23` (pre-step): 80 -> 80; dropped []
- `v2-move-01` (pre-step): 113 -> 113; dropped []
- `v2-move-02` (pre-step): 18 -> 18; dropped []
- `v2-move-03` (pre-step): 75 -> 75; dropped []
- `v2-move-04` (pre-step): 7 -> 7; dropped []
- `v2-move-05` (pre-step): 12 -> 12; dropped []
- `v2-move-06` (pre-step): 117 -> 117; dropped []
- `v2-move-07` (pre-step): 14 -> 14; dropped []
- `v2-move-12` (pre-step): 23 -> 23; dropped []
- `v2-move-14` (pre-step): 7 -> 7; dropped []
- `v2-move-15` (pre-step): 1 -> 1; dropped []
- `v2-move-16` (pre-step): 4 -> 4; dropped []
- `v2-rename-01` (pre-step): 27 -> 27; dropped []
- `v2-rename-07` (pre-step): 29 -> 29; dropped []
- `v2-rename-08` (pre-step): 6 -> 6; dropped []
- `v2-rename-09` (pre-step): 24 -> 24; dropped []
- `v2-rename-10` (pre-step): 9 -> 9; dropped []
- `v2-rename-11` (pre-step): 32 -> 32; dropped []
- `v2-rename-13` (pre-step): 313 -> 313; dropped []
- `v2-rename-14` (pre-step): 51524 -> 51524; dropped []
- `v2-rename-16` (pre-step): 600 -> 600; dropped []
- `v2-rename-20` (pre-step): 51 -> 51; dropped []
- `v2-rename-25` (pre-step): 21 -> 21; dropped []
- `v2-signature-02` (pre-step): 5 -> 5; dropped []
- `v2-signature-04` (pre-step): 109 -> 109; dropped []
- `v2-signature-05` (pre-step): 39 -> 39; dropped []
- `v2-signature-06` (pre-step): 31 -> 31; dropped []
- `v2-signature-07` (pre-step): 32 -> 32; dropped []
- `v2-signature-09` (pre-step): 24 -> 24; dropped []
- `v2-signature-10` (pre-step): 15 -> 15; dropped []
- `v2-signature-11` (pre-step): 17 -> 17; dropped []
- `v2-signature-14` (pre-step): 18 -> 18; dropped []
- `v2-signature-15` (pre-step): 25 -> 25; dropped []
- `v2-signature-16` (pre-step): 121 -> 121; dropped []
- `v2-signature-17` (pre-step): 121 -> 121; dropped []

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
  "queries": 65,
  "query_seconds_mean": 0.094,
  "reembed_chunks": 6,
  "reembed_seconds": 2.14,
  "reembed_max_seconds": 0.412
 },
 "PRISM_GW_U": {
  "queries": 66,
  "query_seconds_mean": 0.103,
  "reembed_chunks": 7,
  "reembed_seconds": 2.82,
  "reembed_max_seconds": 0.621
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "go_to_definition": {
   "calls": 4,
   "max_seconds": 1.6,
   "mean_seconds": 1.0
  },
  "hover": {
   "calls": 3,
   "max_seconds": 0.9,
   "mean_seconds": 0.83
  },
  "workspace_symbol": {
   "calls": 48,
   "max_seconds": 7.3,
   "mean_seconds": 1.49
  },
  "find_references": {
   "calls": 36,
   "max_seconds": 13.6,
   "mean_seconds": 1.85
  },
  "semantic_search": {
   "calls": 65,
   "max_seconds": 0.5,
   "mean_seconds": 0.12
  }
 },
 "PRISM_GW_U": {
  "workspace_symbol": {
   "calls": 71,
   "max_seconds": 8.4,
   "mean_seconds": 1.48
  },
  "prism_find_references": {
   "calls": 127,
   "max_seconds": 2.7,
   "mean_seconds": 0.92
  },
  "prism_change_context": {
   "calls": 33,
   "max_seconds": 3.4,
   "mean_seconds": 0.59
  },
  "semantic_search": {
   "calls": 66,
   "max_seconds": 0.8,
   "mean_seconds": 0.13
  }
 }
}
```

## Move audit

PRISM_GW_U move runs: 19; delete-before-create: 0; done blocks after it: 0

```
[
 {
  "run": "bd-move-01-na__BASE_IDE__912",
  "final_families": [],
  "outcome": "unresolved"
 },
 {
  "run": "bd-move-01-na__PRISM_GW_U__912",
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
  "run": "bd-move-03-na__BASE_IDE__912",
  "final_families": [],
  "outcome": "stuck"
 },
 {
  "run": "bd-move-03-na__PRISM_GW_U__912",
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
  "run": "bd-move-05-na__BASE_IDE__912",
  "final_families": [
   "move"
  ],
  "outcome": "resolved"
 },
 {
  "run": "bd-move-05-na__PRISM_GW_U__912",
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
  "run": "v2-move-04__BASE_IDE__912",
  "final_families": [
   "move"
  ],
  "outcome": "unresolved"
 },
 {
  "run": "v2-move-04__PRISM_GW_U__912",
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
  "run": "v2-move-05__BASE_IDE__912",
  "final_families": [
   "move"
  ],
  "outcome": "unresolved"
 },
 {
  "run": "v2-move-05__PRISM_GW_U__912",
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
 },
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
  "outc
```

## Anchor discovery (2×2, descriptive)

```
{
 "BASE_IDE": {
  "found_passed": 18,
  "found_failed": 46,
  "missed_passed": 0,
  "missed_failed": 8
 },
 "PRISM_GW_U": {
  "found_passed": 29,
  "found_failed": 33,
  "missed_passed": 0,
  "missed_failed": 10
 }
}
```

## Outcomes (descriptive; decide nothing)

```
{
 "BASE_IDE": {
  "resolved": 18,
  "stuck": 39,
  "unresolved": 15
 },
 "PRISM_GW_U": {
  "budget": 2,
  "resolved": 29,
  "stuck": 23,
  "unresolved": 18
 }
}
```

## Mechanism checklist (post-run; `mechanisms.py`, `docs/r4/phase4/noanchor_mechanism_checklist.md`)

| item | audit | result | detail |
|---|---|---|---|
| F2 | `check_4` | FAIL | 2 run(s) failing |
| F3 | `check_4` | FAIL | 2 run(s) failing |
| F8 | `check_4` | FAIL | 2 run(s) failing |
| H3 | `check_3` | PASS |  |
| G1 | `check_5` | FAIL | ['v2-delete-11__PRISM_GW_U__912'] |
| G6 | `check_4` | FAIL | 2 run(s) failing |
| A3 | `check_3` | PASS |  |
| A3 | `check_4` | FAIL | 2 run(s) failing |
| A3 | `check_5` | FAIL | ['v2-delete-11__PRISM_GW_U__912'] |

7 failing row(s). Pre-run items are checked by the tests and the cell's pre-flight; manual items: P8, A7.
