"""Stress check for Chaucer's pentameter: does a line's word stress fit an alternating pattern?

The final -e validator (:mod:`chaucer.middle_english.scansion`) counts syllables only. This
module takes the same scansion (the same syllables, the same -e decisions) and asks a separate
question: can the line be read as five alternating off-beats and beats without putting a word's
lexical stress on an off-beat or an unstressable syllable on a beat?

Each syllable the validator counts gets one of three marks, from the word stress the transcriber
already assigns (:func:`chaucer.middle_english.phonology.assign_stress`: the lexicon first, then
an unstressed prefix such as ``be-`` or ``y-``, then a Romance ending such as ``-age`` or
``-ioun``, otherwise the first syllable):

``S`` (stressed)
    the lexically stressed syllable of a word of two or more counted syllables;
``U`` (unstressed)
    a schwa syllable (a sounded final -e, ``-es -ed -en -eth -er``), or a syllable next to the
    word's stressed syllable;
``free``
    a monosyllable (its stress depends on its place in the line, so every monosyllable may take a
    beat or an off-beat), or a full syllable of a polysyllable two or more syllables away from its
    stress, which may carry a secondary, metrical stress (``Caun-ter-bu-ry``).

A line fits when some allowed template has no ``S`` on an off-beat and no ``U`` on a beat. The
templates are the iambic line and the variations Chaucer's editors describe; positions count from
0, beats are listed:

``iambic``
    ten syllables, beats on 1 3 5 7 9 (``x/x/x/x/x/``).
``initial_inversion``
    ten syllables with the first foot reversed, beats on 0 3 5 7 9 (``/xx/x/x/x/``). Davis
    (*Riverside Chaucer*, "Language and Versification") and ten Brink (*Language and Metre of
    Chaucer*, the metre chapter) both list the reversed first foot.
``headless``
    nine syllables, the first off-beat missing, beats on 0 2 4 6 8 (``/x/x/x/x/``): the
    "headless" line Davis and ten Brink allow, recognised here as :mod:`chaucer.failures` already
    recognises it.
``broken_backed``
    nine syllables, the off-beat at the caesura missing after the second or third foot, the two
    beats meeting across a word boundary (``x/x/|/x/x/``, ``x/x/x/|/x/``): the "broken-backed"
    line, with the patterns :data:`chaucer.failures.BROKEN_PATTERNS` already uses.
``feminine``
    any ten-syllable template followed by an eleventh, unstressed syllable (the feminine ending
    the validator also accepts); the eleventh must not be ``S``.

Lines of other lengths (fewer than nine or more than eleven syllables as the validator counts
them) have no template to align to: they are reported as ``unaligned`` and left out of the
score, so the stress check stays separate from the syllable count the ``metre`` criterion
already judges. Only pentameter lines are checked (a tail-rhyme or bob line has another metre).

Sources, cited by chapter; none of the page or section numbers was checked against a printed
volume, so each is ``uncertain`` (see README "Validation: stress"):

* Norman Davis, "Language and Versification", in Larry D. Benson (gen. ed.), *The Riverside
  Chaucer*, 3rd ed. (Boston: Houghton Mifflin, 1987): the iambic decasyllable, the reversed first
  foot, headless and broken-backed lines, the feminine ending. Uncertain: page numbers.
* Bernhard ten Brink, *The Language and Metre of Chaucer*, 2nd ed. revised by Friedrich Kluge,
  trans. M. Bentinck Smith (London: Macmillan, 1901), the part on metre: the same variations,
  and word stress in native and Romance words. Uncertain: section numbers.
* Morris Halle and Samuel Jay Keyser, "Chaucer and the Study of Prosody", *College English* 28
  (1966): 187-219: only a word's main stress is fixed against the metre, which is why syllables
  away from it are left free here. Uncertain: page range.

What it cannot show: the transcriber's stress is a heuristic (lexicon, prefix, Romance ending,
else initial), Chaucer stresses many Romance words either way (``vertu`` / ``vértu``), and free
monosyllables make the check permissive. A fit is not a good line and a misfit is not a bad one;
the corpus baseline says how often Chaucer's own lines fit.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .middle_english.lexicon import Lexicon
from .middle_english.scansion import ABSENT, ELIDED_H, ELIDED_VOWEL, Scansion, scan_line

STRESSED = "S"
UNSTRESSED = "U"
FREE = "free"

IAMBIC = "iambic"
INITIAL_INVERSION = "initial_inversion"
HEADLESS = "headless"
BROKEN_BACKED = "broken_backed"

# Ten-position templates (beats), tried in this order: Davis and ten Brink, the iambic line and
# the reversed first foot.
TEN = ((IAMBIC, frozenset({1, 3, 5, 7, 9})), (INITIAL_INVERSION, frozenset({0, 3, 5, 7, 9})))
# Nine positions: the headless line (Davis; ten Brink), as chaucer.failures.HEADLESS_PATTERN.
HEADLESS_BEATS = frozenset({0, 2, 4, 6, 8})
# Broken-backed (Davis; ten Brink), as chaucer.failures.BROKEN_PATTERNS: the key is the number of
# syllables before the caesura, where two beats meet across a word boundary.
BROKEN_BEATS = {4: frozenset({1, 3, 4, 6, 8}), 6: frozenset({1, 3, 5, 6, 8})}
ALLOWANCES = (IAMBIC, INITIAL_INVERSION, HEADLESS, BROKEN_BACKED)

CITATIONS = {
    IAMBIC: "Davis, 'Language and Versification', Riverside Chaucer (1987); ten Brink (1901)",
    INITIAL_INVERSION: "Davis, Riverside Chaucer (1987); ten Brink (1901): the reversed first foot",
    HEADLESS: "Davis, Riverside Chaucer (1987); ten Brink (1901): the headless line",
    BROKEN_BACKED: "Davis, Riverside Chaucer (1987); ten Brink (1901): the broken-backed line",
    "feminine": "Davis, Riverside Chaucer (1987); ten Brink (1901): the feminine ending",
    "free_syllables": "Halle and Keyser, College English 28 (1966): only main stress is fixed",
}
UNCERTAIN = (
    "Davis, 'Language and Versification' (Riverside Chaucer, 1987): page numbers not checked "
    "against the printed volume",
    "ten Brink, The Language and Metre of Chaucer (1901): section numbers not checked against "
    "the printed volume",
    "Halle and Keyser, 'Chaucer and the Study of Prosody' (1966): page range not checked against "
    "the printed volume",
)


@dataclass(frozen=True)
class StressCheck:
    """The stress verdict for one line."""

    marks: tuple[str, ...]  # one of STRESSED, UNSTRESSED, FREE per counted syllable
    syllables: int
    aligned: bool  # 9, 10 or 11 syllables: a template exists to compare with
    ok: bool  # aligned and some template fits
    allowance: str | None  # the first template that fits
    feminine: bool  # the fitting template carries an eleventh, unstressed syllable
    conflicts: tuple[str, ...]  # for an aligned misfit: the conflicts under the iambic template

    def pattern(self) -> str:
        """The marks as a string: ``/`` stressed, ``x`` unstressed, ``.`` free."""
        return "".join({STRESSED: "/", UNSTRESSED: "x", FREE: "."}[m] for m in self.marks)

    def to_dict(self) -> dict[str, Any]:
        """JSON form."""
        return {
            "syllables": self.syllables,
            "pattern": self.pattern(),
            "aligned": self.aligned,
            "ok": self.ok,
            "allowance": self.allowance,
            "feminine": self.feminine,
            "conflicts": list(self.conflicts),
        }


def _ipa_syllables(ipa: str) -> list[str]:
    return [s for s in ipa.split(".") if s]


def word_marks(scan: Scansion) -> list[list[str]]:
    """For each word, the mark of every syllable the validator counts for it."""
    out: list[list[str]] = []
    for w in scan.words:
        n = w.syllables
        if n == 0:
            out.append([])
            continue
        if n == 1:
            out.append([FREE])
            continue
        sylls = _ipa_syllables(w.ipa)
        marked = [s.startswith(("ˈ", "ˌ")) for s in sylls]
        stress = marked.index(True) if any(marked) else 0
        has_e = w.final_e not in (ABSENT, ELIDED_VOWEL, ELIDED_H)
        # A sounded final -e is never the stressed syllable.
        stress = min(stress, n - 2 if has_e else n - 1)
        marks = []
        for i in range(n):
            syl = sylls[i] if i < len(sylls) else ""
            schwa = "ə" in syl or (has_e and i == n - 1)
            if i == stress:
                marks.append(STRESSED)
            elif schwa or abs(i - stress) == 1:
                marks.append(UNSTRESSED)
            else:
                marks.append(FREE)
        out.append(marks)
    return out


def _fits(flat: list[str], beats: frozenset[int]) -> bool:
    return not any(
        (m == STRESSED and i not in beats) or (m == UNSTRESSED and i in beats)
        for i, m in enumerate(flat)
    )


def _owner(scan: Scansion, per_word: list[list[str]]) -> list[str]:
    owner: list[str] = []
    for w, marks in zip(scan.words, per_word, strict=True):
        owner.extend([w.word] * len(marks))
    return owner


def _conflicts(flat: list[str], owner: list[str], beats: frozenset[int]) -> tuple[str, ...]:
    out = []
    for i, m in enumerate(flat):
        if m == STRESSED and i not in beats:
            out.append(f"stressed syllable of {owner[i]!r} at off-beat position {i + 1}")
        elif m == UNSTRESSED and i in beats:
            out.append(f"unstressed syllable of {owner[i]!r} at beat position {i + 1}")
    return tuple(out)


def check_scan(scan: Scansion) -> StressCheck:
    """Check a scanned pentameter line against the allowed stress templates."""
    per_word = word_marks(scan)
    flat = [m for marks in per_word for m in marks]
    n = len(flat)
    if n not in (9, 10, 11):
        return StressCheck(tuple(flat), n, False, False, None, False, ())
    if n == 9:
        if _fits(flat, HEADLESS_BEATS):
            return StressCheck(tuple(flat), n, True, True, HEADLESS, False, ())
        ends = []
        total = 0
        for marks in per_word:
            total += len(marks)
            ends.append(total)
        for brk, beats in BROKEN_BEATS.items():
            if brk in ends[:-1] and _fits(flat, beats):
                return StressCheck(tuple(flat), n, True, True, BROKEN_BACKED, False, ())
        conflicts = _conflicts(flat, _owner(scan, per_word), HEADLESS_BEATS)
        return StressCheck(tuple(flat), n, True, False, None, False, conflicts)
    head = flat[:10]
    feminine = n == 11
    if feminine and flat[10] == STRESSED:
        owner = _owner(scan, per_word)
        conflict = f"stressed syllable of {owner[10]!r} at the eleventh position"
        return StressCheck(tuple(flat), n, True, False, None, False, (conflict,))
    for name, beats in TEN:
        if _fits(head, beats):
            return StressCheck(tuple(flat), n, True, True, name, feminine, ())
    conflicts = _conflicts(head, _owner(scan, per_word), TEN[0][1])
    return StressCheck(tuple(flat), n, True, False, None, False, conflicts)


def check_line(text: str, lexicon: Lexicon | None = None) -> StressCheck:
    """Scan ``text`` and check its stress."""
    return check_scan(scan_line(text, lexicon))


def describe(check: StressCheck) -> str:
    """One line: the verdict and why."""
    if not check.aligned:
        return f"{check.syllables} syllables: no nine- to eleven-position template to align to"
    if check.ok:
        name = (check.allowance or "").replace("_", " ")
        return name + (" with a feminine ending" if check.feminine else "")
    return "; ".join(check.conflicts) or "no template fits"


def tally(checks: list[StressCheck]) -> dict[str, Any]:
    """Counts over checked lines: aligned, fitting, the share that fit, and each allowance."""
    aligned = sum(c.aligned for c in checks)
    fit = sum(c.ok for c in checks)
    allowances = {a: sum(1 for c in checks if c.allowance == a) for a in ALLOWANCES}
    return {
        "lines": len(checks),
        "aligned": aligned,
        "unaligned": len(checks) - aligned,
        "fit": fit,
        "fit_rate": round(fit / aligned, 4) if aligned else None,
        "feminine": sum(c.feminine for c in checks),
        "allowances": allowances,
    }
