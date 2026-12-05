# PRISM: next controlled-study design proposal (revision 2, 2026-12-03)

**Status:** design document. **No gate has been passed.**
- G0 decisions are recorded as directed by the user (section 1).
- Their formal approval, and every later gate, still require explicit user approval (section 12).
- Nothing in this document has been implemented or run.
- The breadth study's verdict stays **INCONCLUSIVE** (mean d +0.115, 95% CI [−0.010, +0.250]) and is not reinterpreted.

**History:**
- revision 1: `5e25c1e3`;
- G0 decision-readiness review: in conversation, 2026-12-03;
- this revision: the G0 direction plus the review's findings.

**Basis:** implementation `6518539d` (R1–R7; harness V2 opt-in), smoke report `6b401c17`
(`docs/harness_v2_smoke/HARNESS_V2_SMOKE_TEST_REPORT.md`), the frozen breadth protocol and analysis, the retrospective
audit.

**Labels used throughout:**

| Label | Meaning |
|---|---|
| **[G0]** | decision specified by the user's G0 direction |
| **[F]** | technical fact verified by repository inspection, frozen artifacts or recorded runs (source named) |
| **[A]** | statistical assumption |
| **[P]** | proposed protocol detail (not yet approved) |
| **[Q]** | decision still requiring user approval |
| **[NB-Gx]** | work that must not begin before gate Gx is passed |

---

## 1. Executive summary

**[G0] The questions:**
- **Primary (H2):** does PRISM_GW_C improve completion of multi-place repository changes over BASELINE_LSP when both
  use harness V2?
- **Secondary (H1):** what is the effect of moving BASELINE_LSP from harness V1 to V2? It is never combined with H2.

**[G0] Arms and size:**
- three arms: B-V1, B-V2, P-V2;
- 64 held-out tasks (16 per family) × 3 seeds = **576 runs**;
- **768** only if a separately versioned R1 re-sampling treatment (V3) passes its pilot and its fourth arm is formally
  approved. That arm is **not guaranteed**.

**[G0] Sizing stance:** the study targets effects of about **+0.15 to +0.20**. Smaller effects may remain INCONCLUSIVE.

**Corrected power** (section 6): the earlier "about 92%" was the probability that the CI's lower bound exceeds 0, not
the probability of GO. A preliminary repository-clustered simulation of the actual three-way rule gives, for H2 at 64
tasks:
- at +0.115: GO 0.47–0.61;
- at +0.15: GO 0.68–0.86;
- at +0.20: GO 0.87–0.98.

**[P] G2 then decides:** a formal re-estimation that fixes the task count within 48–96, tasks only.

**What changed from revision 1:**
- H2 is now the primary (revision 1 had H1);
- the power figures are corrected;
- the V3 mechanism is specified exactly;
- the pilot is a frozen screening protocol;
- the supporting model is replaced: GEE, a sign-flip permutation test, a repository-clustered bootstrap;
- full-text logging is required, with a non-interference proof;
- the gates are redefined (G0 design, G1 protocol, G2 power, G3 readiness, G4 execution).

## 2. Current research position

| | |
|---|---|
| **[F] Frozen breadth study** | BASELINE_LSP vs PRISM_GW_C, harness V1, code `394b44f3`; 32 tasks (4 families × 8), 3 seeds, 192 runs, 0 errors. Mean d +0.115, CI [−0.010, +0.250]: INCONCLUSIVE (`reports/r4/breadth_main_analysis/REPORT.md`) |
| **[F] Ties** | 21 of 32 tasks had d_t = 0: 17 solved 6/6, 4 solved 0/6. Families (descriptive): renames +0.500; signature −0.042; move +0.083; delete −0.083 |
| **[F] Mixed model** | the supporting mixed-effects logistic model was not estimable (boundary fit) |
| **[F] Breadth tasks** | development data, not held-out evidence (`reports/r4/retrospective_audit/RETROSPECTIVE_REPORT.md`) |
| **[F] Loops** | V1 runs with a streak of ≥ 5 consecutive refusals resolved 11 of 45, against 128 of 147 for the rest (an association, computed from `reports/r4/breadth_shard*/*.jsonl`). In BASELINE_LSP: 27 of 96 runs, resolved 8 of 27 vs 56 of 69 |
| **[F] Smoke test** (V2, 7 runs, one per condition) | every mechanism worked end to end; R1's refusals, re-show and note did not break two long loops (42 and 35 consecutive refusals); R3 fired once, correctly, and was acted on; 98 `edit_lines` calls, 0 parse errors |

## 3. Research questions and hypothesis hierarchy

