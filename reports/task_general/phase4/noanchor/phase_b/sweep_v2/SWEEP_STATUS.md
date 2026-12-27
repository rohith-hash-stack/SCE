# No-anchor v2 sweep: session 1, 66/432 runs

- code `d67c1d5b26a5`, config sha `50650ee60bb1`, cell 10.50 h; stopped: soft stop at 10.50 h (slowest run so far 45 min)
- given up after 2 failed attempts: none

## Checks 3 / 4 / 5 per seed (smoke_audit, cumulative)

| seed | 3 context | 4 leaks | 5 gateway |
|---|---|---|---|
| 911 | PASS | PASS | PASS |

## This session (66 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 33 | 4 | 11 | 22 | 8 | 0 | 23795 | 142 (73 / 69) | 43 | 125 / 476 | 0 / 0 / 0 |
| PRISM_GW_U | 33 | 7 | 17 | 14 | 6 | 0 | 25712 | 103 (59 / 44) | 16 | 63 / 521 | 0 / 0 / 0 |

PRISM_GW_U gateway: 30 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 0 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 33 pair checks, 0 failing.

## Cumulative (66 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 33 | 4 | 11 | 22 | 8 | 0 | 23795 | 142 (73 / 69) | 43 | 125 / 476 | 0 / 0 / 0 |
| PRISM_GW_U | 33 | 7 | 17 | 14 | 6 | 0 | 25712 | 103 (59 / 44) | 16 | 63 / 521 | 0 / 0 / 0 |

PRISM_GW_U gateway: 30 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 0 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 33 pair checks, 0 failing.

## Mechanism checklist (post-run; `mechanisms.py`, `docs/r4/phase4/noanchor_mechanism_checklist.md`)

| item | audit | result | detail |
|---|---|---|---|
| S4 | `filter_parity` | PASS | 33 pair checks, 0 failing |
| F2 | `check_4` | PASS | 1 seed(s) audited |
| F3 | `check_4` | PASS | 1 seed(s) audited |
| F7 | `scratch_removed` | PASS | 0 created, 0 removed before scoring |
| F8 | `check_4` | PASS | 1 seed(s) audited |
| H3 | `check_3` | PASS | 1 seed(s) audited |
| H4 | `cycle` | INFO | {'BASE_IDE': {'fired': 142, 'on_compacted': 73, 'uncompacted': 69, 'edit_within_5': 43}, 'PRISM_GW_U': {'fired': 103, 'on_compacted': 59, 'uncompacted': 44, 'edit_within_5': 16}} (informational) |
| G1 | `check_5` | PASS | 1 seed(s) audited |
| G2 | `blocked_done_cap` | INFO | 0 cap hit(s); 0 not_in_start skipped; 0 target_unresolved (informational) |
| G6 | `check_4` | PASS | 1 seed(s) audited |
| A3 | `check_3` | PASS | 1 seed(s) audited |
| A3 | `check_4` | PASS | 1 seed(s) audited |
| A3 | `check_5` | PASS | 1 seed(s) audited |
| A5 | `given_up` | PASS | given up: none |

0 failing row(s). Pre-run items are checked by the tests and the cell's pre-flight; manual items: P8, A7.
