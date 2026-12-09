"""Cited glosses: the pinned printed glossary, the seed's source column, and the excerpt checks."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest

from chaucer import glossary, reader
from chaucer import glossary_source as gs
from chaucer.corpus import parse_corpus
from chaucer.printed import parse_excerpt

ROOT = Path(__file__).resolve().parents[1]
EXCERPT = ROOT / "corpus" / "printed" / "skeat-1894-vol6.txt"
DATA = ROOT / "src" / "chaucer" / "data"


@pytest.fixture(scope="module")
def source() -> gs.GlossarySource:
    return gs.load()


@pytest.fixture(scope="module")
def seed() -> dict[str, glossary.Gloss]:
    return glossary.load_seed()


@pytest.fixture(scope="module")
def cites(seed) -> list[tuple[str, gs.Citation]]:
    return gs.seed_citations(seed)


@pytest.fixture(scope="module")
def excerpt() -> tuple[dict[str, str], dict[int, str]]:
    return parse_excerpt(EXCERPT.read_text("utf-8"))


@pytest.fixture(scope="module")
def built(seed):
    texts = [
        (short, parse_corpus((ROOT / "corpus" / f"{stem}.txt").read_bytes(), stem))
        for stem, short in reader.STEMS.items()
    ]
    return glossary.build(texts, seed)


# --- the committed data -----------------------------------------------------------------------


def test_every_offline_check_passes_on_the_committed_data():
    assert gs.check_packaged(ROOT) == []


def test_the_volume_is_pinned_and_the_excerpt_carries_its_checksum(source, excerpt):
    vol = source.volume
    assert vol.url.startswith("https://archive.org/download/") and len(vol.sha256) == 64
    assert vol.excerpt == "corpus/printed/skeat-1894-vol6.txt"
    header, _ = excerpt
    assert header == {"volume": vol.id, "url": vol.url, "sha256": vol.sha256, "encoding": "utf-8"}
    assert "1894" in vol.citation and "not legible" in vol.citation  # the impression is not dated


def test_each_cited_headword_is_printed_on_its_line_of_the_excerpt(cites, excerpt):
    _, lines = excerpt
    assert cites
    for form, c in cites:
        assert c.line in lines, form
        assert re.search(rf"(?<![\w'-]){re.escape(c.headword)}(?![\w'])", lines[c.line]), form


def test_each_citation_is_in_its_section_and_on_the_pages_its_running_heads_give(
    source, cites, excerpt
):
    _, lines = excerpt
    for form, c in cites:
        section = source.section_of(c.line)
        assert section is not None and section.name == c.section, form
        assert gs.page_range(source.pages, c.line) == (c.first_page, c.last_page), form
    assert gs.check_pages(source.pages, lines) == []
    # a page range is given only where the scan lost a running head, never a guessed page
    ranged = [c for _, c in cites if c.first_page != c.last_page]
    assert all(c.last_page > c.first_page for c in ranged)
    assert len(ranged) < len(cites) // 5


def test_every_new_gloss_is_cited_and_coverage_reaches_85_percent(seed, built):
    rows = (DATA / "glossary_seed.tsv").read_text("utf-8").splitlines()
    first_cited = next(i for i, r in enumerate(rows) if r.count("\t") == 4)
    later = [r for r in rows[first_cited:] if r and not r.startswith("#")]
    assert all(r.count("\t") == 4 and r.split("\t")[4] for r in later)
    s = gs.summary(seed, gs.load_unsettled())
    assert s["cited"] == len(later) == 1055
    assert s["citations"] == len(gs.seed_citations(seed)) == 1215
    cov = built["coverage"]["all"]
    assert cov["glossed_tokens"] / cov["tokens"] >= 0.85
    assert built["cited"] == {
        "forms": 1055,
        "tokens": sum(e["count"] for e in built["entries"] if e["source"]),
    }


def test_second_batch_of_citations_raises_the_cited_count(seed, cites):
    # #168: 240 more seed glosses cite Skeat vol. 6 (695 before, 935 then, 385 unsourced);
    # #209 cites 59 more (994), 326 stay unsourced; #225 cites 61 more (1055), 265 stay unsourced
    cited = {form for form, _ in cites}
    assert len(cited) == 1055
    assert len([g for g in seed.values() if not g.source]) == 265
    for form, headword in (
        ("berd", "Berd"),
        ("wyn", "Wyn"),
        ("leoun", "Leoun"),
        ("sheep", "Sheep"),
    ):
        assert [c.headword for f, c in cites if f == form] == [headword]
    assert len([c for f, c in cites if f == "cas"]) == 2
    assert "Skeat 1894 vol. 6, Glossarial Index" in seed["berd"].source


def test_unsettled_lists_every_unsourced_seed_row_with_a_reason(seed, built):
    unsettled = gs.load_unsettled()
    unsourced = {form for form, g in seed.items() if not g.source}
    assert unsourced <= set(unsettled), sorted(unsourced - set(unsettled))
    # no sourced seed row may be unsettled; every listed row keeps a reason
    sourced = {form for form, g in seed.items() if g.source}
    assert not (set(unsettled) & sourced)
    assert all(reason for reason in unsettled.values())
    # every unsourced seed row stays glossed in the build: only the printed source is absent
    entries = {e["form"]: e for e in built["entries"]}
    for form in unsourced:
        entry = entries[form]
        assert entry["status"] == glossary.SEEDED
        assert entry["source"] is None
        assert entry["gloss"] == seed[form].gloss


def test_homographs_keep_lemma_and_part_of_speech_empty(built):
    lye = glossary.lookup(built, "lye")
    assert lye["lemma"] is None and lye["pos"] is None
    assert all(s in lye["gloss"] for s in ("recline", "falsehood"))
    assert lye["source"].count(" | ") == 2  # one citation for each of Skeat's three entries


def test_lere_lists_both_attested_senses(built):
    # Thop.2047 "his whyte lere" is the noun (Skeat: "Lere, s. flesh, skin, B 2047"); elsewhere
    # the Tales use the verb "learn"
    lere = glossary.lookup(built, "lere")
    assert lere["gloss"] == "learn; flesh, skin"
    assert lere["lemma"] is None and lere["pos"] is None
    assert "s.v. Lere (line 29023)" in lere["source"]


def test_entries_pages_and_command_line_carry_the_source(built):
    fader = glossary.lookup(built, "fader")
    assert fader["source"] == "Skeat 1894 vol. 6, Glossarial Index, p. 92, s.v. Fader (line 19816)"
    assert glossary.lookup(built, "whan")["source"].endswith("s.v. Whan (line 52369)")  # #209
    assert glossary.lookup(built, "droghte")["source"] is None
    assert "s.v. Fader (line 19816)" in glossary.format_entry(fader)
    page = (ROOT / "corpus" / "glossary" / "gp.html").read_text("utf-8")
    assert '<td class="s">Skeat 1894 vol. 6, Glossarial Index, p. 92, s.v. Fader' in page
    data = json.loads((ROOT / "corpus" / "glossary" / "glossary.json").read_text("utf-8"))
    assert data["cited"] == built["cited"]


# --- citations ----------------------------------------------------------------------------------


def test_citations_round_trip_and_ranges_must_rise():
    text = (
        "Skeat 1894 vol. 6, Glossarial Index, p. 92, s.v. Fader (line 19816) | "
        "Skeat 1894 vol. 6, Index of Proper Names, pp. 379-381, s.v. Ypres (line 67030)"
    )
    a, b = gs.parse_citations(text)
    assert (a.section, a.first_page, a.last_page, a.headword, a.line) == (
        "Glossarial Index",
        92,
        92,
        "Fader",
        19816,
    )
    assert (b.first_page, b.last_page) == (379, 381)
    assert " | ".join(map(str, (a, b))) == text
    assert gs.parse_citations("") == ()
    with pytest.raises(gs.GlossarySourceError, match="rise"):
        gs.parse_citations("Skeat 1894 vol. 6, Glossarial Index, pp. 9-9, s.v. X (line 1)")
    with pytest.raises(gs.GlossarySourceError, match="repeated"):
        gs.parse_citations(" | ".join([str(a), str(a)]))


@pytest.mark.parametrize(
    "cell",
    [
        "Skeat 1900 vol. 6, Glossarial Index, p. 92, s.v. Fader (line 19816)",
        "Skeat 1894 vol. 6, Glossary, p. 92, s.v. Fader (line 19816)",
        "Skeat 1894 vol. 6, Glossarial Index, s.v. Fader (line 19816)",
        "Skeat 1894 vol. 6, Glossarial Index, p. 92, s.v. Fader",
        "Skeat 1894 vol. 6, Glossarial Index, p. 92, s.v. Fader (line 19816); p. 93",
    ],
)
def test_a_malformed_source_cell_is_refused_by_the_seed_parser(cell):
    with pytest.raises(glossary.GlossaryError, match="not a citation"):
        glossary.parse_seed(f"fader\tfader\tn\tfather\t{cell}")


def _copy_tree(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "corpus" / "printed").mkdir(parents=True)
    shutil.copy(EXCERPT, root / "corpus" / "printed" / EXCERPT.name)
    return root


def _rewrite(root: Path, line: int, text: str) -> None:
    path = root / "corpus" / "printed" / EXCERPT.name
    rows = path.read_text("utf-8").split("\n")
    rows = [f"{line}\t{text}" if r.startswith(f"{line}\t") else r for r in rows]
    path.write_text("\n".join(rows), "utf-8")


def test_a_headword_missing_from_its_line_is_caught(tmp_path, source, cites):
    root = _copy_tree(tmp_path)
    _rewrite(root, 19816, "Fadir,  s.  father,  i.  52;    L.  1828;")
    problems = gs.check_excerpt(source, cites, root)
    assert problems == ["fader: headword 'Fader' is not printed on line 19816"]


def test_a_wrong_page_line_or_section_is_caught(source, cites, excerpt):
    _, lines = excerpt
    ((form, fader),) = [(f, c) for f, c in cites if f == "fader"]
    wrong_page = gs.Citation(fader.section, 93, 93, fader.headword, fader.line)
    assert gs.check_citations(source, [(form, wrong_page)], lines) == [
        "fader: Fader (line 19816) is on pages (92, 92), not cited"
    ]
    wrong_line = gs.Citation(fader.section, 92, 92, fader.headword, 19817)
    assert "not in the pinned text" in gs.check_citations(source, [(form, wrong_line)], lines)[0]
    wrong_section = gs.Citation("Index of Proper Names", 92, 92, "Fader", 19816)
    assert any(
        "not in the Index of Proper Names" in p
        for p in gs.check_citations(source, [(form, wrong_section)], lines)
    )


def test_an_excerpt_with_extra_or_missing_lines_or_a_bad_header_is_caught(tmp_path, source, cites):
    root = _copy_tree(tmp_path)
    path = root / "corpus" / "printed" / EXCERPT.name
    text = path.read_text("utf-8")
    path.write_text(text.replace("# sha256: ", "# sha256: 0") + "1\tstray\n", "utf-8")
    problems = gs.check_excerpt(source, cites, root)
    assert any("header sha256" in p for p in problems)
    assert any("excerpt lines differ" in p for p in problems)
    path.unlink()
    assert gs.check_excerpt(source, cites, root) == [
        f"{source.volume.id}: excerpt {source.volume.excerpt} is missing"
    ]


# --- pages --------------------------------------------------------------------------------------


def _scan(rows: list[str]) -> dict[int, str]:
    return {i: r for i, r in enumerate(rows, 1)}


def _pages(spec: list[tuple[str, str]]) -> tuple[dict[int, str], dict[str, int]]:
    """A scan of pages, each ``(running head, number as printed above it)`` followed by text
    lines; returns the lines and the line of each head, keyed by the head's label."""
    rows: list[str] = []
    heads: dict[str, int] = {}
    for label, (head, number) in enumerate(spec):
        if number:
            rows.append(number)
        rows.append(head)
        heads[str(label)] = len(rows)
        rows += [f"Word{label}{i}, s. a gloss, A {i}." for i in range(8)]
    return _scan(rows), heads


