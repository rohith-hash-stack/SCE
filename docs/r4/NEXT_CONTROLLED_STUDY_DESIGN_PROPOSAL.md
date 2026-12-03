# PRISM: next controlled-study design proposal (2026-12-03)

**Status:** proposal for review. **Nothing here is approved, implemented or run.**
- No source code, configuration, task, answer key, scorer or analysis was changed.
- No agent run or experiment was launched.
- The breadth study's verdict stays **INCONCLUSIVE**.

**Basis:** code `6518539d` (R1–R7), smoke report `6b401c17`. The commit is on the branch at the time of writing.

**Labels used throughout:**

| Label | Meaning |
|---|---|
| **[F]** | verified fact: from code, frozen artifacts or recorded runs, with its source named |
| **[S]** | smoke-test observation: one run per condition; descriptive only |
| **[H]** | research hypothesis |
| **[R]** | design recommendation |
| **[Q]** | unresolved question for your decision |

**Sources read:**
- `harness/experiments/r4/breadth/DESIGN.md`, `TASKS.md` and `MAIN_FREEZE_PACKAGE.md` (the frozen protocol);
- `reports/r4/breadth_main_analysis/REPORT.md` and `per_task.csv` (the frozen analysis);
- `reports/r4/BREADTH_FINAL_REPORT.md`;
- `reports/r4/retrospective_audit/RETROSPECTIVE_REPORT.md` and `run_features.json`;
- `docs/R1_R7_IMPLEMENTATION.md`;
- `docs/harness_v2_smoke/HARNESS_V2_SMOKE_TEST_REPORT.md`;
- `harness/experiments/r3/{harness_version,runner,loop,feedback,recovery}.py`;
- `harness/experiments/r4/breadth/power_sim.py`.

---

## 1. Executive summary

**[R] Next confirmatory study: one primary question, the shared-harness effect.**
> Does the frozen improved shared harness increase the resolution of held-out tasks for an ordinary IDE agent
> (BASELINE_LSP), compared with the breadth study's harness (V1)?

Key secondary, gatekept:
> On that same improved harness, does PRISM_GW_C resolve more tasks than BASELINE_LSP?

**Three arms:**

| Arm | Contents |
|---|---|
| `B-V1` | BASELINE_LSP, harness V1 |
| `B-V2` | BASELINE_LSP, the frozen improved harness |
| `P-V2` | PRISM_GW_C, the frozen improved harness |

Each arm answers exactly one comparison. No arm is added for completeness.

**[R] Why this primary rather than another PRISM-versus-baseline test:**
- **[F]** The retrospective audit found the largest failure class was **execution**, not discovery:
  - 28 of 53 unresolved runs left places the agent had already seen;
  - repeated-call loops and failed edits occurred in both arms.
- **[F]** In the 192 frozen runs (V1), runs with a streak of ≥ 5 consecutive refusals resolved **11 of 45 (24%)**,
  against **128 of 147 (87%)** for all other runs. Such streaks occurred in 16 of 32 tasks and in both arms.
  This is computed from `reports/r4/breadth_shard*/*.jsonl`, and it is a correlation, not a causal estimate.
- R1, R3, R4 and R5 are shared-harness changes. Comparing PRISM with baseline cannot measure them, because they act
  identically in both arms. Within BASELINE_LSP the harness contrast has no PRISM confound. In PRISM arms, harness V2
  also switches on R2 (`runner.py`: `gateway.uncertainty = True` only for version ≥ 2), so a V1/V2 contrast there would
  mix the two.

**[R] The R1 decision (section 5):**
- **Do not run a confirmatory study of R1 as it is.** The smoke test showed it works as designed but did not change
  behaviour in its two long episodes: 42 and 35 consecutive refusals.
- **Keep R1 as is, frozen, inside V2.**
- **Design one stronger, separately versioned candidate ("R1-S", a new harness version, never a silent change to
  R1).** Screen it in an exploratory development pilot on the breadth tasks, which are now development data.
- **Enter it into the confirmatory study only if it passes pre-registered screening criteria,** and then as its
  own fourth arm, `B-V3`, rather than replacing V2. That keeps V2's effect and R1-S's increment separately estimable.

**[R] Tasks:**
- a **new held-out set of 64 tasks**, 16 per family;
- a **pre-registered calibration screen** that removes tasks a calibration baseline solves every time;
- **3 seeds per task and arm**.

Section 8 sets out power, assumptions and limits. Under the frozen power model, 64 × 3 detects a mean risk difference
near +0.19 with power ≥ 0.92 in every scenario modelled. **No affordable design** powers an effect near the breadth
study's +0.115 (64 × 3: power 0.36–0.63 at +0.07–0.12).

**[R] Before any run, four gated phases:**
1. instrumentation (structured logging, no behaviour change, proven byte-identical prompts);
2. the R1-S development pilot (exploratory);
3. task mining and admission;
4. a frozen pre-registration.

Each phase needs your approval (section 14).

---

## 2. Current research position

