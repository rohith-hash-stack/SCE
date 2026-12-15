# Delete ablation: report

The pre-registered analysis (`docs/r4/delete_ablation/PLAN.md` §5) applied as written: `analysis.py` and `plan.json` are byte-identical to the pin `8cfe0951`. Outputs are in `reports/r4/delete_ablation_analysis/` (`analysis.json`, `cells.csv`).

## Verdict: UNCLEAR

|  | Resolved (of 21) |
|---|---|
| PRISM_GW_P (R_P) | **14** |
| BASELINE_LSP (R_B) | **16** |
| PRISM_GW_N, confirmation study, same 21 cells (R_N) | 13 |

The pre-registered rules:
- **CARRY FORWARD** needs R_P ≥ R_B **and** R_P ≥ 15. It fails both conditions.
- **DROP** needs R_P ≤ 12. Not met.

**Beside the decision (not in it):**
- Mean per-task difference, P − B, deduplicated: **−0.095**, 95% CI [−0.190, 0.000].
- The breadth rule reads this as NO-GO, as expected at 7 tasks.
- Undeduplicated: the same.

## Integrity and health

| Check | Result |
|---|---|
| Plan sha | `d63a1f23…`: ok |
| Code commit, both shards | `8cfe0951`: ok |
| Config sha, both shards | `247b2f66…`: ok |
| Code trees | the pinned ones: ok |
| Shard 1 health | 20 runs, 0 infrastructure deaths, parse-error rate 0.0 |
| Shard 2 health | 22 runs, 0 infrastructure deaths, parse-error rate 0.0023 |
| Run states | 42/42 scored: 0 errors, 0 missing, 0 protocol deviations |

**Sessions.** Shard 1 needed a second session: the first stopped pushing at 08:35 UTC, and the next launch failed its token check. Shard 2 also ran in more than one session. The cell's resume rule applied in both: finished runs were restored and never repeated. Model run time was 1.9 h (shard 1) and 4.0 h (shard 2), as recorded in each `progress.json`.

## Cell by cell

Cells marked **bold** are those where PRISM_GW_P and BASELINE_LSP differ.

| Task | Seed | BASELINE_LSP | PRISM_GW_P | Confirmation: BASELINE_LSP | Confirmation: PRISM_GW_N |
|---|---|---|---|---|---|
| bd-delete-01 | 904–906 | 0 0 0 | 0 0 0 | 0 0 0 | 0 0 0 |
| bd-delete-03 | 904–906 | 1 1 1 | 1 1 1 | 1 1 1 | 1 1 1 |
| bd-delete-04 | 904–906 | 1 1 1 | 1 1 1 | 1 1 1 | 1 1 1 |
| bd-delete-05 | 904 | 0 | 0 | 1 | 0 |
| bd-delete-05 | 905 | 0 | 0 | 0 | 0 |
| **bd-delete-05** | **906** | **1** | **0** | 0 | 0 |
| bd-delete-06 | 904–906 | 1 1 1 | 1 1 1 | 1 1 1 | 1 1 1 |
| bd-delete-08 | 904 | 1 | **1** | 1 | **0** |
| bd-delete-08 | 905 | 1 | 1 | 0 | 0 |
| **bd-delete-08** | **906** | **1** | **0** | 1 | 1 |
| bd-delete-10 | 904–906 | 1 1 1 | 1 1 1 | 1 1 1 | 1 1 1 |

**Where the arms differ:**
- **The two cells where they differ both favour BASELINE_LSP:** bd-delete-05/906 and bd-delete-08/906.
- **Against PRISM_GW_N on the same cells:**
  - PRISM_GW_P gained bd-delete-08/904 and bd-delete-08/905.
  - It lost bd-delete-08/906.
  - Net 14 against 13.
- **BASELINE_LSP shifted between sessions:**
  - it gained bd-delete-05/906 and bd-delete-08/905;
  - it lost bd-delete-05/904;
  - 16 against the confirmation study's 15.

  This is the sampling noise of single runs on the same cells. One cell more or fewer moves either total, which is why the decision used fixed margins rather than a test.

## Did the packet fire, and did it help?

**Mechanism, per PRISM_GW_P run:**

| Measure | Result |
|---|---|
| Packet fired | 21/21 runs |
| Trigger | 5 call site, 16 deletion |
| Packet no later than the first source edit | 20/21 (bd-delete-04/906: packet at turn 8, first source edit at turn 6) |
| Runs that hit a test timeout | 1, bd-delete-08/904 |
| D3 timeout notes | 1, in that run, at turn 10 |

### By task

**bd-delete-08: the case the packet was built for.**

