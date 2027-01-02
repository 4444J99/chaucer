"""The Second Nun's and Squire's lexicon pass (#206): no entry breaks a passing line.

Every check runs over every verse line of every committed text (the 25 Canterbury texts, Troilus
Book I and the short poems), with the entry removed from the default lexicon and with it in
place. The entries rest on Skeat's printed verse lines; the forms that end a verse line or whose
count varies were left out and are asserted absent.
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

ENTRIES = {
    "herien": (2, False),
    "lilies": (2, False),
    "question": (2, False),
    "moebles": (2, False),
    "iangle": (1, True),
    "iangling": (2, False),
    "iewels": (2, False),
    "furial": (2, False),
    "novelryes": (3, False),
    "veluettes": (3, False),
    "mercurius": (3, False),
    "burying": (2, False),
    "tiburce": (2, False),
    "almache": (2, False),
}

LEFT_OUT = (
    "cecilie",
    "salvacioun",
    "religioun",
    "audience",
    "diademe",
    "impressioun",
    "deliciously",
    "protecciouns",
    "reflexiouns",
    "cambinskan",
    "conioininge",
    # "iustyse" was left out of this count-only pass (ends SNT.497); entered with IPA in GP pass 9.
    "iolynesse",
    "taried",
    "glorious",
    "fruit",
    # "iuge" was left out of this count-only pass (ends KnT.1719); entered with IPA in GP pass 6.
    "iason",
    "iohn",
    "ioye",
    "cruel",
    "ladyes",
    "valerian",
    "almachius",
    "salomon",
    "canacee",
    "leos",
    "cecile",
    "cristendom",
    "iory",
    "iogelours",
    "alocen",
    "tyburces",
    "cambalo",
    "aristotle",
)


def _verse_lines():
    lines = []
    for path in sorted(CORPUS.glob("chaucer_*_skeat.txt")):
        lines += [ln for ln in parse_corpus(path.read_bytes(), path.stem) if ln.form != "prose"]
    return lines


FIXED_TOTAL, FIXED_SN, FIXED_SQ = 17, 7, 7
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
        assert analyze(word).from_lexicon and analyze(word).core == core


def test_forms_that_break_a_line_were_not_entered_with_a_changed_count():
    # "ioye" and the names whose count varies are not in the default lexicon at all
    for word in LEFT_OUT:
        assert word not in lex.DEFAULT_LEXICON, word


def test_the_pass_is_explained_in_the_source():
    source = Path(lex.__file__).read_text("utf-8")
    assert "Second Nun's and Squire's lexicon pass (#206)" in source
    assert "Skeat's notes were not checked for these forms" in source


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_entry_breaks_no_passing_line_in_any_text_and_mends_some(word, monkeypatch):
    lines = BY_WORD[word]
    with_entry = _passing(lines)
    monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entry, sorted(without - with_entry)
    assert with_entry - without


def test_all_entries_together_break_nothing(monkeypatch):
    seen: dict[str, object] = {}
    for w in ENTRIES:
        for ln in BY_WORD.get(w, []):
            seen[ln.ref] = ln
    lines = list(seen.values())
    with_entries = _passing(lines)
    for word in ENTRIES:
        monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entries
    fixed = with_entries - without
    assert len(fixed) == FIXED_TOTAL
    assert len({r for r in fixed if r.startswith(("SNP.", "SNT."))}) == FIXED_SN
    assert len({r for r in fixed if r.startswith(("SqP.", "SqT."))}) == FIXED_SQ


@pytest.mark.parametrize(
    ("stem", "passed", "total"),
    [("sn", 420, 553), ("sq", 512, 672)],
)
def test_reports_count_the_pass(stem, passed, total):
    path = CORPUS / f"chaucer_{stem}_skeat.report.json"
    summary = json.loads(path.read_text("utf-8"))["summary"]
    assert (summary["passed"], summary["total"]) == (passed, total)


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_entry_ipa_has_the_declared_number_of_syllables(word):
    core, final_e = ENTRIES[word]
    entry = lex.DEFAULT_LEXICON[word]
    assert entry.ipa is not None
    assert entry.ipa.count(".") + 1 == core + int(final_e)
