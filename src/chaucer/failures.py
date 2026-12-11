"""Why a line fails the scansion validator: a cause for every failing line, from its evidence.

The validator (:mod:`chaucer.middle_english.scansion`) only counts syllables, so its verdict says
*that* a line misses 10 (or a feminine 11), not *why*. This module looks at each failing line and
names the cause the line itself gives evidence for. Causes, in the order the report lists them:

``final_e``
    a final -e decision: a medial -e the validator sounds would, unsounded, make the line scan
    (or, in a short line, an -e elided before ``h`` would, sounded).
``elision``
    an elision or syncope the validator does not apply: a vowel-final unstressed syllable
    (``the``, ``to``, ``ne``, ``many``) before a vowel or weak ``h``; an i/y that glides into an
    unsounded final -e (``berye``, ``carie``); or an inflectional or open medial e syllable
    (``-es -ed -en -eth -est -er -el``, ``rem-e-naunt``) that could be syncopated.
``lexicon``
    a word with no lexicon entry whose spelling the rules cannot settle: they split a vowel
    sequence inside it (``quaad``, ``viage``, ``habergeoun``, and Skeat's initial ``I`` for ``J``
    in ``Iape``), ignore a diaeresis Skeat prints to mark a sounded vowel (``sëynt``), or read a
    Latin or Greek name's vowel pair as one syllable (``Theseus``), or the word is a proper name
    of three or more syllables (``Caunterbury``) whose count varies in Chaucer.
``headless``
    nine syllables fitting ``/x/x/x/x/``: the first, unstressed syllable is missing. A legitimate
    Chaucerian line, recognised as valid.
``broken_backed``
    nine syllables fitting an iambic half-line followed by a stressed syllable across a word
    boundary after the second or third foot: the unstressed syllable at the caesura is missing.
    Also recognised as valid.
``variant``
    a likely scribal or editorial variant: the line carries Skeat's editorial brackets, or a
    reading recorded for it in ``variants.json`` (a manuscript's or another edition's) scans.
``irregular``
    none of the above explains the count with at most three single-syllable changes.

Each failing line gets exactly one cause, tested in this order:

1. ``variant``, when the line has editorial brackets or a recorded reading scans (outside
   evidence beats any guess about the line);
2. for a short line, a lexicon gap or a final -e elided before ``h`` that, sounded, completes it;
3. ``headless`` or ``broken_backed`` for a nine-syllable line that fits the pattern;
4. otherwise the smallest set of single-syllable repairs (at most one per word) that makes the
   line scan. Among equally small sets the one whose repairs rank best wins: elision of a
   vowel-final word or an i/y glide, then a lexicon gap, then a final -e decision, then
   syncope. The line's cause is the category of its best-ranked repair;
5. ``irregular`` when no set of up to three repairs scans.

``alternatives`` lists the other causes that some equally small repair set would give, so the
tie-break is visible rather than hidden.

Every cause is evidence, not proof: the validator is the oracle and these are counterfactual
repairs that would satisfy it. Only the two recognised variants (headless, broken-backed) change
how a line is counted, and only in the report's ``recognised`` total: ``passed`` stays the
validator's strict verdict.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from itertools import combinations, pairwise
from typing import Any

from .middle_english.lexicon import Lexicon, merge
from .middle_english.phonology import WORD_RE, analyze, normalize
from .middle_english.scansion import (
    ABSENT,
    ELIDED_H,
    ELIDED_VOWEL,
    LINE_END,
    PRONOUNCED,
    Scansion,
    begins_with_elidable,
    scan_line,
    validate,
)

FINAL_E = "final_e"
ELISION = "elision"
LEXICON = "lexicon"
HEADLESS = "headless"
BROKEN_BACKED = "broken_backed"
VARIANT = "variant"
IRREGULAR = "irregular"

# Report order, as the causes are listed in the issue that asked for them.
CAUSES = (FINAL_E, ELISION, LEXICON, HEADLESS, BROKEN_BACKED, VARIANT, IRREGULAR)
# Legitimate Chaucerian variants: recognised as valid lines, not failures.
RECOGNISED = frozenset({HEADLESS, BROKEN_BACKED})

DESCRIPTIONS = {
    FINAL_E: "a final -e decision (a counted -e unsounded, or an -e elided before h sounded)",
    ELISION: "an elision or syncope not applied by the validator",
    LEXICON: "a word missing from the lexicon (rule-split vowel sequence or proper name)",
    HEADLESS: "headless line: first unstressed syllable missing (valid)",
    BROKEN_BACKED: "broken-backed line: unstressed syllable missing at the caesura (valid)",
    VARIANT: "a likely scribal or editorial variant",
    IRREGULAR: "genuinely irregular: no small set of changes makes it scan",
}

NOTES = {
    HEADLESS: (
        "Valid: a headless line (nine syllables, the first foot lacking its unstressed syllable), "
        "a recognised Chaucerian variant; the validator counts only 10 or feminine 11."
    ),
    BROKEN_BACKED: (
        "Valid: a broken-backed line (nine syllables, two stresses meeting at the caesura), "
        "a recognised Chaucerian variant; the validator counts only 10 or feminine 11."
    ),
}

# Repair kinds and their rank (lower wins a tie between equally small repair sets).
HIATUS = "hiatus"
SYNCOPE = "syncope"
GLIDE = "glide"
SPLIT = "split_vowels"
NAME = "proper_name"
DIAERESIS = "diaeresis"
MERGED = "merged_vowels"
DROP_E = "unsound_final_e"
SOUND_E = "sound_final_e"
_RANK = {
    HIATUS: 0,
    GLIDE: 0,
    SPLIT: 1,
    NAME: 1,
    DIAERESIS: 1,
    MERGED: 1,
    DROP_E: 2,
    SOUND_E: 2,
    SYNCOPE: 3,
}
_CATEGORY = {
    HIATUS: ELISION,
    SYNCOPE: ELISION,
    GLIDE: ELISION,
    SPLIT: LEXICON,
    NAME: LEXICON,
    DIAERESIS: LEXICON,
    MERGED: LEXICON,
    DROP_E: FINAL_E,
    SOUND_E: FINAL_E,
}
MAX_REPAIRS = 3

# Monosyllables that carry no stress of their own in the verse: articles, prepositions,
# conjunctions, pronouns and auxiliaries. They may take a stress or not; every other
# monosyllable is taken as stressed.
FUNCTION_WORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "as",
        "at",
        "be",
        "ben",
        "been",
        "but",
        "by",
        "for",
        "fro",
        "from",
        "ful",
        "gan",
        "had",
        "han",
        "hath",
        "he",
        "hem",
        "her",
        "hir",
        "his",
        "hym",
        "him",
        "i",
        "if",
        "in",
        "is",
        "it",
        "me",
        "my",
        "myn",
        "ne",
        "nor",
        "nat",
        "not",
        "of",
        "on",
        "or",
        "our",
        "so",
        "than",
        "that",
        "the",
        "thee",
        "ther",
        "this",
        "tho",
        "thou",
        "thy",
        "thyn",
        "til",
        "to",
        "un",
        "up",
        "us",
        "was",
        "we",
        "wel",
        "whan",
        "what",
        "which",
        "with",
        "ye",
        "yow",
        "your",
        "al",
        "who",
        "whom",
    }
)
# Vowel-final monosyllables that elide before a vowel in Chaucer's verse (th'estaat, t'abyde,
# n'is); the validator elides only final -e.
ELIDING_MONOSYLLABLES = frozenset({"the", "to", "ne"})
_INFLECTION = re.compile(r"(?:es|ed|en|eth|est|er|el|ere|ene)$")
_VOWELS_IPA = frozenset("aeiouyɛɔɪʊəæ")
_DIPHTHONG_GLIDES = ("ai", "ɛi", "ɔi", "ei", "au", "ou", "ɛu", "eu")
_DIAERESIS = frozenset("ëïöüäÿËÏÖÜÄŸ")
# Vowel pairs a Latin or Greek name sounds as two syllables (The-se-us, Me-de-a) and the rules
# read as one nucleus.
_NAME_HIATUS = re.compile(r"(?:eu|ea|eo|io|ia|oe|ue|ua)")
_BREAK = frozenset(",;:.!?()")


@dataclass(frozen=True)
class Repair:
    """One single-syllable change that moves the line toward a valid count."""

    kind: str
    word_index: int
    word: str
    delta: int  # -1 removes a syllable, +1 adds one

    @property
    def category(self) -> str:
        """The cause this repair is evidence for."""
        return _CATEGORY[self.kind]

    def describe(self) -> str:
        """A one-line account of the repair."""
        w = self.word
        if self.kind == SPLIT and normalize(w)[:1] == "i" and normalize(w)[1:2] in "aeiou":
            return f"{w!r}: Skeat's initial I for J is read by the rules as a vowel syllable"
        return {
            HIATUS: f"elide the vowel of {w!r} before the next word's vowel or weak h",
            SYNCOPE: f"syncopate an unstressed syllable of {w!r}",
            GLIDE: f"{w!r}: its i/y is a glide before the unsounded final -e (be-rye, car-ye)",
            SPLIT: f"{w!r}: the rules split a vowel sequence into two syllables",
            NAME: f"{w!r}: proper name with no lexicon entry; its count varies",
            DIAERESIS: f"{w!r}: Skeat's diaeresis marks a vowel the rules do not sound",
            MERGED: f"{w!r}: name whose vowel pair the rules read as one syllable",
            DROP_E: f"leave the final -e of {w!r} unsounded",
            SOUND_E: f"sound the final -e of {w!r} (elided before h by the rules)",
        }[self.kind]

    def to_dict(self) -> dict[str, Any]:
        """JSON form."""
        return {
            "kind": self.kind,
            "cause": self.category,
            "word": self.word,
            "word_index": self.word_index,
            "delta": self.delta,
            "detail": self.describe(),
        }


@dataclass(frozen=True)
class Diagnosis:
    """The cause of one failing line, with the evidence for it."""

    cause: str
    syllables: int
    evidence: tuple[str, ...]
    repairs: tuple[Repair, ...] = ()
    alternatives: tuple[str, ...] = ()

    @property
    def recognised(self) -> bool:
        """True for a legitimate variant line (headless, broken-backed) that is not a failure."""
        return self.cause in RECOGNISED

    def to_dict(self) -> dict[str, Any]:
        """JSON form (the report's per-line ``cause`` block)."""
        out: dict[str, Any] = {
            "cause": self.cause,
            "recognised": self.recognised,
            "evidence": list(self.evidence),
            "repairs": [r.to_dict() for r in self.repairs],
            "alternatives": list(self.alternatives),
        }
        if self.recognised:
            out["note"] = NOTES[self.cause]
        return out


def _ipa_syllables(ipa: str) -> list[str]:
    return [s for s in ipa.split(".") if s]


def syllable_stresses(scan: Scansion) -> list[list[bool | None]]:
    """For every word, the stress of each syllable the line counts for it.

    ``True`` is stressed, ``False`` unstressed and ``None`` a function-word monosyllable that may
    go either way. A polysyllable takes the transcriber's stress mark (its first syllable if it
    has none); a final -e syllable is unstressed; an elided -e is not counted. Any other
    monosyllable is stressed.
    """
    out: list[list[bool | None]] = []
    for w in scan.words:
        n = w.syllables
        norm = normalize(w.word)
        if n == 0:
            out.append([])
            continue
        if n == 1:
            out.append([None if norm in FUNCTION_WORDS else True])
            continue
        marks = [s.startswith(("ˈ", "ˌ")) for s in _ipa_syllables(w.ipa)]
        stressed = marks.index(True) if any(marks) else 0
        has_e = w.final_e not in (ABSENT, ELIDED_VOWEL, ELIDED_H)
        stressed = min(stressed, n - 2 if has_e else n - 1)
        out.append([i == stressed for i in range(n)])
    return out


def _conflicts(flat: list[bool | None], stressed: set[int]) -> int:
    return sum(
        1
        for i, s in enumerate(flat)
        if (s is True and i not in stressed) or (s is False and i in stressed)
    )


def _flat(stresses: list[list[bool | None]]) -> tuple[list[bool | None], list[int]]:
    """Syllable stresses in line order, and the syllable count after each word."""
    flat: list[bool | None] = []
    ends: list[int] = []
    for s in stresses:
        flat.extend(s)
        ends.append(len(flat))
    return flat, ends


HEADLESS_PATTERN = {0, 2, 4, 6, 8}
# A missing unstressed syllable after the second or third foot: x/x/ | /x/x/, x/x/x/ | /x/.
BROKEN_PATTERNS = {4: {1, 3, 4, 6, 8}, 6: {1, 3, 5, 6, 8}}


def nine_syllable_pattern(scan: Scansion, text: str) -> tuple[str, str] | None:
    """``(cause, evidence)`` when a nine-syllable line fits a headless or broken-backed pattern.

    The line's known stresses must agree in every syllable with ``/x/x/x/x/`` (headless) or with
    an iambic first half-line followed by a stressed syllable across a word boundary (broken-
    backed). A line opening on a definitely stressed syllable is headless; otherwise a fitting
    broken-backed pattern whose clash falls at punctuation, or has a stressed syllable on both
    sides, wins; otherwise a headless fit stands.
    """
    if scan.syllables != 9:
        return None
    flat, ends = _flat(syllable_stresses(scan))
    first = scan.words[0].word
    headless = flat[0] is not False and _conflicts(flat, HEADLESS_PATTERN) == 0
    if headless and flat[0] is True:
        return HEADLESS, f"nine syllables opening on the stressed first syllable of {first!r}"
    matches = list(WORD_RE.finditer(text))
    for brk, pattern in BROKEN_PATTERNS.items():
        if brk not in ends[:-1] or _conflicts(flat, pattern) != 0:
            continue
        i = ends.index(brk)
        between = text[matches[i].end() : matches[i + 1].start()]
        marked = any(c in _BREAK for c in between)
        if marked or (flat[brk - 1] is True and flat[brk] is True):
            left, right = scan.words[i].word, scan.words[i + 1].word
            where = "at punctuation" if marked else "between two stressed syllables"
            return BROKEN_BACKED, (
                f"nine syllables; the stresses of {left!r} and {right!r} meet {where} "
                f"after syllable {brk}"
            )
    if headless:
        return HEADLESS, f"nine syllables whose stresses fit /x/x/x/x/ from {first!r}"
    return None


def _core_split(ipa: str, core: int) -> bool:
    """True when a syllable break inside the first ``core`` syllables falls between two vowels."""
    sylls = _ipa_syllables(ipa)[: max(core, 1)]
    for left, right in pairwise(sylls):
        tail = left.rstrip("ː")
        head = right.lstrip("ˈˌ")
        if not (tail and head and tail[-1] in _VOWELS_IPA and head[0] in _VOWELS_IPA):
            continue
        if tail.endswith(_DIPHTHONG_GLIDES):
            continue  # a glide (day-es, clau-ed) acts as a consonant before the vowel
        return True
    return False


def _medial_weak(ipa: str, core: int) -> bool:
    """True when a medial syllable of a 3+-syllable core is an open e syllable (``rem-e-naunt``).

    The transcriber's stress is a heuristic (it stresses ``remenaunt`` on its second syllable),
    so the mark is not trusted here: an open medial e is the syllable syncope removes.
    """
    if core < 3:
        return False
    return any(s.rstrip("ː")[-1:] in ("ɛ", "ə") for s in _ipa_syllables(ipa)[1 : core - 1])


def _is_name(raw: str, index: int) -> bool:
    return index > 0 and raw[:1].isupper() and not raw.isupper()


def candidate_repairs(scan: Scansion, lexicon: Lexicon | None = None) -> list[Repair]:
    """Every single-syllable repair the line gives evidence for."""
    lex = merge(lexicon)
    words = scan.words
    last = len(words) - 1
    stresses = syllable_stresses(scan)
    out: list[Repair] = []
    for i, w in enumerate(words):
        norm = normalize(w.word)
        if w.final_e == PRONOUNCED:
            out.append(Repair(DROP_E, i, w.word, -1))
        if w.final_e == ELIDED_H:
            out.append(Repair(SOUND_E, i, w.word, +1))
        if i < last and w.final_e == ABSENT and begins_with_elidable(words[i + 1].word, lex):
            ends_vowel = w.ipa.rstrip("ː")[-1:] in _VOWELS_IPA
            if w.syllables == 1:
                elides = norm in ELIDING_MONOSYLLABLES
            elif stresses[i]:
                elides = stresses[i][-1] is False and not w.ipa.endswith(_DIPHTHONG_GLIDES)
            else:
                elides = False
            if ends_vowel and elides:
                out.append(Repair(HIATUS, i, w.word, -1))
        if norm in lex and not lex[norm].slurred_before:
            continue  # the lexicon has decided this word's count
        a = analyze(w.word, lex)
        if norm in lex and w.syllables < a.syllables:
            continue  # the scanner has already slurred it here
        unsounded = w.final_e in (LINE_END, ELIDED_VOWEL, ELIDED_H)
        if unsounded and re.search(r"[^aeiou][iy]e$", norm) and a.core >= 2:
            # Reading initial I as consonantal J may stop the preceding final -e from eliding;
            # its one-syllable saving is then exactly cancelled in the line as a whole.
            restores_previous_e = (
                norm.startswith("i") and i > 0 and words[i - 1].final_e == ELIDED_VOWEL
            )
            out.append(Repair(GLIDE, i, w.word, 0 if restores_previous_e else -1))
        weak = _medial_weak(w.ipa, a.core)
        if a.core >= 2 and (weak or (i < last and _INFLECTION.search(norm))):
            out.append(Repair(SYNCOPE, i, w.word, -1))
        if any(c in _DIAERESIS for c in w.word):
            out.append(Repair(DIAERESIS, i, w.word, +1))
        if a.core >= 2 and _core_split(w.ipa, a.core):
            # Reading Skeat's initial I as consonantal J also stops the preceding final -e from
            # eliding before it, so the line as a whole gains back the syllable the repair saves.
            initial_j = norm[:1] == "i" and norm[1:2] in "aeiou"
            restores_previous_e = initial_j and i > 0 and words[i - 1].final_e == ELIDED_VOWEL
            out.append(Repair(SPLIT, i, w.word, 0 if restores_previous_e else -1))
        elif _is_name(w.word, i):
            if w.syllables >= 3:
                out.append(Repair(NAME, i, w.word, -1))
            if _NAME_HIATUS.search(norm):
                out.append(Repair(MERGED, i, w.word, +1))
    return out


def _scans(n: int, feminine: bool, feet: int = 5) -> bool:
    return n == 2 * feet or (n == 2 * feet + 1 and feminine)


def _best_repairs(scan: Scansion, repairs: list[Repair], feet: int = 5) -> list[tuple[Repair, ...]]:
    """All smallest repair sets (at most one repair per word) that make the line scan."""
    for size in range(1, MAX_REPAIRS + 1):
        found = []
        for combo in combinations(repairs, size):
            if len({r.word_index for r in combo}) != size:
                continue
            if _scans(scan.syllables + sum(r.delta for r in combo), scan.feminine_ending, feet):
                found.append(combo)
        if found:
            return found
    return []


def _variant_evidence(
    text: str, ref: str | None, variants: Any, lex: Lexicon, feet: int = 5
) -> list[str]:
    evidence: list[str] = []
    if "[" in text or "]" in text:
        evidence.append("Skeat prints part of the line in square brackets (editorial)")
        stripped = re.sub(r"\[[^\]]*\]", "", text)
        stripped = re.sub(r"\s+", " ", stripped).strip()
        if "[" not in stripped and stripped != text and validate(scan_line(stripped, lex), feet).ok:
            evidence.append(f"without the bracketed words it scans: {stripped!r}")
    if ref is None or variants is None:
        return evidence
    from .variants import contains_phrase

    for entry in variants.entries:
        if entry.ref != ref:
            continue
        for edition in entry.editions:
            if edition.line != text and validate(scan_line(edition.line, lex), feet).ok:
                evidence.append(
                    f"{entry.id}: {edition.witness} prints {edition.line!r}, which scans"
                )
        if contains_phrase(text, entry.lemma) != 1:
            continue
        pattern = rf"(?<![\w-]){re.escape(entry.lemma)}(?![\w-])"
        for reading in entry.readings:
            alt = reading.text if reading.kind == "reading" else ""
            new = re.sub(pattern, lambda _m, alt=alt: alt, text, count=1, flags=re.IGNORECASE)
            new = re.sub(r"\s+", " ", new).strip()
            if new != text and validate(scan_line(new, lex), feet).ok:
                shown = repr(alt) if alt else "nothing"
                evidence.append(
                    f"{entry.id}: {', '.join(reading.witnesses)} read {shown} for "
                    f"{entry.lemma!r}, which scans"
                )
    return evidence


def _choose(best: list[tuple[Repair, ...]]) -> tuple[Repair, ...]:
    chosen = min(best, key=lambda c: (sorted(_RANK[r.kind] for r in c), [r.word_index for r in c]))
    return tuple(sorted(chosen, key=lambda r: (_RANK[r.kind], r.word_index)))


def diagnose(
    text: str,
    ref: str | None = None,
    lexicon: Lexicon | None = None,
    variants: Any = None,
    feet: int = 5,
) -> Diagnosis | None:
    """The cause of a failing line, or ``None`` when the validator accepts it.

    ``variants`` is a loaded :class:`chaucer.variants.VariantSet` (or ``None`` to skip that
    evidence); its readings are consulted for ``ref``. ``feet`` is the line's metre (5 for
    pentameter; a tail-rhyme line has 4, 3 or 1): repairs are tested against it, and the
    headless and broken-backed patterns, which are pentameter variants, apply only at 5.
    """
    lex = merge(lexicon)
    scan = scan_line(text, lex)
    if validate(scan, feet).ok:
        return None
    n = scan.syllables
    best = _best_repairs(scan, candidate_repairs(scan, lex), feet)
    possible = sorted({r.category for combo in best for r in combo}, key=CAUSES.index)
    chosen = _choose(best) if best else ()
    by_repair = chosen[0].category if chosen else None

    def result(cause: str, evidence: tuple[str, ...], repairs: tuple[Repair, ...] = ()):
        others = tuple(c for c in possible if c != cause)
        return Diagnosis(cause, n, evidence, repairs, others)

    variant = _variant_evidence(text, ref, variants, lex, feet)
    if variant:
        return result(VARIANT, tuple(variant))
    if by_repair in (LEXICON, FINAL_E) and n < 2 * feet:
        return result(by_repair, tuple(r.describe() for r in chosen), chosen)
    pattern = nine_syllable_pattern(scan, text) if feet == 5 else None
    if pattern is not None:
        return result(pattern[0], (pattern[1],))
    if by_repair is None:
        return result(
            IRREGULAR,
            (f"{n} syllables; no set of up to {MAX_REPAIRS} single-syllable repairs scans",),
        )
    return result(by_repair, tuple(r.describe() for r in chosen), chosen)


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Counts and refs per cause over report rows that carry a ``cause`` block."""
    by_cause: dict[str, list[str]] = {c: [] for c in CAUSES}
    for row in rows:
        block = row.get("cause")
        if block:
            by_cause[block["cause"]].append(row["ref"])
    return {
        c: {
            "count": len(refs),
            "recognised": c in RECOGNISED,
            "description": DESCRIPTIONS[c],
            "refs": refs,
        }
        for c, refs in by_cause.items()
    }
