"""Readings that hold in one verse line only.

A lexicon entry fixes a word's count wherever the word stands. Where Skeat cites a shorter
reading of a word at a particular line, and keeps the full word elsewhere, the reading is
recorded here against that line's words. No rule is drawn from it for any other line.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .phonology import normalize


@dataclass(frozen=True)
class LineReading:
    """One word as read in one line: its transcription, syllable count and authority."""

    ref: str
    line: str
    word: str
    ipa: str
    syllables: int
    source: str


_SKEAT = "Skeat, Works, vol. VI, General Introduction, "

# The IPA approximates each reduced reading with the rules; it was not checked against a
# pronouncing source. Skeat reads "Caunterbury" in full at A.27.
LINE_READINGS: tuple[LineReading, ...] = (
    LineReading(
        "GP.15",
        "And specially, from every shires ende",
        "specially",
        "ˈspɛː.sjal.lɪ",
        3,
        _SKEAT + "§113 (A.15)",
    ),
    LineReading(
        "GP.16",
        "Of Engelond, to Caunterbury they wende,",
        "caunterbury",
        "ˈkaun.tɛr.brɪ",
        3,
        _SKEAT + "§114 (A.16)",
    ),
    LineReading(
        "GP.22",
        "To Caunterbury with ful devout corage,",
        "caunterbury",
        "ˈkaun.tɛr.brɪ",
        3,
        _SKEAT + "§114 (A.22)",
    ),
)


def _key(words: Sequence[str]) -> tuple[str, ...]:
    return tuple(normalize(w) for w in words)


_BY_LINE: dict[tuple[str, ...], dict[str, LineReading]] = {}
for _reading in LINE_READINGS:
    _words = _key([w.strip(",;:.!?()") for w in _reading.line.split()])
    _BY_LINE.setdefault(_words, {})[_reading.word] = _reading


def readings_for(words: Sequence[str]) -> dict[str, LineReading]:
    """The readings cited for a line with exactly these words, keyed by normalised word."""
    return _BY_LINE.get(_key(words), {})