| Level | Id | Question | Contrast | Status |
|---|---|---|---|---|
| **Primary (confirmatory)** | **H2** | Does PRISM_GW_C improve coding-agent completion of multi-place repository changes compared with BASELINE_LSP when both use harness V2? | **P-V2 − B-V2** | **[G0]** |
| Secondary | **H1** | What is the effect of moving from harness V1 to V2 within BASELINE_LSP? | **B-V2 − B-V1** | **[G0]**; never combined with H2 |
| Secondary (conditional) | H3 | Does the V3 re-sampling treatment change resolution relative to V2, in BASELINE_LSP? | B-V3 − B-V2 | only if the fourth arm is approved at G2 **[Q]** |
| Pre-registered family secondary | H2-ren | Is H2 larger for hidden-dependency renames than for the other families? | per-family H2 | **[P]**; motivated by the frozen +0.500 for renames, which is not assumed to reproduce |
| Descriptive | — | B-V1 vs P-V2; per-family means; mechanism diagnostics | — | never decisional |

**[G0] The breadth estimate +0.115 is historical context only.** It is not assumed to reproduce: different harness,
new tasks, R2/R7 in the PRISM arm. It is not used as the design effect.

**[F] Why H1 cannot be read off H2's arms:**
- R1, R3, R4 and R5 are shared-harness switches that act identically in B-V2 and P-V2 (`harness_version.py`).
- In PRISM arms, harness version 2 also switches on R2 (`runner.py:349`: `gateway.uncertainty = True` only for
  version ≥ 2).
- H1 is therefore estimated within BASELINE_LSP only.

## 4. Experimental arms and contrasts

| Arm | Agent tools | Harness | Purpose | Status |
|---|---|---|---|---|
| **B-V1** | BASELINE_LSP | V1 ("V1 at head" unless parity is proven, section 11) | historical harness baseline | **[G0]** |
| **B-V2** | BASELINE_LSP | V2 (R1 as is) | shared-harness improvement; H2's control | **[G0]** |
| **P-V2** | PRISM_GW_C | V2 | PRISM treatment | **[G0]** |
| *B-V3* | BASELINE_LSP | V3 = V2 + R1 re-sampling | H3 | **conditional [Q]**: pilot pass plus G2 approval |

**[G0] The PRISM treatment is a bundle.** P-V2 vs B-V2 differ by:
- the PRISM tools (graph with R7);
- the gateway with R2 uncertainty, `exact_fix` and `--gateway-families`;
- `block_syntax` (generic edit safety, PRISM-only; audit);
- the PRISM tool documentation in the system prompt.

**This study does not isolate graph intelligence from gateway guidance**, or from the other PRISM-specific
interventions.

**[F] Arms not included:**
- **P-V1:** at head it would contain R7 (a graph change, not a switch), and its V1/V2 contrast would mix R2 in.
- **PRISM_LSP** (gateway isolation): no breadth reference; a separate future study.
- **Per-switch ablations:** unpowerable for the rare-trigger mechanisms.

## 5. Initial run allocation and conditional V3 expansion

| | Tasks | Seeds | Arms | Runs |
|---|---|---|---|---|
| **[G0] Initial** | 64 (target 16 per family) | 3 | 3 | **576** |
| **Conditional** (V3 approved at G2) | 64 | 3 | 4 | **768** |
| G2 range (section 6) | 48–96 (tasks only) | 3 (fixed) | 3 or 4 | 432–1,152 |

**[F] Cost reference:**
- the breadth pilot averaged 6.1 min per run;
- the smoke runs took 3–24 min of wall time and 74k–605k tokens.

**[P] Estimates:**
- 576 runs ≈ 60–80 GPU-hours, about 24 Kaggle sessions of 24 runs;
- 768 runs ≈ 80–105 GPU-hours;
- local model only, no API cost.

**Also before the main study:**
- the pilot: 64 runs, ≈ 8 h;
- calibration: about 64–90 runs, ≈ 7–9 h.

## 6. Corrected power interpretation and G2 re-estimation

### 6.1 Correction

**[F]** Revision 1 stated that 64 × 3 gives "≥ 0.92 power". That figure (from `power_sim.study`) is the probability that
the 95% CI's lower bound exceeds 0. The frozen rule also requires **mean d ≥ +0.10 for GO**. The G0 review's
normal-approximation GO probabilities (64 tasks, sd(d_t) 0.394 taken from the breadth study):

| True effect | Approximate GO probability |
|---|---|
| +0.13 | 0.73 |
| +0.19 | 0.97 |
| +0.22 | > 0.99 |

