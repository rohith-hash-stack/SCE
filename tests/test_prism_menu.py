"""The PRISM_GW_M arm (docs/r4/TOOL_MENU_AUDIT.md, docs/r4/MENU_REPLAY.md): the 3-tool menu, editable snippets, the
text-mentions tiers, the gateway's live worklist and the text-places check. Other arms must be unchanged."""
import json
import subprocess

import pytest

from prism.gateway import Gateway
from prism.gateway import snippet as sn
from prism.gateway import text_mentions as tm


# ------------------------------------------------------------------------------------------------ snippets
SRC = ("def f(x):\n"
       "    y = g(\n"
       "        x,\n"
       "        1,\n"
       "    )\n"
       "    if g(x):\n"
       "        return 1\n"
       "    elif g(x):\n"
       "        return 2\n"
       "    elif g(x):\n"
       "        return 3\n")


def test_snippet_is_the_whole_statement_and_compound_headers_only():
    s = sn.snippet(SRC, 3)
    assert (s["lo"], s["hi"]) == (2, 5) and [n for n, _ in s["lines"]] == [2, 3, 4, 5] and s["cut"] == 0
    assert sn.statement_span(SRC, 6) == (6, 6)          # `if` header, not its body
    assert sn.statement_span(SRC, 1) == (1, 1)          # `def` header


def test_snippet_occurrence_hint_matches_edit_files_count():
    s1, s2 = sn.snippet(SRC, 8), sn.snippet(SRC, 10)
    assert "occurrence 1" in s1["hint"] and "occurrence 2" in s2["hint"] and "2 times" in s1["hint"]
    assert sn.snippet(SRC, 2)["hint"] == ""


def test_long_statement_shows_the_place_itself():
    src = "x = [\n" + "".join(f"    {i},\n" for i in range(20)) + "    target,\n]\n"
    s = sn.snippet(src, 22, max_lines=4)
    shown = [n for n, _ in s["lines"]]
    assert shown[0] == 1 and 22 in shown and s["cut"] > 0
    assert any(line.strip() == "…" for line in sn.render("a.py", s, show_path=False))


def test_snippet_falls_back_to_the_line_when_the_file_does_not_parse():
    assert sn.statement_span("def f(:\n  x\n", 2) == (2, 2)


# ------------------------------------------------------------------------------------------------ text mentions
@pytest.fixture
def textrepo(tmp_path):
    files = {
        "src/pkg/__init__.py": "from pkg.core import Rule\n",
        "src/pkg/core.py": '"""Module docs: from pkg.core import Rule"""\n\n\nclass Rule:\n    pass\n',
        "src/pkg/core.pyi": "class Rule: ...\n",
        "src/pkg/other.pyi": "def Rule() -> int: ...\n",
        "src/pkg/templates/spider.tmpl": "from pkg import Rule\n\nrules = (Rule(),)\n",
        "tests/test_cmd.py": 'CODE = """\nfrom pkg import Rule\nx = Rule()\n"""\n# see pkg.core.Rule\n',
        "docs/guide.rst": "Use :class:`~pkg.Rule` objects.\nA Rule is a rule.\n",
    }
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def test_text_mentions_tiers(textrepo):
    m = tm.mentions(str(textrepo), "src/pkg/core.py", "Rule", None, {("src/pkg/core.py", 4), ("src/pkg/__init__.py", 1)})
    t1 = {(x["file"], x["line"]) for x in m["tiers"]["T1"]}
    t2 = {(x["file"], x["line"]) for x in m["tiers"]["T2"]}
    t3 = {(x["file"], x["line"], x["kind"]) for x in m["tiers"]["T3"]}
    assert t1 == {("src/pkg/core.pyi", 1)}                                     # the module's own stub only
    assert m["bare"].get("stub of another module") == 1                        # other.pyi is another object
    assert {("src/pkg/templates/spider.tmpl", 1), ("src/pkg/templates/spider.tmpl", 3),
            ("tests/test_cmd.py", 2), ("tests/test_cmd.py", 3)} <= t2
    assert ("docs/guide.rst", 1, "docs") in t3 and ("tests/test_cmd.py", 5, "python comment") in t3
    assert ("src/pkg/core.py", 1, "python docstring") in t3                    # a docstring example is docs
    assert m["bare"].get("docs") == 1                                          # "A Rule is a rule."
    out = "\n".join(tm.render("Rule", m))
    assert "not resolved by the code graph" in out and "belong to other objects" not in out


