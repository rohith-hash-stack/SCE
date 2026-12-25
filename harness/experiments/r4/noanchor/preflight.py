"""The raw-template pre-flight (`r4/raw_preflight.py`) for the no-anchor arms: the same check, with BASE_IDE's and
PRISM_GW_U's system prompts and tool lists (`arms.install()`), so the harness is shown to render devstral's prompt as
Ollama does for these two menus before any smoke run.

    python -B -m harness.experiments.r4.noanchor.preflight --base-url URL --model M --out preflight.json \\
        --versions BASE_IDE PRISM_GW_U --guards [--v2]
"""
from __future__ import annotations

import sys

from harness.experiments.r4.noanchor import arms


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    v2 = "--v2" in argv                    # Phase B v2 (§16.12): the system prompts with the scratch-test line
    if v2:
        argv.remove("--v2")
    arms.install(v2=v2)
    from harness.experiments.r3 import loop
    from harness.experiments.r4 import raw_preflight as RP
    RP.native_tools, RP.system_prompt = loop.native_tools, loop.system_prompt     # the names it imported
    return RP.main(argv)


if __name__ == "__main__":
    sys.exit(main())
