# PRISM_GW_N pilot: report (2026-12-13)

**The pilot:**
- **Runs:** 12, the arm PRISM_GW_N (PRISM_GW_M with the loop fixes F1-F4, `LOOPFIX_VERIFY.md`).
- **Tasks:** the four where PRISM_GW_M lost in the menu study (bd-delete-08, bd-delete-06, bd-signature-05,
  bd-signature-03).
- **Seeds:** the study's own, 901–903.
- **Code:** pin `1a0498ee`.
- **Cell:** `kaggle/r4_pilot_n_cell.py`.
- **Results:** `reports/r4/pilot_n/`.

**Comparison:** with the study's BASELINE_LSP and PRISM_GW_M runs on the same tasks and seeds.

**Descriptive only.** 3 seeds per task; seeds do not reproduce runs, so every run is an independent draw. The pilot was
chosen *because* PRISM_GW_M lost on these tasks, so some regression toward the mean is expected even with no effect.

## 1. Integrity

- **Runs:** 12 / 12 scored.
- **Health:** 0 infrastructure deaths, 0 parse errors.
- **Environment:** the check passed; the code was `1a0498ee`.
- **Run time:** 2.8 hours.

## 2. Solved runs

| Task | BASELINE_LSP | PRISM_GW_M (study) | PRISM_GW_N (pilot) |
|---|---|---|---|
| bd-delete-08 | 3/3 | 0/3 | **1/3** |
| bd-delete-06 | 3/3 | 2/3 | **3/3** |
| bd-signature-05 | 3/3 | 1/3 | **3/3** |
| bd-signature-03 | 3/3 | 2/3 | 2/3 |
| **Total** | **12/12** | **5/12** | **9/12** |

**Cost on these 12 runs:**

| | Tokens per turn | Mean turns | Tokens per run |
|---|---|---|---|
| BASELINE_LSP | 4,157 | 31.1 | 129K |
| PRISM_GW_M | 9,295 | 56.1 | 521K |
| PRISM_GW_N | 7,215 | 42.5 | 307K |

0 cut tool outputs in the pilot.

## 3. What each fix did

### F1 / F3: the occurrence spiral (bd-signature-05)

- **Result:** 3 / 3 solved, in 36, 55 and 37 turns. PRISM_GW_M was 1 / 3, with two runs ending at `occurrence` 46–47.
- **Occurrence errors:** 3–5 per run (BASELINE_LSP had 3–11).
- **F1 notes:** 3, 7 and 3 per run.
- **F3:** never needed. No three failed calls in a row differed only by the number.

### F2: the self-edit checklist and pre-edit snapshot (delete tasks)

**bd-delete-06:** 3 / 3. No `done` was rejected, so no checklist fired; this result is not evidence for F2.

**bd-delete-08:** 1 / 3. Seed 902 solved it in 14 turns without a rejection. Seeds 901 and 903 failed:

| | Seed 901 | Seed 903 |
|---|---|---|
| Checklists | 3 | 2 |
| Original code read through `prism_read_code` after the first checklist | at turns 40, 47 | at turns 43, 45, 47 |
| Later calls on `_reloader.py` / `tests/test_serving.py` | 12 / 16 | 7 / 2 |
| The line the checklist named, at the end | unchanged: `subprocess.call(sys.argv, …)` | unchanged: `[sys.executable] + sys.argv[1:]` |

- **What worked:** the model now reads the removed code and its own replacement, instead of only the test file.
- **What did not:** it does not correct the semantics. The original `_get_args_for_reloading` builds
  `[sys.executable, script, *args]` through several branches; the model keeps dropping the script path.

### F4: high fan-out

No pilot task reaches 40 references, so it never fired.

### bd-signature-03 / 901 (the one new loss)

- PRISM confirmed 0 references; the calls are on receivers whose type it cannot resolve.
- The `done` check reported "7 call(s) still pass `tz` positionally", then "1 call(s)" three times, without saying
  where. The model never found the last call.
- This is the case F5 (skipped) addressed: a gate count of calls that PRISM did not resolve.

## 4. Reading

**On these four tasks PRISM_GW_N recovers 4 of the 7 runs PRISM_GW_M lost** (5 / 12 → 9 / 12). It does that with
about 40% fewer tokens per run, because the spirals end. It is still below BASELINE_LSP (12 / 12).

| Mechanism | Evidence |
|---|---|
| **Occurrence guidance** (F1) | Strongest: bd-signature-05 went from 1 / 3 to 3 / 3, with no spiral. |
| **Snapshot and checklist** (F2) | Partial: the model reads the original code and its own edit, but on bd-delete-08 still writes the wrong replacement. This is now a semantic gap, not a navigation one. |
| **Look-alike / unresolved-call guidance** (F5) | Not built; bd-signature-03's loss is exactly its case. |

## 5. Next options (the user's decision)

1. **A pre-registered study of PRISM_GW_N against BASELINE_LSP on all 30 tasks.** New seeds, the same plan and
   analysis as the menu study.
   - The question: whether the hidden-rename gain (+0.33 there) holds while the delete / signature deficit shrinks.
   - The pilot alone cannot answer it: it covers 4 tasks and is selected on PRISM_GW_M's losses.
2. **Build F5 first** (offline-verified the same way), then option 1.
3. **Address delete semantics:** for example, show the removed definition's body inline in the checklist instead of
   only a pointer. Offline replay cannot show whether that helps; only model runs can.
