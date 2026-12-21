"""Skeat's own examples of slurred light syllables (Works, vol. VI, pp. lxiii-lxiv)."""

from dataclasses import replace
from pathlib import Path

import pytest

from chaucer.corpus import parse_corpus
from chaucer.failures import SYNCOPE, candidate_repairs
from chaucer.middle_english.lexicon import DEFAULT_LEXICON
from chaucer.middle_english.phonology import WORD_RE, normalize
from chaucer.middle_english.scansion import scan_line, validate_line
from chaucer.pronunciation import rhyme_conflicts
from chaucer.speech import PHONES, plan_line, spoken_ipa, spoken_pieces


@pytest.mark.parametrize(
    "line",
    [
        "Of Algezir, and riden in Belmarye.",  # A.57
        "And over-al, ther as profit sholde aryse,",  # A.249
        "Ful thredbar was his overest courtepy;",  # A.290
        "For he had geten him yet no benefyce,",  # A.291
        "Than robes riche, or fithele, or gay sautrye.",  # A.296
        "The hote somer had maad his hewe al broun;",  # A.394
        "By water he sente hem hoom to every lond.",  # A.400
    ],
)
def test_skeat_examples_scan(line):
    assert validate_line(line).ok


def test_a_pause_prevents_slurring():
    assert validate_line("And over al ther he cam in his contree,").syllables == 10
    assert validate_line("And over, al ther he cam in his contree,").syllables == 11


def test_spaced_words_closing_a_line_are_not_slurred():
    assert validate_line("That wommen mighte wade it over al.").ok  # SumT.2084
    assert validate_line("Freely to goon, wher that him liste over-al,").ok  # KnT.1207


def test_no_slur_before_other_words():
    assert (
        validate_line("As blody dropes over see ther ronne,").syllables
        == validate_line("As blody dropes over lee ther ronne,").syllables
    )
    assert validate_line("To fecchen water at a welle is went,").ok


def test_a_slurred_word_is_not_offered_a_second_syncope():
    def syncopes(line):
        return [r for r in candidate_repairs(scan_line(line)) if r.kind == SYNCOPE]

    assert not [r for r in syncopes("And over al this he was a worthy man.") if r.word == "over"]
    assert [r for r in syncopes("And over a brook, and so forth on his weye.") if r.word == "over"]


def test_so_blends_into_estatly_and_preserves_other_occurrences():
    corpus = Path(__file__).resolve().parents[1] / "corpus"
    unblended = {"so": replace(DEFAULT_LEXICON["so"], slurred_before=())}
    changes = {}
    for path in corpus.glob("chaucer_*_skeat.txt"):
        for line in parse_corpus(path.read_bytes(), path.stem):
            if line.form == "prose":
                continue
            if "so" not in {normalize(word) for word in WORD_RE.findall(line.text)}:
                continue
            before = validate_line(line.text, unblended, line.feet)
            after = validate_line(line.text, None, line.feet)
            if before != after:
                changes[line.ref] = (before.syllables, before.ok, after.syllables, after.ok)
    assert changes == {"GP.281": (12, False, 11, True)}


def test_the_so_slur_is_realised_in_the_spoken_ipa_and_playback():
    text = "So estatly was he of his governaunce,"
    word = scan_line(text).words[0]
    assert word.syllables == 0
    assert spoken_pieces(word.ipa, word.syllables) == [("s", False), ("oː", True)]
    assert spoken_ipa(word.ipa, word.syllables) == "s"
    # the plan keeps the consonant and drops only the vowel segment of so
    unblended = {"so": replace(DEFAULT_LEXICON["so"], slurred_before=())}
    full = plan_line(text, unblended)
    assert plan_line(text) == full[:3] + full[6:]
    assert [PHONES[code].symbol for code in full[:6:3]] == ["s", "o"]
    # counted as one syllable (before a consonant) so keeps its full vowel
    other = scan_line("So was he").words[0]
    assert other.syllables == 1
    assert spoken_pieces(other.ipa, other.syllables) == [("soː", False)]


def test_skeat_amorously_preserves_other_lines_and_rhymes(monkeypatch):
    corpus = Path(__file__).resolve().parents[1] / "corpus"
    affected = []
    for path in sorted(corpus.glob("chaucer_*_skeat.txt")):
        verse = [
            line for line in parse_corpus(path.read_bytes(), path.stem) if line.form != "prose"
        ]
        lines = [
            line
            for line in verse
            if "amorously" in {normalize(word) for word in WORD_RE.findall(line.text)}
        ]
        if lines:
            affected.append((verse, lines))
    assert [line.ref for _, lines in affected for line in lines] == ["MerT.1680"]
    verse, lines = affected[0]
    text = lines[0].text
    assert validate_line(text).syllables == 10
    assert validate_line(text).ok
    word = next(word for word in scan_line(text).words if normalize(word.word) == "amorously")
    assert word.syllables == 3
    assert len(spoken_ipa(word.ipa, word.syllables).split(".")) == 3
    with_entry = rhyme_conflicts(verse)
    monkeypatch.delitem(DEFAULT_LEXICON, "amorously")
    assert not validate_line(text).ok
    assert validate_line(text).syllables == 11
    assert rhyme_conflicts(verse) == with_entry
