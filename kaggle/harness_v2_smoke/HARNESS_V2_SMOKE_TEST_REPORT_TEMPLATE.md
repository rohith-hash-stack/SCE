# PRISM Harness V2 smoke test: report

> **Template.** Every field is filled only from the returned `harness_v2_smoke.tar.gz`. A criterion with no evidence
> stays `—` (to be classified), never PASS. Classes: **PASS**, **FAIL**, **NOT EXERCISED** (the condition did not
> occur), **INCONCLUSIVE** (evidence insufficient). The A1–A13 definitions are those of
> `HARNESS_V2_SMOKE_TEST_PLAN.md`, section 8, unchanged.
>
> These smoke tests establish **no statistical effectiveness**, attribute no task resolution to any mechanism, and do
> **not** change the breadth study's **INCONCLUSIVE** verdict.

## 1. Executive summary

| Item | Value |
|---|---|
| Runs executed / complete | — / — (S1–S6; S7: —) |
| Unconditional criteria (A1, A2, A3, A9, A12, A13; A6 offered) | — |
| Conditional criteria FAIL | — |
| Overall smoke result | — (passes only if all unconditional PASS and no conditional FAIL) |

## 2. Execution environment (from `environment.json`, `smoke_status.json` checks)

| Item | Expected | Recorded | OK |
|---|---|---|---|
| commit | `6518539d443543fadc5f29716b86a0141149ffe7` | — | — |
| trees src / harness | `8948c741…` / `f8e5a629…` | — | — |
| task file / task list / answer keys | `b4e4f4f4…` / `ccd9641d…` / `4f732d6c…` | — | — |
| Python / uv | 3.12.13 / 0.13.10 | — | — |
| Ollama | 0.34.0 | — | — |
| model layers | model `c580819b…`, template `580f051b…`, params `e0daf17f…` | — | — |
| GPUs | 2 × T4 | — | — |
| flags, turn cap, budget | frozen flags + `--harness-version 2`; 60; 1,000,000 | — | — |
| pre-flight | exit 0 | — | — |

## 3. Runs (from `smoke_status.json`, `evidence/evidence_summary.md`)

| Run | Task | Arm | Seed | rc | Version | End | Turns | Tokens | Wall min | Python | Resolved (scorer) | Complete |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | bd-move-02 | BASELINE_LSP | 501 | | | | | | | | | |
| S2 | bd-move-02 | PRISM_GW_C | 501 | | | | | | | | | |
| S3 | bd-move-05 | BASELINE_LSP | 501 | | | | | | | | | |
| S4 | bd-move-05 | PRISM_GW_C | 501 | | | | | | | | | |
| S5 | bd-delete-07 | PRISM_GW_C | 501 | | | | | | | | | |
| S6 | bd-signature-07 | PRISM_GW_C | 501 | | | | | | | | | |
| S7 | bd-move-05 | BASELINE_LSP | 502 | | | | | | | | | |

## 4. Conditional S7 decision

S3 challenge: — · S4 challenge: — · S7 run: — (rule: only if both are `false`; a missing S3 or S4 log is undecidable,
so S7 is not run).

## 5. R4 repeat (from `r4_repeat/`)

| Field | Value |
|---|---|
| final patch sha / start tree / final tree OK | — / — / — |
| timed out (600 s) | — |
| running test named | — |
| stack (repository frames) | — |
| stderr kept (faulthandler dump present) | — |
| tree unchanged after tests | — |
| agent-visible text (head) | — |

The first R4 check (cloud container): V1 unchanged (PASS); the V2 pass did not hang (13 s). The diagnosis found the
hang intermittent (8 / 8 at 150 s, V2 included). If this repeat also does not time out, A12 stays **INCONCLUSIVE**.

## 6. A1–A13 acceptance matrix

