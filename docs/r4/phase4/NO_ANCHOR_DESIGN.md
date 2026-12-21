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
- **Index build: one Kaggle job.**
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

**Writer:** an OpenAI-compatible API (OpenAI or Groq).

- **What it sees:**
  - for a refactor, the original instruction and the target's code;
  - for a bug-fix, the fix's source diff and the test diff.
- **What it never sees:** summary cards, PRISM output, or any engine's ranking.

**Correction to the first draft:** the writer does see the change. It cannot describe a change it has not seen.
Name-freeness is therefore enforced after writing, by the scrubber, not trusted to the writer. The writer answers
JSON (`prompt`, `ambiguous`, `ambiguity_reason`) at temperature 0.3, seed 907.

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
| **Reveals the target** | **14** | 6 hidden renames whose new name is the old name plus `Impl` (`TransformImpl`), and all 8 moves (destinations like `fns_raise_error.py`). They need a neutral new name or destination, then re-gating. **Until then, `tasks_v4` contributes 16 usable tasks** (2 renames, 7 deletes, 7 signatures), and the track has 143 |
| Signature | 7 | the parameter name stays in the request (a user would say it) |
| Multi-site fix | 28 | bug-fixes touching more than 3 functions: reviewed for describability |
| Homonym | 1 | the target's name is defined more than once in the repository |
| Little to describe | 1 | no docstring and at most 3 body lines |

**Key and run.**

- `generate` refuses to run without `--confirm`.
- The key goes in through this environment's secure credential form for `api.openai.com` (or `api.groq.com`); the
  network proxy injects it. It is never pasted into chat or the repository. `NOANCHOR_API_KEY` is the fallback for a
  local run.
- Output: `generated.jsonl` with every attempt and the scrubber's verdict.
- `review_sample.md`: 25 accepted prompts drawn with seed 907, with their flags, for your spot-check before the
  freeze (sha256).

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

1. **Your approval and key** for the writer run (§3): OpenAI or Groq. Then the review sample, then the freeze.
2. **Re-derive the 14 revealing tasks** with neutral new names and destinations, and re-gate them. Done locally,
   before the freeze.
3. **The Kaggle dense-index job** (§2.3): one CPU-only Kaggle job, or GPU if the ONNX runtime benefits.
4. **A1 scoring** (zero GPU).
5. **The Kaggle v2-card job**, then **A2 scoring**.
6. **Build and verify U** (§1.3) with Phase A's chosen `prism_search`. Then `BASE_CLI` / `BASE_IDE`'s new LSP tools.
7. **Grow the pool toward ~250** (§5.1), then the Phase B pin.
