"""Readings Skeat cites for one line only (GP 15 to 764, listed in readings.py)."""

import pytest

from chaucer.middle_english import LexEntry, scan_line, validate_line
from chaucer.middle_english.phonology import normalize
from chaucer.middle_english.readings import LINE_READINGS
from chaucer.pronunciation import transcribe_line
from chaucer.rhyme import classify, ending
from chaucer.speech import VOWELS, parse_ipa, spoken_ipa
from chaucer.stress import IAMBIC, check_line


def _word(line, word):
    return next(w for w in scan_line(line).words if normalize(w.word) == word)


@pytest.mark.parametrize("reading", LINE_READINGS, ids=lambda r: f"{r.ref}:{r.word}")
def test_the_cited_line_scans_with_its_reading(reading):
    w = _word(reading.line, reading.word)
    assert (w.syllables, w.ipa) == (reading.syllables, reading.ipa)
    spoken = spoken_ipa(w.ipa, w.syllables)
    if reading.syllables == 0:
        assert "." not in spoken
        assert not any(seg.symbol in VOWELS for seg in parse_ipa(spoken))
    else:
        assert spoken.count(".") == reading.syllables - 1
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
        # Other lines with ne, mery and many keep their general counts
        ("I ne wol nat been out of your presence,", "ne", 1, True),
        ("And he bigan with right a mery chere", "mery", 2, True),
        ("And I shal clinken yow so mery a belle,", "mery", 2, False),
        ("At many a noble armee hadde he be.", "many", 2, True),
        # A.240 tavernes (accent on the first syllable) is line-only
        ("As ryot, hasard, stewes, and tavernes,", "tavernes", 3, True),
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
        ("GP.764", "ne", "absent", (), ("monosyllable", "open_monosyllable")),
        (
            "GP.764",
            "mery",
            "absent",
            ("open_syllable_lengthening", "r", "plain_consonant"),
            ("e_sounded", "short_vowel", "stress_initial"),
        ),
        (
            "GP.406",
            "many",
            "absent",
            ("plain_consonant", "open_syllable_lengthening"),
            ("e_sounded", "short_vowel", "stress_initial"),
        ),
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


def test_gp_764_metre_stress_rhyme_and_witness_substitutions():
    gp764 = "I ne saugh this yeer so mery a companye"
    verdict = validate_line(gp764)
    assert verdict.ok and verdict.syllables == 11 and verdict.kind == "feminine"
    stress = check_line(gp764)
    assert stress.ok and stress.allowance == IAMBIC and stress.feminine
    rhyme = classify(ending("lye"), ending("companye"))
    assert rhyme["kind"] == "feminine"
    # Direct witness substitutions (Ellesmere "saugh nat", Hengwrt "seigh noght") do not match
    # GP.764's line reading and fail pentameter at 13 syllables.
    for witness_line in (
        "I saugh nat this yeer so mery a companye",
        "I seigh noght this yeer so mery a companye",
    ):
        wv = validate_line(witness_line)
        assert not wv.ok and wv.syllables == 13


def test_gp_406_metre_stress_rhyme_and_isolation():
    gp406 = "With many a tempest hadde his berd been shake."
    v406 = validate_line(gp406)
    assert v406.ok and v406.syllables == 11 and v406.kind == "feminine"
    s406 = check_line(gp406)
    assert s406.ok and s406.allowance == IAMBIC and s406.feminine
    assert classify(ending("undertake"), ending("shake"))["kind"] == "feminine"
    # Other "many a" lines (e.g. GP.60 passing, GP.168 failing) keep dissyllabic many.
    gp60 = "At many a noble armee hadde he be."
    assert _word(gp60, "many").syllables == 2 and validate_line(gp60).ok
    gp168 = "Ful many a deyntee hors hadde he in stable:"
    assert _word(gp168, "many").syllables == 2 and not validate_line(gp168).ok


def test_gp_240_fails_without_its_cited_reading_and_passes_with_it(monkeypatch):
    line = "He knew the tavernes wel in every toun,"
    assert validate_line(line).ok
    assert _word(line, "tavernes").syllables == 2
    monkeypatch.setattr("chaucer.middle_english.scansion.readings_for", lambda _words: {})
    assert not validate_line(line).ok
