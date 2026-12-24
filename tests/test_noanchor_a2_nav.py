"""a2_nav helpers: the two RRF formulas of §14.1 and the function count."""
from harness.experiments.r4.noanchor import a2_nav as N


def test_a1_formula_ties_alphabetically_and_splits_files():
    b = [("b.py", 1, 9), ("z.py", 1, 9)]            # BM25's first file is b.py
    d = [("z.py", 20, 29), ("b.py", 1, 9)]          # Dense's first is z.py, a different chunk of it than BM25's
    fused = N._rrf_tuples_a1(b, d)
    assert fused[0] == ("b.py", 1, 9)                # b.py is in both lists at 1 and 2: it wins
    assert ("z.py", 1, 9) in fused and ("z.py", 20, 29) in fused   # one file, two entries
    assert N._rrf_tuples_a1([("b.py", 1, 2)], [("a.py", 1, 2)])[0] == ("a.py", 1, 2)   # a pure tie: alphabetical


def test_file_rrf_breaks_ties_by_dense():
    assert N._rrf_files(["b.py"], ["z.py"], tie=["z.py"])[0] == "z.py"
    assert N._rrf_files(["b.py"], ["z.py"])[0] == "b.py"


def test_function_count():
    src = "def f():\n    def g():\n        pass\nclass C:\n    def m(self):\n        pass\n"
    assert N._functions(src) == (3, 2)