| | |
|---|---|
| **[F] Frozen study** | BASELINE_LSP vs PRISM_GW_C, harness V1, code `394b44f3`, config `a8740998`. 32 held-out tasks (4 families × 8), 3 seeds, 192 runs, 0 errors |
| **[F] Primary** | mean d **+0.115**, 95% bootstrap CI **[−0.010, +0.250]**: **INCONCLUSIVE**. Unchanged and not reinterpreted here |
| **[F] Resolved** | BASELINE_LSP 64/96, PRISM_GW_C 75/96 |
| **[F] Secondary** | `resolved_and_completed` 57/96 vs 71/96; mean d +0.146, CI [+0.000, +0.302]; not in the decision |
| **[F] Ties** | 21 of 32 tasks have d_t = 0: 17 solved in all 6 runs (ceiling), 4 in none (floor: bd-delete-05, bd-delete-07, bd-move-02, bd-signature-07). All signal came from 11 tasks |
| **[F] Families** (descriptive) | renames +0.500 [+0.083, +0.833]; signature −0.042; move +0.083; delete −0.083 |
| **[F] Supporting model** | the mixed-effects logistic regression was **not estimable** (boundary fit: most tasks are all-or-none) |
| **[F] Status of the 32 tasks** | the retrospective audit declared them **development data, not held-out evidence** (`RETROSPECTIVE_REPORT.md`, header) |
| **[F] Since then** | R1–R7 implemented (`6518539d`), harness V2 opt-in (`--harness-version 2`), V1 reproducible; smoke tests PASS (`6b401c17`) |
| **[F] Decisive size** | the frozen report states that a decisive GO test at the observed mean and sd (0.115, 0.394) would need **46 tasks** |

## 3. Smoke-test evidence and implications

| Mechanism | **[S] Observation** | **[R] Implication for the study** |
|---|---|---|
| R1 | Notes once per episode; ≤ 1 re-show; no V1 wording; `stall` only on the 5-call no-edit cadence. But **42 and 35 consecutive refusals** (S5, S2); notes not followed (`recovered` 0 in both) | R1 as is cannot be expected to break loops. Loops are frequent (**[F]** 45 of 192 V1 runs had ≥ 5-refusal streaks) and associated with failure. **R1 is the decision point** (section 5) |
| R2 | Resolved and possible kept apart and not counted; `done` not blocked by possible references; limits not exercised | **[F]** possible references occur in only 3 of 32 breadth tasks (offline survey); limits in none. R2's effect on resolution **cannot be powered**: diagnostic outcome plus mechanism-exposure pre-registration only |
| R3 | One genuine challenge (S7), acted on at once; correctly absent elsewhere | Fires only on a move whose checks pass with a rebinding (**[F]** 3 of 48 V1 move runs). Diagnostic only |
| R4 | Running test and stack shown; V1 unchanged | **[F]** 1 of 192 V1 runs hit a timeout. Diagnostic only; record per run whether the condition occurred |
| R5 | 98 `edit_lines` calls, 0 parse errors, 11 of 11 refusals categorised | Broad reach (edit failures in both arms). Part of the shared-harness treatment; edit-recovery is a secondary outcome |
| R6 | L1–L4 collected (54 gateway messages) | Secondary/diagnostic outcomes for the PRISM arm, never primary (section 9) |
| R7 | Corrected starting places, read and edited by the agent | **[F]** nested-class calls matter in few tasks (bd-delete-07). Diagnostic plus exposure pre-registration |

**[R] Consequence:** only the broad-reach shared mechanisms (R1, R5) can plausibly move task resolution measurably.
The rare-trigger mechanisms (R2, R3, R4, R7) are evaluated at the mechanism level: triggered, correct, consumed. That
evaluation runs over every run, with per-task exposure stated before the study.

## 4. Recommended primary research question

| Candidate question | Arms needed | Assessment |
|---|---|---|
| 1. Overall harness V2 effectiveness | B-V1 vs B-V2 | **[R] Primary.** Clean (no PRISM, no R2); targets the largest failure class; arms differ only in the frozen harness switches |
| 2. PRISM graph discovery improvements (R7, R2) | P-V1′ vs P-V2 | Not powerable: the mechanisms are rare-trigger, and V1 PRISM at head already contains R7 (R7 is a graph change, not a switch). Diagnostic |
| 3. Gateway guidance effectiveness | P-V2 vs a PRISM-tools-without-gateway arm (PRISM_LSP) | A real question, but a separate study. **[F]** PRISM_LSP was never in the breadth study, so there is no reference. Deferred |
| 4. R1 recovery effectiveness | B-V2 vs B-V3 (R1-S) | Requires R1-S to exist and pass screening (section 5); then a pre-registered secondary contrast |
| 5. R3 contribution | — | Rare trigger; diagnostic only |
| 6. R5 edit reliability | — | Part of question 1's bundle. Isolating it would need another arm (V2 without `edit_feedback`/`line_edit`); not recommended now |

**[R] Primary hypothesis H1:** in BASELINE_LSP, the frozen improved harness raises `score.resolved` relative to V1 on
held-out tasks. The confirmatory claim concerns the **harness bundle**:
- in V2: `refusal_consistency`, `recovery_note`, `timeout_feedback`, `binding_check`, `edit_feedback`, `line_edit`,
  `no_git_history` (`harness_version.py`);