These are optimistic: no repository clustering, no seed correlation. They are not H2-specific.

### 6.2 Preliminary repository-clustered simulation for H2 (G0 evidence; G2 repeats it formally)

**[A] Model** (scratch script `h2_power_clustered.py`, not committed; 1,000 simulated studies per cell; 1,000 bootstrap
resamples):
- **Repositories:** 4 tasks per repository (16 repositories at 64 tasks), the frozen cap of 2 per family per
  repository.
- **Task baseline log-odds:** μ₀ + repository effect + task effect, with the repository taking 30% of the between-task
  variance (ICC_repo 0.3).
- **Treatment effect (log-odds):** δ plus repository and task deviations; sd_effect 1.0, the same 30% repository share.
- **Seeds:** 3 per arm, correlated; each seed after the first copies the first seed's outcome with probability 0.3.
- **Duplicates:** identical-transcript rate 0.056 (breadth pilot), counted once.
- **Baseline scenarios:**
  - (a) "observed-like": μ₀ 0.8, sd_task 2.5, many ceiling and floor tasks;
  - (b) "after the calibration screen": μ₀ −0.3, sd_task 1.0.
- **Rule:** the frozen one. GO if mean ≥ +0.10 and the 95% lower bound > 0; NO-GO if the upper bound < +0.10; else
  INCONCLUSIVE. Computed with the **task bootstrap** (the primary estimator) and, as a check, the
  **repository-clustered bootstrap**.

**Results for H2, probabilities GO / NO-GO / INCONCLUSIVE (task bootstrap; the repository bootstrap is within ≤ 0.05 in
every cell):**

| True mean RD | Scenario | 48 tasks | **64 tasks** | 80 tasks | 96 tasks |
|---|---|---|---|---|---|
| 0.000 | (a) | 0.03 / 0.55 / 0.43 | **0.01 / 0.64 / 0.35** | 0.01 / 0.71 / 0.29 | 0.00 / 0.77 / 0.23 |
| 0.000 | (b) | 0.03 / 0.36 / 0.61 | **0.04 / 0.45 / 0.50** | 0.02 / 0.49 / 0.49 | 0.02 / 0.57 / 0.41 |
| 0.050 | (a) | 0.16 / 0.19 / 0.66 | **0.15 / 0.25 / 0.60** | 0.14 / 0.24 / 0.62 | 0.10 / 0.29 / 0.61 |
| 0.050 | (b) | 0.13 / 0.12 / 0.75 | **0.16 / 0.16 / 0.68** | 0.16 / 0.17 / 0.67 | 0.17 / 0.19 / 0.64 |
| 0.100 | (a) | 0.46 / 0.03 / 0.51 | **0.47 / 0.04 / 0.48** | 0.50 / 0.03 / 0.48 | 0.51 / 0.04 / 0.45 |
| 0.100 | (b) | 0.33 / 0.03 / 0.64 | **0.40 / 0.03 / 0.57** | 0.44 / 0.03 / 0.53 | 0.48 / 0.04 / 0.48 |
| 0.115 | (a) | 0.56 / 0.02 / 0.42 | **0.61 / 0.02 / 0.37** | 0.62 / 0.02 / 0.35 | 0.63 / 0.01 / 0.36 |
| 0.115 | (b) | 0.42 / 0.02 / 0.56 | **0.50 / 0.03 / 0.47** | 0.59 / 0.03 / 0.39 | 0.59 / 0.01 / 0.39 |
| 0.150 | (a) | 0.80 / 0.00 / 0.20 | **0.86 / 0.00 / 0.14** | 0.88 / 0.00 / 0.11 | 0.89 / 0.00 / 0.11 |
| 0.150 | (b) | 0.58 / 0.01 / 0.41 | **0.70 / 0.00 / 0.30** | 0.80 / 0.00 / 0.20 | 0.82 / 0.01 / 0.17 |
| 0.200 | (a) | 0.95 / 0.00 / 0.05 | **0.98 / 0.00 / 0.02** | 0.99 / 0.00 / 0.01 | 0.99 / 0.00 / 0.01 |
| 0.200 | (b) | 0.80 / 0.00 / 0.20 | **0.90 / 0.00 / 0.10** | 0.96 / 0.00 / 0.04 | 0.97 / 0.00 / 0.03 |

**Reading:**
1. **False GO is controlled:** ≤ 0.04 at a true effect of 0.
2. **The study cannot reliably decide small effects.** At 0 it reaches NO-GO only 0.45–0.67 of the time. At +0.05,
   INCONCLUSIVE is the most likely result.