def test_package_of_skips_layout_directories(textrepo):
    assert tm.package_of(str(textrepo), "src/pkg/core.py") == ("pkg", "pkg.core")


def test_text_places_rule_and_check(textrepo, tmp_path):
    from harness.experiments.r4 import text_places as tp
    task = {"family": "rename_hidden", "anchor": "src/pkg/core.py::Rule",
            "derived": {"kind": "rename_sites", "new": "RuleImpl"}, "prompt": ""}
    d = tp.derive(task, str(textrepo))
    req = {(p["file"], p["line"]) for p in d["required"]}
    assert ("src/pkg/templates/spider.tmpl", 3) in req and ("tests/test_cmd.py", 2) in req
    assert ("src/pkg/core.pyi", 1) in req
    assert "docs/guide.rst" in d["optional_files"] and not any(f.endswith(".rst") for f, _ in req)
    task["text_places"] = d
    assert not tp.check(task, str(textrepo))["ok"]
    for p in d["required"]:
        f = textrepo / p["file"]
        f.write_text(f.read_text().replace(p["text"], p["expected"]))
    assert tp.check(task, str(textrepo)) == {"ok": True, "remaining": []}


# ------------------------------------------------------------------------------------------------ live worklist
A = "class Server:\n    pass\n\n\ndef make():\n    return Server()\n"
B = "from pkg.a import Server\n\n\ndef run():\n    s = Server()\n    return s\n"
PROMPT = ("Rename the method `Server` in `pkg/a.py` (it is defined at line 1) to `ServerImpl`. Update every use. "
          "When your changes are complete, call done.")


def _refs(sym):
    if sym in ("pkg/a.py:1", "pkg.a.Server"):
        rows = {("pkg/a.py", 1, 6): ("definition", "pkg.a"), ("pkg/a.py", 6, 11): ("call", "pkg.a.make"),
                ("pkg/b.py", 1, 18): ("import", "<module>"), ("pkg/b.py", 5, 8): ("call", "pkg.b.run")}
        return {"target": "pkg.a.Server", "leaf": "Server", "rows": rows, "possible": {}}
    raise KeyError(sym)


@pytest.fixture
def repo(tmp_path):
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "a.py").write_text(A)
    (tmp_path / "pkg" / "b.py").write_text(B)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def _edit(gw, root, turn, path, old, new):
    args = {"path": path, "old": old, "new": new}
    gw.before(turn, "edit_file", args)
    p = root / path
    p.write_text(p.read_text().replace(old, new, 1))
    return gw.after(turn, "edit_file", args, f"edited {path} at line 1: replaced 1 lines with 1")


def test_live_worklist_replaces_the_per_edit_lists(repo):
    gw = Gateway(str(repo), PROMPT, _refs, exact_fix=True)
    gw.uncertainty, gw.live_worklist = True, True
    assert gw.status() == ""                                      # not engaged yet
    e1 = _edit(gw, repo, 1, "pkg/a.py", "class Server:", "class ServerImpl:")
    assert "3 place(s) left" in e1 and "pkg/b.py:5" not in e1 and "no unconfirmed references" in e1
    st = gw.status()
    assert st.startswith("PRISM live worklist") and "pkg/b.py" in st and "5\t    s = Server()" in st
    e2 = _edit(gw, repo, 2, "pkg/a.py", "return Server()", "return ServerImpl()")
    assert "2 place(s) left" in e2 and "no unconfirmed references" not in e2       # the disclaimer once
    _edit(gw, repo, 3, "pkg/b.py", "import Server", "import ServerImpl")
    _edit(gw, repo, 4, "pkg/b.py", "s = Server()", "s = ServerImpl()")
    assert gw.pending() == [] and gw.status() == ""


def test_default_gateway_still_lists_places_after_every_edit(repo):
    gw = Gateway(str(repo), PROMPT, _refs)
    e1 = _edit(gw, repo, 1, "pkg/a.py", "class Server:", "class ServerImpl:")
    assert "pkg/b.py:5" in e1 and gw.status() == ""