- plus R1-S, if adopted.

Attribution to individual mechanisms comes only from the diagnostic outcomes, never from the primary.

**[R] Key secondary H2:** P-V2 vs B-V2. It replicates the frozen question on new tasks under the improved harness, and
is gatekept and multiplicity-controlled (section 8).

**[Q1]** Do you accept the shared-harness effect as the primary question? The alternative keeps PRISM vs baseline as
the primary; its trade-offs are in section 15.

## 5. R1 treatment decision

### 5.1 What R1 is (verified, `docs/R1_R7_IMPLEMENTATION.md` section 3; `recovery.py`)

**[F] Refusal consistency:**
- the first refusal of an episode re-shows the answer once, and later refusals point to it;
- compaction pins that answer;
- the gateway's `stall` no longer fires on refusals.

**[F] Recovery note:**
- appended once per no-progress episode: 6 calls without progress, or 2 refusals in an episode;
- names action kinds only;
- blocks nothing;
- "recovered" means progress within 4 calls.

**[F] What R1 leaves unchanged:**
- identical-call detection and refusal (POC 2's loop breaker: the third identical call with an identical answer is
  refused);
- the 60-turn cap, the token budget and `stuck_done`.

### 5.2 The options

You previously ruled out turn limits and more advisory messages as remedies. The candidates below respect that, except
where flagged.

- **Option A:** R1 as is (V2).
- **Option B:** a stronger intervention, designed as a **new harness version V3 with its own switch**. Never a
  redefinition of R1; V2 stays reproducible. Three design candidates, of which **one** would be chosen for development:
  - **B1, duplicate-call re-sampling.** When the model proposes a call already refused k times (k = 2) in the current
    episode, the harness re-samples that turn up to r times (e.g. r = 3), at the run's own decoding settings and the
    next seed, before executing anything. If every re-sample repeats the call, the existing refusal applies.
    - The agent sees no new text; the harness neither chooses nor suggests an action. It declines to accept a
      known-futile sample.
  - **B2, temporary action masking.** After k consecutive refusals of call X, the tool that produced X is withheld
    from the next m turns' tool list (identical rule in every arm), then restored.
    - Changes the available actions, not the advice.
  - **B3, re-grounding checkpoint.** At a k-refusal episode, compaction replaces the episode's refusals with one
    neutral state block: files changed, last test result, the repeated call's answer once.
    - **Flag:** the closest to an advisory message.

### 5.3 Comparison

| | **A: R1 as is** | **B1: re-sampling** | **B2: action masking** | **B3: re-grounding** |
|---|---|---|---|---|
| **Hypothesis [H]** | explaining refusals and naming action kinds lets the agent leave loops | identical-call loops are a decoding attractor; a fresh sample usually differs and resumes progress | removing the looping tool forces a different investigation path | loops come from a cluttered or repetitive context; a clean state restores progress |
| **Treatment definition** | `refusal_consistency`, `recovery_note` (V2) | V2 + `resample_on_refused_repeat` (k, r) | V2 + `mask_after_refusals` (k, m) | V2 + `regrounding_checkpoint` (k) |
| **Agent-visible change** | refusal text, one note | none: the duplicate sample is discarded | tool list shrinks temporarily | context rewritten at one point |
| **Expected benefit** | small (**[S]** notes not followed in 2 of 2 long episodes) | direct on the observed failure (S5: the same `prism_read` 42 times) | direct, if the loop is tool-specific | uncertain |
| **Risks / confounders** | none new | changes the sampling distribution; more model calls; interacts with identical-transcript dedup; tied to the decoding setup | can mask a tool the agent needs (e.g. `read_file`); arms have different tool sets (**[F]** BASELINE_LSP 11 tools, PRISM_GW_C 16, 7 shared: `loop.native_tools`), so masking costs differ by arm; fairness argument needed | rewritten context differs by arm (PRISM outputs are longer); hidden information selection; closest to advice |
| **Token / execution cost** | none extra (re-shows only) | up to r extra model calls per refused repeat; bounded by budget | none extra; may shorten loops | one compaction per episode |
| **Success measure** | episode exit rate (progress within 4 calls); refusal-episode length; resolution | same, plus re-sample acceptance rate (the share of re-samples that differ) | same, plus "masked tool needed" (the same call after unmasking) | same |
| **Needs a new version / arm?** | no (V2) | **yes: V3 + its own arm** | **yes** | **yes** |
| **Fairness (neutral, agent-owned)** | yes | yes: no content, no choice made for the agent | yes if the rule is identical; tool-set asymmetry needs care | weakest: the harness selects what the agent sees |
| **User's earlier constraints** | n/a | consistent | consistent | **conflicts** (advisory) |

### 5.4 Recommendation

**[R] Order of work:**
1. **Do not study A first in a confirmatory study.** It is measured anyway as part of B-V2 in the primary contrast.
   A separate A-only study would very likely return a null at high cost (**[S]**: 0 of 2 long episodes exited).
