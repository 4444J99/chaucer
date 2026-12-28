"""The Monk's Tale lexicon pass (#166): no entry breaks a passing line.

Every check runs over every verse line of every committed text (the 25 Canterbury texts, Troilus
Book I and the short poems), with the entry removed from the default lexicon and with it in
place. The entries rest on Skeat's printed verse lines; the forms that end a verse
line or whose count varies were left out and are asserted absent.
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
    "lief": (1, False),
    "tragedies": (3, False),
    "iudicum": (3, False),
    "bodies": (2, False),
    "centauros": (2, False),
    "arpies": (2, False),
    "reaume": (1, True),
    "heriest": (2, False),
    "leouns": (1, False),
    "odenake": (3, False),
    "ioyned": (2, False),
    "guerdon": (2, False),
    "thorient": (2, False),
    "estaatly": (3, False),
    "iuppiter": (3, False),
}

LEFT_OUT = (
    "precious",
    "champioun",
    "glorious",
    "nabugodonosor",
    "ierusalem",
    "elaat",
    "dominacioun",
    "darius",
    "maried",
    "taried",
    "corageous",
    "subieccioun",
    "presumpcioun",
    "cruelly",
    "science",
    "fantasyes",
    # "meschief" was left out of this count-only pass (ends CYP.713); entered with IPA in GP pass 7.
    "iohn",
    "religious",
    # "iuge" was left out of this count-only pass (ends KnT.1719); entered with IPA in GP pass 6.
    "ioye",
    "iewes",
    "twyes",
)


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
        assert analyze(word).from_lexicon and analyze(word).core == core


def test_forms_that_break_a_line_were_not_entered_with_a_changed_count():
    # "ioye" and the names whose count varies are not in the default lexicon at all
    for word in LEFT_OUT:
        assert word not in lex.DEFAULT_LEXICON, word


def test_the_pass_is_explained_in_the_source():
    source = Path(lex.__file__).read_text("utf-8")
    assert "Monk's Prologue and Tale lexicon pass (#166)" in source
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
    assert len(fixed) == 29
    assert len({r for r in fixed if r.startswith(("MkP.", "MkT."))}) == 16


def test_monks_report_counts_the_pass():
    summary = json.loads((CORPUS / "chaucer_mk_skeat.report.json").read_text("utf-8"))["summary"]
    assert (summary["passed"], summary["total"]) == (713, 878)


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_entry_ipa_has_the_declared_number_of_syllables(word):
    core, final_e = ENTRIES[word]
    entry = lex.DEFAULT_LEXICON[word]
    assert entry.ipa is not None
    assert entry.ipa.count(".") + 1 == core + int(final_e)
