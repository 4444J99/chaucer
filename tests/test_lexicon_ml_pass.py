"""The Man of Law's Tale lexicon pass (#138): each entry is cited, and none breaks a passing line.

Every check runs over every verse line of every committed text (the 25 Canterbury texts,
Troilus Book I and the short poems), with the entry removed from the default lexicon and
with it in place.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from chaucer.corpus import parse_corpus
from chaucer.middle_english import lexicon as lex
from chaucer.middle_english.phonology import WORD_RE, analyze, normalize
from chaucer.middle_english.scansion import validate_line

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "corpus"

# word -> (core, final_e): the readings the pass entered. Skeat prints I for the consonant J.
ENTRIES = {
    "ianuarie": (3, True),
    "iesu": (2, False),
    "iape": (1, True),
    "iapes": (2, False),
    "iaped": (2, False),
    "iolitee": (3, False),
    "iulius": (3, False),
    "ialousye": (3, True),
    "iolif": (2, False),
    "iudas": (2, False),
    "iudith": (2, False),
    "iacob": (2, False),
    "iustice": (2, False),
    "ioseph": (2, False),
    "iew": (1, False),
}

# Spellings tried and left out because they break a line that passes without them.
LEFT_OUT = {"ioye": (1, False)}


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


def _touched(words) -> list:
    seen: dict[str, object] = {}
    for w in words:
        for ln in BY_WORD.get(w, []):
            seen[ln.ref] = ln
    return list(seen.values())


def test_every_entry_is_in_the_default_lexicon_with_its_reading():
    for word, (core, final_e) in ENTRIES.items():
        entry = lex.DEFAULT_LEXICON[word]
        assert (entry.core, entry.final_e) == (core, final_e), word


def test_every_entry_cites_its_authority_in_the_source():
    source = Path(lex.__file__).read_text("utf-8")
    for needle in (
        "Man of Law's Tale pass (#138)",
        "Skeat prints I for the consonant J",
        "Not entered, because it breaks a line that passes without it",
        "Skeat's printed forms, not a reading of the manuscripts, are what is entered.",
    ):
        assert needle in source, needle


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_ipa_has_as_many_syllables_as_the_count(word):
    entry = lex.DEFAULT_LEXICON[word]
    assert entry.ipa is not None
    assert len(entry.ipa.split(".")) == entry.core + (1 if entry.final_e else 0)
    syllables = len(entry.ipa.split("."))
    assert entry.ipa.count("ˈ") == (1 if syllables > 1 else 0)  # monosyllables unmarked, as "hope"
    analysis = analyze(word)
    assert analysis.from_lexicon and analysis.core == entry.core


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_entry_breaks_no_passing_line_in_any_text_and_mends_some(word, monkeypatch):
    lines = BY_WORD[word]
    with_entry = _passing(lines)
    monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entry, sorted(without - with_entry)
    assert with_entry - without


def test_all_entries_together_break_nothing(monkeypatch):
    lines = _touched(ENTRIES)
    with_entries = _passing(lines)
    for word in ENTRIES:
        monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entries
    fixed = with_entries - without
    assert len(fixed) == 109
    assert len({r for r in fixed if r.startswith("ML")}) == 7


def test_man_of_laws_report_counts_the_pass():
    summary = json.loads((CORPUS / "chaucer_ml_skeat.report.json").read_text("utf-8"))["summary"]
    assert (summary["passed"], summary["total"]) == (867, 1190)
    assert summary["passed"] > 850
