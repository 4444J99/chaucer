"""The static site: one command builds it, offline, deterministic, every link checked."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

from chaucer import site
from chaucer.cli import main

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The site as the documented command writes it (the command also runs the link check)."""
    out = tmp_path_factory.mktemp("site") / "site"
    assert main(["build-site", "--root", str(ROOT), "-o", str(out)]) == 0
    return out


def _files(out: Path) -> dict[str, bytes]:
    return {
        p.relative_to(out).as_posix(): p.read_bytes()
        for p in sorted(out.rglob("*"))
        if p.is_file() and p.name != site.MARKER
    }


def test_link_check_passes_on_the_built_site(built: Path) -> None:
    result = site.check(built)
    assert result.problems == []
    assert result.pages > 100
    assert result.links > 3000
    assert main(["check-site", str(built)]) == 0


<<<<<<< HEAD
@pytest.mark.parametrize(
    ("name", "content"),
    [("app.js", 'fetch("https://example.invalid/data")'), ("app.css", '@import "https://x";')],
)
def test_link_check_rejects_network_loads_in_standalone_assets(tmp_path, name, content):
    (tmp_path / "index.html").write_text(
        f'<html lang="en"><head><title>x</title></head>'
        f'<body><a href="{name}">asset</a></body></html>',
        "utf-8",
    )
    (tmp_path / name).write_text(content, "utf-8")
    assert any("network" in problem for problem in site.check(tmp_path).problems)


@pytest.mark.parametrize("function", ["url", "URL"])
@pytest.mark.parametrize("scheme", ["data", "DATA"])
def test_link_check_allows_data_url_but_rejects_https_url_in_css(tmp_path, function, scheme):
    (tmp_path / "index.html").write_text(
        '<html lang="en"><head><title>x</title></head>'
        '<body><a href="app.css">css</a></body></html>',
        "utf-8",
    )
    css = tmp_path / "app.css"
    css.write_text(f"a{{background:{function}({scheme}:image/png;base64,AAAA)}}", "utf-8")
    assert site.check(tmp_path).problems == []
    css.write_text(f'a{{background:{function}("https://example.invalid/a.png")}}', "utf-8")
    assert any("network" in problem for problem in site.check(tmp_path).problems)


||||||| e89e69b
=======
@pytest.mark.parametrize(
    ("name", "content"),
    [
        ("app.js", 'fetch("https://example.invalid/data")'),
        ("app.css", '@import "https://x";'),
        ("app.css", "@IMPORT 'x.css';"),
        ("app.css", "a{background:URL(https://example.invalid/a.png)}"),
        ("app.css", "a{background:Url( '//example.invalid/a.png')}"),
    ],
)
def test_link_check_rejects_network_loads_in_standalone_assets(tmp_path, name, content):
    (tmp_path / "index.html").write_text(
        f'<html lang="en"><head><title>x</title></head>'
        f'<body><a href="{name}">asset</a></body></html>',
        "utf-8",
    )
    (tmp_path / name).write_text(content, "utf-8")
    assert any("network" in problem for problem in site.check(tmp_path).problems)


def test_link_check_allows_embedded_data_urls_in_standalone_styles(tmp_path):
    (tmp_path / "index.html").write_text(
        '<html lang="en"><head><title>x</title></head>'
        '<body><a href="app.css">asset</a></body></html>',
        "utf-8",
    )
    (tmp_path / "app.css").write_text(
        'a{background:url(data:image/png;base64,AAAA)} b{background:url("DATA:image/gif,x")}'
        " c{background:URL(DATA:image/png;base64,AAAA)}",
        "utf-8",
    )
    assert not any("network" in problem for problem in site.check(tmp_path).problems)
    (tmp_path / "app.css").write_text("a{background:url(https://example.invalid/x.png)}", "utf-8")
    assert any("network" in problem for problem in site.check(tmp_path).problems)


>>>>>>> origin/main
def test_same_input_gives_the_same_bytes(built: Path) -> None:
    assert _files(built) == site.build(ROOT)


