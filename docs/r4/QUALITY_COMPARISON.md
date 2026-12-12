# Quality comparison: v2_breadth, v3_stage_a, v3_stage_b (2026-12-07)

**Read-only:** no code change to the harness, no model run.

**Script:** `docs/r4/quality_comparison/compare.py`, which writes `compare.json`. Every metric is computed the same
way for every configuration, from the logged turn records and score files.

**Clean** excludes the two flagged tasks (`docs/r4/TASK_FLAGS.md`): `bd-signature-07` (confirmed defect) and
`bd-delete-07` (suspected defect, 0 of 18 ever).

**Read these with care:**
- **Seeds differ:** v2_breadth used 401–403, the V3 stages 601–602. Stage B showed that same-seed runs are not
  reproducible anyway, so every comparison here is between independent draws.
- **Sizes are small:** Stage B has 30 runs per arm, Stage A 6. One task flipping both seeds moves Stage B by
  6.7 points.
- **Configurations differ:**
  - v2_breadth: harness V2 with `edit_lines` **on**, 32 tasks;
  - Stage A: V3-S12 with `edit_lines` off;
  - Stage B: V2 / V3-S1 / V3-S12, all with `edit_lines` off, BASELINE_LSP only, on 15 loop-prone tasks.

  **The overall table therefore mixes task sets.** Use §2 for deltas.

## 1. Overall

| | v2_breadth BASELINE | v2_breadth PRISM | stage_a BASELINE | stage_a PRISM | stage_b V2 | stage_b V3S1 | stage_b V3S12 |
|---|---|---|---|---|---|---|---|
| Tasks × seeds | 32 × 3 | 32 × 3 | 6 × 1 | 6 × 1 | 15 × 2 | 15 × 2 | 15 × 2 |
| Runs | 96 | 96 | 6 | 6 | 30 | 30 | 30 |
| **Resolved, raw** | 57 (59.4%) | 76 (79.2%) | 3 (50.0%) | 4 (66.7%) | 13 (43.3%) | 17 (56.7%) | 17 (56.7%) |
| **Resolved, clean** | 57/90 (63.3%) | 76/90 (84.4%) | 3/6 (50.0%) | 4/6 (66.7%) | 12/26 (46.2%) | 17/26 (65.4%) | 17/26 (65.4%) |
| Turns, mean / median | 43.0 / 60 | 33.1 / 26 | 55.2 / 59 | 38.0 / 34 | 48.7 / 60 | 47.1 / 60 | 49.0 / 60 |
| Turn-cap rate | 50.0% | 24.0% | 50.0% | 16.7% | 60.0% | 50.0% | 60.0% |
| Tokens per run, mean | 244K | 263K | 295K | 314K | 273K | 283K | 303K |
| Wall time per run, mean (total) | 6.5 min (10.4 h) | 5.3 min (8.6 h) | 8.4 min (0.8 h) | 10.1 min (1.0 h) | 9.8 min (4.9 h) | 9.0 min (4.5 h) | 8.6 min (4.3 h) |
| **Refused repeat turns per run** | 10.0 | 6.8 | 2.2 | 0.5 | 10.0 | **2.3** | 2.6 |
| **Loop-lost turns per run** | 9.9 | 6.8 | 0.0 | 0.8 | 9.1 | **1.6** | 1.2 |
| **Runs with ≥ 5 refusals** | 37.5% | 22.9% | 33.3% | 0% | 43.3% | **13.3%** | 23.3% |
| Edits per run (applied + failed) | 15.5 | 13.6 | 25.7 | 19.0 | 17.0 | 19.9 | 19.4 |
| **Failed-edit rate** | 18.1% | 19.4% | 14.9% | 23.7% | 13.9% | 23.1% | 20.8% |
| Syntax-breaking edits per run | 0.42 | 0.03 (+33 blocked by the gateway) | 0.17 | 0 (+4 blocked) | 0.23 | 0.07 | 0.03 |
| Runs ending with an unparsable file | 2 | 0 | 0 | 0 | 1 | 0 | 0 |
| Parse / broken-JSON turns per run | 0.61 | 0.02 | 0.33 | 0.33 | 0.30 | 0.17 | 0.00 |
| Runs with a broken-reply streak ≥ 3 | 2 | 0 | 0 | 0 | 1 | 0 | 0 |

**Definitions:**
- **Failed-edit rate:** edit calls (not refused) answered with an error, plus PRISM-gateway blocks, over all edit calls.
- **Syntax-breaking edits:** the edit tool warned that the file no longer parses.
- **Loop-lost turns:** `turns_lost_to_loops` (spec §8.2).

