"""Extract the text of every Group (A to I) of Skeat's Canterbury Tales, verse and prose.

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
- ``wb``: Group D, the Wife of Bath's Prologue and Tale, refs ``WBP.1``-``WBP.856`` then
  ``WBT.857``-``WBT.1264``;
- ``fr``: the Friar's Prologue and Tale, refs ``FrP.1265``-``FrP.1298`` then
  ``FrT.1299``-``FrT.1664``;
- ``sum``: the Summoner's Prologue and Tale, refs ``SumP.1665``-``SumP.1708`` then
  ``SumT.1709``-``SumT.2294``;
- ``cl``: Group E, the Clerk's Prologue, Tale and Envoy, refs ``ClP.1``-``ClP.56``,
  ``ClT.57``-``ClT.1176`` (rhyme royal) and ``ClEnv.1177``-``ClEnv.1212`` (Lenvoy de Chaucer,
  six-line stanzas ababcb); the rejected stanza of the Host's words that Skeat's apparatus
  quotes after E.1162 is dropped, as is the gloss _Auctor_ before E.995;
- ``mer``: the Merchant's Prologue, Tale and Epilogue, refs ``MerP.1213``-``MerP.1244``,
  ``MerT.1245``-``MerT.2418`` and ``MerE.2419``-``MerE.2440``;
- ``sq``: Group F, the Squire's Prologue and Tale, refs ``SqP.1``-``SqP.8`` then
  ``SqT.9``-``SqT.672``, where the Tale breaks off (Skeat's row of points is dropped);
- ``fkl``: the Words of the Franklin to the Squire and of the Host to the Franklin, the
  Franklin's Prologue and Tale, refs ``FranW.673``-``FranW.708``, ``FranP.709``-``FranP.728``
  and ``FranT.729``-``FranT.1624``. Skeat prints the Words under the Squire's Tale, so this
  section opens at their indented rubric.

- ``phy``: Group C, the Physician's Tale, refs ``PhyT.1``-``PhyT.286``;
- ``pard``: the Words of the Host to the Physician and the Pardoner, the Pardoner's Prologue
  and Tale, refs ``PardW.287``-``PardW.328``, ``PardP.329``-``PardP.462`` and
  ``PardT.463``-``PardT.968`` (C.365 is printed "565");
- ``shp``: Group B from B.1191, the Shipman's Tale, refs ``ShipT.1191``-``ShipT.1624``;
- ``pri``: the Host's words to the Shipman and the Prioress, her Prologue and Tale, refs
  ``PriW.1625``-``PriW.1642`` then ``PrP.1643``-``PrP.1677`` and ``PrT.1678``-``PrT.1880`` (both
  rhyme royal);
- ``th``: the Prologue to Sir Thopas (rhyme royal), refs ``ThP.1881``-``ThP.1901``, and Sir Thopas,
  refs ``Thop.1902``-``Thop.2108``, in tail-rhyme: the script holds each stanza's rhyme scheme
  (:data:`THOPAS`), reads each line's feet from Skeat's indent and prints a ``# stanza:`` row per
  stanza;
- ``mel``: the Prologue to Melibee, refs ``MelP.2109``-``MelP.2156``, and the Tale of Melibee in
  prose, refs ``Mel.2157``-``Mel.3078``;
- ``mk``: the Monk's Prologue and Tale, refs ``MkP.3079``-``MkP.3180`` then
  ``MkT.3181``-``MkT.3956`` in eight-line stanzas rhyming ababbcbc (``# form: monk_stanza MkT``);
- ``npt``: the Nun's Priest's Prologue, Tale and Epilogue, refs ``NPP.3957``-``NPP.4010``,
  ``NPT.4011``-``NPT.4636`` and ``NPE.4637``-``NPE.4652`` (the spurious Doctor's Prologue Skeat's
  note quotes is dropped);
- ``sn``: Group G, the Second Nun's Prologue and Tale, refs ``SNP.1``-``SNP.119`` then
  ``SNT.120``-``SNT.553`` (both rhyme royal);
- ``cy``: the Canon's Yeoman's Prologue and Tale, refs ``CYP.554``-``CYP.719`` then
  ``CYT.720``-``CYT.1481``;
- ``mcp``: Group H, the Manciple's Prologue and Tale, refs ``McP.1``-``McP.104`` then
  ``McT.105``-``McT.362``;
- ``pars``: Group I, the Parson's Prologue, refs ``ParsP.1``-``ParsP.74``, and in prose the
  Parson's Tale, refs ``ParsT.75``-``ParsT.1080``, and the Retraction, refs
  ``Ret.1081``-``Ret.1092``.

Prose (``mel``, ``pars``): Skeat prints it flush with the margin in numbered paragraphs and ends
each numbered line with "/", printing the number after every fifth. Each row is one such line,
counted and checked against every printed number; the "/", the paragraph numbers and his page
numbers set in the text are removed. A ``# form: prose`` row declares the parts, which the corpus
tools keep but do not scan. Where the transcription loses a "/" the section records the words
either side of it (``slashes``) and the script restores it, aborting if one is not found.

Usage: python scripts/extract_skeat_gp.py PATH/TO/22120-8.txt SECTION > rows.txt
(SECTION is one of gp, knt, mil, rv, ck, ml, wb, fr, sum, cl, mer, sq, fkl, phy, pard, shp, pri,
th, mel, mk, npt, sn, cy, mcp, pars; default gp)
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
    # ref prefixes in tail-rhyme, as prefix -> the rhyme scheme of each of its stanzas in order
    # (Skeat prints each stanza as a paragraph; lengths vary with the bob lines)
    tail_rhyme: dict[str, tuple[str, ...]] = field(default_factory=dict)
    # ref prefixes in prose: Skeat ends each numbered prose line with "/" and prints its number
    # after every fifth
    prose: frozenset[str] = frozenset()
    # a prose line-end "/" the transcription lost, as the words either side of it; each must be
    # found exactly once in the section's prose, or extraction aborts
    slashes: frozenset[str] = frozenset()


# Sir Thopas, stanza by stanza as Skeat paragraphs it (B.1902-2108). Most stanzas are six lines,
# two tetrameter couplets each capped by a trimeter tail (aabaab, or aabccb when the couplets
# differ); five run to seven or ten lines with a one-foot bob that rhymes with the next tail.
# The last breaks off at "Til on a day----" when the Host stops the tale, so its last line
# rhymes with nothing. Where a tail could rhyme on -ee/-y only by eye (B.2083 "free", 2084
# "chivalry") the couplets are taken as different rhymes.
THOPAS: tuple[str, ...] = (
    *("aabaab",) * 13,
    "aabcbbc",  # B.1980: the bob "In toune" rhymes with the last tail, "doune"
    "aabaabcaac",  # B.1987
    "aabaabcddc",  # B.1997
    "aabccbdccd",  # B.2007
    "aabccb",  # B.2017
    *("aabaab",) * 4,  # B.2023-2046
    "aabccb",  # B.2047
    "aabccb",  # B.2053
    "aabaab",  # B.2059
    "aabccb",  # B.2065
    "aabccbdeed",  # B.2071: the first fit ends
    *("aabccb",) * 4,  # B.2081-2104, the second fit
    "aabc",  # B.2105: broken off
)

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
    "wb": Section(
        "GROUP D.",
        "THE FRIAR'S PROLOGUE.",
        1,
        "WBP",
        {"THE TALE OF THE WYF OF BATHE.": "WBT"},
        # Skeat's cross-reference to Tyrwhitt's numbering under the heading
        drop=frozenset({"T. 5583 sqq.; _for_ T. 5582, _see_ p. 164.)"}),
    ),
    "fr": Section(
        "THE FRIAR'S PROLOGUE.",
        "THE SOMNOUR'S PROLOGUE",
        1265,
        "FrP",
        {"THE FRERES TALE.": "FrT"},
    ),
    "sum": Section(
        "THE SOMNOUR'S PROLOGUE",
        "GROUP E",
        1665,
        "SumP",
        {"THE SOMNOURS TALE.": "SumT"},
        # "But I shall finde it in a maner glose," is printed 1930: it is the second line after
        # Tyrwhitt's (210), which frames D.1918, so it is 1920
        misprints=frozenset({(1930, 1920)}),
    ),
    "cl": Section(
        "GROUP E",
        "THE MERCHANT'S PROLOGUE.",
        1,
        "ClP",
        {"THE CLERKES TALE.": "ClT", "LENVOY DE CHAUCER.": "ClEnv"},
        # "The tyme of undern of the same day" is printed 360: it opens the stanza after the one
        # printed 255, so it is 260
        misprints=frozenset({(360, 260)}),
        # after E.1162 Skeat's note quotes the "genuine, but rejected" stanza of the Host's merry
        # words (E. Hn. Cm. Dd.) with its own numbers 1-7; it is apparatus, not his text
        drop=frozenset({"This worthy Clerk, whan ended was his tale,"}),
        # Lenvoy de Chaucer (E.1177-1212) is six stanzas of six lines rhyming ababcb
        stanzas={"ClT": ("rhyme_royal", 7), "ClEnv": ("sixain", 6)},
    ),
    "mer": Section(
        "THE MERCHANT'S PROLOGUE.",
        "GROUP F.",
        1213,
        "MerP",
        {"THE MARCHANTES TALE.": "MerT", "EPILOGUE TO THE MARCHANTES TALE.": "MerE"},
    ),
    "sq": Section(
        "GROUP F.",
        "HERE FOLWEN THE WORDES OF THE FRANKELIN TO THE SQUIER,",
        1,
        "SqP",
        {"HERE BIGINNETH THE SQUIERES TALE.": "SqT"},
        # a variant-reading note that opens "HEADING (_after_ l. 8)." rather than "HEADING."
        drop=frozenset({"HEADING (_after_ l. 8). _So_ E. Hn. Pt. Hl.   20. Hn. Pietous and Iust"}),
    ),
    "fkl": Section(
        "HERE FOLWEN THE WORDES OF THE FRANKELIN TO THE SQUIER,",
        "GROUP G.",
        673,
        "FranW",
        {"THE FRANKLIN'S PROLOGUE.": "FranP", "HERE BIGINNETH THE FRANKELEYNS TALE.": "FranT"},
    ),
    "phy": Section(
        "GROUP C.",
        "WORDS OF THE HOST.",
        1,
        "PhyT",
    ),
    "pard": Section(
        "WORDS OF THE HOST.",
        "GROUP D.",
        287,
        "PardW",
        {"THE PROLOGUE OF THE PARDONERS TALE.": "PardP", "THE PARDONERS TALE.": "PardT"},
        # "His bestes and his stoor shal multiplye." is printed 565: it is the fifth line after
        # the printed 360 and five before the printed 370, so it is 365
        misprints=frozenset({(565, 365)}),
        # Skeat's note under the Tale's heading
        # Skeat's notes under the Tale's heading and after its colophon
        drop=frozenset(
            {"(_Numbered in continuation of the preceding_.)", "(_For_ T. 12903, _see_ p. 165)."}
        ),
    ),
    "shp": Section(
        "THE SHIPMANNES TALE.",
        "THE PRIORESS'S PROLOGUE",
        1191,
        "ShipT",
    ),
    "pri": Section(
        "THE PRIORESS'S PROLOGUE",
        "PROLOGUE TO SIR THOPAS.",
        1625,
        "PriW",
        {
            "THE PROLOGE OF THE PRIORESSES TALE.": "PrP",
            "HERE BIGINNETH THE PRIORESSES TALE.": "PrT",
        },
        stanzas={"PrP": ("rhyme_royal", 7), "PrT": ("rhyme_royal", 7)},
    ),
    "th": Section(
        "PROLOGUE TO SIR THOPAS.",
        "PROLOGUE TO MELIBEUS.",
        1881,
        "ThP",
        {"HERE BIGINNETH CHAUCERS TALE OF THOPAS.": "Thop"},
        stanzas={"ThP": ("rhyme_royal", 7)},
        tail_rhyme={"Thop": THOPAS},
    ),
    "mel": Section(
        "PROLOGUE TO MELIBEUS.",
        "THE MONK'S PROLOGUE.",
        2109,
        "MelP",
        {"HERE BIGINNETH CHAUCERS TALE OF MELIBEE.": "Mel"},
        prose=frozenset({"Mel"}),
    ),
    "mk": Section(
        "THE MONK'S PROLOGUE.",
        "THE PROLOGUE OF THE NONNE PRESTES TALE.",
        3079,
        "MkP",
        {"HERE BIGINNETH THE MONKES TALE, DE CASIBUS VIRORUM ILLUSTRIUM.": "MkT"},
        # Skeat's note on where Tyrwhitt places the Nero stanzas
        drop=frozenset({"(NERO _follows in_ T.; _see_ p. 259.)"}),
        # the Monk's Tale is in eight-line stanzas rhyming ababbcbc
        stanzas={"MkT": ("monk_stanza", 8)},
    ),
    "npt": Section(
        "THE PROLOGUE OF THE NONNE PRESTES TALE.",
        "GROUP C.",
        3957,
        "NPP",
        {"THE NONNE PREESTES TALE.": "NPT", "EPILOGUE TO THE NONNE PREESTES TALE.": "NPE"},
        # after the Epilogue Skeat's note quotes Tyrwhitt's spurious Doctor's Prologue
        drop=frozenset({"'Ye, let that passen,' quod our Hoste, 'as now."}),
    ),
    "sn": Section(
        "GROUP G.",
        "THE CANON'S YEOMAN'S PROLOGUE",
        1,
        "SNP",
        {"HERE BIGINNETH THE SECONDE NONNES TALE, OF THE LYF OF SEINTE CECILE.": "SNT"},
        stanzas={"SNP": ("rhyme_royal", 7), "SNT": ("rhyme_royal", 7)},
    ),
    "cy": Section(
        "THE CANON'S YEOMAN'S PROLOGUE",
        "GROUP H",
        554,
        "CYP",
        {"THE CHANOUNS YEMANNES TALE.": "CYT"},
    ),
    "mcp": Section(
        "GROUP H",
        "GROUP I.",
        1,
        "McP",
        {"THE MAUNCIPLES TALE.": "McT"},
    ),
    "pars": Section(
        "GROUP I.",
        "HERE IS ENDED THE BOOK OF THE TALES OF CAUNTERBURY, COMPILED BY GEFFREY",
        1,
        "ParsP",
        {
            "HERE BIGINNETH THE PERSONES TALE.": "ParsT",
            "HERE TAKETH THE MAKERE OF THIS BOOK HIS LEVE.": "Ret",
        },
        prose=frozenset({"ParsT", "Ret"}),
        slashes=frozenset(
            {
                # I.339 ends at "to sinne." (the printed /340 is the fourth "/" after /336)
                "moeved in his flesh to sinne.|And this thing may nat faille",
                # I.951 ends at "the fyr." (the printed /955 is the fourth "/" after /950)
                "beste remedie is to withdrawe the fyr.|Slepinge longe in greet quiete",
                # I.1066 ends at "to shrifte." (the printed /1070 is the fourth "/" after /1065)
                "y-nough to come to shrifte.|Another is, surquidrie",
            }
        ),
    ),
}
PAGE_MARK = re.compile(r"^\s*\[\d+: T\. \d+-\d+\.\]\s*$")
# Verse is separated from right-margin matter by a gap of three or more spaces. The margin holds
# either a line number ("10", spurious-line "252 b", alternative "(260)"), a gloss ("KNIGHT.")
# or a note ("[T. _om._").
GAP = re.compile(r"\s{3,}")
# a margin gloss Skeat prints at the head of a verse line, in italics (E.995 "_Auctor_.")
LEAD_GLOSS = re.compile(r"^(\s*)_Auctor_\.\s+")
# a row of spaced points marking where the text breaks off
ELLIPSIS = re.compile(r"^\s*\.(?:\s+\.)+\s*$")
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
    "HEADING:",
    "HEADING;",
    "NOTE.",
    "QUOTATION",
    "COLOPHON",
    "*",
    "_",
    "[",
)


# Skeat's page numbers inside a prose paragraph ("For [200] sothe") or before its first word
INLINE_PAGE = re.compile(r"\[\d+\]\s*")
# a prose paragraph's number ("§ 1.")
SECTION_NO = re.compile(r"^\u00a7\s*\d+\.\s*")
# the end of a numbered prose line: "/" and, after every fifth, its number
PROSE_END = re.compile(r"/(\d*)")


def extract(text: str, section: str = "gp") -> list[tuple[str, str]]:
    """The section's text as ``(ref, text)`` rows, verse and prose, in order."""
    return _extract(text, section)[0]