# ------------------------------------------------------------------------------------------------ the menu
def test_menu_has_three_prism_tools_with_use_when_and_described_parameters():
    from harness.experiments.r3 import loop as L
    tools = L.native_tools("PRISM_GW_M", True)
    prism = [t["function"] for t in tools if t["function"]["name"].startswith("prism_")]
    assert [f["name"] for f in prism] == ["prism_change_context", "prism_find_references", "prism_read_code"]
    for f in prism:
        assert "Use when:" in f["description"] and "Returns:" in f["description"] and "Do NOT use" in f["description"]
        assert all(p.get("description") for p in f["parameters"]["properties"].values())
    shared = [t for t in tools if not t["function"]["name"].startswith("prism_")]
    assert shared == [t for t in L.native_tools("BASELINE_LSP", True) if not t["function"]["name"] in
                      ("find_references", "semantic_search", "ast_search", "run_shell")]
    prompt = L.system_prompt("PRISM_GW_M", guards=True)
    assert "prism_digest" not in prompt and "prism_read " not in prompt and "prism_search" not in prompt


def test_other_arms_are_unchanged():
    from harness.experiments.r3 import loop as L
    assert L.native_tools("PRISM_GW_C", True) == L.native_tools("PRISM_GW", True)
    names = [t["function"]["name"] for t in L.native_tools("PRISM_GW_C", True)]
    assert "prism_digest" in names and "prism_read" in names and "prism_search" in names
    assert "Use when" not in json.dumps(L.native_tools("BASELINE_LSP", True))


def test_runner_switches_the_menu_on_for_its_arm_only():
    from harness.experiments.r3 import runner as R
    src = open(R.__file__).read()
    run_task = src[src.index("def run_task("):src.index("def main(")]
    assert 'layer.menu = version == "PRISM_GW_M"' in run_task
    assert 'if version == "PRISM_GW_M":' in run_task and "menu_gateway(gateway)" in run_task

    class G:
        exact_fix = live_worklist = False
    g = G()
    R.menu_gateway(g)
    assert g.exact_fix and g.live_worklist


def test_one_line_form_keeps_indentation_and_counts_that_exact_line():
    src = "def f():\n    if x:\n        if x:\n            pass\n    if x:\n        pass\n"
    out = sn.one_line(src, 5)
    assert "5\t    if x:" in out and "occurrence 3" in out and "3 times" in out   # edit_file counts substrings (line 3 too)
    assert sn.line_hint(src, 1) == ""


# ------------------------------------------------------------------------------------------------ second pin
# docs/r4/main_menu/AMENDMENT_1.md: f-strings on Python 3.12+, the worklist's text mentions, the outline, the pointers
FSTRING_TEST = '''class TestParse:
    def create_files(self, proj_path):
        (proj_path / "myspider.py").write_text(
            f"""
import scrapy
from pkg.spiders import CrawlSpider, Rule


class BaseSpider(scrapy.Spider):
    custom_settings = {{
        "DOWNLOAD_DELAY": 0,
    }}


class MyGoodCrawlSpider(CrawlSpider):
    name = 'goodcrawl{self.spider_name}'

    rules = (
        Rule(LinkExtractor(allow=r'/html'), callback='parse_item', follow=True),
        Rule(LinkExtractor(allow=r'/text'), follow=True),
    )


class MyBadCrawlSpider(CrawlSpider):
    name = 'badcrawl{self.spider_name}'

    rules = (
        Rule(LinkExtractor(allow=r'/html'), callback='parse_item', follow=True),
    )
""",
            encoding="utf-8",
        )
'''
FSTRING_EXPECTED = {("tests/test_command_parse.py", n) for n in (6, 19, 20, 28)}   # the import and the three uses


@pytest.fixture
def fstringrepo(tmp_path):
    """The shape of scrapy's tests/test_command_parse.py (p3-hidden-07): a spider module written from an f-string with
    `{{ }}` escapes and `{self...}` fields, which Python 3.12+ tokenizes in pieces."""
    files = {"pkg/__init__.py": "", "pkg/spiders/__init__.py": "from pkg.spiders.crawl import Rule\n",
             "pkg/spiders/crawl.py": "class Rule:\n    pass\n", "tests/test_command_parse.py": FSTRING_TEST}
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def _t2(m):
    return {(x["file"], x["line"]) for x in m["tiers"]["T2"]}


def test_fstring_is_one_string_token():
    toks = [t for t in tm._string_tokens(FSTRING_TEST) if t[3] == tm.tokenize.STRING and t[2].startswith("f")]
    assert len(toks) == 1 and toks[0][:2] == (4, 30) and "from pkg.spiders import CrawlSpider, Rule" in toks[0][2]


def test_text_mentions_find_code_in_an_fstring(fstringrepo):
    m = tm.mentions(str(fstringrepo), "pkg/spiders/crawl.py", "Rule", None, {("pkg/spiders/crawl.py", 1),
                                                                               ("pkg/spiders/__init__.py", 1)})
    assert FSTRING_EXPECTED <= _t2(m)