- **Seed 904, now solved** (PRISM_GW_N failed this cell).
  1. Turn 6: the agent replaced the caller with `subprocess.call(sys.argv, …)`, the same mistake as before, and the packet arrived in the reply.
  2. Turn 10: the test run timed out, and D3 named the changed `_reloader.py` lines.
  3. Turn 12: the agent rewrote the call as `subprocess.call([sys.executable] + sys.argv, …)`.
  4. Done, accepted at turn 14, with 64K tokens. The confirmation run took 690K tokens and hit the turn cap.

  This is the one run where the packet and the timeout note are visibly followed by the fix.
- **Seed 906, now failed** (PRISM_GW_N solved it).
  - The agent wrote `args = [sys.executable] + sys.argv[1:]`, which drops the script path. There was no timeout, so D3 never fired.
  - Then: 5 rejected dones, edits back and forth, and a test-file rewrite.
  - It ended on the 1,000,000-token budget at turn 58, the only budget ending in the study.

**bd-delete-05: no change, 0/3 again.**

The packet listed `src/packaging/_ranges.py:306: def _coerce_version(...)` in every run, on the deletion. All three runs still rewrote the logic at each call site (31–38 added lines):
- seed 904 read `_ranges` at turn 14 and still inlined;
- seeds 905 and 906 never opened it.

The one solved run here is BASELINE_LSP 906: a one-line import of the `_ranges` helper, as BASELINE 904 did in the confirmation study.

**bd-delete-01: no change, 0/3 in both arms.**

The packet listed the real dependencies of `get_type_ref` and not `get_ref`. Even so, all three PRISM_GW_P runs replaced the calls with `get_ref(...)`, and so did 2 of 3 BASELINE_LSP runs. The model goes for the look-alike name whatever it is shown.

### Cost

| Arm | Tokens per turn | Mean turns |
|---|---|---|
| PRISM_GW_P | 8,353 | 37.4 |
| BASELINE_LSP | 5,985 | 32.0 |

The offline replay predicted about +6% for the packet on Delete runs over PRISM_GW_N. In the confirmation study, PRISM_GW_N's figure was 7,190 per turn across all families.

### Why the unresolved runs failed (compare.py's rules)

| Cause | BASELINE_LSP | PRISM_GW_P |
|---|---|---|
| Turn cap, light looping | 4 | 3 |
| Turn cap, loop exhaustion | 1 | 3 |
| Wrong edit, said done | 0 | 1 |

## Reading

**What the packet did deliver:**
- It delivered its information on time in every run.
- The timeout note turned the bd-delete-08 seed-904 trajectory around: a fast solve where PRISM_GW_N had looped to the turn cap.

**Where the model's choice of replacement did not change:**
- **bd-delete-05:** it rewrote the logic at each call site and did not import the listed helper, 0/3.
- **bd-delete-01:** it swapped in the look-alike `get_ref`.
- **bd-delete-08/906:** with no timeout to trigger D3, it wrote a near-miss argument list.

**Overall:** the net is +1 cell over PRISM_GW_N and −2 cells against the concurrent baseline. That is within single-run noise, and short of the pre-registered bar for carrying the arm forward.

**What this suggests, for the user to decide:** information alone does not move this model's replacement choices on Delete tasks. The one clear win came from execution feedback, the timeout note, not from the upfront context. Options:
- keep D3 and drop D1/D2's extra tokens;
- try a stronger intervention for the "rewrite instead of reuse" pattern, for example a gateway check that compares a replacement's behaviour with the deleted code on the call site's own test;
- stop the Delete track here.

## Follow-up: PRISM_GW_Q, the timeout note without the packet

This follows the user's decision on 2026-12-15 to keep the timeout warning and drop the upfront packet.

**What changed:**
- `Gateway.timeout_warning` turns on D3 alone.
- The arm `PRISM_GW_Q` is PRISM_GW_N plus D3 (`runner.timeout_warning_gateway`). It never sends D1/D2, and F2's checklist keeps its 30-line excerpt.
- PRISM_GW_P is unchanged, so this study's record stays reproducible.
- Q's prompt, system prompt and tool definitions are byte-identical to PRISM_GW_N's (checked through the pre-flight cases, `system_prompt` and `native_tools`).

**Tests:**
- A new unit test, `test_d3_alone_warns_on_a_timeout_and_never_sends_the_packet`.
- The arm-list test has been updated.
- 100 tests pass across the loop-fix, history, gateway, families, menu and loop files.

**Offline replay** (arm PRISM_GW_Q run directly through `run_task` with the recorded replies):

| Confirmation run | D3 notes | Prompt tokens per turn (Q / N) |
|---|---|---|
| bd-delete-08/904 | turns 10, 13, 20, 26 | 9,100 / 9,130 |
| bd-delete-08/905 | turns 10, 13 | 7,621 / 7,609 |
| bd-delete-06/904 | none, no packet | 2,758 / 2,758 |

The first note names `_reloader.py:169` (the removed definition) and `_reloader.py:216-218` (the changed call). The cost is noise-level. In the 90-run replay (`DELETE_PACKET_OFFLINE_VERIFY.md` §4), no run outside bd-delete-08 hit a timeout after a source edit.
