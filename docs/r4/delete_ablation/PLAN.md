# Delete ablation: PRISM_GW_P against BASELINE_LSP (pre-registered)

This is a small, targeted study of the Delete packet (D1–D3) on the 7 Delete tasks only. Its question:

> Does giving the agent the deleted code, what that code used, and existing same-name helpers early, plus a source-diff note on test timeouts, close the Delete gap that the confirmation study found?

The confirmation study is that gap's source: PRISM_GW_N solved 13/21 Delete runs against BASELINE_LSP's 15/21 (`docs/r4/confirm/REPORT.md`, `QUALITY_AND_DELETE_AUDIT.md`).

This plan, `plan.json` and `analysis.py` are committed before any run. The confirmation study's record is not touched:
- `reports/r4/confirm_shard1..6/`
- `docs/r4/confirm/REPORT.md`
- `docs/r4/confirm/QUALITY_AND_DELETE_AUDIT.md`

## 1. Arms

| Arm | What it is |
|---|---|
| **BASELINE_LSP** | Unchanged. |
| **PRISM_GW_P** | PRISM_GW_N (F1–F5) with `Gateway.delete_packet` on (`runner.delete_packet_gateway`). |

**PRISM_GW_P's prompt, system prompt and tool definitions are byte-identical to PRISM_GW_N's.** This was checked: the raw-template pre-flight cases and `system_prompt`/`native_tools` give the same output. The two arms differ only in what the gateway adds to tool answers:
- **D1, deletion packet.** Fires once, on whichever comes first:
  - the first applied edit that changes a line holding one of PRISM's confirmed uses of the target (not its definition, an import or an export);
  - the edit that removes the target from its file.

  It contains the target's full pre-edit code (up to 200 lines), what that code used (imports, constants, same-file helpers, and callees PRISM's graph resolved), and the agent's own non-test edits so far.
- **D2, same-name helpers.** In the same note: other functions or methods in the repository with the target's bare name, from PRISM's symbol index, with test files left out.
- **D3, timeout warning.** A `run_tests` answer that says the run was stopped (a timeout) after source files changed gets the changed source ranges and the hint that a hang points to changed source behaviour.

Offline verification is in `docs/r4/confirm/DELETE_PACKET_OFFLINE_VERIFY.md`, including the early-trigger addendum.

## 2. Code

- **Pinned commit:** `aa300ac0` (`aa300ac04fdfdaab53a44b80ef9585e0c42069ec`), at these trees:
  - src `e42685ce4aa8aa5ab896e5fcd4b99f8335f0ace4`
  - harness `3c147bb2a2aca033a3f94b140405f4ca5b41cfe8`
- **What the Kaggle cell checks out:** the plan commit, whose `src` and `harness` trees are those. The cell checks them.
- **What is otherwise unchanged from the confirmation study's cell:** harness version 3, the model and its layers, Ollama 0.34.0 and its environment, 2 × T4, Python 3.12.13 / uv 0.13.10, the tokenizer, `tasks_v4.json` (file and task list sha-checked), the flags (`--ledger --phase1 --raw-tools --feedback --guards --edit-fix --gateway-families --record-final`), turn cap 60, budget 1,000,000 tokens, the raw-template pre-flight, one process per run, checkpoint pushes and the shard health check.

## 3. Runs

**Tasks:** the 7 Delete tasks of `tasks_v4.json`: bd-delete-01, 03, 04, 05, 06, 08 and 10. bd-delete-07 stays excluded (`docs/r4/TASK_FLAGS.md`).

**Seeds:** 904, 905 and 906, the confirmation study's seeds, on purpose. Each PRISM_GW_P run sits on the same (task, seed) cell as a confirmation PRISM_GW_N run. That comparison is a reference (§5.2), not the primary contrast: it was a different session and pin, and GPU sampling is not bit-for-bit reproducible.

**Arms:** BASELINE_LSP is re-run in the same sessions, as the concurrent control.

**Total:** 7 × 3 × 2 = **42 runs**.

**Blocks:** a block is one (task, seed) cell. Both arms run back to back in one session, and the arm order alternates.

**Shards:** 2 shards of whole blocks, from `make_plan.py`:

| Shard | Blocks | Runs | Expected hours | Cells |
|---|---|---|---|---|
| 1 | 10 | 20 | ≈ 4.7 | 03/906, 04/906, 05/905, 05/906, 06/904, 06/905, 06/906, 08/905, 10/904, 10/906 |
| 2 | 11 | 22 | ≈ 4.6 | 01/904, 01/905, 01/906, 03/904, 03/905, 04/904, 04/905, 05/904, 08/904, 08/906, 10/905 |

