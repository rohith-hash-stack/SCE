# Confirmation study: report (2026-12-15)

**The study:**
- **Arms:** PRISM_GW_N (the menu arm with the loop fixes F1-F5) against BASELINE_LSP, on `tasks_v4.json`.
- **Design:** 30 tasks × seeds 904–906 × 2 arms = 180 runs.
- **Code:** pin `e211b65b` (code trees of `c7f91626`).
- **Plan:** `PLAN.md`.
- **Results:** `reports/r4/confirm_shard1..6`.
- **Analysis:** `analysis.py`, applied as written: `reports/r4/confirm_analysis/`.

## 1. Integrity and completeness

- **Pin and config:** all 6 shards ran pin `e211b65b` with one config (`da0ee534…`); trees checked.
- **Runs:** 180 / 180 scored, with 0 errors, 0 missing and 0 protocol deviations.
- **Health:** every shard passed. 0 infrastructure deaths; parse errors 0–0.9% of turns.
- **Run time per shard:** 3.6–6.1 hours.
- **Shard 4** waited in Kaggle's queue for about a day (several attempts). It then ran in one session on Kaggle, 2 × T4,
  with the same config.

## 2. Primary result: INCONCLUSIVE

| | Value |
|---|---|
| Mean d over 30 tasks (deduplicated) | **+0.067** |
| 95% bootstrap CI | **[−0.033, +0.178]** |
| Verdict (GO: d ≥ +0.10 and CI low > 0; NO-GO: CI high < +0.10) | **INCONCLUSIVE** |
| Undeduplicated verdict | INCONCLUSIVE (agrees) |
| Tasks a decisive test would need (observed mean and sd taken as true) | about 303, toward NO-GO |

- **Solved runs:** BASELINE_LSP 75 / 90, PRISM_GW_N 81 / 90.
- **Solved and completed (descriptive):** 71 against 78. The difference is +0.078, CI [−0.044, +0.211].

## 3. By family (descriptive)

| Family | Tasks | BASELINE_LSP | PRISM_GW_N | Mean d [95% CI] |
|---|---|---|---|---|
| Hidden renames | 8 | 15/24 | **24/24** | **+0.375 [+0.125, +0.667]** |
| Signature | 7 | 21/21 | 21/21 | 0.00 [0.00, 0.00] |
| Move | 8 | 24/24 | 23/24 | −0.04 [−0.13, 0.00] |
| Delete | 7 | 15/21 | 13/21 | −0.10 [−0.19, 0.00] |

**Tasks where the arms differ (solved runs of 3):**

| Task | BASELINE_LSP | PRISM_GW_N |
|---|---|---|
| p3-hidden-08 | 0 | 3 |
| p3-hidden-11 | 0 | 3 |
| p3-hidden-05 | 2 | 3 |
| p3-hidden-07 | 2 | 3 |
| p3-hidden-12 | 2 | 3 |
| bd-delete-08 | 2 | 1 |
| bd-delete-05 | 1 | 0 |
| bd-move-04 | 3 | 2 |

**Every other task:** both arms equal. bd-delete-01 was lost by both arms in every seed.

## 4. Against the menu study (context, not a paired comparison: different seeds)

| | Menu study (seeds 901–903) | Confirmation (seeds 904–906) |
|---|---|---|
| BASELINE_LSP | 74 / 90 | 75 / 90 |
| PRISM arm | PRISM_GW_M 76 / 90 | **PRISM_GW_N 81 / 90** |
| Mean d [CI] | +0.022 [−0.111, +0.156] | **+0.067 [−0.033, +0.178]** |
| Hidden renames, PRISM − BASELINE | 24 − 16 | 24 − 15 |
| Signature | 18 − 21 | **21 − 21** |
| Delete | 11 − 15 | 13 − 15 |

**What changed with F1–F5:**
- **The signature deficit is gone.** bd-signature-05 and bd-signature-03 were solved in every seed.
- **The delete deficit shrank** from −4 to −2 runs.
- **The hidden-rename gain held.**

The interval narrowed and moved up, but it still includes zero and +0.10.

## 5. Cost, endings, causes (descriptive)

| | BASELINE_LSP | PRISM_GW_N |
|---|---|---|
| Tokens per turn | 5,336 | 7,190 |
| Tokens per run | 194K | 218K |
| Mean turns | 36.4 | 30.3 |
| Runs ending at the turn cap | 17 | 11 |
| `done` accepted (all resolved) | 73 | 78 |
| Cut tool outputs | 8 | 1 |

**Unresolved causes** (`compare.py`'s classes):
- **BASELINE_LSP:** turn cap with light looping 11, wrong edit 2, syntax corruption 1, loop exhaustion 1.
- **PRISM_GW_N:** loop exhaustion 5, light looping 3, wrong edit 1.

## 6. Reading

**No overall verdict.** By the pre-registered rule, PRISM_GW_N does not clear GO (mean d < +0.10), and NO-GO is not
established either (the CI's upper bound is +0.18). The rule's own estimate is that a decisive test at this effect size
needs about 300 tasks.

**Descriptively, the pattern is consistent across two independent studies:**
- **Hidden renames:** PRISM resolves every run (24 / 24 twice). BASELINE_LSP solves about 63–67%. This is the one
  family whose interval excludes zero in both studies.
- **Signature, move and delete:** the arms are within a few runs of each other, and PRISM no longer loses signature
  tasks.
- **Delete** stays the weakest family for PRISM: bd-delete-08 and bd-delete-05 are replacement-semantics failures,
  see `LOOP_AUDIT.md` and `PILOT_N_REPORT.md`.

**Not claimed:**
- An overall effect.
- Anything about PRISM_GW_N against PRISM_GW_M (no paired comparison).
- The pilot (`reports/r4/pilot_n`) is not part of this study.
