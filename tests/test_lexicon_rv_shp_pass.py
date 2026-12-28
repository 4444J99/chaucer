"""The Reeve's and Shipman's Tales lexicon pass (#205): no entry breaks a passing line.

Every check runs over every verse line of every committed text, with the entry removed from the
default lexicon and with it in place. The entries rest on Skeat's printed verse lines; forms that
end a verse line or whose count varies were left out and are asserted absent.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from chaucer.corpus import parse_corpus
from chaucer.middle_english import lexicon as lex
from chaucer.middle_english.phonology import WORD_RE, analyze, normalize
from chaucer.middle_english.scansion import validate_line

CORPUS = Path(__file__).resolve().parents[1] / "corpus"

ENTRIES = {
    "iay": (1, False),
    "outrageously": (4, False),
    "salutaciouns": (4, False),
    "continuelly": (4, False),
    "disioint": (2, False),
    "lumbardes": (2, False),
    "surely": (2, False),
    "manciple": (3, False),
}

LEFT_OUT = (
    "iohn",
    "baar",
    "specially",
    "frankes",
    # "grief" was left out of this non-line-end pass (ends CYP.712); entered with IPA in GP pass 7.
    "famulier",
    "delivere",
    "cantebregge",
    "graciously",
    "naturelly",
    "malvesye",
    "tokenes",
    "sire",
    "there",
    "mery",
    "hevene",
    "neither",
)

BY_WORD: dict[str, list] = {}
for _path in sorted(CORPUS.glob("chaucer_*_skeat.txt")):
    for _ln in parse_corpus(_path.read_bytes(), _path.stem):
        if _ln.form == "prose":
            continue
        for _w in {normalize(raw) for raw in WORD_RE.findall(_ln.text)} - {""}:
            BY_WORD.setdefault(_w, []).append(_ln)


def _passing(lines) -> set[str]:
    return {ln.ref for ln in lines if validate_line(ln.text, None, ln.feet).ok}


def test_every_entry_is_in_the_default_lexicon_with_its_reading():
    for word, (core, final_e) in ENTRIES.items():
        entry = lex.DEFAULT_LEXICON[word]
        assert (entry.core, entry.final_e) == (core, final_e), word
        assert analyze(word).from_lexicon and analyze(word).core == core


def test_forms_not_entered_are_absent():
    for word in LEFT_OUT:
        assert word not in lex.DEFAULT_LEXICON, word


def test_the_pass_is_explained_in_the_source():
    source = Path(lex.__file__).read_text("utf-8")
    assert "Reeve's and Shipman's Tales lexicon pass (#205)" in source
    assert "Skeat's notes were not checked for these forms" in source


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_entry_breaks_no_passing_line_in_any_text_and_mends_some(word, monkeypatch):
    lines = BY_WORD[word]
    with_entry = _passing(lines)
    monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entry, sorted(without - with_entry)
    assert with_entry - without


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_entry_ipa_has_the_declared_number_of_syllables(word):
    core, final_e = ENTRIES[word]
    entry = lex.DEFAULT_LEXICON[word]
    assert entry.ipa is not None
    assert entry.ipa.count(".") + 1 == core + int(final_e)


def test_all_entries_together_break_nothing(monkeypatch):
    seen = {ln.ref: ln for w in ENTRIES for ln in BY_WORD[w]}
    with_entries = _passing(list(seen.values()))
    for word in ENTRIES:
        monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(list(seen.values()))
    assert without <= with_entries
    assert len(with_entries - without) >= 10


def test_reports_count_the_pass():
    for stem, total, passed in (("rv", 470, 360), ("shp", 434, 344)):
        path = CORPUS / f"chaucer_{stem}_skeat.report.json"
        summary = json.loads(path.read_text("utf-8"))["summary"]
        assert (summary["total"], summary["passed"]) == (total, passed), stem


@pytest.mark.parametrize("word", ["iay", "outrageously", "disioint"])
def test_line_end_entries_keep_the_rules_ending_so_their_rhymes_still_match(word, monkeypatch):
    entry = lex.DEFAULT_LEXICON[word]
    monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    by_rules = analyze(word).ipa
    assert entry.ipa.replace("ˈ", "")[-2:] == by_rules.replace("ˈ", "")[-2:]
