"""The General Prologue third lexicon pass (#253): each entry mends four or more lines.

Every check runs over every verse line of every committed text, with the entry removed from the
default lexicon and with it in place.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from chaucer.corpus import parse_corpus
from chaucer.middle_english import lexicon as lex
from chaucer.middle_english.phonology import WORD_RE, analyze, normalize
from chaucer.middle_english.scansion import validate_line

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "corpus"

# word -> (core, final_e): the readings the pass entered
ENTRIES = {
    "bretheren": (2, False),
    "fetheres": (2, False),
    "rekene": (1, True),
    "wode": (1, False),
}

# Lines that scan only with the entry.
MENDED = {
    "bretheren": ["FrT.1405", "GP.252c", "MerT.1475", "MerT.1653", "SqT.668", "TC1.471"],
    "fetheres": ["FormAge.45", "GP.107", "McT.296", "MkT.3365"],
    "rekene": ["GP.401", "MilT.3198", "ShipT.1268", "ShipT.1406"],
    "wode": ["GP.110", "KnT.1618", "KnT.2930", "MkT.3446", "SqT.413"],
}


def _verse_lines():
    lines = []
    for path in sorted(CORPUS.glob("chaucer_*_skeat.txt")):
        lines += [ln for ln in parse_corpus(path.read_bytes(), path.stem) if ln.form != "prose"]
    return lines


LINES = _verse_lines()
BY_WORD: dict[str, list] = {}
for _ln in LINES:
    for _w in {normalize(raw) for raw in WORD_RE.findall(_ln.text)} - {""}:
        BY_WORD.setdefault(_w, []).append(_ln)


def _passing(lines) -> set[str]:
    return {ln.ref for ln in lines if validate_line(ln.text, None, ln.feet).ok}


def test_every_entry_is_in_the_default_lexicon_with_its_reading():
    for word, (core, final_e) in ENTRIES.items():
        entry = lex.DEFAULT_LEXICON[word]
        assert (entry.core, entry.final_e) == (core, final_e), word


def test_the_pass_cites_its_evidence_in_the_source():
    source = Path(lex.__file__).read_text("utf-8")
    assert "General Prologue third pass (#253)" in source
    assert "the entries rest on the printed lines alone" in " ".join(
        part.strip("# ") for part in source.splitlines()
    )


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_ipa_has_as_many_syllables_as_the_count(word):
    entry = lex.DEFAULT_LEXICON[word]
    assert entry.ipa is not None
    syllables = len(entry.ipa.split("."))
    assert syllables == entry.core + (1 if entry.final_e else 0)
    assert entry.ipa.count("ˈ") == 1
    analysis = analyze(word)
    assert analysis.from_lexicon and analysis.core == entry.core


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_entry_breaks_no_line_in_any_text_and_mends_exactly_these(word, monkeypatch):
    lines = BY_WORD[word]
    with_entry = _passing(lines)
    monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entry, sorted(without - with_entry)
    mended = sorted(with_entry - without)
    assert mended == sorted(MENDED[word])
    assert len(mended) >= 4


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_no_entry_stands_at_the_end_of_a_verse_line(word):
    for ln in BY_WORD[word]:
        words = [normalize(raw) for raw in WORD_RE.findall(ln.text)]
        assert words[-1] != word, ln.ref
