# Thrashing vs stall: the 28 turn-exhausted V1 runs (2026-12-04)

**Read-only:**
- no model call, no run;
- harness V2 and every frozen artifact unchanged;
- the breadth verdict stays **INCONCLUSIVE**.

**Inputs:**
- the frozen V1 turn logs (`reports/r4/breadth_shard*/*.jsonl`);
- `reports/r4/retrospective_audit/failure_attribution.json`;
- PRISM's recorded start worklists (`gateway.start_places`).

**Script and data:** `docs/r4/consumption_audit/thrashing_audit.py`, `thrashing.json`. **[F]** marks verified counts;
**[I]** marks interpretation.

**Question:** did the 28 `discovered_not_completed` runs fail because seeing every affected node at once made agents
jump around (thrashing)? If so, a one-at-a-time, distance-ordered worklist cursor could help. If they failed by stalling
on one file, metering the list would not.

## Verdict: NO-GO for a metered one-by-one worklist

**[F] The failing runs did not thrash; they stalled:**
- they switched files **less** than resolved runs (median switch rate 0.22 vs 0.38 in BASELINE_LSP, **0.08 vs 0.29 in
  PRISM_GW_C**);
- **100% of their 717 wasted turns** were on one repeated call (78%) or one file (22%), and **0%** were scattered
  across several files;
- the PRISM runs followed the reference list in order as often as resolved runs did (forward share 0.75 in both), and
  then hit a single-file wall.

**[I]** Hiding the list behind a cursor targets a behaviour that isn't there. The measured failure is a single-file
loop, which a cursor would leave untouched. The agent would be stuck on node 1 of the metered list instead of node 1 of
the full list.

## Definitions

| Term | Meaning |
|---|---|
| **File-focus turn** | an edit, `read_file`/`prism_read` with a path, or `prism_read_code` (file from its output header). Searches name no file and are skipped |
| **Switch** | a focus turn on a different file than the previous focus turn. **Switch rate** = switches ÷ (focus turns − 1) |
| **Bounce** | A → B → A on consecutive focus turns |
| **Edit revisit** | a file edited in two or more separate episodes |
| **Wasted turn** | a refused repeat or a failed edit |
| **Streak** | consecutive wasted turns, classified as one repeated call, one file (several calls), several files, or no file |
| **Worklist size** | the task's PRISM start-place count; resolved runs are compared within the same size bin |

## 1. File-thrashing vs sequential work [F]

| Group | Runs | Switch rate (median) | Bounces per run (median) | Edit-revisit files (median) | Distinct files (median) |
|---|---|---|---|---|---|
| **Unresolved, BASELINE_LSP** | 19 | **0.22** | 0 | 0 | 6 |
| Resolved, BASELINE_LSP | 64 | 0.38 | 1 | 0 | 5 |
| **Unresolved, PRISM_GW_C** | 9 | **0.08** | 0 | 0 | 4 |
| Resolved, PRISM_GW_C | 75 | 0.29 | 0 | 0 | 4 |

**Matched by worklist size** (switch rate, unresolved vs resolved):

| Worklist | BASELINE_LSP | PRISM_GW_C |
|---|---|---|
| ≤ 5 | — (no unresolved runs) | — (no unresolved runs) |
| 6–12 | 0.06 (n = 3) vs 0.39 (n = 31) | 0.16 (n = 4) vs 0.41 (n = 30) |
| > 12 | 0.22 (n = 16) vs 0.33 (n = 12) | 0.07 (n = 5) vs 0.23 (n = 23) |

In every bin and both arms, the failing runs switch files **less** than resolved runs of comparable worklist size.
Bounces and edit revisits are at or below the resolved runs' levels.

## 2. Where the wasted turns happened [F]

