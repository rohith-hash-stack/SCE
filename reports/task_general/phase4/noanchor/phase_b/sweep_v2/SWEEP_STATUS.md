# No-anchor v2 sweep: session 2, 128/432 runs

- code `d67c1d5b26a5`, config sha `50650ee60bb1`, cell 9.53 h; stopped: soft stop at 9.53 h (slowest run so far 55 min)
- given up after 2 failed attempts: none

## Checks 3 / 4 / 5 per seed (smoke_audit, cumulative)

| seed | 3 context | 4 leaks | 5 gateway |
|---|---|---|---|
| 911 | PASS | PASS | PASS |

## This session (62 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 31 | 12 | 16 | 15 | 5 | 0 | 17839 | 107 (66 / 41) | 28 | 88 / 471 | 0 / 0 / 0 |
| PRISM_GW_U | 31 | 13 | 21 | 9 | 1 | 0 | 26243 | 52 (19 / 33) | 24 | 38 / 448 | 0 / 0 / 0 |

PRISM_GW_U gateway: 30 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 0 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 31 pair checks, 0 failing.

## Cumulative (128 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 64 | 16 | 27 | 37 | 13 | 0 | 23795 | 249 (139 / 110) | 71 | 213 / 947 | 0 / 0 / 0 |
| PRISM_GW_U | 64 | 20 | 38 | 23 | 7 | 0 | 26243 | 155 (78 / 77) | 40 | 101 / 969 | 0 / 0 / 0 |

PRISM_GW_U gateway: 60 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 0 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 64 pair checks, 0 failing.

## Mechanism checklist (post-run; `mechanisms.py`, `docs/r4/phase4/noanchor_mechanism_checklist.md`)

| item | audit | result | detail |
|---|---|---|---|
| S4 | `filter_parity` | PASS | 64 pair checks, 0 failing |
| F2 | `check_4` | PASS | 1 seed(s) audited |
| F3 | `check_4` | PASS | 1 seed(s) audited |
| F7 | `scratch_removed` | PASS | 0 created, 0 removed before scoring |
| F8 | `check_4` | PASS | 1 seed(s) audited |
| H3 | `check_3` | PASS | 1 seed(s) audited |
| H4 | `cycle` | INFO | {'BASE_IDE': {'fired': 249, 'on_compacted': 139, 'uncompacted': 110, 'edit_within_5': 71}, 'PRISM_GW_U': {'fired': 155, 'on_compacted': 78, 'uncompacted': 77, 'edit_within_5': 40}} (informational) |
| G1 | `check_5` | PASS | 1 seed(s) audited |
| G2 | `blocked_done_cap` | INFO | 0 cap hit(s); 0 not_in_start skipped; 0 target_unresolved (informational) |
| G6 | `check_4` | PASS | 1 seed(s) audited |
| A3 | `check_3` | PASS | 1 seed(s) audited |
| A3 | `check_4` | PASS | 1 seed(s) audited |
| A3 | `check_5` | PASS | 1 seed(s) audited |
| A5 | `given_up` | PASS | given up: none |

0 failing row(s). Pre-run items are checked by the tests and the cell's pre-flight; manual items: P8, A7.
