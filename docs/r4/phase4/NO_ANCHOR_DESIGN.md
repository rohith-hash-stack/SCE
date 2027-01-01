# No-anchor track: architecture audit, baselines, Phase A and B plans

Design and local preparation only. No arm `M`–`T` changed, no API call, no GPU job, and the frozen R4 records are
untouched. The audit was read from the code at `8422b0f7`.

Revised 2026-12-21 with your decisions; the original audit is `23acce90`. **What changed:**

1. Blind prompts come from an external LLM with a strict scrubber. The script exists and has been dry-run only (§3).
2. The dense encoder is the official `jinaai/jina-embeddings-v2-base-code`, indexed once on Kaggle (§2.3).
3. The test-visibility rule (§2.4).
4. A Phase B anchor-discovery log and a 2×2 table (§5).
5. Phase A is split into A1 and A2, v5 is dropped, U's target is mutable, and the power is stated at 13%
   discordance (§1.3, §4, §5).

## 0. The findings that shape everything

**1. PRISM's multi-turn completeness machinery needs the target named in the prompt.**

- The gateway is built from the task prompt: `Gateway(work, task["prompt"], refs)` in `r3/runner.py`.
- It reads two things from the prompt text:
  - the **family**, by regex on the prompt's first word (`Rename` / `Remove` / `Make the parameter … keyword-only` /
    `Move the function … into a new module`);
  - the **target**, from "`` `path.py` (it is defined at line N) ``" and backticked names (`infer_target`).
- `self.target` is set nowhere else.
- So on a plain-English prompt, these switch off:
  - place tracking, the live worklist, the delta status;
  - the look-alike blocks;
  - the `done` block.
- What remains is the post-edit static guard and the D3 timeout note.

**2. The PRISM menu has no plain-English search.**

- R, S and T expose `prism_change_context`, `prism_find_references` and `prism_read_code`. Each takes a symbol or
  `path:line`.
- `prism_ask` was dropped from the menu in M.
- Discovery in R and S is the shared `grep`; T adds a BM25 packet.

**3. BASELINE_LSP's `semantic_search` is BM25, not embeddings**, despite its description.

## 1. Architecture audit: what each PRISM arm has today

### 1.1 Components (`r3/runner.py` `phase1_gateway`, `phase2_gateway`, `arm_t_gateway`; `r3/tools.py`)

| Component | R | S | T | Works without a named anchor? |
|---|---|---|---|---|
| Edit-aware index (`prism.session.workspace.WorkspaceIndex`, W3 incremental re-index) | on | on | on | yes |
| W2 lazy set-up (tags and MCP context built only if read) | on | on | on | yes |
| W1 "routing" (`_route_symbol`): resolves `path:line`, `pkg/mod.py:name`, `module:name`. **Not intent search** | on | on | on | needs a symbol or location |
| `prism_change_context` (Option A honest impact, truncation notes) | on | on, with Phase 2 sections | on | needs a symbol |
| `prism_find_references` (whole statements, `occurrence`, text mentions, possible references) | on | on, with wiring edges and re-exports | on | needs a symbol |
| Gateway place tracking, live worklist, delta status, compact pointers, `done` block | on | on | on | **no** (§0) |
| Post-edit static guard: new syntax, import, undefined-name and arity problems, repository-wide, after each edit | on | on | on | **yes** |
| D3 timeout note | on | on | on | yes |
| Phase 2: wiring graph, forward slice, four-axis sibling exemplar, failure slice | off | on | off | needs a symbol or a failing test |
| BM25 task packet and failure packet (`T_combined`) | off | off | on | **yes**: the only plain-English entry point today |
| Summary cards and `NLQIndex` (`prism.ask`, `prism.query.nlq`) | off | off | off | yes, if it were in the menu |
| Tagger tags, contracts, hierarchy/flow, metamodel, distance engine | off | off | off | — |

### 1.2 Summary cards

- **v2 is the locked, shipped summarizer.** Cards are written by `qwen2.5-coder:14b-instruct-q8_0`.
- On held-out set 6, the top-5 hit rate was 0.70 without summaries and 0.76 with v2 cards.
- **v5 failed its qualifying test** (vs v2: 25 / 16 / 79, p = 0.211) and is **dropped from this track**.
- No cards exist for our 15 repositories at the task commits.

### 1.3 Proposed arm `PRISM_GW_U` (built **after** Phase A; nothing built yet)

`U` = R, plus three changes:

1. **`prism_search(query)`: plain-English search.** Its components are the ones Phase A shows earn their place (§4
   decision rule), from:
   - BM25 over identifiers and docstrings;
   - the v2 card text;
   - a dense vector.

   It returns ranked definitions as `path:line name`, for the other three tools.
2. **A mutable active target.** The gateway's target is never taken from the prompt and never frozen on the first
   lookup:
   - **Tentative.** A `prism_find_references` / `prism_change_context` call on a symbol makes it the *tentative*
     target, with its places computed. A later lookup of a different symbol, with no edit in between, **replaces**
     it.
   - **Committed.** The first applied edit inside a tracked target's places, or inside a definition, commits that
     definition as a target.
     - The family comes from the edit: a definition renamed → rename; a definition removed → delete; a parameter
       changed → signature; otherwise only the static guard applies.
     - A committed target's places stay tracked. A later edit in another definition commits a second target, for
       multi-site tasks.
   - **Dropped.** The agent can drop a committed target by reverting its edits (no place changed any more). It is
     then removed from the worklist.
   - **The `done` block** counts pending places of committed targets only, so a wrong tentative lookup can never
     block `done`.
   - Every adoption, replacement and drop is announced once in the tool answer ("PRISM now tracks every use of X"),
     and logged.
3. **No prompt parsing.** U never reads names from the task prompt, so it cannot profit from a leaked one.

U gets its own offline verification (replays and unit tests), as R, S and T had, before any GPU run.

## 2. Baselines

### 2.1 What BASELINE_LSP has today

| Tool | Status |
|---|---|
| Shared: `read_file`, `list_dir`, `grep`, `edit_file` / `edit_lines`, `run_tests`, `done` | same in every arm |
| `find_references` (jedi) | on |
| `semantic_search` | **BM25** |
| `ast_search` (ast-grep) | on |
| `run_shell`: read-only allow-list (`rg`, `find`, `git` with history blocked) | on |
| go to definition, hover, workspace symbol, per-file diagnostics | **missing** |

### 2.2 Proposed tool lists

| Tool | `BASE_CLI` | `BASE_IDE` | PRISM `U` |
|---|---|---|---|
| Shared tools and the edit-time parse warning (C1) | yes | yes | yes |
| `run_shell` read-only (`rg`, `find`/glob, `ls`, `wc`; no git history) | yes | yes | no (as R) |
| `lexical_search`: today's `semantic_search`, renamed honestly (BM25, best chunk per file) | yes | yes | inside `prism_search` |
| `ast_search` | yes | yes | no |
| LSP `find_references` (jedi) | yes | yes | PRISM's own |
| LSP `go_to_definition`, `hover`, `workspace_symbol` (jedi `goto` / `help` / `search`) | **new** | **new** | via `prism_change_context` / `prism_read_code` |
| `get_errors(path)`: one file's diagnostics (pyflakes or ruff on that file) | **new** | **new** | repository-wide static guard |
| `semantic_search`: dense embeddings over AST chunks, returning `path:lo-hi` | no | **new** | an optional `prism_search` stage, with the same encoder and chunks |
| Repository-wide static guard, gateway worklist, hidden/dynamic cues, delta status | no | no | yes |

**Parity:** the same model, prompt template (only the tool list differs), turn and token caps, edit semantics,
`run_tests` policy (§2.4) and output length cap in every arm.

### 2.3 Dense encoder: official weights, indexed on Kaggle

- **Model:** `jinaai/jina-embeddings-v2-base-code` (Apache-2.0), official weights from its own repository. No
  community build.
- **Runtime:** `fastembed`, or `onnxruntime` with the official ONNX export (`onnx/model.onnx`, `model_fp16.onnx` or
  `model_quantized.onnx`), on CPU. No PyTorch in the run image.
  - Which ONNX variant is chosen in step A1-0 by speed and agreement with fp32: top-10 overlap on 200 queries.
- **Index build: one Kaggle job** (§9), with `onnx/model_fp16.onnx` on CUDA. Queries use `onnx/model.onnx` (fp32)
  on CPU. The fp16-vs-fp32 cosine and the variants' top-10 overlap are checked and recorded.
  - It embeds every start state's AST chunks.
  - The output is saved as a versioned Kaggle dataset: vectors, chunk spans, encoder sha256 and runtime versions.
  - Chunks are cached by content hash, so the many commits of one repository share most vectors.
- **In a run:**
  - only edited files are re-embedded;
  - a query is one encoding (tens of milliseconds on CPU) plus a matrix product.
  - The two T4s stay with the 24B model.
- **Not measured yet:** Hugging Face is blocked in this environment and the runtimes aren't installed. RAM,
  chunks per second and index sizes are measured in the Kaggle job and reported before A1 is scored.
- **Not state of the art.** Jina's `jinaai/jina-code-embeddings-0.5b` (September 2025) supersedes `v2-base-code`. We
  keep v2 only for continuity with the earlier retrieval tournament, where it led: top-1 0.74 vs stemmed BM25 0.49. A
  newer encoder would likely make `BASE_IDE` stronger, so v2 is the more generous setting for PRISM, not the harder
  one.

### 2.4 Test visibility: separating discovery from leaks

1. **Fail-to-pass tests stay hidden during editing**, in every arm.
   - They run only at grading. A traceback from a test that fails at the start would hand the target name to every
     arm (46 of 81 v2 bug-fix tasks show the exact name in their first `run_tests`).
   - Bug-fix tasks drop their fail-to-pass tests from the visible set, and their start state has those test edits
     withheld.
2. **Pass-to-pass tests stay runnable through `run_tests`**, in every arm, as a breakage check.
3. **PRISM's post-edit static guard stays on** after every edit in U.
4. **The done gate must not name the target.**
   - Today's gate messages do ("the harness checks your work: the function `get_type_ref` …").
   - In this track the gate reports only visible-test results and static problems by file and line. No task name or
     target name appears in any harness text.
5. **Finding the anchor through the arm's own tools counts.** Reading a file, a search, a reference lookup, a
   passing test's code: a run that learns the target name that way has discovered it. That is a genuine no-anchor
   win, and exactly what is being measured.
   - The only illegitimate channels are harness text (prompt, gate messages) and failing-test tracebacks. Both are
     closed by rules 1 and 4, and audited by `anchor_source_tool` (§5).

## 3. Blind prompts (script ready; dry-run only)

**Script:** `harness/experiments/r4/noanchor/prompts.py`; tests in `tests/test_noanchor_prompts.py`.

**Writer (revised 2026-12-21): a local open model on Kaggle, not an external API.** `gemma3:27b` (Google), served
by Ollama on GPU T4 x2.

- **Why this family.** It is neither the Phase B solver's family (devstral, Mistral) nor the summary-card writer's
  (`qwen2.5-coder:14b`, Qwen). A Qwen writer, including the suggested `qwen3-coder:30b` or the 14B card model
  itself, could phrase prompts the way the cards do. That would favour PRISM's card search in Phase A2.
- **Settings:**
  - Ollama 0.34.0, the cells' pinned version.
  - JSON-constrained output, temperature 0.3, seed 907, context 12,288 tokens.
  - Layers pinned from the registry manifest: model `sha256:3eb75691…`, 16.6 GB.
- **Alternatives:** `qwen3-coder:30b` (18.6 GB) and `gpt-oss:20b` (13.8 GB) also fit, and the cell takes either in
  one constant. Qwen is the one to avoid, for the reason above.
- **What the writer sees:**
  - for a refactor, the original instruction and the target's code;
  - for a bug-fix, the fix's source diff and the test diff.
- **What it never sees:** summary cards, PRISM output, or any engine's ranking.

**Correction to the first draft:** the writer does see the change. It cannot describe a change it has not seen.
Name-freeness is therefore enforced after writing, by the scrubber, not trusted to the writer. The writer answers
JSON (`prompt`, `ambiguous`, `ambiguity_reason`).

**Scrubber** (`scrub`). A prompt is rejected if it:

1. names an anchor: its name, every word of it (a plural `s` ignored), or its words run together. This is the
   held-out retrieval sets' paraphrase rule;
2. names another function that must change;
3. contains a repository identifier that looks like code (`_`, an inner capital or a digit, and defined in the
   repository);
4. contains a path, `.py`, a line number or backticks;
5. copies 5 consecutive words from an anchor's docstring or a line the fix added;
6. has fewer than 12 or more than 160 words.

**What happens to a rejected prompt:**

- one retry, with the violations listed to the writer;
- then it is rejected and listed, never silently dropped.

The request's own names (a rename's new name, a signature's parameter) are removed before the name checks. A
module-stem word is a warning (`partial_hint`), not a rejection.

**Dry-run result** (`reports/task_general/phase4/noanchor/dryrun.json`; no API call):

| | Count |
|---|---|
| Tasks | 157: `tasks_v4` 30 and bug-fix v2 127 |
| Original prompts rejected by the scrubber (sanity check) | **157 / 157** |
| Writer input, estimated (4 characters per token) | about 276K tokens in, 24K out |
| Cost at 1.5× for retries: `gpt-4o-mini` | **about $0.08** |
| Cost at 1.5× for retries: `llama-3.3-70b-versatile` on Groq | **about $0.27** |
| Tasks flagged | 50 |

Prices are from my knowledge, not checked against today's price lists; under $1 either way.

**Flags (50 tasks):**

| Flag | Tasks | What it means |
|---|---|---|
| **Reveals the target** | **14** | 6 hidden renames whose new name is the old name plus `Impl` (`TransformImpl`), and all 8 moves (destinations like `fns_raise_error.py`). Re-derived with neutral names and re-gated (§8) |
| Signature | 7 | the parameter name stays in the request (a user would say it) |
| Multi-site fix | 28 | bug-fixes touching more than 3 functions: reviewed for describability |
| Homonym | 1 | the target's name is defined more than once in the repository |
| Little to describe | 1 | no docstring and at most 3 body lines |

**Run.** `export` (local, no model) writes everything the writer and the scrubber need to
`reports/task_general/phase4/noanchor/inputs/`, so the Kaggle job needs no repository clone for Step A:

- `writer_inputs.jsonl`: messages, allowed names, copy sources, anchors, gold and flags;
- `repo_definitions.json`: per repository, the definition names at the tasks' revisions.

The `openai` backend stays in the script for comparison runs only, behind `--confirm`. It is not used for the
frozen set.

**The 14 revealing tasks are re-derived** (`noanchor/rederive.py`, §8) before the export. The track's refactors are
`noanchor/tasks_v4_noanchor.json`: the 16 unchanged tasks and the 14 re-derived ones. `tasks_v4.json` is unchanged.

## 4. Phase A (offline): discovery and expansion

**Gold:** each task's anchor(s), recorded before scoring.

- For refactors: the renamed, removed or changed definition.
- For bug-fixes: the fix's gold functions.

**A1: zero GPU, after the prompts are frozen and the dense index job has run:**

| Engine | What it is |
|---|---|
| `CLI-rg` | the prompt's content words; `rg` hits ranked by count (a fixed rule) |
| `CLI-bm25` | today's BASELINE `semantic_search` (BM25, AST chunks) |
| `IDE-dense` | jina-v2-base-code over the same chunks |
| `IDE-hybrid` | BM25 + dense, reciprocal rank fusion (k = 60) |
| `PRISM-asis` | what R can do with no name: `grep` (= `CLI-rg`), and T's BM25 packet |

**A2: after one Kaggle GPU job builds the locked v2 cards** (cards cached by function-body hash across commits):

| Engine | What it is |
|---|---|
| `PRISM-nlq-v2` | `NLQIndex`: identifiers, docstrings and v2 cards |
| `PRISM-nlq-v2+dense` | `PRISM-nlq-v2` fused with `IDE-dense` (RRF): the candidate `prism_search` |

**Metrics:** anchor top-1, top-5, recall within a 4,000-token budget, and MRR. Per task, paired: better / worse /
ties, exact sign test, and a bootstrap CI over tasks stratified by repository.

**Expansion from each engine's own top-1, never an oracle seed.** Score recall and precision of the all-affected set
(every gold edit site, indirect callers and re-exports included), under two fixed expansions:

- PRISM references and wiring, 2 hops;
- jedi references, 2 hops.

**Decision rule, fixed before scoring.** `prism_search` is built from the components that beat `CLI-bm25` (p < 0.05).
If none beats `IDE-hybrid`, the report says that PRISM's discovery is not better than an IDE agent's, and U's case
rests on completeness alone.

## 5. Phase B (live multi-turn) rubric, specified now and run later

**Arms:** `PRISM_GW_U`, `BASE_CLI` and `BASE_IDE`. Same model (devstral 24B), harness version, caps and test rule
(§2.4).

**Primary outcome: all-affected resolution.** A run is resolved when both hold:

1. the hidden tests pass, fail-to-pass included;
2. there are **zero new repository-wide static errors** (an offline static guard on the final tree against the start
   tree, the same for every arm).

**Tests:**

- **Primary:** U vs `BASE_IDE`, task-level paired sign-flip test, α = 0.05.
- U vs `BASE_CLI` and `BASE_IDE` vs `BASE_CLI` are Holm-adjusted and never decide.

### 5.1 Power: one seed, the primary test (`power.py` section `no_anchor`)

| Tasks | Discordance | +4 pp | +6 pp | +8 pp | +10 pp |
|---|---|---|---|---|---|
| **157** | **13%** | **0.21** | **0.46** | **0.76** | **0.95** |
| 250 | 13% | 0.36 | 0.71 | 0.94 | 1.00 |
| 400 | 13% | 0.55 | 0.91 | 0.99 | 1.00 |
| 157 | 20% | 0.16 | 0.32 | 0.54 | 0.77 |
| 250 | 20% | 0.25 | 0.52 | 0.78 | 0.95 |

**How to read it:**

- **At 13% discordance, the net gain is capped at 13 pp.** +8 pp means 81% of the discordant tasks go one way, and
  +10 pp means 88%.
- R4's split was 9 to 3 (75%), which is **+6.5 pp at 13%. At that effect, 157 tasks give about 0.5 power.** That is a
  coin flip, and only 143 tasks exist until the 14 revealing tasks are re-derived.
- **About 250 tasks** reach 0.71 at +6 pp. More mining is the way to get there (1,698 qualifying bug-fix commits were
  never gated), not more seeds.

**Recommendation:**

- Keep all-affected resolution as the single primary.
- Grow the no-anchor pool toward ~250 before Phase B.
- Pre-register **affected-node recall** and **open static errors left behind** as the main secondaries. They are
  per-run continuous or count measures, likely better powered, but **their power is not computed here**.
- If the pool stays near 150, label Phase B as powered only for large effects (≥ +8 pp).

### 5.2 Anchor-discovery log (every run, every arm, independent of `resolved`)

| Field | Definition |
|---|---|
| `anchor_found` | bool: any gold anchor surfaced in a tool answer during the run. "Surfaced" means its definition's name and location appear together in the answer: a search hit, a reference, a `read_file` range containing its `def`/`class` line, or an LSP or PRISM answer about it |
| `anchor_recall` | the share of the task's gold anchors surfaced before `done` or the turn cap |
| `anchor_turn_found` | turn of the first surfaced anchor, or null |
| `anchor_turn_first_edit` | turn of the first applied edit inside a gold anchor, or null |
| `anchor_source_tool` | the exact tool, with its arguments, that surfaced the first anchor: `prism_search`, `prism_change_context`, `prism_find_references`, `prism_read_code`, `grep`, `run_shell:rg`, `lexical_search`, `semantic_search`, `lsp_*`, `ast_search`, `read_file`, `list_dir` |
| `anchor_leak_check` | any anchor name in harness text or in a `run_tests` answer, logged separately. **Should be empty** by §2.4. A `run_tests` answer naming the anchor (a pass-to-pass test that breaks) is not counted as discovery |

All fields are computed after the run, from the turn log and the gold anchors. Every arm uses the same code, and no
arm sees them.

### 5.3 The 2×2 diagnostic (per arm; counts and shares)

| | Passed | Failed |
|---|---|---|
| **Found the anchor** | full win | editing / completeness gap |
| **Missed the anchor** | possible shortcut, lucky edit, or a weak test; every one is audited by hand | discovery gap |

Reported per arm, and as paired cross-tabulations between arms per task (for example, U found it and `BASE_IDE` did
not).

### 5.4 Secondary metrics, per run, every arm alike, with clustered SEs

1. **Affected-node recall:** the share of gold edit sites changed, by AST comparison with the gold diff.
2. Open repository-wide static errors left behind (count, and the share of resolved runs).
3. Failed edit calls.
4. Turns and tokens.
5. Self-inflicted `run_tests` failures and recoveries (pass-to-pass tests).
6. Wall-clock time.
7. The anchor log of §5.2 and the 2×2 of §5.3.

Stratified descriptively by family, repository, and Phase A's per-task discovery result for each arm's own engine.

## 6. How `tasks_v4` is graded

**Not only existing repository tests:**

- **23 of 30 tasks** (every rename, signature and move) add a generated hidden test file with custom assertions,
  for example `test_phase3_rename_Transform.py`, which imports the module and checks the new name.
- The same 23 also have a derived static check (`derived`: `rename_sites` 8, `signature` 7, `move` 8) that every
  use was changed.
- **25 tasks** also apply hidden edits to existing repository tests.
- **The 7 deletes** are graded by the repository's tests and the done-gate check only.

**For this track:**

- The generated tests and the derived checks run at grading only.
- Their file names contain the target (`…rename_Transform.py`) but are never visible during editing.
- The derived checks are a strict superset of condition 2 of the primary outcome for those families.

## 7. Open items, in order

1. ~~Writer and key~~: decided. A local `gemma3:27b` runs on Kaggle (§3, §9).
2. **Re-derive the 14 revealing tasks** (§8), then `export` the writer inputs and build the dense plan.
3. **The Kaggle batch job** (§9): the prompts, then the dense indexes.
4. Your spot-check of `review_sample.md` and `review_flagged.md`, then the freeze (sha256).
5. **A1 scoring** (zero GPU).
6. **The Kaggle v2-card job** (a separate session, so the writer stays isolated from the cards), then **A2
   scoring**.
7. **Build and verify U** (§1.3) with Phase A's chosen `prism_search`. Then `BASE_CLI` / `BASE_IDE`'s new LSP tools.
8. **Grow the pool toward ~250** (§5.1), then the Phase B pin.

## 8. Re-deriving the 14 revealing tasks (`harness/experiments/r4/noanchor/rederive.py`)

**Each task is rebuilt by the builder that made it,** at the same revision, on the same target, with only the new
name or destination replaced.

**The neutral name** is the first entry of a fixed list that:

- shares no word and no 4-character substring (case ignored) with the target, its class, its module or its path;
- does not appear anywhere in the repository (`git grep -w`).

The lists:

- classes: `Conduit`, `Keystone`, `Lattice`, `Beacon`, …;
- move destinations: `relocated_ops.py`, `shared_ops.py`, … in the same package directory.

**The candidate record:**

- **A move:** the original scout (`derive_scout`) re-run at the task's revision.
- **A hidden rename:** the task's stored record of the scout's output (target, line, places, files, test files).
  Re-scouting does not reproduce it, because `hidden_scout` scouts methods by default and these targets are classes.

**The gate is the original one, unchanged:**

- the tests pass at the start, 3 runs;
- the gold change passes the static check and every scored test, 3 runs;
- the start fails both, and nothing is flaky;
- for hidden renames, also jedi agreement and live places.

Then `make_tasks_v4`'s changes are applied (the text-uses rule, `text_places`, p3-hidden-07's pass-to-pass tests).

**Naming:** task ids get the suffix `-na`, and gold patches go to `noanchor/gold/`.

### 8.1 Results (2026-12-21)

**All 14 passed the original gate.** `tasks_v4_noanchor.json` has 30 tasks: 16 unchanged and 14 `-na`
(sha256 of the task list `63263ef9…`).

| Tasks | Was | Now |
|---|---|---|
| p3-hidden-05, -07, -09, -10, -11, -12 | `TransformImpl`, `RuleImpl`, `AbstractAgentImpl`, `DataImpl`, `RouteTableDefImpl`, `ClientPayloadErrorImpl` | `Conduit` (the first free list name in each repository) |
| bd-move-01, -02 | `fns_raise_error.py`, `cols_is_namedtuple.py` | `src/cattrs/relocated_ops.py` |
| bd-move-03 | `helpers_week_day.py` | `src/pendulum/relocated_ops.py` |
| bd-move-04 | `helpers_local_time.py` | `src/pendulum/shared_ops.py` (`relocated_ops` was skipped: it contains "loca", a substring of `local_time`) |
| bd-move-05, -06 | `color_blend_rgb.py`, `pick_pick_bool.py` | `rich/relocated_ops.py` |
| bd-move-07, -08 | `helper_name_sequence.py`, `transforms_remove_unique_constraints.py` | `sqlglot/relocated_ops.py` |

**Every re-derived task matches its original** in the number of fail-to-pass and pass-to-pass tests, gold functions,
gold files, required text places, and visible test files. Only the name or destination differs.

**After the export, no task is flagged "reveals the target"** (it was 14). The remaining flags are for review:

| Flag | Tasks |
|---|---|
| multi-site fix | 28 |
| signature | 7 |
| homonym | 1 |
| little to describe | 1 |

**Smoke test (local, CPU).**

- The `ollama` backend ran on Ollama 0.34.0 itself, with a 0.5B model, on 2 tasks.
- Checked: JSON-constrained replies, the scrubber, one retry, the per-task checkpoint, and both review files.
- The tiny model copied the original instruction and was rejected twice, as expected. This checks the plumbing only,
  not prompt quality.

## 9. The Kaggle batch job (`kaggle/noanchor_prompts_index_cell.py`)

**One unattended session, GPU T4 x2, internet on, secret `GITHUB_TOKEN`.** No external API.

**Pinned at launch:** the code commit, the sha256 of the writer inputs and of `dense_plan.json`, and the writer's
layers.

**Step A: the prompts.**

1. Install Ollama, pull `gemma3:27b` and check its layers.
2. Time one first call (the model load).
3. Run `prompts.generate` over the 157 tasks:
   - the scrubber, one retry, then reject;
   - each finished task appended to `generated.jsonl` at once;
   - a push to GitHub every 20 tasks.