2. **Design one candidate,** B1 recommended as the lead: it is the most neutral, targets the exact observed failure and
   adds no agent-visible text. Implement it as V3 behind a new switch. That needs your approval of the design and then
   the implementation, separately.
3. **Screen it in an exploratory development pilot (Phase 2)** on the 16 breadth tasks with ≥ 5-refusal streaks in
   V1 (development data), BASELINE_LSP only, V2 vs V3, with new seeds. It is never pooled or claimed.
4. **Pre-register the screening criteria before the pilot.** Example:
   - V3's long-episode exit rate ≥ V2's + 0.25;
   - no increase in turn-cap endings among runs without loops;
   - re-sample acceptance ≥ 50%;
   - no fairness violation.
5. **If it passes,** add **B-V3** as a fourth arm in the confirmatory study (H3: B-V3 vs B-V2). **If it fails,**
   report it and proceed with three arms.

**[Q2]** Approve designing R1-S? If so, which candidate: B1 (recommended), B2, B3, or none?

## 6. Proposed experimental arms

| Arm | Agent tools | Harness | Question it serves | Cost (64 tasks × 3 seeds) |
|---|---|---|---|---|
| **B-V1** | BASELINE_LSP | V1 (the breadth study's) | reference for H1 | 192 runs |
| **B-V2** | BASELINE_LSP | V2, frozen (R1 as is) | H1 (vs B-V1); reference for H2 | 192 runs |
| **P-V2** | PRISM_GW_C (graph with R7, gateway with R2) | V2, frozen | H2 (vs B-V2) | 192 runs |
| *B-V3 (conditional)* | BASELINE_LSP | V3 = V2 + R1-S | H3 (vs B-V2): R1-S's increment | +192 runs |

**[R] Arms considered and not recommended now:**
- **P-V1:** at head it already includes R7 (a graph change), so it would not reproduce the frozen PRISM arm, and its
  V1/V2 contrast would mix the shared harness with R2.
- **PRISM_LSP** (PRISM tools without the gateway): it would isolate gateway guidance (question 3), but has no
  reference data. A separate later study.
- **Per-mechanism ablations** (V2 minus one switch each): six more arms, unpowerable for rare-trigger mechanisms.

**[R] Fairness rules for every arm:**
- BASELINE arms contain **no PRISM intelligence**. **[F]** The smoke test found 0 PRISM terms in BASELINE_LSP prompts
  and outputs, and the V2 system prompt is verified PRISM-free.
- The shared-harness switches are **identical** within a harness version across tool arms.
- R2 stays a gateway-arm feature by construction.
- `no_git_history` applies only to BASELINE_LSP's `run_shell`, the only arm with a shell. It closes a channel PRISM
  never had.

## 7. Task-selection strategy

**[F] Not reusable as held-out evidence:**
- the breadth 32, including the smoke tasks bd-move-02, bd-move-05, bd-delete-07 and bd-signature-07: development
  data per the audit, with behaviour inspected in detail;
- the pilot and development set (POC 2, Phase 2, p3-hidden-03).

**[F] Available:**
- the miners `hidden_scout.py`/`hidden_tasks.py` (renames), `derive_scout.py`/`derive_tasks.py` (signature, move) and
  `mine_families.py` (delete);
- only **4 unused rename candidates** (p3-hidden-17 to -20; `TASKS.md`), so renames need new mining.

**[R] Selection plan:**
1. **A new held-out set of 64 tasks, 16 per family, same four families.**
   - The selection rule is the frozen one: grep precision lowest first, then most dependent files; at most 2 per
     repository per family.
   - At least 12 repositories, **disjoint from the development tasks' repository commits** where possible.
   - Python only, as before.
2. **Admission, the frozen checks 1–4,** plus two new model-free checks from the audit:
   - **(5)** the answer key changes no code unrelated to the target. **[F]** bd-signature-07's key rewrote 9
     unrelated calls.
   - **(6)** a **mechanism-exposure survey**, recorded and never used to select: per task, PRISM's resolved and
     possible references, limits and nested-class involvement. This is how R2 and R7 exposure is pre-registered.
3. **A calibration screen against ceiling tasks** (**[F]** 17 of 32 breadth tasks were solved 6/6 and carried no
   information):
   - one B-V1 calibration run per candidate, at a separate seed, **never analysed**;
   - exclude a task only if its calibration run resolves **and** its reference change touches ≤ 2 files (a
     pre-registered "trivial" rule).
   - Floor tasks are **kept**: an arm may solve them.
   - Selection on independent calibration data does not bias the paired contrasts, because every analysed run uses
     fresh seeds. It narrows the population ("tasks not trivially solved"), which the report must state.
   - **[Q3]** Accept the screen, or keep the breadth study's screen-free rule?
4. **Cohorts:**
   - **no separate R1 cohort** in the confirmatory study, so it stays general;
   - R1-S's screening uses the development tasks (section 5.4);
   - **no separate R2/R3/R7 cohort** (unpowerable); their exposure is pre-registered and reported descriptively.

**[R] Risks of reuse:**
- tuning to the development tasks, since R1–R7 were designed from them;
- known behaviour biasing interpretation;
- regression to the mean when tasks are chosen for past failure;
- the task-definition defects already found.

## 8. Sample-size and statistical design

**Generalization unit:** the task, with seeds nested within task and arm. The estimand for each contrast is the mean
over tasks of d_t, the difference in resolution rate between the two arms, computed over the task's seeds after
identical-transcript dedup, as frozen.

**[F] Power, from the frozen model** (`power_sim.study` imported unchanged; 500 simulated studies per cell; dup 0.056;
sd_effect 1.0; scratch, not committed):

| Scenario (baseline log-odds mean, sd_task) | δ (log-odds) | Mean RD | 32×3 | 48×3 | **64×3** | 96×2 | 32×6 | 48×4 |
|---|---|---|---|---|---|---|---|---|
| frozen assumptions (0.0, 1.5) | 0.6 | 0.095 | 0.32 | 0.42 | **0.54** | 0.54 | 0.45 | 0.53 |
| frozen assumptions (0.0, 1.5) | 1.2 | 0.186 | 0.81 | 0.93 | **0.97** | 0.99 | 0.95 | 0.95 |
| extreme spread, observed-like (0.8, 2.5) | 0.6 | 0.065 | 0.27 | 0.31 | **0.36** | 0.38 | 0.38 | 0.39 |
| extreme spread, observed-like (0.8, 2.5) | 1.2 | 0.130 | 0.67 | 0.81 | **0.92** | 0.91 | 0.83 | 0.90 |
| discriminating selection (−0.3, 1.0) | 0.6 | 0.116 | 0.36 | 0.51 | **0.63** | 0.68 | 0.59 | 0.59 |
| discriminating selection (−0.3, 1.0) | 1.2 | 0.221 | 0.84 | 0.96 | **1.00** | 0.99 | 0.97 | 0.98 |

**[R] Reading the table:**
1. **At equal runs (192 per arm), more tasks beat more seeds:** 96×2 ≈ 64×3 > 48×4 > 32×6. Seeds only reduce
   within-task noise; tasks also average the between-task heterogeneity that dominated the breadth result.
2. **An effect near +0.10–0.12 is not powerable at any affordable size:** about 92 tasks for 80% at the observed sd
   0.394, by the normal approximation. The study should be honest that it is sized for about +0.15–0.20.
3. **64 tasks × 3 seeds** gives ≥ 0.92 power at δ = 1.2 (mean RD 0.13–0.22) in every scenario. 48 × 3 is the floor
   (0.81–0.96).
4. **Why 3 seeds rather than 2:** keeps comparability with the frozen dedup and counting rule, and d_t is less coarse.

**[R] Sample size:**
- 64 × 3 per arm: **576 runs** for three arms, **768** with B-V3.
- **[F]** Cost reference: the pilot measured 6.1 min per run; smoke runs took 3–24 min of wall time, at 74k–605k
  tokens per run.
- Estimate: **about 60–80 GPU-hours** for 576 runs, about 25 Kaggle sessions of about 24 runs (the breadth shard
  size), local model only, no API cost.
- Size rule: if Phase 2 or the calibration screen shows less spread, then (like the breadth pilot rule) **reduce to
  48 × 3, never below**; never increase seeds instead of tasks.
- **[Q4]** Budget: 576 (or 768) runs?

**[R] Decision rule per confirmatory contrast:**
- the frozen three-way rule with the same practical margin of +0.10:
  - **GO:** mean d ≥ +0.10 and the CI's lower bound > 0;
  - **NO-GO:** the CI's upper bound < +0.10;
  - else **INCONCLUSIVE**;
- **percentile bootstrap over tasks**, 10,000 resamples.

**[R] Multiple comparisons:**
- **H1 alone is primary**, with a **95%** CI.
- **H2** (and **H3**, if B-V3 exists) are confirmatory secondaries under **Holm** at familywise α = 0.05 across
  H2/H3. They are reported with 97.5% CIs (Bonferroni), and their verdicts do not depend on H1's.
- Everything else is descriptive.

**[R] Families:**
- per-family means with CIs, descriptive, never in a decision;
- **one pre-registered family hypothesis:** H2 is larger for hidden-dependency renames than for the other families
  (**[F]** frozen renames +0.500), reported with its CI as a secondary.

**[R] Supporting model:** the frozen mixed model failed at the boundary. Pre-register instead:
- a **GEE logistic model** (task clusters, exchangeable correlation, robust standard errors);
- or a **Bayesian hierarchical logistic model** with weakly informative priors (Normal(0, 1.5) on task log-odds).

Both are estimable with all-or-none tasks. They support, never decide. **[Q5]** Which one?

**[R] Identical transcripts:** count once within task and arm, as frozen. Report n before and after, and the duplicate
rate per arm. If R1-S is adopted, re-sampling makes dedup arm-dependent, so report a sensitivity analysis without
dedup.

**[R] Infrastructure failures and missing runs:**
- **The frozen counting rule:** every planned run counts once at its last permitted attempt; `error` or missing counts
  as not resolved, with a sensitivity analysis excluding them.
- **Plus the smoke test's approved rule,** formalised: a run whose only output is an error record from a stage before
  the model loop is re-run once, its failed attempt kept (`attempts.prepare`); a run that reached the loop is never
  re-run.
- Pre-register a stop rule if > 5% of runs in any arm fail before the loop.

## 9. Primary, secondary and diagnostic outcomes

**Primary (one; never a composite):**
- **`score.resolved`**, from the unchanged scorer, under the frozen counting rule.

**Secondary (pre-registered; H2 and H3 confirmatory, the rest estimated with CIs, not decided):**

| Outcome | Definition | Why |
|---|---|---|
| `resolved_and_completed` | resolved and an accepted `done` | frozen secondary; separates finishing from resolving |
| Long-episode exit rate | among refusal episodes reaching 2 refusals: the share with progress within 4 calls (`recovery.py` definition) | the R1 / R1-S mechanism outcome |
| Turns to resolution | turns until the accepted `done`, in resolved runs (with turn-cap runs censored at 60 in a survival summary) | efficiency without conditioning bias |
| Repeated calls | refused calls per run; refusal-episode length distribution | the loop burden |
| Edit recovery | after a refused edit: an applied edit to the same file within 3 calls | the R5 mechanism |

**Diagnostic (descriptive; mechanism level; never attributed causally):**
- **Recovery note:** emitted, then consumed (progress within 4 calls).
- **Gateway L1–L4** per intervention type (`guidance_metrics.py`). The frozen R6 definitions are the standard.
- **R2:** possible references shown; edits to possible-reference lines; `done` with open possible references.
- **R3:** challenges; finding kind; fixed before the next `done`, or `done` repeated.
- **R4:** timeout occurred per run; running test named; next action.
- **R5:** edit failure categories (`[stale]`, `[mismatch]`, `[not contiguous]`, `[differs]`); `edit_lines` share.
- **R7:** exposure (from the admission survey) and whether exposed places were edited.
- **Test feedback consumption:** a failing test shown, then fixed by the run's end.
- **Repository quality and test breakage:** the frozen separate quality evaluator, descriptive per arm, never feeding
  a decision (as `QUALITY.md`).

**[R] No composite score.** None has methodological justification here. Composites hide which component moved and make
the margin uninterpretable.

## 10. Logging and observability requirements

**Instrumentation (V2.1 logging) is not a treatment.**
- It must leave every agent-visible byte unchanged.
- **Acceptance:** on the development tasks, a scripted replay under V2 and V2.1 gives identical turn-by-turn
  `prompt_sha` and tool outputs.
- It applies to every arm, V1 included (instrumenting V1 requires the same proof).
- **[F] Gaps it closes, from the smoke test:**
  - outputs are cut to 300 characters;
  - no prompts after turn 1;
  - R3 and R2 evidence parsed from text;
  - `[mismatch]` missed by the extractor;
  - "stall on refusal" measured co-occurrence, not cause.

| Event | Required fields | Emitted | Size / sensitivity | Supports |
|---|---|---|---|---|
| `prompt` | turn, prompt_sha, per-message sha, roles, stubbed indices, pinned indices, token counts | every model call | hashes only; small | proof of identical prompts; A5-style checks without text parsing |
| `prompt_text` (sidecar) | turn, full messages | every call, to a compressed sidecar file | large (estimate: ≤ 60 prompts of ≤ 20k tokens ≈ 2–6 MB per run before compression); repository code only, no secrets. **[Q6]** all runs or a sample? | full audit; replaces 300-character heads |
| `model_call` | turn, model, seed, decoding settings, latency, prompt/answer tokens, raw-parse status; for R1-S: resample index, accepted | every model call | small | cost; parse reliability; R1-S acceptance rate |
| `tool_call` | turn, tool, args, args_sha, call_key, parse path (raw/native) | every call | small | repeats; loops |
| `tool_result` | turn, output_sha, length, full output (sidecar), cut flag | every call | as `prompt_text` | consumption analyses |
| `refusal` | turn, call_key, episode_id, index in episode, repeat_of_turns, reshow, pointed_turn, **pointed_turn_in_prompt** | every refusal | small | R1 correctness without parsing |
| `recovery_episode` | episode_id, trigger, start, note_turn, end, length, recovered, calls after note | on open and close | small | exit-rate outcome |
| `gateway_intervention` | id, turn, type, **cause** (enum: refusal / no-edit cadence / worklist / search / block …), places pending, possible_open (list), limits (list), text_sha | every intervention | small | **causal** stall attribution (replaces co-occurrence); R2 structured |
| `edit_attempt` | turn, tool, path, range, applied, **category** (enum), file sha before/after | every edit call | small | R5 outcome; "file unchanged" verifiable |
| `test_run` | turn, files, rc, passed/failed/skipped, failing ids, timed_out, running_test, stack frame count | every test run | small | R4 per run; test feedback consumption |
| `done_attempt` | turn, decision, gate problems (structured), gateway block, **binding findings** (kind, name, before, now) | every `done` | small | R3 without parsing |
| `compaction` | turn, superseded, stale, pinned ids, stubbed ids | each compaction | small | A5 pinning proof |
| `run_environment` | versions, harness config record, switches, tokenizer and model digests | per run | small | integrity |

**[R]** The extractor reads only these events, never message text. Category and cause enums are defined in code, with
a unit test that every emitted value is in the enum. **[Q7]** Approve V2.1 instrumentation as a precondition?

## 11. Experimental fairness and validity threats

| Threat | Where | Mitigation **[R]** |
|---|---|---|
| Information leakage into BASELINE | P-V2 vs B-V2 | PRISM-free prompts verified by `prompt_sha`; isolation scan on full logs (V2.1) |
| Treatment contamination | harness switches leaking across arms | one config record per run; runner checks switches against the arm's pre-registered set and stops on mismatch |
| Baseline asymmetry | BASELINE's IDE tools under-used (**[F]** `find_references` in 23 of 96 runs) | unchanged tools (the study measures them as offered); report tool use per arm; do not "coach" the baseline |
| Harness × tool interaction | R5 or R1-S may help BASELINE more than PRISM, shrinking H2 | H2 is measured on the same improved harness, so the interaction becomes part of the answer; report the B-V1 vs P-V2 contrast descriptively |
| Gateway-specific advantages | `block_syntax` (PRISM only) is generic edit safety (**[F]** audit) | report its interventions separately; question 3 (a gateway study) is deferred, so the H2 claim is about the PRISM bundle |
| Done-gate scoring alignment | both arms get a completeness count ordinary agents lack (**[F]** audit) | unchanged and symmetric; stated as an external-validity limit |
| Agent-model variability | single model (devstral-small-2, temperature 0.2) | pinned digests; seeds; dedup; results conditional on this model; a second-model replication is a later study |
| Task-selection bias | calibration screen; family mix | pre-registered rule; screen on independent seeds; the population stated |
| Development leakage | R1–R7 designed from the breadth tasks | new held-out tasks; breadth tasks only for Phase 2 |
| Mechanism interactions | R1 refusals vs gateway `stall`; R3 after the gate; R5 categories vs R1 repeats (a refused edit repeated) | V2.1 cause fields; report co-occurrence and cause separately |
| Shared-harness changes over time | V3 added later | versions immutable once frozen; each arm records its version; no change after pre-registration |
| R1-S fairness | B1 re-sampling changes decoding; B2 tool sets differ by arm | B1: same rule and settings in every arm that uses V3; B2 would need an asymmetry analysis (one reason it is not the lead) |

**[F] Layer separation, preserved:**
- **neutral harness orchestration and validation** (R1, R3, R4, R5, done gate): identical across arms, never
  PRISM-informed;
- **PRISM graph and gateway intelligence** (R2, R7): in PRISM arms only;
- **agent-owned investigation and source repairs:** no mechanism edits source code. `exact_fix` stays a suggestion;
  R1-S candidates choose nothing for the agent.

## 12. Risks and limitations

- **The power ceiling:** effects below about +0.15 will likely end INCONCLUSIVE again. This is stated in advance, not
  discovered after.
- **The harness bundle:** H1's claim cannot be attributed to a single switch.
- **Rare-trigger mechanisms** (R2, R3, R4, R7) remain unpowered for resolution, by design.
- **R1-S may fail screening.** Then loops stay the main unaddressed failure mode, and that is reported.
- **Mining capacity:** 64 new admitted tasks, renames needing new mining, at least 12 repositories. Admission may fall
  short, at the 48-task floor at worst.
- **Compute:** about 60–80 GPU-hours, plus Phase 2 (≈ 8 h) and calibration (≈ 64 × 6 min ≈ 7 h).
- **Logging volume** with full sidecars ([Q6]).
- **External validity:** one model, Python only, scoring-aligned done gate, curated task families.
- **Calibration screen:** changes the population definition.

## 13. Proposed execution phases

```mermaid
flowchart TD
    G0([Gate 0: approve this design]) --> P1
    subgraph P1[Phase 1 - Instrumentation V2.1, no behaviour change]
      I1[Structured events, section 10] --> I2[Byte-identity proof: prompt_sha and outputs equal under V2 and V2.1 on dev replays]
    end
    P1 --> G1([Gate 1: approve V2.1 and R1-S design])
    G1 --> P2
    subgraph P2[Phase 2 - R1-S development pilot, exploratory, dev tasks only]
      D1[Implement V3 = V2 + one R1-S candidate behind its own switch] --> D2[16 loop-prone breadth tasks x new seeds, BASELINE_LSP: V2 vs V3]
      D2 --> D3{Pre-registered screening criteria met?}
    end
    D3 -- yes --> A4[Confirmatory arms: B-V1, B-V2, P-V2, B-V3]
    D3 -- no --> A3[Confirmatory arms: B-V1, B-V2, P-V2]
    A4 --> G2
    A3 --> G2
    G2([Gate 2: approve arms]) --> P3
    subgraph P3[Phase 3 - Tasks, model-free except the calibration screen]
      T1[Mine 4 families x 16 candidates+] --> T2[Admission checks 1-6, exposure survey]
      T2 --> T3[Calibration screen: 1 B-V1 run per candidate, never analysed]
    end
    P3 --> G3([Gate 3: freeze tasks, arms, code, pre-registration])
    G3 --> P4
    subgraph P4[Phase 4 - Confirmatory study]
      R1[64 tasks x 3 seeds x 3 or 4 arms, sharded, pinned environment] --> R2[Health checks per shard]
    end
    P4 --> G4([Gate 4: run frozen analysis once])
    G4 --> P5
    subgraph P5[Phase 5 - Analysis and report]
      A1[H1 primary: B-V2 minus B-V1] --> A2[H2 and H3 under Holm]
      A2 --> A5[Diagnostics: triggered, correct, consumed, per mechanism]
      A5 --> A6[Separate quality evaluation, descriptive]
    end
```

| Phase | Output | Runs |
|---|---|---|
| 1 Instrumentation | V2.1 events; identity proof; extractor on events | 0 model runs (scripted replays only) |
| 2 R1-S pilot | screening report (exploratory) | ≈ 16 tasks × 2 seeds × 2 arms = 64 |
| 3 Tasks | 64 admitted tasks; exposure survey; calibration exclusions | ≈ 64–90 calibration runs (B-V1, never analysed) |
| 4 Confirmatory | 576 or 768 runs | as section 8 |
| 5 Analysis | frozen analysis once; report; quality | 0 |

## 14. Explicit approval gates

Nothing in a phase starts without your explicit approval of its gate.

| Gate | You approve | Blocks |
|---|---|---|
| **G0** | this design's direction: the primary question, the R1 approach, the arm logic | everything |
| **G1** | (a) the V2.1 instrumentation spec and its identity proof; (b) the R1-S candidate and its exact treatment definition; (c) the Phase 2 screening criteria, written before the pilot | any code change; Phase 2 |
| **G1′** | the implementation of V2.1 and V3 (separate commits, tests, a new harness version; V1 and V2 unchanged and reproducible) | Phase 2 runs |
| **G2** | the Phase 2 result and the final arm set (3 or 4) | mining scale; the budget |
| **G3** | the task freeze (sha256), answer keys, calibration exclusions, code pin, pre-registration text (analysis script committed before results, as `main_analysis.py` was) | confirmatory runs |
| **G4** | completion and health; running the frozen analysis once | the verdict |

## 15. Final recommendation

**[R] Run one confirmatory study whose primary question is the shared-harness effect in BASELINE_LSP (H1: B-V2 vs
B-V1)**, with PRISM vs baseline on the improved harness (H2: P-V2 vs B-V2) as a multiplicity-controlled secondary.
Specifically:
- 64 new held-out tasks × 3 seeds, a calibration screen against trivial tasks;
- the frozen outcome and decision rule;
- V2.1 structured logging as a precondition.

**[R]** Treat R1 as the decision point:
- keep R1 as is inside V2 and measure it there;
- design **one** stronger, separately versioned candidate (B1, duplicate-call re-sampling, recommended);
- screen it on development tasks against pre-registered criteria;
- add it as a fourth arm only if it passes.

**Alternative, if you prefer PRISM vs baseline as the primary:** run P-V2 vs B-V2 as the primary on the same tasks and
drop B-V1, saving 192 runs.
- *Cost of that choice:* the shared-harness effect, the largest addressable failure class according to the audit,
  would remain unmeasured.
- *Benefit:* the program's PRISM GO/NO-GO question is answered directly.

### Decisions requiring your approval

1. **[Q1]** The primary question: the shared-harness effect in BASELINE_LSP (recommended), or PRISM vs baseline.
2. **[Q2]** Design an R1-S candidate? Which: B1 re-sampling (recommended), B2 masking, B3 re-grounding, or none.
3. **[Q3]** The calibration screen against trivial tasks (recommended), or the frozen screen-free rule.
4. **[Q4]** The budget: 576 runs (3 arms) or 768 (with B-V3), 64 × 3, with a 48 × 3 floor.
5. **[Q5]** The supporting model: GEE (recommended for simplicity) or Bayesian hierarchical.
6. **[Q6]** Full-text sidecar logging for all runs, or a pre-registered sample.
7. **[Q7]** V2.1 instrumentation as a precondition, with the byte-identity proof.
8. **Gates G0–G4** as defined in section 14. No implementation, mining, calibration or run begins before the
   corresponding approval.

### Unresolved questions (not blocking G0)

- **Rename shortfall:** whether the rename miners can supply 16 new admissible tasks across enough repositories.
  Phase 3 will tell. The fallback is a 48-task floor with families of 12.
- **R1-S under raw tools:** whether B1's re-sampling interacts with the raw-tool parsing path
  (`mistral_raw.OllamaRawChat`). To be checked in G1′ tests.
- **The ceiling under V2:** whether V2 raises baseline resolution enough to re-create ceiling effects. Phase 2 (dev)
  and calibration give early signals; the 48 × 3 floor is the guard.
