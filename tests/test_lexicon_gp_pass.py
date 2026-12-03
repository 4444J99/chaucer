"""The General Prologue second lexicon pass (#133): each entry is cited, and none breaks a line.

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

# word -> (core, final_e): the readings the pass entered
ENTRIES = {"parisshe": (2, False)}

# Lines that scan only with the entry.
MENDED = {"parisshe": ["GP.449", "GP.494", "WBP.532"]}

# Skeat's own text prints the clipped spelling in these lines (the second list scans as it
# stands; MilT.3341 fails for a reason elsewhere in the line).
CLIPPED_IN_SKEAT = {
    "parisshe": (
        "parish",
        ["MilT.3307", "MilT.3312", "MilT.3341", "MLE.1166"],
        ["MilT.3307", "MilT.3312", "MLE.1166"],
    )
}

# Readings tried and left out, with the lines of the committed texts each would break.
LEFT_OUT = {
    # Skeat's note to A.120 ("se-ynt seems to be dissyllabic"; also A.509, A.697) as a global
    # entry: it mends GP.120 but breaks GP.697, the very line the note cites, and three others.
    "seynt": ((2, False), ["GP.697", "MilT.3771", "TC1.910", "WBP.604"]),
    # Skeat, Notes, § 19 rule 1, allows "shold'"; a global clipped "sholde" mends 59 lines
    # and breaks 26 (GP.648 and GP.450 among the mended).
    "sholde": ((1, False), ["ClT.1146", "KnT.1215", "PhyT.16"]),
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


def test_every_entry_cites_its_authority_in_the_source():
    source = Path(lex.__file__).read_text("utf-8")
    for needle in (
        "General Prologue second pass (#133)",
        '"the parish-chirche" (A.3307)',
        '"a parish-clerk" (A.3312)',
        '"the wyves of\n    # the parish faste" (A.3341)',
        '"Sir parish prest" (B.1166)',
    ):
        assert needle in source, needle


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_ipa_has_as_many_syllables_as_the_count(word):
    entry = lex.DEFAULT_LEXICON[word]
    assert entry.ipa is not None
    syllables = len(entry.ipa.split("."))
    assert syllables == entry.core + (1 if entry.final_e else 0)
    assert entry.ipa.count("ˈ") == (1 if syllables > 1 else 0)
    analysis = analyze(word)
    assert analysis.from_lexicon and analysis.core == entry.core


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_entry_breaks_no_line_in_any_text_and_mends_exactly_these(word, monkeypatch):
    lines = BY_WORD[word]
    with_entry = _passing(lines)
    monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entry, sorted(without - with_entry)
    assert sorted(with_entry - without) == MENDED[word]


@pytest.mark.parametrize("word", sorted(CLIPPED_IN_SKEAT))
def test_skeat_prints_the_clipped_spelling_and_those_lines_scan(word):
    clipped, refs, scanning = CLIPPED_IN_SKEAT[word]
    lines = [ln for ln in LINES if ln.ref in refs]
    assert sorted(ln.ref for ln in lines) == sorted(refs)
    for ln in lines:
        assert clipped in {normalize(raw) for raw in WORD_RE.findall(ln.text)}, ln.ref
    assert _passing(lines) == set(scanning)
    assert analyze(clipped).core == ENTRIES[word][0]


@pytest.mark.parametrize("word", sorted(LEFT_OUT))
def test_left_out_readings_would_break_lines(word, monkeypatch):
    (core, final_e), broken = LEFT_OUT[word]
    assert word not in lex.DEFAULT_LEXICON
    lines = BY_WORD[word]
    before = _passing(lines)
    monkeypatch.setitem(lex.DEFAULT_LEXICON, word, lex.LexEntry(core=core, final_e=final_e))
    after = _passing(lines)
    assert set(broken) <= before - after


def test_the_committed_gp_report_counts_the_mended_lines():
    report = json.loads((CORPUS / "chaucer_gp_skeat.report.json").read_text("utf-8"))
    passed = {ln["ref"] for ln in report["lines"] if ln["ok"]}
    assert {"GP.449", "GP.494"} <= passed
    assert report["summary"]["passed"] > 678
    assert report["summary"]["total"] == 860
