# Pre-loop dry check (model-free), 2026-12-03

After the first Kaggle session (all six runs failed at the runner's `index` stage: no tokenizer), the six smoke-run
configurations were run here through the real runner at `6518539d`. They used `--harness-version 2`, the frozen flags,
the pinned CPython 3.12.13 / uv 0.13.10 and the sha256-checked tokenizer. The base URL was a closed port and no model
exists in this container. **Not smoke runs, not evidence of agent behaviour.**

Result (`summary.txt`, `*.json`): all six pass every pre-model stage (environment build, PRISM index, gateway setup).
Each stops at its first model call: `end: model_error: ... Connection refused`, 0 tokens, `harness_version: 2`
recorded.

The S5 summary shows the R7 gateway start places `mysql.py:762`, `mysql.py:767`, `doris.py:124`. That observation
led to the pre-run correction of A9 (plan, "Correction to A9").
