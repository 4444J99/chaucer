"""The pronunciation coverage lexicon pass (#208): no entry breaks a passing line.

Every check runs over every verse line of every committed text, with the entry removed from the
default lexicon and with it in place. The entries rest on Skeat's printed verse lines; forms that
fix only some of their lines, leave the syllable total unchanged or vary in reading were left out
and are asserted absent.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from chaucer.corpus import parse_corpus
from chaucer.middle_english import lexicon as lex
from chaucer.middle_english.phonology import WORD_RE, analyze, normalize
from chaucer.middle_english.scansion import validate_line

CORPUS = Path(__file__).resolve().parents[1] / "corpus"

ENTRIES = {
    "sorweful": (2, False),
    "loveres": (2, False),
    "someres": (2, False),
    "somtyme": (2, False),
}

LEFT_OUT = (
    "namely",
    "adversitee",
    "undertake",
    "maydenhede",
    "worthinesse",
    "sevene",
    "overal",
    "floures",
    "remedie",
    "evene",
    "office",
    "lilie",
    "renoun",
    "audience",
    "cecilie",
    "bretheren",
    "pertelote",
    "therby",
    "citee",
    "angel",
    "corage",
    "solas",
    "apayd",
    "magestee",
    "ialous",
    "hevene",
    "sire",
    "mery",
    "madame",
    "degree",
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


def test_every_entry_is_in_the_default_lexicon_with_its_count():
    for word, (core, final_e) in ENTRIES.items():
        entry = lex.DEFAULT_LEXICON[word]
        assert (entry.core, entry.final_e) == (core, final_e), word
        assert analyze(word).from_lexicon and analyze(word).core == core


def test_forms_not_entered_are_absent():
    for word in LEFT_OUT:
        assert word not in lex.DEFAULT_LEXICON, word


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_entry_breaks_no_passing_line_and_fixes_at_least_four(word, monkeypatch):
    lines = BY_WORD[word]
    after = _passing(lines)
    monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    before = _passing(lines)
    assert before <= after, f"{word} breaks {sorted(before - after)}"
    assert len(after - before) >= 4, word


def test_the_pass_is_explained_in_the_source():
    source = Path(lex.__file__).read_text("utf-8")
    assert "Pronunciation coverage pass (#208)" in source


@pytest.mark.parametrize("word", ["sorweful", "someres"])
def test_two_syllable_forms_are_not_elided_before_a_vowel(word):
    # Codex review on #222: a two-syllable form with no final -e must stay two syllables before
    # a vowel, so scansion, IPA and the elision marks agree
    entry = lex.DEFAULT_LEXICON[word]
    assert (entry.core, entry.final_e) == (2, False)
    assert analyze(word).core + int(analyze(word).final_e) == 2
    assert not analyze(word).final_e
