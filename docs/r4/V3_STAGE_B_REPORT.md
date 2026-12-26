# V3 Stage B (screen): BASELINE_LSP, {V2, V3S1, V3S12}, `edit_lines` off

**Status:** complete. 90/90 runs scored (89 on pin 1, 1 re-run on pin 2, below). Analysis:
`docs/r4/v3_stage_b/go_no_go.py` → `docs/r4/v3_stage_b/go_no_go.json`. Read-only; it reruns in a few seconds.

## Verdict (spec §10): **V3-S1 STOP-AND-REVIEW; Step 2 not kept**

The rule:
- G-1 and G-2 pass: loops break.
- G-4 and G-5 fail: the freed turns are largely spent elsewhere, the type-A outcome of §11.

So V3 is **not** eligible as the fourth arm until the review below is decided.

| # | Criterion (V3-S1 vs V2, 30 pairs) | Result | Threshold | Pass |
|---|---|---|---|---|
| G-1 | Refused-repeat turns per run | 10.03 → 2.27: **77% lower**, 90% CI [67%, 87%] | ≥ 50%, CI excludes 0 | **yes** |
| G-2 | Turns lost to loops per run | 9.13 → 1.60: **82% lower**, CI [64%, 92%] | ≥ 40% | **yes** |
| G-3 | Productive recoveries ÷ Step 1 recoveries | 37/39 = 0.95 | ≥ 0.50 | yes |
| G-4 | Recycled-waste share of recoveries | 30/39 = **0.77** | ≤ 0.35 | **no** |
| G-5 | Applied edits per run; runs with an answer-key conversion | 14.53 → 14.70 (CI [−2.0, +2.2]); **3 runs** | V3 ≥ V2; ≥ 4 runs | **no** (by 1 run, on a proxy) |
| G-6 | Resolution; turn-cap rate (descriptive) | 13/30 → 17/30 (+0.13, CI [−0.03, +0.30]); cap 0.60 → 0.50 | ≥ −0.05; cap ≤ +0.10 | yes |
| G-7 | Overhead | median extra samples 0 (20 of 30 runs never triggered; max 26). In the 10 triggered runs: median 6.9% extra tokens, 3.0% extra time | ≤ 15 / 15% / 20%, caps | yes |
| G-8 | Re-sample parse failures; `edit_broke_syntax` per run | 1/75 = 1.3%; +0.03 per run | ≤ 30%; ≤ +0.5 | yes |
| G-9 | Broken replies | gate not applicable (runs with a broken streak ≥ 3: V2 1, V3-S1 0). The 1 live broken trigger (bd-move-02 601, turn 32) recovered at Step 1 on the first sample | – | yes |

**Notes on the criteria:**
- **Fallbacks:** 4 in V3-S1, and V2's rule refused all 4. Predictor precision is 1.0 (§9.3.4 asks for ≥ 0.95).
- **G-3 is loose:** any output not seen before in the run counts as productive, so 0.95 says little. Error outputs and
  refused turns are excluded.
- **G-5's conversion is a proxy:** an applied edit whose `old` text contains a line the answer key removes, within the
  accepted turn and the next 4. The start trees were not rebuilt. The proxy can miss conversions that rewrite those
  lines indirectly, so 3 versus the threshold of 4 is not a decisive margin.

### Is the loop reduction the mechanism, or chance? (a finding about the setup)

**The seed does not pair trajectories.**
- In every V2/V3-S1 pair, the two runs send the same prompt at turns 1–18 (same `prompt_sha`) and get a different
  reply, before any trigger.
- V3-S1 and V3-S12 also diverge mid-run (turns 9–59) without a trigger.
- So Ollama's sampling on this setup is **not reproducible from run to run** with the same seed and prompt. The spec
  assumed it was (§11, "seed determinism").
- A likely cause is that the prompt-cache state differs between runs: V2 starts after a different task's run, the V3
  arms after a run of the same task. This was not tested.
- **Consequence:** a (task, seed) pair is two independent draws of the same task, not a counterfactual. The task-
  clustered bootstrap is the right uncertainty measure. Per-run differences, and the per-pair changes in resolution,
  cannot be attributed to V3.

**The loop effect survives this.**
- Whether a run starts looping is about equally likely in every arm: 17 runs (V2), 18 (V3-S1) and 18 (V3-S12) have at
  least one refusal.
- What changes is how long a loop lasts:
  - refusals per looping run fall from **17.7 to 3.8**;
  - runs with ≥ 5 refusals fall from 13 to 4;
  - the most refusals in any single run falls from 37 to 13.
