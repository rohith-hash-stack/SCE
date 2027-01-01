import os, sys
K = os.path.dirname(os.path.abspath(__file__))
parts = [open(os.path.join(K, p)).read() for p in ("cell_header.py", "smoke_evidence.py", "cell_main.py")]
open(os.path.join(K, "harness_v2_smoke_cell.py"), "w").write("\n".join(parts))
print("built", sum(len(p) for p in parts), "chars")