@pytest.mark.parametrize("version", ["3.12", "3.13"])
def test_text_mentions_find_code_in_an_fstring_on_newer_python(fstringrepo, version):
    """The same answer on the Python the harness runs on in the study (3.12 on Kaggle): FSTRING_START / MIDDLE / END."""
    import os
    import shutil
    import sys
    py = shutil.which(f"python{version}")
    if py is None:
        pytest.skip(f"no python{version} on this machine")
    src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
    code = ("import json, sys; sys.path.insert(0, sys.argv[1]); from prism.gateway import text_mentions as tm; "
            "m = tm.mentions(sys.argv[2], 'pkg/spiders/crawl.py', 'Rule', None, "
            "{('pkg/spiders/crawl.py', 1), ('pkg/spiders/__init__.py', 1)}); "
            "print(json.dumps(sorted([x['file'], x['line']] for x in m['tiers']['T2'])))")
    r = subprocess.run([py, "-I", "-B", "-c", code, src, str(fstringrepo)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    got = {tuple(x) for x in json.loads(r.stdout)}
    assert FSTRING_EXPECTED <= got
    here = tm.mentions(str(fstringrepo), "pkg/spiders/crawl.py", "Rule", None,
                       {("pkg/spiders/crawl.py", 1), ("pkg/spiders/__init__.py", 1)})
    assert got == _t2(here), f"python{version} differs from {sys.version_info[:2]}"


def test_live_worklist_lists_open_text_mentions_until_their_line_changes(repo):
    (repo / "tpl.tmpl").write_text("from pkg import Server\nx = Server()\n")
    gw = Gateway(str(repo), PROMPT, _refs, exact_fix=True)
    gw.uncertainty, gw.live_worklist = True, True
    gw.refs_asked = True
    gw.note_text_mentions([
        {"file": "tpl.tmpl", "line": 1, "kind": "template", "text": "from pkg import Server",
         "raw": "from pkg import Server", "tier": "T2"},
        {"file": "tpl.tmpl", "line": 2, "kind": "template", "text": "x = Server()", "raw": "x = Server()", "tier": "T2"},
        {"file": "docs.rst", "line": 9, "kind": "docs", "text": "Server", "raw": "Server", "tier": "T4"}])
    st = gw.status()
    assert Gateway.TEXT_MENTIONS_TITLE + " (2):" in st and "tpl.tmpl:1 [template]" in st and "docs.rst" not in st
    for turn, (path, old, new) in enumerate([("pkg/a.py", "class Server:", "class ServerImpl:"),
                                             ("pkg/a.py", "return Server()", "return ServerImpl()"),
                                             ("pkg/b.py", "import Server", "import ServerImpl")], 1):
        _edit(gw, repo, turn, path, old, new)
    last = _edit(gw, repo, 4, "pkg/b.py", "s = Server()", "s = ServerImpl()")
    assert gw.pending() == [] and "2 text mention(s) still to check" in last
    assert gw.status().count("tpl.tmpl:") == 2                    # no place left, the text mentions still shown
    (repo / "tpl.tmpl").write_text("from pkg import ServerImpl\nx = ServerImpl()\n")
    assert gw.status() == ""                                      # both lines changed: nothing left to show


def test_read_code_outlines_a_long_definition_as_file_line_pointers():
    from harness.experiments.r3 import tools as T

    class Stub:
        _numbered = staticmethod(T.ToolLayer._numbered)
        last_pointers = None
    methods = "".join(f"    def m{i}(self):\n" + "        x = 1\n" * 8 + "\n" for i in range(12))
    text = 'import os\n\n\nclass Big:\n    """A big class."""\n\n    size = 3\n\n' + methods
    lines = text.splitlines()
    stub = Stub()
    out = T.ToolLayer._outline(stub, "pkg/big.py", text, 4, len(lines), "`pkg.big.Big`, class")
    assert "too long to show whole" in out and "docstring: A big class." in out
    assert "pkg/big.py:9-17" in out and "x = 1" not in out              # pointers, not the code
    assert len(stub.last_pointers) == 13 and stub.last_pointers[0]["kind"] == "outline"
    assert {"file": "pkg/big.py", "lo": 9, "hi": 17, "kind": "outline"} in stub.last_pointers
    mod = T.ToolLayer._outline(stub, "pkg/big.py", text, 1, len(lines), "whole file")
    assert "imports" in mod and "Big" in mod and "pkg/big.py:4-" in mod