| | Wasted turns | One repeated call | One file, several calls | Several files | Longest single-file/call streak per run: median (max) |
|---|---|---|---|---|---|
| BASELINE_LSP (19 runs) | 406 | 310 (76%) | 96 (24%) | **0** | 12 (41) |
| PRISM_GW_C (9 runs) | 311 | 251 (81%) | 60 (19%) | **0** | 21 (42) |
| **All 28** | **717** | **561 (78%)** | **156 (22%)** | **0** | **16.5 (42)** |

- **20 of 28 runs** had a single-file wasted streak of **10 or more** consecutive turns.
- The totals match the consumption audit: 554 refused repeats plus 163 failed edits = 717.

**Per run:**

| Run | Arm | Worklist | Files touched | Switch rate | Bounces | Wasted turns | Call / file / several | Longest single-file streak |
|---|---|---|---|---|---|---|---|---|
| bd-delete-01 BL 402 | BASELINE | 8 | 4 | 0.33 | 3 | 28 | 28 / 0 / 0 | 27 |
| bd-delete-05 BL 402 | BASELINE | 7 | 1 | 0.00 | 0 | 14 | 14 / 0 / 0 | 11 |
| bd-move-02 BL 401 | BASELINE | 8 | 3 | 0.06 | 1 | 37 | 1 / 36 / 0 | 34 |
| bd-signature-07 BL 401 | BASELINE | 14 | 5 | 0.18 | 0 | 18 | 18 / 0 / 0 | 12 |
| bd-signature-07 BL 403 | BASELINE | 14 | 3 | 0.04 | 0 | 44 | 2 / 42 / 0 | 16 |
| p3-hidden-05 BL 401 | BASELINE | 25 | 9 | 0.61 | 0 | 28 | 28 / 0 / 0 | 27 |
| p3-hidden-05 BL 403 | BASELINE | 25 | 9 | 0.50 | 0 | 17 | 17 / 0 / 0 | 17 |
| p3-hidden-07 BL 401 | BASELINE | 22 | 8 | 0.23 | 0 | 20 | 20 / 0 / 0 | 14 |
| p3-hidden-07 BL 402 | BASELINE | 22 | 7 | 0.20 | 2 | 25 | 25 / 0 / 0 | 11 |
| p3-hidden-07 BL 403 | BASELINE | 22 | 8 | 0.15 | 0 | 19 | 17 / 2 / 0 | 4 |
| p3-hidden-08 BL 401 | BASELINE | 23 | 5 | 0.16 | 0 | 11 | 11 / 0 / 0 | 1 |
| p3-hidden-08 BL 402 | BASELINE | 23 | 6 | 0.14 | 0 | 12 | 8 / 4 / 0 | 2 |
| p3-hidden-08 BL 403 | BASELINE | 23 | 6 | 0.16 | 0 | 13 | 7 / 6 / 0 | 2 |
| p3-hidden-09 BL 403 | BASELINE | 22 | 9 | 0.23 | 0 | 8 | 8 / 0 / 0 | 1 |
| p3-hidden-10 BL 402 | BASELINE | 21 | 4 | 0.29 | 0 | 31 | 31 / 0 / 0 | 17 |
| p3-hidden-10 BL 403 | BASELINE | 21 | 4 | 0.22 | 0 | 28 | 24 / 4 / 0 | 24 |
| p3-hidden-11 BL 401 | BASELINE | 19 | 10 | 0.24 | 0 | 3 | 3 / 0 / 0 | 2 |
| p3-hidden-11 BL 402 | BASELINE | 19 | 10 | 0.23 | 1 | 7 | 7 / 0 / 0 | 2 |
| p3-hidden-12 BL 402 | BASELINE | 19 | 4 | 0.27 | 0 | 43 | 41 / 2 / 0 | 41 |
| bd-delete-01 GW 401 | PRISM | 8 | 4 | 0.13 | 2 | 39 | 39 / 0 / 0 | 37 |
| bd-delete-01 GW 402 | PRISM | 8 | 4 | 0.19 | 2 | 40 | 40 / 0 / 0 | 37 |
| bd-delete-01 GW 403 | PRISM | 8 | 4 | 0.23 | 2 | 37 | 37 / 0 / 0 | 35 |
| bd-delete-05 GW 403 | PRISM | 7 | 1 | 0.00 | 0 | 42 | 42 / 0 / 0 | 42 |
| bd-signature-05 GW 402 | PRISM | 25 | 6 | 0.09 | 0 | 21 | 4 / 17 / 0 | 3 |
| bd-signature-07 GW 402 | PRISM | 14 | 4 | 0.08 | 0 | 18 | 18 / 0 / 0 | 11 |
| p3-hidden-12 GW 401 | PRISM | 19 | 5 | 0.08 | 0 | 35 | 28 / 7 / 0 | 21 |
| p3-hidden-12 GW 402 | PRISM | 19 | 5 | 0.07 | 0 | 34 | 10 / 24 / 0 | 17 |
| p3-hidden-12 GW 403 | PRISM | 19 | 3 | 0.04 | 0 | 45 | 33 / 12 / 0 | 20 |

