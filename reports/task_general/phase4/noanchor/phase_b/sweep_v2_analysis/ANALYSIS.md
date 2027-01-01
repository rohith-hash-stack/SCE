# No-anchor v2 sweep: the pre-registered analysis (432 runs)

Input: `phase_b/sweep_v2_final/` (merged at `358bb7c6`). Resolved = outcome `resolved` (done, every hidden test, the derived check; Move Option (a) applied). Arm A = BASE_IDE, arm B = PRISM_GW_U; differences are B − A. Tests: `docs/r4/phase3/clustered.py` (primary: task-level sign-flip, 200,000 random flips, seed 0; α 0.05 two-sided) and a task-level cluster bootstrap (10,000 resamples).

## The tests

The first five rows are pre-registered (§16.18 primary and sensitivity rows, §16.25 S-feasible and S-budget). The last two are post hoc: §16.25's check matched only exact identifiers, and two of its five flagged tasks (v2-rename-11, v2-rename-14) state the name in words.

| row | tasks × seeds | BASE resolved | PRISM resolved | only BASE | only PRISM | difference | 95 % CI (clustered SE) | 95 % CI (bootstrap) | sign-flip p | Obuchowski p | naive McNemar p |
|---|---|---|---|---|---|---|---|---|---|---|---|
| primary: all 72 | 72 × 3 | 54 | 77 | 7 | 30 | +0.106 | +0.041 to +0.172 | +0.042 to +0.171 | 0.0028 | 0.0015 | 0.0002 |
| §16.18: the 45 new | 45 × 3 | 34 | 45 | 5 | 16 | +0.081 | -0.006 to +0.169 | +0.000 to +0.170 | 0.1094 | 0.0711 | 0.0266 |
| §16.18: 64 outside smoke 1 | 64 × 3 | 46 | 67 | 7 | 28 | +0.109 | +0.037 to +0.182 | +0.036 to +0.182 | 0.0062 | 0.0032 | 0.0005 |
| §16.25 S-feasible: 67 | 67 × 3 | 52 | 75 | 7 | 30 | +0.114 | +0.045 to +0.184 | +0.045 to +0.189 | 0.0028 | 0.0014 | 0.0002 |
| §16.25 S-budget: 66 | 66 × 3 | 52 | 75 | 7 | 30 | +0.116 | +0.045 to +0.187 | +0.045 to +0.187 | 0.0028 | 0.0014 | 0.0002 |
| post hoc, audit corrected: 69 | 69 × 3 | 54 | 77 | 7 | 30 | +0.111 | +0.043 to +0.179 | +0.043 to +0.179 | 0.0028 | 0.0014 | 0.0002 |
| post hoc, audit corrected: 68 | 68 × 3 | 54 | 77 | 7 | 30 | +0.113 | +0.044 to +0.182 | +0.044 to +0.186 | 0.0028 | 0.0014 | 0.0002 |

## The 6 excluded tasks (resolved by seed 911 / 912 / 913)

| task | why | BASE_IDE | PRISM_GW_U |
|---|---|---|---|
| p3-hidden-08 | required name not in the prompt | no / no / no | no / no / no |
| v2-rename-07 | required name not in the prompt | no / no / no | no / no / no |
| v2-rename-11 | flagged by §16.25, but the prompt states the name in words | no / no / no | no / no / no |
| v2-rename-14 | flagged by §16.25, but the prompt states the name in words | no / yes / yes | no / yes / yes |
| v2-delete-01 | required name not in the prompt | no / no / no | no / no / no |
| v2-rename-13 | over the edit budget (69 sites) | no / no / no | no / no / no |

## By seed

| seed | BASE resolved | PRISM resolved | only BASE | only PRISM |
|---|---|---|---|---|
| 911 | 18 / 72 | 23 / 72 | 2 | 7 |
| 912 | 18 / 72 | 29 / 72 | 3 | 14 |
| 913 | 18 / 72 | 25 / 72 | 2 | 9 |

## By family

| group | tasks | BASE resolved | PRISM resolved | only BASE | only PRISM |
|---|---|---|---|---|---|
| delete | 18 | 7 / 54 | 8 / 54 | 1 | 2 |
| move | 19 | 28 / 57 | 40 / 57 | 1 | 13 |
| rename | 18 | 9 / 54 | 18 / 54 | 2 | 11 |
| signature | 17 | 10 / 51 | 11 / 51 | 3 | 4 |

## By task set

| group | tasks | BASE resolved | PRISM resolved | only BASE | only PRISM |
|---|---|---|---|---|---|
| v1 | 27 | 20 / 81 | 32 / 81 | 2 | 14 |
| v2 | 45 | 34 / 135 | 45 / 135 | 5 | 16 |

## How runs ended (216 per arm)

| ending | BASE_IDE | PRISM_GW_U |
|---|---|---|
| done, wrong or incomplete | 44 | 59 |
| resolved | 54 | 77 |
| token budget | 2 | 7 |
| turn cap | 116 | 73 |
| given up after 2 failed attempts | 0 | 0 |

## Behaviour (all 432 runs)

| measure | BASE_IDE | PRISM_GW_U |
|---|---|---|
| used semantic_search | 202 | 190 |
| first semantic_search: target at #1 | 74 | 73 |
| first semantic_search: target in top 5 | 112 | 110 |
| wrong-function runs | 43 | 53 |
| ...target already shown before the first edit | 24 | 30 |
| stalled (10+ lookups, 0 edits by turn 30) | 53 | 27 |
| ...of them resolved | 1 | 0 |
| turn cap with every tracked place done | – | 37 |
| ...all hidden tests passing | – | 13 |
| done blocks | – | 0 |

## Check 4 re-audited with real gate turns; Check 5

Gate messages re-timed: 109 in 101 runs (unmatched: 0).

| seed | Check 4 failing before | Check 4 failing after re-timing | Check 3 | Check 5 failing |
|---|---|---|---|---|
| 911 | none | none | PASS | none |
| 912 | ['bd-move-01-na__BASE_IDE__912', 'v2-move-15__BASE_IDE__912'] | none | PASS | ['v2-delete-11__PRISM_GW_U__912'] |
| 913 | none | none | PASS | none |
