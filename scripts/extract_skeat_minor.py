"""Extract Troilus and Criseyde Book I, or Chaucer's short poems, from Skeat's Complete Works.

Usage::

    python scripts/extract_skeat_minor.py 44833-8.txt tc1     # Troilus Book I (vol. 2)
    python scripts/extract_skeat_minor.py 43089-8.txt short   # the short poems (vol. 1)

Inputs are the Project Gutenberg plain-text files (ISO-8859-1) of W. W. Skeat (ed.), *The
Complete Works of Geoffrey Chaucer*, 2nd ed., Oxford: Clarendon Press: vol. 2 (*Boethius and
Troilus*, 1900; PG #44833) and vol. 1 (*Romaunt of the Rose; Minor Poems*, 1899; PG #43089).
Output is the corpus format (``# form:`` and ``# stanza:`` rows, then ``ref<TAB>text`` rows); the
descriptive header of each committed corpus file is written by hand above it.

Skeat prints the verse indented by one to four spaces (a line opening with a quotation mark
hangs one space out; a roundel's refrain is set in by two more) and his headings deeper; the
French originals beside the ABC and the Complaint of Venus are indented six spaces, and the
apparatus starts at the margin, so a verse line is a row indented one to four spaces that is not
an all-capitals heading. The printed line number at the right margin and, in Troilus, the stanza
number before the first line are removed; the text is otherwise copied unchanged (Skeat's
spelling, diaeresis, punctuation, italics marked ``_thus_`` and bracketed editorial insertions).
Every printed line number is checked against the running count, every Troilus stanza number
against the stanza count, and each poem's total and stanza shapes against :data:`POEMS`; any
disagreement aborts.

``short`` takes Skeat's Minor Poems I, II and VIII-XX: the ABC, the Complaint unto Pity, and the
thirteen short lyrics from Chaucer's Words unto Adam to the Proverbs. The long poems (III The Book
of the Duchess, IV The Complaint of Mars, V The Parliament of Fowls, VII Anelida and Arcite) are
not short poems; VI (A Complaint to his Lady) is left out because its terza rima rhymes across
stanzas and Skeat prints it imperfect, which no fixed stanza scheme can declare; XXI-XXIII are
Skeat's appendix of poems he does not hold certainly Chaucer's.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

VERSE = re.compile(r"^ {1,4}(?P<text>\S.*?)(?:\s{2,}(?P<num>\d+))?\s*$")
SEPARATOR = re.compile(r"^\s*\*(\s+\*){4}\s*$")
STANZA_NO = re.compile(r"^(?P<n>\d+)\. (?P<text>.*)$")

BALLADE = "ababbcbc"
ROYAL = "ababbcc"

# part, Skeat's heading (as it opens the row), form, stanzas as (scheme, feet) for lyric parts
POEMS: tuple[tuple[str, str, str, list[tuple[str, str]]], ...] = (
    ("ABC", "I. AN A. B. C.", "monk_stanza", [(BALLADE, "5" * 8)] * 23),
    ("Pity", "II. THE COMPLEYNTE UNTO PIT", "rhyme_royal", [(ROYAL, "5" * 7)] * 17),
    ("Adam", "VIII. CHAUCERS WORDES UNTO ADAM", "rhyme_royal", [(ROYAL, "5" * 7)]),
    ("FormAge", "IX. THE FORMER AGE.", "monk_stanza", [(BALLADE, "5" * 8)] * 8),
    (
        "Fort",
        "X. FORTUNE.",
        "lyric",
        [(BALLADE, "5" * 8)] * 9 + [("ababbab", "5" * 7)],
    ),
    ("MercB", "XI. MERCILES BEAUTE", "lyric", [("abbabababbabb", "5" * 13)] * 3),
    ("Ros", "XII. TO ROSEMOUNDE", "monk_stanza", [(BALLADE, "5" * 8)] * 3),
    ("Truth", "XIII. TRUTH.", "rhyme_royal", [(ROYAL, "5" * 7)] * 4),
    ("Gent", "XIV. GENTILESSE.", "rhyme_royal", [(ROYAL, "5" * 7)] * 3),
    ("Sted", "XV. LAK OF STEDFASTNESSE.", "rhyme_royal", [(ROYAL, "5" * 7)] * 4),
    ("Scog", "XVI. LENVOY DE CHAUCER A SCOGAN.", "rhyme_royal", [(ROYAL, "5" * 7)] * 7),
    ("Buk", "XVII. LENVOY DE CHAUCER A BUKTON.", "monk_stanza", [(BALLADE, "5" * 8)] * 4),
    (
        "Ven",
        "XVIII. THE COMPLEYNT OF VENUS.",
        "lyric",
        [("ababbccb", "5" * 8)] * 9 + [("aabaabbaab", "5" * 10)],
    ),
    (
        "Purse",
        "XIX. THE COMPLEINT OF CHAUCER TO HIS EMPTY PURSE.",
        "lyric",
        [(ROYAL, "5" * 7)] * 3 + [("aabba", "5" * 5)],
    ),
    ("Prov", "XX. Proverbs.", "lyric", [("abab", "4444")] * 2),
)
# rows indented like verse that are not verse: a subtitle and a closing rubric
NOT_VERSE = ("_Balades de visage sanz peinture._", "_Here endeth the exclamacion")
# the Minor Poems text starts after the Romaunt; the headings also occur in the contents and notes
MINOR_START = 16000

TC1_HEAD = "TROILUS AND CRISEYDE."
TC1_LINES = 1092


class ExtractError(ValueError):
    """Raised when the source does not have the expected shape."""


def _verse(rows: list[str]) -> list[str]:
    out: list[str] = []
    for row in rows:
        m = VERSE.match(row)
        if not m or row.strip() in ("<<", ">>"):
            continue
        text = m.group("text")
        if text.isupper() or text.startswith(NOT_VERSE):
            continue
        out.append(text)
        num = m.group("num")
        if num is not None and int(num) != len(out):
            raise ExtractError(f"printed line number {num} at running count {len(out)}: {text!r}")
    return out


def extract_short(raw: str) -> tuple[list[str], list[tuple[str, str]]]:
    """``(header rows, (ref, text) rows)`` for the short poems."""
    rows = raw.splitlines()
    heads: list[str] = []
    stanza_rows: list[str] = []
    body: list[tuple[str, str]] = []
    forms: dict[str, list[str]] = {}
    for part, heading, form, stanzas in POEMS:
        start = next(
            (n for n, r in enumerate(rows) if n > MINOR_START and r.startswith(heading)), None
        )
        if start is None:
            raise ExtractError(f"heading {heading!r} not found")
        end = next(n for n in range(start + 1, len(rows)) if SEPARATOR.match(rows[n]))
        lines = _verse(rows[start + 1 : end])
        if len(lines) != sum(len(s) for s, _ in stanzas):
            raise ExtractError(f"{part}: {len(lines)} lines, its stanzas need a different count")
        forms.setdefault(form, []).append(part)
        k = 0
        for scheme, feet in stanzas:
            if form == "lyric":
                stanza_rows.append(f"# stanza: {part}.{k + 1} {scheme} {feet}")
            k += len(scheme)
        body += [(f"{part}.{n}", text) for n, text in enumerate(lines, start=1)]
    for form in sorted(forms):
        heads.append(f"# form: {form} {' '.join(forms[form])}")
    return heads + stanza_rows, body


def extract_tc1(raw: str) -> tuple[list[str], list[tuple[str, str]]]:
    """``(header rows, (ref, text) rows)`` for Troilus and Criseyde Book I."""
    rows = raw.splitlines()
    start = next((n for n, r in enumerate(rows) if r.strip() == TC1_HEAD), None)
    if start is None:
        raise ExtractError(f"heading {TC1_HEAD!r} not found")
    end = next(n for n in range(start + 1, len(rows)) if rows[n].strip() == "BOOK II.")
    lines = []
    for k, text in enumerate(_verse(rows[start + 1 : end])):
        m = STANZA_NO.match(text)
        if k % 7 == 0:
            if not m or int(m.group("n")) != k // 7 + 1:
                raise ExtractError(f"line {k + 1} should open stanza {k // 7 + 1}: {text!r}")
            text = m.group("text")
        elif m:
            raise ExtractError(f"stanza number inside a stanza at line {k + 1}: {text!r}")
        lines.append(text)
    if len(lines) != TC1_LINES:
        raise ExtractError(f"Book I has {len(lines)} lines, expected {TC1_LINES}")
    return ["# form: rhyme_royal TC1"], [(f"TC1.{n}", t) for n, t in enumerate(lines, start=1)]


SECTIONS = {"tc1": extract_tc1, "short": extract_short}


def main() -> int:
    """Print one section in the corpus format."""
    if len(sys.argv) != 3 or sys.argv[2] not in SECTIONS:
        raise SystemExit(f"usage: extract_skeat_minor.py FILE {{{','.join(sorted(SECTIONS))}}}")
    raw = Path(sys.argv[1]).read_bytes().decode("iso-8859-1")
    heads, body = SECTIONS[sys.argv[2]](raw)
    for row in heads:
        print(row)
    for ref, text in body:
        print(f"{ref}\t{text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
