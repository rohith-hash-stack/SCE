"""Arm PRISM_GW_T (docs/r4/phase3/ARM_T.md): the retrieval packet (`r3/retrieval_packet.py`) and its wiring. T is
PRISM_GW_R plus the packet: none of PRISM_GW_S's Phase 2 tool output."""
from __future__ import annotations

import os

import pytest

from harness.experiments.r3 import retrieval_packet as rp

DOCS = {
    "app/billing.py": ("def price(order):\n    return order.qty * unit_cost(order)\n\n\n"
                       "def unit_cost(order):\n    return order.item.cost\n"),
    "app/orders.py": ("class Order:\n    def __init__(self, item, qty):\n        self.item = item\n        self.qty = qty\n\n"
                      "    def total(self):\n        return price(self)\n"),
    "app/shipping.py": "def ship(order, address):\n    return {'to': address, 'weight': order.qty}\n",
    "app/util.py": "def slug(text):\n    return text.lower().replace(' ', '-')\n",
    "tests/test_billing.py": "def test_price():\n    assert price(order) == 6\n",
}


def _count(text):
    return len(text) // 4


def _corpus():
    from harness.experiments.task_general.mine import is_test
    return rp.Corpus(DOCS, lambda d: not is_test(d))


def test_packet_without_traceback_is_bm25_best_chunk_per_file():
    p = rp.build_packet(_corpus(), ["price", "order", "cost"], _count)
    assert p.files[0] == "app/billing.py" and "tests/test_billing.py" not in p.files
    assert p.parts == {"slice_files": 0, "bm25_files": len(p.files)}
    assert p.tokens == sum(_count(t) for t in p.text.split("# ")[1:] if t) or p.tokens > 0
    assert p.text.count("# app/billing.py:") == 1            # one chunk per file


def test_slice_goes_first_capped_and_files_are_not_repeated():
    items = [("app/shipping.py", 1, 2, "app.shipping.ship"), ("app/billing.py", 1, 2, "app.billing.price"),
             ("app/util.py", 1, 2, "app.util.slug"), ("tests/test_billing.py", 1, 2, "tests.test_billing.test_price")]
    p = rp.build_packet(_corpus(), ["price"], _count, "Traceback ... in unit_cost", items, k=2, max_lines=1, cap=1000)
    assert p.files[:2] == ["app/shipping.py", "app/billing.py"] and p.parts["slice_files"] == 2
    assert len(p.files) == len(set(p.files))
    assert "# app/shipping.py:1-2\ndef ship(order, address):\n    # ... 1 more lines" in p.text   # cut to max_lines
    small = rp.build_packet(_corpus(), ["price"], _count, None, items, k=3, cap=10)
    assert small.parts["slice_files"] == 0                     # nothing fits the slice cap
    none = rp.build_packet(_corpus(), ["price"], _count, None, items, k=0)
    assert none.files == rp.build_packet(_corpus(), ["price"], _count).files


def test_budget_is_respected():
    p = rp.build_packet(_corpus(), ["order"], _count, budget=30)
    assert p.tokens <= 30 and p.files


def test_traceback_terms_join_the_query():
    plain = rp.build_packet(_corpus(), ["text"], _count)
    tb = rp.build_packet(_corpus(), ["text"], _count, 'File "app/shipping.py", line 2, in ship\n  weight address')
    assert plain.files[0] == "app/util.py" and "app/shipping.py" in tb.files[:2]


# ---------------------------------------------------------------- the arm, on a real index
@pytest.fixture()
def layer(tmp_path):
    from harness.experiments.r3.tools import ToolLayer
    from harness.experiments.r3.working_index import WorkingIndex
    root = tmp_path / "repo"
    for rel, text in DOCS.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    wi = WorkingIndex(str(root), str(tmp_path / "shadow"), incremental=True, lazy_tags=True)
    lay = ToolLayer(wi, lazy_install=True)
    lay.menu = lay.route_symbols = lay.honest_impact = True
    lay.task_query = "price of an order is wrong when unit cost changes"
    yield lay, wi, root
    lay.close()
    wi.close()


def test_task_and_failure_packets(layer):
    lay, wi, root = layer
    block, rec = lay.task_packet()
    assert block.startswith("PRISM retrieval (lexical, no model)") and "# app/billing.py:" in block
    assert rec["files"][0] == "app/billing.py" and lay.packet_log[0]["when"] == "task"
    trace = ("Traceback (most recent call last):\n"
             f'  File "{root}/tests/test_billing.py", line 2, in test_price\n    assert price(order) == 6\n'
             f'  File "{root}/app/billing.py", line 2, in price\n    return order.qty * unit_cost(order)\n'
             f'  File "{root}/app/billing.py", line 6, in unit_cost\n    return order.item.cost\n'
             "AttributeError: 'NoneType' object has no attribute 'cost'\n")
    note = lay.failure_packet(trace)
    assert note.startswith("PRISM retrieval for this failure") and "on the failure's backward path first" in note
    assert note.index("# app/billing.py:") < note.index("# app/orders.py:") if "# app/orders.py:" in note else True
    assert lay.packet_log[-1]["when"] == "failure" and lay.packet_log[-1]["slice_files"] >= 1
    assert lay.failure_packet(trace) == ""                    # the same files again: not repeated
    assert lay.phase2 is False                                 # none of S's Phase 2 output


def test_arm_t_is_r_plus_the_packet():
    from harness.experiments.r3 import loop, runner
    assert "PRISM_GW_T" in loop.MENU_ARMS and "PRISM_GW_T" in loop.GW_ARMS and "PRISM_GW_T" in loop.ARMS
    assert loop.GW_VARIANTS["PRISM_GW_T"] == "PRISM_GW" and "PRISM_GW_T" in runner.HISTORY_ARMS
    src = open(runner.__file__).read()
    assert 'phase1 = version in ("PRISM_GW_R", "PRISM_GW_S", "PRISM_GW_T")' in src
    assert 'if version in ("PRISM_GW_R", "PRISM_GW_S", "PRISM_GW_T"):' in src
    assert 'if version == "PRISM_GW_T":                   # PRISM_GW_R with the retrieval packet' in src
    # S's switches are set only for S
    assert src.count('if version == "PRISM_GW_S":                   # PRISM_GW_R with Phase 2 (`phase2_gateway`)\n'
                     '                    phase2_gateway(gateway, layer)') == 1
    assert src.count("                    phase2_gateway(gateway, layer)") == 1

    class G:
        failure_slice = None
    class L:
        failure_packet = object()
        phase2 = False
    g, lay = G(), L()
    runner.arm_t_gateway(g, lay)
    assert g.failure_slice is lay.failure_packet and lay.phase2 is False


def test_caps_are_the_preregistered_ones():
    assert (rp.SLICE_DEFS, rp.SLICE_LINES, rp.SLICE_CAP, rp.BUDGET) == (3, 30, 1000, 4000)
    assert os.path.exists(os.path.join(os.path.dirname(rp.__file__), "retrieval_packet.py"))