def test_known_pages_trust_rising_numbers_and_count_through_lost_numbers():
    lines, h = _pages(
        [
            ("GLOSSARIAL INDEX.", ""),  # 0: the index opens; page 1 carries no number
            ("2  GLOSSARIAL INDEX.", ""),  # 1
            ("GLOSSARIAL INDEX.", ""),  # 2: number lost (page 3)
            ("GLOSSARIAL INDEX.", "4"),  # 3
            ("GLOSSARIAL INDEX.", "75"),  # 4: misread (page 5), dropped, then counted
            ("GLOSSARIAL INDEX.", "6"),  # 5; the head of page 7 is lost after this one
            ("GLOSSARIAL INDEX.", "8"),  # 6
            ("INDEX OF AUTHORS", "9"),  # 7: the first head after the section
        ]
    )
    sections = [gs.Section("Glossarial Index", 1, h["7"] - 2)]
    pages = gs.known_pages(lines, sections)
    assert [(p.page, p.head) for p in pages] == [
        (1, h["0"]),
        (2, h["1"]),
        (3, h["2"]),
        (4, h["3"]),
        (5, h["4"]),
        (6, h["5"]),
        (8, h["6"]),
        (9, h["7"]),
    ]
    numbers = [p.number for p in pages]
    assert numbers == [None, h["1"], None, h["3"] - 1, None, h["5"] - 1, h["6"] - 1, h["7"] - 1]
    assert gs.check_pages(pages, lines) == []
    assert gs.page_range(pages, h["2"] + 1) == (3, 3)
    assert gs.page_range(pages, h["4"] + 1) == (5, 5)
    assert gs.page_range(pages, h["5"] + 3) == (6, 7)  # page 7's head is lost: a range
    assert gs.page_range(pages, h["7"] + 1) is None
    cite = gs.Citation("Glossarial Index", 3, 3, "Word20", h["2"] + 1)
    assert gs.needed_pages(pages, [cite]) == pages[1:4]  # the run and the heads that fix it


