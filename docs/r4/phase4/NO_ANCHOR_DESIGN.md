# No-anchor track: architecture audit, baselines, Phase A plan

Design only (2026-12-21). No code changed, no arm `M`–`T` changed, no GPU job, and the frozen R4 records are
untouched. Everything below was read from the code at `8422b0f7`.

## 0. The finding that shapes everything

**PRISM's multi-turn completeness machinery needs the target named in the prompt.**

- The gateway is built from the task prompt: `Gateway(work, task["prompt"], refs)` in `r3/runner.py`.
- It reads two things from the prompt text:
  - the **family**, by regex on the prompt's first word (`Rename` / `Remove` / `Make the parameter … keyword-only` /
    `Move the function … into a new module`);
  - the **target**, from "`` `path.py` (it is defined at line N) ``" and backticked names (`infer_target`).
- `self.target` is set nowhere else.
- So on a plain-English prompt, `target is None`, and these switch off:
  - place tracking, the live worklist, the delta status;
  - the look-alike blocks;
  - the `done` block ("N places left").
- What remains is the post-edit static guard and the D3 timeout note.

**Consequence: running R, S or T as-is on no-anchor prompts tests PRISM with its main multi-turn feature switched
off.** A fair test of goal 2 needs a new arm in which the gateway adopts the target during the run (§1.3). That is a
code change, made as a new arm; `M`–`T` stay frozen.

**The second finding: the PRISM menu has no plain-English search tool.**

- R, S and T expose `prism_change_context`, `prism_find_references` and `prism_read_code`. Each takes a symbol or
  `path:line`.
- `prism_ask`, the summary-card search, was dropped from the menu in M (`TOOL_MENU_AUDIT.md`).
- Discovery in R and S is therefore the shared `grep` alone. T adds a BM25 packet before the task.

## 1. Architecture audit: what each PRISM arm has today

### 1.1 Components (from `r3/runner.py` `phase1_gateway`, `phase2_gateway`, `arm_t_gateway`; `r3/tools.py`)

| Component | What it is | R | S | T | Works without a named anchor? |
|---|---|---|---|---|---|
| Edit-aware index (`prism.session.workspace.WorkspaceIndex`, W3 incremental re-index) | the graph follows the agent's edits | on | on | on | yes |
| W2 lazy set-up (tags, MCP context built only if read) | cost only | on | on | on | yes |
| W1 "routing" (`ToolLayer._route_symbol`) | resolves `path:line`, `pkg/mod.py:name`, `module:name` to a qualified name. **Not intent search**: it never takes words | on | on | on | needs a symbol or location |
| `prism_change_context` (contract, callers, impact counts; Option A honest impact and truncation notes) | per symbol | on | on, with Phase 2 sections | on | needs a symbol |
| `prism_find_references` (whole statements, `occurrence` hints, text mentions, possible references) | per symbol | on | on, with wiring edges and re-exports | on | needs a symbol |
| Gateway place tracking, live worklist, delta status, compact pointers, `done` block | multi-turn completeness | on | on | on | **no**: off without a prompt target (§0) |
| Post-edit static guard (`prism.gateway.static_guard`): new syntax, import, undefined-name and arity problems, repository-wide, after each edit | breakage check | on | on | on | **yes**: runs on every applied edit |
| D3 timeout note | test hang hint | on | on | on | yes |
| Phase 2: wiring graph, forward slice, four-axis sibling exemplar, failure slice | per symbol / per traceback | off | on | off | needs a symbol, or a failing test |
| BM25 task packet (4K tokens) and failure packet (`T_combined`) | lexical discovery | off | off | on | **yes**: the only plain-English entry point in any arm |
| Summary cards and `NLQIndex` (`prism.ask`, `prism.query.nlq`) | plain-English search over summaries | **off** | **off** | **off** | yes, if it were in the menu |
| Tagger tags, contracts, hierarchy/flow, metamodel, distance engine | | off | off | off | — |

### 1.2 Summary cards

- **v2 is the locked, shipped summarizer.** Cards are written by `qwen2.5-coder:14b-instruct-q8_0`
  (`prism.summaries.pipeline.LOCKED_MODEL`).
- **v5 did not qualify** on held-out set 6: V5 vs V2 25 / 16 / 79, p = 0.211. It is wired into `prism.ask` at
  weight 0.
- Set 6 top-5 hit rate (`reports/heldout_set6/DECISION.md`):

  | Index | Top-5 hit rate |
  |---|---|
  | No summaries | 0.70 |
  | v2 cards | 0.76 |
  | v5 cards | 0.77 |