3. **At the historical +0.115,** GO is 0.47–0.61 at 64 tasks, roughly a coin flip. This is why **[G0]** states the
   +0.15–0.20 target.
4. **At +0.15–0.20,** GO is 0.68–0.98 at 64 tasks and 0.82–0.99 at 96. Scenario (b), mid-range tasks with more seed
   noise, needs more tasks.
5. **Repository clustering** at this level barely changes the results (≤ 0.05). Seed correlation is the larger
   optimism in the earlier figures.

**[A] Limits:**
- every input is an assumption: ICC_repo, seed correlation 0.3, sd_effect, the scenarios;
- the H2 effect size is unknown;
- the figures do not establish H1's power, which has no empirical effect-size basis. G0 review bound, under a causal
  assumption: fully fixing BASELINE loops would add at most about +0.14.

### 6.3 G2 sample-size re-estimation (formal gate) [P]

| Element | Rule |
|---|---|
| **Inputs** | repository-clustered simulation of the exact decision rule for **H2** (primary), with H1 and H3 shown separately; sd_task, ICC_repo and seed correlation estimated from the breadth data, the pilot (development tasks) and the calibration screen; the admitted tasks-per-repository structure |
| **Decision** | the smallest task count in **48–96** giving GO ≥ 0.80 at +0.20 **and** GO ≥ 0.65 at +0.15 under the pessimistic scenario; capped by the approved budget. If 96 tasks cannot meet it, report the shortfall and ask for a decision |
| **Fixed** | seeds = 3; arms as approved; **tasks only** are adjusted. Seeds never change after any interim treatment outcome (none exists before G4) |
| **Frozen at G2** | the final task count, with its consequences for power, cost and interpretation |
| **No interim looks** | the main study's outcomes are not inspected before G4's completion |

## 7. R1 V3 mechanism and pilot protocol

### 7.1 Verified facts

**[F] Refusals** (correction: revision 1's implication and the G0 review both said this was decided before
execution; it is not):
- the loop breaker **executes** the call first (`loop.py:751`);
- it then compares the output with earlier identical calls (`self.repeats.same(turn, tool, args, res["output"])`,
  `loop.py:753`);
- it refuses on the third identical call with an identical answer (`loop.py:754–767`).

"Would be refused" therefore cannot be known before execution without a predictor.

**[F] Seeds:**
- every model call in a run uses the **same seed** (`loop.py:701`; `OllamaChat`/`mistral_raw` options), at temperature
  0.2;
- re-asking with an identical prompt and seed would very likely reproduce the same reply, so re-sampling must vary the
  seed.

### 7.2 Mechanism: harness V3 = V2 + `resample_on_refused_repeat` [G0 separation; parameters P, fixed]

**Harness V2 is not changed.** V3 is a new version with its own switch, and V1/V2 stay reproducible.

| Element | Specification |
|---|---|
| **Trigger** (pre-execution predictor) | the parsed proposal has the same call key (`Repeats._key`: tool plus arguments) as a call already refused **k = 2** times in the current refusal episode, **and** no edit has been applied since that call's last refusal (working-tree hash unchanged). Under these conditions it would be refused, since its tools' outputs depend only on the tree. The proposal is **not executed**. **Never** for `done`. **[P]** `run_tests` is included only if its output is deterministic after masking (timings); else excluded **[Q]** |
| **Re-sample** | the same message list and tool schema (raw-tools path: the same rendered prompt); the same model, temperature and options |
| **Seed** | attempt *a* (1..r) at turn *t*: `seed = SHA-256(run_seed ‖ t ‖ a)` truncated to 31 bits; deterministic and pre-registered |
| **Acceptance** | the first attempt that parses **and** does not meet the trigger (a different call key, or the tree has changed) is accepted and executed normally. Ordinary refusal logic still applies after its execution |
| **Discard** | unparseable attempts, or attempts that meet the trigger again; **never executed**; each counts as an attempt |
| **Termination** | after **r = 3** discarded attempts, the original proposal is executed and takes the existing refusal path, exactly as in V2 |
| **Per-run cap** | at most **30** re-sampling attempts per run; after the cap, behaviour equals V2 |
| **Context** | discarded samples are **never** added to the agent-visible history; the turn number does **not** advance |
| **Budget** | every attempt's prompt and answer tokens count toward the existing 1,000,000-token budget; the turn cap (60), `stuck_done` and test timeouts are unchanged |
| **Logging** | per attempt: turn, attempt number, seed, call key, parsed or not, would-be-refused or not, accepted, tokens |
| **Fairness** | no agent-visible text; no choice made for the agent; the identical rule in any arm that uses V3 |
| **Side effects to report** | the decoding distribution is truncated (repeats rejected); identical-transcript rates become arm-dependent, so report a sensitivity analysis without dedup |

