"""The sixth General Prologue lexicon pass (Skeat I-for-J with full IPA): iuge and iame."""

from __future__ import annotations

from pathlib import Path

import pytest

from chaucer.corpus import parse_corpus
from chaucer.middle_english import lexicon as lex
from chaucer.middle_english.phonology import WORD_RE, analyze, normalize
from chaucer.middle_english.scansion import validate_line
from chaucer.rhyme import FEMININE, classify, ending

ROOT = Path(__file__).resolve().parents[1]

ENTRIES: dict[str, list[str]] = {
    "iuge": [
        "ABC.134",
        "GP.814",
        "KnT.1712",
        "KnT.1719",
        "KnT.1864",
        "MkT.3266",
        "PhyT.123",
        "PhyT.125",
        "PhyT.142",
        "PhyT.147",
        "PhyT.171",
        "PhyT.256",
        "PhyT.258",
        "SNT.389",
        "SNT.462",
        "SNT.463",
        "SumT.2031",
    ],
    "iame": [
        "ClT.1154",
        "FrT.1443",
        "GP.466",
        "RvT.4264",
        "ShipT.1545",
        "WBP.312",
    ],
}


def _all_verse_lines():
    out = []
    for path in sorted((ROOT / "corpus").glob("chaucer_*_skeat.txt")):
        out += [ln for ln in parse_corpus(path.read_bytes(), path.stem) if ln.form != "prose"]
    return out


ALL_LINES = _all_verse_lines()


def _lines_with(words: set[str]):
    return [ln for ln in ALL_LINES if words & {normalize(raw) for raw in WORD_RE.findall(ln.text)}]


def _passing(lines) -> set[str]:
    return {ln.ref for ln in lines if validate_line(ln.text, None, ln.feet).ok}


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_entry_reading_and_ipa(word):
    entry = lex.DEFAULT_LEXICON[word]
    assert entry.core == 1 and entry.final_e is True
    assert entry.ipa is not None
    assert len(entry.ipa.split(".")) == entry.core + 1
    assert entry.ipa.count("ˈ") == 1
    assert analyze(word).from_lexicon


@pytest.mark.parametrize(("word", "expected"), sorted(ENTRIES.items()))
def test_each_entry_mends_exactly_its_lines_and_breaks_none(monkeypatch, word, expected):
    lines = _lines_with({word})
    with_entry = _passing(lines)
    monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entry, sorted(without - with_entry)
    assert sorted(with_entry - without) == expected


def test_both_entries_together_break_none(monkeypatch):
    lines = _lines_with(set(ENTRIES))
    with_entries = _passing(lines)
    for word in ENTRIES:
        monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entries, sorted(without - with_entries)
    assert sorted(with_entries - without) == sorted(
        ref for refs in ENTRIES.values() for ref in refs
    )


def test_line_end_rhymes_agree():
    # KnT.1719-1720: Iuge / refuge resolves from no_ipa_rhyme to feminine ydʒə
    iuge_rhyme = classify(ending("Iuge"), ending("refuge"))
    assert iuge_rhyme["kind"] == FEMININE and iuge_rhyme["sound"] == "ydʒə"
    # FrT.1443, RvT.4264, ShipT.1545, WBP.312: Iame rhymes with name, game, dame
    for partner in ("name", "game", "dame"):
        r = classify(ending("Iame"), ending(partner))
        assert r["kind"] == FEMININE and r["sound"] == "amə"


def test_entries_cite_skeat_volumes():
    source = Path(lex.__file__).read_text("utf-8")
    assert "General Prologue sixth pass (Skeat I-for-J with full IPA)" in source
    assert "skeat-1894-vol6" in source and "27581-27591" in source
    assert "skeat-1900-vol5" in source and "note to A.466" in source
