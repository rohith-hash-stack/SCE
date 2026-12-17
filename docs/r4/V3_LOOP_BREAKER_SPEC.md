# Harness V3 loop breaker: design specification (2026-12-05)

**Status: closed (2026-12-07). Stage B done (`V3_STAGE_B_REPORT.md`): STOP-AND-REVIEW, resolved by the user as
option (a) below. V3 = V3-S1 (Step 1 only).**

**After Stage B, approved decisions (2026-12-07, the user):**
- **Option (a): V3-S1 is accepted as a loop limiter only.**
  - Its claimed benefit is budget: turns and tokens lost to loops (G-1: −77 %, G-2: −82 %).
  - **No resolution claim is made.**
  - G-4 (recycled share 0.77) and G-5 (answer-key conversions in 3 runs) are reported as known limits.
  - It is eligible as the conditional fourth arm, subject to explicit G2 approval.
- **Step 2 (`loop_mask`) is dropped permanently.** In V3-S12 it was reached 2 times, rescued 0 of them, and violated
  the mask on 1 of 2 masked samples. The flag stays in the code only so that the Stage B runs can be reproduced; no
  future run sets it.
- **The §11 seed-determinism assumption is struck.**
  - On this setup, the same seed and the same prompt give different replies across runs (Stage B: V2 and V3-S1
    diverge at turns 1–18, before any trigger).
  - A (task, seed) pair is two independent draws, not a counterfactual. Analyses treat cells as independent draws and
    use task-clustered intervals.
- **`bd-signature-07` is flagged** for exclusion or a fixed answer key in every future run (`docs/r4/TASK_FLAGS.md`).

**Earlier status:** revision 3 (2026-12-06). Stage A done (`V3_STAGE_A_REPORT.md`).

**After Stage A, approved decisions:**
- **The dual-mask condition is accepted on the existing evidence:** the unit tests plus the dry run through the raw
  client's real tool-block rendering. Stage A never reached Step 2, because Step 1 recovered 7 of 7 triggers. Stage B
  runs BASELINE_LSP only (90 runs). If Step 2 passes Stage B's rescue gate (≥ 30 % of Step 1 failures, §10), it is
  verified on PRISM_GW_C then.
- **Exact canonical keys are kept** for Stage B. Reworded duplicate searches (4 of 7 recoveries recycled in Stage A,
  all in `bd-move-02`) are measured by G-4 across all 15 tasks, not tuned on one task.

**Revision 3, approved decisions** (after `V2_RUN_REPORT.md`'s regression addendum):
- **V3's base turns R5's `edit_lines` off** (§2a). R1 stays as it is: V3's refusal pruning already caps R1's footprint
  in the history. V2's frozen defaults are untouched.
- With `edit_lines` off, `edit_file` is the only edit tool, so Step 2 never masks it (`last_edit_path`, §6). Step 2
  works on read and search loops. Step 1 handles `edit_file` repeats and broken replies.
- **Stage A** (12 runs, V3-S12) includes the shard 8 broken-JSON task `p3-hidden-14` (§9.1).
- **Stage B** runs all three arms (V2, V3-S1, V3-S12) with `edit_lines` off, so V3's effect is not confounded with
  removing `edit_lines` (§9.1). Not built yet.

**Earlier status:** revision 2 (2026-12-06), implemented with unit tests.
- Revision 1 was approved and is implemented with unit tests (section 12a).
- Revision 2 was approved as "Step 1 re-sampling and parse-error pruning on the 3rd consecutive failure (or identical
  raw output)". It is implemented with unit tests (section 12b), **without Step 2** for broken replies.

**Revision 2 adds the broken-reply trigger** (§3.5). This covers replies that cannot be parsed into a tool call, repeated
again and again. It is the loop shape the V2 run found outside types A–D (`V2_RUN_REPORT.md` §2): one run spent 52
turns resending the same unparsable call. Revision 1 could not see it, because its trigger runs only after a reply
parses. Changes: §1, §3.5, §4, §5, §6, §7, §8, §9, §10 (G-9), §11, §12b, §13.

**Revision 1, approved decisions:**
- threshold: the 4th identical attempt;
- Step 2: a flag on V3 (`loop_mask`), not version 4;
- Stage B: BASELINE_LSP only (90 runs), **provided Stage A verifies the dual read mask (`prism_read` + `read_file`)
  on PRISM_GW_C**;
- temperatures: 0.7, 0.85, 1.0 with 3 retries.

**Revision 1, two fixes:**
- the read-mask guard (§6): zero read tools are allowed for the one masked sample; zero edit tools, or zero tools at
  all, are not;
- a mask violation goes straight to V2's refusal with pruning (§4 step 3, §6).
- Harness V2 and every frozen artifact are unchanged.
- The breadth verdict stays **INCONCLUSIVE**.
- Implementation starts only after this spec is approved (section 13).

**Labels:**
- **[F]** fact verified in code or logs;
- **[P]** parameter fixed here (pre-registered, not tuned during the pilot);
- **[Q]** open decision for the reviewer.

**Relation to earlier documents:** this spec **supersedes the mechanism in section 7.2 of
`NEXT_CONTROLLED_STUDY_DESIGN_PROPOSAL.md`**, which re-sampled at the same temperature and had no pruning or masking.
That proposal's gates (G1 approval before any code, pilot data never pooled with the main study) still apply.

## 1. Why: the evidence