- That is the mechanism's own effect: in V3, any 4th identical call triggers, so a long refusal streak cannot form.

**Resolution (+4 runs) and failed edits are not attributable.**
- **Resolution:** the gains are p3-hidden-05 ×2, p3-hidden-10 ×2 and bd-delete-08 601; the loss is bd-signature-07
  601. In 2 of the 5 gains (p3-hidden-05 602, p3-hidden-10 602), V3-S1 never triggered.
- **Failed edits** went from 71 to 138 in total (V3-S12: 121). Most of the increase is in runs where V3-S1 never
  triggered (p3-hidden-14 601, p3-hidden-07 601, bd-move-02 602, p3-hidden-12 601), so it is run-to-run variation too.

### Why G-4 fails: what follows a Step 1 recovery

Of V3-S1's 39 accepted re-samples, only **9 were clean** for 3 turns. In the other 30:

| What followed | Count |
|---|---|
| another trigger within 3 turns | 25 |
| a V2 refusal within 3 turns | 21 |
| **a return to the exact stuck call** within 3 turns | 15 |
| the accepted call was itself a failed edit, or a failed edit followed | 9 |

A recovery can fall in several rows.

The recoveries are concentrated:
- bd-delete-08 has 15 of the 39 and bd-delete-07 has 8;
- these are the type-A tasks, where the agent reads the place but does not know the replacement.

The re-sample breaks the repeat for one turn, and the model returns to the stuck key or one next to it. Under V3,
those returns cost few turns: refusals per looping run are 3.8. But they are not progress.

### Step 2 (V3-S12 vs V3-S1): **not kept**

| Condition | Result | Threshold |
|---|---|---|
| Step 2 recovers triggers where Step 1 failed | **0 of 2** (Step 2 was reached twice in 30 runs) | ≥ 30% |
| Mask violations | 1 of 2 masked samples | ≤ 20% |
| No worse on G-5, G-6, G-8 | resolution equal (17/30 each); turn-cap rate +0.10 (CI [+0.03, +0.20]) | no worse |

- Step 1 recovered 59 of 61 V3-S12 triggers, so Step 2 hardly ran. By the rule, V3 = V3-S1.
- The dual-mask question (Stage A) remains untested live.

## Decision (2026-12-07, the user): option (a)

- **V3-S1 is accepted as a loop limiter only**, with no resolution claim. It is eligible as the conditional fourth arm,
  subject to G2 approval.
- **Step 2 is dropped permanently.**
- **The spec's §11 seed-determinism assumption is struck.**
- **`bd-signature-07` is flagged** (`docs/r4/TASK_FLAGS.md`).
  - Correction to an earlier statement in this session: its 11 "remaining" calls are **9** unrelated `session.error`
    calls in `noxfile.py`, which are the answer-key defect, plus **2** real `collector.error` places PRISM never listed
    (untyped receiver; `OFFLINE_CONSUMPTION_AUDIT.md`).
  - So the task is defective, and PRISM also had a genuine gap on it.

## The review options as they were put (kept for the record)

**What the data show:**
- The mechanism does what it was built to do. It caps loops, cuts the turns lost to them by ~80%, and costs little.
- It does not turn the freed turns into answer-key progress on the type-A tasks: 77% of recoveries are recycled.
- Resolution is +4/30, but on this setup that cannot be separated from run-to-run variation.

**Options:**

**(a) Accept V3-S1 as a loop limiter only.**
- Pre-register that its benefit is budget (turns and tokens), with no resolution claim.
- It becomes the fourth arm (subject to G2 approval), and G-4/G-5 are reported as known limits.

**(b) Revise once and re-screen** (a new Stage B on the same 15 tasks, about 60 runs: V2 + the revision). The aim is
to target the recycling directly. Two candidate revisions, each new agent-visible behaviour that needs a spec revision:
- **Per-key escalation:** a stuck key that comes back within 3 turns of a recovery goes straight to Step 2 with the
  key's tool masked, instead of to Step 1 again.
- **A short ban:** the recovered key is withheld for N turns.

