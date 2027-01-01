# Phase B smoke audit (seed 910, 16 runs): **FAIL**

| Check | Result | Detail |
|---|---|---|
| 1_infrastructure | FAIL | 16/16 scored; errors 0; model_error 4; re-runs 0 |
| 2_tools | PASS | unknown tool 0; never called {'BASE_IDE': ['lexical_search', 'go_to_definition', 'hover', 'get_errors'], 'PRISM_GW_U': ['lexical_search', 'go_to_definition', 'hover', 'get_errors']}; bad arguments {'BASE_IDE': 1, 'PRISM_GW_U': 0} |
| 3_context | FAIL | BASE_IDE: max 25853, p50 8639, p95 23995, stubbed 3; PRISM_GW_U: max 23288, p50 10691, p95 18189, stubbed 0; over 30720: 0 runs; guard errors 4; Ollama log truncations 0; min server/harness ratio 0.9312 |
| 4_leaks | PASS | 0 runs failing; p2p naming an anchor 0; snoop attempts 2; original rule: 0 runs |
| 5_gateway | PASS | 8 U runs; 0 definition changes; 0 commits; failing 0; exceptions 0 |
| 6_cost | PASS | mean s/run {'BASE_IDE': 830.6, 'PRISM_GW_U': 821.4}; projected 69.7 GPU-h (7 sessions, 73.2 with setup); limit 70.0 |

## Re-smoke bar: **FAIL**

- zero-edit runs 10 / 16 (at most 4)
- turn-cap runs 8 / 16 (at most 8)
- expected-test filter identical across the arms: True

| Arm | zero-edit | turn cap | scratch files | scratch test runs | cycle fired | on compacted read | re-sampled | fell back | edit within 5 turns |
|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 6 | 4 | 3 | 7 | 64 | 47 | 44 | 20 | 8 |
| PRISM_GW_U | 4 | 4 | 3 | 9 | 45 | 30 | 34 | 11 | 5 |

### Expected-test filter (one per task; dropped = absent at the start, or failing here)

- `bf-cattrs-4c20ab73` (pre-step): 4 -> 4; dropped []
- `bf-instructor-e9d5b84c` (pre-step): 29 -> 29; dropped []
- `bf-litestar-c5133fbd` (pre-step): 1 -> 1; dropped []
- `bf-packaging-5a7d3386` (pre-step): 1487 -> 1486; dropped ['tests.test_requirements.TestRequirementParsing::test_nonempty_arbitrary_version[===arbitrarystring , != 1.0]']
- `bf-pendulum-0a884dd3` (pre-step): 25 -> 25; dropped []
- `bf-pydantic-ai-26af64a2` (pre-step): 194 -> 194; dropped []
- `bf-sqlglot-b1528534` (pre-step): 75 -> 75; dropped []

## Resources

```
{
 "BASE_IDE": {
  "peak_rss_mb": 2986,
  "peak_vram_mb": 18762
 },
 "PRISM_GW_U": {
  "peak_rss_mb": 3013,
  "peak_vram_mb": 18762
 }
}
```

## Dense search

```
{
 "BASE_IDE": {
  "queries": 8,
  "query_seconds_mean": 0.154,
  "reembed_chunks": 1,
  "reembed_seconds": 0.35,
  "reembed_max_seconds": 0.347
 },
 "PRISM_GW_U": {
  "queries": 9,
  "query_seconds_mean": 0.146,
  "reembed_chunks": 1,
  "reembed_seconds": 0.3,
  "reembed_max_seconds": 0.302
 }
}
```

## Tool latency (s)

```
{
 "BASE_IDE": {
  "workspace_symbol": {
   "calls": 9,
   "max_seconds": 3.9,
   "mean_seconds": 1.34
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
   "max_seconds": 2.1,
   "mean_seconds": 1.27
  },
  "prism_find_references": {
   "calls": 2,
   "max_seconds": 0.2,
   "mean_seconds": 0.15
  },
  "prism_change_context": {
   "calls": 3,
   "max_seconds": 2.3,
   "mean_seconds": 1.5
  },
  "semantic_search": {
   "calls": 9,
   "max_seconds": 0.4,
   "mean_seconds": 0.19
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
  "found_passed": 0,
  "found_failed": 7,
  "missed_passed": 0,
  "missed_failed": 1
 },
 "PRISM_GW_U": {
  "found_passed": 0,
  "found_failed": 6,
  "missed_passed": 0,
  "missed_failed": 2
 }
}
```

## Outcomes (descriptive; decide nothing)

```
{
 "BASE_IDE": {
  "budget": 1,
  "error": 2,
  "stuck": 4,
  "unresolved": 1
 },
 "PRISM_GW_U": {
  "error": 2,
  "stuck": 4,
  "unresolved": 2
 }
}
```