## 2. Apples-to-apples slices

### 2a. The 15 Stage B tasks: `edit_lines` off vs V3 Step 1 (BASELINE_LSP)

| Slice | v2_breadth BASELINE (`edit_lines` **on**) | stage_b V2 (`edit_lines` **off**) | stage_b V3S1 (off + Step 1) | stage_b V3S12 |
|---|---|---|---|---|
| **Raw, 15 tasks** | 16/45 (35.6%) | 13/30 (43.3%) | **17/30 (56.7%)** | 17/30 (56.7%) |
| **Excl. bd-delete-07, 14 tasks** | 16/42 (38.1%) | 13/28 (46.4%) | **17/28 (60.7%)** | 17/28 (60.7%) |
| **Excl. both defects, 13 tasks** | 16/39 (41.0%) | 12/26 (46.2%) | **17/26 (65.4%)** | 17/26 (65.4%) |

Same 15 tasks, raw:

| | v2_breadth BASELINE | stage_b V2 | stage_b V3S1 | stage_b V3S12 |
|---|---|---|---|---|
| Turn-cap rate | 73.3% | 60.0% | 50.0% | 60.0% |
| Refused turns per run | 13.5 | 10.0 | **2.3** | 2.6 |
| Loop-lost turns per run | 13.0 | 9.1 | **1.6** | 1.2 |
| Runs with ≥ 5 refusals | 57.8% | 43.3% | **13.3%** | 23.3% |
| Failed-edit rate | 19.5% | **13.9%** | 23.1% | 20.8% |
| Syntax-breaking edits per run | 0.24 | 0.23 | 0.07 | 0.03 |
| Parse / broken-JSON turns per run | 1.22 | 0.30 | 0.17 | 0.00 |
| Tokens per run | 310K | 273K | 283K | 303K |

**The decomposition** (clean, 13 tasks; differences between independent draws, so small-n caveats apply):

| Step | Resolved | Δ |
|---|---|---|
| v2_breadth BASELINE (`edit_lines` on) | 41.0% | – |
| → turning `edit_lines` off (stage_b V2) | 46.2% | **+5.2 pts** |
| → adding V3 Step 1 (stage_b V3S1) | 65.4% | **+19.2 pts** |
| → adding Step 2 (stage_b V3S12) | 65.4% | 0 |

**Per task** (resolved / runs; v2_breadth → V2 → V3S1):
- **Gains with V3S1:**
  - p3-hidden-05: 0/3 → 0/2 → **2/2**;
  - p3-hidden-10: 0/3 → 0/2 → **2/2**;
  - bd-delete-08: 0/3 → 0/2 → **1/2**.
- **Gain with `edit_lines` off:**
  - p3-hidden-14: 1/3 → 2/2 → 2/2 (the shard 8 broken-JSON task).
- **Never resolved in any arm:**
  - bd-delete-01, bd-delete-05, bd-move-02, p3-hidden-07;
  - bd-delete-07 (a defect);
  - bd-signature-07 (a defect; V2 1/2, by also rewriting the unrelated `noxfile.py` calls).
- **Always resolved:** the other 5 tasks.

**Reading:**
- **`edit_lines` off:** fewer failed edits (19.5% → 13.9%), fewer parse errors (1.22 → 0.30 per run), and a modest
  resolution gain.
- **V3 Step 1:** the large step, by removing loop exhaustion: refusals 10.0 → 2.3, and runs with ≥ 5 refusals 43% →
  13%. The freed turns go partly into more edits, and more of them fail: 13.9% → 23.1%.
- **Run-to-run variation:** a V3S1 run's resolution cannot be attributed to the loop breaker one by one (Stage B
  report). The +19 points rests on 3 tasks, and in 2 of the 5 gained runs V3S1 never triggered. Treat it as
  direction, not size.

### 2b. The 6 Stage A tasks (V3-S12, `edit_lines` off, seed 601) vs v2_breadth

| | v2_breadth BASELINE | stage_a BASELINE | v2_breadth PRISM | stage_a PRISM |
|---|---|---|---|---|
| Resolved | 4/18 (22.2%) | 3/6 (50.0%) | 9/18 (50.0%) | 4/6 (66.7%) |
| Turn-cap rate | 83.3% | 50.0% | 50.0% | 16.7% |
| Refused turns per run | 15.3 | 2.2 | 11.8 | 0.5 |
| Loop-lost turns per run | 15.3 | 0.0 | 11.7 | 0.8 |
| Runs with ≥ 5 refusals | 61.1% | 33.3% | 50.0% | 0% |
| Failed-edit rate | 23.3% | 14.9% | 23.2% | 23.7% |
| Syntax-breaking edits per run | 0.50 | 0.17 | 0.11 | 0 |
| Parse / broken-JSON turns per run | 3.06 | 0.33 | 0.06 | 0.33 |
| Tokens per run | 361K | 295K | 407K | 314K |

