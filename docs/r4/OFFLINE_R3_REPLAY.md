# Offline replay: the R3 binding check right after every edit (2026-12-07)

**Read-only:**
- no harness change, no model run;
- the replay runs the harness's own edit functions and the existing R3 check (`r4/binding_check.check_tree`) on
  scratch worktrees.

**Scripts:**
- `docs/r4/offline_r3/replay.py`: the replay;
- `analyse.py` → `summary.json`;
- `classify.py` → `classified.json`.

**Question:** what if R3 ran immediately after every applied edit, instead of only at `done`?

## Setup

**Runs:**
- v2_breadth: 192 runs (both arms);
- v3_stage_b V3S1: 30 runs.

**Fidelity:**
- **221 of 222** runs replay to their recorded start tree and final tree exactly.
- 1 failed (`p3-hidden-07__BASELINE_LSP__403`) and is excluded.
- The flagged tasks (`bd-signature-07`, `bd-delete-07`) are excluded too.
- **Analysed: 205 runs (89 BASELINE, 90 PRISM, 26 V3S1), 2,511 applied edits.**

**How a finding is classed:**
- A finding (one free name of a changed or moved definition, bound differently than at the start) is tracked from the
  edit after which it appears to the edit after which it is gone.
- **On-target:** the name is the task's own target (the name being renamed, removed or moved, or its new name). This
  is the expected half-finished state of the task.
- **Off-target:** any other name: a side effect the agent may not know about.

**Today's behaviour, for reference:** R3 runs at `done` only once the task's own checks pass. In the logs it never
fired in an unresolved run.

## Results

| | v2 BASELINE | v2 PRISM | V3S1 | **All** |
|---|---|---|---|---|
| Runs / unresolved | 89 / 32 | 90 / 14 | 26 / 9 | **205 / 55** |
| Applied edits checked | 1,129 | 982 | 400 | **2,511** |
| Edits after which a new finding appears | 118 | 118 | 61 | **297 (11.8% of edits)** |
| … on-target (the task's own refactor in progress) | 104 | 111 | 57 | **272 (92% of alerts)** |
| … off-target | 14 | 7 | 4 | **25 (8%)** |
| Runs with ≥ 1 on-target alert | 33 | 34 | 17 | **84 (41% of runs)** |
| Runs with ≥ 1 off-target alert | 10 | 5 | 2 | **17 (8%)** |
| … unresolved runs (**catches**) | 3 | 3 | 2 | **8**, all `bd-move-02` |
| … resolved runs | 7 | 2 | 0 | 9 |

### 1. True positives (catches)

**8 of the 55 unresolved runs (15%)** get an off-target alert that names the bug that made them fail. That is
**every unresolved `bd-move-02` run** in all three sets (V2 BASELINE 3/3, V2 PRISM 3/3, V3S1 2/2).

**The alert names the exact line.** In the moved `is_namedtuple`:
- `NamedTuple` was `typing.NamedTuple`, and is now `typing_extensions.NamedTuple` or unbound;
- `is_subclass` is now imported from `cattrs.gen`, which does not define it.

**How much earlier:**
- the first alert comes **at turn 3–11**, right after the edit that wrote the wrong import;
- these runs called `done`, or hit the cap, at turns 59–60;
- so the alert comes **48–57 turns earlier**. Today's R3 never fired in these runs, because their tests failed.

**No other unresolved run has an off-target finding.** Immediate R3 has nothing to say about the other 47 unresolved
runs: loops, wrong logic, incomplete renames.

**What is not known:** whether a 24B agent would act on the alert. In 2 of the runs it later rewrote the import, and
twice it chose `typing_extensions` again.

### 2. False positives and noise

**On-target alerts are noise:**
- **272 of the 297 alerts (92%), in 41% of runs**, come from the task's own refactor in progress: a renamed name not
  yet updated everywhere, a removed function still used.
- Renames account for most of them (393 of 493 on-target episodes).
- The agent already knows these places from the task, and in the PRISM arm from the gateway's worklist.
- **Pushed unfiltered, R3 would fire on about every eighth edit and repeat what the agent is already doing.**

**Off-target alerts are almost always real:**
- **9 resolved runs** had off-target alerts. These were real slips the agent later fixed on its own:
  - `bd-move-03`: `DAY_OF_WEEK_TABLE` unbound in the moved function, fixed 8 turns later;
  - `bd-move-05`: `ColorTriplet` re-bound to a local copy, fixed 9–15 turns later.

  So they are early warnings, not false alarms.
- **1** persisted in a resolved run (`bd-move-05` PRISM 403: `ColorTriplet` duplicated): a real rebinding the tests
  did not care about. That is the **only false positive** at the end.

**Transient off-target findings (gone within 5 turns) are true while they last:**
- they appear in 6 runs, all **intermediate broken imports** while an import block was being rewritten (`bd-move-02`
  ×4, `bd-move-03` ×1, `bd-move-08` ×1);
- these are the "file A before file B" case, and **they cluster in runs that are already being caught** (5 of 6).

### 3. Latency

| | Per edit |
|---|---|
| Immediate R3 (`ast` only, no PRISM) | **median 0.13 s**, p95 0.63 s, max 1.4 s |
| For comparison: PRISM full rebuild per structural edit | median 24.9 s, p95 41.1 s |

The check is effectively free: about **190 times cheaper** than a PRISM rebuild, and no model call.

## 4. Recommendation: **NO-GO before the main study.** Run the main study with V3 Step 1 as it is

1. **The gain is real but narrow.** It catches exactly one task's failure: 8 runs, 4% of runs, 15% of the unresolved
   ones, all `bd-move-02`. Whether the agent would fix the bug after the alert is unproven: twice it re-chose the wrong
   import on its own.
2. **Raw, it is mostly noise.** 92% of the alerts are about the task's own target. A deployable version needs a filter
   that suppresses names the run's own edits removed or renamed. That filter is new logic, not yet validated. The
   target-name filter used here relies on task metadata, which a task-agnostic harness does not have.
3. **Changing V3 now would reset its evidence.** Stage B validated V3-S1 as it is. A new post-edit message is
   agent-visible behaviour in both arms (R3 is neutral), so it would need its own Stage B screen.
4. **The cost would not be the obstacle:** 0.13 s per edit.

**Where it belongs: a candidate for after the main study, pre-registered now.**
- **Mechanism:** after each applied edit, run R3 and push only *new, off-target* findings, as one short item. Suppress
  names whose definitions the run's own edits removed or renamed.
- **Zero-cost check first:** replay this filter on the same 205 runs. Target: it keeps all 8 catches and the 9
  early warnings, and suppresses ≥ 95% of the on-target alerts.
- **Then** a Stage-B-style screen on move-heavy tasks.