**Read with care:**
- **Two BASELINE runs have higher switch rates** (`p3-hidden-05` BL 401 and 403: 0.61 and 0.50). Even so, their wasted
  turns were all one repeated call.
- **Some runs have little waste:** `p3-hidden-08`, `p3-hidden-09` and `p3-hidden-11` (3–13 wasted turns, streaks of
  1–2). Their failure is spread-out slowness on large renames (19–23 places, one edit per place), not thrashing.

## 3. Post-worklist behaviour (PRISM_GW_C) [F]

After the first `prism_find_references` call:

**Order:** the edited files followed the list order (forward transitions) with a median share of **0.75 in the failing
runs (n = 7 with ≥ 2 list files edited)**, the same as **resolved runs (0.75, n = 66)**.

**The wall:** 8 of the 9 failing PRISM runs hit a first wall, a run of ≥ 5 consecutive wasted turns. Every wall was on
**a single file**:

| Run | List files | Files edited from the list before the wall | Wall turn | Wall file |
|---|---|---|---|---|
| bd-delete-01 GW 401 / 402 / 403 | 4 | 2 / 1 / 2 | 23 / 23 / 26 | `_decorators.py` |
| bd-delete-05 GW 403 | 1 | 0 | 18 | `specifiers.py` |
| bd-signature-07 GW 402 | 4 | 4 | 46 | `dependency_groups.py` |
| p3-hidden-12 GW 401 / 402 | 6 | 5 / 5 | 33 / 43 | `test_client_functional.py` |
| p3-hidden-12 GW 403 | 6 | 3 | 18 | `client.py` |
| bd-signature-05 GW 402 | 8 | 6 | — | no ≥ 5 streak; 21 failed edits in shorter streaks |

**[I]** The failing PRISM runs worked down the list in order, completed several files, then stopped at one hard file:
a repeated read or a repeated failing edit. The full list did not scatter them.

## 4. Conclusion [I]

- **No thrashing to fix.** Failing runs are more sequential than resolved ones. Every one of their 717 wasted turns
  is concentrated on a single call or file.
- **A distance-ordered cursor would not change the failure.** The agent would still reach the hard file and loop
  there. A metered list also withholds later places, which the 3 large-rename runs with little waste needed in
  parallel within a fixed turn budget.
- **What the data points to:** breaking single-file stalls, mainly repeated identical calls (78% of wasted turns).
  That is exactly **duplicate-call re-sampling's target** (the first V3 priority). The remaining 22% (repeated failing
  edits on one file) is partly R5's target (failure categories and `edit_lines`, already in V2).

## Limitations

- **V1 data only:** R1's re-show and note, and R5's `edit_lines`, were not active.
- **Small bins:** unresolved runs in the 6–12 bin are n = 3 (BASELINE_LSP) and n = 4 (PRISM_GW_C).
- **File focus is inferred from logged arguments and 300-character output heads.** Searches carry no file and are
  not counted as switches.
- **Associations, not effects:** low switching in failing runs may be a consequence of stalling rather than a separate
  trait.