def stanza_rows(text: str, section: str) -> list[str]:
    """The ``# stanza:`` rows for the section's tail-rhyme stanzas: first ref, scheme, feet."""
    return [f"# stanza: {ref} {scheme} {feet}" for ref, scheme, feet in _extract(text, section)[1]]


def _feet(raw: str) -> int:
    """Feet of a tail-rhyme line from Skeat's indent: tetrameter at the margin, the trimeter
    tail indented a little further, the one-foot bob far in."""
    indent = len(raw) - len(raw.lstrip(" "))
    if indent >= 10:
        return 1
    return 3 if indent >= 4 else 4


def _prose(
    para: list[str], n: int, prefix: str, slashes: frozenset[str], found: set[str]
) -> tuple[list[tuple[str, str]], int]:
    """Split a prose paragraph into Skeat's numbered lines, checking his printed numbers."""
    joined = " ".join(INLINE_PAGE.sub("", ln.strip()) for ln in para if not PAGE_MARK.match(ln))
    joined = SECTION_NO.sub("", joined.strip())
    for gap in slashes:
        # "A B|C D" marks a lost "/" between "A B" and "C D"
        words = gap.replace("|", " ")
        if words in joined:
            if gap in found or joined.count(words) != 1:
                raise SystemExit(f"{prefix}: lost line-end {gap!r} found more than once")
            found.add(gap)
            joined = joined.replace(words, gap.replace("|", " / "))
    rows: list[tuple[str, str]] = []
    pos = 0
    for m in PROSE_END.finditer(joined):
        body = re.sub(r"\s+", " ", joined[pos : m.start()]).strip()
        pos = m.end()
        if not body:
            raise SystemExit(f"{prefix}: empty prose line after {n}: {joined[:60]!r}")
        n += 1
        if m.group(1) and int(m.group(1)) != n:
            raise SystemExit(f"prose line count {n} != printed number {m.group(1)}: {body!r}")
        rows.append((f"{prefix}.{n}", body))
    if joined[pos:].strip():
        raise SystemExit(f"{prefix}: prose paragraph does not end at a '/': {joined[pos:]!r}")
    return rows, n


