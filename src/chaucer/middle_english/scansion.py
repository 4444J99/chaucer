"""Final -e scansion validator for Chaucerian verse.

Chaucer's decasyllabic line (iambic pentameter) counts a historically
pronounced final -e as a syllable, except that it elides:

1. before a word beginning with a vowel (``droghte of`` scans ``drogh'of``);
2. before ``h`` in the weak function words and French words with a silent h
   (``veyne hir`` elides; ``yonge hert`` does not);
3. never at the end of the line, where the -e is kept and yields the
   feminine (eleven-syllable) ending.

The validator reports, for every word, what happened to its final -e, then
checks the line total: 10 (masculine) or 11 (feminine, requiring a schwa-final
last syllable). It checks syllable *count* and final -e behaviour; it does not
claim to verify the stress pattern.

Scope limits stated plainly: only plain -e is elided. Inflectional -es/-ed/-en/
-eth are counted as syllables and are not elided; lines whose scansion needs
syncope or an unusual inflection must carry a lexicon entry (see ``lexicon``). An
entry with ``slurred_before`` loses one syllable before those words (each opening
with a vowel or weak ``h``), unless punctuation marks a pause there. Before the line's
last word the slur also needs a hyphen (Skeat's ``over-al``): a spaced ``over al`` that
closes a line keeps both syllables of ``over`` (SumT.2084).

A reading Skeat cites for one line only (``readings``) sets that word's IPA and count in a
line with the same words. A caller's own lexicon entry for the word takes precedence.
"""

from __future__ import annotations

from dataclasses import dataclass

from .lexicon import Lexicon, merge
from .phonology import WORD_RE, WordPhonology, analyze, normalize, tokenize
from .readings import readings_for

# Words in which an initial h elides (weak h): pronouns and auxiliaries.
WEAK_H_WORDS = frozenset(
    {"he", "him", "his", "hir", "hire", "hem", "hath", "have", "haven", "hadde", "hadden", "had"}
    | {"hast", "han", "hap"}
)
# French-derived words with silent initial h.
SILENT_H_WORDS = frozenset(
    {"honour", "honur", "honest", "honeste", "hostiler", "hostelrye", "hour", "houre", "heir"}
)

_WORD = WORD_RE

# Punctuation that marks a pause, across which no light syllable is slurred.
PAUSES = frozenset(",;:.!?()")

PRONOUNCED = "pronounced"
ELIDED_VOWEL = "elided_vowel"
ELIDED_H = "elided_h"
LINE_END = "line_end"
ABSENT = "absent"


IPA_VOWELS = frozenset("aeiouyɛɔɪʊəæ")


def begins_with_elidable(word: str, lexicon: Lexicon | None = None) -> str | None:
    """Return ``"vowel"`` or ``"h"`` if a preceding final -e would elide, else ``None``.

    The initial sound comes from the lexicon pronunciation when the word has an
    entry (so a homograph override such as ``ye`` "eye" elides a preceding -e),
    and from the spelling otherwise.
    """
    norm = normalize(word)
    if not norm:
        return None
    entry = merge(lexicon).get(norm)
    if entry is not None and entry.ipa:
        first = entry.ipa.lstrip("ˈˌ")[:1]
        if first in IPA_VOWELS:
            return "vowel"
        if first == "h" and (norm in WEAK_H_WORDS or norm in SILENT_H_WORDS):
            return "h"
        return None
    if norm[0] == "h":
        if norm in WEAK_H_WORDS or norm in SILENT_H_WORDS:
            return "h"
        return None
    units = tokenize(norm)
    if units and units[0].kind == "V":
        return "vowel"
    return None


@dataclass(frozen=True)
class WordScan:
    """One scanned word: its spelling, IPA, final -e status and syllable count."""

    word: str
    ipa: str
    final_e: str  # one of PRONOUNCED, ELIDED_VOWEL, ELIDED_H, LINE_END, ABSENT
    syllables: int
    line_reading: bool = False