def test_check_pages_refuses_an_unprinted_number_and_an_unfixed_illegible_page():
    lines = _scan(["2  GLOSSARIAL INDEX.", "x", "GLOSSARIAL INDEX.", "x", "5  GLOSSARIAL INDEX."])
    bad = [gs.Page(2, 1, 1), gs.Page(3, 3, None), gs.Page(5, 5, 5)]
    assert gs.check_pages(bad, lines) == [
        "page 3: an illegible number not fixed by the heads around it"
    ]
    assert gs.check_pages([gs.Page(7, 1, 1)], lines) == [
        "page 7: the number is not printed on line 1"
    ]
    assert gs.check_pages([gs.Page(2, 2, 1)], lines) == ["page 2: line 2 is not a running head"]


# --- data validation ----------------------------------------------------------------------------


def _raw() -> dict:
    return json.loads((DATA / "glossary_sources.json").read_text("utf-8"))


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d.update(schema="x"), "schema"),
        (lambda d: d["volume"].update(sha256="ABC"), "sha256"),
        (lambda d: d["volume"].update(url="http://x"), "https"),
        (lambda d: d["volume"].update(excerpt="corpus/x.txt"), "excerpt"),
        (lambda d: d["sections"].reverse(), "ordered|in that order"),
        (lambda d: d["pages"].reverse(), "rise"),
        (lambda d: d["pages"][0].update(page=0), "positive"),
        (lambda d: d.pop("pages"), "keys"),
    ],
)
def test_malformed_source_data_is_refused(change, message):
    data = _raw()
    change(data)
    with pytest.raises(gs.GlossarySourceError, match=message):
        gs.validate(data)