**[P] k = 2 and r = 3 are pre-registered fixed parameters.** They are **not tuned** during the pilot.

### 7.3 Pilot protocol (mechanism screen, not evidence of improved resolution)

| Element | To be frozen at G1 [P] |
|---|---|
| **Tasks** | development only: the breadth tasks with a ≥ 5-consecutive-refusal streak in a V1 run. **[F]** Computed from `reports/r4/breadth_shard*/*.jsonl`: **16 tasks**, bd-delete-01, -04, -05, -06, -07, -08; bd-move-02, -03, -04; bd-signature-04, -07; p3-hidden-05, -07, -10, -12, -14. In **15** of them the streak occurred in BASELINE_LSP; bd-delete-04 looped only in PRISM_GW_C. **[Q]** Use the 15 BASELINE-loop tasks (recommended, since the pilot runs BASELINE_LSP) or all 16. The final list is regenerated by a committed script at G1 |
| **Arms and seeds** | B-V2 vs B-V3, BASELINE_LSP only; 2 seeds per task, **disjoint from every main-study and calibration seed** (e.g. 601, 602) |
| **Unit of analysis** | the refusal episode (≥ 2 refusals of one call key), clustered by run |
| **Primary metric** | episode exit rate: measurable progress (an applied edit, or an answer not seen before in the run) within 4 calls of the episode's second refusal |
| **Success threshold** | V3 − V2 exit rate ≥ **+0.25**, with the 90% run-clustered bootstrap lower bound > 0 |
| **Harm thresholds** (any one fails) | among runs without a loop, the turn-cap rate rises > 0.10; the resolution rate falls > 0.10 (descriptive; small n); re-sample acceptance < 50%; any fairness violation |
| **Fairness checks** | agent-visible prompts of V3 equal V2's except at accepted re-sampled turns (verified via `prompt` events); no discarded sample in the history |
| **Admission rule for V3** | all thresholds met → **eligible** for a fourth arm; admission still needs explicit approval at G2 |
| **Isolation** | pilot data are never pooled with, never used to select, and never shown in the main analysis; main-study tasks and repository commits are disjoint from the pilot's |

**[NB-G1]** The pilot does not run before G1 freezes the protocol and its implementation passes G3-level
non-interference checks for V3 (section 12).

## 8. Task selection and calibration [P]

**[F] Excluded from the held-out set:** the breadth 32 (development data), the smoke tasks and the pilot/development
set.

**[F] Mining capacity:**
- the miners are `hidden_scout.py`/`hidden_tasks.py`, `derive_scout.py`/`derive_tasks.py` and `mine_families.py`;
- only 4 unused rename candidates remain (p3-hidden-17 to -20; `TASKS.md`).

**Selection rule:** the frozen one (grep precision lowest first, then most dependent files; ≤ 2 per repository per
family), Python only, ≥ 12 repositories.

**Admission:**
- the frozen checks 1–4, plus:
- **(5)** the answer key changes no code unrelated to the target. Prompted by bd-signature-07's defect: its answer key
  rewrote 9 unrelated calls;
- **(6)** a model-free mechanism-exposure survey: resolved and possible references, limits, nested-class involvement.
  It is recorded, **never used to select**.

**Calibration screen** (no treatment outcome can influence it):
- **Run:** one **B-V1** run per candidate, at seeds disjoint from every analysis and pilot seed, **never analysed**.
- **Exclusion rule, frozen before any calibration run:** a task is excluded only if its calibration run resolves it
  **and** its reference change touches ≤ 2 files. A committed script applies the rule mechanically.
- **No treatment-arm runs:** no B-V2, P-V2 or B-V3 run on any candidate before the task freeze.
- **Reporting:** every exclusion is reported, and the population is stated as "tasks not trivially solved by the V1
  baseline".
- **[Q]** Accept this, or a purely structural rule (≥ 3 files) with no calibration runs?

## 9. Statistical analysis plan [P]

