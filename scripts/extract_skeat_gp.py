"""Extract verse lines of Group A of Skeat's Canterbury Tales text.

Input is the Project Gutenberg #22120 plain-text file (``22120-8.txt``, ISO-8859-1,
Skeat, *The Complete Works of Geoffrey Chaucer*, vol. 4, Clarendon Press, 1900).
Output is ``ref<TAB>text`` lines. Verse text is copied unchanged apart from removing the
leading indent and the printed line number at the right margin; apparatus (headings,
variant-reading notes, colophons, the Statius epigraph, page markers) is dropped. Line numbers
are counted sequentially from the section's first Group A number and checked against the
printed numbers; any disagreement aborts. Skeat's bracketed spurious lines (printed "252 b")
keep their own refs and are outside the count.

Sections (Skeat numbers Group A continuously, so refs carry his Group A line numbers):

- ``gp`` (default): The Prologue (General Prologue), refs ``GP.1``-``GP.858``;
- ``knt``: The Knight's Tale, refs ``KnT.859``-``KnT.3108``;
- ``mil``: The Miller's Prologue and Tale, refs ``MilP.3109``-``MilP.3186`` then
  ``MilT.3187``-``MilT.3854``;
- ``rv``: The Reeve's Prologue and Tale, refs ``RvP.3855``-``RvP.3920`` then
  ``RvT.3921``-``RvT.4324``;
- ``ck``: The Cook's Prologue and Tale, refs ``CkP.4325``-``CkP.4364`` then
  ``CkT.4365``-``CkT.4422`` (the tale is unfinished);
- ``ml``: Group B, the Man of Law's Introduction, Prologue, Tale and Epilogue, refs
  ``MLI.1``-``MLI.98``, ``MLP.99``-``MLP.133``, ``MLT.134``-``MLT.1162`` and
  ``MLE.1163``-``MLE.1190`` (Skeat's Group B numbers; he heads the Epilogue "The Shipman's
  Prologue"). The Prologue and Tale are rhyme royal: the script prints a ``# form:`` row naming
  them, checks each is a whole number of seven-line stanzas and, where Skeat breaks a part into
  paragraphs (the Tale; he prints the Prologue as one), that every paragraph opens exactly at a
  stanza; it aborts otherwise.

Usage: python scripts/extract_skeat_gp.py PATH/TO/22120-8.txt [gp|knt|mil|rv|ck|ml] > rows.txt
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Section:
    """A run of Group A between two headings, with its first line number and ref prefixes."""

    start: str
    end: str
    first: int
    prefix: str
    # a paragraph consisting of one of these headings switches the ref prefix from there on
    retitle: dict[str, str] = field(default_factory=dict)
    # margin numbers misprinted in the transcription, as (printed, actual) pairs; a pair is
    # accepted only on the line whose sequential count is the actual number
    misprints: frozenset[tuple[int, int]] = frozenset()
    # first lines of indented paragraphs that look like verse but are not the text (Skeat's
    # quotation of a spurious link in his apparatus); each must be found, or extraction aborts
    drop: frozenset[str] = frozenset()
    # ref prefixes in a stanzaic form, as prefix -> (form name, lines per stanza)
    stanzas: dict[str, tuple[str, int]] = field(default_factory=dict)


SECTIONS = {
    "gp": Section("GROUP A. THE PROLOGUE.", "THE KNIGHTES TALE.", 1, "GP"),
    "knt": Section(
        "THE KNIGHTES TALE.",
        "THE MILLER'S PROLOGUE.",
        859,
        "KnT",
        # "That Thebes bulte, or first the toun bigan," and "Now highte I Philostrate, noght
        # worth a myte." carry a bare "690" and "700" in the margin: Tyrwhitt's (690) and (700)
        # without their brackets (1545/1550 and 1555/1560 frame them, so they are 1548 and 1558)
        misprints=frozenset({(690, 1548), (700, 1558)}),
    ),
    "mil": Section(
        "THE MILLER'S PROLOGUE.",
        "THE REEVE'S PROLOGUE",
        3109,
        "MilP",
        {"THE MILLERES TALE.": "MilT"},
        # "And forth he gooth, Iolif and amorous," is printed 3353: it is the fifth line after
        # the printed 3350 and five before the printed 3360, so it is 3355. "And cryden 'out'
        # and 'harrow' in the strete." is printed 3835: it is two lines after the printed 3823
        # and Tyrwhitt's (640) is the line after it, so it is 3825
        frozenset({(3353, 3355), (3835, 3825)}),
    ),
    "rv": Section(
        "THE REEVE'S PROLOGUE",
        "THE COOK'S PROLOGUE.",
        3855,
        "RvP",
        {"THE REVES TALE.": "RvT"},
    ),
    "ck": Section(
        "THE COOK'S PROLOGUE.",
        "GROUP B.",
        4325,
        "CkP",
        {"THE COKES TALE.": "CkT"},
    ),
    "ml": Section(
        "GROUP B.",
        "THE SHIPMANNES TALE.",
        1,
        "MLI",
        {
            "THE PROLOGE OF THE MANNES TALE OF LAWE.": "MLP",
            "THE TALE OF THE MAN OF LAWE.": "MLT",
            "THE SHIPMAN'S PROLOGUE.": "MLE",
        },
        # the colophon note quotes the Petworth MS.'s "ill-written and spurious" Shipman's
        # prologue in full; it is apparatus, not Skeat's text
        drop=frozenset({"'Now freendes,' seide our Hoost so dere,"}),
        stanzas={"MLP": ("rhyme_royal", 7), "MLT": ("rhyme_royal", 7)},
    ),
}
PAGE_MARK = re.compile(r"^\s*\[\d+: T\. \d+-\d+\.\]\s*$")
# Verse is separated from right-margin matter by a gap of three or more spaces. The margin holds
# either a line number ("10", spurious-line "252 b", alternative "(260)"), a gloss ("KNIGHT.")
# or a note ("[T. _om._").
GAP = re.compile(r"\s{3,}")
# a row holding nothing but an indented line number (wrapped from the row above)
WRAPPED_NO = re.compile(r"^\s+\d+\s*$")
MARGIN_NO = re.compile(r"^(?P<n>\d+)(?: (?P<sfx>[a-z]))?$|^\((?P<alt>\d+)\)$")
# first words of a paragraph that is not verse: rubrics, apparatus, epigraph, ornament rows
NOT_VERSE = (
    "HERE BIGINNETH",
    "HERE ENDETH",
    "HERE IS ENDED",
    "HERE FOLWEN",
    "HEADING.",
    "QUOTATION",
    "COLOPHON",
    "*",
    "_",
    "[",
)


def extract(text: str, section: str = "gp") -> list[tuple[str, str]]:
    spec = SECTIONS[section]
    lines = text.replace("\r\n", "\n").split("\n")
    start = next(i for i, ln in enumerate(lines) if ln.rstrip() == spec.start)
    end = next(i for i in range(start + 1, len(lines)) if lines[i].strip() == spec.end)
    block = lines[start + 1 : end]
    # paragraphs separated by blank lines; a paragraph whose first line begins with a rubric
    # or a line number is apparatus, not verse
    paras: list[list[str]] = [[]]
    for ln in block:
        if ln.strip():
            paras[-1].append(ln)
        else:
            paras.append([])
    verse: list[tuple[str, str]] = []
    n = spec.first - 1
    prefix = spec.prefix
    dropped: set[str] = set()
    # per stanzaic prefix: its line count so far and the positions that open a source paragraph
    stanza_count: dict[str, int] = {}
    para_starts: dict[str, set[int]] = {}
    for para in paras:
        para = [ln for ln in para if not PAGE_MARK.match(ln)]
        if not para:
            continue
        first = para[0].strip()
        if len(para) == 1 and first in spec.retitle:
            prefix = spec.retitle[first]
            continue
        if first.startswith(NOT_VERSE) or first == first.upper():
            continue
        if re.match(r"^\d", first):
            continue
        if first in spec.drop:
            dropped.add(first)
            continue
        rows: list[tuple[str, int | None, str | None, str]] = []
        for ln in para:
            if WRAPPED_NO.match(ln) and rows:
                # a margin gloss ("AUCTOR.") pushed the line number onto a row of its own
                body, _, suffix, raw = rows[-1]
                rows[-1] = (body, int(ln.strip()), suffix, raw + "\n" + ln)
                continue
            body, *rest = GAP.split(ln.strip(), maxsplit=1)
            m = MARGIN_NO.match(rest[0].strip()) if rest else None
            printed = suffix = None
            if m and m.group("n"):
                printed, suffix = int(m.group("n")), m.group("sfx")
            rows.append((body, printed, suffix, ln))
        if prefix in spec.stanzas:
            para_starts.setdefault(prefix, set()).add(stanza_count.get(prefix, 0))
            stanza_count[prefix] = stanza_count.get(prefix, 0) + len(rows)
        for body, printed, suffix, ln in rows:
            if suffix:
                # Skeat's bracketed spurious lines (e.g. "252 b") sit outside the count
                verse.append((f"{prefix}.{printed}{suffix}", body))
                continue
            n += 1
            if (printed, n) in spec.misprints:
                printed = n
            if printed is not None and printed != n:
                raise SystemExit(f"line count {n} != printed number {printed}: {ln!r}")
            verse.append((f"{prefix}.{n}", body))
    if dropped != spec.drop:
        raise SystemExit(f"recorded non-text paragraphs not found: {sorted(spec.drop - dropped)}")
    for stanzaic, (form, size) in spec.stanzas.items():
        total = stanza_count.get(stanzaic, 0)
        if not total or total % size:
            raise SystemExit(f"{stanzaic}: {total} lines is not a whole number of {form} stanzas")
        starts = para_starts[stanzaic]
        bounds = set(range(0, total, size))
        # Skeat prints the Prologue as one paragraph; where he breaks a part into paragraphs
        # (the Tale), every break must fall on a stanza boundary and every stanza open one
        stray = sorted(starts - bounds)
        if stray:
            raise SystemExit(f"{stanzaic}: a paragraph opens inside a stanza at offset {stray[0]}")
        if starts != {0} and starts != bounds:
            missing = sorted(bounds - starts)[0]
            raise SystemExit(f"{stanzaic}: the stanza at line offset {missing} opens no paragraph")
    return verse


def form_rows(section: str) -> list[str]:
    """The ``# form:`` directive rows a corpus file for ``section`` carries, one per form."""
    by_form: dict[str, list[str]] = {}
    for prefix, (form, _size) in SECTIONS[section].stanzas.items():
        by_form.setdefault(form, []).append(prefix)
    return [f"# form: {form} {' '.join(prefixes)}" for form, prefixes in by_form.items()]


def main() -> int:
    raw = Path(sys.argv[1]).read_bytes().decode("iso-8859-1")
    section = sys.argv[2] if len(sys.argv) > 2 else "gp"
    if section not in SECTIONS:
        raise SystemExit(f"unknown section {section!r}; choose from {sorted(SECTIONS)}")
    for row in form_rows(section):
        print(row)
    for ref, body in extract(raw, section):
        print(f"{ref}\t{body}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
