"""The "bisy" lexicon entry (#256): -y slurred before a vowel or weak h, whole corpus."""

from __future__ import annotations

from pathlib import Path

from chaucer.corpus import parse_corpus
from chaucer.middle_english import lexicon as lex
from chaucer.middle_english.phonology import WORD_RE, analyze, normalize
from chaucer.middle_english.scansion import validate_line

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


def test_entry_reading_and_ipa():
    entry = lex.DEFAULT_LEXICON["bisy"]
    assert entry.final_e is None  # the word has no final -e: its light -y is slurred
    assert entry.slurred_before == ("a", "as", "him", "y")
    assert entry.ipa is not None
    assert len(entry.ipa.split(".")) == 2
    assert entry.ipa.count("ˈ") == 1
    assert analyze("bisy").from_lexicon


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
    assert "General Prologue fourth pass (#256)" in source
    assert "pp. lxiii-lxiv" in source


def test_the_slur_is_realised_in_the_spoken_ipa_and_playback():
    from chaucer.middle_english.scansion import scan_line
    from chaucer.speech import plan_line, spoken_ipa

    text = "No-wher so bisy a man as he ther nas,"
    word = next(w for w in scan_line(text).words if w.word == "bisy")
    assert word.syllables == 1
    assert spoken_ipa(word.ipa, word.syllables) == "ˈbɪz"
    # the plan synthesizes one vowel nucleus for bisy, so playback matches the scansion
    assert len(plan_line(text)) < len(plan_line(text.replace("bisy a", "bisy ther")))
    # before a consonant the word keeps both syllables
    assert spoken_ipa("ˈbɪ.zi", 2) == "ˈbɪ.zi"


def test_a_pause_keeps_both_syllables():
    from chaucer.middle_english.scansion import scan_line

    assert scan_line("bisy, a man").words[0].syllables == 2
    assert scan_line("bisy as he").words[0].syllables == 1