@pytest.mark.parametrize(
    ("text", "message"),
    [("all\n", "form<TAB>reason"), ("all\tx\nall\ty\n", "twice"), ("all\t\n", "form<TAB>reason")],
)
def test_malformed_unsettled_rows_are_refused(text, message):
    with pytest.raises(gs.GlossarySourceError, match=message):
        gs.parse_unsettled(text)


def test_script_checks_the_glossary_volume(tmp_path, monkeypatch):
    """scripts/check_printed_sources.py against a synthetic pinned glossary: checksum, pages,
    citations and the excerpt it writes."""
    import hashlib
    import importlib.util

    from chaucer.printed import Volume

    spec = importlib.util.spec_from_file_location(
        "check_printed_sources", ROOT / "scripts" / "check_printed_sources.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    lines, h = _pages(
        [
            ("GLOSSARIAL INDEX.", ""),
            ("2  GLOSSARIAL INDEX.", ""),
            ("GLOSSARIAL INDEX.", ""),
            ("GLOSSARIAL INDEX.", "4"),
            ("INDEX OF AUTHORS", "5"),
        ]
    )
    raw = ("\n".join(lines[n] for n in sorted(lines)) + "\n").encode("utf-8")
    pinned = tmp_path / "pinned"
    pinned.mkdir()
    (pinned / "test-gloss.txt").write_bytes(raw)
    vol = Volume(
        "test-gloss",
        "A test.",
        "https://example.org/test-gloss.txt",
        "utf-8",
        hashlib.sha256(raw).hexdigest(),
        "corpus/printed/test-gloss.txt",
    )
    known = gs.known_pages(lines, [gs.Section("Glossarial Index", 1, h["4"] - 2)])
    cite = gs.Citation("Glossarial Index", 3, 3, "Word20", h["2"] + 1)
    source = gs.GlossarySource(
        vol, (gs.Section("Glossarial Index", 1, h["4"] - 2),), tuple(known[1:4])
    )
    seed = {"word": glossary.Gloss("word", "n", "a gloss", str(cite))}
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(gs, "load", lambda *_: source)
    monkeypatch.setattr(glossary, "load_seed", lambda *_: seed)
    (tmp_path / "corpus" / "printed").mkdir(parents=True)
    problems: list[str] = []
    assert module._check_glossary_volume(pinned, False, problems) == 1
    assert problems == [
        "test-gloss: corpus/printed/test-gloss.txt differs from the excerpt of the pinned file"
    ]
    problems = []
    module._check_glossary_volume(pinned, True, problems)
    assert problems == []
    _, written = parse_excerpt((tmp_path / vol.excerpt).read_text("utf-8"))
    assert written[h["2"] + 1] == "Word20, s. a gloss, A 0."
    assert set(written) == {h["1"], h["2"], h["2"] + 1, h["3"], h["3"] - 1}
    assert gs.check_excerpt(source, gs.seed_citations(seed), tmp_path) == []
    wrong = gs.Citation("Glossarial Index", 4, 4, "Word20", h["2"] + 1)
    wrong_seed = {"word": glossary.Gloss("word", "n", "a gloss", str(wrong))}
    monkeypatch.setattr(glossary, "load_seed", lambda *_: wrong_seed)
    problems = []
    module._check_glossary_volume(pinned, False, problems)
    assert f"word: Word20 (line {h['2'] + 1}) is on pages (3, 3), not cited" in problems
    (pinned / "test-gloss.txt").write_bytes(raw + b"x")
    problems = []
    assert module._check_glossary_volume(pinned, False, problems) == 0
    assert "does not match the pinned" in problems[0]


@pytest.mark.parametrize(
    ("form", "entries"),
    [
        # adjective "fair" and adverb "fairly, well"
        ("faire", [("Fair", 19859), ("Faire", 19870)]),
        # adverb "very" (Ful, adv. ... very, quite) and adjective "full"
        ("ful", [("Ful", 22477), ("Ful", 22489)]),
        # "host, innkeeper" and "army"
        ("hoste", [("Hoste", 26431), ("Ost", 34676)]),
    ],
)
def test_homographs_cite_an_entry_for_every_sense(seed, form, entries):
    cites = [(c.headword, c.line) for f, c in gs.seed_citations(seed) if f == form]
    assert cites == entries