| Layer | Content |
|---|---|
| **Primary confirmatory** | **H2:** mean over tasks of d_t (P-V2 − B-V2 resolution rate, identical transcripts counted once), **95% percentile bootstrap over tasks**, 10,000 resamples; the frozen three-way rule (GO / NO-GO / INCONCLUSIVE, margin +0.10); the frozen counting rule. The analysis script is committed before any result is read |
| **Secondary contrasts** | **H1** (B-V2 − B-V1) and, if approved, **H3** (B-V3 − B-V2): the same estimator and three-way labels, each a **separate secondary verdict**, never combined with H2 and never used in a PRISM claim. **[Q]** familywise control across H1/H3: none (recommended; both labelled secondary) or Holm. H2-ren: per-family H2 with its CI, secondary |
| **Supporting** (never decide) | (1) **GEE**: identity link on the run outcome, task clusters, robust SE with a small-sample correction (Mancl–DeRouen), exchangeable working correlation; directly estimates the risk difference. (2) **Paired sign-flip permutation test** on d_t (10,000 flips). (3) **Repository-clustered bootstrap** of the H2 mean |
| **Optional sensitivity** | a Bayesian hierarchical model, priors pre-registered (e.g. Normal(0, 1.5) task log-odds). **Not required.** The frozen mixed-effects logistic regression is **not** a required analysis, given its boundary failure |
| **Sensitivity** | errors and missing runs excluded (counting rule); no dedup (required if V3 exists) |
| **Descriptive diagnostics** | per family; mechanism-level triggered, correct, consumed (section 10 events); L1–L4 (`guidance_metrics.py`); the separate quality evaluator; tool use per arm |

**Outcomes:**
- **Primary:** `score.resolved` (unchanged scorer).
- **Secondary:**
  - `resolved_and_completed`;
  - refusal-episode exit rate;
  - turns to resolution (censored at 60);
  - refused calls per run;
  - edit recovery (an applied edit to the same file within 3 calls after a refused edit).
- **Diagnostic:** recovery-note consumption; gateway L1–L4; R2, R3, R4 and R7 exposure and response; edit categories;
  test-feedback consumption; quality and test breakage (descriptive).
- **No composite score.**

**Infrastructure:**
- a run that failed **before the model loop** is re-run once, its failed attempt kept (`attempts.prepare`; approved in
  the smoke test);
- a run that reached the loop is never re-run;
- the study stops and reports if more than 5% of an arm's runs fail before the loop.

## 10. Logging and non-interference protocol [P]

**[G0] Requirement:** full-text structured logging for **all** main-study runs, with secret redaction and access
controls. **[F] Gaps it closes, from the smoke test:**
- outputs cut to 300 characters;
- no prompts after turn 1;
- R2 and R3 evidence parsed from text;
- the extractor missed the `[mismatch]` category;
- "stall on refusal" measured co-occurrence, not cause.

**Events** (logging version "V2.1"; also V1.1 and, if approved, V3.1):

| Event | Fields |
|---|---|
| `prompt` | per-message hashes, stubbed and pinned indices, tokens; full text in a compressed sidecar |
| `model_call` | seed, settings, latency, tokens, parse path, re-sample attempt |
| `tool_call` | the call |
| `tool_result` | hash, length; full text in the sidecar |
| `refusal` | episode, pointed turn, whether it is still in the prompt |
| `recovery_episode` | the episode record |
| `gateway_intervention` | **cause enum**, possible and limit lists |
| `edit_attempt` | **category enum**, file hash before and after |
| `test_run` | outcome, timeout, running test |
| `done_attempt` | structured gate problems and **binding findings** |
| `compaction` | the compaction record |
| `run_environment` | versions and switches |

Enum values are checked by unit tests.

**Static non-interference:**
- logging reads **copies** of messages and outputs, and writes only to dedicated logs and sidecars;
- unit tests assert that message objects, tool schemas and tool outputs are byte-identical before and after logging.

**Replay identity:**
- re-drive recorded runs' replies through the existing harness and through the logging version, with a scripted model,
  in the same environment;
- require equal per-turn prompt hash, output hash, **tool-schema hash** and **system-prompt hash**;
- first run control replays (existing harness against itself, twice) to identify volatile fields, and pre-register
  their masks;
- repeat for V1, V2 and any approved V3.

**Runtime and security:**
- no change to timeouts, turn counting, token budgets or limits;
- the extra time logging adds is reported against the 600 s test timeout;
- disk limits: sidecars ≤ 50 MB per run compressed **[P]**, failing **closed**. Logging stops and the run is marked
  `log_incomplete`; the agent is never affected;
- Kaggle child environments carry no GitHub token;
- archive and sidecar secret scans;
- BASELINE logs contain no PRISM-only content.

**[F] The replay driver, `harness/experiments/r4/replay.py`, is usable as a base:**
- **It already has:** recorded replies served in order (`ReplayModel`); everything else runs for real; full prompts
  and outputs (`record_full=True`); a turn-by-turn `compare` with worktree-path and timing masks; an environment
  record.