@dataclass(frozen=True)
class Scansion:
    """The scansion of one line: its words, total syllables and feminine-ending flag."""

    line: str
    words: tuple[WordScan, ...]
    syllables: int
    feminine_ending: bool

    def final_e_report(self) -> list[tuple[str, str]]:
        """``(word, status)`` for every word that has a final -e."""
        return [(w.word, w.final_e) for w in self.words if w.final_e != ABSENT]


@dataclass(frozen=True)
class Validation:
    """The verdict for a scanned line: pass flag, syllable count, kind and failure reasons."""

    ok: bool
    syllables: int
    kind: str | None  # "masculine", "feminine" or None when the line fails
    reasons: tuple[str, ...]


def scan_line(line: str, lexicon: Lexicon | None = None) -> Scansion:
    """Scan one line, resolving each word's final -e."""
    lex = merge(lexicon)
    matches = list(_WORD.finditer(line))
    raw_words = [m.group() for m in matches]
    analyses: list[WordPhonology] = [analyze(w, lex) for w in raw_words]
    scanned: list[WordScan] = []
    last = len(raw_words) - 1
    readings = readings_for(raw_words)
    own = {key.lower() for key in lexicon or ()}  # as ``merge`` keys them
    for i, (raw, a) in enumerate(zip(raw_words, analyses, strict=True)):
        norm = normalize(raw)
        reading = readings.get(norm)
        if reading is not None and norm not in own:
            status = PRONOUNCED if reading.final_e else ABSENT
            scanned.append(WordScan(raw, reading.ipa, status, reading.syllables, line_reading=True))
            continue
        entry = lex.get(norm)
        if (
            entry is not None
            and i != last
            and normalize(raw_words[i + 1]) in entry.slurred_before
            and begins_with_elidable(raw_words[i + 1], lex)
        ):
            gap = line[matches[i].end() : matches[i + 1].start()]
            if not set(gap) & PAUSES and (i + 1 != last or gap == "-"):
                scanned.append(WordScan(raw, a.ipa, ABSENT, a.syllables - 1))
                continue
        if not a.final_e:
            scanned.append(WordScan(raw, a.ipa, ABSENT, a.syllables))
            continue
        if i == last:
            scanned.append(WordScan(raw, a.ipa, LINE_END, a.syllables))
            continue
        trigger = begins_with_elidable(raw_words[i + 1], lex)
        if trigger == "vowel":
            scanned.append(WordScan(raw, a.ipa, ELIDED_VOWEL, a.core))
        elif trigger == "h":
            scanned.append(WordScan(raw, a.ipa, ELIDED_H, a.core))
        else:
            scanned.append(WordScan(raw, a.ipa, PRONOUNCED, a.syllables))
    total = sum(w.syllables for w in scanned)
    feminine = bool(analyses) and analyses[-1].ends_in_schwa and analyses[-1].syllables > 1
    return Scansion(line, tuple(scanned), total, feminine)


METRES = {1: "monometer", 3: "trimeter", 4: "tetrameter", 5: "pentameter"}


def validate(scansion: Scansion, feet: int = 5) -> Validation:
    """Check a scanned line against its metre: ``2 * feet`` syllables, or one more with a
    feminine ending. The default is decasyllabic (10 or feminine 11) pentameter; tail-rhyme
    lines are tetrameter (8 or 9), trimeter tails (6 or 7) and one-foot bobs (2 or 3)."""
    n = scansion.syllables
    target = 2 * feet
    metre = METRES.get(feet, f"{feet}-foot verse")
    if n == target:
        return Validation(True, n, "masculine", ())
    if n == target + 1:
        if scansion.feminine_ending:
            return Validation(True, n, "feminine", ())
        return Validation(
            False,
            n,
            None,
            (f"{n} syllables but the last word has no unstressed schwa ending",),
        )
    return Validation(
        False, n, None, (f"{n} syllables; {metre} needs {target} or feminine {target + 1}",)
    )


def validate_line(line: str, lexicon: Lexicon | None = None, feet: int = 5) -> Validation:
    """Scan and validate in one step."""
    return validate(scan_line(line, lexicon), feet)
