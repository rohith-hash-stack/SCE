# The breadth study's pilot (2026-11-29)

**Authorized by the user, 2026-11-29:** "You have my approval to prepare and execute the 12-run pilot using the six
development tasks, two experimental arms, and one seed." The same message accepted:
- the thresholds (`DESIGN.md` section 8);
- departures 5 and 6 (`TASKS.md` section 3);
- the gateway's narrower tracking on tasks such as bd-signature-03, to be documented in the final report, neither hidden
  nor overstated;
- the 60-turn cap, identical for both arms.

**Not authorized:** the 192-run main study, and freezing the task list or the amendment. Both wait for the user's next
approval, after the pilot's report and the amendment are presented.

## 1. What the pilot is for

It checks, before the freeze:
- the health of the harness with the study's flags;
- the compute cost;
- how often the edit-fix rule applies;
- the variance assumptions behind the power figures, and so whether the design stays at 3 seeds or moves to 5.

**Its results never count toward the primary result:** the tasks are development tasks, already run in earlier phases.

## 2. Tasks, runs and controls

| | |
|---|---|
| Task file | `breadth/pilot.json` (`pilot_tasks.py`), design `breadth_pilot`; the sha256 is in section 5 |
| Tasks | p3-hidden-15, p3-hidden-03 (rename); p2-signature-01 (signature); p2-move-01 (move); r4s-delete-08, r4s-delete-09 (delete) |
| The selection rule | fixed before any run (`pilot_tasks.py`): Phase 3b's two renames, the only development tasks with several seeds in both arms at 60 turns; then the first Python task of each other family in `phase2/tasks.json`, and the second delete. A task failing admission is replaced by the next in that order |
| Preparation | as the held-out tasks: the 60-turn sentence; the target named by its kind (p3-hidden-15's `SessionMiddleware` is "the class"); the delete exclusion rule (neither delete is excluded) |
| Arms | BASELINE_LSP and PRISM_GW_C, as in the main study |
| Flags | `--ledger --phase1 --raw-tools --feedback --guards --edit-fix` in both; `--gateway-families` too, which acts in the gateway arm only; `--record-final` in both (recording only: each run's final patch, `FINAL_STATE.md`) |
| Limits | turn cap 60 and budget 1,000,000 tokens, both arms |
| Seed | 400 (the main study uses 401–403) |
| Order | 6 blocks of one task, both arms; the arms' order alternates, so each runs first in 3 blocks |
| Environment | as Phase 3b: devstral-small-2 with the pinned model layers, Ollama 0.34.0, 2 × T4, temperature 0.2; checked by the cell before any run; the raw-template pre-flight |
| Cell | `kaggle/r4_breadth_pilot_cell.py`; results to `reports/r4/breadth_pilot` |

**Admission** (the same checks as the held-out tasks): `admission/pilot_dry_runs.json`, section 5.

## 3. The report (`pilot_report.py`, written before the pilot)

| Item | What |
|---|---|
| Health | Phase 3b's check: more than 2 infrastructure deaths, or parse errors at 2% of turns or more, fail. Also: missing runs, runs exiting with an error, endings per arm |
| Cost | wall minutes per run by arm (including each run's environment set-up); run hours projected for 192 and 320 runs |
| Edit fixes | per arm: runs where the rule applied, and the total |
| Gateway | PRISM_GW_C: interventions by type, `done` blocks, blocked edits, start places, places pending at the end |
| Outcomes | per task and arm, descriptive only |
| Variance | the identical-transcript share; the simulated power grid; the pilot tasks where both arms had the same outcome |

## 4. The seed rule (fixed before the pilot)

**What the pilot can and cannot estimate:**
- **Cannot:** the spread of difficulty across tasks (`sd_task`) or of PRISM's effect (`sd_effect`). Six tasks with one
  run per arm are too few. They stay the design's assumptions, with a sensitivity at sd_task 1.0 and 2.0 (reported, not
  part of the rule).
- **Can:** the assumption that seeds are independent. At temperature 0.2 a seed can repeat an earlier seed's
  transcript, and the analysis counts identical transcripts once, so a repeat costs a run. The share (`dup`) comes from
  the only multi-seed data in these two arms at 60 turns: Phase 3b's runs of p3-hidden-15 and p3-hidden-03. The pilot,
  with one seed per task and arm, adds no pair.

**The rule:** simulate the design's power model with that `dup` (`power_sim.study`, 4,000 studies per cell, rng seed
20261129). **If the power of 32 tasks × 3 seeds at delta 1.2 falls below 0.80 for either sd_effect (0.5 or 1.0), the
design moves to 5 seeds; otherwise it stays at 3.** The design's figure was 0.82–0.88 with `dup` = 0.

**Also reported, for the user's decision, not part of the rule:**
- the pilot's health: a failed check is fixed and validated before the main study, whatever the seeds;
- the cost of 192 and 320 runs at the pilot's mean;
- floor or ceiling: if both arms agree on most pilot tasks, the main study may be less informative than planned.

## 5. Status

| Step | Status |
|---|---|
| Task file and answer keys | `pilot.json`, `pilot_gold/` |
| Admission dry run | section 6 |
| The cell | `kaggle/r4_breadth_pilot_cell.py`, pinned to the code commit in section 7 |
| The pilot runs | the user runs the cell |
| The report | after the runs: `pilot_report.py`, then presented with the amendment for approval |