- **It is missing, as documented gaps (not implemented):**
  - **(a)** `--version` accepts only `PRISM`/`BASELINE`, not `BASELINE_LSP`/`PRISM_GW_C`;
  - **(b)** it passes none of `--harness-version`, guards, feedback, `edit_fix`, gateway families or record-final;
  - **(c)** no separate tool-schema or system-prompt hash;
  - **(d)** `ReplayModel` bypasses the raw-template rendering (`mistral_raw`), so the rendered raw prompt is not
    exercised;
  - **(e)** no per-event comparison for the new structured events.

## 11. Experimental fairness and version integrity

| Requirement | Evidence / protocol |
|---|---|
| B-V1 vs B-V2 differ only by declared harness behaviour | **[F]** the harness version acts only through the seven switches (`runner.py:288–323`) and their prompt and tool effects. **[P]** the run's config record is checked against the arm's declared switch set; mismatch stops the run |
| P-V2 vs B-V2 differ only by the declared PRISM bundle | **[F]** gateway only in `GW_ARMS` (`runner.py:339`); R2 tied to V2 in gateway arms (`runner.py:349`) |
| No PRISM intelligence in BASELINE_LSP | **[F]** the historical graph only in `HISTORY_ARMS` (`runner.py:234`; BASELINE only measured after the run); the done gate, derived checks, ledger, binding check and final-state recorder import no `prism` module; the smoke test found 0 PRISM terms in BASELINE logs. **[F]** PRISM's working index is still **built** in BASELINE runs (not exposed to the agent): report its wall-time cost |
| Neutral harness validation | the done gate and binding check are identical across arms and never PRISM-informed |
| Same seeds and settings across paired arms | **[F]** one seed per run, paired values across arms. V3 derives attempt seeds from the same run seed (section 7.2) |
| **V1 parity** | **[F]** turn-1 prompts at head equal the frozen runs' in 24 of 24 breadth runs. Full-transcript parity is **unverified**. **[P] Before G3:** a replay-parity check of recorded breadth runs under head V1 (masked as in section 10). If parity fails or cannot be shown, B-V1 is labelled **"V1 at head"**, not "frozen V1" |
| Bundle honesty | reports state that H2 measures the PRISM bundle (section 4) |

## 12. Approval gates G0–G4

**No gate is passed by being documented.** Each needs explicit user approval.

### G0: design decisions

| | |
|---|---|
| **Required evidence** | this revision; the G0 readiness review; the preliminary clustered power analysis (section 6.2) |
| **Pass criteria** | the user approves: H2 primary; H1 secondary; three initial arms; the sizing stance (+0.15 to +0.20; smaller effects may be INCONCLUSIVE); V3 separate and conditional |
| **Hold conditions** | any of these not accepted, or a request for a different primary question |
| **User approvals** | the items above, as a formal G0 approval |

### G1: protocol specification

| | |
|---|---|
| **Required evidence** | the pre-registration text; the pilot protocol (section 7.3, exact task list regenerated by a committed script); the V3 specification (7.2); the analysis plan (9) with the analysis script; outcome definitions; calibration and exclusion rules (8); the logging event specification and non-interference protocol (10) |
| **Pass criteria** | every **[P]** item frozen with no open placeholder; the **[Q]** items decided; thresholds numeric; the scripts committed and tested on synthetic data |
| **Hold conditions** | any criterion that would be set after seeing pilot or calibration data; an unresolved fairness issue |
| **User approvals** | the protocol freeze, **then separately**: (i) implementing logging (V1.1/V2.1) and V3 as new versions, with V1/V2 unchanged; (ii) mining and admitting tasks (model-free); (iii) running calibration (one B-V1 run per candidate); (iv) running the pilot (64 runs). **[NB-G1]** all four |

### G2: power and sample-size decision

| | |
|---|---|
| **Required evidence** | the formal repository-clustered simulation (6.3) with inputs from the breadth data, pilot and calibration; the pilot screening report; the calibration exclusions; the admitted tasks' repository structure; the budget |
| **Pass criteria** | a task count within 48–96 meeting the 6.3 rule; seeds stay 3; the arm set decided (V3 only if the pilot passed **and** the user approves); consequences for power, cost and interpretation documented |
| **Hold conditions** | 96 tasks insufficient; budget shortfall; pilot inconclusive |
| **User approvals** | the final task count; the fourth arm (yes or no); the budget |

### G3: implementation and integrity readiness

