"""Readings Skeat cites for one line only (GP 15, 16, 22, 35, 102, 120, 260, 386, 463)."""

import pytest

from chaucer.middle_english import LexEntry, scan_line, validate_line
from chaucer.middle_english.phonology import normalize
from chaucer.middle_english.readings import LINE_READINGS
from chaucer.pronunciation import transcribe_line
from chaucer.speech import spoken_ipa


def _word(line, word):
    return next(w for w in scan_line(line).words if normalize(w.word) == word)


@pytest.mark.parametrize("reading", LINE_READINGS, ids=lambda r: f"{r.ref}:{r.word}")
def test_the_cited_line_scans_with_its_reading(reading):
    w = _word(reading.line, reading.word)
    assert (w.syllables, w.ipa) == (reading.syllables, reading.ipa)
    assert spoken_ipa(w.ipa, w.syllables).count(".") == reading.syllables - 1
    assert validate_line(reading.line).ok
    assert "Skeat" in reading.source and reading.ref.replace("GP.", "A.") in reading.source


@pytest.mark.parametrize(
    ("line", "word", "expected_syllables", "passes"),
    [
        # A.27, which Skeat reads in full
        ("That toward Caunterbury wolden ryde;", "caunterbury", 4, True),
        ("Ye goon to Caunterbury; God yow spede,", "caunterbury", 4, True),
        ("To Caunterbury-ward, I mene it so,", "caunterbury", 4, True),
        # A.801 has no cited shorter reading, so it stays failing
        ("Whan that we come agayn fro Caunterbury.", "caunterbury", 4, False),
        # A.509 and A.697 already pass under the general rules and keep monosyllabic seynt
        ("And ran to London, un-to sëynt Poules,", "seynt", 1, True),
        ("That sëynt Peter hadde, whan that he wente", "seynt", 1, True),
        # A.298 already passes under the general rules and keeps elided hadde
        ("Yet hadde he but litel gold in cofre;", "hadde", 1, True),
        # Other lines with tyme, povre, have and Ierusalem keep their general counts
        ("He was a povre persoun of a toun,", "povre", 2, True),
        ("At every tyme that he moste ryde,", "tyme", 2, True),
        ("Though in this world he have care and wo:", "have", 2, True),
        ("He deyde whan I cam fro Ierusalem,", "ierusalem", 5, False),
    ],
)
def test_other_lines_keep_the_general_reading(line, word, expected_syllables, passes):
    assert _word(line, word).syllables == expected_syllables
    assert validate_line(line).ok is passes


@pytest.mark.parametrize("key", ["specially", "Specially"])
def test_a_caller_lexicon_entry_wins_over_the_line_reading(key):
    line = LINE_READINGS[0].line
    scan = scan_line(line, {key: LexEntry(core=4, final_e=False)})
    assert next(w for w in scan.words if w.word == "specially").syllables == 4


@pytest.mark.parametrize("reading", LINE_READINGS, ids=lambda r: f"{r.ref}:{r.word}")
def test_transcription_attributes_only_an_applied_line_reading(reading):
    baseline = transcribe_line(reading.line)
    assert (
        "line_reading" in next(w for w in baseline.words if normalize(w.word) == reading.word).rules
    )
    own = {
        reading.word.capitalize(): LexEntry(ipa=reading.ipa, core=reading.syllables, final_e=False)
    }
    overridden = transcribe_line(reading.line, own)
    word = next(w for w in overridden.words if normalize(w.word) == reading.word)
    assert "lexicon" in word.rules
    assert "line_reading" not in word.rules


@pytest.mark.parametrize(
    ("ref", "word", "final_e", "kept", "dropped"),
    [
        ("GP.35", "have", "absent", (), ("e_sounded",)),
        ("GP.102", "tyme", "absent", (), ("e_sounded",)),
        ("GP.120", "seynt", "absent", (), ("monosyllable", "diphthong")),
        ("GP.260", "povre", "absent", (), ("e_sounded",)),
        ("GP.386", "hadde", "pronounced", ("e_sounded",), ()),
        ("GP.463", "hadde", "absent", (), ("e_sounded",)),
        ("GP.463", "ierusalem", "absent", (), ()),
    ],
)
def test_the_trace_and_final_e_status_agree_with_the_reading(ref, word, final_e, kept, dropped):
    reading = next(r for r in LINE_READINGS if r.ref == ref and r.word == word)
    transcribed = next(
        w for w in transcribe_line(reading.line).words if normalize(w.word) == reading.word
    )
    assert transcribed.final_e == _word(reading.line, reading.word).final_e == final_e
    assert {"line_reading", *kept} <= set(transcribed.rules)
    assert not set(dropped) & set(transcribed.rules)
