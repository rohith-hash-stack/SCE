# Menu study: report (2026-12-12)

**The study:** PRISM_GW_M against BASELINE_LSP on `tasks_v4.json`.
- **Design:** 30 tasks × seeds 901–903 × 2 arms = 180 runs.
- **Code:** pin `4cf9279d` (amendment 1).
- **Results:** `reports/r4/menu_main_p2_shard1..6`.
- **Analysis:** `docs/r4/main_menu/analysis.py`, applied as written: `reports/r4/menu_main_analysis/`.

## 1. Integrity and completeness

- **Pin and config:** all 6 shards ran pin `4cf9279d` with one config (`fe51e3fe…`); trees checked.
- **Runs:** 180 of 180 scored. 0 errors, 0 missing, 0 protocol deviations, 0 infrastructure deaths.
- **Health:** every shard passed. Parse errors were 0.09%–1.45% of turns.
- **Run time per shard:** 4.2–5.0 hours, except shard 3 at 7.1 hours (three runs of 38–98 minutes).

## 2. Primary result: INCONCLUSIVE

| | Value |
|---|---|
| Mean d over 30 tasks (deduplicated) | **+0.022** |
| 95% bootstrap CI | **[−0.111, +0.156]** |
| Verdict (GO: d ≥ +0.10 and CI low > 0; NO-GO: CI high < +0.10) | **INCONCLUSIVE** |
| Undeduplicated verdict | INCONCLUSIVE (agrees) |
| Tasks a decisive test would need (observed mean and sd taken as true) | about 93, toward NO-GO |

- **The mixed model** (`resolved ~ arm + (1 + arm | task)`) gives a boundary / singular fit. It is reported in
  `analysis.json`, never deciding, and is uninformative here.
- **Solved runs:** BASELINE_LSP 74/90, PRISM_GW_M 76/90.
- **Solved and completed (descriptive):** 65 against 72. The difference is +0.078, CI [−0.089, +0.256].

## 3. By family (descriptive)

| Family | Tasks | BASELINE_LSP | PRISM_GW_M | Mean d [95% CI] |
|---|---|---|---|---|
| Hidden renames | 8 | 16/24 | **24/24** | **+0.33 [+0.08, +0.63]** |
| Move | 8 | 22/24 | 23/24 | +0.04 [0.00, +0.13] |
| Signature | 7 | 21/21 | 18/21 | −0.14 [−0.33, 0.00] |
| Delete | 7 | 15/21 | 11/21 | −0.19 [−0.48, 0.00] |

**Tasks with the largest differences (solved runs of 3):**

| Task | BASELINE_LSP | PRISM_GW_M |
|---|---|---|
| p3-hidden-08 | 0 | 3 |
| p3-hidden-11 | 0 | 3 |
| p3-hidden-07 | 1 | 3 |
| bd-delete-08 | 3 | 0 |
| bd-signature-05 | 3 | 1 |

The two losses were looked at only from the logs:
- **bd-delete-08:** PRISM_GW_M left 27 previously passing tests broken in two seeds, and ended at the turn cap or
  stuck at `done`, with 6–8 refused turns each.
- **bd-signature-05:** in two seeds PRISM_GW_M made 52–53 `edit_file` calls and hit the turn cap with 29 tests
  broken. BASELINE_LSP solved it in 37–58 turns.

These are not diagnosed further here.

## 4. Cost, endings, pointers (descriptive)

| | BASELINE_LSP | PRISM_GW_M |
|---|---|---|
| Tokens per turn | 5,523 | 7,442 |
| Tokens per run | 201.6K | 243.4K |
| Mean turns | 36.5 | 32.7 |
| Runs ending at the turn cap | 24 | 17 |
| Cut tool outputs | 4 | 3 |
| `done` accepted (all resolved) | 66 (65 resolved) | 72 (72 resolved) |

**PRISM_GW_M's 3 cut outputs were all on bd-delete-01 (pydantic's `RootModel`):**
- 2 were the shared `grep` on a name with many hits in `HISTORY.md`;
- 1 was `prism_find_references` on 139 references in 20 files.

**Text places:** p3-hidden-07 was solved in 3 of 3 runs by PRISM_GW_M and 2 of 3 by BASELINE_LSP. Every other
rename / move run in both arms passed its text-place check (the check passes trivially on tasks without required
places).

**Pointers** (wave 1, `reports/r4/menu_main_wave1/wave1_check.json`):
- outline answers were followed by a read or edit of the outlined definition in 9 of 9 cases;
- all required text mentions were edited.

**Unresolved causes** (`compare.py`'s classes):

| Cause | BASELINE_LSP | PRISM_GW_M |
|---|---|---|
| Turn cap with light looping | 12 | 3 |
| Loop exhaustion | 2 | **10** |
| Wrong edit | 1 | 1 |
| Syntax corruption | 1 | 0 |

**Context, not a comparison:** on the same 30 task ids, the V3 main study (frozen `tasks.json`, seeds 801–803) had
BASELINE_LSP 72/90 and PRISM_GW_C 77/90.

## 5. Reading

- **No overall effect:** the pre-registered test finds no overall effect either way at this size.
- **Hidden renames:** PRISM_GW_M's 3-tool menu, text mentions and live worklist give a clear gain (24/24 against
  16/24). This is the family where the code graph and the text mentions matter most.
- **Signature and delete:** it gives that back, with a loop-exhaustion pattern, the same direction as in V3.
- **A stronger claim needs either:**
  - a fix aimed at the delete / signature loops (task-agnostic), then a new pre-registered study; or
  - far more tasks (about 93 by the rule's own estimate).
