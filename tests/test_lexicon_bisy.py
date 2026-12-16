"""The "bisy" lexicon entry (#256): -y slurred before the words that need it, whole corpus."""

from __future__ import annotations

from pathlib import Path

import pytest

from chaucer.corpus import parse_corpus
from chaucer.middle_english import lexicon as lex
from chaucer.middle_english.phonology import WORD_RE, normalize
from chaucer.middle_english.scansion import ABSENT, scan_line, validate_line
from chaucer.speech import is_elided, spoken_ipa, spoken_pieces

ROOT = Path(__file__).resolve().parents[1]
MENDED = ["CYT.1442", "GP.321", "MerE.2422", "MerT.1560"]


def _lines():
    out = []
    for path in sorted((ROOT / "corpus").glob("chaucer_*_skeat.txt")):
        out += [ln for ln in parse_corpus(path.read_bytes(), path.stem) if ln.form != "prose"]
    return [ln for ln in out if "bisy" in {normalize(raw) for raw in WORD_RE.findall(ln.text)}]


LINES = _lines()


def _passing() -> set[str]:
    return {ln.ref for ln in LINES if validate_line(ln.text, None, ln.feet).ok}


def _bisy(line):
    return next(w for w in scan_line(line).words if normalize(w.word) == "bisy")


def test_the_entry_is_a_slur_not_a_final_e():
    entry = lex.DEFAULT_LEXICON["bisy"]
    assert entry.slurred_before == ("a", "as", "him", "y")
    assert (entry.core, entry.final_e, entry.ipa) == (None, None, None)
    word = _bisy("No-wher so bisy a man as he ther nas,")  # GP.321
    assert (word.syllables, word.final_e) == (1, ABSENT)


def test_a_pause_keeps_both_syllables():
    assert _bisy("No-wher so bisy, a man as he ther nas,").syllables == 2


@pytest.mark.parametrize(
    "line",
    [
        "As glad, as humble, as bisy in servyse,",  # ClT.603
        "Grisilde, as she was bisy in his halle.",  # ClT.1029
        "That Iupiter was bisy it to stente;",  # KnT.2442
        "Ful swift and bisy ever in good werkinge,",  # SNP.116
    ],
)
def test_other_vowels_keep_the_feminine_ending(line):
    assert _bisy(line).syllables == 2
    verdict = validate_line(line)
    assert (verdict.syllables, verdict.kind) == (11, "feminine")


def test_playback_says_as_many_syllables_as_the_scansion_counts():
    word = _bisy("No-wher so bisy a man as he ther nas,")
    said = spoken_ipa(word.ipa, word.syllables, is_elided(word))
    assert len(said.split(".")) == word.syllables
    assert spoken_pieces(word.ipa, word.syllables)[-1] == ("ɪ", True)
    assert spoken_ipa(word.ipa, 2) == word.ipa


def test_entry_mends_exactly_these_and_breaks_none(monkeypatch):
    with_entry = _passing()
    monkeypatch.delitem(lex.DEFAULT_LEXICON, "bisy")
    without = _passing()
    assert without <= with_entry, sorted(without - with_entry)
    assert sorted(with_entry - without) == MENDED


def test_bisy_never_ends_a_verse_line():
    for ln in LINES:
        assert normalize(WORD_RE.findall(ln.text)[-1]) != "bisy", ln.ref


def test_the_entry_cites_skeat():
    source = Path(lex.__file__).read_text("utf-8")
    assert "His -y among the light syllables (#256)" in source
    assert "pp. lxiii-lxiv" in source
