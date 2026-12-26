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
| `<run>.final.json` | `format` (1); `run`, `task`, `version`, `seed`; `parent` and `parent_tree`; `start_tree` and `final_tree`; each patch's file name, sha256 and bytes; `final_files`, the files the final patch changes; `post_loop`, the fields the runner adds to the loop's summary (`edit_fixes`, PRISM's `history` record, `injected`), for a resume. Written last, whole (a temporary file renamed) |
| `<run>.env.json` | (section 9) the environment the run was built in: Python (`sys.version`, the version asked for and the project's spec), **uv's version**, the platform (system, release, machine, libc), the install strategy and steps (name, exit code), `uv pip freeze` and its sha256 |
| `<run>.error.json` | only if recording failed: `{"run", "errors": [{"part": "environment" or "final_state", "error"}]}`; the two records fail independently. The run is then scored as always (recording is never fatal) |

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

## 6. The four limits, assessed (2026-11-29)

Checked on the 32 study tasks and on real model runs; the scripts are in `limits/`, their outputs in
`admission/final_state_validation/limits/`.

### 6.1 Git-ignored files are not in the patches

**What the survey found** (`limits/ignored_survey.py`; each of the 22 distinct repository-and-commit starts of the 32
tasks, built as a run builds it, then one visible test file run):

| Kind | Where | What makes it |
|---|---|---|
| Untracked files that are not ignored | **none**, after set-up or after a test run | – |
| Install metadata | `aiohttp.egg-info/`, `sqlglot.egg-info/` | the editable install |
| A version file | `sqlglot/_version.py` | setuptools-scm, from the git metadata, at install |
| Compiled extensions and their builds | pendulum (`rust/target/`, one module in `src/pendulum/`); pydantic (`pydantic-core/target/`, `pydantic-core/python/`) | the install's Rust build |
| Test caches | `.hypothesis/` (cattrs, packaging); `tests/keys/` (scrapy) | the test run |
| The harness's virtualenv | `.r3-venv/` | the set-up (left out of the trees as a harness file) |

**The primary outcome is unaffected.** Scoring runs in the run's own worktree, before it is removed, with every one of
these files present; the tree hashes and `agent_files` leave ignored files out, and so do the patches. (Section 6's
earlier wording, "the scorer does not see them either", was inaccurate: the scored tests run with them; only the
file lists and trees leave them out.)

**How they are regenerated:** by the same environment builder, on the rebuilt state (`final_state verify --rescore`
does this): the editable install rewrites the metadata and the version file, builds the extensions, and the tests
write their caches. Every target of the 32 tasks is Python source; none is in the Rust code, so a run cannot change
what the extensions are built from.

**Evidence that regeneration gives the same scored result:** 30 of 30 recorded dry runs and 40 of 40 Phase 3b runs
re-score identically after regeneration (sections 5 and 6.4).

**For the quality evaluation:** checks run on the rebuilt state after set-up; whatever a check needs that git ignores
is rebuilt, never taken from the patch.

### 6.2 The final patch does not keep the order of the edits

**What the transcript keeps, per turn** (`<run>.jsonl`): the model's raw reply; the tool and its **complete
arguments** (an edit's whole `old` and `new`); the first 300 characters of the tool's reply and a sha256 of all of
it; its token count; `gateway_blocked` (the call never ran), `loop_refused` (it ran, its reply was replaced),
`repeat_of_turn`; the gateway's interventions; the done gate's verdict. Only `edit_file` changes files (PRISM's tools,
the other shared tools and the gateway never write). So the edit sequence is complete, and each edit's reply opens
with its result: applied, refused and why, or the edit-fix rule's note.

**Not kept:** the full text of long tool outputs (a test run's log past 300 characters). Their hashes are kept.

**The check that transcripts and patches agree** (`limits/replay_check.py`, `limits/replay_rescore_p3b.py`): rebuild
the start state; apply every edit the gateway did not block, in order, through the real tool with the run's flags;
each reply must match the recorded head, and the end state must match the record.

| Runs | Edits replayed | Result |
|---|---|---|
| The pilot's 30 dry runs (scripted) | 288 | 30 of 30 reach the recorded final tree; every reply matches |
| Phase 3b's 40 BASELINE_LSP and PRISM_GW_C runs (devstral on Kaggle, real model behaviour) | 1,115: 638 applied, 477 refused, 276 loop-refused | 40 of 40: every reply matches; the changed files equal the score file's `agent_files` (Phase 3b recorded no tree) |

**Not yet exercised by a replay:** an edit applied by the edit-fix rule (Phase 3b ran without it), an edit the gateway
blocked (in all of Phase 3b's gateway arms it blocked only `done`), and the signature, move and delete families. The
pilot's runs will be the first to have them; the check is designed to cover them.

**How the two are combined in the quality analysis:**
- **The final state** (the patch, rebuilt): every check on code (regressions, scope, new findings).
- **The transcript, replayed:** the intermediate states and behaviour (edits later undone, refused and repeated edits,
  failed attempts, edits outside the final patch, calls after the last edit, summary against changes).
- **Intermediate against final:** lines touched by applied edits against lines in the final patch (churn); edits whose
  effect the final patch does not hold (undone or overwritten).
- **First, per run, the replay must reach the recorded final tree.** A run where it does not is reported as a
  transcript-record mismatch; its code checks still use the record, and its intermediate measures are left out and
  counted, never silently.

### 6.3 Runs that stop before the loop ends have no record

**The kinds of ending** (`runner.outcome`):

| Ending | Score file | Final-state record | Identified by |
|---|---|---|---|
| resolved, unresolved, stuck, stuck_done, budget | yes | yes | the score file's `outcome` |
| `error`: the model call failed inside the loop | yes | yes (the loop ended) | `outcome` "error", `end` "model_error…" |
| a harness or infrastructure failure (an exception) | no | no | `<run>.error.json`, with the stage it stopped at; `pilot_runs.jsonl`'s exit code |
| the session cut a run off mid-loop | no | no | a transcript with no summary, no score file |
| a recording failure | yes | `final_state/<run>.error.json` | that file |

**How they are counted now:** the health check counts infrastructure deaths, a missing run counting as one, and fails
a shard above 2. **The existing cell re-runs missing runs when it is run again** (it stops with "runs are missing - run
the cell again"): a manual retry, already part of Phase 3b's protocol, not a new one. No automatic retry exists, and none
is added.

**Two gaps found** (section 7, findings 2 and 3): a re-run overwrites the failed attempt's transcript and deletes its
`error.json`; and a run that finished its loop but stopped before its score file was written is, on resume, scored on
the start state.

**The primary count:** `DESIGN.md` does not yet say how an `error` run or a still-missing run counts. A rule is
proposed for the amendment (section 7, finding 4); it is the user's decision.

**In the quality evaluation, proposed:**
- the denominator is every planned run; each run is listed as recorded, record failed, or no record (with its ending
  and stage);
- a missing record is never a run with no defects: rates are over the recorded runs, with the number left out per
  arm beside them;
- for a yes/no outcome (any new regression, any new finding), the bounds as well: every missing run counted as having
  it, and as not;
- a difference in missing records between the arms is reported as a finding in itself.

### 6.4 Re-scoring can differ: the environment and unstable tests

**How the environment is built** (`r3/pybuild.py`): one virtualenv per run, through uv; with a `uv.lock`, `uv sync
--frozen` (10 of the 22 starts); otherwise every dependency resolved as of the commit's date (`--exclude-newer`; the
other 12).
Python 3.12 for all 22.

**Evidence:**
- **The same start built twice here:** 22 of 22 identical package lists (`uv pip freeze` hashes).
- **Kaggle against here:** Phase 3b's 40 runs, scored on Kaggle on 2026-11-26/27, re-scored here in a fresh
  environment: 40 of 40 equal, test by test (29 resolved, 11 stuck).
- **At admission,** every task's scored tests ran 3 times at the start and 3 at the reference state, and a flaky test
  was dropped or the task rejected: deletes by `sanity_tasks.py` (R3's gate), signature and move by `derive_tasks.py`,
  renames by `hidden_tasks.py`. Instability at a run's own final state is not covered by that.

**What is not recorded per run:** the exact Python version, the uv version (the cell installs uv without a pin) and
the installed packages. So a later difference could not be traced to an environment change from the record alone
(section 7, finding 1).

**How differences are reported, proposed:**
- the primary result always uses the original scores; a re-score never replaces one;
- every quality run starts with a re-score; per run, the original and re-scored status of each scored test;
- a difference is classified by running that test file 3 more times on the rebuilt final state, the start and the
  reference: **flaky** (its status varies), **environment** (stable here, unlike the original), or **unexplained**;
- a quality check that uses test results (regressions) counts only tests stable across 2 runs at the start and 2 at
  the end;
- counts per arm of each class.

## 7. Findings and proposals (all four accepted by the user, 2026-11-29; implemented in section 9)

| # | Finding | Proposal | Changes outcomes? | When |
|---|---|---|---|---|
| 1 | No per-run record of the environment: the exact Python, uv's version, the installed packages | `final_state/<run>.env.json`: Python version, uv version, platform, the install strategy and steps, `uv pip freeze` and its sha256. Recording only, about a second per run. Optional too: pin uv's version in the cell, a configuration change for both arms alike | no | before pinning: the Kaggle environment cannot be recovered afterwards |
| 2 | A re-run overwrites the failed attempt's transcript and deletes its `error.json` | before a run starts again, move what an earlier attempt left (transcript, summary, `error.json`, records) into `OUT/attempts/<run>.<n>/`. Recording only | no | before pinning |
| 3 | **A run whose loop finished, but which stopped before its score file was written (a scoring crash, or the session ending while tests run), is scored on the start state when resumed:** the loop's summary is reused, the fresh worktree holds none of its edits. Not seen in the 1,892 earlier runs checked: 8 had successful edits but no changed files, and each of them started once, with same-length replacements consistent with edits later undone, not with a resume | on resume, when a summary exists without a score file: rebuild the final state from its record and score that; with no record, stop the run as an error and report it. Never score the start state | only in that failure case, from wrong to right | before pinning, so the pilot and the main study run the same code |
| 4 | The primary count of `error` and missing runs is not pre-registered | each planned run counts once, at its last attempt; an `error` or still-missing run counts as **not resolved**, in both arms alike, with each listed; at most the existing one re-run of a run that never reached its score file; a sensitivity analysis leaving them out | defines the primary analysis | in the amendment, before the freeze |

**Not changed by any of these:** the primary metric, the task list, the arms, the flags that shape what the model sees,
and the turn and token limits.

## 8. Residual risks (documented, not removable)

- An environment built on Kaggle can differ from one built later (a package yanked, a wheel gone, a different
  platform build); finding 1 records it but cannot prevent it.
- A test can be unstable in ways three runs do not show.
- Edit-fix and gateway-blocked edits have not yet been replayed on real runs (6.2).
- Long tool outputs are kept only in part; their hashes show that they differed, not how.
- The quality evaluation's findings are bounded by the tools it uses, to be designed separately.

## 9. The accepted proposals, implemented (2026-11-29)

**Authorized by the user, 2026-11-29:** proposals 1–4 accepted; uv's version recorded, not pinned. Not authorized:
pinning or launching the pilot, freezing the amendment, any run of the main study.

**Unchanged:** the task list, the arms, the model and its settings, every flag that shapes what the model sees, the
turn and token limits, and the pilot cell (its flags already include `--record-final`).

### 9.1 What changed

| Proposal | Where | What |
|---|---|---|
| 1 Environment record (uv's version included) | `r4/final_state.py` (`environment`, `record_or_note`); `r3/runner.py` passes the run's environment | `final_state/<run>.env.json`, with `--record-final`, after the loop |
| 2 Earlier attempts kept | `r3/attempts.py` (`prepare`, `keep`); called first in `runner.run_task` | before a run starts again, what an earlier attempt left is moved (a re-run) or copied (a resume) into `OUT/attempts/<run>.<n>/`, with `attempt.json`; nothing overwritten or deleted |
| 3 The resume defect | `r3/attempts.py`; `runner.run_task`'s `resume` branch; `final_state.restore` | a run whose loop summary exists without a score file is **resumed**: its start state built as before, its recorded final patch applied, both tree hashes checked, then scored, with the loop's summary and `post_loop` fields; the score file is marked `resumed`. **Without a record it is refused** (`ResumeError`, `error.json` at stage `resume`, no score file). The start state is never scored as a run's result |
| 4 The counting rule | `breadth/counting.py`; `AMENDMENT_DRAFT.md` section 3 | every planned run once, at its last permitted attempt; `error` or missing = not resolved; the sensitivity analysis without them |

**The runner's order after the loop, now:** `edit_fixes`; PRISM's `history` record (before: after the record, both
after the loop); the records; then the review and scoring as before. A resume skips the loop and the objects built
for it (the tools, the gateway, the snapshot); the start state and its environment are built exactly as for a run.

**A resumed run's score file** holds the same fields as an uninterrupted one, plus `"resumed": {"from": "final_state
record", "kept": "attempts/<run>.<n>"}`.

### 9.2 Tests

| File | Tests | What |
|---|---|---|
| `tests/test_attempts.py` | 8 | fresh start; a died attempt moved, with its stage; a cut-off attempt named so; numbering never overwrites; a finished loop with its record resumed, files copied; without its record (or with a failed record) refused; **`run_task` refuses before it builds anything, and writes no score file** |
| `tests/test_final_state.py` | 11 | as before, plus: `restore` reaches the recorded tree; it refuses a wrong start or a changed patch; the environment record's fields; the two records fail independently; `post_loop` kept; no partial file left |
| `tests/test_breadth_counting.py` | 4 | completed (resolved, not), retried then resolved, `error`, died, died after its re-run, cut off, never started; primary and sensitivity rates; a resume is not an attempt; a third attempt is a listed deviation; runs across shard folders |

| The full suite, on this code (`-n 4`) | 3,631 | 3,627 passed, 4 failed, 62 skipped. The 4 (index-cache consistency, the Django decorated-symbol parity, `nlq_p1`'s planned run, a Django control replay) import none of the changed code; run without workers: 3 passed, 3 expected failures (`xfail`), none failing |
### 9.3 End to end (`limits/resume_validation.py`; evidence `admission/final_state_validation/decisions/`)

p2-signature-01 (werkzeug), the answer key replayed, PRISM_GW_C, the study's flags, through the real runner:

| Scenario | Result |
|---|---|
| A normal completion | resolved; final-state and environment records (Python 3.12.3, uv 0.11.32, `uv.lock`); no `attempts/` |
| B scoring crash, then a new start | first attempt: summary and record, `error.json` at `scoring`, no score file. Second: resumed, the model never called, `attempts/<run>.1` (`resume`), **score equal to A's** |
| C scoring crash without a record, then a new start | **refused** (`ResumeError`, stage `resume`), no score file |
| D interrupted mid-loop (an exception the runner does not catch) | the 3-turn partial transcript moved to `attempts/<run>.1` (`rerun`, "cut off"); the re-run's **score equal to A's** |
| E killed (SIGKILL) during scoring | summary and record, no score file; resumed; **score equal to A's** |
| C on the code before the fix (`d4172d40`) | **the defect reproduced:** a score file written, `unresolved`, no changed files, although the loop had replayed the answer key |

### 9.4 The new code on the pilot's 30 dry runs (`decisions/`)

The same 30 runs as section 5, on the new code with `--record-final`, against section 5's runs of the old code
without it:

| Check | Result |
|---|---|
| Admission checks | 30 of 30 pass |
| Score files and run summaries | 30 of 30 identical (`compare_newcode_with_record_vs_oldcode_without.json`) |
| Transcripts | 26 of 30 identical; the 4 half-done transcripts differ only in `output_sha`, `prompt_sha` and `output_tokens`, the failing-test text of section 5, reproduced by its no-record control |
| Rebuild and re-score | 30 of 30 (`verify_rescore_newcode.jsonl`) |
| Replay | 30 of 30 reach the recorded tree, every edit reply matching (`replay_newcode.jsonl`) |
| Environment records | 30 of 30; no recording error; no `attempts/` (no attempt failed) |

**Fixed during this validation:** the first version hashed `uv pip freeze` whole, and its editable line is the run's
own checkout at its random scratch path, so the 30 runs had 30 hashes. Now the editable entry is kept apart, its path
written `<worktree>`, and the hash covers the installed packages alone: the 5 runs of p2-signature-01 have one hash
(`example.env.json`; test `test_the_freeze_hash_leaves_out_the_runs_own_checkout`).

### 9.5 Limits that remain

- **A refused resume cannot be recovered by the harness.** A run whose loop finished without a record (a recording
  failure, or the flag off) is refused on every new start; it counts as missing, so not resolved (section 3 of the
  amendment draft). With `--record-final` on, as in the pilot's cell, this needs the record itself to have failed.
- **A resume rebuilds the environment.** Its scored tests run in a new environment of the same start; section 6.4's
  evidence says it is the same (22 of 22 builds, 40 of 40 Kaggle re-scores), not that it must be.
- **PRISM's `history` record and `edit_fixes`** come from the record's `post_loop` on a resume, not from live objects;
  they are what the first attempt computed.
- **The environment record describes the machine the run was built on,** read after the loop; it is not a guarantee
  that the same environment can be built again later.