| | |
|---|---|
| **Required evidence** | V1 parity result (or the "V1 at head" label); logging non-interference proof for every version used; arm-isolation checks; admission records (checks 1–6) and the task freeze (sha256); the main cell pinned (commit, trees, configuration hash); environment pins (model digests, Ollama, Python 3.12.13, uv 0.13.10, tokenizer); a model-free pre-loop dry check of every arm; secret-handling check |
| **Pass criteria** | every check passes, or a documented, approved label (V1 at head); all frozen hashes recorded |
| **Hold conditions** | any identity, isolation or admission failure; unpinned code |
| **User approvals** | the readiness record |

### G4: execution authorization

| | |
|---|---|
| **Required evidence** | G0–G3 passed; the execution plan (shards, order, stop rules); the push and storage plan |
| **Pass criteria** | explicit user authorization |
| **Hold conditions** | anything changed since G3 |
| **User approvals** | starting the main-study runs. **[NB-G4]** every confirmatory run. After the runs: the frozen analysis, run once, and the report |

## 13. Risks, unresolved decisions and explicit approval requirements

**Risks:**
- **Effect size:** H2 is likely INCONCLUSIVE if the true effect is below about +0.12. H1 has no effect-size basis.
- **H3** is probably underpowered for resolution even if V3 passes its screen.
- **Mining:** rename mining capacity (4 spare candidates); repository diversity (≥ 12).
- **Logging volume** for all runs.
- **One model, Python only;** the done gate's scoring alignment (audit) limits external validity.
- **V1 parity** may fail, which changes the B-V1 label.

**Contradictions and missing evidence found:**
1. **Pilot task count.** Revision 1's "16 loop-prone tasks" is the union across both arms. Only 15 of them had the
   loop in BASELINE_LSP, the arm the pilot uses (section 7.3). **[Q]** 15 or 16.
2. **H1 power:** not established. Section 6 covers H2 only; G2 must simulate H1 separately.
3. **Ordering:** G2 needs calibration and pilot inputs, so mining, calibration and the pilot are authorised at G1
   (sub-approvals), not deferred to G3. G3 verifies admission integrity.
4. **`replay.py`** needs the extensions listed in section 10 (a–e) before it can deliver the identity proof. They are
   not implemented.
5. **Refusal timing.** The G0 review and revision 1 implied refusals are decided before execution; the code decides
   after (`loop.py:751–767`). V3's trigger is therefore redefined as a pre-execution predictor (section 7.2). Whether
   the predictor matches the actual refusal decision exactly must be tested on recorded runs before G3 (agreement
   target: 100% on read-only tools). **[Q]** whether `run_tests` is in scope.

**Unresolved [Q] items, decided at G1 unless noted:**
- familywise control across the secondary H1/H3 (none, recommended, or Holm);
- the calibration screen or a structural rule;
- the pilot's exact task list and seeds;
- the sidecar size cap and access controls;
- the fourth arm (G2);
- the final task count (G2).

**Must not begin before:**

| Gate | Work that waits for it |
|---|---|
| **G1** | any code (logging, V3, `replay.py` extensions); mining; calibration; the pilot |
| **G2** | fixing the task count; adding a fourth arm |
| **G3** | pinning the main cell |
| **G4** | any confirmatory run |

## 14. Diagrams

**Hypotheses and contrasts:**

```mermaid
flowchart LR
    BV1[B-V1: BASELINE_LSP, harness V1] -- H1 secondary --> BV2[B-V2: BASELINE_LSP, harness V2]
    BV2 -- H2 primary --> PV2[P-V2: PRISM_GW_C, harness V2]
    BV2 -. H3 conditional .-> BV3[B-V3: BASELINE_LSP, harness V3 re-sampling]
    BV1 -. descriptive only .- PV2
```

**Lifecycle and gates:**

```mermaid
flowchart TD
    G0([G0 design decisions: H2 primary, H1 secondary, 3 arms, sizing stance, V3 separate]) --> G1
    G1([G1 protocol frozen + sub-approvals]) --> L[Implement logging V1.1 and V2.1, and V3 as new versions]
    G1 --> M[Mine and admit tasks, model-free, checks 1-6]
    L --> NI[Non-interference proof: static + replay identity + runtime]
    M --> C[Calibration: 1 B-V1 run per candidate, never analysed]
    NI --> PI[Pilot: B-V2 vs B-V3 on development tasks, frozen criteria]
    PI --> G2
    C --> G2
    G2([G2: clustered power, task count 48-96, fourth arm yes or no]) --> G3
    G3([G3: V1 parity, isolation, admission freeze, pins, dry check]) --> G4
    G4([G4: execution authorization]) --> RUN[Main study: 576 or 768 runs]
    RUN --> AN[Frozen analysis once: H2 primary, H1 and H3 secondary, supporting, diagnostics]
```