| Finding | Source |
|---|---|
| **[F]** In the 28 turn-exhausted V1 runs, 717 of 1,680 turns (43%) were refused repeats (554) or failed edits (163) | `OFFLINE_CONSUMPTION_AUDIT.md` |
| **[F]** 78% of those wasted turns were one identical call repeated; 0% were spread over several files | `THRASHING_VS_STALL_AUDIT.md` |
| **[F]** After a refusal, the next call was the same refused call 85% (BASELINE_LSP) and 92% (PRISM_GW_C) of the time. The refusal text does not change behaviour | `LOOP_NODES_WITH_CODE.md` |
| **[F]** Every model call in a run uses the same seed at temperature 0.2 (`loop.py:43`, `loop.py:701`; `mistral_raw.py:198`). An unchanged prompt therefore tends to reproduce the same reply | code |
| **[F]** The trigger in section 3.4 (prior identical calls ≥ 3, file-scoped fingerprint) fires on **1,128** calls in the 192 V1 runs. **All 1,128 were refused by V1**, so the predictor has precision 1.00 on V1 data. It covers **90%** of all 1,248 refusals; in the 28 runs, 498 of 554 | computed from `reports/r4/breadth_shard*/*.jsonl` |

**Revision 2 evidence: broken replies** (computed from `reports/r4/breadth_shard*/` and `v2_breadth_shard*/*.jsonl`):

| Finding | V1 | V2 |
|---|---|---|
| **[F]** Turns whose reply did not parse into a tool call | 22, in 9 runs | 61, in 8 runs |
| **[F]** … that repeated an earlier broken reply of the run exactly (whitespace-normalised) | 1 | 47 |
| **[F]** … followed by another broken reply on the next turn | 9 | 46 |
| **[F]** Longest streak of consecutive broken replies | 4 | 20 |

- **[F]** In `p3-hidden-14__BASELINE_LSP__403` (V2 shard 8), 48 of 60 turns were broken replies, and 38 of them were
  byte-identical. The model wanted to edit a docstring containing `{title="format_as_xml_example.py" lint="skip"}`, and
  never escaped those inner quotes in the JSON arguments.
- **[F]** V2's handling (`loop.py:858-867`): the broken reply is not executed. The reply (cut to
  `PARSE_ERROR_KEEP_CHARS`) and the fixed `FORMAT_REMINDER` are appended to the history, and the turn advances. So
  each repeat costs a turn and adds another identical pair to the context, the same "scratched record" effect as
  repeated refusals.

**What this implies for the design:**
- **Do not add text.** Prose evidently does not move this 24B model (`devstral-small-2:24b`, q4_K_M).
- **Change the sample instead:** a new seed and a higher temperature.
- **Stop growing the "scratched record" in the context:** prune repeated refusal pairs.
- **If sampling alone fails, remove the stuck action class for one sample.**

## 2. Scope and invariants

1. **V2 is frozen.**
   - V3 is a new harness version, **V3 = V2 + the switches below**.
   - With the new switches off, a run in this tree must be byte-identical to V2: the same prompt hashes on replay of
     recorded V2 runs (section 9.3).
   - V1 is likewise unchanged.
2. **Shared harness only.**
   - The identical rule applies in BASELINE_LSP and PRISM_GW_C.
   - No PRISM state, graph or gateway output is read by the mechanism.
   - The arms differ only in which tools exist, as they already do.
3. **No new agent-visible text.**
   - No reflection prompt, note, hint or warning is added.
   - V2's existing texts (refusal wording, the R1 recovery note, R5 edit errors) are kept exactly as they are; V3
     neither adds to nor rewrites them.
4. **Discarded samples are invisible.** A rejected sample is never added to the history, never executed, and never
   seen by the progress ledger, the PRISM gateway, R1's recovery tracker, or the done gate.
5. **Separately switchable.**
   - Step 1 (pruning plus re-sampling) is one switch.
   - Step 2 (masking) is a second switch that requires Step 1.
   - Two pilot configurations: **V3-S1** (Step 1 only) and **V3-S12** (Step 1 + Step 2).

## 2a. Base configuration: `edit_lines` off (revision 3) [P]

**[F] Why:** in V2, 35 of the 43 BASELINE edits that left a file unparsable were `edit_lines`. It started the
trouble in 5 of the 11 BASELINE cells lost from V1 to V2 (`V2_RUN_REPORT.md`, addendum).

**What changes:**
- `V3` = V2 + loop breaker (`loop_resample`, `loop_broken`) with **`line_edit=False`**.
- The `edit_lines` tool is absent from the system prompt's tool list, from the tool schema, and from R1's recovery-note
  tool list. A call to it gets the harness's ordinary "unknown tool" error.
- R5's `edit_feedback` (why an `edit_file` failed and where it first differs) stays on.
- Everything else in V2 is unchanged, including R1.

**`--line-edit on|off`** (runner) forces the tool on or off for harness version 2 or 3. The default is the version's
own setting: on in V2, off in V3. Version 1 refuses it.
- A run whose config differs from its registered version (e.g. V2 with `--line-edit off`) records the full config in
  its summary (`harness_config`).
- The registered versions' summaries are unchanged.

## 3. Definitions

### 3.1 Call key
`tool + "|" + json.dumps(args, sort_keys=True)`, exactly V2's `Repeats._key` (`feedback.py:113`) **[F]**. The `confirm`
argument is dropped, as the gateway path already does.

