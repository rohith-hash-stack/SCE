# Merged: base `bc582b4f` + 6 shards (plan `1d91a1d27879`)

The `cell` hours below are the sum of every run's wall time.

# No-anchor v2 sweep: session merged (base + 6 shards), 432/432 runs

- code `d67c1d5b26a5`, config sha `50650ee60bb1`, cell 69.70 h; stopped: no (ran out of work)
- given up after 2 failed attempts: none

## Checks 3 / 4 / 5 per seed (smoke_audit, cumulative)

| seed | 3 context | 4 leaks | 5 gateway |
|---|---|---|---|
| 911 | PASS | PASS | PASS |
| 912 | PASS | FAIL ['bd-move-01-na__BASE_IDE__912', 'v2-move-15__BASE_IDE__912'] | FAIL ['v2-delete-11__PRISM_GW_U__912'] |
| 913 | PASS | PASS | PASS |

## This session (432 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 216 | 54 | 98 | 116 | 36 | 0 | 27199 | 863 (534 / 329) | 228 | 711 / 3052 | 1 / 2 / 1 |
| PRISM_GW_U | 216 | 77 | 136 | 73 | 23 | 0 | 26925 | 492 (256 / 236) | 150 | 388 / 3106 | 1 / 9 / 1 |

PRISM_GW_U gateway: 202 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 1 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 216 pair checks, 0 failing.

## Cumulative (432 runs)

| arm | runs | resolved | done | turn cap | zero-edit | guard errors | max prompt | cycle fired (compacted / not) | edit within 5 | edit_file mismatches / calls | scratch made / run / removed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| BASE_IDE | 216 | 54 | 98 | 116 | 36 | 0 | 27199 | 863 (534 / 329) | 228 | 711 / 3052 | 1 / 2 / 1 |
| PRISM_GW_U | 216 | 77 | 136 | 73 | 23 | 0 | 26925 | 492 (256 / 236) | 150 | 388 / 3106 | 1 / 9 / 1 |

PRISM_GW_U gateway: 202 commits, 0 spurious (none), 0 `not_in_start` changes skipped, 1 `target_unresolved`, 0 `blocked_done_cap`, 0 done blocks.
Expected-test filter parity: 216 pair checks, 0 failing.

## Mechanism checklist (post-run; `mechanisms.py`, `docs/r4/phase4/noanchor_mechanism_checklist.md`)

| item | audit | result | detail |
|---|---|---|---|
| S4 | `filter_parity` | PASS | 216 pair checks, 0 failing |
| F2 | `check_4` | FAIL | failing by seed: {912: ['bd-move-01-na__BASE_IDE__912', 'v2-move-15__BASE_IDE__912']} |
| F3 | `check_4` | FAIL | failing by seed: {912: ['bd-move-01-na__BASE_IDE__912', 'v2-move-15__BASE_IDE__912']} |
| F7 | `scratch_removed` | PASS | 2 created, 2 removed before scoring |
| F8 | `check_4` | FAIL | failing by seed: {912: ['bd-move-01-na__BASE_IDE__912', 'v2-move-15__BASE_IDE__912']} |
| H3 | `check_3` | PASS | 3 seed(s) audited |
| H4 | `cycle` | INFO | {'BASE_IDE': {'fired': 863, 'on_compacted': 534, 'uncompacted': 329, 'edit_within_5': 228}, 'PRISM_GW_U': {'fired': 492, 'on_compacted': 256, 'uncompacted': 236, 'edit_within_5': 150}} (informational) |
| G1 | `check_5` | FAIL | failing by seed: {912: ['v2-delete-11__PRISM_GW_U__912']} |
| G2 | `blocked_done_cap` | INFO | 0 cap hit(s); 0 not_in_start skipped; 1 target_unresolved (informational) |
| G6 | `check_4` | FAIL | failing by seed: {912: ['bd-move-01-na__BASE_IDE__912', 'v2-move-15__BASE_IDE__912']} |
| A3 | `check_3` | PASS | 3 seed(s) audited |
| A3 | `check_4` | FAIL | failing by seed: {912: ['bd-move-01-na__BASE_IDE__912', 'v2-move-15__BASE_IDE__912']} |
| A3 | `check_5` | FAIL | failing by seed: {912: ['v2-delete-11__PRISM_GW_U__912']} |
| A5 | `given_up` | PASS | given up: none |

7 failing row(s). Pre-run items are checked by the tests and the cell's pre-flight; manual items: P8, A7.