- So Phase A should test **v2 (the locked one) and v5**, not v5 alone.
- **Cards need an LLM to build.** None exist for our 15 repositories at the task commits. Only `rich` overlaps the
  set 6 repositories, at a different version. See §4 for the cost.

### 1.3 What a fair no-anchor PRISM arm needs (proposed arm `PRISM_GW_U`; nothing built yet)

`U` = R, plus three changes:

1. **`prism_search(query)`, a plain-English search tool.** `NLQIndex` over the definitions: BM25 over identifiers and
   docstrings, the v2 summary-card text, and optionally a dense vector (§2.2). It returns ranked definitions as
   `path:line name`, so the agent can pass the result straight to the other three tools.
2. **Target adoption.** The gateway takes its target from the agent's first `prism_find_references` or
   `prism_change_context` call, or from the definition holding the first applied edit. It then rebuilds its places as
   it does now at the start. The family comes from the agent's first edit:
   - a definition's name changed → rename;
   - a definition removed → delete;
   - a parameter changed → signature;
   - otherwise only the static guard applies.

   It is announced to the agent once ("PRISM is now tracking every use of X").
3. **No prompt regex.** U never parses the task prompt for names, so it cannot benefit from a leaked one.

Without change 2, Phase B could only show that PRISM's worklist does nothing, which we already know.

## 2. Baselines

### 2.1 What BASELINE_LSP has today (`r3/loop.py` `LSP_DOC`, `r3/baseline_tools.py`, `r3/lsp_tools.py`)

| Tool | Status |
|---|---|
| shared tools: `read_file`, `list_dir`, `grep` (regex), `edit_file` / `edit_lines`, `run_tests`, `done` | the same in every arm |
| `find_references` (jedi) | on |
| `semantic_search` | **BM25, not embeddings**, despite its description ("search by meaning"). Embeddings were ruled out for cost (`baseline_tools.py` docstring) |
| `ast_search` (ast-grep) | on |
| `run_shell` (read-only allow-list: `rg`, `find`, `git` with history blocked, …) | on |
| go to definition, hover, workspace symbol search, per-file diagnostics | **missing** |

### 2.2 Proposed tool lists

