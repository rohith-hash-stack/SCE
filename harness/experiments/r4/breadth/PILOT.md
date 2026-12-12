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

**Since (2026-11-30):** the main study is frozen (`AMENDMENTS.md`, the breadth study's section); its cell is not pinned
and no main-study run has been launched. The pilot's task environments ran on the system CPython 3.12.3 (its records);
the main study's are pinned to uv-managed CPython 3.12.13 (`AMENDMENTS.md` section 5a).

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
| Task file | `breadth/pilot.json` (`pilot_tasks.py`), design `breadth_pilot`; its task list's sha256 is in section 7 |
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

**Admission** (the same checks as the held-out tasks): `admission/pilot_dry_runs.json`, section 6.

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
| Admission dry run | 30 of 30 pass (section 6) |
| The cell | **pinned** (2026-11-29, section 7) |
| The pilot runs | **run** by the user on Kaggle, 2026-11-29: 12 of 12 (`reports/r4/breadth_pilot/`) |
| The report | `reports/r4/breadth_pilot_report.json`: health passed; the seed rule selects 3 seeds (power 0.885 and 0.806); 5 of 6 tasks with the same outcome in both arms |
| Decisions on it | the user, 2026-11-30: the ceiling effect accepted as a pilot limitation, the 32 held-out tasks kept; 3 seeds retained (`AMENDMENT_DRAFT.md` section 4) |
| Quality evaluation | `QUALITY_PILOT_REPORT.md` (local, and on Kaggle: `reports/r4/breadth_pilot_quality/`, commit `a9055d34`) |

## 6. Admission

The same checks as the held-out tasks (`TASKS.md` section 2), through the real runner with the pilot's flags:
`phase2_dryrun --guards --edit-fix --empty-every-arm --all-families --gateway-families --partial`, both arms, three
scripts (the answer key replayed, an immediate `done`, half the answer key). **30 of 30 runs as required**
(`admission/pilot_dry_runs.json`). The tightest turn budget: r4s-delete-09's answer key takes 50 of 60 turns (47 in
PRISM_GW_C). The same 30 runs, repeated on the code with final-state and environment recording, gave identical score
files (`FINAL_STATE.md` section 9.4).

## 7. The pin (approved by the user, 2026-11-29)

| Item | Pinned value |
|---|---|
| Cell | `kaggle/r4_breadth_pilot_cell.py` |
| Branch | `feature/option3-contract-axis` |
| `CODE_COMMIT` | `562e977b79bd1ae53f0e496eeb804112d895ff18` |
| `CODE_TREES["src"]` | `2467f0e97ba9d40a55785e91d8467fc8b0256110` |
| `CODE_TREES["harness"]` | `b67d906ef73f2c20776d293acf269b79c82e046b` |
| Task file | `harness/experiments/r4/breadth/pilot.json` |
| `TASKS_SHA` (the task list's sha256) | `ce607ad061a7c8d1d0ec784e7c7fd74acce92ea0bdfe8131fdfa7a2d11732a0e` |
| Runs | 6 tasks × 2 arms (BASELINE_LSP, PRISM_GW_C) × seed 400 = 12, one shard, 6 blocks, each arm first in 3 |
| Flags (both arms) | `--ledger --phase1 --raw-tools --feedback --guards --edit-fix --gateway-families --record-final`; turn cap 60; budget 1,000,000 tokens |
| Model and runtime | `devstral-small-2:24b-instruct-2512-q4_K_M`, its three layer digests; Ollama 0.34.0; 2 × T4 (checked by the cell before any run) |
| Results | `reports/r4/breadth_pilot/` (with `final_state/` and `attempts/`) |

**Validated at pinning:**
- The cell parses.
- The commit is on the remote branch, and its `src` and `harness` trees are the pinned ones.
- The task file at that commit recomputes to `TASKS_SHA`, and records it.
- The cell's own task checks pass against it: design `breadth_pilot`, the two arms, 12 distinct runs, every block
  running both arms.
- Apart from the four pinned values, the cell is byte-identical to its prepared version.

The cell itself lies outside the two checked trees, so this commit, which pins it, does not change what it checks.

**Kaggle settings:** Accelerator GPU T4 ×2; Internet on; the secret `GITHUB_TOKEN`, owned by `rohith-hash-stack`,
with push access to the branch.

**Expected duration** (Phase 3b's measured runs of the same two arms: 8.1 minutes on average, 28.4 at most): about
1.6 hours of runs plus 20–30 minutes of set-up; at worst about 6 hours. One session (the cell starts no run in its last
30 minutes of 11.5 hours; run it again to continue).

**To run** (only once the user approves it): paste the whole of `kaggle/r4_breadth_pilot_cell.py` into one Kaggle
notebook cell and run it, unedited.
