# Final-state recording, for the offline quality evaluation (2026-11-29)

**Authorized by the user, 2026-11-29:** "I approve adding final-patch recording to the harness before pinning the pilot
cell." The quality evaluator itself is not built or run; it is a separate, secondary evaluation, to be designed and
approved later. Task resolution stays the primary outcome.

## 1. Why

The runner removes each run's worktree once the run is scored (`r3/runner.py`, `run_task`'s `finally`). Before this
change, what survived was the score file (the changed-file list, the test results, the descriptive review) and the
transcript. The code a run left behind could only be rebuilt by replaying its edits from the transcript, which would
have to reproduce every tool's behaviour exactly, the edit-fix rule included, and could drift without notice. The
offline quality evaluation (regressions beyond the scored tests, scope, new static, type and lint findings, unsafe
patterns) needs the final state itself, compared with the start state, in both arms alike.

## 2. What is recorded

`--record-final` (`r3/runner.py`, `r3/pilot_run.py`, `r4/phase2_dryrun.py`); off by default. The module is
`r4/final_state.py`.

**When:** after the agent's loop has ended and the `edit_fixes` count is taken; before the descriptive review and the
scoring (scoring changes the worktree: it restores the scored test files and applies the hidden patch). Every run that
reaches scoring is recorded: resolved, unresolved, stuck at the done gate, at the turn cap or the token budget. A run
that dies before its loop ends (an infrastructure death) has no record; its `.error.json` is unchanged.

**Where** (beside the score files, never inside them): `OUT/final_state/`, with `<run>` = `<task>__<arm>__<seed>`, the
score file's own name.

| File | Content |
|---|---|
| `<run>.start.patch` | `git diff --binary --full-index --no-renames` from the task's `parent` tree to the start state: the start patch, the environment set-up's files that are not ignored, the after-index patch |
| `<run>.final.patch` | the same diff from the start state to the final state: everything the run changed |
| `<run>.final.json` | `format` (1); `run`, `task`, `version`, `seed`; `parent` and `parent_tree`; `start_tree` and `final_tree`; each patch's file name, sha256 and bytes; `final_files`, the files the final patch changes |
| `<run>.error.json` | only if recording failed: the error. The run is then scored as always (recording is never fatal) |

**The trees** are made as the scorer makes them (`runner.snapshot_tree`): tracked and untracked files through a
temporary git index; ignored files and the harness's `.r3-*` files left out. So `final_files` equals the score file's
`agent_files`, and the final patch holds exactly the changes the scorer saw. A git tree hash is a content hash:
equal trees mean byte-identical files, names and modes.

**On Kaggle,** the cell pushes the whole results folder, so `reports/r4/<stage>/final_state/` goes with it.

## 3. Why the runs cannot change

- The record is made after the loop ends: the model has had its last turn.
- It reads the worktree through a temporary index; the worktree, its own index and its files are untouched (unit
  test `test_the_record_changes_nothing_in_the_worktree`).
- It writes only into `OUT/final_state/`, outside the worktree.
- The score file, the run summary and the transcript are written as before; the analyses read `OUT/*.score.json` and
  `OUT/*.jsonl` and never see the subfolder.
- A failure is caught and written to `<run>.error.json`, so it can never turn a finished run into an infrastructure
  death or a re-run.

## 4. Validation procedure

| Check | How | Command |
|---|---|---|
| Unit tests | `tests/test_final_state.py`: every kind of change (edit, new file in a new folder, delete, binary file, mode change, non-UTF-8 file, untracked set-up file, ignored files, harness files); an empty change; the worktree unchanged by the record; a changed patch caught; a failed record noted, never raised; the comparison's normalisation | `pytest tests/test_final_state.py` |
| Recording changes nothing | the same dry run with and without `--record-final`; score files, run summaries and transcripts compared run by run, after normalising wall-clock times and the scratch folder's random name, which differ between any two runs | `final_state compare WITH WITHOUT` |
| Rebuild | each record: a fresh worktree at `parent`; the start patch applied, its tree equal to `start_tree`; the final patch applied, its tree equal to `final_tree`; both patches' sha256 as recorded | `final_state verify OUT NAME=CLONE ...` |
| Same score | the rebuilt final state's environment set up as the runner does, then the runner's own `score`: equal to the score file's `score`, whole; the outcome derived from it equal to the score file's `outcome` | `final_state verify OUT NAME=CLONE ... --rescore TASKS.json CACHE` |