def test_every_section_and_every_text_is_there(built: Path) -> None:
    for _key, _label, href in site.SECTIONS:
        assert (built / href).is_file(), href
    home = (built / "index.html").read_text("utf-8")
    for t in site.texts():
        assert (built / t.reader_href).is_file(), t.reader_href
        assert (built / t.glossary_href).is_file(), t.glossary_href
        assert (built / f"reports/{t.name}.html").is_file()
        assert f'href="{t.reader_href}"' in home
        assert f'href="{t.glossary_href}"' in home
    for name in ("metre/index.html", "forms/index.html", "rhyme/index.html", "orders/filters.html"):
        assert (built / name).is_file()


def test_both_reading_courses_are_in_the_site(built: Path) -> None:
    home = (built / "index.html").read_text("utf-8")
    assert 'href="course/index.html"' in home and 'href="course/knt/index.html"' in home
    for course_dir in ("corpus/course", "corpus/course/knt"):
        src = ROOT / course_dir
        dest = built / course_dir.removeprefix("corpus/")
        for f in src.iterdir():
            if f.is_file():
                assert (dest / f.name).is_file(), f
    knt = (built / "course/knt/lesson-01.html").read_text("utf-8")
    assert 'href="../../reader/knt.html#KnT.859"' in knt
    assert 'href="../index.html"' in knt


def test_committed_pages_are_copied_unchanged_apart_from_the_navigation(built: Path) -> None:
    nav = re.compile(
        r"<style>" + re.escape(site.NAV_CSS) + r"</style>|"
        r'<nav class="chaucer-site-nav".*?</nav>',
        re.S,
    )
    pairs = [
        ("corpus/reader/gp.html", "reader/gp.html"),
        ("corpus/glossary/knt.html", "glossary/knt.html"),
        ("corpus/rhyme/index.html", "rhyme/index.html"),
        ("corpus/metre/index.html", "metre/index.html"),
        ("corpus/tale_order_filters.html", "orders/filters.html"),
        ("corpus/chaucer_gp_skeat.report.html", "reports/gp.html"),
        (
            "corpus/reconstructions/full/2026-12-01/index.html",
            "reconstructions/full/2026-12-01/index.html",
        ),
    ]
    for src, dest in pairs:
        page = (built / dest).read_text("utf-8")
        assert page.count('<nav class="chaucer-site-nav"') == 1, dest
        assert nav.sub("", page) == (ROOT / src).read_text("utf-8"), dest
    for data in ("rhyme/rhyme_index.json", "glossary/glossary.json", "ipa/gp.tsv"):
        assert (built / data).read_bytes() == (ROOT / "corpus" / data).read_bytes()


def test_nothing_points_at_the_network(built: Path) -> None:
    attr = re.compile(r"""(?:href|src|action)\s*=\s*["']\s*(?:https?:|//)""", re.I)
    for p in built.rglob("*.html"):
        assert not attr.search(p.read_text("utf-8")), p


def test_troilus_reader_is_built_and_cites_its_own_edition(built: Path) -> None:
    index = (built / "other/reader/index.html").read_text("utf-8")
    assert "#44833" in index and "#43089" in index and "#22120" not in index
    assert 'id="TC1.1"' in (built / "other/reader/tc1.html").read_text("utf-8")
    # The printable Troilus glossary's link to the reader resolves in the site.
    assert 'href="../reader/tc1.html"' in (built / "other/glossary/tc1.html").read_text("utf-8")


def test_troilus_and_short_poem_stanzas_are_in_the_link_check(built: Path, tmp_path: Path) -> None:
    short = (built / "other/reader/short.html").read_text("utf-8")
    tc1 = (built / "other/reader/tc1.html").read_text("utf-8")
    assert 'id="stanza-TC1.1"' in tc1 and 'href="#stanza-TC1.1"' in tc1
    assert 'href="#stanza-Fort.1"' in short and 'id="stanza-Purse.22"' in short
    home = (built / "index.html").read_text("utf-8")
    assert "each stanza named by its form" in home
    # a broken stanza link on the Troilus / short-poem reader is a link-check problem
    copy = tmp_path / "site"
    shutil.copytree(built, copy)
    page = copy / "other/reader/short.html"
    page.write_text(short.replace('href="#stanza-Fort.1"', 'href="#stanza-Fort.2"', 1), "utf-8")
    problems = site.check(copy).problems
    assert len(problems) == 1
    assert problems[0].startswith("other/reader/short.html:") and "#stanza-Fort.2" in problems[0]