**Per task** (v2_breadth 3 seeds → stage_a 1 seed):

| Task | BASELINE | PRISM |
|---|---|---|
| bd-delete-01 | 0/3 → **1/1** | 0/3 → 0/1 |
| bd-move-02 | 0/3 → 0/1 | 0/3 → **1/1** |
| p3-hidden-14 | 1/3 → 1/1 | 3/3 → 1/1 |
| p3-hidden-12 | 3/3 → 1/1 | 3/3 → 1/1 |
| p3-hidden-07 | 0/3 → 0/1 | 3/3 → 1/1 |
| bd-delete-05 | 0/3 → 0/1 | 0/3 → 0/1 |

**Reading:**
- The direction is the same in both arms: far fewer loop turns, fewer turn-cap endings, fewer tokens.
- **n = 6, one seed: not usable as an effect size.**
- PRISM's `bd-move-02` 1/1 is the first resolution of that task in any PRISM run.

## 3. Failure-mode shift (unresolved runs)

**Classification:** one primary cause per unresolved run, the same rule everywhere, first match wins.
1. **Task defect:** the task is flagged.
2. **Syntax corruption:** the run ends with a file the agent left unparsable.
3. **Loop exhaustion:** the run hits the turn cap with ≥ 5 refused turns.
4. **Turn cap, light looping:** the run hits the turn cap with < 5 refused turns.
5. **Wrong edit:** the agent called `done`, and the hidden tests fail.

**All runs:**

| Cause | v2_breadth BASELINE | v2_breadth PRISM | stage_b V2 | stage_b V3S1 | stage_b V3S12 |
|---|---|---|---|---|---|
| Unresolved, total | 39 | 20 | 17 | 13 | 13 |
| Task defect | 6 | 6 | 3 | 4 | 4 |
| Syntax corruption | 2 | 0 | 1 | 0 | 0 |
| **Loop exhaustion** | **20** | **12** | **9** | **2** | 3 |
| Turn cap, light looping | 10 | 2 | 4 | 6 | 6 |
| Wrong edit (said done) | 1 | 0 | 0 | 1 | 0 |

**Same 15 tasks only:**

| Cause | v2_breadth BASELINE (45 runs) | stage_b V2 (30) | stage_b V3S1 (30) | stage_b V3S12 (30) |
|---|---|---|---|---|
| Unresolved | 29 (64%) | 17 (57%) | 13 (43%) | 13 (43%) |
| Task defect | 6 | 3 | 4 | 4 |
| Syntax corruption | 1 | 1 | 0 | 0 |
| **Loop exhaustion** | **16 (36% of runs)** | **9 (30%)** | **2 (7%)** | 3 (10%) |
| Turn cap, light looping | 5 (11%) | 4 (13%) | 6 (20%) | 6 (20%) |
| Wrong edit (said done) | 1 | 0 | 1 | 0 |

**Reading:**
- **Loop exhaustion was the main failure, and V3 Step 1 mostly removed it** (36% → 30% → 7% of runs on the same
  tasks).
- **What remains is "turn cap without heavy looping"** (11% → 20%): runs that keep working, editing and failing edits,
  until the cap. This is the type-A residue of the Stage B report: freed turns that do not become correct edits.
- **Task defects** are now about a third of V3S1's unresolved runs (4 of 13). Fixing or excluding them matters for
  any next measurement.
- **Syntax corruption and broken JSON** are rare everywhere, and lowest with `edit_lines` off plus V3.

## 4. Bottom line

| Change | Resolution effect (same tasks, clean) | Quality effect |
|---|---|---|
| `edit_lines` off | +5 pts (small n) | failed edits −6 pts; parse errors −75% |
| + V3 Step 1 | +19 pts (direction; 3 tasks carry it) | loop turns −80%; loop exhaustion 30% → 7% of runs; failed-edit rate +9 pts |
| + Step 2 | 0 | none measurable (dropped) |

**Remaining bottleneck:** runs that reach the turn cap while editing (20% of runs on these tasks) and the 4 tasks
never solved by BASELINE. On those tasks the problem is the content of the edits, not loops.
