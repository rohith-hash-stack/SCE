# Shard 3 of 6 (plan 1d91a1d27879, base bc582b4f)

# No-anchor v2 sweep: session 1, 42/42 runs

- code `d67c1d5b26a5`, config sha `50650ee60bb1`, cell 8.31 h; stopped: no (ran out of work)
- given up after 2 failed attempts: none

## Checks 3 / 4 / 5 per seed (smoke_audit, cumulative)

| seed | 3 context | 4 leaks | 5 gateway |
|---|---|---|---|
| 912 | PASS | FAIL ['v2-move-15__BASE_IDE__912'] | PASS |
| 913 | PASS | PASS | PASS |

## This session (42 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 21 | 5 | 12 | 8 | 1 | 0 | 27199 | 47 (19 / 28) | 17 | 89 / 317 | 0 / 0 / 0 |
| PRISM_GW_U | 21 | 7 | 15 | 6 | 1 | 0 | 17703 | 19 (4 / 15) | 6 | 26 / 368 | 1 / 9 / 1 |

PRISM_GW_U gateway: 20 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 0 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 21 pair checks, 0 failing.

## Cumulative (42 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 21 | 5 | 12 | 8 | 1 | 0 | 27199 | 47 (19 / 28) | 17 | 89 / 317 | 0 / 0 / 0 |
| PRISM_GW_U | 21 | 7 | 15 | 6 | 1 | 0 | 17703 | 19 (4 / 15) | 6 | 26 / 368 | 1 / 9 / 1 |

PRISM_GW_U gateway: 20 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 0 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 21 pair checks, 0 failing.

## Mechanism checklist (post-run; `mechanisms.py`, `docs/r4/phase4/noanchor_mechanism_checklist.md`)

| item | audit | result | detail |
|---|---|---|---|
| S4 | `filter_parity` | PASS | 21 pair checks, 0 failing |
| F2 | `check_4` | FAIL | failing by seed: {912: ['v2-move-15__BASE_IDE__912']} |
| F3 | `check_4` | FAIL | failing by seed: {912: ['v2-move-15__BASE_IDE__912']} |
| F7 | `scratch_removed` | PASS | 1 created, 1 removed before scoring |
| F8 | `check_4` | FAIL | failing by seed: {912: ['v2-move-15__BASE_IDE__912']} |
| H3 | `check_3` | PASS | 2 seed(s) audited |
| H4 | `cycle` | INFO | {'BASE_IDE': {'fired': 47, 'on_compacted': 19, 'uncompacted': 28, 'edit_within_5': 17}, 'PRISM_GW_U': {'fired': 19, 'on_compacted': 4, 'uncompacted': 15, 'edit_within_5': 6}} (informational) |
| G1 | `check_5` | PASS | 2 seed(s) audited |
| G2 | `blocked_done_cap` | INFO | 0 cap hit(s); 0 not_in_start skipped; 0 target_unresolved (informational) |
| G6 | `check_4` | FAIL | failing by seed: {912: ['v2-move-15__BASE_IDE__912']} |
| A3 | `check_3` | PASS | 2 seed(s) audited |
| A3 | `check_4` | FAIL | failing by seed: {912: ['v2-move-15__BASE_IDE__912']} |
| A3 | `check_5` | PASS | 2 seed(s) audited |
| A5 | `given_up` | PASS | given up: none |

5 failing row(s). Pre-run items are checked by the tests and the cell's pre-flight; manual items: P8, A7.
