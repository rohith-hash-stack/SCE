# PRISM tool menu audit (Phase 1, read-only)

Sources:
- the main study's 90 PRISM_GW_C runs (`reports/r4/v3_main_shard*/`);
- the tool definitions as the harness builds them (`harness/experiments/r3/loop.py`: `native_tools`, `system_prompt`);
- the raw template that sends them (`harness/experiments/r3/mistral_raw.py`).

Token counts use the harness tokenizer.

## 1. The PRISM tools as the model sees them today

Every tool is sent **twice per turn**:
- as a text line in the system prompt;
- as a JSON schema in the `[AVAILABLE_TOOLS]` block, which the raw template places just before the newest user
  message.

No parameter has a description in the schema.

| Tool | Description (exact) | Parameters | Tokens per turn (text + schema) | Calls (runs) in 90 runs |
|---|---|---|---|---|
| `prism_change_context` | "Everything to read before changing a function: its callers and what each does with it, its dependencies, the style to follow, the callers' code, the wider impact." | `symbol: str` | 43 + 85 = 128 | 50 (50) |
| `prism_find_references` | "Find All References from PRISM's graph: every place that refers to this definition, at its line and column, labelled (call, import, type annotation, subclass, isinstance, decorator, value...), each with the function it is in; calls PRISM could not resolve by type are listed apart as possible. `symbol`: a qualified name or path:line of a use or of the definition." | `symbol: str` | 90 + 132 = 222 | 87 (80) |
| `prism_read_code` | "The exact code of a symbol, a location (path:line) or a file that prism_ask or prism_change_context named, with line numbers." | `symbol: str` | 39 + 81 = 120 | 39 (39) |
| `prism_read` | "Read any file's lines (numbered; its current text, edits included), with the definitions in them." | `path, start = 1, end` | 45 + 93 = 138 | **643 (41)** |
| `prism_search` | "Search the repository's files for a regular expression; each hit says what it is (import, definition, call, …), the function or class it is in, and whether its file is a test, docs, config or template. `kind` keeps one kind." | `pattern, path = ".", kind` | 86 + 136 = 222 | 13 (6) |
| `prism_digest` | "Line-cited summaries of up to 10 functions (parameters, calls, raises, returns)." | `symbols: [str]` | 30 + 80 = 110 | 1 (1) |
| `prism_blast_radius` | "Every function that can reach this one, by distance, with their code." | `symbol: str` | 25 + 67 = 92 | 2 (2) |
| `prism_ask` | "Ask where something is in the code: ranked functions." | `question: str` | 19 + 61 = 80 | 0 |
| `prism_new_function_context` | "Before writing a new function: the existing helpers to reuse, conventions, and the closest existing functions." | `file, name, signature, purpose, cls` | 52 + 114 = 166 | 0 |
| **All 9 PRISM tools** | | | **1,078** | |

Both arms also have the shared tools: `read_file` 112, `grep` 91, `edit_file` 215, `run_tests` 99, `done` 67,
`list_dir` 65. PRISM's arm used them too: `read_file` 235 calls, `grep` 70.

The study's actual count of `prism_read` calls is **643**. Counting `read_file` as well, there were 878 reads.
- **Delete accounts for 77% of `prism_read` calls** (496 of 643): bd-delete-05 alone uses 30–44 per run.
- Only 41 of 90 runs used `prism_read` at all.

## 2. What drives the reads: tool wording, the edit workflow, or compaction?

**The model does start with the structural tools.** Its first call was always one of them:

| First call | Runs |
|---|---|
| `prism_change_context` | 48 |
| `prism_read_code` | 39 |
| `prism_find_references` | 3 |

It moves to reads afterwards, for three reasons. The first two are not about tool wording.

1. **To edit, it needs exact current text around each place.** `prism_find_references` shows one line per place. To
   change or delete a call, the model needs the whole statement or block. bd-delete-05 (all seeds) shows this:
   - turn 2 is `find_references`, with 7 places;
   - turns 3–9 are one `prism_read` per place (`specifiers.py` 390-410, 645-660, 760-780, 1120-1140, 1195-1210, 1-30,
     31-80);
   - turns 11–16 **re-read the same ranges in the same order**.
2. **Compaction tells it to re-read.** A read more than 6 outputs old is replaced by "(older output of prism_read, …
   omitted. **Read it again if you need the text.**)".

   | Full re-reads of already-read lines | BASELINE | PRISM |
   |---|---|---|
   | Earlier read still visible | 87 | 140 |
   | Earlier read compacted away | 149 | **221** |
   | …of which in Delete | 132 | **201** |

   The loop affects both arms. It is worst in Delete, where many separate places must each be shown at once.
3. **Tool friction (real, but smaller):**
   - **Three tools read code:** `read_file`, `prism_read` (the same output plus a "definitions in these lines" footer)
     and `prism_read_code`. Two tools search: `grep` and `prism_search`. No description says which to prefer or when.
   - **Descriptions only say what a tool returns**, never when to use it or when not to. `change_context` says
     "Everything to read before changing a function", which the model takes literally: it calls it once, first, and
     never again.
   - **Four tools duplicate parts of `change_context`:**
     - `prism_digest`: change_context already prints the anchor's digest.
     - `prism_blast_radius`: change_context's §8 gives the transitive-caller counts.
     - `prism_new_function_context`: change_context's style section gives conventions and helpers.
     - `prism_ask`: every task names its target.
   - **`symbol` has no description or example.** The model writes `cattrs._compat.is_generic`, while the index uses
     `src.cattrs._compat.is_generic`. The resolver accepts both, but nothing says so.
   - **`prism_search`'s `kind` is a free string** with no listed values.

