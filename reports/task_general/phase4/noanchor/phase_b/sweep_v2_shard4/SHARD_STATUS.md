# Shard 4 of 6 (plan 1d91a1d27879, base bc582b4f)

# No-anchor v2 sweep: session 1, 42/42 runs

- code `d67c1d5b26a5`, config sha `50650ee60bb1`, cell 7.04 h; stopped: no (ran out of work)
- given up after 2 failed attempts: none

## Checks 3 / 4 / 5 per seed (smoke_audit, cumulative)

| seed | 3 context | 4 leaks | 5 gateway |
|---|---|---|---|
| 912 | PASS | PASS | PASS |
| 913 | PASS | PASS | PASS |

## This session (42 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 21 | 4 | 8 | 13 | 3 | 0 | 14448 | 92 (57 / 35) | 31 | 66 / 252 | 0 / 0 / 0 |
| PRISM_GW_U | 21 | 5 | 13 | 7 | 2 | 0 | 26272 | 23 (7 / 16) | 9 | 46 / 264 | 0 / 0 / 0 |

PRISM_GW_U gateway: 25 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 0 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 21 pair checks, 0 failing.

## Cumulative (42 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 21 | 4 | 8 | 13 | 3 | 0 | 14448 | 92 (57 / 35) | 31 | 66 / 252 | 0 / 0 / 0 |
| PRISM_GW_U | 21 | 5 | 13 | 7 | 2 | 0 | 26272 | 23 (7 / 16) | 9 | 46 / 264 | 0 / 0 / 0 |

PRISM_GW_U gateway: 25 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 0 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 21 pair checks, 0 failing.

## Mechanism checklist (post-run; `mechanisms.py`, `docs/r4/phase4/noanchor_mechanism_checklist.md`)

| item | audit | result | detail |
|---|---|---|---|
| S4 | `filter_parity` | PASS | 21 pair checks, 0 failing |
| F2 | `check_4` | PASS | 2 seed(s) audited |
| F3 | `check_4` | PASS | 2 seed(s) audited |
| F7 | `scratch_removed` | PASS | 0 created, 0 removed before scoring |
| F8 | `check_4` | PASS | 2 seed(s) audited |
| H3 | `check_3` | PASS | 2 seed(s) audited |
| H4 | `cycle` | INFO | {'BASE_IDE': {'fired': 92, 'on_compacted': 57, 'uncompacted': 35, 'edit_within_5': 31}, 'PRISM_GW_U': {'fired': 23, 'on_compacted': 7, 'uncompacted': 16, 'edit_within_5': 9}} (informational) |
| G1 | `check_5` | PASS | 2 seed(s) audited |
| G2 | `blocked_done_cap` | INFO | 0 cap hit(s); 0 not_in_start skipped; 0 target_unresolved (informational) |
| G6 | `check_4` | PASS | 2 seed(s) audited |
| A3 | `check_3` | PASS | 2 seed(s) audited |
| A3 | `check_4` | PASS | 2 seed(s) audited |
| A3 | `check_5` | PASS | 2 seed(s) audited |
| A5 | `given_up` | PASS | given up: none |

0 failing row(s). Pre-run items are checked by the tests and the cell's pre-flight; manual items: P8, A7.
