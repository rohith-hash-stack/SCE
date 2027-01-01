# Arm T (`PRISM_GW_T`): `T_switch` vs `T_combined`, the choice, and what T turns on

No model, embeddings, Kaggle or GPU hours were used. The frozen R4 records are untouched. Arms R and S are unchanged:
T is a new arm name, and every switch it adds is off for the other arms.

## Summary

| Question | Answer |
|---|---|
| 4K recall on the 31 traceback tasks | **`T_combined` 0.965**, BM25 + traceback terms 0.922, `T_switch` 0.890, the slice alone 0.484 |
| Paired, per task (4K recall) | `T_combined` vs `T_switch`: **5 better, 0 worse**, 26 tied. `T_combined` vs BM25 + traceback: 2 better, 0 worse |
| The choice | **`T_combined`**, with the slice caps fixed before the run: 3 definitions, 30 lines each, 1,000 tokens |
| Sensitivity (60 cap settings) | 4K recall 0.954–0.965 for every setting where a slice definition fits; 0.922 (= no slice) for the 5 settings where none fits (60 lines under 500 tokens). No setting falls below BM25 + traceback |
| W2 (the 85 unused set-up definitions) | **Lazy in R, S and T**, before and after an edit: contracts, hierarchy/flow analysis, distance engine, metamodel and tagger all run 0 times. Control (Q's eager set-up): each runs once per rebuild, 10.3 s for one edit on werkzeug |
| T vs S's Phase 2 features | **All off in T**, as is the external-decorator fallback (it is wired into no arm). Table below |

## 1. The two candidates

Both build the packet the agent sees after a failing `run_tests` with a traceback. Both work within 4,000 tokens
(harness tokenizer, headers included). Neither uses a model.

| Candidate | The packet |
|---|---|
| `T_switch` | The traceback replaces BM25. This is Phase 2.5's BM25-seeded S (`hybrid.py` `seeded`): PRISM's backward slice from the traceback, fused (RRF) with BM25's definitions for the task, whole definitions up to 60 lines |
| `T_combined` | BM25's best chunk per file, with the traceback's identifiers added to the query. **Before it**, a tightly capped slice: the first 3 slice definitions (each in a new file), cut to 30 lines, within 1,000 tokens. BM25 fills the remaining budget, skipping files the slice already shows |

`T_switch_slice_only` (the slice alone) is reported as context.

**Pre-registration.** The caps (3 / 30 / 1,000) and the selection rule were committed in the code before the run:

- `retrieval_packet.SLICE_DEFS`, `SLICE_LINES` and `SLICE_CAP`;
- the rule: the higher mean 4K recall wins; on a tie, `T_combined`, since it keeps BM25's coverage.

The 60-setting grid (k ∈ {1, 2, 3, 5, 8}, lines ∈ {15, 30, 60}, cap ∈ {500, 1,000, 1,500, 2,000}) is a sensitivity
check. It was not used to choose.

**Instances:** the benchmark's bug-fix tasks with a real failing traceback (`tracebacks.jsonl`): **31**, from 13
repositories, with no pydantic-ai task among them. Gold and candidate filter are `prism_bench.gold_and_filter`
(non-test files), unchanged.

## 2. Results

| System | @1 | @3 | @5 | @10 | **within 4K** | tokens (mean) |
|---|---|---|---|---|---|---|
| BM25 + traceback terms (`bm25_tb`) | 0.460 | 0.699 | 0.831 | 0.911 | 0.922 | 3,910 |
| **`T_combined`** (3 / 30 / 1,000) | 0.449 | 0.691 | 0.831 | **0.944** | **0.965** | 3,870 |
| `T_switch` (BM25-seeded S) | **0.465** | **0.750** | **0.879** | 0.914 | 0.890 | 3,981 |
| `T_switch_slice_only` | 0.315 | 0.403 | 0.452 | 0.484 | 0.484 | 2,167 |

`bm25_tb` reproduces Phase 2.5's attribution check exactly (0.922 within 4K; 0.831 at 5). `T_switch` reproduces
Phase 2.5's seeded system (0.890; 0.879 at 5).

**Where the systems differ (4K recall):**

| Task | `T_combined` | `T_switch` | `bm25_tb` | Slice files in the packet |
|---|---|---|---|---|
| fastmcp ddf9f06b | **1.0** | 1.0 | 0.0 | 3 |
| sqlglot eef45a56 | **0.67** | 0.0 | 0.33 | 1 |
| rich 59b1aca6 | **1.0** | 0.5 | 1.0 | 3 |
| litestar 686d14fc | **1.0** | 0.67 | 1.0 | 0 |
| litestar 081f2cf9 | **0.75** | 0.25 | 0.75 | 0 |
| packaging f1c57155 | **1.0** | 0.67 | 1.0 | 0 |

**Reading:**

- **The slice adds files that lexical search misses.** On fastmcp and sqlglot, the backward path from the traceback
  reaches the gold file and BM25 does not.
- **Capped, the slice costs BM25 nothing.**
  - In 21 of 31 tasks at least one slice definition is in the packet (1.8 on average).
  - In no task does the packet lose a gold file that `bm25_tb` had.
- **`T_switch` loses breadth.** Whole slice definitions and the RRF fusion spend the budget on a few files. It ranks
  better at 3 and 5, but within 4K it is below BM25 on 5 tasks.
- **What the agent sees is the 4K packet, not a ranking.** So the 4K column decides.

**Limits:**

- These are retrieval numbers on 31 tasks with a scripted packet, not task success with a model.
- 4K recall is near its ceiling for all three systems: 2 to 5 tasks separate them.

## 3. Arm T as implemented

**T = PRISM_GW_R + the retrieval packet** (`harness/experiments/r3/retrieval_packet.py`, `ToolLayer.task_packet`,
`ToolLayer.failure_packet`, `runner.arm_t_gateway`).

- **At the start:** a 4,000-token BM25 best-chunk packet for the task's text goes in front of the task. It has the
  same header style as the INJECTED arm's block and is recorded as `injected` in the run record.
- **After a failing `run_tests`:** the `T_combined` packet, built from the `run_tests` answer and appended by the
  gateway (`Gateway.failure_slice` is set to `failure_packet` for T).
  - The answer is the traceback text when pytest printed one, else the summary and failing ids.
  - The packet is not repeated when it would show the same files as the last one.
- **Corpus:** the index's Python files as they are now (the shadow, after the agent's edits), test files left out.
  It is rebuilt when the index is.