**Conclusion:** consolidating the menu helps, but it will not stop the reads by itself. The reads go away only if a
structural tool returns **exact, editable text for each place** and that text stays available. Hence the "place
snippet" design below, together with Phase 2's single live worklist.

## 3. Proposed PRISM menu: 3 tools

The shared tools (`read_file`, `grep`, `edit_file`, `run_tests`, `done`, `list_dir`) stay exactly as they are and
identical in both arms, so the comparison stays fair. `prism_read` goes; plain `read_file` covers raw ranges.

### `prism_change_context(symbol)`: understand a target before changing it

- **Use when:** before your first edit to a function, method or class, to learn its contract and who depends on it.
  Call it once per target.
- **Returns, most important first:**
  - the target's contract: signature, the exact return, raise and yield lines, and the parameters' defaults;
  - the target's code with line numbers;
  - what it depends on, i.e. the names it uses from its module (what a moved copy must import). *Folds in
    `prism_digest` and `prism_new_function_context`.*
  - each caller with what it does with the result and how it passes arguments (one line each);
  - the transitive impact as counts by distance. *Folds in `prism_blast_radius`.*
- **Do NOT use:**
  - to list the places to edit (use `prism_find_references`);
  - to re-read code you are editing (use `read_file`).

Removed from today's output: the codebase overview, group summary, style conventions, sibling code, callers' full
bodies and empty sections.

### `prism_find_references(symbol)`: every place to update

- **Use when:** you rename, move, delete or change the signature of something and need every place that must change.
- **Returns:**
  - AST-verified references grouped by file. Each place comes as an **editable snippet**: the whole enclosing
    statement with line numbers, plus how to target it uniquely with `edit_file` (`occurrence k of n` when its text
    repeats in the file).
  - Calls PRISM could only match by name, listed apart as "possible".
  - The **text mentions** layer (T1 stubs, T2 code inside templates, strings and docs, T3 qualified names, T4
    counts), clearly marked "not resolved by the code graph". *Folds in `prism_search`'s labelling of strings, docs
    and templates.*
- **Do NOT use:**
  - to search for arbitrary text (use `grep`);
  - to read a definition's body (use `prism_change_context` or `prism_read_code`).

### `prism_read_code(target)`: exact current code of one definition or place

- **Use when:** you need the exact current text of one definition (`pkg.module.func`) or of one reference place
  (`path:line`) to write an edit.
- **Returns:** that definition, or the statement or block enclosing the line, from the working tree (your edits
  included), with line numbers and a unique-target hint for `edit_file`.
- **Do NOT use:**
  - for a range you read in the last few turns, which is still above;
  - for raw file ranges (use `read_file`).

### Removed or folded

| Tool | Fate |
|---|---|
| `prism_digest` | Folded into change_context's contract and dependency lines |
| `prism_blast_radius` | Folded into change_context's impact counts |
| `prism_new_function_context` | Folded into change_context's dependency line; conventions dropped |
| `prism_ask` | Dropped (0 calls) |
| `prism_read` | Dropped; `read_file` (shared) for ranges, `prism_read_code` for definitions and places |
| `prism_search` | Folded into find_references' text-mentions layer; `grep` (shared) for free search |

### Schema and description conventions

- Every description reads: **"Use when … Returns … Do NOT use when …"**.
- Every parameter has a description and an example. For example, for `symbol`: "qualified name as written in the
  code, e.g. `pkg.module.Class.method`; a `src.` prefix is optional; or `path:line`".
- **Estimated cost:** about 450–550 tokens per turn for the 3 tools, against 1,078 today, so about 500–600 tokens per
  turn saved.

### A 4th tool, if you prefer to keep one

Keep `prism_search` as **"labelled search"**: when you are looking for text that is not a known symbol and need to
know which hits are code, strings, comments, docs or templates.

I recommend dropping it:
- it was used 13 times;
- `grep` covers free search in both arms;
- the text-mentions layer covers the labelling where it matters.

## 4. What stays out of the menu change (noted for Phase 2)

- **The compaction "Read it again" loop** (§2, reason 2) is harness behaviour shared by both arms. The menu cannot fix
  it alone. On PRISM's side, Phase 2's **single live worklist** will carry each pending place's current snippet, kept
  current after edits at the end of the prompt. The model then never needs to re-read a place that compaction removed.
- **The double listing of tools** (system text plus `[AVAILABLE_TOOLS]`) costs both arms about 40% of their tool
  tokens. It is a harness-neutral fix and out of this scope unless you want it changed for both arms.

## 5. How the change is verified offline (Phase 2)

On the 90 logged PRISM runs, with `docs/r4/output_audit/replay_outputs.py`, which reproduces prompts byte for byte:
1. Replay each run with the old and new PRISM outputs up to its first divergent call.
2. Measure:
   - prompt tokens per turn;
   - gateway tokens;
   - how many worklist copies are in the prompt;
   - whether each pending place's text is present;
   - whether `change_context` and `find_references` outputs keep every fact that the logged runs' edits used.
3. For the four Delete/Signature trailing runs and p3-hidden-07, check that the information the AI missed now sits at
   the top of the output:
   - the `orig_argv` contract line;
   - unique targets for the duplicate lines;
   - the template and string mentions.

Changes in *tool choice* need model runs, so that part stays for Kaggle after offline sign-off.
