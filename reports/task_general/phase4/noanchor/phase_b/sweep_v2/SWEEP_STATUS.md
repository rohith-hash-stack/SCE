# No-anchor v2 sweep: session 3, 188/432 runs

- code `d67c1d5b26a5`, config sha `50650ee60bb1`, cell 9.30 h; stopped: soft stop at 9.29 h (slowest run so far 55 min)
- given up after 2 failed attempts: none

## Checks 3 / 4 / 5 per seed (smoke_audit, cumulative)

| seed | 3 context | 4 leaks | 5 gateway |
|---|---|---|---|
| 911 | PASS | PASS | PASS |
| 912 | PASS | FAIL ['bd-move-01-na__BASE_IDE__912'] | PASS |

## This session (60 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 30 | 6 | 14 | 16 | 6 | 0 | 19172 | 163 (118 / 45) | 37 | 67 / 346 | 0 / 0 / 0 |
| PRISM_GW_U | 30 | 11 | 19 | 11 | 6 | 0 | 18837 | 75 (38 / 37) | 23 | 38 / 383 | 0 / 0 / 0 |

PRISM_GW_U gateway: 24 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 0 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 30 pair checks, 0 failing.

## Cumulative (188 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 94 | 22 | 41 | 53 | 19 | 0 | 23795 | 412 (257 / 155) | 108 | 280 / 1293 | 0 / 0 / 0 |
| PRISM_GW_U | 94 | 31 | 57 | 34 | 13 | 0 | 26243 | 230 (116 / 114) | 63 | 139 / 1352 | 0 / 0 / 0 |

PRISM_GW_U gateway: 84 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 0 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 94 pair checks, 0 failing.

## Mechanism checklist (post-run; `mechanisms.py`, `docs/r4/phase4/noanchor_mechanism_checklist.md`)

| item | audit | result | detail |
|---|---|---|---|
| S4 | `filter_parity` | PASS | 94 pair checks, 0 failing |
| F2 | `check_4` | FAIL | failing by seed: {912: ['bd-move-01-na__BASE_IDE__912']} |
| F3 | `check_4` | FAIL | failing by seed: {912: ['bd-move-01-na__BASE_IDE__912']} |
| F7 | `scratch_removed` | PASS | 0 created, 0 removed before scoring |
| F8 | `check_4` | FAIL | failing by seed: {912: ['bd-move-01-na__BASE_IDE__912']} |
| H3 | `check_3` | PASS | 2 seed(s) audited |
| H4 | `cycle` | INFO | {'BASE_IDE': {'fired': 412, 'on_compacted': 257, 'uncompacted': 155, 'edit_within_5': 108}, 'PRISM_GW_U': {'fired': 230, 'on_compacted': 116, 'uncompacted': 114, 'edit_within_5': 63}} (informational) |
| G1 | `check_5` | PASS | 2 seed(s) audited |
| G2 | `blocked_done_cap` | INFO | 0 cap hit(s); 0 not_in_start skipped; 0 target_unresolved (informational) |
| G6 | `check_4` | FAIL | failing by seed: {912: ['bd-move-01-na__BASE_IDE__912']} |
| A3 | `check_3` | PASS | 2 seed(s) audited |
| A3 | `check_4` | FAIL | failing by seed: {912: ['bd-move-01-na__BASE_IDE__912']} |
| A3 | `check_5` | PASS | 2 seed(s) audited |
| A5 | `given_up` | PASS | given up: none |

5 failing row(s). Pre-run items are checked by the tests and the cell's pre-flight; manual items: P8, A7.
