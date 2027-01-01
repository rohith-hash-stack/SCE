"""Run R3's runs (the pilot, and R3a): every task in TASKS.json, both versions, each seed, each run in its own child
process.

    python -m harness.experiments.r3.pilot_run TASKS.json OUT_DIR --cache-py DIR --cache-js DIR \
        --base-url URL [--seeds 42 1001] [--turn-cap 30] [--deadline EPOCH] NAME=CLONE ...

- Order: task by task in the frozen order; within a task, each seed, then PRISM and BASELINE. So a task's runs
  complete together, and the interim look's first 40 tasks are fixed before the run (amendment R3-1).

- One process per run (amendment R3-7): `python -m harness.experiments.r3.runner`, the same code as R3a.
- A run whose `<run>.score.json` exists is finished and never repeated, so the driver resumes after a restart.
- After each run, `memtest.leftovers()` is recorded: processes left in a `/tmp/r3run_*` worktree. They are killed by
  their process group when the builders' commands end; any left are logged here, never ignored.
- `OUT_DIR/pilot_runs.jsonl` gets one line per run started (exit code, seconds, leftovers).
- `--deadline`: no run starts after this time (seconds since the epoch), so a session ends between runs; exit 3.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

VERSIONS = ("PRISM", "BASELINE")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    p.add_argument("tasks")
    p.add_argument("out")
    p.add_argument("repos", nargs="+", metavar="NAME=CLONE")
    p.add_argument("--cache-py", required=True)
    p.add_argument("--cache-js", required=True)
    p.add_argument("--base-url", required=True)
    p.add_argument("--seeds", type=int, nargs="+", default=[42])
    p.add_argument("--deadline", type=float, default=None)
    p.add_argument("--turn-cap", type=int, default=30)
    # R4-SANITY-4: the model configuration, passed to every run (defaults: R3a's model, no thinking, no plan)
    p.add_argument("--model", default=None)
    p.add_argument("--think", choices=("on", "off"), default=None)
    p.add_argument("--plan", action="store_true")
    p.add_argument("--answer-tokens", type=int, default=None)
    p.add_argument("--ledger", action="store_true")
    p.add_argument("--provider", choices=("ollama", "openai"), default=None)     # Phase 0a
    p.add_argument("--api-key-env", default=None)
    p.add_argument("--reasoning-effort", choices=("low", "medium", "high"), default=None)
    p.add_argument("--timeout", type=int, default=None)
    p.add_argument("--no-json-format", action="store_true")
    p.add_argument("--native-tools", action="store_true")
    p.add_argument("--phase1", action="store_true")                               # Phase 1 items 2 and 3
    p.add_argument("--raw-tools", action="store_true")                            # Phase 1, re-baseline fix (A)
    p.add_argument("--feedback", action="store_true")                             # Phase 2 C1-C3, every arm
    p.add_argument("--guards", action="store_true")                               # POC 2 guards, every arm
    p.add_argument("--edit-fix", action="store_true")                             # the breadth study, every arm
    p.add_argument("--gateway-families", action="store_true")                     # the breadth study, gateway arms
    p.add_argument("--record-final", action="store_true")                         # the breadth study, every arm
    p.add_argument("--versions", nargs="+", choices=("PRISM", "BASELINE", "INJECTED", "PRISM_ONLY", "BASELINE_LSP", "PRISM_LSP", "PRISM_GW",
                                                    "PRISM_GW_C", "PRISM_GW_E"), default=list(VERSIONS),
                   help="the arms to run, in this order within a task (the 3-arm re-baseline adds INJECTED)")
    a = p.parse_args(argv)
    extra = ((["--model", a.model] if a.model else []) + (["--think", a.think] if a.think else [])
             + (["--plan"] if a.plan else []) + (["--answer-tokens", str(a.answer_tokens)] if a.answer_tokens else [])
             + (["--ledger"] if a.ledger else [])
             + (["--provider", a.provider] if a.provider else []) + (["--api-key-env", a.api_key_env] if a.api_key_env else [])
             + (["--reasoning-effort", a.reasoning_effort] if a.reasoning_effort else [])
             + (["--timeout", str(a.timeout)] if a.timeout else []) + (["--no-json-format"] if a.no_json_format else [])
             + (["--native-tools"] if a.native_tools else []) + (["--phase1"] if a.phase1 else [])
             + (["--raw-tools"] if a.raw_tools else []) + (["--feedback"] if a.feedback else [])
             + (["--guards"] if a.guards else []) + (["--edit-fix"] if a.edit_fix else [])
             + (["--gateway-families"] if a.gateway_families else [])
             + (["--record-final"] if a.record_final else []))
    from harness.experiments.r3.memtest import leftovers
    clones = dict(r.split("=", 1) for r in a.repos)
    tasks = json.load(open(a.tasks))["tasks"]
    os.makedirs(os.path.join(a.out, "tasks"), exist_ok=True)
    log = os.path.join(a.out, "pilot_runs.jsonl")
    failed = 0
    for t in tasks:
        task_path = os.path.join(a.out, "tasks", t["id"] + ".json")
        json.dump(t, open(task_path, "w"))
        for seed, v in [(s, v) for s in a.seeds for v in a.versions]:
            run_id = f"{t['id']}__{v}__{seed}"
            if os.path.exists(os.path.join(a.out, run_id + ".score.json")):
                continue
            if a.deadline is not None and time.time() >= a.deadline:
                print(json.dumps({"stopped": "deadline", "next": run_id}), flush=True)
                return 3
            cache = a.cache_js if t["language"] == "js" else a.cache_py
            t0 = time.time()
            proc = subprocess.run([sys.executable, "-B", "-m", "harness.experiments.r3.runner", task_path, v,
                                   str(seed), "--clone", os.path.abspath(clones[t["repo"]]), "--out", a.out,
                                   "--cache", cache, "--base-url", a.base_url, "--turn-cap", str(a.turn_cap), *extra],
                                  capture_output=True, text=True)
            time.sleep(2)
            rec = {"run": run_id, "rc": proc.returncode, "seconds": round(time.time() - t0, 1),
                   "leftovers": leftovers(), "stdout": proc.stdout.strip()[-400:],
                   "stderr_tail": proc.stderr[-1500:] if proc.returncode else ""}
            failed += proc.returncode != 0
            with open(log, "a") as fh:
                fh.write(json.dumps(rec) + "\n")
            print(json.dumps({k: rec[k] for k in ("run", "rc", "seconds", "leftovers", "stdout")}), flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