**(c) Stop V3.** Keep V2 (with `edit_lines` off, per Stage A's decision) as the harness for the main study.

**The non-determinism finding** applies whichever option is chosen. The main study's seed pairing will not give
matched trajectories. Its analysis should treat (task, seed) cells as independent draws, which is the current
breadth practice. The spec's §11 determinism assumption should be struck.

**Recommendation: (a).**
- G-1 and G-2 are passed by a wide margin, and the mechanism is cheap.
- (b)'s revisions target type-A loops, which §11 already names as a capability limit. Another screen is unlikely to
  turn them into edits.

## Provenance: code pins

| Pin | Commit | Trees | Used for |
|---|---|---|---|
| **1 (main)** | `2e2acc938963533a6b61b74a1ad5578ed8fd41a4` | src `8948c741…`, harness `9bff1c46…` | every Stage B run, except the re-runs below. It is Stage A's pin, used by `kaggle/r4_v3_stage_b_cell.py` |
| **2 (crash fix)** | `db99091810f4b0e71ef14aa237e4a9f0c02f6a02` | src `8948c741…` (unchanged), harness `03118c3c…` | only the runs that crashed on pin 1 with the `find_references` position bug, re-run in one pass once shards 2, 4 and 5 finish |

**Code diff, pin 1 → pin 2:** `git diff --stat 2e2acc93 db990918 -- src harness`

```
 harness/experiments/r3/lsp_tools.py | 20 +++++++++++++++++---
 1 file changed, 17 insertions(+), 3 deletions(-)
```

The diff is limited to the `lsp_tools.py` guard (commit "lsp_tools: a bad find_references position is a tool error,
not a crash"):
- a column outside the line, or a line outside the file, given to BASELINE_LSP's `find_references`, now raises the
  tool's ordinary `LspError`;
- so does any `ValueError` from jedi's position check (`goto`, `get_references`);
- the agent then sees `error: ...` instead of the run crashing.

**Why it cannot change a completed run:** before the fix, every such position crashed its run outright. A run that
completed on pin 1 never reached this code path with a bad position. Unit tests are in `tests/test_hidden_tasks.py`.

## Crashed runs on pin 1

| Shard | Arm | Run | Cause |
|---|---|---|---|
| 1 | V2 | `p3-hidden-05__BASELINE_LSP__601` | turn 2: `find_references` on `src/fastmcp/server/transforms/__init__.py:68:0`. Column 0 became jedi column -1, and jedi's `ValueError` was uncaught. The V3S1 and V3S12 runs of the same block completed |

All five shards were checked after they finished, in `pilot_runs.jsonl` (`rc != 0`), `*.error.json` and the block
logs (tracebacks):

| Shard | Runs scored on pin 1 | Crashed |
|---|---|---|
| 1 | 17/18 | 1 (above) |
| 2 | 18/18 | 0 |
| 3 | 18/18 | 0 |
| 4 | 18/18 | 0 |
| 5 | 18/18 | 0 |

**The re-run on pin 2.** This is the one run in the table above. It is run by `kaggle/r4_v3_stage_b_cleanup_cell.py`,
a copy of the Stage B cell with these differences:
- pinned to pin 2;
- `RERUNS = [("p3-hidden-05", 601, "V2")]`;
- it runs only those runs, and stops unless the shard's other 17 runs are already scored and the re-run's pin-1
  attempt left an error record and no loop summary.

What it leaves behind:
- **Earlier attempt:** the runner's attempts rule (`r3/attempts.py`) moves the pin-1 attempt's `.jsonl` and
  `.error.json` to `V2/attempts/p3-hidden-05__BASELINE_LSP__601.1/`. They are kept, not deleted, and the run starts
  fresh.
- **Results:** they go into shard 1's own folder.
- **`pilot_runs.jsonl`:** it keeps the pin-1 line (`rc 1`) and gains a new line with `"code": "db990918…"`. The
  analysis uses each run's last line.
- **`rerun_pin2.json`:** records the re-run, its pin and the kept attempt.
- **`progress.json`:** `code` stays pin 1. It adds `code_reruns: {pin 2: [the run]}`, and the shard's own config sha
  (`main_config_sha256`) next to the re-run's.
- **Health logs:** shard 1's per-config logs are written once it has all 18 runs.

The block of this run (p3-hidden-05, seed 601) then has V2 on pin 2 and V3S1/V3S12 on pin 1. The two pins differ only
in the guard, which none of the three runs could reach without crashing. So the paired comparison is unaffected.

**The re-run's result:** done on 2026-12-07 (`rerun_pin2.json`).
- It scored, reaching the turn cap, with 0 parse errors.
- Its pin-1 attempt is kept in `V2/attempts/p3-hidden-05__BASELINE_LSP__601.1/`.
- It called `find_references` twice. One of those calls returned the new position error instead of crashing, so the
  guard was exercised live.
- Shard 1's health logs: 0 infrastructure deaths; parse-error rates 0 / 0.83% / 0 (V2 / V3S1 / V3S12).
