"""Readings that hold in one verse line only.

A lexicon entry fixes a word's count wherever the word stands. Where Skeat cites a reading
of a word at a particular line that differs from its usual count elsewhere, the reading is
recorded here against that line's words. No rule is drawn from it for any other line.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .phonology import normalize


@dataclass(frozen=True)
class LineReading:
    """One word as read in one line: its transcription, syllable count and authority.

    ``final_e`` is true where the reading sounds the word's final -e.
    """

    ref: str
    line: str
    word: str
    ipa: str
    syllables: int
    source: str
    final_e: bool = False


_SKEAT = "Skeat, Works, vol. VI, General Introduction, "
_SKEAT_V = "Skeat, Works, vol. V, Notes, "

# The IPA approximates each cited reading with the rules; it was not checked against a
# pronouncing source. Skeat reads "Caunterbury" in full at A.27; GP.509, GP.697 and GP.298
# already pass under the general rules and stay unchanged.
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
    LineReading(
        "GP.102",
        "At that tyme, for him liste ryde so;",
        "tyme",
        "tiːm",
        1,
        _SKEAT + "§114 (A.102)",
    ),
    LineReading(
        "GP.120",
        "Hir gretteste ooth was but by sëynt Loy;",
        "seynt",
        "ˈsɛ.ɪnt",
        2,
        _SKEAT_V + "note to A.120",
    ),
    LineReading(
        "GP.260",
        "With a thredbar cope, as is a povre scoler,",
        "povre",
        "pʊvr",
        1,
        _SKEAT_V + "note to A.260",
    ),
    LineReading(
        "GP.386",
        "That on his shine a mormal hadde he;",
        "hadde",
        "ˈhad.də",
        2,
        _SKEAT + "§114 (A.386)",
        final_e=True,
    ),
    # §112 cites tym' at A.35, which the rules already give before "and"; §114 lists "have"
    # among the common words whose final -e is usually suppressed.
    LineReading(
        "GP.35",
        "But natheles, whyl I have tyme and space,",
        "have",
        "haːv",
        1,
        _SKEAT + "§114 (final -e of have) with §112 (A.35)",
    ),
    # §114: J'rusalem at A.463 (footnote), and "hadde" loses its -e unless it means
    # "he possessed".
    LineReading(
        "GP.463",
        "And thryes hadde she been at Ierusalem;",
        "hadde",
        "had",
        1,
        _SKEAT + "§114 (final -e of hadde; applied at A.463)",
    ),
    LineReading(
        "GP.463",
        "And thryes hadde she been at Ierusalem;",
        "ierusalem",
        "ˈdʒrʊ.za.ləm",
        3,
        _SKEAT + "§114, footnote (A.463)",
    ),
    # §115 (p. xcvi) and vol. V, note to A.764: "read I n' saugh, dropping the e in ne",
    # paired with §67, rule 2 (pp. lxiii-lxiv): light final -y slurred before a vowel
    # ("mery a"). Both hold for GP.764 only; Ellesmere ("I saugh nat") and Hengwrt
    # ("I seigh noght") do not scan without the contraction.
    LineReading(
        "GP.764",
        "I ne saugh this yeer so mery a companye",
        "ne",
        "n",
        0,
        _SKEAT + "§115 (A.764); " + _SKEAT_V + "note to A.764",
    ),
    LineReading(
        "GP.764",
        "I ne saugh this yeer so mery a companye",
        "mery",
        "mɛːr",
        1,
        _SKEAT + "§67, rule 2 (light -y before vowel; applied at A.764)",
    ),
    # §67, rule 2 (pp. lxiii-lxiv): light final -y is slurred before a vowel ("Ex. ...
    # many, 406"). Other lines with "many a" (including GP.60) stay untouched.
    LineReading(
        "GP.406",
        "With many a tempest hadde his berd been shake.",
        "many",
        "maːn",
        1,
        _SKEAT + "§67, rule 2 (many, A.406)",
    ),
    # §67, rule 3 (p. lxiv): "the second e is dropped in tavernes (tavernz), when the accent is
    # on the first syllable." A.240 stresses it so ("He knew the tavernes wel"). PardT.465 and
    # every other line stay untouched, since a global entry would also clip line-end tavernes.
    LineReading(
        "GP.240",
        "He knew the tavernes wel in every toun,",
        "tavernes",
        "ˈtav.ərnz",
        2,
        _SKEAT + "§67, rule 3 (tavernes, accent on the first syllable; applied at A.240)",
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
