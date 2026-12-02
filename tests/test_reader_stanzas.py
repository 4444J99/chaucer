"""The reader for Troilus Book I and the short poems: each stanza's form, its rhyme scheme marked
from the rhyme index, each line's rhyme letter, and the same per-line reading and word panel as
the Tales."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import pytest

from chaucer import reader
from chaucer.cli import main
from chaucer.corpus import SCHEMES, parse_corpus, rhyme_units, runs

ROOT = Path(__file__).resolve().parents[1]
TC1 = ROOT / "corpus" / "chaucer_tc1_skeat.txt"
SHORT = ROOT / "corpus" / "chaucer_short_skeat.txt"
RHYME = ROOT / "corpus" / "other" / "rhyme" / "rhyme_index.json"
KIND_CLASS = {"feminine": "ok", "masculine": "ok", "e_dependent": "e", "no_ipa_rhyme": "no"}


@pytest.fixture(scope="module")
def pages() -> dict[str, str]:
    return reader.build_pages([TC1, SHORT])


@pytest.fixture(scope="module")
def committed_index() -> dict:
    return json.loads(RHYME.read_text("utf-8"))


@pytest.mark.parametrize(
    ("form", "scheme", "feet", "envoy", "name"),
    [
        ("rhyme_royal", "ababbcc", "5555555", False, "rhyme royal"),
        ("monk_stanza", "ababbcbc", "55555555", False, "eight-line ballade stanza"),
        ("lyric", "ababbcbc", "55555555", False, "eight-line ballade stanza"),
        ("lyric", "ababbccb", "55555555", False, "eight-line ballade stanza"),
        ("lyric", "ababbcc", "5555555", False, "rhyme royal"),
        ("lyric", "abbabababbabb", "5555555555555", False, "roundel"),
        ("lyric", "abab", "4444", False, "tetrameter quatrain"),
        ("lyric", "aabba", "55555", True, "envoy"),
        ("lyric", "aabba", "55555", False, "5-line stanza"),
        ("tail_rhyme", "aabaab", "443443", False, "tail-rhyme stanza"),
    ],
)
def test_stanza_names(form: str, scheme: str, feet: str, envoy: bool, name: str) -> None:
    assert reader.stanza_name(form, scheme, feet, envoy) == name


def test_every_part_has_a_title() -> None:
    for path in (TC1, SHORT):
        for part, _run in runs(parse_corpus(path.read_bytes(), path.stem)):
            assert part in reader.PART_TITLES, part


@pytest.mark.parametrize(("path", "name"), [(TC1, "tc1.html"), (SHORT, "short.html")])
def test_every_stanza_has_a_heading_and_every_line_its_letter(
    pages: dict[str, str], path: Path, name: str
) -> None:
    page = pages[name]
    lines = parse_corpus(path.read_bytes(), path.stem)
    units = rhyme_units(lines)
    assert page.count('<p class="stanza" id="stanza-') == len(units)
    for unit in units:
        scheme = unit[0].scheme or SCHEMES[unit[0].form]
        head = re.search(
            rf'<p class="stanza" id="stanza-{re.escape(unit[0].ref)}"[^>]*>.*?</p>', page
        ).group(0)
        assert f'aria-label="rhyme scheme {scheme}"' in head
        assert "".join(re.findall(r'<b class="rk-\w+" title="[^"]*">(\w)</b>', head)) == scheme
        # the heading comes directly before the stanza's first line
        assert page.index(head) < page.index(f'id="{unit[0].ref}"')
    letters = re.findall(r'<span class="rl rk-\w+" title="[^"]*">(\w)</span>', page)
    assert len(letters) == len(lines)
    expected = [letter for unit in units for letter in (unit[0].scheme or SCHEMES[unit[0].form])]
    assert letters == expected


@pytest.mark.parametrize(
    ("path", "name", "text"), [(TC1, "tc1.html", "tc1"), (SHORT, "short.html", "short")]
)
def test_rhyme_marks_agree_with_the_committed_rhyme_index(
    pages: dict[str, str], committed_index: dict, path: Path, name: str, text: str
) -> None:
    page = pages[name]
    lines = parse_corpus(path.read_bytes(), path.stem)
    pairs = [p for p in committed_index["pairs"] if p["text"] == text]
    assert pairs
    # each line's letter is marked by the worst kind among its committed pairs
    rank = {"ok": 0, "e": 1, "no": 2}
    worst: dict[str, str] = {}
    for p in pairs:
        cls = KIND_CLASS[p["kind"]]
        for side in ("a", "b"):
            ref = p[side]["ref"]
            if ref not in worst or rank[cls] > rank[worst[ref]]:
                worst[ref] = cls
    marks = reader.stanza_marks(text, lines, committed_index)
    for line in lines:
        assert f'class="rl rk-{worst[line.ref]}"' in marks["badges"][line.ref], line.ref
        assert marks["badges"][line.ref] in page
    # the part table's pair counts are the committed index's
    counts = Counter(KIND_CLASS[p["kind"]] for p in pairs)
    table = Counter()
    for part in marks["parts"]:
        table.update({k: v for k, v in part["pairs"].items() if k != "none"})
        assert part["pairs"]["none"] == 0
    assert table == counts
    # the page, built with its own rhyme index, marks the same as the committed one
    for head in marks["heads"].values():
        assert head in page


def test_the_forms_table_and_index(pages: dict[str, str]) -> None:
    short = pages["short.html"]
    assert '<h2 id="forms">Stanza forms</h2>' in short
    for part in ("ABC", "Fort", "MercB", "Ven", "Purse", "Prov"):
        assert f'<a href="#stanza-{part}.1">' in short
    assert "9 × eight-line ballade stanza (ababbcbc); envoy (ababbab)" in short
    assert "3 × roundel (abbabababbabb)" in short
    assert "3 × rhyme royal (ababbcc); envoy (aabba)" in short
    assert "2 × tetrameter quatrain (abab)" in short
    assert "156 × rhyme royal (ababbcc)" in pages["tc1.html"]
    index = pages["index.html"]
    assert "<th>Stanza forms</th>" in index
    assert "<td>156 rhyme royal</td>" in index
    assert "56 eight-line ballade stanza, 39 rhyme royal, 3 envoy, 3 roundel" in index


def test_the_envoys_are_named(pages: dict[str, str]) -> None:
    short = pages["short.html"]
    for ref in ("Fort.73", "Ven.73", "Purse.22"):
        head = rf'id="stanza-{re.escape(ref)}" lang="enm"><span class="sname">'
        envoy = r"\w+ stanza \d+: envoy<"
        assert re.search(head + envoy, short)
    assert ": envoy<" not in pages["tc1.html"]
    prov = 'id="stanza-Prov.5" lang="enm"><span class="sname">Prov stanza 2: tetrameter quatrain<'
    assert prov in short


def test_each_line_keeps_the_tales_reading(pages: dict[str, str]) -> None:
    """Pronunciation, scansion, play button and word panel per line, as on the Tales pages."""
    for name, path in (("tc1.html", TC1), ("short.html", SHORT)):
        page = pages[name]
        n = len(parse_corpus(path.read_bytes(), path.stem))
        assert page.count('<div class="line ') == n
        assert page.count('<span class="ipa">') == n
        assert page.count('<span class="pat">') == n
        assert page.count('<button class="play"') >= n
        assert 'id="gloss" role="region"' in page and "const WORDS = " in page
        assert 'href="../glossary/' in page and 'id="key"' in page
    data = json.loads(re.search(r"const WORDS = (.*?);\n", pages["tc1.html"]).group(1))
    assert data["rhyme"]["TC1.1"][1]  # the first line's rhyme partners are in the word panel
    assert data["gloss"]  # the same seed glossary as the Tales


def test_the_tales_pages_have_no_stanza_view() -> None:
    page = (ROOT / "corpus" / "reader" / "ml.html").read_text("utf-8")
    assert 'class="stanza"' not in page and 'class="rl ' not in page


def test_same_input_same_bytes(pages: dict[str, str]) -> None:
    assert reader.build_pages([TC1, SHORT]) == pages


def test_cli_read_aloud_writes_the_stanza_view(tmp_path: Path) -> None:
    out = tmp_path / "reader"
    assert main(["read-aloud", str(TC1), str(SHORT), "-o", str(out)]) == 0
    assert 'id="stanza-TC1.1"' in (out / "tc1.html").read_text("utf-8")
    assert 'id="stanza-Purse.22"' in (out / "short.html").read_text("utf-8")