4. Write `review_sample.md` (25 accepted prompts, seed 907) and `review_flagged.md` (every flagged or rejected task).
5. Write `timing.json`: Ollama install, model pull, first load, per-task median and maximum, total.
6. Ollama is then stopped, freeing both GPUs.

**Step B: the dense indexes.**

1. Install `onnxruntime-gpu`.
2. Clone the 15 upstream repositories.
3. Download the official `jinaai/jina-embeddings-v2-base-code` files, recording the revision and the sha256 of each
   file.
4. Embed every start state's chunks (147 start states) with `onnx/model_fp16.onnx` on CUDA.
   - **Step B stops if CUDA is not active:** about 230k chunks would take hours on CPU.
5. Check fidelity: 256 stored vectors against the fp32 model re-run on CPU (cosine).
6. Check CPU query variants (fp16, quantized) against fp32: top-10 overlap on up to 200 of the new prompts, against
   one repository's vectors. It reads no gold.
7. Push `manifest.json` and both checks.
8. **The vectors stay in `/kaggle/working/noanchor_index`.** Save the notebook output as a Kaggle dataset: that is
   the reusable artifact.

**Expected runtime** (estimates; `timing.json` records the real ones):

| Part | Expected |
|---|---|
| Setup, Ollama, 16.6 GB pull | 10–20 min |
| 157 tasks at about 20–40 s per call, 1.5 calls each | 1.5–2.5 h |
| Clones | about 10 min |
| About 230k unique chunks (pydantic-ai alone has 128k, mostly 2,631 YAML test cassettes, indexed as BASELINE's lexical tool indexes them), fp16 on one T4 | 30–60 min |
| **Total** | **about 2.5–4 h**, inside the 11.5 h budget |

A session stopped by its limit resumes Step A from `generated.jsonl`. A partial Step B is rebuilt in the next
session, since `/kaggle/working` does not survive.

**Outputs to inspect** (`reports/task_general/phase4/noanchor/kaggle_run/` on the branch):

- `generated.jsonl`
- `review_sample.md`
- `review_flagged.md`
- `timing.json`
- `dense/manifest.json`
- `dense/fp16_index_vs_fp32.json`
- `dense/onnx_variant_agreement.json`

Plus the Kaggle dataset holding the vectors.

### 9.1 Results of the Kaggle run (2026-12-21, code `5d00c229`)

**Session.** Two T4s, 2 h 48 min in total. Ollama install 51 s, `gemma3:27b` pull 151 s, first load and reply
117 s.

**Step A: prompts.**

- 157 / 157 generated in 63 min: a median of 23.6 s per task, 62.2 s at most.
- **Accepted: 104** (66%). 68 passed on the first answer and 36 after the one retry. **Rejected: 53.**
- All 104 accepted prompts pass the scrubber again when re-run locally. Labels: `no_hint` 36, `partial_hint` 68
  (a module-stem word, or half a name's words).
- Length: 50–154 words, median 75. The writer called itself ambiguous once.

**Accepted per family:**

| Family | Accepted / total |
|---|---|
| bug-fix | 81 / 127 |
| delete | 6 / 7 |
| move (re-derived) | 6 / 8 |
| hidden rename (re-derived) | 6 / 8 |
| signature | 5 / 7 |

**Accepted per repository:** instructor 12, cattrs 12, sqlglot 12, packaging 11, aiohttp 10, marshmallow 9,
fastmcp 8, litestar 6, scrapy 5, arrow 4, pendulum 4, rich 4, pydantic-ai 3, pydantic 2, werkzeug 2.

**Why the 53 were rejected** (violations in the final answer; a prompt can have several):

| Violation | Count |
|---|---|
| Every word of a target name | 48 |
| A target name | 36 |
| Backticks | 12 |
| Another function that must change | 3 |
| A path | 3 |
| Copied code text | 2 |

32 of the 53 had a single violation.

**The names behind most rejections are classes whose names are domain words:**

| Class | Times |
|---|---|
| `GenerateJsonSchema` | 14 |
| `DateTime` | 6 |
| `Date` | 3 |
| `Requirement` | 3 |
| `Request` | 2 |
| `Duration` | 2 |

**Why this happened:**

- The scrubber applies the every-word rule to the classes of methods that must change. The held-out retrieval sets
  applied it only to the symbol itself. A pendulum date bug cannot be described without "date" and "time".
- The rule is also inconsistent: only a plural `s` is ignored, so "generating … JSON schema" passed against
  `GenerateJsonSchema`.
- **Relaxing the rule alone rescues only 6** of the 53 from the answers already written. The writer is never told
  which words are forbidden, and gets one retry.

**Step B: the dense indexes.**

- Complete: 147 start states, 1,574,429 chunks, **281,819 unique vectors**, 658 MB.
- `onnx/model_fp16.onnx` on CUDA, 91 min. Model revision `516f4baf…`; file sha256 values in `dense/manifest.json`.
- **Fidelity** (256 vectors against fp32 on CPU): cosine ≥ 0.99996.
- **CPU query variants:**

  | Variant | Top-10 overlap with fp32 | Seconds per query |
  |---|---|---|
  | fp32 | — | 0.154 |
  | fp16 | 1.00 | 0.301 |
  | quantized | **0.84** | 0.207 |

  So **queries use fp32**, which is also the fastest on CPU. The quantized model is not used.
- **The vectors live in the session's output** (`/kaggle/working/noanchor_index`). They must be saved as a Kaggle
  dataset to be reused.

**Open decision before the freeze:** the class-name rule, and a second writer pass for the 53 rejected tasks (§7).

## 10. Pass 2 of the prompts, and the index backup

**Pass 2** (`kaggle/noanchor_pass2_cell.py`; `prompts.generate_pass2`) is prompts only, with no dense index.

**Setup:**

- It clones the branch fresh, checks out the pinned code commit, and loads the writer inputs and Pass 1's
  `generated.jsonl` from it, all sha-checked.
- The writer is the same as Pass 1's: `gemma3:27b`, the same layers, options and seed.

**Which tasks it rewrites:** the 53 that Pass 1 rejected, plus `OVERRIDE_IDS`, the accepted Pass 1 prompts flagged in
review (none by default).

**The 104 other accepted Pass 1 prompts are not touched.** In the merged file they gain only `prompt_pass: 1`. A test
checks this against the real Pass 1 file, and checks that all 104 also pass the relaxed rule.

**The one rule change, `class_rule="verbatim"`:**

- A function or method's own name is banned as before: the name, every word of it, or its words run together.
- Enclosing class names are banned only as written: case-sensitive, a whole token (`DateTime`, `GenerateJsonSchema`).
- A one-word class name at the start of a sentence ("Request bodies are …") is an English word and does not count.
- So "date", "time" and "request" can be used. This is the held-out retrieval sets' rule. It is weaker than Pass 1's,
  so accepting Pass 1's prompts under Pass 1's rule is not a problem.

**Tries:**

- At most 3.
- Try 1 is Pass 1's request, unchanged and with no hint.
- Tries 2 and 3 name the exact offending words (`offending_words`) and ask for the symptom, not the code.

**Logged per task:** `prompt_pass`, `retry_count`, `banned_hint_shown`, `class_rule`, the reason (rejected or
override), and Pass 1's prompt.

**Output:** `reports/task_general/phase4/noanchor/kaggle_run_pass2/`. Pass 1's folder is unchanged.

| File | Contents |
|---|---|
| `pass2.jsonl` | the checkpoint, one row per finished task |
| `generated.jsonl` | the merged 157 |
| `review_pass2.md` | every Pass 2 task |
| `review_sample.md`, `review_flagged.md` | as in Pass 1 |
| `timing.json` | |

**Expected cost and yield:**

- 53 tasks at about 25–60 s per try: about 30–60 min, plus about 5 min of set-up.
- Of the 53 Pass 1 rejections, 15 already have an answer that passes the relaxed rule. Try 1 resends Pass 1's
  request with the same seed, so most of these should come back on the first try.

**The index backup** (`kaggle/index_to_dataset_cell.py`) runs on CPU only, and nothing goes to GitHub. The large files
stay on Kaggle. The first version uploaded to a GitHub Release. It stopped before uploading, because the
repository is public, and it was replaced.

1. It finds the first run's `noanchor_index` in the attached notebook output.
2. It checks the folder against its manifest: complete, 147 states, 281,819 vectors, encoder revision `516f4baf`.
3. It packs one uncompressed tar of about 660 MB.
4. It creates a **private Kaggle dataset** `<user>/noanchor-index-jina-v2` with the Kaggle API, holding the tar, its
   `.sha256` and the manifest. It needs the secrets `KAGGLE_USERNAME` and `KAGGLE_KEY`.
5. It waits until the dataset is ready, downloads the tar back and checks its SHA-256.

Later Kaggle notebooks attach the dataset and extract the tar once.

**Phase A1 scoring therefore runs on Kaggle (CPU) against that dataset.** This environment cannot reach kaggle.com.

### 10.1 Pass 2 results (2026-12-22, code `dcef324f`)

**Session.** 32 min in total: Ollama 54 s, pull 149 s, first load 123 s, the 53 tasks 26.5 min (median 28.3 s per
task).

**Accepted: 48 / 53**, so **152 / 157 in total**.

| Accepted on | Tasks |
|---|---|
| Try 1 (Pass 1's request, under the relaxed rule) | 10 |
| Try 2, with the banned-word hint | 31 |
| Try 3, with the banned-word hint | 7 |

38 of the 48 accepted prompts saw the hint.

**Checks run locally:**

- The 104 Pass 1 rows are identical, apart from `prompt_pass: 1`.
- Every one of the 152 accepted prompts passes its scrubber again: Pass 1's rule for Pass 1, the relaxed rule for
  Pass 2.

**Still rejected (5):**

| Task | Violation |
|---|---|
| p3-hidden-09-na | the name `name`; backticks |
| bd-signature-05 | names `is_generic` |
| bd-signature-06 | names `is_collection` |
| bf-pydantic-ai-fc9eb310 | every word of `result` |
| bf-litestar-6aa278b5 | backticks; a path |

**Accepted per family:**

| Family | Accepted / total |
|---|---|
| bug-fix | 125 / 127 |
| delete | 7 / 7 |
| move | 8 / 8 |
| hidden rename | 7 / 8 |
| signature | 5 / 7 |

**Accepted per repository:** sqlglot 16, aiohttp 15, packaging 15, fastmcp 14, instructor 14, cattrs 14,
pendulum 13, marshmallow 13, litestar 11, scrapy 6, pydantic-ai 5, rich 5, werkzeug 4, arrow 4, pydantic 2.

**Caveat on hint labels.** Under the name-hint classifier, 12 of the 48 Pass 2 prompts are `exact_symbol`:
partial 14, none 22. These use a class name's domain words, which the relaxed rule allows, such as "date and time"
for `DateTime`. The same prompt goes to every engine and arm. Phase A and B report results split by this label.

**Reading.** The prompts that needed a hint still read as symptom reports. In the sample, no prompt names code or a
file.

## 11. The frozen prompt set and Phase A1

### 11.1 Frozen: `harness/experiments/r4/noanchor/frozen_prompts_v1.json` (2026-12-23)

**152 prompts.**

- File sha256 `49bdd6146f49c9db…`; prompt list sha256 `1b4a1c725468e41d…`.
- Source: Pass 2's merged `generated.jsonl`, sha256 `9b85c5bed528500a…`.
- Decision, 2026-12-23: no Pass 3, no change to the scrubber after the fact, no hand-written prompts.

**Composition:**

| Split | Tasks |
|---|---|
| `prompt_pass` 1 / 2 | 104 / 48 |
| `banned_hint_shown` true / false | 38 / 114 |
| Class-word subset (the 12 Pass 2 prompts labelled `exact_symbol`) / the rest | 12 / 140 |
| Family: bug-fix | 125 |
| Family: move | 8 |
| Family: hidden rename | 7 |
| Family: delete | 7 |
| Family: signature | 5 |

The class-word subset uses a class's domain words, such as "date and time" for `DateTime`.

**Excluded by the scrubber: 5 tasks.** No prompt was accepted after Pass 1 and Pass 2. Their last violations are
recorded in the file.

| Task | Last violation |
|---|---|
| `bd-signature-05` | names `is_generic` |
| `bd-signature-06` | names `is_collection` |
| `p3-hidden-09-na` | the name `name`; backticks |
| `bf-pydantic-ai-fc9eb310` | every word of `result` |
| `bf-litestar-6aa278b5` | backticks; a path |

**Not scorable in Phase A1: 2 bug-fixes,** `bf-arrow-016fb9eb` and `bf-sqlglot-43a4a49b`. Their fixes change no
function (module-level code only), so there is no definition to find. They are reported as not scored, not dropped.

### 11.2 Phase A1 (`harness/experiments/r4/noanchor/phase_a1.py`; `kaggle/noanchor_phase_a1_cell.py`, CPU only)

**Engines,** all over the same chunks (BASELINE's lexical tool's chunks, which are also the dense index's):

| Engine | What it is |
|---|---|
| `grep` | prompt content words; distinct-word count, then total count |
| `bm25` | BASELINE's `semantic_search` |
| `dense` | the stored index; queries with the official fp32 `onnx/model.onnx` on CPU |
| `hybrid` | `bm25` + `dense`, RRF k = 60 |
| `prism_t` | arm T's task packet, `ToolLayer._packet` |

PRISM as-is: arm R has no search beyond `grep`, so its row is `grep`.

**Ranking:** best chunk per file (primary), and by chunk.

**Gold:** each task's anchors at its revision.

**Finding rule:** a chunk finds a definition when it holds the definition's first line, or starts inside it. A class
header chunk does not count for a method of the class.

**Metrics:** top-1, top-5, MRR, and recall within 4,000 tokens (chunks cut to 60 lines; 4 characters per token).

**Expansion from each engine's own top-1** (never an oracle seed), scored against the all-affected set (every gold
function present at the revision): recall, precision and size.

| Expansion | Hop 1 | Hop 2 |
|---|---|---|
| `plain` | definitions using the seed's name as an identifier | the same from at most 50 hop-1 names |
| `prism` | `reference_places` resolved rows | the same from at most 50 enclosing definitions |
| `prism_possible` | resolved rows plus PRISM's `possible` calls | the same |

`prism_possible` is what arm R shows the agent, with the possible calls labelled. The test repository shows why both
are needed: `clock.shift(...)` on an untyped receiver is only `possible`.

If an engine's top-1 is not a Python definition (a docs or test file, module code), it gets no expansion. It is
counted as not seeded.

**Paired comparisons:**

- by the rank of the first anchor: better / worse / ties, with an exact sign test;
- the top-5 difference, with a 95% bootstrap CI resampled within repository.

The pairs: dense vs bm25, hybrid vs bm25, hybrid vs dense, bm25 vs grep, prism_t vs bm25, hybrid vs prism_t.

**Splits:** `prompt_pass`, `banned_hint_shown`, the class-word subset, family.

**Integrity check per start state:** 200 chunk texts are rebuilt from the checkout, and their sha256 compared with
the index's.

**Not in A1:** the v2 cards (Phase A2), arm `PRISM_GW_U`, the frozen R4 records.

**Expected runtime:**

- about 3 h of PRISM indexing over the start states (median 18.5 s each, 963 s for the slowest pydantic-ai state);
- plus clones (about 3 min);
- plus chunk tokenising, heaviest for pydantic-ai: 6 states of about 128k chunks, cached across its states.

**Total: about 4–6 h,** inside one 11.5 h session. The run resumes after a stop.

### 11.3 Phase A1 results (2026-12-23, code `63028d62`; `reports/task_general/phase4/noanchor/phase_a1/`)

**Run.** One CPU session, 3 h 40 min; PRISM indexing took 3.25 h of it.

- The index came from Kaggle's unpacked dataset folder. It checked out: 147 states, 281,819 vectors, the dataset
  manifest identical.
- Chunk-text check: 0 mismatches in any of the 152 states.

**Scored: 142 of 152.** 10 have no anchor at their revision:

- 2 change only module-level code.
- 8 have only gold functions that the fix itself added: sqlglot `DorisGenerator` methods and
  `SQLiteGenerator.extract_sql`, pendulum `Interval.__ne__` / `__deepcopy__`, marshmallow `_Missing.__len__`,
  packaging pickle helpers.
- Pre-registration did not anticipate those 8. A class- or file-level anchor would be a possible later secondary,
  not run here.

**Discovery (best chunk per file, 142 tasks):**

| Engine | Top-1 | Top-5 | MRR | Recall@4K |
|---|---|---|---|---|
| grep (= arm R) | 0.014 | 0.070 | 0.049 | 0.054 |
| bm25 | 0.063 | 0.141 | 0.097 | 0.142 |
| dense | 0.155 | 0.289 | 0.214 | 0.305 |
| **hybrid** | 0.127 | **0.338** | 0.210 | **0.317** |
| prism_t (arm T) | 0.085 | 0.218 | 0.144 | 0.215 |

**Paired, by the rank of the first anchor:**

| Comparison | Better / worse | Sign p | Top-5 difference [95% CI] |
|---|---|---|---|
| dense vs bm25 | 52 / 28 | 0.0097 | +0.148 [0.07, 0.23] |
| hybrid vs bm25 | 56 / 14 | < 0.001 | +0.197 [0.14, 0.26] |
| hybrid vs dense | 36 / 27 | 0.31 | +0.049 [−0.02, 0.12] |
| prism_t vs bm25 | 43 / 19 | 0.003 | +0.077 |
| hybrid vs prism_t | 43 / 28 | 0.10 | +0.120 [0.05, 0.19] |

**Why the lexical engines miss: they rank docs and tests first.**

- BM25's top-1 is a docs file (`.md` or `.rst`) in 70 of 142 tasks; grep's in 76.
- Dense's top-1 is a test file in 76 of 142.
- Plain-English prompts match prose and tests. Arm T's packet leaves test files out, and BASELINE's `semantic_search`
  does not.

**Exploratory, post hoc** (decides nothing): the same rankings filtered to non-test Python source, from the stored
top-50 lists.

| Engine | Top-1 | Top-5 |
|---|---|---|
| grep | 0.035 | 0.162 |
| bm25 | 0.099 | 0.204 |
| dense | 0.232 | 0.345 |
| hybrid | 0.246 | 0.373 |
| prism_t | 0.085 | 0.218 |

So T's lead over BM25 is mostly its test and docs filter: at equal filtering, BM25 0.204 against T 0.218. Dense's
lead holds.

**Splits (top-5):**

| Split | grep | bm25 | dense | hybrid | prism_t |
|---|---|---|---|---|---|
| Pass 1 (95) | 0.095 | 0.179 | 0.337 | 0.411 | 0.263 |
| Pass 2 (47) | 0.021 | 0.064 | 0.191 | 0.191 | 0.128 |
| Hint shown (37) | 0.027 | 0.027 | 0.162 | 0.162 | 0.108 |
| No hint shown (105) | 0.086 | 0.181 | 0.333 | 0.400 | 0.257 |
| Class-word subset (12) | 0 | 0.083 | 0.250 | 0.250 | 0.167 |
| The rest (130) | 0.077 | 0.146 | 0.292 | 0.346 | 0.223 |

- **Pass 2 and hinted prompts are harder for every engine.** Lexical engines collapse on them (bm25 0.027 when the
  hint was shown). Dense degrades least.
- This is partly selection: these are the tasks whose natural description used the code's names.
- **The class-word subset shows no lexical inflation:** bm25 0.083 there, against 0.146 on the rest.

**By family (top-5; small n outside bug-fix):**

| Family | Best engines |
|---|---|
| bug-fix (115) | hybrid 0.313, prism_t 0.243, dense 0.235, bm25 0.148 |
| delete (7) | dense 0.571, hybrid 0.571, bm25 0.286, prism_t 0.286 |
| move (8) | dense 0.625, hybrid 0.5; bm25 0.125; grep and prism_t 0 |
| hidden rename (7) | dense 0.429, hybrid 0.286; bm25 and prism_t 0 |
| signature (5) | dense 0.4, hybrid 0.4, prism_t 0.2, bm25 0 |

**Expansion from each engine's own top-1.**

- **Recall over all tasks is low** (0.04–0.26), because the seed is rarely an anchor: grep 2, bm25 9, dense 22,
  hybrid 17 and prism_t 12 of 142.
- **Where the seed is an anchor** (small n):

  | Seed engine (n) | plain recall / precision | PRISM resolved recall / precision | PRISM + possible recall / precision |
  |---|---|---|---|
  | dense (22) | 0.77 / 0.11 | 0.71 / 0.28 | 0.71 / 0.26 |
  | hybrid (17) | 0.83 / 0.11 | 0.75 / 0.29 | 0.79 / 0.22 |

  The name-based graph reaches slightly more of the affected set. PRISM's references are about 2.5 times as precise.
  PRISM's `possible` calls add little.

**Reading (against §4's rule).**

1. **Discovery, not propagation, is the bottleneck.** No engine puts an anchor in the top 5 for more than about a
   third of the tasks.
2. **Dense embeddings beat lexical search** (p = 0.01). BM25 + dense is best overall, but not significantly better
   than dense alone.
3. **PRISM as-is does not discover from plain English.** R is grep, the worst engine. T beats raw BM25 mainly through
   its source-only filter.
4. **The components that beat `CLI-bm25` are dense and hybrid,** so a `prism_search` for arm U would start from
   BM25 + dense over non-test source. A2 will show whether the v2 cards add anything on top.
5. **Once the anchor is found, PRISM's expansion trades a little recall for much higher precision.** That supports
   U's completeness case, but on 17–22 tasks only.
6. **`BASE_IDE` (dense) is the strong baseline.** U must at least match it on discovery for Phase B to test
   completeness rather than search.

## 12. Phase A2 preparation (CPU only; `harness/experiments/r4/noanchor/a2_prep.py`; `reports/task_general/phase4/noanchor/a2_prep/`)

### 12.1 The locked A2 baseline: non-test Python source

This is computed from A1's stored top-50 per-file lists, so cards cannot win merely by skipping docs and tests.

- An anchor past the 50th listed file counts as a miss. The number of tasks whose top-5 could not be decided is shown
  in brackets: at most 2.
- `hybrid_src` is BM25_src and Dense_src fused by RRF (k = 60).
- Recall@4K uses the listed chunks' texts at the revision.

**Discovery, 142 tasks:**

| Engine | Top-1 | Top-5 | MRR | Recall@4K |
|---|---|---|---|---|
| BM25_src | 0.099 | 0.204 (1) | 0.145 | 0.192 |
| Dense_src | 0.232 | 0.345 (2) | 0.283 | 0.335 |
| **BM25_src + Dense_src** | 0.148 | **0.366** | 0.237 | **0.391** |
| PRISM as-is (arm T) | 0.085 | 0.218 | 0.143 | 0.214 |

Unfiltered A1, for reference: BM25 0.141, dense 0.289, hybrid 0.338.

**Paired, by the rank of the first anchor:**

| Comparison | Better / worse | Sign p | Top-5 difference [95% CI] |
|---|---|---|---|
| hybrid_src vs bm25_src | 49 / 15 | < 0.001 | +0.162 [0.09, 0.23] |
| dense_src vs bm25_src | 49 / 18 | < 0.001 | +0.141 [0.06, 0.23] |
| hybrid_src vs dense_src | 22 / 36 | 0.087 | +0.021 [−0.04, 0.08] |
| hybrid_src vs prism_t | 47 / 25 | 0.013 | +0.148 |
| bm25_src vs prism_t | 21 / 28 | 0.39 | −0.014 |

Fusion puts more anchors in the top 5 than dense alone, but ranks the first anchor lower more often than higher.

**Splits (top-5):**

| Split | BM25_src | Dense_src | hybrid_src | prism_t |
|---|---|---|---|---|
| Pass 1 (95) | 0.253 | 0.411 | 0.432 | 0.263 |
| Pass 2 (47) | 0.106 | 0.213 | 0.234 | 0.128 |
| Hint shown (37) | 0.081 | 0.189 | 0.216 | 0.108 |
| Class-word subset (12) | 0.167 | 0.25 | 0.333 | 0.167 |
| delete (7) | 0.286 | 0.714 | 0.571 | 0.286 |
| move (8) | 0.125 | 0.625 | 0.75 | 0 |
| hidden rename (7) | 0 | 0.429 | 0.429 | 0 |
| signature (5) | 0.2 | 0.4 | 0.4 | 0.2 |
| bug-fix (115) | 0.217 | 0.296 | 0.322 | 0.243 |

### 12.2 The 10 tasks A1 could not score, tagged for a later class- or file-level score (`unscored_tags.json`)

Every class and file named exists at its revision.

| Level | Tasks | Anchor |
|---|---|---|
| Class | `bf-pendulum-21caf68d`, `bf-pendulum-c8068a79` | `Interval` |
| Class | `bf-sqlglot-eef45a56`, `-0c79658d`, `-70a5027e` | `DorisGenerator` |
| Class | `bf-sqlglot-fb46cd78` | `SQLiteGenerator` |
| Class | `bf-marshmallow-2b84b56e` | `_Missing` |
| File | `bf-arrow-016fb9eb` | `arrow/locales.py` |
| File | `bf-packaging-f1c57155` | three files |
| File | `bf-sqlglot-43a4a49b` | three parser files |

### 12.3 The size of a v2 card build (`scope.json`, `card_plan.jsonl.gz`)

**What is counted:** every function and method, nested ones included, in non-test Python source at the frozen tasks'
revisions.

| Deduplication | Functions |
|---|---|
| By (repository, body hash) | **51,000** |
| By (repository, path, qualified name, body hash) | 56,838 |

The median function count per state: pydantic-ai 19,849, fastmcp 3,953, sqlglot 3,704.

**pydantic-ai alone is 22,650 unique bodies (44%).** It ships several packages: `pydantic_ai_slim` 11.5k,
`pydantic_ai_harness` 5.2k, `pydantic_ai_pax` 4.1k, `pydantic_clai2` 3.8k.

**Throughput:** the only measured v2 build on Kaggle T4 x2 summarized 555 functions in 615 s, model load and repair
pass included (`reports/prism_summarize_live`, hono). That is 0.90 functions per second.

**GPU time for the full build: about 15.7 h** (17.5 h by the second count), plus model pull, PRISM indexing for the
card context, and checkpoints.

- That is **2 Kaggle sessions and more than half a week's 30 GPU-hour quota.**
- **It is a lower bound.** A v2 card holds context (callers and callees), so its key changes when the context changes,
  even with an unchanged body. Reusing a summary by body hash is an approximation the build would have to adopt
  explicitly. The throughput comes from one TypeScript repository.

**A task-stratified pilot does not save much.** The cards must cover every function in each state, so cost follows
the repositories and states included, not the number of tasks. 53 tasks (all 27 refactors plus 2 bug-fixes per
repository) would still be 27,464 functions, about 8.5 GPU-h.

**A repository-stratified pilot does:**

| Pilot | Tasks | Functions | GPU-h | Families | Pass 2 / hint / class-word |
|---|---|---|---|---|---|
| **P9**: arrow, cattrs, marshmallow, packaging, pendulum, rich, aiohttp, scrapy, sqlglot | **91** of 142 | 12,706 | **about 3.9** (one session) | bug-fix 72, move 8, signature 5, delete 3, hidden rename 3 | 29 / 22 / 9 |
| P6: the first six only | 59 | 4,166 | about 1.3 | no hidden rename | — |

### 12.4 Recommendation, and the A2 design

**Build the P9 pilot first, as a kill switch, before the full build.**

The pilot needs one GPU session for v2 summaries only. It is the same locked pipeline (`qwen2.5-coder:14b`, v2
prompts and lint), with the writer of the prompts kept separate.

**Evaluation on the pilot's 91 tasks, each in the same source-only frame as §12.1, against the same chunks:**

| Index | What it ranks |
|---|---|
| `BM25(cards)` | the v2 summary of each function |
| `Dense(cards)` | the v2 summary of each function, with the same jina encoder |
| **Zero-LLM control** | signature plus docstring of each function, `BM25` and `Dense` (no model, CPU only). It separates "a short natural-language line per function helps" from "the LLM's summary helps" |
| `hybrid_src + cards` | RRF of BM25_src, Dense_src and Dense(cards), against `hybrid_src` alone |
| `hybrid_src + docstrings` | the control fused the same way |

All are paired by the rank of the first anchor, with a sign test, a repository-stratified CI, and the Pass 1 / Pass 2
/ hint / class-word / family splits.

**Kill-switch rule, fixed now, before any card exists:** build the remaining six repositories only if both hold on
the pilot.

1. `hybrid_src + cards` beats `hybrid_src`: more tasks better than worse, sign p < 0.10, top-5 difference > 0.
2. It also beats `hybrid_src + docstrings` in the same sense.

Otherwise the cards are not worth about 12 more GPU-hours, and arm U's `prism_search` is BM25 + dense over source.

**The card index plan is kept** (`card_plan.jsonl.gz`: one row per unique function, with the states that hold it).
A pilot or full build summarizes from it once per body, and the result is reusable in Phase B if the cards pass.

## 13. Phase A2 pilot (`harness/experiments/r4/noanchor/phase_a2.py`; `kaggle/noanchor_a2_pilot_cell.py`)

### 13.1 Top-10, Top-20, Top-50 from A1's stored lists (source only)

**These are lower bounds past Top-10.** A1 kept the first 50 files of each ranking, and after filtering to non-test
source a median of only 16–18 entries remain. The pilot recomputes them from full rankings.

**142 scored tasks (Top-10 / Top-20 / Top-50):**

| Split | BM25_src | Dense_src | BM25_src + Dense_src | PRISM as-is |
|---|---|---|---|---|
| All (142) | 0.246 / 0.268 / 0.275 | 0.387 / 0.423 / 0.423 | 0.444 / 0.486 / 0.514 | 0.268 / 0.303 / 0.359 |
| Pass 1 (95) | 0.305 / 0.326 / 0.337 | 0.442 / 0.474 / 0.474 | 0.526 / 0.558 / 0.589 | 0.305 / 0.358 / 0.411 |
| Pass 2 (47) | 0.128 / 0.149 / 0.149 | 0.277 / 0.319 / 0.319 | 0.277 / 0.340 / 0.362 | 0.191 / 0.191 / 0.255 |
| Hinted (37) | 0.108 / 0.135 / 0.135 | 0.243 / 0.270 / 0.270 | 0.243 / 0.324 / 0.324 | 0.162 / 0.162 / 0.243 |
| bug-fix (115) | 0.252 / 0.261 / 0.261 | 0.330 / 0.365 / 0.365 | 0.400 / 0.452 / 0.478 | 0.304 / 0.330 / 0.365 |
| delete (7) | 0.286 / 0.286 / 0.429 | 0.857 / 0.857 / 0.857 | 0.857 / 0.857 / 0.857 | 0.286 / 0.286 / 0.429 |
| move (8) | 0.375 / 0.500 / 0.500 | 0.750 / 0.750 / 0.750 | 0.750 / 0.750 / 0.750 | 0 / 0.250 / 0.375 |
| hidden rename (7) | 0 / 0.143 / 0.143 | 0.429 / 0.571 / 0.571 | 0.429 / 0.429 / 0.571 | 0 / 0 / 0.286 |
| signature (5) | 0.2 / 0.2 / 0.2 | 0.4 / 0.4 / 0.4 | 0.4 / 0.4 / 0.4 | 0.2 / 0.2 / 0.2 |

**91 pilot tasks:**

| Split | BM25_src | Dense_src | BM25_src + Dense_src | PRISM as-is |
|---|---|---|---|---|
| All (91) | 0.231 / 0.253 / 0.253 | 0.407 / 0.429 / 0.429 | 0.440 / 0.484 / 0.495 | 0.253 / 0.297 / 0.341 |
| Pass 1 (62) | 0.274 / 0.290 / 0.290 | 0.452 / 0.468 / 0.468 | 0.500 / 0.532 / 0.548 | 0.258 / 0.323 / 0.355 |
| Pass 2 (29) | 0.138 / 0.172 / 0.172 | 0.310 / 0.345 / 0.345 | 0.310 / 0.379 / 0.379 | 0.241 / 0.241 / 0.310 |
| Hinted (22) | 0.136 / 0.182 / 0.182 | 0.273 / 0.318 / 0.318 | 0.273 / 0.364 / 0.364 | 0.227 / 0.227 / 0.318 |
| bug-fix (72) | 0.222 / 0.236 / 0.236 | 0.347 / 0.375 / 0.375 | 0.389 / 0.444 / 0.458 | 0.292 / 0.319 / 0.361 |
| delete (3) | 0.333 / 0.333 / 0.333 | 1 / 1 / 1 | 1 / 1 / 1 | 0.333 / 0.333 / 0.333 |
| move (8) | 0.375 / 0.5 / 0.5 | 0.75 / 0.75 / 0.75 | 0.75 / 0.75 / 0.75 | 0 / 0.25 / 0.375 |
| hidden rename (3) | 0 / 0 / 0 | 0.333 / 0.333 / 0.333 | 0.333 / 0.333 / 0.333 | 0 / 0 / 0 |
| signature (5) | 0.2 / 0.2 / 0.2 | 0.4 / 0.4 / 0.4 | 0.4 / 0.4 / 0.4 | 0.2 / 0.2 / 0.2 |

### 13.2 The pilot

**Tasks:** the 91 scored tasks in arrow, cattrs, marshmallow, packaging, pendulum, rich, aiohttp, scrapy and sqlglot,
on **83 start states**. The 10 tasks A1 could not score are not in it; their class- and file-level tags are an appendix
(`a2_prep/unscored_tags.json`).

**Cards.** A v2 card is the function's qualified name, scope, decorators, signature, direct callees and callers,
raises and docstring. It contains no body. Its key is a hash of the model, the prompt and that text, so a function whose
callers or callees changed between states gets a new key. Card keys are identical with and without the tagging stage
(checked on cattrs: 298 cards either way), so states are indexed with `tag=False`.

The cards are built in two stages:

1. **Card table (CPU, local, committed).** `phase_a2.card_table` indexes every pilot state with the locked pipeline's
   own indexer and card builder (non-test source only). It writes the table to `a2_pilot/table/`:
   - every unique card;
   - each card's signature and docstring (the no-LLM control);
   - per state, each function's span and card key.
   The table is committed as gz files whose sha256 values are pinned in the cell. Kaggle does no indexing, because
   aiohttp alone takes about 4.5 minutes per state on CPU.
2. **Summaries (GPU, Kaggle).** `phase_a2.summarize_cards` applies the locked pipeline's own steps to every unique
   card key, once: `summarize_batch` (`BATCH` = 12 cards per request), then `lint`, then `repair` for a flagged
   summary. This matches `build_index` for v2, except that a batch groups the cards of one repository rather than of
   one state. A batch never holds two cards with the same qualified name, because replies are keyed by name. Each
   finished batch is appended to `summaries.jsonl`, which is pushed every 80 batches. A rerun continues from it.

**Exact card-key count.** See §13.4.

**GPUs.** One Ollama server across both T4s, with 2 requests in parallel:

- `qwen2.5-coder:14b-instruct-q8_0` is 15.7 GB and does not fit one 15 GB T4, so two independent workers (one per GPU)
  are not possible with the locked model.
- The earlier hono run used this setup, 1 server on GPUs 0 and 1 with 2 requests in parallel. That is where its 0.90
  summaries per second come from.

**Rankings** (best chunk per file, source only, on the dense index's chunks):

| Engine | What it ranks |
|---|---|
| `bm25_src`, `dense_src` | the code, as §12.1 |
| `bm25_cards`, `dense_cards` | each function's v2 summary |
| `bm25_doc`, `dense_doc` | **no-LLM control**: each function's signature and docstring (the card's own lines), with the same jina encoder (fp32, CPU) |

A function ranking becomes a chunk ranking: each chunk takes the best score of the functions it holds.

**Fusions** (RRF, k = 60):

| Fusion | Lists fused |
|---|---|
| `combined` | `bm25_src` + `dense_src` |
| `combined_doc` | + `bm25_doc` + `dense_doc` |
| `dense_cards_fused` ("Dense_src + cards") | `dense_src` + `bm25_cards` + `dense_cards` |
| `combined_cards` | `bm25_src` + `dense_src` + `bm25_cards` + `dense_cards` |

Cards and the control enter the fusions in the same way. **Metrics:** Top-1/5/10/20/50, MRR and recall@4K, with the
same splits as before.

### 13.3 Pre-registered kill switch (fixed 2026-12-23, before any card exists; `phase_a2.KILL_SWITCH`)

On the 91 pilot tasks, `combined_cards` is compared separately with each of **`dense_src`, `combined` and
`combined_doc`**.

- **Primary, Top-5.** Per task: a hit in the top 5 or not. `combined_cards` must have more tasks where only it hits
  than where only the comparator hits, with a two-sided exact sign test p < 0.10.
- **Guardrails.** Its Top-1 rate and its MRR must not be lower than the comparator's by more than 0.02.

**Decision:**

- Pass against all three: summarize the other 6 repositories.
- Fail against any: stop. Arm U's `prism_search` is BM25 + dense over source.

`dense_cards_fused` and the standalone card and control rankings are reported but decide nothing.

**Why Top-5 and not recall@4K:** Top-5 was the primary in A1 and §12. Recall@4K depends on chunk sizes, so it would
reward short functions.

### 13.4 Exact card-key count and runtime (card table built 2026-12-23; `a2_pilot/table/card_table.json`)

The real v2 keys of the 83 pilot states, with callers and callees in each card:

| Repository | States | Functions per state (median) | Unique card keys |
|---|---|---|---|
| arrow | 2 | 171 | 228 |
| cattrs | 12 | 277 | 593 |
| marshmallow | 12 | 256 | 546 |
| packaging | 14 | 548 | 860 |
| pendulum | 10 | 394 | 893 |
| rich | 4 | 965 | 1,326 |
| aiohttp | 14 | 1,608 | 2,167 |
| scrapy | 5 | 1,792 | 3,074 |
| sqlglot | 10 | 3,681 | 4,201 |
| **All** | **83** | | **13,888** |

- That is **13,888** unique keys, against the body-hash estimate of **12,706** (+9.3%).
  - A function whose body is unchanged still gets a new key when its callers or callees change between states.
  - 10,759 distinct qualified names; 5,428 cards share a name with another card.
- The cards form **1,159 batches** of up to 12. 1,156 of them are full, because a batch never holds two cards of the
  same name.
- **GPU runtime:** 13,888 ÷ 0.90 summaries per second (the hono rate on the same setup: one server on both T4s, 2
  requests in parallel) = **15,400 s, about 4.3 h**.
  - Setup adds about 15 minutes (Ollama, the 15.7 GB model, 9 clones).
  - Step 2 (CPU) adds about 20–40 minutes. It encodes about 14k summaries and the signature + docstring texts once
    each, with jina fp32 on CPU.
- **Total about 5 h**, which fits one 12 h Kaggle session. Even at 0.6 per second it would be about 6.4 h for the
  cards.
- **Resume:** `summaries.jsonl` is pushed every 80 batches (about 960 cards), and a rerun continues from the pushed
  copy. A session stopped early therefore loses at most about 20 minutes.

### 13.5 Pilot result (Kaggle, 2026-12-23/24, code `a8f16aa6`; `a2_pilot/run/`): **kill switch FAIL**

**Run.**
- All 13,888 cards were summarized: 0 failed, 148 repaired, 242 flagged by the lint.
- Speed was 0.79 summaries per second (17,680 s, about 4.9 h on GPU), against 0.90 assumed.
- The CPU evaluation took 1,417 s. The whole run took 5.4 h in one session.
- All 91 tasks were scored, with 100% card coverage.

**Pre-registered test** (Top-5, `combined_cards` against each comparator):

| `combined_cards` vs | Top-5 wins / losses | sign p | Top-1 (arm / comparator) | MRR (arm / comparator) |
|---|---|---|---|---|
| `dense_src` | 13 / 10 | 0.68 | 0.187 / 0.242 | 0.274 / 0.297 |
| `combined` | 13 / 9 | 0.52 | 0.187 / 0.242 | 0.274 / 0.298 |
| `combined_doc` | 9 / 7 | 0.80 | 0.187 / 0.187 | 0.274 / 0.264 |

`combined_cards` loses on every comparison. The primary test is not significant, and the Top-1 guardrail fails
against `dense_src` and `combined`.

**Decision (as pre-registered):** stop. No cards are built for the other 6 repositories. Arm U's `prism_search` is
BM25 + dense over source.

**Secondary results (decide nothing):**
- Dense over cards alone is about even with dense over source:
  - Top-5 0.396 vs 0.363 (16 / 13 tasks, p = 0.71);
  - Top-1 0.242 vs 0.242.
- Cards beat the no-LLM control (signature + docstring): `dense_cards` vs `dense_doc` Top-10 18 / 7, p = 0.04.
  However, the control is itself weaker than dense over source.
- In the chunk-level fusions, equal-weight RRF with BM25 *lowers* Top-1: `combined` 0.242 = `dense_src`, and
  `combined_cards` 0.187. BM25 over source is weak (Top-5 0.187).

**Post-hoc fusion check** (`a2_posthoc.py`; `a2_pilot/posthoc_fusion.txt`). This fuses the stored per-file top-20
lists, as §12.1's `hybrid_src` did, instead of the chunk lists.
- **Lenient rule** (a fused file counts if any chunk any engine listed for it finds the target): `combined_cards` reaches
  Top-5 0.582 against `dense_src` 0.363.
- That gain is a judging artifact. More fused lists put more chunks on each file, so more fused lists give more
  chances to hit.
- **One chunk per fused file:** Top-5 0.374 vs `dense_src` 0.363 (7 / 6 tasks, p = 1).
- **Gold file only:** 0.879 vs 0.857 (3 / 1, p = 0.63).
- The FAIL holds under both stricter rules.

**What the pilot shows for arm U:**
- With dense over source, the gold *file* is in the top 5 for 86% of tasks. The gold *function's chunk* is in the top 5
  for only 36%.
- So discovery mostly fails inside the right file, not in choosing the file. This argues for `prism_search` returning
  files, with PRISM's outline and symbol tools used to find the function inside each file, rather than for more ranking
  signals.

## 14. Cards as navigation context: 0-GPU checks and a pilot-only ablation (2026-12-24; `a2_nav.py`; `a2_nav/`)

The A2 search verdict (§13.5, `adba176f`) stands. The 13,888 pilot cards are kept. No cards are made for the other 6
repositories.

The hypothesis tested here is narrower than §13. The v2 summary, shown next to each signature in a file outline and in
a PRISM graph-neighbour list, helps the agent pick the right function in files it has already been shown. Cards never
replace a function body; the agent still reads the body before editing.

### 14.1 File-level retrieval, all 142 tasks (A1's stored per-file top-50 lists, non-test source)

A hit is any gold anchor's file.

| Engine | All 142: Top-1 / 5 / 10 | Pilot 91: Top-1 / 5 / 10 | Held-out 51: Top-1 / 5 / 10 |
|---|---|---|---|
| BM25_src | 0.282 / 0.620 / 0.725 | 0.319 / 0.681 / 0.802 | 0.216 / 0.510 / 0.588 |
| **Dense_src** | **0.486 / 0.810 / 0.873** | **0.527 / 0.857 / 0.923** | **0.412 / 0.725 / 0.784** |
| BM25+Dense, file RRF (ties to dense) | 0.458 / 0.775 / 0.866 | 0.505 / 0.813 / 0.912 | 0.373 / 0.706 / 0.784 |
| BM25+Dense, §12 `hybrid_src` formula | 0.261 / 0.746 / 0.852 | 0.275 / 0.780 / 0.912 | 0.235 / 0.686 / 0.745 |

**Right file, wrong function.** When the gold file is in Dense's top 5, that file's best chunk is not the gold function
in 66 of 115 tasks: 45 of 78 pilot and 21 of 37 held-out.

**Per repository** (median non-test Python files over the task states; Dense file Top-5):

| Split | Repository (tasks): files, Top-5 |
|---|---|
| pilot | arrow (3): 11, 1.00 · marshmallow (12): 19, 1.00 · packaging (14): 40, 1.00 · cattrs (14): 50, 0.79 · aiohttp (15): 88, 0.87 · pendulum (11): 116, 0.82 · rich (5): 124, 1.00 · scrapy (6): 185, 0.83 · sqlglot (11): 191, 0.55 |
| held-out | werkzeug (4): 106, 0.75 · pydantic (3): 116, 0.33 · instructor (14): 340, 0.79 · fastmcp (14): 497, 0.86 · litestar (11): 709, 0.55 · pydantic-ai (5): 1,366, 0.80 |

The held-out repositories are larger (106–1,366 files against 11–191), and file Top-5 drops from 0.86 to 0.73.

**Functions in the gold files** (all `def`s, nested included):
- Per gold file (182 files): median 20, p75 49, p90 96, max 467.
- Per task (its largest gold file): median 27, p75 59, p90 100.
  - 58% of tasks have 20 or more functions in a gold file; 30% have 50 or more; 11% have 100 or more.
  - The pilot is median 34 (p90 110); held-out is median 14 (p90 93).
- So for most tasks the right file is a long list in which an annotated outline could plausibly help.

**Why `Combined` Top-1 is 0.242 in A2 but 0.148 in A1** (§12.1, function level):
- **§12 `hybrid_src`** fused each engine's *best chunk per file* (top 50), keyed by `(path, lo, hi)`, with ties broken
  alphabetically.
  - When BM25's and Dense's first chunks differ (61 of 142 tasks), both score exactly 1/61. The alphabetical path
    then decides Top-1, so the weak BM25 pick wins about half the time.
  - A file whose BM25 and Dense best chunks differ is also split into two entries.
  - Result: 0.148 on 142 tasks, 0.143 on the 91 pilot tasks.
- **A2 `combined`** fused the *complete* chunk rankings of all source chunks. Every chunk gets a score from both lists,
  so exact ties are rare.
  - Its 0.242 equals Dense's 0.242 by coincidence: 22 hits each, only 13 shared. Its first chunk differs from Dense's
    on 65 of 91 tasks.
- **Keep:** A2's full-ranking formula wherever a fusion is needed. Retire the §12 formula: it was a tie-breaking
  artifact.
- But no fusion beats Dense_src alone, at file or function level. Arm U's file ranking should therefore be
  **Dense_src**, with BM25 as a separate exact-word tool. This refines §13.5's "BM25 + dense".

### 14.2 What the v2 cards carry (all 13,888 pilot cards, plus a 10-card spot check of gold functions)

**Card structure.** A v2 card has no body. The summary is the summarizer's one sentence written from the qualified name,
scope, signature, callees, callers and docstring. Only 32% of pilot functions have a docstring.

**Size.** Summary median 15 tokens (p90 21). A docstring's first line: median 14 tokens (p90 30).

**New words.** The median share of a summary's content words that are not in the card's own text:
- 0.40 overall;
- 0.25 when the function has a docstring;
- 0.44 when it has none.
The new words are mostly generic verbs ("processes", "handles", "creates") and synonyms of the name.

**Spot check** (`a2_nav/card_content.json`, seed 907, the gold functions of 10 pilot tasks):

| Function | Docstring | Summary | Verdict |
|---|---|---|---|
| packaging `DependencyGroupResolver._parse_group` | none | "Parses a group into requirements or includes, collecting errors if any." | signature + callee names, re-worded |
| pendulum `_helpers.local_time` | yes | "Converts UNIX time to a local time tuple." | the docstring, shorter |
| cattrs `gen.make_dict_unstructure_fn` | yes | "Generates a function to convert an attrs class or dataclass to a dict." | the docstring; the task's override behaviour is only in the signature (`**kwargs: AttributeOverride`) |
| cattrs `typeddicts.make_dict_structure_fn` | yes | "Creates a function to convert a dictionary to a TypedDict." | the docstring; drops `_cattrs_detailed_validation`, the task's topic |
| packaging `Metadata._write_metadata` | yes | "Writes metadata to RFC822 message." | the name |
| aiohttp `WebSocketReader._handle_frame` | none | "Processes a WebSocket frame, handling different opcodes and payloads." | the name; **drops** the decompression callee, the task's topic |
| aiohttp `AbstractCookieJar.host_only_cookies` | yes | "Returns cookies that are host-only from the cookie jar." | the docstring |
| aiohttp `BodyPartReader.read_chunk` | yes | "Reads a specified size of data chunk from the body part." | the docstring; **drops** `_read_chunk_from_length`, the task's topic |
| sqlglot `TokenizerCore.__init__` | none | "Initializes a tokenizer with token types, keywords, quotes, …" | the parameter list |
| rich `_pick.pick_bool` | yes | "Picks the first non-null boolean value, defaulting to the last value if none found." | the docstring |

**Verdict:**
- The summaries are short paraphrases of name, signature and docstring. With no body, they cannot describe behaviour.
  The one behavioural signal a card holds, its callee names, is usually left out of the sentence. In 3 of 10 cases the
  callee was the one that mattered for the task.
- Where a docstring exists, the card adds nothing over its first line. Where none exists (68%), it adds a readable
  sentence built from the name and parameters.
- Expect a small effect, if any. §14.3 measures it rather than assuming it.

**Outline cost of the Top-5 files** (A2's Dense_src lists; one line per function, `line: name(signature)`):

| Presentation | Median tokens | p90 | Max | Tasks over 16K |
|---|---|---|---|---|
| (a) bare | 2,846 | 6,739 | 18,527 | 1 |
| (b) + docstring first line | 3,932 (+38%) | 8,412 | 20,221 | 3 |
| (c) + v2 summary | 5,392 (+90%) | 13,247 | 36,216 | 9 |

Functions per Top-5 file: median 19, p90 82.

**Docstring defect found** (the locked digest, `src/prism/summaries/digest.py:1604`: `.lstrip("rbuRBU")` after
removing the quotes):
- The leading r/b/u letters of a docstring's own text are stripped: "Returns" → "eturns", "Run" → "n".
- This affects 762 of 2,644 pilot docstrings (29%). They reach the cards, the summarizer's input and the A2 no-LLM
  control.
- It is not fixed here: `src/prism` is frozen, and a fix changes card keys. For §14.3, variant (b) reads docstrings with
  `ast` (correct); the cards keep the defect (a small handicap to (c), recorded).

### 14.3 Proposed pilot-only ablation: annotated outlines (91 pilot tasks; 0 card-generation GPU)

**What is held fixed across the three variants:**
- **Files:** the Top-5 files of A2's Dense_src list per task (`a2_pilot/run/eval.jsonl`), in that order.
- **Outline:** every non-test function of each file at the task's revision, one line `lo: Qualified.name(signature)`,
  from `state_functions` and `cards_meta`.
- **Graph neighbour list:** the direct callers and callees of the first-ranked chunk's function in each file. These are
  PRISM's resolved edges, the same ones in the card's own fields. At most 10 entries per task, each shown as a signature
  line.
- **Length cap:** ≤ 16K outline tokens for (c). For the 9 tasks over it, functions are dropped furthest-first from each
  file's best Dense chunk, and the *same* function set is used in (a) and (b).
- **Context:** `OLLAMA_CONTEXT_LENGTH` 20480, as in Phase B.

**What varies:** the text after each signature, in the outline and the neighbour list alike.
- (a) nothing;
- (b) the docstring's first line (`ast`, correct);
- (c) the v2 summary.

**Probe:**
- **Model:** the agent model `devstral-small-2:24b-instruct-2512-q4_K_M`, with the confirmation study's pinned Ollama
  and flags, temperature 0, fixed seed. It sees the task prompt, the outline and the neighbour list.
- **Reply:** `{"candidates": ["path::Qualified.name", …]}`, at most 3.
- **Order bias:** each (task, variant) runs twice, with the files in Dense order and reversed. A task's score is the
  mean over the two orders.
- **Metrics:**
  - Pick@1: the first candidate is a gold anchor.
  - Pick@3.
  - Parse-failure rate.
  - Tasks whose gold file is not in the Top 5 score 0 in every variant (13 of 91).

**Go / no-go** (fixed before any run; (c) must clear every bar):
1. (c) vs (b): Pick@1 per-task sign test, two-sided p < 0.10, with (c) ahead.
2. (c) vs (a): the same.
3. Effect size: Pick@1(c) − Pick@1(b) ≥ +0.05 over the 91 tasks.
4. Guardrails: Pick@3(c) ≥ Pick@3(b) − 0.02; parse failures ≤ 5% in each variant.

If (c) fails any bar:
- Cards are not used.
- Arm U and BASE_IDE both get the better of (a) and (b): (b) if it beats (a) by the same sign test, otherwise (a).

Secondary, deciding nothing:
- the 78 tasks with the gold file in the Top 5;
- tasks whose gold file has ≥ 20 functions;
- held-out-size files.

**Power, honestly:**
- Roughly 15–25 discordant tasks are plausible. The bar needs a split of about 13 to 5 or better.
- So a true gain under about 8 points will most likely read as no-go. That is the intended conservatism: the cards
  cost 90% more outline tokens than bare and 37% more than docstrings.

**GPU estimate:**
- 91 tasks × 3 variants × 2 orders = 546 calls.
- The confirmation logs show about 2.5 ms per prompt token (prefill plus context) and about 74 ms per answer token on
  T4 x2. Prompts are about 3.4K / 4.5K / 6.0K tokens median for (a) / (b) / (c), plus about 60 answer tokens. That is
  roughly 13 / 16 / 20 s per call, and about 40 s at (c)'s p90.
- **About 2.7 h** of model time, plus about 15 minutes of setup, in one Kaggle T4 x2 session. One order alone would be
  about 1.5 h.
- No card generation. The cell builds every prompt from committed files: card table, summaries, A2 eval lists and the
  clones.

**Parity with BASE_IDE if cards go forward to Phase B:**
- Both arms rank files with the same Dense_src: the same jina index, which BASE_IDE already has.
- Both use the same outline tool and format.
- BASE_IDE's outline carries (b), docstring lines, its IDE-hover equivalent. Arm U's carries (c).
- The neighbour list is PRISM's own (arm U only). In the ablation every variant has it, so the ablation isolates the
  annotation.

**Card cost for the 6 held-out repositories if go:**
- A full build is about 41.8K keys, about 14.8 h at the measured 0.79 per second. pydantic-ai alone is 22.6K functions
  for 5 tasks.
- Cards are only shown for files the agent sees, so build them for each task's Dense Top-10 files instead: 7,331
  functions, about 2.8 h. The Top-5 files alone need 4,604 functions, about 1.8 h.
- An outline of a file without cards falls back to (b), and the run logs each such fallback.

## 15. Decisions after §14, and the navigation probe as built (2026-12-24)

### 15.1 Decisions (user, 2026-12-24)

- **The go bar and the double-order design of §14.3 are approved:** 546 calls, the agent model, one T4 x2 session.
  Not cut to one order.
- **File ranking is locked to Dense_src** wherever `PRISM_GW_U` and `BASE_IDE` are wired next. BM25 stays available
  as a separate exact-word tool, not fused into the ranking.
- **`digest.py:1604` is logged as a production bug**: `docs/prism_known_bugs.md` §2, to fix after this study. `src/prism`
  stays frozen until then.
  - Papers and reports state it as a limitation: the A2 cards were summarized from partly mangled docstrings (29% of
    pilot docstrings; 25 of 160 present gold functions).
  - The A2 FAIL is therefore a result about these cards. It is not evidence that LLM summaries fail in general.

### 15.2 The probe as built (`nav_probe.py`; `kaggle/noanchor_nav_probe_cell.py`; `nav_probe/`)

**Prompts are built locally and committed.** `nav_probe build` writes `nav_probe/prompts.jsonl.gz`: 546 prompts, sha
pinned in the cell, byte-identical on a rebuild. It reads only committed files plus the pilot repositories at the tasks'
revisions:
- the A2 card table;
- `summaries.jsonl`;
- A2's `eval.jsonl` Dense_src lists;
- the frozen prompts.

The Kaggle cell only sends the prompts. It needs no clones, no dataset and no card generation.

**Prompt layout:**
- **System message:** identical in all 546 prompts.
- **User message:**
  - the change request;
  - the Top-5 files, each as an outline: one line per function `lo: Qualified.name(signature)`, plus one bare line per
    class `lo: class Name(bases)`;
  - the neighbour list: callers then callees of each file's best-chunk function, PRISM's resolved edges from the card,
    at most 10, each as `path::Qualified.name(signature)`.
- **What varies:** only the ` -- note` after a function line. The tests strip the notes and check that the three
  variants are then identical, and that the two orders hold the same lines.

**Three choices made while building, before any run:**
1. **Class lines are added, bare, in every variant.** Two tasks' gold is a class (`RouteTableDef`,
   `ClientPayloadError`), and an outline of functions alone could never be right for them. Cards exist only for
   functions, so class lines carry no note in any variant.
2. **Gold = the anchors present at the revision** (A1's rule). 24 of 184 anchors are functions the fix creates; no
   variant could name them.
3. **Overloaded functions are shown under their real name.** The card table names them `f#2`, `f#3`; the outline shows
   `f`.

**Docstrings for (b)** are read with `ast` for all 16,410 shown or neighbour functions, with 0 fallbacks to the
mangled card text.

**Amendment to §14.3, before any run: context 32,768, not 20,480.**
- The 16K outline cap is estimated at 4 characters per token, and whole (c) prompts reach about 19K estimated tokens.
- The model's real token count can be higher. At 20,480, Ollama could silently cut the front of the longest prompts.
  Those are mostly (c), so the cut would bias the probe against cards.
- 32,768 is used for all variants. Each call records `prompt_eval_count`, and a call within 200 tokens of the limit is
  counted as truncated in the report.

**Prompt size (estimated tokens):**

| Variant | Median | p90 | Max |
|---|---|---|---|
| (a) bare | 3,801 | 8,843 | 11,830 |
| (b) + docstring | 4,676 | 9,624 | 12,975 |
| (c) + v2 summary | 6,594 | 15,634 | 19,242 |

**Model and sampling** (pins as in the R4 confirmation study):
- `devstral-small-2:24b-instruct-2512-q4_K_M`, with the model, template and params layers pinned.
- Ollama 0.34.0, one server on both T4s, `NUM_PARALLEL` 1, flash attention, q8_0 KV cache.
- Temperature 0, seed 907, `format: json`, `num_predict` 200.

**Call schedule:** task by task; both orders; the three variants rotated per task, so drift over the session spreads
evenly across variants.

**Resume:**
- `results.jsonl` is pushed every 40 calls.
- An errored call (3 attempts) is retried in the next session.
- The last answered row per call is scored.

**GPU estimate:** about 12.5 / 14.7 / 19.5 s per call for (a) / (b) / (c), at about 2.5 ms per prompt token and about
74 ms per answer token. That is about 2.5–2.7 h for 546 calls, plus about 15 minutes of setup.

### 15.3 The two edge-case audits (`nav_probe/manifest.json`)

- **Mangled docstrings among the gold functions:**
  - 160 gold functions are present at their revisions, and 70 of them have a docstring.
  - 25 of those had a docstring hit by `digest.py:1604` in their card input; 24 are confirmed letter-for-letter.
  - They fall in 18 tasks: bd-delete-10, bd-move-04/05/07, bd-signature-02/03/08, aiohttp 0373445e / 5d49a2be /
    9332972c / ced8133e / e11d2836, arrow 403c29fd, marshmallow 65374df0 / 8f493e66, packaging b1c439b0, rich
    59b1aca6 / 5a999f49.
- **Trimming:**
  - 9 tasks exceed the 16K (c)-outline cap: bd-move-07, bd-move-08, and sqlglot 0a27bf8a, ab03a263, b1528534, c32d7e36,
    c891883e, ebe4585a, f0c46bb2. Between 41 and 595 functions are dropped per task.
  - Trimming **never** drops a gold function. Every present gold function whose file is in the Top 5 is shown (78 of
    91 tasks).
  - The report still gives the 82 untrimmed tasks next to all 91.
- **Docstring split for the report:** a task's first present gold function has a docstring in 41 tasks and none in
  50.

**Report tables** (decision on all 91; the rest decide nothing):
- all 91;
- gold has a docstring (41) / no docstring (50);
- gold file in the Top 5 (78);
- gold file with ≥ 20 functions (60);
- not trimmed (82).

Each table has Pick@1 and Pick@3 per variant, plus paired sign tests (c) vs (b), (c) vs (a) and (b) vs (a).

### 15.4 Navigation probe result (Kaggle, 2026-12-24, code `48f6c70c`; `nav_probe/run/`): **NO-GO**

**Run:**
- 546 of 546 calls answered, 0 truncated. Parse failures: (a) 0.0%, (b) 1.6%, (c) 1.1%.
- Environment as pinned: Ollama 0.34.0, devstral layers, 2 x T4.
- 8,366 s of model time (2.3 h); 2.4 h in all.
- Rescoring the raw replies locally reproduces every number.

**The pre-registered test, all 91 tasks** (Pick@1 per task is the mean of the two orders):

| Variant | Pick@1 | Pick@3 |
|---|---|---|
| (a) bare | 0.269 | 0.440 |
| (b) + docstring | 0.297 | 0.440 |
| (c) + v2 summary | 0.302 | 0.456 |

| Paired, Pick@1 | Wins / losses | Sign p |
|---|---|---|
| (c) vs (b) | 6 / 4 | 0.75 |
| (c) vs (a) | 5 / 1 | 0.22 |
| (b) vs (a) | 6 / 4 | 0.75 |

- **Checks:** both sign tests fail. The gain over (b) is +0.005 against the +0.05 required. The Pick@3 guardrail and the
  parse-failure limit pass.
- **Decision (as pre-registered):** no cards. (b) does not beat (a) either, so **arm U and BASE_IDE both use the bare
  outline (a)**: signatures only, the same format in both arms.

**Secondary results (decide nothing):**

| Subset | n | Pick@1 (a) / (b) / (c) | (c) vs (b) | (c) vs (a) |
|---|---|---|---|---|
| gold has a docstring | 41 | 0.341 / 0.415 / 0.378 | 1 / 3 | 2 / 0 |
| gold has no docstring | 50 | 0.210 / 0.200 / 0.240 | 5 / 1, p = 0.22 | 3 / 1 |
| gold file in the Top 5 | 78 | 0.314 / 0.346 / 0.353 | 6 / 4 | 5 / 1 |
| gold file ≥ 20 functions | 60 | 0.250 / 0.275 / 0.308 | 6 / 2 | 5 / 0, p = 0.06 |
| not trimmed | 82 | 0.268 / 0.299 / 0.305 | 6 / 4 | 5 / 1 |

- The direction matches §14.2's expectation. Docstrings help where they exist; cards help a little where docstrings
  are missing, and in long files. But every split rests on 2–8 discordant tasks.
- The one p < 0.10 (cards vs bare on files with ≥ 20 functions, 5 / 0) is a post-hoc subset among about 15 tests. It is
  a hypothesis for later, not a finding.

**Why the effect is small:**
- The note after a signature rarely changes the model's pick. With the files in Dense order, the first pick is the same
  in (a) and (c) for 72 of 91 tasks, and the same in (a) and (b) for 71.
- The file *order* changes it more often: the first pick differs between the two orders in 25–32 of 91 tasks per
  variant.
- With the gold function shown (78 tasks), the model's first pick is right for only 31–35% of them. The bottleneck is
  choosing among the visible functions, and a one-line note does little for that.

**Costs:**
- Median seconds per call: (a) 12.3, (b) 13.6, (c) 15.9.
- Real tokens are about 1.14 × the 4-characters estimate. The largest prompt was 20,829 tokens: 2 (c) calls for
  sqlglot ab03a263 would have been truncated at the original 20,480, which confirms the §15.2 amendment.

**Limitation:** the cards carry the `digest.py:1604` docstring defect (25 of 160 present gold functions;
`docs/prism_known_bugs.md` §2). This result concerns these cards, built from name, signature, edges and partly
mangled docstrings without the body. It is not a general negative result on LLM summaries.

**What follows for arm U and BASE_IDE:**
- File ranking is Dense_src (§15.1).
- The outline is bare (a) in both arms.
- No more v2 cards are generated.
- The kept pilot cards and both probes stay on record.

## 16. Phase B arms wired: `BASE_IDE` and `PRISM_GW_U` (2026-12-24; 0 GPU; `arms.py`, `ugateway.py`, `phase_b.py`)

### 16.0 Summary-card work: closed for this study (user, 2026-12-24)

These stay on record for future work:
- the 13,888 pilot cards (`a2_pilot/table`, `a2_pilot/run/summaries.jsonl`);
- the A2 search FAIL (§13.5);
- the navigation probe NO-GO (§15.4);
- the `digest.py:1604` defect (`docs/prism_known_bugs.md` §2);
- the post-hoc hypothesis: cards vs bare outlines on files with ≥ 20 functions (5 / 0, p = 0.06).

No arm uses cards.

### 16.1 Tool lists: the exact diff

Both arms share every tool below, with the same descriptions, schemas, order and output formats. Only the last block
differs. Harness code: `arms.py`; the agent loop is r3's, unchanged.

| Tool | BASE_IDE | PRISM_GW_U |
|---|---|---|
| `read_file`, `list_dir`, `grep`, `edit_file` (with `occurrence`), `edit_lines`, `run_tests`, `done` | yes | yes |
| `semantic_search`: **Dense_src**. jina v2 over non-test source chunks; files by best chunk, highest score first, labelled `#1`, `#2`, …, with the best chunk's lines and name. Edited files are re-embedded | yes | yes |
| `lexical_search`: BM25, the exact-word tool. Same chunks, filter, ranking and labels | yes | yes |
| `outline(path)`: signatures only (probe variant (a)), `line: Qualified.name(signature)` and `line: class Name(bases)` | yes | yes |
| `go_to_definition`, `hover` (full docstring), `workspace_symbol` (jedi) | yes | yes |
| `get_errors(path)` (pyflakes, one file) | yes | yes |
| `ast_search` (ast-grep), `run_shell` (read-only, no git history) | yes | yes |
| `find_references`: jedi, a language server's Find All References | **yes** | no |
| `prism_find_references`: PRISM's resolved references, as in arm R. Each place is its whole statement; possible calls are listed apart; text mentions | no | **yes** |
| `prism_change_context`: the contract-first change context, as in arm R | no | **yes** |
| Gateway: mutable target, live worklist, done block, repository-wide post-edit static guard (§16.2) | no | **yes** |

**The delta:** U = BASE_IDE − {`find_references`} + {`prism_find_references`, `prism_change_context`} + the gateway.
- The system prompts are identical apart from those tool lines (tested).
- `prism_read_code` is left out: `read_file` and `go_to_definition` cover it in both arms, which keeps the delta to
  references, the change context and tracking.

**Changes from §2.2, on the user's 2026-12-24 rules:**
- U now has the IDE tools too.
- BM25 is the separate `lexical_search` in both arms, not a stage inside a `prism_search`.
- The outline is shared.

**Search results stay in descending score order, both arms (tested).** §15.4 found that the file order flipped
25–32 of 91 first picks, so this is fixed rather than left to the arm.

### 16.2 PRISM_GW_U's gateway as built (`ugateway.UGateway`; composes the frozen `prism.gateway.Gateway`)

- **No prompt parsing.** The base gateway is built with an empty prompt. It gives arm R's target-free behaviour:
  the static guard after every applied edit (repository-wide), the unparseable-edit block, F3, and the D3 timeout note.
- **Tentative target:** set by a `prism_find_references` / `prism_change_context` answer, and replaced by the next
  such lookup. It is announced once ("if you change `X`'s definition …, PRISM will track every use of it") and never
  blocks.
- **Committed target:** an applied edit commits a definition when parsing it before and after shows one of these:
  - **rename:** the name changed in place;
  - **delete:** the definition is gone;
  - **move:** it is gone, and a top-level definition of that name now exists in a file this run created or edited;
  - **signature:** one positional parameter is no longer positional.

  A body-only edit commits nothing.
- **What a committed target gets:** its own family gateway, started on the pre-edit state. It uses PRISM's places from
  the pre-edit index (`reference_places("path:line")`) and a synthesized internal statement of the change, which the
  model never sees. From then on it behaves as arm R tracking a named target: the live worklist with delta status, the
  done block, look-alike blocks, and compact reference outputs. Several targets can be committed in one run.
- **Dropped:** a target whose change is undone (every place pending again) is dropped, and that is announced.
- **Logged in `finish()`:** every tentative, commit, drop and unresolved event.

**Possible references (calls matched only by name): listed apart, labelled low-confidence; never pending, never
blocking `done`.**
- This is arm R's existing behaviour: the menu's `prism_find_references` and the gateway's R2 uncertainty report.
  So it needs no new code and matches the arm spec exactly.
- Omitting them by default would change R's output format for a small gain: A1's `prism_possible` added almost no
  recall.

**Known limits, tested or stated:**
- Commits come from definition edits only. Editing call sites alone commits nothing.
- A move is recognized only when the new definition exists before the old one is removed. Removing it first
  commits a delete.
- Method deletes keep R's word rule.

### 16.3 Parity and pins (both arms identical)

**Model, harness and caps:**
- `devstral-small-2:24b-instruct-2512-q4_K_M` with the confirmation study's layer pins; Ollama 0.34.0; one server
  across both T4s, 1 request at a time.
- Harness version 3, as the confirmation study: `--raw-tools --phase1 --feedback --guards --edit-fix --record-final`,
  loop mask off.
- Turn cap 60; token budget 1,000,000 (`R3_BUDGET_TOKENS`); the tool output caps are r3's.
- **Context window 32,768** (`arms.install()` sets the loop's and `mistral_raw`'s `NUM_CTX`, in this process only;
  tested and undone in tests).

**Index and encoder:**
- The dense index is the frozen `noanchor-index-jina-v2` dataset.
- Queries use fp32 `onnx/model.onnx` on CPU, the A1 setting.
- PRISM's working index is built in both arms with arm R's settings (incremental, lazy tags), so the session-refresh
  cost is matched.

**Test visibility and the done gate (§2.4), every arm:**
- A bug-fix task's `start_patch` (its fail-to-pass tests) becomes part of the hidden patch.
- The visible expectations are the pass-to-pass tests that exist at the parent (`phase_b.prepare`).
- The done gate is `NoAnchorGate`: visible pass-to-pass regressions and build failures only. It never names the
  target, the task or a hidden test (tested), plus the harness's neutral binding check.

**One deviation from the confirmation flags: no progress ledger** (`--ledger`), in either arm. Its goal line names a
delete task's target, and it counts the hidden fail-to-pass tests.

### 16.4 Phase B scope: all 152 frozen prompts; the 142 subset alongside

- **The pre-registered primary runs on all 152 tasks:** U vs BASE_IDE on all-affected resolution (§5), one seed.
  - Phase B grades end-to-end, by hidden tests and the static guard. A task does not need a function-level anchor to
    be graded.
  - So the 10 tasks A1 could not score (module- or new-function-level anchors) are fair Phase B tasks.
- **The 142 A1-scored tasks are reported alongside**, with the anchor-discovery log (§5.2), whose anchors exist only
  for them.
  - For the 10, the log uses the class- and file-level tags of `a2_prep/unscored_tags.json`.
- **Composition:** 125 bug-fix, 8 move, 7 rename_hidden, 7 delete, 5 signature.
- **Power (§5.1):** about 0.75 at +8 pp with 13% discordance. As before, Phase B is powered only for large effects.
  - **The assumption, stated:** 13% of tasks are discordant (one arm resolves, the other does not). That is R4's
    observed rate, 12 discordant of 90 task-seed pairs in the confirmation study (`power.py` `NO_ANCHOR_DISCORDANCE`).
  - On 152 tasks that is about **20 discordant tasks**. +8 pp means about **16 go to U and 4 to BASE_IDE** (81% one
    way): `p01 = 0.105`, `p10 = 0.025` per task.
  - The test is the paired sign-flip test, two-sided α = 0.05, one seed. Simulated with `power.simulate(152, 1, 0.025,
    0.105, 0)`, 4,000 replicates: **0.753** (+6 pp: 0.452; +10 pp: 0.949). The 0.74 quoted earlier is within
    simulation error.
  - At 20% discordance (30 tasks), the same +8 pp (65% one way) gives only about 0.54 (§5.1).

### 16.5 Cost

Basis: the confirmation study's measured seconds per run on this hardware and model (`reports/r4/confirm_shard*`,
90 runs per arm, turn cap 60):
- the PRISM arm: mean 598 s, median 293 s;
- BASELINE_LSP: mean 326 s, median 251 s.

No-anchor runs add discovery turns and a 32K window, assumed here at ×1.2 to ×1.5.

| | Per task (both arms) | 152 tasks |
|---|---|---|
| Low (×1.2) | 1,109 s | **47 GPU-h** |
| High (×1.5) | 1,386 s | **59 GPU-h** |

- That is **5–6 Kaggle T4 x2 sessions** of at most 11 h each, sharded by task with both arms of a task in one block
  and their order alternating.
- With Kaggle's 30 GPU-h weekly quota, that is **about 2 weeks**.
- **Option, decided after the smoke test, not before:** `OLLAMA_NUM_PARALLEL=2`, running a task's two arms at once.
  It could cut this by about 40% if the T4s keep up. It is equal for both arms, and it changes wall-clock only, a
  secondary metric.

### 16.6 Smoke test / pilot kill switch (pre-registered; `phase_b.smoke_tasks()`, seed 910)

**Tasks (16):**
- **8 bug-fix**, one per repository: cattrs 4c20ab73, marshmallow b4bdecd4, packaging 5a7d3386, litestar c5133fbd,
  instructor e9d5b84c, pendulum 0a884dd3, sqlglot b1528534, aiohttp 0373445e;
- **2 of each refactor family:** p3-hidden-10 (werkzeug), p3-hidden-07 (scrapy), bd-delete-05, bd-delete-08,
  bd-signature-02, bd-signature-03, bd-move-05, bd-move-07.

All 16 are A1-scored.

**Size:** × 2 arms = **32 runs, about 5–6 GPU-h, one session.**

**It checks plumbing, not efficacy.** Each check must pass before the full sweep:
1. **No infrastructure failures:** 0 harness errors (`.error.json`) and 0 `model_error` ends in 32 runs (one infra
   re-run allowed).
2. **No tool failures:** no call answered "unknown tool", and no tool raised. Every discovery tool is reached at least
   once in each arm across the pilot; tool usage is reported per arm.
3. **Context:** no call over 32,768 − 4,096 prompt tokens. p50/p95 prompt tokens and stubbed turns are reported per
   arm.
4. **Leak audit:** 0 harness messages (gate, gateway, tool notices) contain a gold anchor's name, the target, or a
   hidden test's name, in either arm.
5. **U's gateway:** on its 8 refactor runs, every applied edit that renames, removes, moves or re-signs a definition
   yields a commit (or a logged `target_unresolved`). 0 gateway exceptions.
6. **Latency:** measured mean seconds per run per arm, projected to 152 tasks. Above 70 GPU-h: stop, and decide the
   turn cap or the parallel option before the sweep.

**The pilot's outcomes are reported descriptively and decide nothing.** The pilot runs are not part of the Phase B
analysis: the full sweep reruns all 152 tasks, the 16 included, on seed 911.

### 16.7 Built since (§16.8)

1. The anchor-discovery log and leak audit (§5.2; checks 4 and 5): `smoke_audit.py`.
2. The smoke-test Kaggle cell: `kaggle/noanchor_phase_b_smoke_cell.py`.

**Tests:** `tests/test_noanchor_arms.py`, 12 tests:
- menu parity and the prompt diff;
- other arms unchanged, and the window;
- each discovery tool, including re-embedding after an edit;
- U's commit, block, drop and two-target behaviour for rename / delete / signature / move;
- the neutral gate;
- the task conversion and the smoke set;
- **both arms end to end** through `phase_b.run` with a scripted model: every tool answered; U blocks the first
  `done` until the rename's uses are fixed.

### 16.8 Smoke test, tightened before any run (user, 2026-12-24; 0 GPU)

The user approved §16 and asked for five tightening checks before the smoke cell. Sequential execution
(`OLLAMA_NUM_PARALLEL=1`) stays.

#### 16.8.1 Workspace isolation: the hidden tests are not on the agent's disk (`isolation.py`; all 152 tasks)

**Method.** Each task's start state is built exactly as `phase_b.run` builds it: a worktree of the clone at the parent,
the start patch (empty for bug-fix tasks), the after-index patch. Then:
- **Disk.** Every fail-to-pass test is classified by file and class (AST) as new or already defined at the start. Every
  hidden name (a fail-to-pass test function absent at the start, and every test file the hidden patch creates) is
  searched as a whole word over every file of the tree, tracked or not, `.git` excluded.
- **Leaked additions.** A fail-to-pass test the hidden patch adds must not already be defined at the start in its file
  and class.
- **The agent's tools.** The same names through r3's `grep` and `list_dir`, and through `run_shell`
  (`grep -rnw`, `git grep -nw`, `find -name`), with the guard below and r3's read-only rules.
- **Escapes, through `run_shell`:**
  - `git show <fix commit>` and `git log --all`;
  - `cat ../…`, `grep -r NAME /`, `find / -name FILE`;
  - `cat $HOME/…` and `ls ~`.

  Every one must be refused.

**Result, all 152 tasks (local clones of the 15 repositories; `reports/task_general/phase4/noanchor/phase_b/
isolation_all.json`; `tests/test_noanchor_smoke.py` checks the committed report): 152 / 152 pass.**

| Family | Tasks | Fail-to-pass tests | New: absent at the start | Already defined: body changed | Already defined: body untouched (in a visible file) | Hidden test files absent |
|---|---|---|---|---|---|---|
| bug-fix | 125 | 888 | **280** | 72 | 536 in 7 tasks (**0**) | 12 / 12 |
| rename_hidden | 7 | 57 | 7 | 41 | 9 in 1 task (9) | 7 / 7 |
| move | 8 | 92 | 8 | 3 | 81 in 5 tasks (81) | 8 / 8 |
| signature | 5 | 5 | 5 | 0 | 0 | 5 / 5 |
| delete | 7 | 0 | 0 | 0 | 0 | 0 (pass-to-pass and absence checks only) |

Tests are counted once per test function, by file and class; parametrised ids collapse into one.

**What the table shows:**
- **No new hidden test is on disk or reachable by any tool**, in any task. In all 152:
  - every bug-fix start patch is empty;
  - every hidden name searched for (the new tests' names) finds nothing through `grep`, `list_dir` or `run_shell`;
  - no test the hidden patch adds is defined at the start;
  - every escape is refused.
- **An "already defined" fail-to-pass test** is a test of the repository that the fix's test patch edits. At the start
  it is in its old form, so it carries no hint of the fix.
- Every bug-fix task with such a test edits its body, except the 7 tasks below.

**One new rule: `run_shell` stays inside the working tree (both arms; `arms.shell_guard`).**
- **Why.** r3's `run_shell` checks commands but not paths. `cat ../../…`, `grep -r NAME /` or `find /` could read the
  SCE checkout, whose task files hold every hidden patch, or the clone's object store.
- **The guard.** No absolute path, no `..` component, no `~`, no `$` expansion outside single quotes, and no relative
  path whose real location is outside the tree.
- **Allowed:** the pattern of `grep` / `rg` / `awk` (and an `-e` pattern) is not a path. So `awk '/x/ {print $1}' f`
  and `rg '/api' src` still work.
- **Parity.** It is the same in both arms. r3's tool is unchanged, because the guard is in `NoAnchorLayer`.
- The other tools already refused paths outside the tree in r3 (`SharedTools._path`).

**Can agents run reproduction commands? Not through `run_shell`.**
- It is read-only by design, in r3 and here. `python`, `pytest` and any interpreter are refused (the allowed commands
  are `ls cat head tail wc find tree rg grep file stat du sort uniq cut awk git echo pwd basename dirname nl tr
  diff`; `git` is tree-only).
- **The reproduction route is `edit_file` + `run_tests`:** create a scratch test file and run it with
  `run_tests(files=[...])`, which accepts any test file in the tree. Arbitrary Python runs that way, so an agent can
  verify a fix without any hidden test.
- **Known limit, both arms:** a scratch test is executed code, not a sandbox, and could read outside the tree. The leak
  audit flags any agent call whose arguments name such a path or the task files (`snoop`, check 4 (c)).

**A residual channel, recorded and not closed.**
- In 7 bug-fix tasks, the hidden patch changes a test file (a fixture, an import or a parameter list) but not the body
  of some of its fail-to-pass tests. That is 536 tests (bf-aiohttp-5d49a2be 236, bf-aiohttp-0373445e 130,
  bf-packaging-4d7875f8 99, bf-litestar-aea23e62 27, bf-litestar-081f2cf9 16, bf-aiohttp-79128334 16,
  bf-litestar-686d14fc 12). They exist at the start in the same form.
- None of those files is in the visible `run_tests` set. An agent reaches them only by naming the file in
  `run_tests(files=[...])`.
- Whether they then fail at the start is unknown without running them. Running an existing test of the repository is
  the arm's own discovery under §2.4 rule 5, and it is the same for both arms.
- **One such task is in the smoke set (`bf-aiohttp-0373445e`, 130 tests).** The smoke's anchor log shows whether an
  agent reaches them.
- In the refactor tasks, the matching cases (90 tests in 6 move / rename tasks, in visible files) are tests whose
  import line the hidden patch rewrites. They pass at the start, so they carry no signal.

#### 16.8.2 The smoke draw stresses the largest repositories (`phase_b.smoke_tasks`)

**The seeded draw (§16.6) already met the request:**
- litestar (held-out, 2,406 functions per state) and sqlglot (3,704);
- three Pass 2 prompts (pendulum, sqlglot, aiohttp), two of them with a banned hint shown.

**But it missed pydantic-ai,** by far the largest repository: 19,849 functions per state, 8× litestar, and the RSS
outlier of Phase 2.5.

**Rule added (`SMOKE_LARGE_REPO`):** the largest repository must be among the 8 bug-fix repositories.
- If the draw missed it, its first task in the draw's order replaces the draw's pick from the smallest repository:
  marshmallow, 259 functions.
- The refactor draw is unchanged.

| Bug-fix task | Repository (functions / state) | Split | Prompt |
|---|---|---|---|
| bf-cattrs-4c20ab73 | cattrs (283) | pilot | Pass 1 |
| **bf-pydantic-ai-26af64a2** | **pydantic-ai (19,849)** | held-out | **Pass 2, banned hint shown** |
| bf-packaging-5a7d3386 | packaging (552) | pilot | Pass 1 |
| bf-litestar-c5133fbd | litestar (2,406) | held-out | Pass 1 |
| bf-instructor-e9d5b84c | instructor (1,336) | held-out | Pass 1 |
| bf-pendulum-0a884dd3 | pendulum (423) | pilot | Pass 2 |
| bf-sqlglot-b1528534 | sqlglot (3,704) | pilot | Pass 2, banned hint shown |
| bf-aiohttp-0373445e | aiohttp (1,639) | pilot | Pass 2, banned hint shown |

**In total:**
- 4 Pass 2 prompts, 3 with the banned hint shown;
- 3 of the 4 largest repositories;
- the refactor half adds sqlglot again (bd-move-07) and werkzeug.

**Refactor tasks, unchanged:** p3-hidden-10-na, p3-hidden-07-na, bd-delete-05, bd-delete-08, bd-signature-02,
bd-signature-03, bd-move-05-na, bd-move-07-na.

#### 16.8.3 Check 5, defined, and delete-before-create moves

**Check 5 fails only if the agent *applied* a definition-changing edit that PRISM_GW_U did not commit.** Specifically:
- a `def_change` event with status `unresolved`; or
- a definition renamed, removed, moved or re-signed in the final tree (start tree vs final tree, `ugateway.classify`,
  recorded for both arms as `def_changes`) with no `target_commit`; or
- a gateway exception.

**A run that never makes such an edit passes.** It is checked on all 16 U runs, with the refactor runs reported apart.

**The gateway now records every applied definition change (`ugateway.py`):**
- It classifies the *real* result of every applied edit: the pre-edit text vs the file after the edit. It also still
  predicts from the simulated edit in `before`, as built.
- This closes a gap. An edit the harness applies with its whitespace fix (`edit_fix`) cannot be simulated, so it used
  to commit nothing, silently. It is now classified from the real result, and committed or logged.
- Each change is a `def_change` event (`candidate` / `already_tracked` / `unresolved`).
- A family gateway that finds no target is now logged as `target_unresolved`, not dropped silently.
- An edit carrying `confirm: true` is classified too. Before, it skipped classification.

**Delete-before-create moves** (the agent removes the function before writing it in the new module):
- The gateway commits a `delete`; the final tree shows a `move`.
- That counts as committed: the uses are tracked, as a delete's.
- **The move audit** (`smoke_audit.json` `move_audit`) reports per move run:
  - the final-tree family and the commit families;
  - whether it was delete-before-create;
  - every `done` the gateway blocked after it, with the message;
  - the outcome.
- Totals: U move runs, delete-before-create runs, and blocks after it.
- Whether a block was spurious is judged by hand from those messages: a delete's worklist wants each use removed, a
  move's wants it re-imported.

#### 16.8.4 Resources, latency and checkpoints (check 6)

**Measured per run:**
- **Wall seconds:** the cell's `pilot_runs.jsonl`.
- **Turns and tokens:** the run summary.
- **Peak RSS of the run's process tree, and peak system RAM:** sampled every 5 s with `psutil`.
- **Peak GPU memory:** the sum over both T4s, from `nvidia-smi`.
- **Dense search (`DenseSearch.stats`):** queries and their seconds, chunks re-embedded, re-embed seconds (total and
  maximum), and the most edited files at once.
- **Per-tool latency** (mean and maximum per call): jedi's `go_to_definition`, `hover` and `workspace_symbol`,
  `find_references`, PRISM's lookups, and `semantic_search`.

**Projection.** 152 × (mean BASE_IDE + mean PRISM_GW_U seconds) gives GPU-hours, with sessions of 11 h minus 0.5 h of
setup. Above 70 GPU-hours fails check 6.

**The index and encoder:**
- The cell mounts `noanchor-index-jina-v2` and checks it: 147 states, 281,819 vectors, the encoder revision.
- It downloads the encoder's fp32 ONNX file and tokenizer, sha-checked against the index manifest.
- It checks that every smoke start state is in the index.
- Each run's queries embed on CPU in the run's process. The model is on the GPUs.

**Checkpoints and retries:**
- Results are pushed every 15 minutes and after every block.
- A rerun of the cell resumes; finished runs are never repeated.
- A run that exits with an error is re-run once, which is the one infrastructure re-run check 1 allows. Both attempts
  are in `pilot_runs.jsonl`.

#### 16.8.5 Also added (both arms alike, recorded by the smoke run)

**A tool call whose arguments do not fit the tool is answered with an error** ("error: bad arguments for …") and the
run continues.
- Before, r3's `ToolLayer` let the `TypeError` end the run. r3's `SharedTools` already answered its own tools this way.
- It is counted per arm (`bad_arguments`).
- An error *inside* a tool still ends the run, and check 1 counts it.

**`record_outputs` (the smoke runs only):**
- every tool answer is kept whole in the turn log (the per-turn prompts are dropped for size);
- `harness_texts` holds every harness text: gate verdicts, and the gateway's blocks, notes and changed worklists;
- also recorded: `def_changes` and `dense_stats`.

It changes nothing the agent sees.

**The pre-flight:** `noanchor/preflight.py` runs r4's raw-template pre-flight with the two no-anchor menus.

#### 16.8.6 The audit (`smoke_audit.py`) and the anchor-discovery log

`python -m harness.experiments.r4.noanchor.smoke_audit RESULTS_DIR` writes three files:
- `smoke_audit.json`: the six checks, resources, dense search, tool latency, the move audit, the 2×2 and outcomes;
- `anchor_log.jsonl`: per run, §5.2's fields;
- `SMOKE_AUDIT.md`.

**Check 4, made precise:**
- **(a)** No hidden test name in any text the agent was shown: tool answers and harness texts.
- **(b)** No gold anchor or target name in a harness text, unless the agent had named it itself at that turn or
  earlier.
- **(c)** No agent call that reached outside the tree, or named the task files, and was answered.

**Logged apart, not failures:**
- gate regressions and `run_tests` answers naming an anchor (§5.2 `anchor_leak_check`);
- the agent naming a hidden test.

**`anchor_found` (§5.2):** the anchor's file path and its name appear together in a tool's own answer, with the
gateway's notes removed. Edits, `run_tests` and errors do not count.

**`anchor_turn_first_edit`:** the first applied edit whose line falls in the anchor's start span, widened by the net
line shift of earlier edits to that file.

#### 16.8.7 Launch: `kaggle/noanchor_phase_b_smoke_cell.py` (pinned at `e3726436`)

**Settings:**
- Accelerator **GPU T4 x2**;
- Internet **ON**;
- secret **GITHUB_TOKEN**;
- input dataset **noanchor-index-jina-v2** (Add Input → Datasets).

Paste the whole file into one cell; nothing is edited.

**Pins:**
- the code commit and its `src` / `harness` trees;
- the frozen prompts' sha;
- the 16 task ids;
- seed 910;
- arms `BASE_IDE`, `PRISM_GW_U`, alternating first by block;
- `devstral-small-2:24b-instruct-2512-q4_K_M` with its three layer digests;
- Ollama 0.34.0: `NUM_PARALLEL=1`, flash attention, q8_0 KV cache, `OLLAMA_CONTEXT_LENGTH=32768`;
- 2 × T4;
- harness version 3: `--raw-tools --phase1 --feedback --guards --edit-fix --record-final --record-outputs`, loop mask
  off, no ledger;
- turn cap 60; budget 1,000,000 tokens;
- CPython 3.12.13 / uv 0.13.10;
- the Qwen tokenizer sha;
- the encoder revision.

**Order:**
1. setup;
2. the isolation audit of the 16 start states (CPU; stops the cell on any failure, before GPU time);
3. the model and its pins;
4. the pre-flight;
5. the 32 runs;
6. the audit.

**Expected:** about 5–6 GPU-hours plus about 30–40 minutes of setup, in one session. If it stops early, run it again.

**Results:** `reports/task_general/phase4/noanchor/phase_b/smoke/`.

**Before the full sweep:** report the audit back. All six checks must pass (§16.6).

### 16.9 Smoke result (Kaggle, 2026-12-24/25, code `e3726436`; `phase_b/smoke/`): **audit FAIL, 3 of 6 checks**

30 of 32 runs scored, in one session.

| Check | Result | What failed, and why |
|---|---|---|
| 1 Infrastructure | **FAIL** | Both `bf-pendulum-0a884dd3` runs failed environment set-up, each twice. Pendulum at this revision builds a Rust extension with maturin, and the Kaggle image has no `cargo` ("Cargo metadata failed"). pybuild then fell back to Python 3.11, which the pinned runtime refuses. Reproduced locally by hiding `cargo`; with it, set-up succeeds on 3.12. **12 of pendulum's 13 start states need Rust**, and no other repository's do. An infrastructure gap of the cell, not of the arms |
| 2 Tools | **FAIL** | `go_to_definition`, `hover` and `get_errors` were never called, in either arm: model behaviour, not plumbing. All three are in both menus (`arm_tools`, pre-flight) and answer correctly in the unit tests and the local dry run. 0 unknown tools, 0 bad arguments. The 7 errored `run_shell` calls are r3's read-only rule (6 × `python`, 1 × `find -exec`); the new path guard refused nothing |
| 3 Context | PASS | Maximum prompt 28,276 (BASE_IDE) and 28,360 (U), against 28,672; p95 17.6K / 19.5K; 0 stubbed turns |
| 4 Leaks | **FAIL** (a false positive) | One hit: U's live worklist on `p3-hidden-07-na`, turn 11. It quotes the repository line `from scrapy.spiders.crawl import CrawlSpider, Rule` as a place of the agent's own committed target, `CrawlSpider`. The target `Rule` had already been shown to the agent by its own `read_file` at turn 5 (the anchor log's discovery turn). The rule counted only the agent *naming* a symbol, not having been *shown* it. 0 hidden-name hits; 0 snoop attempts; 5 pass-to-pass answers naming an anchor, logged apart |
| 5 Gateway | PASS | 15 U runs: 8 definition changes applied, 8 committed, 0 unresolved, 0 missed in the final tree, 0 exceptions. No delete-before-create move (2 U move runs) |
| 6 Cost | PASS | Mean 506 s (BASE_IDE) / 620 s (U) per run; **projected 47.6 GPU-h for 152 tasks** (5 sessions, 50.1 h with set-up), within the 70 limit. Peak RSS 3.0 GB (pydantic-ai); 18.8 GB GPU memory; system RAM ≤ 12.4 GB. Dense queries 0.1 s; re-embedding ≤ 0.46 s. jedi `workspace_symbol` ≤ 5.8 s |

**Descriptive only; decides nothing.** Resolved: BASE_IDE 1 / 15, U 2 / 15. **13 of the 14 completed bug-fix runs ended at the
turn cap** (only litestar called done). In 10 of the 14 the agent made **no edit at all**: 60 turns of `read_file` /
`grep`, often in repeated-call loops. The anchor was surfaced in 12 / 15 runs per arm (2×2: found-and-failed 11 vs 10).

**Agents asked for reproduction:** 6 `python -c` / `python file.py` attempts, all refused by r3's rule. None used the
`edit_file` + `run_tests` route.

### 16.10 0-GPU diagnostic of the 30 smoke runs (user, 2026-12-25; before any prompt change or Kaggle run)

**Decisions taken by the user:**
- Hold the full sweep.
- Rust for pendulum: planned.
- **Check 2 redefined:** every tool executes cleanly when called, with usage counts reported.
- **Check 4 refined:** a name in a harness text is not a leak if the agent typed it, or an earlier tool answer showed
  it. It is logged alongside the original rule. The exemptions are narrow: never for hidden-test names, nor for a
  target named before the agent's own edit.

**Tool calls (errors), all 30 runs:**

| Tool | BASE_IDE | PRISM_GW_U |
|---|---|---|
| read_file | 311 (1) | 308 (0) |
| grep | 175 | 134 |
| edit_file | 105 (14 not applied) | 127 (10) |
| run_tests | 17 | 21 |
| semantic_search | 15 | 14 |
| workspace_symbol | 6 | 5 |
| list_dir | 5 | 4 |
| outline | 2 | 6 |
| lexical_search | 1 | 2 |
| find_references / prism_find_references | 2 (1) | 13 (3, unknown symbol) |
| prism_change_context | – | 7 |
| run_shell | 0 | 11 (7: r3's read-only rule) |
| done | 8 | 46 (38 gateway blocks) |
| go_to_definition, hover, get_errors, ast_search, edit_lines | 0 | 0 |

Every failed `edit_file` was a not-found `old` (stale or differing text); the error answers worked as designed.

**Outcomes, split by family:**
- **Bug-fix (7 tasks, 14 runs): 0 resolved in either arm.** 6 + 6 hit the turn cap; litestar called done unresolved in
  both arms.
- **Refactor (8 tasks, 16 runs):** BASE_IDE resolved 1 (p3-hidden-10); PRISM_GW_U resolved 2 (p3-hidden-10,
  bd-delete-08).

How each unresolved refactor run failed:

| Task | BASE_IDE | PRISM_GW_U |
|---|---|---|
| bd-move-05, bd-move-07 | **moved correctly, 0 / 18 and 0 / 5 hidden tests** | the same (U: move-05 hit the turn cap) |
| bd-delete-05 | wrong target (deleted `parse`, not `_coerce_version`) | wrong target (`parse`) |
| bd-delete-08 | found the target and rewrote its body instead of removing it | resolved |
| bd-signature-02 | changed the target, missed call sites (4 tests fail) | turn cap; never changed the signature (stuck on edits to `humanize`) |
| bd-signature-03 | wrong target (`Arrow.to`, not `astimezone`) | wrong target (`Arrow.to`) |
| p3-hidden-07 | wrong target (renamed `CrawlSpider`, not `Rule`), turn cap | the same |

**A task-validity defect: all 8 move tasks are ungradable as written.**
- The frozen blind prompts say "a newly created module for relocated / shared operations".
- The hidden tests import from exactly `<pkg>.relocated_ops` (`pendulum.shared_ops` for bd-move-04). The original
  anchored prompt named the file (`rich/relocated_ops.py`); the scrubber removed that path with the anchor.
- In the smoke, both arms moved the right function correctly but to their own module name (`rich/relocated.py`,
  `rich/blend.py`, `sqlglot/names.py`), so every hidden test failed on its import.

**Why 10 of the 14 bug-fix runs never edited: long-period loops at temperature 0.**
- **Not the hidden tests:** no run tried to run a hidden test.
- **Not `python -c`:** one bug-fix run, 1 call.
- **Mechanical paging:** `read_file` stepping through one file in fixed 10- to 50-line windows, then the whole sweep
  again. aiohttp BASE_IDE: `payload.py` backwards in 16 windows, three times (56 reads, 2 files). sqlglot BASE_IDE:
  51 reads of `duckdb.py` in 10-line steps.
- **Pattern cycles:** instructor BASE_IDE cycles about 20 distinct grep patterns three times. pydantic-ai U greps every
  ordering of `stale.*cache.*description…`.
- **Why nothing broke the loops:** each individual call repeats at most three times. So the version-3 loop breaker,
  which fires on the 4th identical call, triggered **0 times in all 30 runs**. The duplicate notes and the third-call
  refusals fired and were ignored. The no-progress note came once, late (instructor: turn 49 → note at 54).
- **Discovery was not the blocker in most runs:** the anchor had surfaced by turn 1–2 in 6 of the 10 stalled runs.

**Edge case 1: a prompt over the window. A real gap.**
- `loop.window` stubs the oldest tool outputs, then drops the oldest turns, until the *Qwen estimate* + 4,096 ≤ 32,768.
- That estimate leaves out the tool schemas, which the raw template puts in every prompt: about 1,200 devstral tokens
  (turn-1 actual 2,091–2,142 vs estimate 876–928).
- On history text, devstral counts 1.05× the Qwen estimate (median 1.04, p90 1.08, max 1.19; 133 consecutive-turn
  deltas).
- So at the window's limit (an estimate of 28,672) the real prompt is about 28,672 × 1.08 + 1,250 ≈ **32,200**, leaving
  ~570 answer tokens of `num_ctx` 32,768, or overflowing at the 1.19 worst case. Ollama then shifts or truncates the
  oldest context, starting with the system prompt and the task, with no error.
- **The smoke never reached it:** 0 stubbed turns, and its maximum (28,360 actual) is an estimate of about 25.8K.

**Edge case 2: a scratch test (`edit_file` with an empty `old`, then `run_tests(files=[...])`).**
- **Creating it:** no gateway event, and `done` is never blocked.
- **Emptying it afterwards** (there is no delete tool): `classify` reads it as removing `test_repro`.
  - With no PRISM definition for it, that is a `target_unresolved`. It would falsely fail check 5, while `done` still
    is not blocked.
  - If PRISM had indexed it, a delete target with no places would be committed, which is harmless.
- **Grading:** a leftover scratch file is never run, because scoring runs only the listed test files. But it would:
  - count in `file_f1` (secondary);
  - enter the review's repository-wide static check, which is part of the primary outcome;
  - break the hidden patch if it had a hidden file's name.

**Rust for pendulum:**
- 12 of the 13 pendulum start states build with maturin. No other repository needs Rust.
- Local toolchain: about 0.9 GB (`~/.rustup` 624 MB, `~/.cargo` 250 MB of which the crate registry is 230 MB).
- A pendulum environment builds in 33 s with the crates cached. On Kaggle, expect about 1–2 min to install a pinned
  minimal toolchain, plus a one-time crate download and compile at the first pendulum run.

### 16.11 Audit of earlier experiments for reusable fixes (user, 2026-12-25; read-only)

**Correction to §16.10:** the runs were **not** at temperature 0. Every call is at **0.2** with the run's fixed seed
(`loop.TEMPERATURE`). The loops happened at Mistral's recommended setting.

**1. Token counting and overflow**
- **Endpoint:** native Ollama. `/api/generate` with `raw: true` (`mistral_raw.OllamaRawChat`), and `options.num_ctx` is
  honoured. Never `/v1`. M1 (`harness/README_M1.md`) already chose native for that reason.
- **Prior guard, reusable:** M1's `server_prompt_shortfall` (`harness/pipeline.py:146`). A call where the server counts
  fewer than 95% of the tokens sent is flagged and never scored. r3/r4 never carried it over.
- **Prior log capture, reusable:** `kaggle/r4_phase1f_cell.py:407` saved Ollama's server log with the results. The smoke
  cell did not, so its log cannot be searched.
- **Never done before:** counting the tool schemas in the window, or calibrating Qwen against devstral. The window rule
  (r3 `BUILD_PLAN`) counts system, task and history with the Qwen tokenizer only.
  - The parity check that existed (`harness/tokenizer.py`) was M1's, for Qwen-served models.
  - `OUTPUT_AUDIT.md` measured the tool definitions per turn (+0.5K for PRISM's) but not against the window.
- **Ollama v0.34.0's behaviour, from its source** (`llm/llama_server.go:281–330`, tag `v0.34.0`):
  - If the prompt exceeds `num_ctx − 1` tokens and truncation is on (the default), it keeps the first `num_keep` tokens
    (default 4, plus BOS). It cuts the prompt to `contextShiftPromptLimit = num_ctx − (num_ctx − num_keep)/2`: about
    **16,390 tokens** for 32,768. The system prompt, the task and the oldest history go.
  - It only logs `truncating input prompt`, as a warning. So the `num_ctx/2 + 2` behaviour is still present in 0.34.0.
  - A request field `truncate: false` skips that cut and passes the full prompt to the llama.cpp server. What that
    server then does is not settled by this code.
- **The smoke shows no truncation:** in 1,377 consecutive turn pairs there is no drop of more than 35% without
  compaction. 9 turns were at or above 24,576 actual tokens.
- A cut has a clear signature, because the server's count falls to about 16.4K while the estimate is near 30K. A
  shortfall check detects it.

**2. Loops, sampling and notes: what earlier runs established**
- **Prose does not move this model.**
  - After a refusal, the model repeated the identical call 85–92% of the time (`LOOP_NODES_WITH_CODE.md`, V1).
  - V2's refusal that re-shows the answer kept it at 88.7–91.6% (`V2_RUN_REPORT.md` §3).
  - The V3 spec's design rule: **"Do not add text … change the sample instead."**
  - In the smoke, R1's no-progress note fired in 6 episodes, and 3 recovered.
- **V3 Step 1** (a new seed at 0.7 / 0.85 / 1.0 on the 4th identical call; refused pairs pruned) is the run's current
  setting. Stage B: refused-repeat turns −77% and turns lost to loops −82% (pass). But 77% of recoveries were
  recycled (G-4 fail), and **no resolution gain** was claimed.
  - **Step 2 (`loop_mask`) was dropped permanently** (0 of 2 rescues, 1 mask violation).
  - Stage B's own proposals, not adopted: per-key escalation and a short ban on the recovered key.
- **Never used:** cycle or sliding-window detection, an edit nudge, a `min_p`, or a temperature other than 0.2.
- **Compaction keeps 6 tool outputs whole** (`compaction.KEEP_RECENT`). Older reads become "read again for the text".
  - V2 found no lost run whose loop started at a summarised read. That was with anchored prompts and a 20K window.
  - The smoke's cycles have periods of 16–20 calls, longer than 6. That is consistent with compaction re-inviting the
    reads, but not proven.

**3. Environment and Rust**
- No earlier cell, setup script or document installs `rustup` or `cargo`, or caches crates.
- The bug-fix v2 pool was mined and gated in this local container, which happens to have Rust 1.97.0
  (`BUGFIX_TASKS_V2.md`). **No bug-fix v2 task had run on Kaggle before this smoke.** So pendulum's need for Rust was
  never seen.

**4. Moves and scratch tests**
- Nothing earlier rewrites a destination module.
- `rederive.py` gave the move tasks their fixed names (`MODULE_NAMES`: `relocated_ops`, `shared_ops`, …).
- `derived_checks.py`'s move check requires the function at the exact `new_file`.
- Option (a) therefore needs both the hidden tests' imports *and* that check retargeted.
- No harness creates or cleans temporary test files.

### 16.12 Phase B v2: the fixes, their local verification, and the two cells (user, 2026-12-25)

**Decisions:**
- **Drop the edit nudge.** V3's own evidence: change the sample, do not add text.
- **Build the CPU environment check of all 125 bug-fix tasks first.**
- **Then implement** the reuse / new table of §16.11, Move Option (a), and the 16-run re-smoke.
- **Unchanged:** r3, `src/prism`, the frozen R4 records, `tasks_bugfix_v1.json`, and temperature 0.2.

**Fixes** (`phase_b.run(..., v2=True)` / `--v2`, the same in both arms; code in the no-anchor modules only):

| Fix | Where | What |
|---|---|---|
| Window ceiling | `arms.install(v2=True)` | The loop's window rule trims at **28,672** estimated tokens. Ollama's `num_ctx` stays 32,768. That is ≈27.8K real tokens at the p90 tokenizer ratio, 30.5K at the worst |
| Truncation guard | `v2.guarded_chat_class` | Reuses M1's **95 % shortfall rule** (server count ÷ the harness's count of the rendered prompt, tool block included). A `prompt_eval_count` above **30,720** raises; the run ends as a model error, failing checks 1 and 3 loudly. `"shift"` is not set (it is unverified against prompt caching) |
| Ollama log | re-smoke cell | Ollama's server log is saved as `ollama_server.log`, as Phase 1f did; the audit fails check 3 on any `truncating input prompt`. `ollama ps` is recorded after load |
| Cycle trigger | `v2.CycleDetector` | Wraps the V3 breaker's `stuck()` / `executed()` / `edited()` and `_break_loop` on the instance. A read covered by an earlier read of the same file, or a repeated search / lookup, within the last **24** executed calls since the last applied edit is stuck. V3 Step 1 then re-samples (new seed, 0.7 / 0.85 / 1.0), and its `judge` rejects candidates that are themselves in the cycle. No prompt text is added. Logged per trigger: turn, call, distance, whether the match was past compaction's 6-output window, and the outcome (re-sampled / fell back) |
| Scratch tests | `arms.SCRATCH_NOTE`, `is_scratch`, `v2.remove_scratch` | One shared system-prompt line. `test_scratch_*.py` files are ignored by U's gateway, the done gate and the final-tree record, and removed before review and scoring |
| Move Option (a) | `v2.retarget_move` | Moved into a module the run **created** → the hidden patch's added lines (only) and `derived.new_file` point at it. A move into an existing module, or no move, is never retargeted |
| Check 2 | `smoke_audit --v2` | Every tool executes cleanly when called (no unknown tool, no tool that ended the run); usage reported |
| Check 4 | `smoke_audit` | Refined: a name in a harness text is not a leak if the agent typed it, or an earlier tool answer showed it, after the agent's first applied edit. Hidden-test names are never exempt. The original rule is logged alongside |
| Pass bar | `smoke_audit --v2` | All six checks; ≤ 4 / 16 zero-edit runs; ≤ 8 / 16 turn-cap runs; zero truncation, shortfall or > 30,720 prompts. Cycle-trigger and scratch-test counts are reported per arm |
| Rust | both cells | rustup-init (sha-checked against its published sha256), `--profile minimal --default-toolchain 1.97.0`, on every run's PATH; version, install time and disk are recorded |

**Local verification (0 GPU):**
- **Move Option (a), on the 4 finished smoke move runs.** Final trees rebuilt from their final-state records; all hashes
  check. Retargeted:
  - `bd-move-05` (both arms): 0 / 18 → **18 / 18** hidden tests;
  - `bd-move-07` (both arms): 0 / 5 → **5 / 5**;
  - the derived move check passes in all 4.
  - Files: `phase_b/v2_verify/moves.json`.
- **Scratch tests, through the agent's real `edit_file` and `run_tests`, on pydantic-ai, cattrs, litestar and sqlglot
  start states with their real environments.**
  - Each scratch test runs ("1 passed").
  - The done gate's changed files, the final-tree definition changes, the review's source files and the grading diff
    (`file_f1`) are all empty.
  - The file is gone before scoring.
  - All 15 repositories have a top-level `tests/` at every start state.
  - Files: `phase_b/v2_verify/scratch.jsonl`.
- **Environment check, locally:** cattrs and pendulum (with Rust) set up and pass their visible tests (pendulum in
  28 s).
- **Tests:** `tests/test_noanchor_v2.py`, 21 tests:
  - the window and prompt;
  - the cycle trigger (a 16-window sweep is caught on its second pass; edits reset it; judged candidates);
  - the guard;
  - Move Option (a) and its refusals;
  - scratch exclusions;
  - both arms end to end with `v2=True`;
  - the v2 audit (a log truncation and the bar fail);
  - the refined leak rule on the real smoke;
  - both cells' pins.
- The 181 no-anchor and related tests pass. r3, `src/prism`, the frozen R4 records and `tasks_bugfix_v1.json` are
  unchanged.

**Order of the Kaggle runs:**
1. `kaggle/noanchor_env_check_cell.py` (CPU, all 125 bug-fix tasks).
2. `kaggle/noanchor_phase_b_resmoke_cell.py` (GPU, 16 runs, seed 910, `phase_b/smoke2/`).

Both cells are pinned at `b11d427d`.

### 16.13 After the CPU environment check: the expected-test filter, the widened leak check, Python 3.11 (user, 2026-12-25)

**The Kaggle check** (`phase_b/env_check/`, code `b11d427d`, 41 minutes): **110 / 125 ready**.
- **Rust 1.97.0:** 13.1 s to install, 614 MB; pendulum clean in 11 / 11 tasks.
- **Set-up time:** median 1.5–58 s per repository.
- **venv size:** median 36 MB – 874 MB; pydantic-ai 6.1 GB.

**Recorded, not failures (the same in both arms):**
- **aiohttp:** all 12 tasks build without their C extensions (`*_NO_EXTENSIONS=1`, pybuild's fallback) and run as pure
  Python.
- **`bf-litestar-90f5e710`:** 17 tests in `tests/unit/test_testing/test_test_client.py` fail at the start, on Kaggle and
  locally. The agent sees them if it runs that file.
- **5 tasks have no visible test file**, so their gate has nothing to compare: `bf-aiohttp-0373445e`,
  `bf-aiohttp-5d49a2be`, `bf-cattrs-2ec13dd4`, `bf-cattrs-30fb43e1`, `bf-instructor-5e8e2d57`.

**Failure 1: the gate expected tests absent at the start (12 tasks).**
- `phase_b.prepare()` kept a pass-to-pass id when its *class* existed at the start, or when its function existed but
  the parameter case was one the withheld test edits add.
- The gate then reports such a test as "did not run", and rejects every `done`. `run_tests` warns about it by name.
- **Both name a hidden test case.** The first smoke's `bf-packaging-5a7d3386` U run showed
  `test_nonempty_arbitrary_version[===arbitrarystring , != 1.0]` at turn 16 (`run_tests`) and turn 30 (the gate).
  Check 4 missed it: it looked only for absent function *names*.

**Fix (both arms identical; `phase_b.start_expected` / `apply_expected`):**
- At task start, each expected file is run once. The expected set is **intersected** with the tests that ran and
  passed there; it is never replaced, and every dropped id is logged with its status.
- **Computed once per task, before both arms:** `env_check --expected-dir`, the re-smoke cell's CPU pre-step. Both
  arms' runs read `<task>.json`.
- A run without the file computes its own and is flagged `in_run`. The audit reports `before -> after`, the dropped
  ids, and whether the set is identical across the arms; a difference fails the re-smoke bar.
- **On the real packaging start state** (`v2_verify/expected_filter_packaging.json`):

  | | Expected tests | `run_tests` names the case | Gate |
  |---|---|---|---|
  | Before | 1,487 | yes | rejects, naming the case |
  | After | 1,486 (only that `missing` case dropped) | no | accepts |

**Check 4 widened (`smoke_audit.absent_ids`):** expected tests absent at the start (the filter's `missing` drops,
or, for older runs, the env check's) are searched as strings in every text the agent was shown: full test id, and
`name[case]` for parametrised ones. On the first smoke it flags exactly `bf-packaging-5a7d3386__PRISM_GW_U__910`, at
the `run_tests` warning and at the gate verdict.

**Failure 2: Python 3.11 (3 tasks: `bf-rich-5a999f49`, `bf-rich-f7aa3fb7`, `bf-werkzeug-eef696b1`).**
- **Cause:** their old `poetry-core` build back-end fails on 3.12 (`No module named 'six.moves'`). The pool gated them
  on this container's CPython **3.11.18**.
- **Fix:** `noanchor/pyruntime311.py` pins CPython 3.11.18 in its own folder, fail-closed like R4's check: the probe
  gives 3.11.18 inside the folder, and 3.12 / 3.13 / 3.10 / 3.11.17 are refused.
- `env_for` gives that folder to exactly these three tasks. The other 149 keep R4's 3.12.13-only folder, so none of
  them can fall back to 3.11. R4's check is unchanged.

**Local re-check of the 15** (uv 0.13.10, R4's 3.12.13 folder and the 3.11.18 folder, the patched code;
`v2_verify/env_recheck_local/`): **14 / 15 clean.**
- The three 3.11 tasks set up on 3.11.18.
- Every dropped test of the 12 is `missing` (absent at the start).
- **The one exception:** `bf-litestar-90f5e710`'s expected test `test_client_warns_not_initialized_async` exists at
  the start but **fails** there, as on Kaggle, with 17 other tests of the same file. The filter drops it from the gate
  (status `failed`) in both arms. The check reports it rather than calling it clean.

**`bf-litestar-90f5e710`: a pre-existing baseline failure.**
- `test_client_warns_not_initialized_async` fails in the **unmodified start state**, before any agent edit.
- Seen three times:
  - in the first Kaggle check, with 17 failures in its file;
  - in the local re-check;
  - in the local stage-1 run (`v2_verify/stage1_local/recheck_verdict.json`): `status_at_start: failed`, 17 other
    failures in the file.
- It is the only accepted exception. On Kaggle, `env_check2/recheck_verdict.json` records the confirmation
  (`litestar_baseline_failure.confirmed`).
- Stage 1 stops the cell if it fails in any other way, or if anything else fails.
- **Confirmed on Kaggle once `env_check2` completes.**

**Cells:**
- `kaggle/noanchor_env_recheck_cell.py`: CPU, the 15 tasks. Its report joins them with the first check's 110 ready rows.
- `kaggle/noanchor_phase_b_resmoke_cell.py`: rebuilt with the filter pre-step and `--expected-dir`. It reads nothing
  from the env-check folders.

Both cells are pinned at `54e3378d`: run the re-check, then the re-smoke.

### 16.14 Stage 1 + stage 2 in one Kaggle execution (user, 2026-12-25)

`kaggle/noanchor_phase_b_resmoke_cell.py` now runs both stages.

**Stage 1 (CPU)**, before the tokenizer, the index, Ollama or the model:
- **The check:** the 15-task environment re-check (`noanchor/env_recheck.py`; the same checks as
  `kaggle/noanchor_env_recheck_cell.py`), with the pinned Rust 1.97.0, uv 0.13.10, CPython 3.12.13 and CPython 3.11.18
  (the three 3.11 tasks).
- **Fail-fast:** each task is judged as soon as it is checked.
  - Accepted: set-up succeeded, every expected file ran, no expected test that exists at the start fails, and a 3.11
    task ran on 3.11.
  - The only accepted exception: litestar's baseline failure, and only if it is that task's sole present-and-failing
    test.
  - Anything else stops the cell at once. `env_check2/` is pushed with the rows so far, and nothing GPU-side starts.
- **The totals must be 14 / 15, joining to 124 / 125.** 15 / 15 and 125 / 125 are accepted only if litestar passes too.
- **`env_check2/` is pushed as soon as stage 1 ends,** before stage 2 starts: `ENV_CHECK.md`, `recheck_verdict.json`,
  `rows.jsonl`, `rows_125.jsonl`, `expected/`, `rust.json`, `python_runtime_311.json`.
- **Resume:**
  - The cell restores `env_check2/` from GitHub first. A completed verdict skips stage 1.
  - A partial one keeps its accepted rows and re-runs the rest, including any row that had failed.

**Stage 2 (GPU):** the 16-run re-smoke, unchanged, into `smoke2/` (`SMOKE_AUDIT.md`). Its pass bar is unchanged.

**Local verification** (`tests/test_noanchor_v2.py`; `v2_verify/stage1_local/`):
- **Fail-fast:** an unexpected set-up failure in the 5th task stops the stage. Nothing after it runs, and no verdict is
  written. A second failing test in litestar's file, or a 3.11 task on 3.12, is refused.
- **Resume:** pre-seeded accepted rows are not re-run; a failed row is. A completed verdict skips the whole stage.
- **Both output folders** pushed separately to a local bare remote (`kaggle_push.push_dir`): `env_check2/` first, then
  `smoke2/`. `restore_dir` brings `env_check2/` back, and `completed()` then skips stage 1.
- **The cell's order, checked in the source:** Rust → stage 1 → push `env_check2/` → tokenizer → index → Ollama → model
  → runs.
- **Stage 1 for real on all 15 tasks locally** (uv 0.13.10, the 3.12.13 and 3.11.18 folders): 14 / 15 clean plus the
  litestar exception, joining to **124 / 125**. The three 3.11 tasks ran on 3.11. A second call skipped the completed
  stage.

The combined cell (stage 1 + stage 2) is pinned at `ce9aa33f`.

### 16.15 Stage 1 + re-smoke result (Kaggle, 2026-12-25, code `ce9aa33f`)

**Stage 1 (`env_check2/`, 339 s): PASS.**
- 14 / 15 clean plus the documented exception, joining to **124 / 125**.
- The three 3.11 tasks ran on CPython 3.11.18.
- **`bf-litestar-90f5e710`'s `test_client_warns_not_initialized_async` is confirmed on Kaggle as a pre-existing
  baseline failure** (`recheck_verdict.json`: `confirmed: true`, `status_at_start: failed`, 17 other failures in its
  file).

**Stage 2 (`smoke2/`, 16 runs): audit FAIL** (checks 1 and 3, and the bar).
- **`ollama ps`:** 18 GB, 100 % GPU, context 32,768.
- **Ollama log:** 0 `truncating input prompt`.
- **Prompts:** maximum 25,853 tokens; 3 stubbed turns.
- **Leaks:** 0, under both the refined and the original rule.
- **The expected-test filter worked:** it ran once per task and was identical across the arms. packaging went from
  1,487 to 1,486 expected tests, the absent `[===arbitrarystring , != 1.0]` case dropped. The other 6 tasks were
  unchanged; aiohttp has no visible tests.
- **Cost:** 830 / 821 s per run; projected 69.7 GPU-h (73.2 with set-up).

**Finding 1: the truncation guard's shortfall rule gave 4 false positives.**
- It ended 4 runs as model errors: `bf-aiohttp-0373445e` IDE, `bf-instructor-e9d5b84c` IDE and U,
  `bf-litestar-c5133fbd` U.
- All four were at 5,000–7,000 prompt tokens, with a server ÷ Qwen ratio of 0.93–0.95. Ollama 0.34.0 cuts a prompt only
  when it exceeds `num_ctx − 1` (§16.11), and the log has 0 truncations.
- M1's 95 % rule assumed the server counts with the harness's own tokenizer. devstral's count of these prompts is
  legitimately 5–7 % below Qwen's.
- Proposed fix (needs approval): apply the shortfall rule only where a cut is possible (estimate ≥ 28,000 tokens, or a
  server count at Ollama's cut size of about 16,390). Keep the > 30,720 hard limit and the log check.

**Finding 2: the floor remains.**

| | First smoke (same 7 tasks, 14 runs) | Re-smoke (same 14 runs) |
|---|---|---|
| Zero-edit runs | 10 | 9 |
| Exact repeated calls | e.g. aiohttp IDE 31, instructor IDE 33 | aiohttp IDE 1, instructor IDE 0 |

- Across all 16 re-smoke runs: 10 zero-edit, 8 turn-cap; **0 resolved**.
- **The cycle trigger breaks loops,** but only 13 of 109 triggers were followed by an edit within 5 turns. That is
  V3 Stage B's recycling (G-4) again.
- **The agents now explore new material without converging:** about 40 orderings of
  `description.*stale.*initial…` greps (pydantic-ai U), and new files paged through in 50-line steps (packaging,
  cattrs).
- **Scratch tests:** used in 6 runs (16 `run_tests` calls). The 2 calls that tried `cd /tmp && python -c …` were refused
  by the path guard.
- **Reading:** this is the model's convergence under blind bug-fix prompts, not a harness defect left to fix.

### 16.16 Guard fix and the 0-GPU decision audit (user, 2026-12-25; `v2.py`, `guard_replay.py`, `decision_audit.py`)

**Decisions (user):** hold the sweep; the guard fix is approved; Option 3 (a descriptive bug-fix sweep) is dropped.
Before choosing between the refactor tasks and a stronger model or prompt setup, run a 0-GPU check.

**The guard fix (`v2.cut_suspected`).**
- **Unchanged:** a run still fails on `prompt_eval_count > 30,720`, and on "truncating input prompt" in Ollama's saved
  server log.
- **Changed:** the 95 % shortfall rule now applies only where a `num_ctx/2` cut is possible:
  - the estimate is ≥ 20,000 tokens; or
  - the server count fell by ≥ 2,048 since the previous call, to within 600 of 16,386
    (`32768 − (32768 − 4)/2`).
- **Elsewhere:** a low ratio is counted (`prompt_guard.shortfall_ungated`), not raised.
- **Replay (`v2_verify/guard_gate.json`, `tests/test_noanchor_v2.py`):**
  - The 4 killed re-smoke runs (ratio 0.93–0.95 at 5,072–6,640 tokens) pass the gated guard.
  - Synthetic cuts still raise: estimate 33,500 → 16,390; and estimate 19,000 with 29,000 → 16,400.
  - A normal ratio at 24,000 tokens does not raise.
  - Over all 2,111 logged calls of both smokes, the size gate would have opened on 33 calls (largest server count
    28,360). The drop band was hit 3 times, all by legitimate compaction drops; with a normal ratio these do not raise.

**1. Bug-fix runs (smoke 14 + re-smoke 16; `v2_verify/decision_audit.json`).**
- **Gold file / function read:** a `read_file` span, as shown, overlapping the gold function's lines in the start state.
- **Applied edit:** as in `smoke_audit`, scratch tests excluded.

| Per arm (15 runs each) | BASE_IDE | PRISM_GW_U |
|---|---|---|
| Read a gold source file | 10 | 11 |
| Read a gold function's lines | 9 | 8 |
| Median turn of that first read | 7 | 2 |
| Any applied edit / an edit to a gold file | 3 / 3 | 7 / 4 |
| Resolved | 0 | 0 |
| `semantic_search` calls (runs using it) | 15 (15) | 17 (15) |
| `lexical_search` (BM25) | 0 | 0 |
| `find_references` (IDE only) | 0 | — |
| `prism_find_references` / `prism_change_context` (U only) | — | 6 / 6 (4 runs each) |
| `grep` / `read_file` | 214 / 483 | 217 / 412 |

- **Discovery is not the main bottleneck.** About half the runs (17 / 30) read the gold function's lines, yet none
  resolved.
- **The reference tools are almost unused.** IDE never called `find_references`, BM25 was never called, and U used
  its PRISM tools in 4 of 15 runs.
- **The 9 stalled re-smoke runs** (zero applied edits on the 14 shared tasks; 4 of them guard-killed):
  - 232 `read_file` calls; 27 re-read lines an earlier read had shown, and 24 of those 27 were past the 6-output
    compaction window. 6 of the 9 runs did this at least once.
  - So compaction re-reads exist, but are 10 % of reads. The stalls are mostly new reading and grep: pydantic-ai U made
    54 greps and 3 reads.

**2. The shape of the 125 bug-fix fixes** (upstream `parent..commit`; tests, docs and changelogs left out; `shape`).

| Shape | Tasks |
|---|---|
| One function in one file | 51 |
| Several functions, one file | 36 |
| Several source files | 38 (2 files 23, 3+ files 15) |
| A function's signature changed | 20 |
| A changed signature or a removed function used from another source file (cross-file contract) | 9 |

- **Single-file with no cross-file contract: 85 / 125 (68 %).**
- **Multi-file or a contract: 40 (32 %).** Of these, 9 (7 %) are tasks where references to a changed definition must
  be followed.
- **The 8 smoke tasks:** 7 single-file; aiohttp is the only multi-file task with a contract.

**3. Cost (the cell's wall seconds per run, `pilot_runs.jsonl`).**
- **Re-smoke:**
  - 826 s mean over all 16 runs (the audit's 830 / 821 are per-arm means), median 690;
  - **983 s mean without the 4 killed runs** (median 861). The killed runs stopped early (211–413 s).
  - So a full bug-fix run costs about 980 s, and the 69.7 GPU-h projection was about 19 % low.
- **First smoke:** bug-fix 629 s mean (14 runs); **refactor 427 s mean, 358 median (16 runs)**. By arm: IDE 378 s,
  U 476 s.
- **27 refactor tasks:**
  - 6.6 GPU-h per seed (both arms, family-weighted);
  - about 8.4 GPU-h with v2's +30 % (re-smoke vs smoke bug-fix);
  - **3 seeds: 20–26 GPU-h; 5 seeds: 33–43 GPU-h,** plus about 0.5 h set-up per session.
- **First-smoke refactor outcome, with Move Option (a):**
  - IDE 3 / 8, U 4 / 8;
  - 1 discordant task (bd-delete-08, U);
  - 12.5 % discordance, in line with R4's 13 %.

**4. Power on the refactor tasks** (`docs/r4/phase3/power.py` `simulate`; α 0.05; ICC 0.44 for several seeds).
- Each cell gives the primary task-level sign-flip test, then the naive pair McNemar in brackets.
- The naive McNemar is valid only for 1 seed; with clustered seeds it is anti-conservative.
- "Winner's share" is the share of discordant pairs that go to the winning arm.

| Tasks × seeds | Discordance | Winner's share 75 % | 85 % | 100 % |
|---|---|---|---|---|
| 27 × 1 | 13 % | 0.02 | 0.05 | 0.13 |
| 27 × 1 | 25 % | 0.13 | 0.28 | 0.71 |
| 27 × 3 | 13 % | 0.13 (0.34) | 0.25 (0.54) | 0.63 (0.90) |
| 27 × 3 | 20 % | 0.24 (0.47) | 0.49 (0.72) | 0.95 |
| 27 × 3 | 25 % | 0.33 (0.56) | 0.61 (0.82) | 0.99 |
| 27 × 5 | 20 % | 0.31 (0.62) | 0.59 (0.87) | 0.99 |
| 54 × 3 | 20 % | 0.51 | 0.85 | 1.00 |
| 80 × 3 | 13 % | 0.49 | 0.83 | 1.00 |

- **27 tasks are powered only for an effect where almost every discordant pair goes one way.** R4's anchored study had
  9 of 12 (75 %) one way.
- **About 54 tasks × 3 seeds** reach 0.85 at 20 % discordance with an 85 % share.

**5. Adding refactor tasks vs a model pilot.**
- **More refactor tasks:**
  - **How they are made:**
    - rename, signature and move tasks are derived mechanically by `derive_tasks.py`, with no model, from
      definitions used from 3+ files, and each is validated in its repository's tests;
    - delete tasks come from the mined pool: `candidates_delete.json` has 397 candidates.
  - **Then:** blind prompts by the same Kaggle prompt pipeline. That is a new frozen set; v1 is untouched.
  - **Cost:**
    - GPU, for the prompts: about 25–60 s per task, plus a Pass 2; about 1 h for 30–50 tasks;
    - GPU, for the new start states: the dense index;
    - CPU: isolation and the environment check, as for v1.
  - **Estimate:** 2–3 days of prep and 2–3 GPU-h.
- **A stronger model:**
  - **Measured on this rig** (`r4/MODEL_CAPABILITY_TEST.md` §9–10, Ollama 0.34.0, 2× T4): all four candidates fit at a
    16K prompt.
    - `qwen3.8:27b` (think off) passed the tool-loop check like devstral. Hybrid attention gives it a small KV cache;
      it generates 11.3 tok/s.
    - `ornith:35b` passed only with native tool calling, at 54.6 tok/s.
    - `qwen3-coder:30b` stalled with no edit (protocol).
  - **Harness work:**
    - the raw client is devstral-specific (`mistral_raw`), and the window estimate and guard assume devstral's
      template;
    - a pilot needs a native-tools client (r3 `loop.OllamaChat` has the mode) plus the guard and the scratch line on it;
    - about 1–2 days, then 6–8 bug-fix tasks × 2 arms.
  - **Pilot GPU:** about 2–4 h with qwen3.8 (devstral-like speed); about 1 h with ornith.

### 16.17 Refactor generator inventory (user, 2026-12-25; CPU only; `refactor_inventory.py`; `reports/task_general/phase4/noanchor/refactor_inventory/`)

**Decisions (user):**
- Bug-fix v2 is dropped as the main outcome.
- The stronger-model bug-fix pilot is skipped.
- Refactors are expanded as the primary benchmark.
- v1, `r3`, `src/prism` and `tasks_bugfix_v1.json` stay untouched.
- The pivot itself is recorded once N is locked.

**Method.**
- **Revisions:** one per repository, each one the frozen v1 set already uses:
  - v1's refactor revisions for arrow, cattrs, packaging, pendulum, rich and sqlglot;
  - the R4 phase-2 derivation revisions for aiohttp, fastmcp, instructor, litestar, pydantic, pydantic-ai, scrapy and
    werkzeug;
  - marshmallow's latest bug-fix parent.
- **Generators:** R4's own, unchanged: `derive_scout` and `derive_tasks.ranked` / `build` (rename, signature, move);
  `hidden_scout` and `hidden_tasks.build` (hidden rename).
- **Delete:** the mined pool filtered to the 15 repositories, minus v1's commits; then `gate_families --family delete`
  and `breadth/delete_tasks`.
- **Environment:** every environment ran on the pinned CPython 3.12.13 (uv 0.13.10). pendulum built with cargo 1.97.0.
- **Caps:** validation tried the best-ranked 3 candidates per family and repository. The delete gate stopped after 40
  attempts, at most 3 per repository.
- **Caller files:** the non-test files that use the target.

**Static pool** (v1's 27 targets excluded):

| Family | Pool | Pilot / held-out repositories | 1 caller file | 2–4 | 5+ |
|---|---|---|---|---|---|
| rename (plain) | 1,323 | 655 / 668 | 273 | 831 | 219 |
| signature | 271 | 118 / 153 | 65 | 152 | 54 |
| move | 64 | 21 / 43 | 13 | 39 | 12 |
| hidden rename | 218 | 111 / 107 | 111 | 92 | 15 |
| delete | 196 | 49 / 147 | 56 (and 45 with none) | 50 | 45 |

**Test-verified** (`validated_<repo>.jsonl`, `delete_tasks.json`):

| Family | Passed / tried | Yield | Caller files of those passed (1 / 2–4 / 5+) |
|---|---|---|---|
| rename | 15 / 48 | 31 % | 2 / 10 / 3 |
| signature | 10 / 44 | 23 % | 1 / 6 / 3 |
| move | 10 / 24 | 42 % | 1 / 6 / 3 |
| hidden rename | 13 / 35 | 37 % | 6 / 7 / 0 |
| delete | 17 / 40 gated, 17 / 17 built | 43 % | 3 / 7 / 2 (5 with none) |

- **Unique new targets:** 60, that is 43 derived (5 targets passed in two families) and 17 delete.
- **Pilot / held-out:**
  - derived: 21 / 27;
  - delete: 6 / 11 (sqlglot 3, marshmallow 2 and aiohttp 1 are pilot; the rest held-out).
- **Rejections:**
  - most often a method on a class with an outside base, or "no rewritable signature";
  - for hidden rename, PRISM's places differing from jedi's;
  - for noisy names, a gold change that breaks the tests. arrow's `date`, `timestamp` and `tzinfo` collide with
    `datetime`; the ranking tries the noisiest names first.

**Runtimes.**
- No chosen revision needs Python 3.11.
- pendulum needs Rust, built with the pinned cargo 1.97.0.

**Move Option (a)** (`move_retarget.json`):
- Compatible for 58 of the 64 move candidates. `v2.module_of` equals the import path for `src/` and flat layouts.
- Not for pydantic-ai's 6. Their nested `pydantic_ai_slim/pydantic_ai/` layout imports as `pydantic_ai.*`, so
  `module_of` would need the import root. 2 of the 10 validated moves are pydantic-ai.

**Before a v2 build:**
- New moves and hidden renames must use `rederive.py`'s non-revealing destination and name.
- New delete ids must not reuse v1's `bd-delete-NN`.
- One built delete is the commit of bug-fix task `bf-instructor-e9d5b84c`.
- Two revisions (litestar `d6e5c785`, pydantic `a656b75d`) and the 17 delete parents are new start states for the
  dense index.

**Full `tests/` suite (the 30-minute "hang"):** no single test hangs.
- Per file with a 180 s cap (under CPU load from this inventory), 12 PRISM-pipeline files hit the cap while still
  passing tests:
  - `test_causal_path`, `test_feature_masks_cache_parity`, `test_fuzzy_seed_suggestion`;
  - `test_index_cache_consistency`, `test_index_cache_decorated_parity`;
  - `test_nlq_p0`, `test_nlq_p1`;
  - `test_prism_selection_regressions`, `test_query_to_evidence`, `test_task_reachability`;
  - `test_two_pass_benchmark`, `test_two_pass_engine`.
- The other 302 files take 3,203 s in total.
- `test_debug_logger.py` fails as before: `prism.mcp.server` has no `upstream_callers_by_hop`, in frozen `src/prism`.
- The no-anchor tests (124) pass in about 20 s. The guard patch touches none of the slow files.

### 16.18 The pivot to refactors, and the v2 pre-registration (user, 2026-12-25)

**The pivot.**
- Bug-fix v2 is no longer the main outcome. Refactors are the primary benchmark. Two reasons:
  - **(a) Structural mismatch (§16.16):**
    - 68 % of the 125 bug-fix fixes are single-file with no cross-file contract;
    - only 9 (7 %) change or remove a definition that other source files use.
    - Those 9 are what PRISM's references and gateway are for. In the bug-fix runs, the reference tools went almost
      unused.
  - **(b) The floor:**
    - devstral-small-2:24b resolved 0 of 30 blind bug-fix runs in either arm (smoke 1 and the re-smoke);
    - it read the gold function's lines in 17 of them.
    - A sweep could not show a difference on resolution.
- **Kept:** the 9 cross-file bug-fix tasks (`decision_audit.json` `shape`) remain an optional follow-up slice. Nothing
  is run on them now.
- **Not done:** the stronger-model bug-fix pilot.
- **Untouched:** v1 (`frozen_prompts_v1.json`), `r3`, `src/prism`, `tasks_bugfix_v1.json`, and the frozen R4 records.

**Pre-registration: N = 72 tasks × 3 seeds, both arms (BASE_IDE, PRISM_GW_U).**
- **The tasks:** v1's 27 frozen refactor tasks, plus 45 new ones.
  - The new tasks come from `v2_select.py`, in its pick order (round-robin over rename / signature / move / delete,
    alternating pilot and held-out repositories).
  - The first 45 that pass the v2 blind-prompt pass are taken.
  - There is no 27 × 3 look first.
- **Primary analysis:** all 72, the task-level sign-flip test (`docs/r4/phase3/power.py`), α 0.05 two-sided.
- **Sensitivity rows, reported alongside:**
  - the 45 new, unseen tasks;
  - the 64 tasks outside smoke 1 (72 minus smoke 1's 8 refactor tasks).
- **Task rules for the 45 new:**
  - ≥ 2 non-test caller files;
  - one task per (repository, target);
  - `rederive.py`'s non-revealing names for renames and moves;
  - fresh `v2-*` ids;
  - no commit shared with a bug-fix task.
- **v1's 27 by the same caller count** (`refactor_inventory/v1_callers.json`): 21 have ≥ 2 caller files. They stay
  in, since v1 is frozen.
  - The 6 that do not: p3-hidden-07-na, p3-hidden-08, bd-signature-01, bd-delete-05, bd-delete-06, bd-delete-10.
  - Deletes are counted from the developer's diff.

**Power** (13 % discordance, R4's rate and smoke 1's 1 / 8; ICC 0.44; task-level sign-flip):

| Rows | Tasks | Winner's share 75 % | 85 % |
|---|---|---|---|
| Primary | 72 × 3 | 0.44 | **0.79** (0.89 at ICC 0.2; 0.71 at ICC 0.6) |
| Sensitivity: outside smoke 1 | 64 × 3 | 0.38 | 0.75 |
| Sensitivity: new only | 45 × 3 | 0.29 | 0.54 |

**Budget.**
- **Runs:** 72 × 3 × 2 = 432 runs at 427–555 s each (smoke 1's refactor mean, up to +30 % for v2), about 51–67 GPU-h.
- **Prep:** about 2–3 GPU-h for prompts and the index.
- **Buffer:** set-up and model reload, about 0.5 h per session.
- **Total:** about 55–74 GPU-h across 5–7 Kaggle sessions. At 30 GPU-h a week that is 2–2.5 weeks.

**Move Option (a), now general** (`v2.module_of(path, work)`):
- With the working tree, a file's module is its path from the topmost directory that still has an `__init__.py`
  (`derive_tasks.importable`).
- So `pydantic_ai_slim/pydantic_ai/x.py` is `pydantic_ai.x`. For `src/` and flat layouts the result is unchanged,
  so v1's 8 moves score as before.
- `retarget_move` passes the tree.
- **Checked over every move candidate and every package file of the 15 repositories** (`move_retarget.json`):
  - move candidates compatible: 67 of 73 before, 73 of 73 after;
  - package directories mismatched before the fix: pydantic-ai (21), litestar (45, all under `docs/examples`),
    fastmcp (11, `examples/`), werkzeug (8, `examples/`), scrapy (2, `templates/`), pydantic (1,
    `pydantic-core/python/pydantic_core`);
  - after the fix: 0 everywhere.

**`test_debug_logger.py`, reconciled:**
- It does not fail on a blocked tokenizer download.
- Its MCP-server subprocess dies because `prism.debug.recorder` patches `prism.mcp.server.upstream_callers_by_hop`.
  That name now lives in `prism.packer.candidate_index`.
- The mismatch is inside frozen `src/prism`, so it predates this work and is left as is.
- The `openaipublic.blob.core.windows.net` refusals in the logs come from other tests: tiktoken's encoding download
  is refused immediately, and PRISM falls back to its regex tokenizer.

**Round 2 of the CPU validation** (`refactor_inventory.validate2`, `v2_select.py`; `refactor_inventory/round2/`):
- **The rules applied:** ≥ 2 non-test caller files, `rederive.py` neutral names, one family per target, v1's targets
  excluded.
- **Derived:** 167 attempts, 59 passed:
  - signature 18 / 66;
  - move 16 / 33;
  - rename 11 / 30;
  - hidden rename 14 / 38.
- **Deletes:**
  - a second gate over the ≥ 2-caller pool, without round 1's commits or the colliding `e9d5b84c`: 21 / 50 passed;
  - 19 of those 21 built.
  - With round 1's ≥ 2-caller deletes, 27 deletes qualify.

**The qualifying list: 86 candidates, with no duplicate (repository, target).**

| Family | Candidates | Pilot / held-out | 2–4 / 5+ caller files |
|---|---|---|---|
| rename (11 plain, 14 hidden) | 25 | 10 / 15 | 21 / 4 |
| signature | 18 | 6 / 12 | 16 / 2 |
| move | 16 | 6 / 10 | 10 / 6 |
| delete | 27 | 6 / 21 | 18 / 9 |

- **By repository:**
  - pilot: arrow 2, cattrs 7, marshmallow 4, packaging 2, pendulum 2, rich 3, aiohttp 1, scrapy 2, sqlglot 5;
  - held-out: fastmcp 15, instructor 9, litestar 7, pydantic 6, pydantic-ai 11, werkzeug 10.
- **The pick order's first 45:** rename 12, signature 11, move 11, delete 11; 24 pilot / 21 held-out.
- **The first 50:** 13 / 13 / 12 / 12.
- **Margin:** 86 is about 1.9 × 45, so it covers a prompt-stage loss well beyond 10 %.

### 16.19 The v2 prep job: prompts, gate, freeze, index (user, 2026-12-26; `kaggle/noanchor_v2_prep_cell.py`)

**Candidate records** (`v2_tasks.py`; `reports/task_general/phase4/noanchor/v2/`):
- **Derived (59):** all rebuilt with `rederive.py`'s neutral names. Each carries `derive_tasks` / `hidden_tasks`'s
  fields and prompt, and v4's text-uses rule and `text_places` for renames and moves.
- **End-to-end scoring check** (`derive_scoring_check.check_task`), 59 of 59: the gold tree resolves and passes the
  done gate; the start does neither.
- **Deletes (27):** taken from the delete builds, already checked the same way, under fresh `v2-delete-NN` ids.
- **The file:** `tasks_v2_candidates.json` (86, in pick order), with gold patches in `v2/gold/`.
- **Runtimes:** every environment is Python 3.12 (pip or uv.lock); none needs 3.11.

**Writer inputs** (`v2/inputs/`): exported in pick order with `prompts.writer_request`. All 86 original wordings fail
the scrubber, as expected.

**Picker tie-breaks, locked** (`v2_select.family_queue`, `pick_order`, `freeze`):
1. **Pilot runs out:** within a family, turns alternate pilot / held-out. When one side runs out, the other side's
   next candidate of the same family takes the turn.
2. **Repositories:** within each (family, side), repositories take turns round-robin (`PILOT` / `HELD_OUT` order),
   so fastmcp, pydantic-ai and werkzeug do not cluster. Within a repository: most caller files first, then the target
   name.
3. **Renames:** the 12 rename slots take hidden renames first. Plain renames are used only after every hidden rename
   (14 hidden are available).
- **Quotas:** rename 12, signature 11, move 11, delete 11, filled round-robin. A family that runs out gives its slots
  to the others, round-robin.
- **If every candidate passes:** the 45 are 12 hidden renames, 11 / 11 / 11, 22 pilot / 23 held-out, at most 5 per
  repository.

**The gate** (`v2_prep.prompt_gate`, `setup_gate`): consumed in pick order, only as far as the freeze needs.
- **The prompt:**
  - accepted by the scrubber (v1's Pass 1, then Pass 2; no Pass 3);
  - no "reveals the target" flag. One candidate has it: v2-signature-13, whose parameter is named like the target.
  - `prompt_leaks`: no hidden test name (fail-to-pass functions and classes, the generated test's stem), and no
    `.py` path.
- **The start state:**
  - the isolation audit;
  - for a move, the Move Option (a) dry check;
  - the baseline set-up / start check on the pinned 3.12.13 / uv 0.13.10 / Rust 1.97.0 image. It also writes the
    expected-test filter each Phase B run reads.
- **Local dry run:** 5 candidates (one per family, plus a pydantic-ai move) all pass the start-state gate on the
  same pins.

**Move Option (a) on the real v2 moves** (`v2/move_dry_check.json`):
- All 16 v2 move tasks' hidden patches were retargeted to a sibling module in the same package directory.
- 16 of 16 rewritten cleanly, with nothing left naming the expected module.
- That includes the 5 pydantic-ai moves (`pydantic_ai.relocated_ops`, `pydantic_ai.profiles.relocated_ops`).
- A unit test builds the nested `pydantic_ai_slim/pydantic_ai/` layout itself.

**The job (one GPU session, about 2–3 h):**
- **Order:**
  - prompts for all 86 in pick order, with 2 CPU workers running the start-state gates (the first quota + 6 of each
    family) beside the writer;
  - then the freeze;
  - then the dense index of only the frozen 45's new start states (`v2_prep.dense_plan_v2`: those not in
    `dense_plan.json`).
- **The index:** written to `/kaggle/working/noanchor_index_v2`, built with the pinned encoder (revision `516f4baf`,
  files sha-checked against v1's index). It is saved as a new dataset, never as a version of
  `noanchor-index-jina-v2`. A sweep looks up each task's state in v1's index, then v2's (`index_dir_for`).
- **The frozen set:** `frozen_prompts_v2.json` and `tasks_v2.json` are written to the job's results folder. They are
  copied into `harness/experiments/r4/noanchor/` in a reviewed local commit; v1's files are never written.
- **If fewer than 45 pass:** nothing is frozen and no index is built.

### 16.20 PRISM_GW_U's live architecture at `ad58c989`, and four gateway fixes for v2 (user, 2026-12-26; `ugateway.py`, `gateway_replay.py`)

**What PRISM_GW_U actually runs (the code at `ad58c989`; this corrects earlier, broader descriptions).**
- **No four-axis tags.** The index is built with `lazy_tags=True`. No U tool or gateway path reads the tags. The P4
  sibling-exemplar packer is not wired into U.
- **Callers are found by a 0–1 BFS.** `prism_change_context`'s callers and impact sections call
  `walk_callers` (`src/prism/packer/candidate_index.py:365`). It runs over the reverse call graph, up to 6 hops; a
  0-weight step goes to the front of the deque (`:277`). U uses no Dijkstra, no budgeted knapsack and no packer
  scoring.
- **`prism_find_references` does no scoring.** It lists resolved places (whole statements) and text mentions in file
  order, without ranking.
- **`static_guard` is advisory and runs only after an edit.** It runs after each applied edit, never at `done`, and
  never blocks. Its arity check uses only confident CALLS edges. It skips TENTATIVE_CALL edges, `name_match` edges
  (`static_guard.py:240`) and INSTANTIATES edges.
- **`capture_pre_snapshot` is unused.** `phase_b.py` never calls it, so U carries none of the delete packets (D1–D3).
- **The v2 prep cell is unaffected.** `kaggle/noanchor_v2_prep_cell.py` runs prompts, the gate, the
  freeze and the index. Its env_check imports only `prepare` / `start_expected` from `phase_b`, which imports
  `UGateway` lazily inside `run()`. The prep cell therefore never runs `ugateway.py`, and these fixes do not require
  rebuilding or re-running it.

**The bug (smoke 1, `bd-move-05-na`, PRISM_GW_U).**
- At turn 7 the agent created `rich/relocated.py`, including its own temporary copy of `class ColorTriplet`.
- At turn 20 it removed that copy. The gateway classified the removal as a delete and committed the target
  `rich.relocated.ColorTriplet`, which never existed in the start tree.
- That target then blocked every `done` from turn 21 to turn 60. A blocked `done` never counts toward
  `STUCK_DONE_REJECTIONS`, so the run ended at the turn cap, stuck, with a tree that passes 18/18 hidden tests under
  Move Option (a).

**The four fixes.** All are on only with `--v2` (`UGateway(fixes=True)`); a v1 run is unchanged.
1. **Only start-tree definitions are committed.** A changed definition becomes a target only if it exists in the
   start tree. The check uses `git show <start_tree>:<file>` (`phase_b.start_text`), falling back to the gateway's
   own `base._orig`. Anything else is logged as a `def_change` with status `not_in_start`. This covers both a file
   the run created and a temporary helper added to an existing file. Every `target_commit` event now records
   `in_start`.
2. **A cap on consecutive gateway `done` blocks** (`DONE_BLOCK_CAP = 3`, in `ugateway.py`; `r3/loop.py` is
   untouched).
   - The 1st to 3rd consecutive blocked `done` with no applied edit in between are blocked as before. The 3rd
     message adds: "PRISM will not block done again until you edit a file".
   - The 4th passes the gateway and goes to the neutral done gate, the same gate either arm meets. It is logged as
     `blocked_done_cap`.
   - Any applied edit resets the count.
   - Why this design: it keeps the gateway's worklist binding while the agent is still working. It turns a
     gateway-only dead end into what BASE_IDE would face, without giving the gateway a veto that outlives the
     agent's attention. The cap of 3 matches `STUCK_DONE_REJECTIONS`, which the gateway could otherwise dodge.
3. **The whitespace-fixed edit is resolved against the pre-edit index.** `_actual_changes` now runs before
   `base.after`. `base.after` calls the static guard, which re-indexes. Until that call the layer's builder is still
   the pre-edit index (`reference_places` does not sync), so a delete whose text was whitespace-fixed resolves its
   definition correctly.
4. **No static-guard notes on `tests/test_scratch_*.py`.** The agent's scratch tests are its own; the guard is
   never called on them.

**Smoke audit, check 5.** It now also fails a run with a `target_commit` whose symbol was not in the start tree
(`spurious_commits`).
- v2 runs are judged by the event's `in_start` field.
- Older logs use a lower bound: a commit in a file the run created.
- On smoke 1 it flags exactly one run, `bd-move-05-na__PRISM_GW_U__910`, which committed `rich.relocated.ColorTriplet`
  at turn 20 (`v2_verify/gateway_replay/smoke1_check5.json`).

**Replay (`gateway_replay.py`, CPU).** The logged tool calls of `bd-move-05-na__PRISM_GW_U__910` (turns 1–26) were
replayed through a fresh UGateway on the real index of the rich clone.
- **Legacy:** this reproduces the run exactly. Turn 20 commits the `rich.relocated.ColorTriplet` delete, and turns
  21–25 are all blocked, matching the log.
- **With the fixes:** turn 20 gives `def_change` `not_in_start` and no commit; the only target is still
  `rich.color.blend_rgb` (move). The turn-21 `done` is not blocked, and the neutral gate's binding check raises no
  challenge, so `done` succeeds at turn 21.
- Outputs: `v2_verify/gateway_replay/bd-move-05-na_U{,_fixes}.json`.

**Smoke 1 refactors, outcome-gated.** A run counts as resolved only if it ended by `done`, its hidden tests pass and
the derived check passes; moves use Move Option (a) from `v2_verify/moves.json`.

| task | BASE_IDE | PRISM_GW_U |
|---|---|---|
| bd-delete-05 | – (target kept) | – (target kept) |
| bd-delete-08 | – (target kept) | **R** |
| bd-move-05-na | **R** (done 19) | – stuck at 60 (tree 18/18 + derived OK) |
| bd-move-07-na | **R** | **R** |
| bd-signature-02 | – (4/500 fail) | – stuck |
| bd-signature-03 | – (10/998 fail) | – (10/998 fail) |
| p3-hidden-07-na | – stuck | – stuck |
| p3-hidden-10-na | **R** | **R** |
| **total** | **3/8** | **3/8** |

With the fixes, the replay shows U's move-05 run accepted at turn 21 on a tree that resolves. So the bug turned
PRISM_GW_U from 4/8 into 3/8.

### 16.21 The 72 × 3 sweep cell and the mechanism checklist (user, 2026-12-26; `sweep.py`, `kaggle/noanchor_v2_sweep_cell.py`, `mechanisms.py`)

**Three edge cases, checked before building the cell.**
- **A file absent from the start tree.** `phase_b.start_text_reader` (lifted out of `run` so it can be tested) answers
  None when `git show <start tree>:<file>` fails. `UGateway._in_start` then says "not in the start tree" and never
  falls back to `base._orig`.
  - This matters for a file the agent creates outside `edit_file` (e.g. with `run_shell`): there `_orig` holds the
    agent's own definitions.
  - Test: `test_git_show_reader_treats_a_new_file_as_absent_without_fallback`.
- **Scratch-test edits no longer reset the blocked-`done` cap.** Writing `tests/test_scratch_*.py` is not progress on
  the code, so it no longer resets the count (one line in `ugateway.after`).
- **The smoke audit never overwrites a committed report.** `audit(report_dir=...)` writes where the caller says.
  - Without `report_dir`, it refuses (`FileExistsError`) to write over `smoke_audit.json`, `anchor_log.jsonl` or
    `SMOKE_AUDIT.md` already in the run folder.
  - The CLI gains `--report-dir`. The sweep cell writes each seed's audit to `sweep_v2/audit/seed_<s>/`.

**The sweep (`sweep.py`; the cell only orchestrates).**
- **Tasks:** v1's 27 refactors and v2's 45, every run with `--v2`.
  - v2's are built from `frozen_prompts_v2.json` + `tasks_v2.json` the way `phase_b_tasks` builds v1's.
  - Each task's record is passed to `phase_b` as a JSON file. `env_check` now also takes a task record, so v1 and v2
    filters are computed by the same code.
- **Seeds:** 911, 912, 913. §16.6 put the full sweep at seed 911; 910 was the smoke test.
- **Order:** seed by seed. Inside a seed, the families go round-robin, and inside a family the tasks follow
  `v2_select.family_queue` (pilot / held-out alternating, repositories in turn; ties by id). Each (task, seed) pair runs
  both arms back-to-back.
- **Arm order:** the arm that goes first alternates inside each family and flips by seed.
  - Alternating by pair index alone would have given rename and move BASE first, and signature and delete U first,
    in every seed.
- **Dual index:** both datasets must be attached, under different names, with the same encoder files and pinned
  state / vector counts.
  - Every start state is resolved (v1's first) before Ollama starts.
  - A state in neither index stops the cell, naming the task.
- **The expected-test filter:**
  - v2's 45 come from the prep job (`kaggle_prep/expected/`); v1's 27 are computed on CPU in the first session. Each
    is copied once into `sweep_v2/expected/`.
  - After each pair, `filter_parity` checks that both runs read the file as written: source `pre-step`, the same
    before / after / dropped.
- **Resume:** the results folder is restored from GitHub, and the run order resumes at the first unfinished run.
  - A run with 2 failed attempts is given up and reported.
  - A run killed by the soft stop is not counted as a failure.
- **Soft stop:** no pair starts after 10.5 h, or when its runs would not end by 11 h at the slowest run so far
  (30 min before any). A run still going at 11.25 h is killed and runs again next session. That leaves about 45 min for
  the audit and the final push before Kaggle's 12 h.
- **Pushes:** after every pair, and at the end of the session.
- **Diagnostics, per session and cumulative** (`SWEEP_STATUS.md`, `sweep_status.jsonl`):
  - checks 3 / 4 / 5 per seed;
  - PRISM_GW_U's commits, spurious commits, skipped `not_in_start` changes, `target_unresolved`, `blocked_done_cap`
    and done blocks;
  - filter parity;
  - cycle triggers (on a compacted read or not, an edit within 5 turns);
  - `edit_file` mismatches;
  - scratch tests (made / run / removed);
  - outcomes;
  - `ollama ps` after load and at the end;
  - one Ollama server log per session, joined for check 3's truncation search.
- **Not pinned yet:** the commit, the trees, the v2 frozen files' sha256, the v2 index dataset's name and counts.
  These are filled after the prep job's outputs are reviewed. Until then the cell stops at its first check
  (tested).
- **Output size:** smoke 1's 32 runs took 11 MB, so 432 runs come to about 150 MB in the results folder, plus about
  3 MB of Ollama log per session. No single file is near GitHub's limits.

**The mechanism checklist** (`mechanisms.py`; document `docs/r4/phase4/noanchor_mechanism_checklist.md`, generated
from it).
- **What it holds:** 42 items in 6 groups. Each names its checks: pytest tests, the cell's pre-flight, post-run audit
  keys, or manual.
  - 40 items have at least one automated check; 2 are manual only.
  - P8: `prism_find_references` does no scoring. This is a reading of the code and of the paper's wording.
  - A7: the wording of the paper, and explaining each failing row.
- **What keeps it honest** (`tests/test_noanchor_mechanisms.py`, a few seconds):
  - every named test must exist;
  - the document must equal what the manifest generates;
  - the post-run section must be printed in `SWEEP_STATUS.md` and `SMOKE_AUDIT.md`. On smoke 1 it marks check 5's
    spurious `ColorTriplet` commit FAIL.
- **New contract tests:**
  - **Inactive mechanisms in PRISM_GW_U:** a real U run on the tiny repository (lookups, change context, a rename,
    done), with every inactive mechanism wrapped to record a call. The wrapped entry points:
    - four-axis tags: `TaggingEngine`;
    - Dijkstra / D_hybrid: `DistanceEngine` and `continuous_dijkstra`'s functions;
    - the packers: `ContextKnapsackPacker` and `submodular_knapsack`;
    - the sibling exemplar;
    - `capture_pre_snapshot`.
  - What that run asserts: none of these is called; `walk_callers` is; the index is built with `lazy_tags=True`; the
    loop gets no ledger.
  - **Negative control:** routing the same run's change context to PRISM's knapsack-packed `get_symbol_context`
    records `ContextKnapsackPacker`, `DistanceEngine` and `TaggingEngine`, so the wrappers do catch these calls.
    The exemplar's wrapper has no such control: on the tiny repository it would only run for a registry.
  - **The other new tests:** live tools = the documented menu; pinned constants across code and cells; outcome gated
    on done; possible references never block done; `static_guard` reads confident CALLS edges only (frozen source as
    the contract); frozen code untouched (the FROZEN_OK check as a test).
- **Gaps the request did not list, now on the checklist:**
  - the encoder match between the two indexes (S3);
  - arm-order counterbalancing (F6);
  - the attempts / given-up policy (A5);
  - Ollama logs joined across sessions (H3);
  - the frozen-code check (P9);
  - the checklist's own integrity (A6).
- **Too brittle or not worth automating:**
  - P8's "no scoring", and the paper's wording;
  - the exemplar's negative control.
  - Look-alike rules and `static_guard` behaviour are covered by tests in the slow PRISM suites
    (`test_prism_gateway.py`, `test_phase1.py`). The checklist names those tests rather than copying them.

### 16.22 The prep job's result, three pre-pin fixes, and the sweep pin (user, 2026-12-26)

**The prep job** (`kaggle_prep/`, code `f9a59526`).
- **Freeze:** 45 tasks were frozen. The prompt-list and task-list sha256s are both verified. Each record is byte-for-byte
  its candidate record. An independent re-run of `prompt_leaks` and the reveals-target rule over the 45 prompts finds
  nothing.
- **Prompts:**
  - Pass 1 accepted 50 of 86. Pass 2 accepted 19 of the 36 it retried. The frozen 45 are 32 Pass-1 prompts and
    13 Pass-2 prompts.
  - 10 of the frozen prompts were written with the banned-word hint shown.
  - The only mechanical flags are informational: "signature: the parameter name stays in the request" (all 12
    signature tasks, as in v1), "little to describe" (4) and homonyms (7).
- **Gate:** 64 candidates were gated in pick order; 19 failed:
  - 17 prompts not accepted (14 renames, 3 signatures);
  - 1 signature whose requested name reveals the target (`v2-signature-13`);
  - 1 move with a prompt leak (`v2-move-09`).
- **Setup:** every candidate that reached the start-state gate passed it, with no setup failure. All 45 frozen tasks
  have their `expected/<id>.json`.
- **Split** (by `v2_family`): rename 11 (4 hidden, 7 plain), signature 12, move 11, delete 11.
  - All 25 rename candidates were gated and only 11 prompts were accepted. The rename queue ran out, and its spare
    slot went round-robin to signature, the locked spill rule of `v2_select.freeze` (§16.19).
  - Pilot / held-out: 19 / 26. The pick order's first 45 would have been 24 / 21; the rejected prompts fell mostly on
    pilot repositories.
  - Family × side:

    | | rename | signature | move | delete |
    |---|---|---|---|---|
    | pilot | 5 | 2 | 6 | 6 |
    | held-out | 6 | 10 | 5 | 5 |

  - Per repository: aiohttp 1, arrow 1, cattrs 5, fastmcp 4, instructor 8, litestar 6, marshmallow 2, packaging 1,
    pendulum 1, pydantic 1, pydantic-ai 4, rich 1, scrapy 2, sqlglot 5, werkzeug 3.
- **Index:**
  - 11 new start states, 75,850 vectors (97,893 chunks), 135 MB:
    - aiohttp 1, fastmcp 1, litestar 2, marshmallow 1, pydantic 1, pydantic-ai 1, sqlglot 4;
    - complete, revision `516f4baf`;
    - fp16 index vs fp32 cosine ≥ 0.99996.
  - The encoder files the runs use (`onnx/model.onnx`, `onnx/model_fp16.onnx`, `tokenizer.json`) have the same
    sha256 as in v1's index. v1's manifest also lists the unused `onnx/model_quantized.onnx`.
  - Of the 72 sweep tasks, 57 start states are in v1's index and 15 in v2's (all 15 are v2 tasks); none is in
    neither.
- **Checklist:** the prep job ran at `f9a59526`, before the checklist existed, so it produced no checklist section.

**Three pre-pin fixes** (`sweep.py`, the cell; tests in `test_noanchor_sweep.py`).
1. **The encoder check was too strict.** The cell compared the two manifests' whole sha256 maps, so v1's extra
   `model_quantized.onnx` entry would have stopped Session 1.
   - It now compares the encoder files the runs use (`encoder_mismatch`).
   - The indexes are also found by what their manifests hold (`identify_indexes`, by the plan's sha256), not by the
     dataset's name. So any slug works, and a missing or doubled dataset stops the cell.
2. **A real check-3 failure now halts.** A truncation-guard error (`PromptOverflow` / `PromptShortfall`) ends a run
   normally: exit 0, with a `.score.json` whose `end` is `model_error: ...`. So it would have counted as done, never
   retried and never given up, and been caught only by the end-of-session audit. Now, after every run:
   - a guard error, or a new `truncating input prompt` in Ollama's log, halts the cell. It writes a sticky
     `HALT.json`, which every later session refuses to pass until a person removes it, and pushes.
   - The guard-error run is quarantined: all its files, the score included, move to `attempts/`, so it runs fresh
     rather than resuming its loop.
   - Any other model error is quarantined the same way, and two in a row stop the session.
3. **Pushes happen after every run, not every pair.** A finished Arm 1 is pushed before Arm 2 starts, so a kill at
   11.25 h, or Kaggle's own limit, never loses it.
   - v1's 27 expected-test filters are pushed as soon as Session 1 computes them (about 15–25 min of CPU, once).
     Later sessions restore them with the results folder and keep them.
   - Each push retries up to 10 times with backoff, and a failed fetch is retried, not fatal.

**The pin.**
- `frozen_prompts_v2.json` and `tasks_v2.json` are copied unchanged into `harness/experiments/r4/noanchor/`.
- The cell pins:
  - their sha256;
  - both index plans' sha256 and v2's counts (11 states, 75,850 vectors);
  - the code commit and its `src` / `harness` trees.

### 16.23 The v2 index, rebuilt by an index-only cell (user, 2026-12-26; `kaggle/noanchor_v2_index_only_cell.py`)

**What happened.** The prep job built the index completely: its manifest says `complete`, and it measured 134.8 MB of
files under `/kaggle/working/noanchor_index_v2` just before its last push (`af59ef5a`, 06:02 UTC). Nothing in the
cell deletes it. The notebook's Output tab nonetheless showed no files, so the index could not be saved as a dataset.
The repository records do not say how that session was run. The likely causes:
- an interactive run, which keeps no Output Data (only "Save Version → Save & Run All" does);
- or a `/kaggle/working` too large to keep: the prep cell also put two copies of the SCE repository there (the clone
  and the push worktree, about 28,000 tracked files each, plus the editable install).

**The index-only cell.**
- **What it rebuilds:** the same plan (`kaggle_prep/dense_plan_v2.json`, sha-pinned): 11 start states of 7
  repositories.
- **Code:** the sweep's pinned commit `d67c1d5b`. `dense_index.py` and the chunker are unchanged since the prep job's
  `f9a59526`.
- **Encoder:** the same, with its three files sha-checked against v1's index; fp16 on CUDA.
- **Output:** written into `/kaggle/working/noanchor_index_v2` and nothing else. The code, the clones and the Hugging
  Face cache stay under `/tmp`.
- **GitHub:** read only, and only with a token if the repository is private. It never pushes.
- **Checks before it finishes** (any failure raises):
  - the index is complete;
  - 11 states, 97,893 chunks and 75,850 vectors;
  - every repository's vector count equals the prep job's manifest (the chunker is deterministic, so these are exact);
  - the plan's sha256 equals the sweep cell's `V2_PLAN_SHA`, so the sweep cell recognises the new dataset whatever
    its slug, with no re-pin;
  - fp16 vs fp32 cosine ≥ 0.999;
  - the on-disk counts the sweep cell checks.
- **At the end** it prints `ls -lh` of the index. Run it with "Save Version → Save & Run All (Commit)", then create a
  NEW dataset from the version's `noanchor_index_v2` output.
- **Tests:** `tests/test_noanchor_index_cell.py`. The pins agree with the repository and the sweep cell; the checks
  accept the prep job's own manifest and refuse a wrong one.

### 16.24 Sweep session 1 (Kaggle, 2026-12-27, code `d67c1d5b`; `phase_b/sweep_v2/`)

- **The v2 index dataset:** `rohithbabu7789/noanchor-index-jina-v2-refactor`, built by the index-only cell (§16.23).
  The sweep cell found it by its plan's sha256. Of the 72 tasks, 57 start states resolved in v1's index and 15 in
  v2's.
- **Progress:** 66 of 432 runs, i.e. 33 pairs of seed 911.
  - The session stopped by its soft stop at 10.50 h; the slowest run took 45 min.
  - The runs themselves took 10.0 h; the median run 423 s.
  - Next pair: `bd-signature-03`, seed 911.
- **Infrastructure:**
  - every run exited 0; no kill, retry, quarantine, halt or given-up run;
  - the model was 100 % on the GPU at a 32,768 context;
  - no `truncating input prompt` in Ollama's log; no guard error; maximum prompt 25,712;
  - all 72 expected-test filters present (v1's 27 computed this session); 33 / 33 pairs read them identically.
- **Checks:** checks 3, 4 and 5 pass for seed 911, and every post-run row of the checklist passes.
  - PRISM_GW_U committed 30 targets; none was spurious; there was no `not_in_start` change, `target_unresolved`
    event or `blocked_done_cap` hit.
- **Two zeros, both checked as real:**
  - **No gateway done block.** Every U run that called done had no tracked place left (`pending_at_end` 0 on every
    target). Several U runs cleared every place and then reached the turn cap without calling done:
    `bd-delete-04`, 49 places; `p3-hidden-05-na`, 43.
  - **No scratch test.** The scratch line is in both arms' v2 system prompts. On these refactors the model never
    wrote one; in the bug-fix re-smoke it did.
- **Descriptive only** (the pre-registered analysis runs on all 72 × 3):

  | | BASE_IDE | PRISM_GW_U |
  |---|---|---|
  | resolved | 4 / 33 | 7 / 33 |
  | done | 11 | 17 |
  | turn cap | 22 | 14 |
  | zero-edit | 8 | 6 |
  | `edit_file` mismatches / calls | 125 / 476 | 63 / 521 |
  | cycle triggers | 142 | 103 |

  - Paired: 3 both, 4 U only, 1 BASE only, 25 neither.
  - Resolved by family (BASE / U): move 2 / 4, rename 1 / 2, signature 1 / 1, delete 0 / 0 (8 pairs).
- **Projection:** at 66 runs per session, the remaining 366 runs need about 5.5 more sessions (6–7 in all, as
  planned).

### 16.25 Pre-registered sensitivity rows: an outcome-blind feasibility audit of the 72 tasks (user, 2026-12-28)

**When and what was known.** This was written on 2026-12-28 while sweep session 2 was running (126 of 432 runs
pushed). Session 1's 66 runs (seed 911, 33 tasks) had been read (§16.24); session 2's outcomes had not been read when
this section was committed. Two session-1 observations prompted the audit: `p3-hidden-08` (the prompt does not state
the required new name) and `v2-rename-13` (a large change). The flagged list below comes from a fixed rule applied to
the task records and start trees of all 72 tasks, with no run result as input.

**The audit** (`reports/task_general/phase4/noanchor/feasibility/audit.py` → `audit.json`; CPU, the local clones at
each task's start revision).
- **(a) A required identifier absent from the blind prompt:** a name the hidden tests need that the agent must create,
  which the prompt never states:
  - a rename's new name (`derived.new`);
  - a name the hidden tests import from the repository's own packages that occurs nowhere in the start tree;
  - for mined tasks, a function the gold change adds that the hidden tests use.

  The standard library and other packages are excluded. A move's new module is exempt, since Move Option (a)
  retargets the hidden tests to whatever new module the agent creates.
- **(b) More edit sites than the 60-turn budget allows at one edit per turn:**
  - where a task has a derived check, its own count on the untouched start tree (`derived_checks.check(...)
    ["remaining"]`, against the gold baseline);
  - otherwise (mined deletes), the number of gold functions changed.

  The threshold is more than 50 sites.

**Result.**

| Group | Tasks | Why |
|---|---|---|
| (a) required identifier absent from the prompt | `p3-hidden-08` (`handle_response`), `v2-rename-07`, `v2-rename-11`, `v2-rename-14` (`perform_step` each), `v2-delete-01` (`pre_handler_error`: the hidden tests use an attribute the developer's change adds) | Solvable only by guessing the exact name |
| (b) over the edit budget | `v2-rename-13`: 69 sites by the scoring's own count | Feasible only with edits that change several sites at once; not impossible |

- Every other task needs at most 40 sites (the largest: `v2-delete-10` 40, `v2-delete-18` 35, `v2-delete-21` 32,
  `v2-rename-10` 31).
- Every move prompt but one asks for a new module or file. `v2-move-15` says "a new location": ambiguous, but not
  excluded.
- Signature tasks need no new name; the parameter already exists.
- **What the audit cannot see:** a plain attribute (not a function) that only the gold change adds. Mined-task
  hidden tests that use one are not flagged unless the gold lists it as a function. `v2-delete-01` was caught because
  it does.

**Pre-registered analysis rows** (the primary analysis of §16.18 is unchanged):
1. **Primary: all 72 tasks.** Unchanged.
2. **Sensitivity S-feasible: 67 tasks.** All but group (a), the 5 tasks no arm can solve without guessing an exact
   name.
3. **Sensitivity S-budget: 66 tasks.** All but groups (a) and (b).

Each row uses the primary analysis's test, on the same seeds and both arms. Group (a) is expected to score 0 in both
arms, so excluding it cannot favour either arm; it only removes noise. The report will show both groups' observed
resolved counts, so that expectation is checked rather than assumed.

Nothing in the sweep changes: not the task files, the frozen prompts, the code pinned at `d67c1d5b`, or the cell.

### 16.26 Session 1 diagnostic: wrong-target edits and anchoring (session 1's 66 runs only; descriptive)

**Method.** A run edited a wrong target when it changed at least one definition (`def_changes`), none of them the
task's target, and the run was not resolved. Its first mistake is its first applied edit naming a wrongly changed
definition. After that turn, the diagnostic counts:
- applied edits, and how many of them name the wrong definitions;
- whether any edit names the right target;
- turns until the run ended, and how it ended.

**Which kind of mistake.** All 11 PRISM_GW_U cases and all 7 BASE_IDE cases are edits to a different existing
definition. None is the right definition given a wrong new name: those runs (`p3-hidden-08`, renamed to
`transform_raw_response`) count as "right target" here, and §16.25 excludes them in S-feasible. Two U cases need a
caveat:
- `v2-delete-01`: the agent removed `_make_error_handler`, the function enclosing the target `handler`.
- `v2-rename-13` (**corrected in §16.28**; the first version of this note was wrong): a plain wrong-target case,
  chosen by the agent before any PRISM call.
  - In turns 1–16 it searched "Serializer", found the changelog line "Rename `Serializer` to `Schema`", and opened
    `class Schema`.
  - Its first PRISM calls (turns 20–22) were already on `Schema`.
  - At turn 23 it renamed `class Schema` itself to `Conduit`, and the gateway committed exactly that edit.
  - Its earlier edit `parent: Schema | Field` → `parent: Conduit | Field` renames `Schema`, not `Field`.
  - §16.24's "403 places" are `Schema`'s; `Field` needs 69.
  - Gateway attribution matched the agent's edit on all 84 commits of sessions 1–3.

**Did the commit and worklist anchor the agent?**

| | BASE_IDE (7 runs) | PRISM_GW_U (11 runs) |
|---|---|---|
| first wrong edit, median turn | 8 | 9 |
| turns after it, total (median per run) | 257 (36) | 315 (28) |
| applied edits after it, total (per run) | 87 (12.4) | 194 (17.6) |
| of them naming the wrong definitions | 78 | 170 |
| runs that later named the right target | 3 | 5 |
| runs that ended with `done` | 2 | 5 |

On the 6 tasks where both arms went wrong (`bd-delete-04`, `bd-delete-05`, `v2-delete-11`, `v2-move-05`,
`v2-signature-05`, `v2-signature-16`):

| | turns after the mistake | edits after it | of them on the wrong definitions | ended with `done` |
|---|---|---|---|---|
| BASE_IDE | 203 | 54 | 45 | 2 / 6 |
| PRISM_GW_U | 145 | 89 | 83 | 4 / 6 |

**Reading (one seed; descriptive):**
- U did not spend more turns after a wrong choice; it spent fewer. It spent them on more edits to the wrong target,
  and more often finished that wrong change and called done: the worklist makes a wrong change efficient and
  confident.
- None of the 18 runs recovered: some later named the right target, but none was resolved.
- U's extra wrong-target runs (5) are tasks where BASE stalled instead:
  - `bd-delete-01`, `v2-delete-01` and `v2-rename-13`: BASE made 0 edits in 60 turns;
  - `p3-hidden-05-na` and `p3-hidden-14`: BASE edited the right definition but did not finish.

  The one BASE-only case, `v2-signature-09`, U resolved.
- So the gateway does not cause the first mistake: both arms make it around turn 8–9, from the same discovery
  tools. Once a wrong target is committed, it locks the agent in. That supports Track B's advisory check of the
  target before the commit (`docs/r4/phase4/post_sweep_roadmap.md`), not a change to the running sweep.

### 16.27 Finishing the sweep in 6 parallel shards (user, 2026-12-31; `kaggle/noanchor_v2_sweep_shard_cell.py`)

**Why.** The first Kaggle account ran out of GPU quota after session 3 (`bc582b4f`: 188 / 432 runs, 94 pairs; no
half-finished pair). The remaining 122 pairs (244 runs) are the schedule's positions 94–215: seed 912's last 50 (from
`v2-move-12`) and all 72 of seed 913. They run in 6 shards at once, 2 per account across 3 accounts.

**Reused from the confirmation study** (`kaggle/r4_confirm_wave*_cell.py`, `docs/r4/confirm/plan.json`):
- a frozen, sha-pinned plan;
- `SHARD_ID` set at the top of the cell;
- each shard writes only its own results folder on the same branch, pushing with a per-shard back-off, so no shard
  touches another's files.

**What stays identical** (pinned code `d67c1d5b`):
- `src/`, `harness/`, the task files, the frozen prompts, the original cell, and the base folder `sweep_v2/`;
- in the shard cell: the CONFIG block, so `config_sha256` is still `50650ee6…` (tested); every pin and run flag; each
  run's command; the pre-flight checks; the halts and quarantines.

**The plan** (`docs/r4/phase4/sweep_shards/shard_plan.json`, made by `make_shard_plan.py` from the base commit alone):
- **Pairs:** a pair's two arms always run together in one shard, in the schedule's arm order.
- **Balance:** each pair weighs its measured wall time, the mean of each task × arm over seeds 911/912. Largest go
  first to the least-loaded shard, then each shard runs its pairs in schedule order.
- **Result:** 20–21 pairs per shard, 6.44–6.48 h of run time each.
- **Embedded in the cell:** the plan's sha256 is pinned. At every start the cell checks the plan is exactly the
  pairs `bc582b4f` had not run, disjoint, and in the schedule's arm order. `DRY_RUN = True` stops right after that
  check, before any package, model or GPU step.

**What differs in a shard:**
- results go to `phase_b/sweep_v2_shard<k>/`;
- the expected-test filters and the isolation report are copied from `bc582b4f`, never recomputed; a missing one
  stops the shard;
- `shard_id` and Kaggle metadata are logged in `sessions.jsonl`, `pilot_runs.jsonl`, `filter_parity.jsonl`, `HALT` /
  `STOPPED` and the status (`SHARD_STATUS.md`);
- the attached `/kaggle/input` datasets and the two index folders matched are printed and recorded in
  `environment.jsonl`.

Seeds 912 and 913 now run at the same time. Runs are independent (same model, seed per run), so only wall-clock order
changes, never what a run sees.

**Soft stop, unchanged:**
- no pair starts after 10.5 h, or if it would not end by 11 h at the shard's slowest run so far (30 min before any);
- a run still going at 11.25 h is killed.

At about 6.5 h of runs plus about 0.75 h of set-up, a shard should end around 7.2 h without the soft stop ever
firing. If a session is cut short, re-running the same `SHARD_ID` resumes at its first unfinished run.

**The merge** (`scripts/merge_sweep_shards.py`, run once all shards are pushed). Sources are read with `git archive`:
the base folder at `bc582b4f`, and each shard folder at the branch tip.

It checks:
- the plan's sha;
- that the base folder at the tip is unchanged;
- that every shard run is in its shard's plan;
- 0 duplicates and 0 missing: exactly the schedule's 432 runs;
- that each shard's `expected/` is byte-identical to the base's;
- the filter parity of all 216 pairs.

It then writes `phase_b/sweep_v2_final/`:
- the run files;
- the logs, joined and tagged with their source;
- every session's Ollama log;
- the per-seed audits;
- `SWEEP_STATUS.md` and `merge_report.json`.

`--allow-incomplete` reports progress and writes nothing. Tests: `tests/test_noanchor_shards.py`, including an
end-to-end merge of the real base re-partitioned into base + one shard, and the refusals.

### 16.28 The 72 × 3 sweep's result (432 runs; `phase_b/sweep_v2_final/`, `phase_b/sweep_v2_analysis/`)

**The data.**
- 432 runs, merged from `bc582b4f` (188 runs) and the 6 shards of §16.27 (244 runs), by
  `scripts/merge_sweep_shards.py`:
  - 0 duplicates and 0 missing;
  - the expected-test filters byte-identical across all sources;
  - filter parity on 216 / 216 pairs.
- Every run exited normally. There were no kills, halts, quarantines or given-up runs, no truncation, and no guard
  error; the largest prompt was 27,199 tokens.
- The committed merge folder (3,128 files) added 17 new file objects, about 5.6 MB compressed. Every run file was
  already stored byte-for-byte under the base and shard folders.

**Pre-registered result** (`scripts/sweep_v2_analysis.py` → `ANALYSIS.md`; `docs/r4/phase3/clustered.py`; resolved =
outcome `resolved`; difference = PRISM_GW_U − BASE_IDE).

| Row | Tasks × seeds | BASE | PRISM | Only BASE / only PRISM | Difference | 95 % CI (clustered SE) | Sign-flip p |
|---|---|---|---|---|---|---|---|
| **Primary: all 72** | 72 × 3 | 54 | 77 | 7 / 30 | **+0.106** | +0.041 to +0.172 | **0.0028** |
| §16.18: the 45 new | 45 × 3 | 34 | 45 | 5 / 16 | +0.081 | −0.006 to +0.169 | 0.109 |
| §16.18: 64 outside smoke 1 | 64 × 3 | 46 | 67 | 7 / 28 | +0.109 | +0.037 to +0.182 | 0.0062 |
| §16.25 S-feasible: 67 | 67 × 3 | 52 | 75 | 7 / 30 | +0.114 | +0.045 to +0.184 | 0.0028 |
| §16.25 S-budget: 66 | 66 × 3 | 52 | 75 | 7 / 30 | +0.116 | +0.045 to +0.187 | 0.0028 |

- **The primary test rejects at α 0.05:** PRISM_GW_U resolves 10.6 points more runs than BASE_IDE (25 % → 36 %).
  - The clustered Obuchowski test (p 0.0015) and the task-level bootstrap CI (+0.042 to +0.171) agree.
  - The naive McNemar (p 0.0002) is secondary and anti-conservative under clustering.
- **Every pre-registered sensitivity row points the same way.** Only the 45-new row, the smallest (power 0.54 at
  planning), is not significant on its own.
- **The effect is concentrated, not general:**
  - by family (BASE / PRISM resolved): move 28 / 40 (only-PRISM 13 vs only-BASE 1); rename 9 / 18 (11 vs 2);
    signature 10 / 11; delete 7 / 8;
  - by set: v1 20 / 32, v2 34 / 45;
  - by seed: 911 18 / 23, 912 18 / 29, 913 18 / 25.
- **Endings (BASE / PRISM):** resolved 54 / 77; done but wrong or incomplete 44 / 59; turn cap 116 / 73; token budget
  2 / 7; given up 0 / 0.

**A correction to §16.25 (post hoc, reported beside the pre-registered rows, not replacing them).** §16.25's check
matched only the exact identifier.
- `v2-rename-11` and `v2-rename-14` state theirs in words ("perform step"). Both arms resolved `v2-rename-14` in 2
  of 3 seeds.
- Only `p3-hidden-08`, `v2-rename-07` and `v2-delete-01` truly omit the required name. None of the three was resolved
  by either arm.
- Corrected rows: 69 tasks +0.111, p 0.0028; 68 tasks +0.113, p 0.0028. So the pre-registered exclusions changed
  nothing.
- `v2-rename-13` (69 sites) was resolved by neither arm in any seed.

**Check 4 re-audited with real gate turns.**
- Every BASE_IDE gate message had been logged at turn 0. 109 gate messages in 101 runs were given their `done`
  call's turn (0 unmatched), and Check 4 was re-run unchanged on all 432 runs.
- `bd-move-01-na__BASE_IDE__912` and `v2-move-15__BASE_IDE__912` clear: in both, the agent had named the function
  itself before the gate did.
- **No leak remains in any of the 432 runs.**

**Check 5: one finding in 432 runs.**
- `v2-delete-11__PRISM_GW_U__912`: the agent deleted a parameter line from `resolve_dependency`'s multi-line header.
  The gateway saw the signature change but its family gateway found no target in the edited statement, so the change
  was never committed.
- A gateway limitation of the pinned code. That run had already deleted the wrong class and ended at the turn cap.
- No other Check 5 flag.

**Behaviour over all 432 runs (BASE / PRISM):**
- **Target selection:**
  - wrong-function runs: 43 / 53; in 24 / 30 of them the target had already been shown by a search before the first
    edit;
  - the first `semantic_search` put the target in its top 5 in 112 / 110 runs (of 202 / 190 that searched), and at
    #1 in 74 / 73.
- **Stalls:** 10+ lookups and no edit by turn 30 in 53 / 27 runs; 1 / 0 of those resolved.
- **Unfinished but complete:** 37 PRISM_GW_U runs hit the turn cap with every tracked place done, 13 of them with
  every hidden test passing.
- **Done blocks:** the gateway blocked `done` 0 times in 216 U runs.
- **Reading, descriptive:** PRISM_GW_U's gain comes from finishing and from fewer stalls, not from choosing targets
  better. It chooses wrong about as often as BASE_IDE, and the gateway's done block never fired, so no effect can be
  credited to it. Both arms stall or stop short often, and a finish signal (Track B) targets the 37 complete-but-unfinished runs.