| # | Criterion (plan section 8) | Unconditional? | Condition occurred? | Evidence (file / field) | Class |
|---|---|---|---|---|---|
| A1 | every run completes, files present, `harness_version: 2` | yes | — | `evidence.json` runs[].complete, harness_version | — |
| A2 | raw-template pre-flight passes, both arms | yes | — | `preflight.json`, checks.raw_preflight | — |
| A3 | BASELINE_LSP: no PRISM text; shared tool list equal | yes | — | runs[].isolation, prompt.v2_system_prompt_prism_terms, v2_native_tools | — |
| A4 | recovery note: only under its rule, ≤ 1 per episode, identical text across arms | conditional | — | r1.recovery_note_turns, recovery_summary | — |
| A5 | refusal consistency: no pointer to an absent answer; ≤ 1 re-show per episode | conditional | — | r1.old_wording_occurrences, max_reshows_of_one_answer | — |
| A6 | `edit_lines` offered (unconditional); calls parsed; wrong expected text refused with category, file unchanged | offered: yes | — | prompt.turn1_prompt_matches_v2, r5.edit_lines_rows, refused_but_files_changed | — |
| A7 | every refused edit has a category | conditional | — | r5.refused_without_category | — |
| A8 | gateway: "resolved place(s)"; possible listed separately with reasons; never counted; done blocking unchanged | wording: yes in gateway runs | — | r2_r7.* (limits: NOT EXERCISED by design) | — |
| A9 | R7: bd-delete-07 start places = exactly {`mysql.py:762` (definition), `mysql.py:767`, `doris.py:124`} (corrected before the runs; plan, "Correction to A9") | yes | — | S5 r2_r7.start_places | — |
| A10 | R3: challenge only after checks pass and a finding exists; once per set; neutral text; repeated done accepted | conditional | — | r3.challenges[] | — |
| A11 | no refusal-caused `stall` in PRISM_GW_C | conditional | — | r1.gateway_stall_on_refusal_turns | — |
| A12 | R4: running test named, stack, stderr kept; V1 unchanged | yes | — | r4_repeat/r4_repeat.json (+ the first check) | — |
| A13 | outputs isolated; repository clean; frozen hashes unchanged | yes | — | smoke_status.integrity, MANIFEST.json | — |

## 7. R1–R7 evidence at four levels (one row per mechanism and run where it applies)

| Mechanism | Run | 1 Triggered | 2 Correct | 3 Consumed (next ≤ 4 actions, described) | 4 Task resolved (scorer; not attributed) |
|---|---|---|---|---|---|
| R1 recovery note | S1, S2 | | | | |
| R1 refusal consistency | S1, S2 | | | | |
| R1 gateway stall | S2 | | | | |
| R2 resolved / possible | S5, S6 (S2) | | | | |
| R3 binding challenge | S3, S4 (S7) | | | | |
| R4 timeout diagnostics | R4 repeat | | | n/a (no agent) | n/a |
| R5 edit feedback / `edit_lines` | all | | | | |
| R7 reference discovery | S5 | | | | |

Rules: triggered ≠ correct ≠ consumed. "Consumed" is described from the logged next actions, never inferred from the
outcome.

## 8. L1–L4 (from `evidence/guidance_metrics.json`)

| Run | L1 | L2 | L3 | L4 | Notes |
|---|---|---|---|---|---|
| | | | | | |

## 9. BASELINE_LSP fairness and isolation

- turn-1 system prompt exact (V2) and PRISM-free: —
- hits in replies, output heads, gate messages and gateway records: —
- PRISM tools called: —
- `run_shell` git history (fairness): —

Scope: everything the log holds (output heads are 300 characters).

## 10. Infrastructure and execution issues

— (`smoke_status.json` problems, rc ≠ 0, skipped runs, incomplete runs, files removed for secrets)

## 11. Untested behaviours and limitations

- R2 known limits: NOT EXERCISED by design (no breadth task has one).
- R2 reason "defined only in subclasses": not present in the selected tasks.
- Partial logs (300-character output heads; no full prompts after turn 1).
- One run per condition; temperature 0.2.
- —

## 12. Recommendations for a separate controlled-study design

—

## 13. Integrity verification

| Check | Result |
|---|---|
| HEAD = approved commit | — |
| `git status --porcelain` | — |
| new or ignored files in `reports/`, `harness/experiments/r4/breadth/` | — |
| task file / task list / answer-key tree frozen | — |
| files removed for secrets (manifest) | — |
| archive manifest complete | — |