| Tool | `BASE_CLI` | `BASE_IDE` | PRISM `U` |
|---|---|---|---|
| Shared tools (read, list, grep, edit, `run_tests`, `done`) and the edit-time parse warning (C1) | yes | yes | yes |
| `run_shell` read-only (`rg`, `find`/glob, `ls`, `wc`; no git history) | yes | yes | no (as R today) |
| `lexical_search` (today's `semantic_search`, renamed honestly: BM25, best chunk per file) | yes | yes | inside `prism_search` |
| `ast_search` | yes | yes | no |
| LSP `find_references` (jedi) | yes | yes | PRISM's own |
| LSP `go_to_definition`, `hover` (signature and docstring), `workspace_symbol` (jedi `goto` / `help` / `search`) | **new** | **new** | covered by `prism_change_context` / `prism_read_code` |
| `get_errors(path)`: one file's diagnostics (pyflakes or ruff on that file only) | **new** | **new** | PRISM's repository-wide static guard |
| `semantic_search`: dense code embeddings over AST chunks, returning `path:lo-hi` | no | **new** | optional dense stage inside `prism_search` (an ablation) |
| Repository-wide static guard, gateway worklist, hidden/dynamic-use cues, delta status | no | no | yes |

**Parity rules:**

- The same model, prompt template (only the tool list differs), turn and token caps, edit semantics and `run_tests`
  policy in every arm.
- Tool outputs share one length cap.
- **BASE_IDE's dense index and U's dense stage, if both are run, use the same encoder and chunks.**

**The asymmetry to accept and report:** PRISM's static guard checks the whole repository after an edit; the baselines'
`get_errors` checks one file when asked. That difference is the point of the comparison, not a fairness bug: it is
what real IDE agents have. It is the reason secondary metric "open static errors left behind" exists.

### 2.3 `BASE_IDE` feasibility and cost (estimates; **not measured yet**, measured in Phase A step 0)

- **Encoder.** `jinaai/jina-embeddings-v2-base-code`: about 161M parameters, about 0.3 GB at fp16 and 0.6 GB at fp32.
  It is the `dense_jina_code` engine of the earlier retrieval tournament, which led on paraphrased questions (top-1
  0.74 vs stemmed BM25 0.49).
- **Where it runs: on CPU, beside Ollama.**
  - Both T4s are taken by the 24B model (about 14 GB at q4_K_M across two 16 GB cards).
  - Kaggle gives 4 vCPUs and 29 GB of RAM. The encoder needs about 1–1.5 GB.
- **Index cost.**
  - Chunks per start state run from about 500 to several thousand definitions (pydantic-ai and sqlglot are the
    largest). That is an estimated 2–10 min of CPU per repository commit.
  - **Mitigation:** precompute each task's start-state index once, offline, and ship it with the task data.
  - In a run, only edited files are re-embedded: seconds. A query is a matrix product: under 0.1 s.
- **Download blocked here.** `huggingface.co` is not on this environment's network allow-list, and `torch` is not
  installed (4 CPUs, 15 GB RAM). Options:
  1. Ask to allow the Hugging Face host.
  2. Use Ollama's registry, which is allowed: Ollama serves embedding models on CPU through the same server the
     harness already uses. A community build of jina-v2-base-code is published there, but **its provenance must be
     checked**.
  3. Build the indexes on Kaggle, which has internet.
- **Risk: CPU contention** with tests and PRISM's index during a run. It is bounded by precomputing; to be measured on
  the pilot shard.

### 2.4 `run_tests` policy for no-anchor tasks

**A failing test at the start hands over the anchor** (the traceback names it: 46 of 81 v2 tasks are `exact_symbol`
after the first `run_tests`). Therefore:

- **Every task in the no-anchor track starts with all visible tests passing.**
  - Bug-fix tasks drop their fail-to-pass tests from the visible set.
  - The agent may run the visible, passing tests as a breakage check, in every arm.
- The fail-to-pass and hidden tests run only at grading.
- The done gate checks only the visible tests and the static check, so it cannot reveal a hidden failing test.
- This is one policy for all arms, not a separate per-arm mode.

## 3. The no-anchor task set

**Sources:**

- `tasks_v4`: 30 tasks, 29 with hidden tests. The median task has 4.5 gold functions in 4 files, so these test
  completeness.
- The v2 bug-fix pool: 127 tasks.
- Optionally the R4 hidden-rename and multi-site commits.

**Blind prompts.**

1. **Author input:** the commit's behavioural effect, the passing visible tests, and for refactors the requested
   change. **Not** shown:
   - the diff, the commit message, file paths or symbol names;
   - the summary cards (so the prompt cannot copy card wording).
2. **Who writes them:**
   - a person; or
   - an external LLM (allowed hosts include `api.openai.com` and `api.groq.com`), with your key and your approval
     to send repository content.

   Either way, the author never sees PRISM output.
3. **Mechanical checks before freezing:**
   - `name_hints.classify` must give `no_hint` against the gold functions, the gold files' module stems, and the
     anchor;
   - no `.py` path, line number, backticked identifier or CamelCase / snake_case token from the repository's
     definitions;
   - the v1/v2 leakage check (fix lines, message lines) on the prompt.
4. **Refactor prompts keep the requested new name**, since the user would say it ("call it `TransformImpl`"), but
   describe the old one only by behaviour.
5. **Freeze** with a sha256 before any engine is scored on them, as the held-out retrieval sets were.

## 4. Phase A (offline): discovery and expansion, 0 GPU except building the cards

**Gold:** the anchor(s) of each task. For refactors, the renamed, removed or changed definition. For bug-fixes, the
gold functions of the fix. Recorded before scoring.

**Engines**, each given only the frozen prompt:

| Engine | What it is |
|---|---|
| `CLI-rg` | what an agent's first searches would find: the prompt's content words, `rg` hits ranked by count (a fixed rule, so it is not tuned) |
| `CLI-bm25` | today's BASELINE `semantic_search` (BM25, AST chunks) |
| `IDE-dense` | jina-v2-base-code over the same chunks |
| `IDE-hybrid` | BM25 + dense, reciprocal rank fusion (k = 60) |
| `PRISM-asis` | what R can do with no name: `grep` only (= `CLI-rg`), and T's BM25 packet. Reported as the as-is floor |
| `PRISM-nlq-v2` | `NLQIndex`: identifiers, docstrings and the v2 cards |
| `PRISM-nlq-v5` | the same with v5 cards (v5's effects line indexed) |
| `PRISM-nlq-v2+dense` | `NLQIndex` fused with `IDE-dense` (RRF): the proposed U search |

**Metrics per engine:**

- anchor **top-1** and **top-5**;
- **recall within a 4K-token budget**: the share of gold definitions whose code fits in the top chunks within 4,000
  tokens;
- MRR.

**Paired comparison per task:** better / worse / ties, two-sided exact sign test, and a bootstrap CI over tasks,
stratified by repository.

**Expansion from each engine's own top-1, never an oracle seed.** From the top-1 definition, apply one fixed
expansion to every engine:

- PRISM's `find_references` and its wiring edges, up to 2 hops;
- or, as the baselines' version, jedi references, up to 2 hops.

Score recall and precision of the **all-affected set**: every gold edit site, including indirect callers and
re-exports. Report the two expansions separately, crossed with every engine's seed. That separates **finding the
anchor** from **following the graph**: the final sweep's oracle-seed result (0.76) against its BM25-seed result (0.62)
showed these must not be mixed.

**Steps and cost:**

| Step | What | Cost |
|---|---|---|
| 0 | Measure dense feasibility: encoder RAM and chunks/s on 4 CPUs, index size for the largest repository | needs the encoder download (§2.3) |
| 1 | Author and freeze the no-anchor prompts (§3) | person or external LLM time |
| 2 | Build v2 and v5 cards at each task's start state, with cards cached by function-body hash across commits | **needs the 14B summarizer: one Kaggle GPU job**, or a smaller local model, which would then not be the locked v2. Size: about 20k–40k definitions over the 15 repositories, to be counted exactly |
| 3 | Score all engines and both expansions | CPU only |
| 4 | Decision rule, fixed before step 3: build arm U's `prism_search` with the components that beat `CLI-bm25` (sign test p < 0.05). If none beats `IDE-hybrid`, report that PRISM's discovery is not better than an IDE agent's and that U's case rests on completeness alone | — |

**"0 GPU" is honest only for steps 0, 1 and 3.** The summary cards require one summarizer job unless they are dropped
from the test.

## 5. Phase B (live multi-turn) rubric, specified now and run later

**Arms:** `PRISM_GW_U` vs `BASE_CLI` vs `BASE_IDE`. Same model (devstral 24B), harness version, caps and `run_tests`
policy (§2.4).

**Primary outcome: all-affected resolution.** A run is resolved when both hold:

1. the hidden tests, fail-to-pass included, pass;
2. **zero new repository-wide static errors**: an offline static guard on the final tree against the start tree, run
   the same for every arm.

Condition 2 makes "fixed it but left a broken caller elsewhere" a failure, which is goal 2's point. Hidden tests
alone missed the 2 cattrs runs.

**Tests:**

- **Primary:** U vs `BASE_IDE`, the strongest baseline. Task-level paired sign-flip test, α = 0.05.
- **Secondary:** U vs `BASE_CLI`, and `BASE_IDE` vs `BASE_CLI`, Holm-adjusted. Reported, not deciding.

**Power.** Computed with `power.py` before the pin, at realistic disagreement:

- The R4 confirmation study had 12 of 90 pairs discordant (13%). With 13% discordance and 157 tasks at one seed,
  +10 pp is not reachable, since discordance bounds the effect.
- The grid must be run at 10–25% discordance. If power at the plausible effect is under 0.5, Phase B is either not
  run or is pre-registered as exploratory.

**Secondary metrics**, per run, both arms alike, with clustered SEs:

1. **Affected-node recall:** the share of gold edit sites changed, by AST comparison with the gold diff.
2. Open repository-wide static errors left behind (count, and the share of resolved runs).
3. Failed edit calls.
4. Turns and tokens.
5. Self-inflicted `run_tests` failures and recoveries.
6. Wall-clock time.
7. **Discovery turn:** the first turn at which the run reads or edits a gold anchor. This joins Phase A to Phase B.

**Stratified, descriptively:** family, repository, and Phase A's per-task discovery outcome. Did the arm's own search
rank the anchor in its top 5?

## 6. Risks and open decisions

1. **Arm U is new code:** a search tool and gateway target adoption. It needs its own offline verification, as R, S
   and T had, before any GPU run. `M`–`T` are untouched.
2. **Summary cards cost a GPU job** to build (§4 step 2), and v2 is the qualified version. v5 is weight 0 in the
   shipped code.
3. **Dense encoder access:** Hugging Face is blocked here. Ollama's registry is reachable but its jina build is a
   community upload.
4. **Who writes the blind prompts:** a person, or an external API with your key and your approval to send repository
   text out. This is a privacy decision for you.
5. **Bug-fix tasks without the failing test are harder for every arm**, and some may be unsolvable from a description
   alone. Phase A's per-task discovery result gives an early warning. Tasks no engine finds in its top 20 should be
   reported, not dropped after the fact.
6. **157 tasks at one seed** (30 + 127) is the ceiling without new mining. Power (§5) decides whether that is enough.