def test_new_pages_link_line_references_to_the_reader(built: Path) -> None:
    sources = (built / "sources/index.html").read_text("utf-8")
    assert 'href="../reader/knt.html#KnT.2294"' in sources  # "In Stace of Thebes"
    assert "71 entries over 24 tales" in sources
    assert 'id="pilgrims"' in sources
    variants = (built / "variants/index.html").read_text("utf-8")
    assert re.search(r'href="\.\./reader/gp\.html#GP\.\d+"', variants)
    status = (built / "status/index.html").read_text("utf-8")
    assert "<h1>Project status</h1>" in status and "<table>" in status
    ipa = (built / "ipa/index.html").read_text("utf-8")
    assert "Coverage per text" in ipa and 'href="other/ipa/index.html"' in (
        built / "index.html"
    ).read_text("utf-8")
    other_ipa = (built / "other/ipa/index.html").read_text("utf-8")
    assert (
        "Coverage per text" in other_ipa
        and "Troilus and Criseyde, Book I (<code>tc1</code>)" in (other_ipa)
    )
    home = (built / "index.html").read_text("utf-8")
    for href in ("other/vocabulary/tc1.html", "other/ipa/short.tsv", "other/vocabulary/index.html"):
        assert f'href="{href}"' in home
        assert (built / href).is_file()
    tc1 = (built / "other/reader/tc1.html").read_text("utf-8")
    assert 'href="../vocabulary/tc1.html"' in tc1 and 'href="../ipa/tc1.tsv"' in tc1


# --- the link checker on small sites ----------------------------------------------------------


def _site(tmp_path: Path, pages: dict[str, str]) -> Path:
    for name, text in pages.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, "utf-8")
    return tmp_path


def test_checker_accepts_a_good_site(tmp_path: Path) -> None:
    s = _site(
        tmp_path,
        {
            "index.html": (
                '<html lang="en"><title>Home</title><body>'
                '<a href="a/b.html#x">b</a><a href="#top" id="top">t</a>'
                '<img src="data:image/png;base64,AAAA" alt=""></body></html>'
            ),
            "a/b.html": (
                '<html lang="en"><title>B</title><body>'
                '<p id="x"><a href="../index.html">home</a><a href="c.json">c</a></p></body></html>'
            ),
            "a/c.json": "{}",
        },
    )
    result = site.check(s)
    assert result.problems == []
    assert (result.files, result.pages, result.links) == (3, 2, 5)


@pytest.mark.parametrize(
    ("index", "expected"),
    [
        ('<a href="missing.html">x</a>', "no such file missing.html"),
        ('<a href="#nowhere">x</a>', "no id 'nowhere' in index.html"),
        ('<a href="https://example.org/">x</a>', "points outside the site"),
        ('<script src="//cdn.example/x.js"></script>', "points outside the site"),
        ('<a href="mailto:a@example.org">x</a>', "points outside the site"),
        ('<a href="../up.html">x</a>', "leaves the site"),
        ('<a href="/abs.html">x</a>', "absolute path"),
        ("<script>fetch('data.json')</script>", "may load from the network"),
        ("<style>@import 'x.css';</style>", "may load from the network"),
        ('<p style="background:url(http://example.org/a.png)">x</p>', "may load"),
    ],
)
def test_checker_reports_each_kind_of_problem(tmp_path: Path, index: str, expected: str) -> None:
    result = site.check(_site(tmp_path, {"index.html": index}))
    assert not result.ok
    assert any(expected in p for p in result.problems), result.problems


def test_checker_reports_files_no_link_reaches(tmp_path: Path) -> None:
    s = _site(
        tmp_path,
        {
            "index.html": '<html lang="en"><title>Home</title><body><p>home</p></body></html>',
            "lost.html": (
                '<html lang="en"><title>Lost</title><body><a href="index.html">h</a></body></html>'
            ),
        },
    )
    assert site.check(s).problems == ["lost.html: not reachable by links from index.html"]


def test_checker_needs_an_index(tmp_path: Path) -> None:
    assert not site.check(tmp_path).ok
    assert main(["check-site", str(tmp_path)]) == 1


# --- accessibility -----------------------------------------------------------

_ACCESSIBLE_PAGE = (
    '<html lang="en"><title>Home</title><body>'
    '<h1><a href="b.html">home</a></h1>'
    '<p lang="enm">Whan that Aprille</p>'
    '<img src="data:image/png;base64,AAAA" alt="the General Prologue">'
    '<button type="button">play</button>'
    '<label for="name">Name</label><input id="name" type="text">'
    "<h2>Section</h2><h3>Subsection</h3>"
    "</body></html>"
)