### 3.2 Canonical key (read equivalence) [P]
- **Reads:** `read_file`, `prism_read` and the V2 read path all canonicalise to `("read", path, start, end)`.
  - Defaults are filled in: `start` defaults to 1, `end` to null (the file's end).
- **Everything else:** the canonical key is the call key.

**Purpose:** switching tools to re-read the same lines (e.g. `prism_read` to `read_file`) is not counted as a different
action. The PRISM arm has both read tools, so masking one alone would otherwise invite an equivalent re-read.

### 3.3 Dependency fingerprint [P]
The state an identical call's answer depends on:

| Calls | Fingerprint |
|---|---|
| `read_file`, `prism_read`, `edit_file`, `edit_lines` (single path) | that file's **edit count**: the number of applied edits that changed its content |
| All other tools (`grep`, `list_dir`, PRISM queries, LSP queries) | the **tree edit count**: the number of applied, content-changing edits anywhere |

**Rules:**
- An edit counts only if the file's bytes changed.
  - A no-op edit (old = new, as in `bd-move-02`) does not count.
  - A failed edit does not count.
- **Excluded from the mechanism:** `run_tests` (output can vary with timing) and `done` (the done gate owns it).

### 3.4 Prior count and stuck key
**Prior count** of a proposed call = the number of earlier executed calls in the run with the same canonical key **and**
the same fingerprint.

A proposal is **stuck** when its prior count ≥ `loop_threshold` (**default 3 [P]**, configurable ≥ 2).

**Timeline with the default** (fingerprint unchanged throughout):

| Attempt of the same call | V2 (unchanged) | V3 |
|---|---|---|
| 1st | executed, answered | same |
| 2nd | executed, answered + V2 "same call" note | same |
| 3rd | executed, **refused**: V2/R1 refusal, re-showing the answer once (pinned) | same (V2 path; this pair is kept) |
| **4th and later** | executed, refused again; each refusal pair added to the history | **intercepted before execution** (section 4) |

**Notes:**
- The predictor is file-scoped and therefore **more conservative** than V2's answer-digest rule: any edit to the file
  resets the count. That loses some recall (90%) but keeps precision 1.00 on V1 data.
- **[Q]** threshold 2, which intercepts the 3rd attempt and so removes V2's first refusal, is allowed by config. It is
  not the default, because the first refusal carries R1's re-shown answer.

### 3.5 Broken-reply trigger (revision 2) [P]
A **broken reply** is a reply that V2's `parse_call` cannot turn into a tool call: V2 marks the turn `parse_error`.

**Broken key:** SHA-256 of the reply text after whitespace normalisation: every run of whitespace becomes one space,
and the text is trimmed. Two broken replies are **identical** when their broken keys are equal.

**A broken reply is stuck when either holds:**
1. **Exact repeat:** an earlier broken reply in the run has the same broken key, i.e. prior identical broken replies
   ≥ `broken_repeat_threshold` (**default 1**). This catches the 2nd identical broken reply.
2. **Streak:** the immediately preceding turns were all broken replies, `broken_streak_threshold` of them
   (**default 2**). This catches the 3rd broken reply in a row, even if its text differs.

**Rules:**
- **The first broken reply of a run is never stuck,** so V2's format reminder is always shown at least once. A single
  slip goes through V2's path unchanged.
- **No fingerprint:** a broken reply executes nothing, so no file state can make a repeat useful. Edits between broken
  replies reset neither count; only a successfully parsed turn ends a streak.
- **Coverage on recorded runs** [F]: rule 1 or rule 2 would fire on **48 of V2's 61** broken replies and on **5 of
  V1's 22**.
- **Separate switch:** `loop_broken`, on by default in V3. It requires `loop_resample`, because it reuses Step 1's
  sampling.

**Why the thresholds are lower than for executed calls (§3.4):**
- An executed repeat can still return something new, which is why V2 answers it twice before refusing.
- A broken reply never returns anything. After one format reminder, an identical second reply shows the reminder did
  not work.

## 4. Runtime behaviour on each turn

Let `P0` be the model's reply at the normal settings (temperature 0.2, the run seed), parsed into a call.

```text
1. Parse P0.
   - `done`, `run_tests`, or not stuck → the V2 path, unchanged (end).
   - Parse error:
       - with `loop_broken` off, or not stuck under §3.5 → the V2 path, unchanged (end);
       - stuck under §3.5 → BROKEN TRIGGER. Nothing is appended. The turn number does not advance.
   - Stuck executed call (§3.4) → TRIGGER. Do not execute. The turn number does not advance.

2. STEP 1 (switch `loop_resample`):
   for attempt a = 1 .. r                                   (r = 3 [P])
       sample again: the identical message list
                     (raw-tools path: the identical rendered prompt and tool block),
                     temperature T[a] with T = (0.7, 0.85, 1.0) [P],
                     seed = int(SHA-256(run_seed ‖ turn ‖ a))  mod 2^31 [P]
       if the sample parses AND is not stuck AND its canonical key ≠ P0's
           → ACCEPT (outcome "step1"); go to 4
       else discard (reason logged: parse error / same call / another stuck call)
       (broken trigger: P0 has no canonical key, so a sample is accepted if it parses and is not stuck;
        a sample that is itself a broken reply is discarded as "parse error")

3. STEP 2 (switch `loop_mask`; only if all r attempts were discarded):
   if masking is allowed (section 6)
       for m = 1 .. mask_samples                            (default 1 [P])
           sample with the mask: the stuck call's tool(s) removed from the tool schema for this sample only;
                     temperature 0.7 [P]; seed = SHA-256(run_seed ‖ turn ‖ "mask" ‖ m)
           if it parses, names no masked tool, and is not stuck
               → ACCEPT (outcome "step2"); go to 4
           if it names a masked tool (MASK VIOLATION)
               → discard; Step 2 ends at once (no further masked sample); go to 5
           else discard (reason logged: parse error / another stuck call)
       (the mask is lifted after the sample; the next turn sees the full tool set)

4. If accepted: the accepted call takes the turn.
   - It goes through the normal V2 path: gateway (PRISM arm), execution, V2's repeat/refusal logic, R1, ledger.
   - It enters the history as an ordinary turn; the agent-visible record is only `{"tool", "args"}`.
   - Its temperature and seed are not shown to the agent.

5. If nothing was accepted (outcome "fallback"): execute P0 through the unchanged V2 path.
   - V2 refuses it and the turn advances, exactly as in V2.
   - Refusal pruning applies to the pair (section 5).
   - The turn is counted as **lost to a loop**.
   - Broken trigger: P0 takes V2's parse-error path (broken reply + FORMAT_REMINDER appended; the turn advances).
     Broken-pair pruning applies (section 5).
```

**Caps [P]:**

| Cap | Value | After the cap |
|---|---|---|
| Re-sampling attempts per run | 30 (as in proposal §7.2) | Step 1 stops; the turn takes the fallback path; pruning stays on |
| Masked samples per run | 10 | Step 2 stops |
| Re-sampling attempts per run for **broken triggers** (revision 2) | 15, counted separately from the 30 | broken triggers take the fallback path; pruning stays on. Separate so that one broken-reply run cannot use up the samples meant for read and edit loops |

**Turn and budget accounting:**
- **Turns:** only accepted or fallback calls consume a turn; the turn cap stays 60.
- **Tokens:** every sample's server-reported prompt and answer tokens count toward the existing 1,000,000-token
  budget, and are also reported separately.
  - **[F]** No V1 breadth run ended on the budget (132 `done`, 60 `turn_cap`; median 154,521 tokens, max 751,203).
  - So budget interaction is expected to be negligible, but it is logged.
- **Everything else:** `stuck_done` and test timeouts are unchanged.

## 5. Refusal pruning (part of Step 1)

**Goal:** stop identical refusal pairs from accumulating in the 20,480-token window.

**Rules:**
1. **Intercepted samples** (steps 1–3) are never appended; they leave no trace in the history.
2. **Fallback refusals:**
   - The **first** refusal pair for a canonical key (V2's 3rd attempt, carrying R1's re-shown answer, `pinned`) is
     always kept.
   - For any **later** refusal pair of the same canonical key and fingerprint, the new pair **replaces** the previous
     non-pinned refusal pair of that key, rather than being added after it.
   - So each stuck key has at most **two** pairs in the history: the pinned first refusal and the most recent one.
   - Turn numbers in V2's refusal text stay correct, because the refusal points to the pinned turn (`refusal_pointing`).
3. **Broken-reply pairs** (revision 2): a pair here is a broken reply plus V2's FORMAT_REMINDER.
   - The **first** broken pair of the run is always kept.
   - When a broken trigger ends in the fallback (or its cap), its new pair **replaces** the most recent earlier broken
     pair other than the run's first, rather than being added after it.
   - Broken replies that were not triggers (a new text right after a parsed turn) take V2's path unchanged and are not
     pruned. So a triggered streak leaves only the first pair and its newest pair; the history no longer grows with
     the streak.
   - In the replay of the shard 8 run (§12b), V3's prompts held at most 4 broken pairs; the same replies through V2
     accumulated over 40.
   - The reminder text is V2's own, unchanged; nothing is added.
4. **Unchanged:** no other history entry is removed or edited, and compaction and the window rule run as in V2,
   after pruning.

**Logging:** the turn log keeps every executed turn, including pruned refusals. Only the **agent-visible** history is
pruned, so all audits remain possible.

## 6. Step 2 masking: scope and edge cases [P]

**How the mask is applied:**
- **Raw-tools path** (the breadth configuration, `--raw-tools`): remove the masked tools from the
  `[AVAILABLE_TOOLS]` block (`mistral_raw.render`).
  - *Implementation note:* `parse_raw` still accepts every tool name, so a reply that calls a hidden tool is recognised
    as a **mask violation** rather than misread as a parse error. Either way, it is never executed.
  - **[F]** That block is rendered just before the last user message (`mistral_raw.py:134`), so the prompt prefix,
    including the system prompt, is unchanged and Ollama's prefix cache still applies.
- **Native tools path** (`OllamaChat(tools=...)`): remove the masked tools from `tools`.
- **The system prompt's text tool list is not edited.**
  - Editing it would change the cached prefix.
  - Masking is enforced at the schema and parser instead: a reply naming a masked tool is a **mask violation**, and is
    discarded, never executed.
- **Text-JSON mode** (no tool schema): Step 2 is unavailable, and the configuration is rejected at start.

**What is masked:**

| Stuck call | Mask | Reason |
|---|---|---|
| A read (`read_file`, `prism_read`) | **the read class**: `read_file` and `prism_read`, whichever the arm has | blocks the equivalent re-read by the other tool (§3.2). Other information tools stay available (`grep`, `prism_read_code`, PRISM/LSP queries) |
| `grep` | `grep` only | other search and read tools stay available |
| `list_dir` or a PRISM/LSP query tool | that tool only | — |
| `edit_file` | `edit_file` only, **and only if `edit_lines` is available** (V2 has it **[F]**; V3's base does not, revision 3: so in V3 a stuck `edit_file` is never masked: `mask_skipped: last_edit_path`, and Step 1 is its only re-sampling) | the agent keeps an edit path. For a failing text-copy edit (loop type B), line-number editing is exactly the alternative |
| `edit_lines` | `edit_lines` only, and only if `edit_file` is available | same rule, reversed |
| `done`, `run_tests` | never: they are not triggers | — |
| A broken reply (revision 2) | **never masked** (decided: Step 1 only). After Step 1, the fallback is V2's parse-error path with pruning | revisit only if Stage A/B shows broken triggers that Step 1 cannot recover |

**Edge cases:**

| Case | Rule |
|---|---|
| Masking would leave **no edit tool** | no mask; go to fallback (logged `mask_skipped: last_edit_path`) |
| Masking would leave **no tool at all** besides `done` | no mask; go to fallback (`mask_skipped: no_tools_left`) |
| Masking leaves **no read tool** (e.g. BASELINE_LSP, whose only read tool is `read_file`) | **allowed**: the mask lasts one sample only, and the full tool set returns on the next turn. *(Revision 1: the first draft skipped the mask here, which contradicted the read-class mask)* |
| The masked sample names a hidden tool (**mask violation**) | discarded, never executed; Step 2 ends **at once**, even if `mask_samples` > 1; the turn goes straight to the fallback (step 5): V2's normal refusal of P0, with refusal pruning. No further sample is drawn for that turn |
| The masked sample chooses `done` | accepted; the V2 done gate decides as usual. A rejected `done` counts toward `stuck_done` as in V2 |
| The masked sample is a call already stuck under another key | discarded (`another stuck call`) |
| The file is unparseable (loop type C) and the stuck call is a no-op edit | `edit_file` is masked, leaving `edit_lines`. Nothing else is special-cased: no repair is suggested, because that would be added text |

## 7. Configuration

New fields on `HarnessConfig` (`harness_version.py`); all are off or absent in V1 and V2:

| Field | V3 default | Meaning |
|---|---|---|
| `loop_resample` | `True` | Step 1: interception, pruning, re-sampling |
| `loop_mask` | `False` | Step 2 (requires `loop_resample`) |
| `loop_threshold` | `3` | prior identical calls at which a proposal is intercepted |
| `resample_temperatures` | `(0.7, 0.85, 1.0)` | one per attempt; length = r |
| `mask_temperature` / `mask_samples` | `0.7` / `1` | Step 2 sampling |
| `resample_run_cap` / `mask_run_cap` | `30` / `10` | per-run caps |
| `loop_broken` (revision 2) | `True` | the broken-reply trigger, §3.5 (requires `loop_resample`) |
| `broken_repeat_threshold` / `broken_streak_threshold` (revision 2) | `1` / `2` | §3.5 rules 1 and 2 |
| `broken_resample_run_cap` (revision 2) | `15` | per-run cap on samples for broken triggers |

**Registered configurations:**
- `V3 = V2 + loop_resample` is **V3-S1**;
- `V3` with `loop_mask=True` is **V3-S12**.

**Runner:**
- `--harness-version 3` (choices 1/2/3), plus `--loop-mask on|off` (default off; accepted only with version 3).
- The run summary records the full config (`HarnessConfig.record()`), as it does in V2.

**[Q]** Register **V3-S12 as version 4** instead of a flag, if version numbers must map one-to-one to configurations.

## 8. Telemetry

### 8.1 Per triggered turn
A `v3` object in that turn's record. Additive: existing fields are untouched, so V1/V2 parsers still work.

For a broken trigger (revision 2), `trigger` is
`{"kind": "broken", "broken_key": "...", "rule": "repeat | streak", "prior_identical": 3, "streak": 2}`.
For an executed-call trigger, `"kind": "executed"` is added to the trigger shown below.

```json
{"trigger": {"canonical_key": "...", "prior_count": 4, "fingerprint": ["path", 2]},
 "samples": [{"step": 1, "attempt": 1, "temperature": 0.7, "seed": 123, "parsed": true,
              "canonical_key": "...", "rejected": "same call", "prompt_tokens": 31, "answer_tokens": 28,
              "seconds": 3.9},
             {"step": 2, "attempt": 1, "masked": ["read_file", "prism_read"], "...": "..."}],
 "outcome": "step1 | step2 | fallback | cap",
 "mask_skipped": null, "pruned_pair_of_turn": null}
```

### 8.2 Per run
Fields in the summary:

| Field | Definition |
|---|---|
| `v3_triggers` | triggered turns |
| `v3_step1_recoveries` / `v3_step2_recoveries` | accepted at Step 1 / Step 2 |
| `v3_fallbacks` | triggers ending in the V2 refusal path, including those after a cap |
| `v3_retries_spent` | all extra samples (Step 1 + Step 2) |
| `v3_mask_violations` | masked samples naming a masked tool |
| `v3_extra_prompt_tokens` / `v3_extra_answer_tokens` / `v3_extra_seconds` | overhead from the extra samples |
| `v3_pruned_pairs` | refusal pairs replaced in the agent-visible history |
| `turns_lost_to_loops` | refused turns + failed-edit turns inside wasted streaks of ≥ 3, the `THRASHING_VS_STALL_AUDIT.md` definition (computed for every version, so V2 and V3 are comparable) |
| `refused_turns` | `loop_refused` turns |
| `v3_broken_triggers` / `v3_broken_recoveries` / `v3_broken_fallbacks` (revision 2) | broken triggers; those recovered at Step 1; those ending in V2's parse-error path (`v3_broken_cap_fallbacks`: after the cap) |
| `v3_pruned_broken_pairs` (revision 2) | broken pairs replaced in the agent-visible history |
| `broken_turns` / `broken_streak_turns` (revision 2) | turns with `parse_error`; those inside a streak of ≥ 3 consecutive broken replies (computed for every version) |

**`turns_lost_to_loops` from revision 2 on** also counts parse-error turns inside wasted streaks. It is recomputed the
same way for V1 and V2, so versions stay comparable, and it is reported both with and without them.

### 8.3 Offline, at analysis time (not in the harness)
- **Productive recovery:** a Step 1/2 acceptance followed within **4 turns** by an applied, content-changing edit, or an
  output not seen before in the run.
- **Answer-key conversion:** an applied edit at an answer-key place that was unfinished at the trigger.
- **Recycled waste:** the accepted call or its next 3 turns are themselves refused, failed edits, or a stuck key.

## 9. Pilot plan [P unless marked]

### 9.1 Stages

| Stage | Runs | Purpose |
|---|---|---|
| **A. Mechanism check** | 6 looping tasks × 2 arms × V3-S12 (`edit_lines` off) × 1 seed (601) = **12** | Both arms exercise Step 1 and Step 2; telemetry complete; invariants hold (9.3). **Required: at least one PRISM_GW_C trigger whose Step 2 masks both `prism_read` and `read_file`, with the masked block verified in the rendered prompt**; if none occurs naturally, Stage B waits for review. No effect claims |
| **B. Screen** (not built yet) | BASELINE_LSP × 15 looping tasks × 2 seeds (601, 602) × {V2, V3-S1, V3-S12}, **every arm with `edit_lines` off** (V2 with `--line-edit off`) = **90** | Go/no-go (section 10). The V2 arm without `edit_lines` isolates V3's own effect from removing `edit_lines` (revision 3) |

**Tasks:**
- The 15 BASELINE-loop tasks computed in proposal §7.3: bd-delete-01, -05, -06, -07, -08; bd-move-02, -03, -04;
  bd-signature-04, -07; p3-hidden-05, -07, -10, -12, -14.
- Stage A uses 6 of them, chosen to include one example of each loop type, A–D (`LOOP_NODES_WITH_CODE.md`):
  bd-delete-01, bd-delete-05, bd-move-02, p3-hidden-07, p3-hidden-12, **p3-hidden-14**.
  - Revision 3: `p3-hidden-14` (the shard 8 broken-JSON task, also a type-B task) replaces `p3-hidden-05`, which only
    looped by search (D), already covered by bd-move-02, p3-hidden-07 and p3-hidden-12.
  - **[F]** Loop types in V1/V2: BASELINE: A (bd-delete-01, -05), B (p3-hidden-12, -14), C (bd-delete-05 V1,
    p3-hidden-07 V2), D (bd-move-02, p3-hidden-07, -12). PRISM read loops (A, needed for the dual-mask check):
    bd-delete-01, bd-delete-05, bd-move-02.
  - **Broken JSON live:** whether `p3-hidden-14` produces broken replies again at seed 601 without `edit_lines` cannot
    be forced. The recorded-reply replay (§12b) remains the mechanism check. If no broken trigger occurs live, Stage A
    reports that and is not failed for it.
- **Stage A cell:** `kaggle/r4_v3_stage_a_cell.py`. One Kaggle session; results go to `reports/r4/v3_stage_a/`.
  - **Dual-mask check from the logs:** each masked sample records the tool names the rendered `[AVAILABLE_TOOLS]` block
    offered (`tools_offered`, from the raw client).
- The list is regenerated by a committed script before the runs: `docs/r4/v3_stage_b/select_tasks.py` (the rule of
  proposal §7.3: ≥ 5 consecutive refused turns in a V1 BASELINE_LSP breadth run). Its output,
  `docs/r4/v3_stage_b/stage_b_tasks.json`, lists exactly these 15 **[F]**.
- **Stage B cell:** `kaggle/r4_v3_stage_b_cell.py`, code pin `2e2acc93` (Stage A's).
  - **Shards:** 5 of 18 runs, each with 6 (task, seed) blocks assigned round robin. A block runs `V2` → `V3S1` →
    `V3S12` back to back, so each comparison is paired within one session.
  - **Arm flags:**
    - `V2`: `--harness-version 2 --line-edit off`;
    - `V3S1`: `--harness-version 3 --line-edit off`;
    - `V3S12`: the same plus `--loop-mask on`.
  - **Results:** `reports/r4/v3_stage_b_shard<K>/<ARM>/`.
  - **Health:** recorded per arm, not a stop.
  - **Go/no-go:** the analysis (§10) runs once all 5 shards are in.

**Broken replies in the pilot** (revision 2):
- Both V2 runs with broken-reply streaks are on tasks already in the Stage B list: `p3-hidden-14` and `bd-delete-01`.
  Stage A includes `bd-delete-01`.
- Broken replies are rare and do not reproduce on demand (the V1 runs of both cells had 0 broken replies) [F]. So
  Stage A **must also verify the broken trigger with a recorded-reply replay**: the 60 recorded replies of
  `p3-hidden-14__BASELINE_LSP__403` are replayed through the V3 loop with a scripted model double. This checks
  interception, pruning and the separate cap. No effect claim is drawn from it.
- If a natural broken trigger happens in Stage A or B, its telemetry is reported. Its absence is not a failure.

**Seeds and settings:**
- Seeds 601 and 602 are disjoint from all breadth and main-study seeds.
- Model, Ollama version, turn cap 60, budget and repositories are as in the V2 smoke test.

**Isolation:** pilot tasks are development tasks; their data are never pooled with the main study or used to select its
tasks.

**[Q]** Add PRISM_GW_C to Stage B, which would make 180 runs. Recommended: no. The loop mechanism is arm-neutral, and
Stage A checks it in PRISM.

### 9.2 Comparisons
- V3-S1 vs V2 tests **Step 1**.
- V3-S12 vs V3-S1 tests **Step 2's added value**.
- All are paired by (task, seed).

### 9.3 Invariant checks (Stage A and B; any failure stops the pilot)
1. **V2 unchanged:** replaying recorded V2 smoke runs on the V3 code with the V3 switches off gives identical prompt
   hashes, turn by turn.
2. **No discarded sample in the history:** on Stage A runs with `record_full`, the prompt sent after each triggered
   turn contains no rejected sample.
3. **No interception executed:** no tool execution, gateway call or ledger update for a rejected sample. Checked from
   the per-turn tool timing and the gateway and ledger logs.
4. **Predictor precision:** on fallback executions, the share actually refused by V2's own rule must be **≥ 0.95**.
5. **Parity:** the same configuration record in both arms of Stage A.

## 10. Go / no-go criteria for V3 (Stage B, frozen before any run) [P]

Unit: paired (task, seed) runs; 30 pairs per comparison. Intervals are 90% bootstraps clustered by task.

| # | Criterion | Threshold for GO (V3-S1 vs V2) |
|---|---|---|
| G-1 | **Loop reduction:** refused-repeat turns per run | ≥ 50% lower (ratio of means), and the interval excludes 0% reduction |
| G-2 | **Turns lost to loops** (§8.2) | ≥ 40% lower |
| G-3 | **Conversion:** productive recoveries ÷ Step 1 recoveries | ≥ 0.50 |
| G-4 | **No recycling:** recycled-waste share of recoveries | ≤ 0.35 |
| G-5 | **Real edits:** applied, content-changing edits per run | V3-S1 ≥ V2 (point estimate), and answer-key conversions > 0 in ≥ 4 runs |
| G-6 | **Resolution, no harm** (descriptive; underpowered) | V3-S1 − V2 ≥ −0.05 point estimate; turn-cap rate not higher by > 0.10 |
| G-7 | **Overhead** | median extra samples per run ≤ 15; extra tokens ≤ 15% of the run's tokens (median); extra wall time ≤ 20% (median); no run exceeds the caps |
| G-8 | **Sample quality** | parse failures among re-samples ≤ 30%; no rise in broken-file edits (`edit_broke_syntax`) per run > 0.5 |
| G-9 | **Broken replies** (revision 2; descriptive unless at least 3 runs in either configuration have a broken streak ≥ 3) | no run in V3-S1 has a broken streak > `broken_streak_threshold` + 1 before the broken-reply cap is spent; when the gate applies, `broken_streak_turns` per run is ≥ 50% lower than V2 |

**Decisions:**
- **V3-S1: GO** if G-1 to G-9 all pass (G-9 only where it applies); it is then eligible as the conditional fourth arm (proposal §5), subject to
  explicit G2 approval.
- **V3-S1: NO-GO** if G-1 or G-2 fails: the mechanism does not break loops.
- **V3-S1: STOP-AND-REVIEW** if G-1 and G-2 pass but G-3, G-4 or G-5 fail: loops break, but the freed turns are
  wasted elsewhere. That is the type-A outcome; see section 11.
- **Step 2 is kept** (V3-S12 replaces V3-S1) only if all of these hold:
  - Step 2 recovers ≥ 30% of the triggers where Step 1 failed;
  - its productive-recovery rate is ≥ 0.8 × Step 1's;
  - mask violations are ≤ 20% of masked samples;
  - V3-S12 is no worse than V3-S1 on G-5, G-6 and G-8.
  
  Otherwise V3 = V3-S1.
- **Resolution** is reported with its interval, but **is not a GO criterion** at n = 30 pairs: a +0.10 difference is
  not detectable at this size. The resolution question belongs to the main study.

## 11. Expected limits and risks

- **Loop type A** (the agent reads the line but does not know the replacement, e.g. `get_type_ref` in `bd-delete-01`)
  is a capability limit.
  - Re-sampling can break the read loop.
  - It may only move the agent to another non-productive call, or a wrong edit; G-3 to G-5 are there to detect that.
- **Higher temperature** may raise malformed calls or careless edits (G-8). The schedule is fixed, not tuned.
- **The decoding distribution is truncated:** stuck repeats are rejected. Transcripts become less often identical
  across seeds, so the main study must report results with and without identical-transcript deduplication (as in
  proposal §9).
- ~~**Seed determinism:** Ollama's sampling with a given seed and temperature is assumed reproducible on the same server
  version. Stage A records the seeds so any replay can check this.~~ **Struck (2026-12-07):** Stage B showed it is
  false on this setup (`V3_STAGE_B_REPORT.md`, "Is the loop reduction the mechanism, or chance?"). Same-seed runs are
  independent draws.
- **Broken replies may be a capability limit** (revision 2). In the shard 8 run, the model could not write JSON
  arguments containing nested quotes. A new seed and a higher temperature may produce the same escaping error. If so,
  the broken trigger only saves context (through pruning) and not turns, and G-9 reports it. No escaping help or hint
  is added, because that would be new agent-visible text (§2.3).
- **Higher temperature on a broken trigger** may produce a different but still broken reply. These are discarded as
  parse errors and count toward G-8's re-sample parse-failure rate, reported separately for broken and executed
  triggers.
- **Prefix cache:** re-samples reuse the cached prompt, so latency should be dominated by answer tokens (~30–40 per
  call). G-7 measures it rather than assuming it.

## 12. Implementation outline (for approval; not started)

| File | Change | V1/V2 effect |
|---|---|---|
| `harness/experiments/r3/harness_version.py` | new fields; `V3` registered; validation (`loop_mask` requires `loop_resample`; Step 2 requires a tool schema) | none: defaults off |
| `harness/experiments/r3/loop.py` | trigger, re-sampling, masking and pruning in `AgentRun.run`; fingerprint tracking; `v3` record and summary fields | none with the switches off (checked in §9.3.1) |
| `harness/experiments/r3/mistral_raw.py`, `loop.py` (`OllamaChat`, `OpenAIChat`) | optional per-call `temperature` and `tools` overrides; the defaults are today's values | none |
| `harness/experiments/r3/runner.py` | `--harness-version 3`, `--loop-mask` | none |
| `harness/experiments/r3/feedback.py` | canonical-key helper, alongside `_key` (`_key` itself unchanged) | none |
| tests | unit tests for trigger/fingerprint, pruning, masking edge cases, caps, determinism of seeds; a V2 replay-equality test | — |

## 12a. Implementation status (revision 1)

**Implemented; no model run.**

| Piece | Where |
|---|---|
| Trigger, fingerprints, masking rule, pruning, metrics | `harness/experiments/r3/loop_breaker.py` (new) |
| `HarnessConfig` fields, `V3`, `with_loop_mask`, validation | `harness/experiments/r3/harness_version.py` |
| Interception, sampling, Step 2, telemetry, summary fields | `harness/experiments/r3/loop.py` (`AgentRun._break_loop`, `_after_v3`, `_v3_summary`) |
| Optional `temperature` and `exclude_tools` per call | `OllamaChat`, `OpenAIChat` (`loop.py`), `OllamaRawChat` (`mistral_raw.py`) |
| `--harness-version 3`, `--loop-mask on\|off` | `harness/experiments/r3/runner.py` |
| Unit tests (scripted model doubles only) | `tests/test_v3_loop_breaker.py` |
| V1/V2 golden logs from commit `7fb09952` (before V3) | `tests/fixtures/v3/` |

**Non-interference [F]:**
- 16 scripted V1/V2 scenarios (both arms; read loops, failing edits, greps, tests, parse errors) produce identical turn
  logs to the pre-V3 commit: prompt hashes, output hashes, refusals, compaction counts and run summaries.
- The model clients send byte-identical requests when the new arguments are left out.

**Behaviour to note:**
- When a refusal pair is pruned, any V2 recovery note attached to that refusal's output leaves the agent-visible history
  with it.
- The note is not re-added elsewhere, because V3 adds no text.

## 12b. Revision 2: implementation status

**Implemented; no model run.**

| Piece | Where |
|---|---|
| `broken_key`; `LoopBreaker.broken_stuck`, `broken`, `parsed`, `broken_budget`; `prune_broken`; `turns_lost_to_loops(broken=True)`; summary fields | `harness/experiments/r3/loop_breaker.py` |
| `loop_broken` (on in `V3`), `broken_repeat_threshold` 1, `broken_streak_threshold` 2, `broken_resample_run_cap` 15; validation; dropped from V1/V2 records | `harness/experiments/r3/harness_version.py` |
| The broken trigger in the `parse_call(...) is None` branch; `_break_loop(..., broken=rule)`, which runs Step 1 only under its own cap; pruning on fallback; telemetry `trigger.kind` `broken` / `executed` | `harness/experiments/r3/loop.py` |
| Unit tests: config; whitespace-insensitive key; both rules, first-reply exemption, streak reset; pruning; V2 and switch-off unchanged; identical and in-a-row recoveries; fallback with pruning; separate cap | `tests/test_v3_broken_replies.py` |
| **Replay of the recorded V2 run** (Stage A's required check): the 60 replies of `p3-hidden-14__BASELINE_LSP__403` | `tests/fixtures/v3/p3_hidden_14_baseline_403_replies.json` |

**What the replay shows:**
- **When the samples keep failing too:** 5 triggers fall back after 3 samples each; the cap of 15 is then spent and
  later triggers take V2's path. The prompt holds at most 4 broken pairs, against more than 40 through V2.
- **When a sample parses:** every trigger is recovered when the cap allows. With the default cap of 15, 15 triggers
  recover.

**Non-interference [F]:**
- The V1/V2 golden logs are unchanged.
- 263 tests across every test file that uses the harness loop pass.
- With `loop_broken` off, V3 handles broken replies exactly as V2.

## 12c. Revision 3: implementation status

| Piece | Where |
|---|---|
| `V3.line_edit = False`; `with_line_edit(cfg, on)` (versions 2 and 3 only) | `harness/experiments/r3/harness_version.py` |
| `--line-edit on\|off` → the tool schema and the run's harness config, from one value | `harness/experiments/r3/runner.py` |
| A run's summary records `harness_config` when its config differs from its registered version | `harness/experiments/r3/loop.py` (`AgentRun._overridden`) |
| Masked samples record `tools_offered` (the raw client's rendered tool block); unmasked calls unchanged | `harness/experiments/r3/mistral_raw.py`, `loop.py` |
| Tests: config, tool lists without `edit_lines`, V3 run, Step 2's `last_edit_path` skip while read loops are still masked, V2 with `--line-edit off` recording its config, runner flag | `tests/test_v3_line_edit_off.py`; `tests/test_v3_loop_breaker.py` updated |
| Stage A Kaggle cell | `kaggle/r4_v3_stage_a_cell.py` |

**[F]** 269 tests across every test file that uses the harness loop pass, including the V1/V2 golden logs.

## 13. Review gates

1. **Approve this spec,** including the [Q] items below. Then implementation (section 12) plus unit tests, with no
   model runs.
2. **Approve Stage A** (12 runs). Report; stop.
3. **Approve Stage B** (90 runs). Go/no-go report; stop.

**Revision 2: decided and implemented:**
1. Thresholds: catch the **2nd identical** broken reply or the **3rd in a row** (1 / 2).
2. **Step 1 only** for broken triggers; no masking.
3. A separate cap of 15 samples.

**Open before Stage A:** whether V3 runs on top of V2 as-is, or with R1 trimmed. See `V2_RUN_REPORT.md`, addendum:
the regression traces mainly to R5's `edit_lines`, and R1 mainly prolongs loops.

**[Q] items: decided in revision 1** (see the header):
1. Threshold 3 (the 4th attempt is caught).
2. V3-S12 is a flag.
3. Stage B is BASELINE_LSP only, subject to the Stage A dual-read-mask check.
4. Temperatures 0.7, 0.85, 1.0, with r = 3.