- **Logging:** every packet (files, tokens, slice and BM25 counts) goes to `retrieval_packets` in the run record.

**Feature switches, per arm:**

| Feature | R | S | **T** |
|---|---|---|---|
| W1 `path:line` routing, W2 lazy set-up, W3 incremental re-index | on | on | **on** |
| Static guardrail, delta status, compact references, honest impact line | on | on | **on** |
| Change-context sections re-exposed (callees' errors / empty returns / state changes, the group's conventions) | off | on | **off** |
| Wiring / framework / field edges shown in `prism_change_context` and `prism_find_references` ("Also connected") | off | on | **off** |
| Forward slice of a class or field | off | on | **off** |
| Four-axis sibling exemplar | off | on | **off** |
| S's failure slice list after a failing `run_tests` | off | on | **off** (replaced by T's failure packet) |
| External-decorator exemplar fallback (`exemplar_for_decorator_head`; 19 / 26 shown offline) | off | off | **off** (wired into no arm) |
| Retrieval packet at the start | off | off | **on** |
| Failure packet (`T_combined`) | off | off | **on** |

- **One shared mechanism.** T's slice and S's failure slice come from the same function
  (`prism.slicer.bidirectional.traceback_slice`). Its ranking uses the wiring graph's field and trigger edges
  internally, in T as in S. T prints none of those edges; it prints at most 3 slice definitions, as code.
- **Why the exemplar stays off.** It, and its decorator fallback, serve the feature track. There, Phase 2.5 found
  that BM25 within the same budget reaches more gold files (0.474 vs 0.106). T is built for the traceback case, which
  is the one place the structure added recall. Leaving them off is deliberate: it keeps T vs R a test of the packet
  alone.

## 4. W2: is the set-up lazy after edits?

The wiring inventory (`0b1749f1`, §3.2) found 85 definitions that ran after every rebuild and whose output nobody
read: behavioural contracts, the hierarchical profile (with the flow analysis), and the distance engine with its
metamodel.

**The probe** (`reports/task_general/phase3/w2probe.py`, on werkzeug) wraps each of those entry points with a
counter, plus the tagger. It then drives a real tool layer per arm through:

- the three menu tools;
- an applied edit with the static guard;
- the three tools again;
- a failure slice or packet.

| Arm | Set-up analyses run (whole sequence, edit included) |
|---|---|
| PRISM_GW_R | none |
| PRISM_GW_S | none |
| PRISM_GW_T | none (the task packet built in 0.44 s, the failure packet in 0.02 s) |
| Control: Q's eager set-up (`lazy_install=False`, `lazy_tags=False`) | tagger, metamodel, contracts, distance engine, hierarchy and flow engine, **once per rebuild**: 10.3 s for the edit step |

**Why they stay lazy:**

- `ToolLayer(lazy_install=True)` creates the session with `lazy=True`.
- `build_repo_context(lazy=True)` then returns `_LazyRepoContext`, which computes `tag_matrix`, `metamodel`,
  `distance_engine`, `contracts` and `hierarchy` only when read.
- `WorkspaceIndex(lazy_tags=True)` skips tagging in rebuilds.
- After an edit, `_sync` / `static_check` call `_install` again, which with `lazy_install` builds no context.
- The context's `snapshot_signature` is computed eagerly. It hashes the parsed sources only.

**Result: W2 holds after edits in R, S and T.**

## 5. Files

- `harness/experiments/r3/retrieval_packet.py`: the packet (`Corpus`, `build_packet`, `slice_defs`, the caps).
- `harness/experiments/r3/tools.py`: `task_packet`, `failure_packet`, `packet_log`.
- `harness/experiments/r3/runner.py`: `arm_t_gateway`, T in the arm lists, the packet in front of the task.
- `harness/experiments/r3/loop.py`: T in `PRISM_ARMS`, `ARMS`, `GW_VARIANTS`, `GW_ARMS`, `MENU_ARMS`; the same menu,
  prompt and tool definitions as R.
- `harness/experiments/task_general/arm_t_offline.py`: the offline comparison.
- `reports/task_general/phase3/arm_t_offline.json` (per task), `arm_t_offline_summary.json`.
- `reports/task_general/phase3/w2_probe_*.json`.
- Tests: `tests/test_arm_t.py` (7).