## 5. Evidence (`admission/final_state_validation/`)

**The run:** the pilot's admission dry run (`PILOT.md`): 6 tasks (rename ×2, signature, move, delete ×2), both arms,
the answer key, the empty and the half-done scripts: 30 runs through the real runner with the study's flags, once with
`--record-final` and once without. Outcomes: 12 resolved, 6 stuck at the done gate, 12 stuck (blocked by the gateway).
All 30 passed their admission checks both times.

| Check | Result | File |
|---|---|---|
| Unit tests | 7 of 7 pass | `tests/test_final_state.py` |
| The full suite, on this code (`-n 4`) | 3,556 passed, 8 failed, 6 import errors. Every failure and error was outside the changed code (none of those test files imports the runner, `pilot_run`, the dry run, `final_state` or the gateway): 6 import errors and 1 failure from `pandas` and `pyarrow` missing in the fresh container, and tests documented to fail only under 4 workers. Installed, and run without workers, all 53 tests in those files pass (2 skipped) | – |
| Records written | 30 of 30, no `error.json`; 268 KB in all; final patches 0–24,152 bytes (median 1,452) | `records.json` |
| `final_files` equals the score file's `agent_files` | 30 of 30 | `records.json` |
| Score files, with and without the record | 30 of 30 identical | `compare_with_without.json` |
| Run summaries | 30 of 30 identical | same |
| Transcripts | 26 of 30 identical. The other 4 (below) differ only in `output_sha`, `prompt_sha` and once `output_tokens`; every tool, argument, output excerpt and outcome is the same | same |
| The 4 transcripts, explained | the half-done scripts (seed 44) of 4 tasks. Their mid-run `run_tests` call has failing tests, and a failing run's output includes the end of pytest's log: its run time and paths inside the run's randomly named scratch folder. The text, so its hash and every later prompt's hash, differs between any two runs. **A control, the same run twice without the record, shows the same difference** (same turn, 56 of 60 prompt hashes) | `compare_control_without_without.json` |
| Rebuild | 30 of 30: both patches' sha256 as recorded, the start tree and the final tree equal to the recorded hashes | `verify_rescore.jsonl` |
| Same score | 30 of 30: the runner's `score` on the rebuilt state equal to the score file's `score`, whole, and the outcome equal (13 with `resolved` true: the 12 resolved runs and one half-done run whose tests pass while the gateway still blocks `done`) | same |

**The normalisation** (`final_state compare`): numeric fields whose names end in a timing word (`seconds`, `_s`, `_ms`,
`elapsed` …) or are the process memory (`rss_mb`), and the scratch folder's random name in text and keys. Hashes,
token counts and every other field are compared as they are. Without it, 918 memory readings and 70 timings differed.

**An example** (`example/`): `p2-signature-01__PRISM_GW_C__42`, the answer key's replay in the PRISM arm: 4 files
changed, a 2,712-byte final patch, an empty start patch.

**A side finding, not changed:** in every arm, a failing `run_tests` output carries pytest's run time and the scratch
path, so two runs of one seed can see different prompt text after a failing test run. This is how the harness has
always behaved, in both arms alike; it adds to seed-to-seed variation, and it is one reason identical transcripts are
rare. Changing it would change what the model sees, so it is recorded here and left as is.

## 6. Limits

- **Ignored files are not recorded.** The scorer does not see them either, so the scored state is complete; a quality
  check that needs a build artefact must rebuild it.
- **The record is the final state only,** not the order of the edits; the transcript keeps that.
- **A run that dies before its loop ends has no record.**
- **Non-empty start patches are tested by the unit tests only.** No study or pilot task has a start patch or an
  after-index patch, and the environment set-up left no untracked file in the validation's runs, so every recorded
  start patch there is empty. The start state equals the `parent` tree in each such run (its hash is recorded and was
  checked).
- **Rebuilding needs the repository at `parent`** (each task's repository URL and commit are in the task file).
- **Re-scoring needs the task's environment,** set up again from the same cache rules as the run; a test whose result
  depends on time or the network could differ on a re-score for reasons unrelated to the record.