def _extract(text: str, section: str) -> tuple[list[tuple[str, str]], list[tuple[str, str, str]]]:
    spec = SECTIONS[section]
    lines = text.replace("\r\n", "\n").split("\n")
    # a section opens at a heading flush with the margin; failing that, at an indented rubric
    # (the Franklin's opens at the Words before his Prologue, inside Skeat's Squire's Tale)
    start = next(
        (i for i, ln in enumerate(lines) if ln.rstrip() == spec.start),
        None,
    )
    if start is None:
        start = next(i for i, ln in enumerate(lines) if ln.strip() == spec.start)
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
    # tail-rhyme stanzas found: (first ref, scheme, feet)
    tails: list[tuple[str, str, str]] = []
    tail_seen: dict[str, int] = {}
    slashes_found: set[str] = set()
    for para in paras:
        para = [ln for ln in para if not PAGE_MARK.match(ln)]
        if not para:
            continue
        # the gloss is not part of the line, like the glosses in the right margin
        para[0] = LEAD_GLOSS.sub(r"\1", para[0])
        first = para[0].strip()
        # a page number before a rubric ("[644] HERE TAKETH ...") is not part of it
        heading = INLINE_PAGE.sub("", first) if first.startswith("[") else first
        if len(para) == 1 and heading in spec.retitle:
            prefix = spec.retitle[heading]
            continue
        if prefix in spec.prose:
            # Skeat prints prose flush with the margin, sometimes after a page number; an
            # indented paragraph is apparatus, and rubrics and Latin headings are not the text
            if para[0].startswith(" ") or heading.startswith(NOT_VERSE) or heading.isupper():
                continue
            rows_p, n = _prose(para, n, prefix, spec.slashes, slashes_found)
            verse.extend(rows_p)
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
            if ELLIPSIS.match(ln):
                # Skeat's row of points where the Squire's Tale breaks off after F.672
                continue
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
        if prefix in spec.tail_rhyme:
            k = tail_seen.get(prefix, 0)
            tail_seen[prefix] = k + 1
            schemes = spec.tail_rhyme[prefix]
            if k >= len(schemes):
                raise SystemExit(f"{prefix}: more stanzas than the {len(schemes)} schemes given")
            if len(schemes[k]) != len(rows):
                raise SystemExit(
                    f"{prefix}: stanza {k + 1} has {len(rows)} lines, scheme {schemes[k]!r}"
                )
            feet = "".join(str(_feet(raw.split("\n")[0])) for *_, raw in rows)
            tails.append((f"{prefix}.{n + 1}", schemes[k], feet))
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
    for stanzaic, schemes in spec.tail_rhyme.items():
        if tail_seen.get(stanzaic, 0) != len(schemes):
            raise SystemExit(
                f"{stanzaic}: {tail_seen.get(stanzaic, 0)} stanzas, {len(schemes)} schemes given"
            )
    if slashes_found != spec.slashes:
        raise SystemExit(f"lost line-ends not found: {sorted(spec.slashes - slashes_found)}")
    for prose in spec.prose:
        if not any(ref.startswith(f"{prose}.") for ref, _ in verse):
            raise SystemExit(f"{prose}: no prose lines found")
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
    return verse, tails


def form_rows(section: str) -> list[str]:
    """The ``# form:`` directive rows a corpus file for ``section`` carries, one per form."""
    spec = SECTIONS[section]
    by_form: dict[str, list[str]] = {}
    for prefix, (form, _size) in spec.stanzas.items():
        by_form.setdefault(form, []).append(prefix)
    for prefix in spec.tail_rhyme:
        by_form.setdefault("tail_rhyme", []).append(prefix)
    for prefix in sorted(spec.prose):
        by_form.setdefault("prose", []).append(prefix)
    return [f"# form: {form} {' '.join(prefixes)}" for form, prefixes in by_form.items()]


def main() -> int:
    raw = Path(sys.argv[1]).read_bytes().decode("iso-8859-1")
    section = sys.argv[2] if len(sys.argv) > 2 else "gp"
    if section not in SECTIONS:
        raise SystemExit(f"unknown section {section!r}; choose from {sorted(SECTIONS)}")
    for row in form_rows(section):
        print(row)
    for row in stanza_rows(raw, section):
        print(row)
    for ref, body in extract(raw, section):
        print(f"{ref}\t{body}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
