# Shard 1 of 6 (plan 1d91a1d27879, base bc582b4f)

# No-anchor v2 sweep: session 1, 40/40 runs

- code `d67c1d5b26a5`, config sha `50650ee60bb1`, cell 6.03 h; stopped: no (ran out of work)
- given up after 2 failed attempts: none

## Checks 3 / 4 / 5 per seed (smoke_audit, cumulative)

| seed | 3 context | 4 leaks | 5 gateway |
|---|---|---|---|
| 912 | PASS | PASS | PASS |
| 913 | PASS | PASS | PASS |

## This session (40 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 20 | 6 | 10 | 10 | 3 | 0 | 16214 | 94 (60 / 34) | 17 | 33 / 184 | 0 / 0 / 0 |
| PRISM_GW_U | 20 | 7 | 11 | 9 | 2 | 0 | 16703 | 88 (65 / 23) | 13 | 34 / 198 | 0 / 0 / 0 |

PRISM_GW_U gateway: 16 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 0 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 20 pair checks, 0 failing.

## Cumulative (40 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 20 | 6 | 10 | 10 | 3 | 0 | 16214 | 94 (60 / 34) | 17 | 33 / 184 | 0 / 0 / 0 |
| PRISM_GW_U | 20 | 7 | 11 | 9 | 2 | 0 | 16703 | 88 (65 / 23) | 13 | 34 / 198 | 0 / 0 / 0 |

PRISM_GW_U gateway: 16 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 0 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 20 pair checks, 0 failing.

## Mechanism checklist (post-run; `mechanisms.py`, `docs/r4/phase4/noanchor_mechanism_checklist.md`)

| item | audit | result | detail |
|---|---|---|---|
| S4 | `filter_parity` | PASS | 20 pair checks, 0 failing |
| F2 | `check_4` | PASS | 2 seed(s) audited |
| F3 | `check_4` | PASS | 2 seed(s) audited |
| F7 | `scratch_removed` | PASS | 0 created, 0 removed before scoring |
| F8 | `check_4` | PASS | 2 seed(s) audited |
| H3 | `check_3` | PASS | 2 seed(s) audited |
| H4 | `cycle` | INFO | {'BASE_IDE': {'fired': 94, 'on_compacted': 60, 'uncompacted': 34, 'edit_within_5': 17}, 'PRISM_GW_U': {'fired': 88, 'on_compacted': 65, 'uncompacted': 23, 'edit_within_5': 13}} (informational) |
| G1 | `check_5` | PASS | 2 seed(s) audited |
| G2 | `blocked_done_cap` | INFO | 0 cap hit(s); 0 not_in_start skipped; 0 target_unresolved (informational) |
| G6 | `check_4` | PASS | 2 seed(s) audited |
| A3 | `check_3` | PASS | 2 seed(s) audited |
| A3 | `check_4` | PASS | 2 seed(s) audited |
| A3 | `check_5` | PASS | 2 seed(s) audited |
| A5 | `given_up` | PASS | given up: none |

0 failing row(s). Pre-run items are checked by the tests and the cell's pre-flight; manual items: P8, A7.