- **Why not 21 and 21:** 21 blocks cannot split into two shards of 21 runs without splitting a block across sessions. Keeping each block's two arms in one session matters more than equal counts.
- **How the hours were estimated:** blocks were assigned greedily, longest first, by the confirmation study's own run times on the same cells (BASELINE_LSP plus PRISM_GW_N, the closest proxy for PRISM_GW_P). The estimates exclude the session's set-up (about 20–30 minutes: model pull, environments, pre-flight).
- **Why longer than 3.5 hours:** the confirmation study's Delete runs took 9.0 minutes (BASELINE_LSP) and 17.4 minutes (PRISM_GW_N) on average, so about 4.5–5 hours per shard is the realistic figure. That is well inside Kaggle's 12-hour session.

**Files:**
- `plan.json` sha256: `d63a1f23ffb05533017945dba3333e7f16d6954f7578b9d733bf3bc3477c5859`
- results: `reports/r4/delete_ablation_shard1/` and `reports/r4/delete_ablation_shard2/`
- one Kaggle session per shard (`kaggle/r4_delete_ablation_cell.py`, `SHARD_ID` = 1 or 2). The shards are independent and can run in parallel.

## 4. Counting

The breadth study's rule (`breadth/counting.py`):
- every planned run counts once, at its last permitted attempt (the first start plus one re-run);
- `error` or missing = not resolved;
- outcome `score.resolved`.

## 5. Analysis (`analysis.py`, frozen)

### 5.1 Decision, on the 21 cells

- R_P = PRISM_GW_P's resolved runs (of 21).
- R_B = BASELINE_LSP's resolved runs (of 21).
- R_N = 13: the confirmation study's PRISM_GW_N on the same 21 cells (fixed).

| Verdict | When | What it means |
|---|---|---|
| **CARRY FORWARD** | R_P ≥ R_B **and** R_P ≥ 15 (R_N + 2) | PRISM_GW_P goes into the next broad (all-family) study as the treatment arm. |
| **DROP** | R_P ≤ 12 (below PRISM_GW_N on the same cells) | The packet is removed from the next study. |
| **UNCLEAR** | otherwise | Reported with the mechanism figures (§5.2); the next step is the user's. |
| **NO VERDICT** | an integrity or health condition fails (§5.3) | — |

**Why these rules and not a significance test:** with 7 tasks, no test has useful power. Their CI is reported beside the decision, never in it.

**The deliberate bar:** carrying forward needs PRISM_GW_P to at least match the concurrent baseline and to beat PRISM_GW_N's Delete result by 2 runs. That corresponds to closing the bd-delete-05 / bd-delete-08 gap the audit traced.

### 5.2 Beside the decision (descriptive)

- **The breadth rule's estimate:** the mean over the 7 tasks of d_t (PRISM_GW_P's minus BASELINE_LSP's resolved share, deduplicated by identical transcripts), with a 95% bootstrap CI and the GO / NO-GO / INCONCLUSIVE verdict; also undeduplicated.
- **The cell table:** each (task, seed) with this study's two arms and the confirmation study's BASELINE_LSP and PRISM_GW_N.
- **The mechanism, per PRISM_GW_P run:**
  - whether the packet fired, its trigger (call site or deletion) and turn;
  - whether it came no later than the first source edit;
  - test timeouts and D3 notes.
- **The rest:**
  - endings, mean turns and tokens per turn per arm;
  - the cause of each unresolved run (`docs/r4/quality_comparison/compare.py`).
- **Failure classes:** the classes of `QUALITY_AND_DELETE_AUDIT.md` (missed caller, wrong replacement, test edits, turn cap) for every unresolved Delete run, written up by hand in the report.

### 5.3 Integrity and health (checked before the verdict)

- **Plan:** the plan's sha256 is the one above.
- **Shards:** both shards' `progress.json` name the same code commit and config sha. That commit's `src` and `harness` trees are the pinned ones.
- **Health:** both shards passed the shard health check (infrastructure deaths ≤ 2, parse errors < 2%).

## 6. What this study does not answer

- **Other families:** whether PRISM_GW_P keeps PRISM_GW_N's results on Rename, Move and Signature tasks. By construction, D1 and D2 fire only on Delete tasks; D3 fires on any family, but only on a test timeout after source edits. In the offline replay of all 90 confirmation PRISM_GW_N runs, no non-Delete run received any of the three notes, so their prompts were unchanged. A CARRY FORWARD verdict leads to an all-family study, which is where that is measured.
- **Which part helped:** whether a gain comes from D1, D2 or D3. The study tests the three together. The mechanism figures show which ones fired.
