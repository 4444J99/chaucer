"""The fifth General Prologue lexicon pass (Skeat Notes): five entries, whole corpus."""

from __future__ import annotations

from pathlib import Path

import pytest

from chaucer.corpus import parse_corpus
from chaucer.middle_english import lexicon as lex
from chaucer.middle_english.phonology import WORD_RE, analyze, normalize
from chaucer.middle_english.scansion import validate_line

ROOT = Path(__file__).resolve().parents[1]

ENTRIES: dict[str, list[str]] = {
    "deliver": ["ClT.134", "GP.84"],
    "iustyce": ["GP.314"],
    "iulian": ["GP.340"],
    "coverchiefs": ["GP.453"],
    "iuris": ["GP.646"],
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
    assert entry.core is not None and entry.final_e is False
    assert entry.ipa is not None
    assert len(entry.ipa.split(".")) == entry.core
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


def test_all_five_entries_together_break_none(monkeypatch):
    lines = _lines_with(set(ENTRIES))
    with_entries = _passing(lines)
    for word in ENTRIES:
        monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entries, sorted(without - with_entries)
    assert sorted(with_entries - without) == sorted(
        ref for refs in ENTRIES.values() for ref in refs
    )


def test_none_of_the_five_ever_ends_a_verse_line():
    words = set(ENTRIES)
    for ln in _lines_with(words):
        last = normalize(WORD_RE.findall(ln.text)[-1])
        assert last not in words, f"{ln.ref} ends on {last}"


def test_entries_cite_skeat_vol5_notes():
    source = Path(lex.__file__).read_text("utf-8")
    assert "General Prologue fifth pass (Skeat Notes)" in source
    assert "skeat-1900-vol5" in source
    for marker in ("note to A.84", "note to A.340", "note to A.453", "note to A.646"):
        assert marker in source