def test_accessibility_clean_page_has_no_problems(tmp_path: Path) -> None:
    s = _site(
        tmp_path,
        {
            "index.html": _ACCESSIBLE_PAGE,
            "b.html": '<html lang="en"><title>B</title><body><p>B page</p></body></html>',
        },
    )
    assert site.check(s).problems == []


@pytest.mark.parametrize(
    ("bad", "expected"),
    [
        (
            "<html><title>Home</title><body><p>x</p></body></html>",
            "<html> has no lang attribute",
        ),
        (
            '<html lang="en"><body><p>x</p></body></html>',
            "missing <title>",
        ),
        (
            '<html lang="en"><title>Home</title><body>'
            '<div id="dup">1</div><div id="dup">2</div></body></html>',
            "duplicate id",
        ),
        (
            '<html lang="en"><title>Home</title><body><img src="a.png"></body></html>',
            " has no alt",
        ),
        (
            '<html lang="en"><title>Home</title><body><input type="text"></body></html>',
            "has no accessible name",
        ),
        (
            '<html lang="en"><title>Home</title><body>'
            "<h1>One</h1><h3>skips a level</h3></body></html>",
            "heading level skips from h1 to h3",
        ),
        (
            '<html lang="en"><title>Home</title><body><a href="b.html"></a></body></html>',
            "link has no text",
        ),
        (
            '<html lang="en"><title>Home</title><body><div onclick="go()">go</div></body></html>',
            "is not focusable",
        ),
    ],
)
def test_accessibility_checker_reports_each_rule(tmp_path: Path, bad: str, expected: str) -> None:
    s = _site(tmp_path, {"index.html": bad})
    result = site.check(s)
    assert not result.ok
    assert any(expected in p for p in result.problems), result.problems


# --- writing ------------------------------------------------------------------------------------


def test_write_replaces_only_a_directory_it_wrote(tmp_path: Path) -> None:
    out = tmp_path / "out"
    site.write({"index.html": b"one", "old.html": b"stale"}, out)
    site.write({"index.html": b"two"}, out)
    assert sorted(p.name for p in out.iterdir()) == [site.MARKER, "index.html"]
    assert (out / "index.html").read_bytes() == b"two"
    foreign = tmp_path / "foreign"
    foreign.mkdir()
    (foreign / "keep.txt").write_text("mine", "utf-8")
    with pytest.raises(site.SiteError, match="refusing"):
        site.write({"index.html": b"x"}, foreign)
    assert (foreign / "keep.txt").read_text("utf-8") == "mine"
    assert main(["build-site", "--root", str(ROOT), "-o", str(foreign)]) == 2


def test_inject_nav_needs_a_body() -> None:
    with pytest.raises(site.SiteError, match="no <body>"):
        site.inject_nav("<p>no body</p>", "x.html")
    page = site.inject_nav("<html><head></head><body class='a'><p>x</p></body></html>", "a/b.html")
    assert "<body class='a'><nav" in page
    assert 'href="../index.html"' in page and 'href="../a/b.html" aria-current="page"' not in page
    assert page.index("<style>") < page.index("</head>")


# --- the Markdown subset ------------------------------------------------------------------------


def test_markdown_subset() -> None:
    md = (
        "# Title\n\nSome `code` and **bold** and *it* & <tag>.\n\n"
        "| A | B | C |\n|---|--:|:-:|\n| `x` | 1 | y |\n\n"
        "- one\n  continued\n- two\n\n## Next\n"
    )
    out = site.markdown_to_html(md)
    assert "<h1>Title</h1>" in out and "<h2>Next</h2>" in out
    assert "<code>code</code>" in out and "<strong>bold</strong>" in out and "<em>it</em>" in out
    assert "&amp; &lt;tag&gt;" in out
    assert '<td><code>x</code></td><td class="num">1</td><td class="mid">y</td>' in out
    assert "<ul><li>one continued</li><li>two</li></ul>" in out
    linked = site.markdown_to_html(
        "[a](x.md) [b](y.md)", lambda t: "x.html" if t == "x.md" else None
    )
    assert linked == '<p><a href="x.html">a</a> b</p>'
