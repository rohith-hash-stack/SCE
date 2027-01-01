# Shard 2 of 6 (plan 1d91a1d27879, base bc582b4f)

# No-anchor v2 sweep: session 2, 40/40 runs

- code `d67c1d5b26a5`, config sha `50650ee60bb1`, cell 7.39 h; stopped: no (ran out of work)
- given up after 2 failed attempts: none

## Checks 3 / 4 / 5 per seed (smoke_audit, cumulative)

| seed | 3 context | 4 leaks | 5 gateway |
|---|---|---|---|
| 912 | PASS | PASS | FAIL ['v2-delete-11__PRISM_GW_U__912'] |
| 913 | PASS | PASS | PASS |

## This session (40 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 20 | 9 | 11 | 8 | 2 | 0 | 20484 | 61 (35 / 26) | 12 | 86 / 315 | 1 / 2 / 1 |
| PRISM_GW_U | 20 | 11 | 15 | 5 | 1 | 0 | 19411 | 21 (10 / 11) | 12 | 57 / 315 | 0 / 0 / 0 |

PRISM_GW_U gateway: 18 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 1 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 20 pair checks, 0 failing.

## Cumulative (40 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 20 | 9 | 11 | 8 | 2 | 0 | 20484 | 61 (35 / 26) | 12 | 86 / 315 | 1 / 2 / 1 |
| PRISM_GW_U | 20 | 11 | 15 | 5 | 1 | 0 | 19411 | 21 (10 / 11) | 12 | 57 / 315 | 0 / 0 / 0 |

PRISM_GW_U gateway: 18 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 1 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 20 pair checks, 0 failing.

## Mechanism checklist (post-run; `mechanisms.py`, `docs/r4/phase4/noanchor_mechanism_checklist.md`)

| item | audit | result | detail |
|---|---|---|---|
| S4 | `filter_parity` | PASS | 20 pair checks, 0 failing |
| F2 | `check_4` | PASS | 2 seed(s) audited |
| F3 | `check_4` | PASS | 2 seed(s) audited |
| F7 | `scratch_removed` | PASS | 1 created, 1 removed before scoring |
| F8 | `check_4` | PASS | 2 seed(s) audited |
| H3 | `check_3` | PASS | 2 seed(s) audited |
| H4 | `cycle` | INFO | {'BASE_IDE': {'fired': 61, 'on_compacted': 35, 'uncompacted': 26, 'edit_within_5': 12}, 'PRISM_GW_U': {'fired': 21, 'on_compacted': 10, 'uncompacted': 11, 'edit_within_5': 12}} (informational) |
| G1 | `check_5` | FAIL | failing by seed: {912: ['v2-delete-11__PRISM_GW_U__912']} |
| G2 | `blocked_done_cap` | INFO | 0 cap hit(s); 0 not_in_start skipped; 1 target_unresolved (informational) |
| G6 | `check_4` | PASS | 2 seed(s) audited |
| A3 | `check_3` | PASS | 2 seed(s) audited |
| A3 | `check_4` | PASS | 2 seed(s) audited |
| A3 | `check_5` | FAIL | failing by seed: {912: ['v2-delete-11__PRISM_GW_U__912']} |
| A5 | `given_up` | PASS | given up: none |

2 failing row(s). Pre-run items are checked by the tests and the cell's pre-flight; manual items: P8, A7.
