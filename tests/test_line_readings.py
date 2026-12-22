"""Readings Skeat cites for one line only: General Prologue lines 15, 16 and 22."""

import pytest

from chaucer.middle_english import LexEntry, scan_line, validate_line
from chaucer.middle_english.readings import LINE_READINGS
from chaucer.pronunciation import transcribe_line
from chaucer.speech import spoken_ipa


def _word(line, word):
    return next(w for w in scan_line(line).words if w.word.lower() == word)


@pytest.mark.parametrize("reading", LINE_READINGS, ids=lambda r: r.ref)
def test_the_cited_line_scans_with_its_reading(reading):
    w = _word(reading.line, reading.word)
    assert (w.syllables, w.ipa) == (3, reading.ipa)
    assert spoken_ipa(w.ipa, w.syllables).count(".") == 2
    assert validate_line(reading.line).ok
    assert "Skeat" in reading.source and reading.ref.replace("GP.", "A.") in reading.source


@pytest.mark.parametrize(
    ("line", "passes"),
    [
        # A.27, which Skeat reads in full
        ("That toward Caunterbury wolden ryde;", True),
        ("Ye goon to Caunterbury; God yow spede,", True),
        ("To Caunterbury-ward, I mene it so,", True),
        # A.801 has no cited shorter reading, so it stays failing
        ("Whan that we come agayn fro Caunterbury.", False),
    ],
)
def test_other_lines_keep_the_full_word(line, passes):
    assert _word(line, "caunterbury").syllables == 4
    assert validate_line(line).ok is passes


@pytest.mark.parametrize("key", ["specially", "Specially"])
def test_a_caller_lexicon_entry_wins_over_the_line_reading(key):
    line = LINE_READINGS[0].line
    scan = scan_line(line, {key: LexEntry(core=4, final_e=False)})
    assert next(w for w in scan.words if w.word == "specially").syllables == 4


@pytest.mark.parametrize("reading", LINE_READINGS, ids=lambda r: r.ref)
def test_transcription_attributes_only_an_applied_line_reading(reading):
    baseline = transcribe_line(reading.line)
    assert "line_reading" in next(w for w in baseline.words if w.word == reading.word).rules
    own = {reading.word.capitalize(): LexEntry(ipa=reading.ipa, core=3, final_e=False)}
    overridden = transcribe_line(reading.line, own)
    word = next(w for w in overridden.words if w.word == reading.word)
    assert "lexicon" in word.rules
    assert "line_reading" not in word.rules
