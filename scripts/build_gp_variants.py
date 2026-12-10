"""Build ``src/chaucer/data/variants.json`` from hand-chosen units, verifying every quote.

Usage::

    python scripts/build_gp_variants.py VOL4 VOL5 RIVERSIDE CORPUS OUT

* ``VOL4``: Skeat vol. 4 (Project Gutenberg #22120, ``22120-8.txt``) converted to UTF-8;
* ``VOL5``: Skeat vol. 5 (Project Gutenberg #43016, ``43016-8.txt``) converted to UTF-8;
* ``RIVERSIDE``: the archived Harvard General Prologue page as downloaded (the pin is the
  SHA-256 of its bytes); the script renders it to ``<line number><two or more spaces><text>``
  rows itself (:func:`riverside_rows`), and any Riverside reading not found in its row aborts;
* ``CORPUS``: ``corpus/chaucer_gp_skeat.txt``;
* ``OUT``: the JSON file to write.

The pinned URLs and SHA-256 checksums of the three sources are in the ``sources`` block below
(and so in the output). Every textual footnote and note quoted must occur verbatim (whitespace
squashed) in the Skeat text, every Skeat lemma in the corpus line, and every Riverside reading
in the Riverside line; any miss aborts. A lemma that occurs more than once in its line may not
be marked ``high``.
"""

import contextlib
import hashlib
import html
import json
import re
import sys
from pathlib import Path

# (role, pinned SHA-256, encoding of the pinned file), in the order of the command's arguments.
# A sequence, not a dict keyed on the path, so each role is checked against its own pin even when
# two arguments name one file.
PINS = [
    (
        "Skeat vol. 4",
        "2506000b31a78ae72dd9d1dd755fb3f305c42516b293960c222ad78509fc00db",
        "iso-8859-1",
    ),
    (
        "Skeat vol. 5",
        "2469b5084c3026a8671b6406ba43f4540968cfc77def19aefe0395aa41746bab",
        "iso-8859-1",
    ),
    ("Riverside", "41e44d0b84c6a74162f5dbf1f1fa440909762830e9bc67f68d4fcda2d2e2e774", "utf-8"),
]

# Keep three positional entries so each source role retains an independent checksum contract.
EXPECTED = (PINS[0], PINS[1], PINS[2])


def decode_source(raw):
    """Decode a UTF-8 conversion or its pinned ISO-8859-1 original."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("iso-8859-1")


def verified_text(role, path, expected, encoding):
    """The text of ``path`` if it is the pinned file or its lossless UTF-8 conversion."""
    with open(path, "rb") as source:
        raw = source.read()
    if hashlib.sha256(raw).hexdigest() == expected:
        return raw.decode(encoding)
    # The two Gutenberg inputs are ISO-8859-1 files, documented as converted to UTF-8: recreate
    # the archived bytes from the conversion and check those against the pin.
    if encoding != "utf-8":
        with contextlib.suppress(UnicodeDecodeError, UnicodeEncodeError):
            text = raw.decode("utf-8")
            if hashlib.sha256(text.encode(encoding)).hexdigest() == expected:
                return text
    raise SystemExit(f"{path}: SHA-256 does not match the pinned {role} source ({expected})")


_BREAK = re.compile(r"<br\s*/?>|</(?:p|tr|div|li|h\d)\s*>", re.I)
_CELL = re.compile(r"</t[dh]\s*>", re.I)
_TAG = re.compile(r"<[^>]*>")


def riverside_rows(page):
    """``{line number: text}`` from the archived page: block ends and line breaks become new
    lines, table cells are separated by two spaces, other tags are dropped and entities decoded;
    a row reading ``<number><two or more spaces><text>`` is a verse line (the first wins)."""
    text = _CELL.sub("  ", _BREAK.sub("\n", page))
    text = html.unescape(_TAG.sub("", text)).replace("\xa0", " ")
    rows = {}
    for row in text.splitlines():
        m = re.match(r"^\s*(\d+)\s{2,}(\S.*?)\s*$", row)
        if m and int(m.group(1)) not in rows:
            rows[int(m.group(1))] = m.group(2)
    return rows


def squash(s):
    return re.sub(r"\s+", " ", s)


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def R(text, *w, kind="reading"):
    return {"kind": kind, "text": text, "witnesses": list(w)}


UNITS = [
    (
        1,
        "his",
        "his",
        "1. E. hise; _rest_ his.",
        [R("hise", "E"), R("his", "rest")],
        "high",
        "Inflexional spelling only: Ellesmere writes hise; Skeat prints his with the other manuscripts.",
        False,
        None,
    ),
    (
        8,
        "halfe",
        "half",
        "8. Hl. halfe; _rest_ half.",
        [R("halfe", "Hl"), R("half", "rest")],
        "high",
        "Skeat departs from Ellesmere for grammar and metre; his Introduction says the form appears in Hl. only among the seven MSS. Riverside prints half.",
        False,
        (
            "note to A. 8",
            "The difficulty here really resides in the expression 'his halfe cours,' which means what it says, viz. 'his half-course,' and not, as Tyrwhitt unfortunately supposed, 'half his course.'",
        ),
    ),
    (
        23,
        "was",
        "was",
        "23. E. were; _rest_ was.",
        [R("were", "E"), R("was", "rest")],
        "high",
        "Skeat and Riverside both print was against Ellesmere's were.",
        False,
        None,
    ),
    (
        49,
        "as hethenesse",
        "as in hethenesse",
        "49. Hn. Hl. as; _rest_ as in.",
        [R("as", "Hn", "Hl"), R("as in", "rest")],
        "high",
        "Skeat follows Hengwrt and Harley 7334; Riverside prints as in with the rest.",
        False,
        None,
    ),
    (
        60,
        "aryve",
        "armee",
        "60. Hl. ariue; Cm. aryue; E. Hn. armee; Cp. Ln. arme.",
        [R("ariue", "Hl"), R("aryue", "Cm"), R("armee", "E", "Hn"), R("arme", "Cp", "Ln")],
        "high",
        "A substantive crux: Skeat prints aryve ('arrival, disembarkation') with Harley 7334 and Cambridge Gg. 4. 27; Riverside prints armee with Ellesmere and Hengwrt.",
        False,
        (
            "note to A. 60",
            "_aryve_, arrival or disembarkation of troops, as in the Harleian and Cambridge MSS. Many MSS. have _armee_, army, which gives no good sense, and probably arose from misreading the spelling _ariue_ as _arme_.",
        ),
    ),
    (
        68,
        "were",
        "were",
        "68. E. Hn. Cm. were; _rest_ was.",
        [R("were", "E", "Hn", "Cm"), R("was", "rest")],
        "high",
        "Skeat and Riverside both print were.",
        False,
        None,
    ),
    (
        84,
        "greet of strengthe",
        "of greet strengthe",
        "E. Hn. of greet; Cm. of gret; _rest_ gret of.",
        [R("of greet", "E", "Hn"), R("of gret", "Cm"), R("gret of", "rest")],
        "medium",
        "Word-order variant. The footnote gives only the two words in question; that the phrase reads 'of greet strengthe' in E. Hn. is read off Riverside's line and Skeat's lemma, not quoted from the footnote.",
        False,
        None,
    ),
    (
        92,
        "is",
        "is",
        "E. in; _rest_ is.",
        [R("in", "E"), R("is", "rest")],
        "high",
        "Skeat and Riverside print as is the month against Ellesmere's as in the month.",
        False,
        None,
    ),
    (
        98,
        "sleep",
        "sleep",
        "98. Hl. Cp. sleep; _rest_ slepte.",
        [R("sleep", "Hl", "Cp"), R("slepte", "rest")],
        "high",
        "Skeat and Riverside print the strong preterite sleep, which Skeat reports from Harley 7334 and Corpus only.",
        False,
        None,
    ),
    (
        134,
        "was",
        "ther was",
        "134. Hl. was; _rest_ ther was.",
        [R("was", "Hl"), R("ther was", "rest")],
        "high",
        "Skeat follows Harley 7334 alone; Riverside prints ther was with the rest.",
        False,
        None,
    ),
    (
        148,
        "weep",
        "wepte",
        "148. Ln. wepped; _rest_ wepte; _read_ weep; _cf_. l. 2878.",
        [R("wepped", "Ln"), R("wepte", "rest")],
        "high",
        "Skeat emends against every collated manuscript to the strong preterite weep, citing A 2878; Riverside prints wepte.",
        True,
        ("note to A. 148", "_weep_, wept; A. S. _w[=e]op_."),
    ),
    (
        148,
        "oon",
        "oon",
        "E. any; _rest_ oon, on, one.",
        [R("any", "E"), R("oon", "rest"), R("on", "rest"), R("one", "rest")],
        "high",
        "Skeat and Riverside print oon against Ellesmere's any; the footnote lists three spellings for the rest without assigning them.",
        False,
        None,
    ),
    (
        179,
        "cloisterlees",
        "recchelees",
        "179. Hl. cloysterles; E. Hn. recchelees; Cp. Pt. Ln. recheles; Cm. rekeles (Ten Brink _proposes_ recetlees).",
        [
            R("cloysterles", "Hl"),
            R("recchelees", "E", "Hn"),
            R("recheles", "Cp", "Pt", "Ln"),
            R("rekeles", "Cm"),
        ],
        "high",
        "A substantive crux: Skeat prints cloisterlees from Harley 7334 alone; Riverside prints recchelees with Ellesmere and Hengwrt. Ten Brink's recetlees, reported in the same footnote, is a conjecture, not a manuscript reading, and is not recorded as one.",
        False,
        (
            "note to A. 179",
            "_recchelees_ (in MS. E.) means careless, regardless of rule; but 'a careless monk' is not necessarily 'a monk out of his cloister.' But the reading _cloisterless_ (in MS. Harl.) solves the difficulty;",
        ),
    ),
    (
        188,
        "his swink",
        "his swynk",
        "188. E. his owene; _rest om._ owene.",
        [R("his owene", "E"), R("owene", "rest", kind="omission")],
        "high",
        "Ellesmere alone adds owene; Skeat and Riverside omit it.",
        False,
        None,
    ),
    (
        199,
        "he",
        "he",
        "199. E. it; _rest_ he.",
        [R("it", "E"), R("he", "rest")],
        "high",
        "Skeat and Riverside print as he against Ellesmere's as it.",
        False,
        None,
    ),
    (
        215,
        "Ful",
        "Ful",
        "215. E. And; _rest_ Ful.",
        [R("And", "E"), R("Ful", "rest")],
        "high",
        "Skeat and Riverside print Ful against Ellesmere.",
        False,
        None,
    ),
    (
        234,
        "faire",
        "faire",
        "234. E. yonge; _rest_ faire.",
        [R("yonge", "E"), R("faire", "rest")],
        "high",
        "Skeat and Riverside print faire wyves against Ellesmere's yonge.",
        False,
        None,
    ),
    (
        240,
        "every",
        "every",
        "240. E. al the; _rest_ euery.",
        [R("al the", "E"), R("euery", "rest")],
        "high",
        "Skeat and Riverside print every against Ellesmere's al the.",
        False,
        None,
    ),
    (
        287,
        "As",
        "As",
        "287. E. And; Hl. Al so; _rest_ As.",
        [R("And", "E"), R("Al so", "Hl"), R("As", "rest")],
        "medium",
        "Skeat and Riverside print As. The line has two instances of as; the footnote means the first, which is inferred from its capital in the footnote and from sense.",
        False,
        None,
    ),
    (
        300,
        "On",
        "On",
        "300. E. Hl. his; _rest_ on.",
        [R("his", "E", "Hl"), R("on", "rest")],
        "medium",
        "Skeat and Riverside print On bokes. The line has two instances of on; that the footnote means the first (E. Hl. 'his bokes') is inferred from sense.",
        False,
        None,
    ),
    (
        332,
        "berd",
        "berd",
        "332. E. heed; _ rest_ berd, berde.",
        [R("heed", "E"), R("berd", "rest"), R("berde", "rest")],
        "high",
        "Skeat and Riverside print berd against Ellesmere's heed.",
        False,
        None,
    ),
    (
        332,
        "the dayesye",
        "the dayesye",
        "E. a; _rest_ the.",
        [R("a", "E"), R("the", "rest")],
        "high",
        "The line has one the; Skeat and Riverside print it against Ellesmere's a.",
        False,
        None,
    ),
    (
        340,
        "he was",
        "he was",
        "340. E. was he; _rest_ he was.",
        [R("was he", "E"), R("he was", "rest")],
        "high",
        "Word order; Skeat and Riverside print he was.",
        False,
        None,
    ),
    (
        342,
        "no-wher",
        "nowher",
        "342. Hl. Pt. nowher; Cm. nower: _rest_ neuere; _cf_. l. 360.",
        [R("nowher", "Hl", "Pt"), R("nower", "Cm"), R("neuere", "rest")],
        "high",
        "Skeat and Riverside print nowher with Harley 7334, Petworth and Cambridge Gg. 4. 27 against the rest.",
        False,
        None,
    ),
    (
        363,
        "Were with us eek, clothed in o liveree",
        "And they were clothed alle in o lyveree",
        "363. _So_ Hl.; _rest_ And they were clothed alle.",
        [R("Were with us eek, clothed", "Hl"), R("And they were clothed alle", "rest")],
        "medium",
        "Skeat prints the line as in Harley 7334; Riverside prints the reading of the rest. The footnote quotes only the opening words of the rest's line; the Harley reading here is Skeat's printed text, not Harley's own spelling.",
        False,
        None,
    ),
    (
        415,
        "a ful greet del",
        "a ful greet deel",
        "415. Hl. wondurly wel; _rest_ a ful greet deel (del).",
        [R("wondurly wel", "Hl"), R("a ful greet deel", "rest"), R("a ful greet del", "rest")],
        "high",
        "Skeat and Riverside print the reading of the rest against Harley 7334.",
        False,
        None,
    ),
    (
        612,
        "cote",
        "cote",
        "E. gowne; _rest_ cote.",
        [R("gowne", "E"), R("cote", "rest")],
        "high",
        "Skeat and Riverside print cote against Ellesmere's gowne. The same footnote's 'E. _om._ and.' is not recorded, because the line has three instances of and.",
        False,
        None,
    ),
    (
        613,
        "lerned hadde",
        "hadde lerned",
        "613. _So_ Hn. Hl.; E. _and rest_ hadde lerned.",
        [R("lerned hadde", "Hn", "Hl"), R("hadde lerned", "E", "rest")],
        "high",
        "Word order: Skeat follows Hengwrt and Harley 7334; Riverside prints hadde lerned with Ellesmere.",
        False,
        None,
    ),
    (
        669,
        "rood",
        "rood",
        "669. E. was; _rest_ rood, rode.",
        [R("was", "E"), R("rood", "rest"), R("rode", "rest")],
        "high",
        "Skeat and Riverside print rood against Ellesmere's was.",
        False,
        None,
    ),
    (
        715,
        "shortly",
        "soothly",
        "715. E. Hl. shortly; _rest_ soothly.",
        [R("shortly", "E", "Hl"), R("soothly", "rest")],
        "high",
        "Skeat prints shortly with Ellesmere and Harley 7334; Riverside prints soothly with the rest.",
        False,
        None,
    ),
    (
        782,
        "But",
        "But",
        "782. E. But if; _rest_ But.",
        [R("But if", "E"), R("But", "rest")],
        "high",
        "Skeat and Riverside print But against Ellesmere's But if.",
        False,
        None,
    ),
    (
        803,
        "my-selven gladly",
        "myselven goodly",
        "803. Hl. my seluen gladly; E. my self goodly.",
        [R("my seluen gladly", "Hl"), R("my self goodly", "E")],
        "high",
        "Skeat prints Harley 7334's gladly; Riverside prints goodly with Ellesmere. Skeat does not report the other manuscripts here.",
        False,
        None,
    ),
]

# A second, independently checked set.  Unlike UNITS (Skeat's apparatus), these readings are
# quoted from Furnivall's diplomatic prints of the two witnesses.  The packaged transcriptions
# retain those lines verbatim and name the pinned scans in their headers.
# Fields: line, lemma, E reading, Hn reading (None: Hn lacks the lemma), E line, Hn line.
FURNIVALL_UNITS = [
    (
        822,
        "bigan to",
        "gan for to",
        "bigan to",
        "Amorwe / whan þat day / gan for to sprynge",
        "A morwe / whan þat day bigan to sprynge",
    ),
    (
        824,
        "togidre",
        "togidre",
        "togydres",
        "And gadrede vs togidre / alle in a flok",
        "And gadred vs / togydres in a flok",
    ),
    (
        824,
        "alle",
        "alle",
        None,
        "And gadrede vs togidre / alle in a flok",
        "And gadred vs / togydres in a flok",
    ),
    (
        828,
        "Lordinges",
        "lordynges",
        "lordes",
        "And seyde lordynges / herkneth if yow leste",
        "And seyde / lordes / herkneth if yow leste",
    ),
    (
        850,
        "so",
        "so",
        None,
        "An whan this goode man / saugh þat it was so",
        "And whan this goode man / sawgh þat it was",
    ),
    (
        854,
        "a goddes name",
        "a goddes name",
        "in goddes name",
        "What welcome be the cut / a goddes name",
        "What wel come be the Cut in goddes name",
    ),
    (
        858,
        "in this manere",
        "in this manere",
        "as ye may heere",
        "His tale anon / and seyde in this manere",
        "His tale anoon / and seyde as ye may heere",
    ),
]

FURNIVALL = {
    "E": Path(__file__).parents[1] / "src/chaucer/data/witnesses/gp_ellesmere.tsv",
    "Hn": Path(__file__).parents[1] / "src/chaucer/data/witnesses/gp_hengwrt.tsv",
}


def has_phrase(line, phrase):
    """Whether ``phrase`` stands in ``line`` as whole words (virgules ignored)."""
    words = " ".join(line.replace("/", " ").split())
    return re.search(rf"(?<![\w-]){re.escape(phrase)}(?![\w-])", words, re.I) is not None


def main(argv):
    vol4, vol5, riv, corpus_path, out = argv
    v4_text, v5_text, riv_text = (
        verified_text(role, path, digest, encoding)
        for (role, digest, encoding), path in zip(PINS, (vol4, vol5, riv), strict=True)
    )
    V4 = squash(v4_text)
    V5 = squash(v5_text)
    RIV = riverside_rows(riv_text)
    CORPUS = {}
    for row in read(corpus_path).splitlines():
        if row.startswith("#") or "\t" not in row:
            continue
        ref, text = row.split("\t", 1)
        CORPUS[ref] = text

    entries = []
    for n, lemma, riv_read, foot, readings, conf, note, emend, v5 in UNITS:
        ref = f"GP.{n}"
        line = CORPUS[ref]
        hits = len(re.findall(rf"(?<![\w-]){re.escape(lemma)}(?![\w-])", line, re.I))
        assert hits >= 1, (ref, lemma, line)
        if hits > 1:
            assert conf != "high", (ref, lemma, "ambiguous lemma must not be high")
        assert squash(foot) in V4, (ref, foot)
        rline = RIV[n]
        assert re.search(rf"(?<![\w-]){re.escape(riv_read)}(?![\w-])", rline, re.I), (
            ref,
            riv_read,
            rline,
        )
        slug = re.sub(r"[^a-z]+", "-", lemma.lower()).strip("-")
        entry = {
            "id": f"{ref}-{slug}",
            "ref": ref,
            "lemma": lemma,
            "readings": readings,
            "editions": [
                {
                    "witness": "Skeat",
                    "reading": lemma,
                    "line": line,
                    "emendation": emend,
                    "source_id": "skeat-1900-text",
                    "locator": f"A {n}",
                },
                {
                    "witness": "Riverside",
                    "reading": riv_read,
                    "line": rline,
                    "emendation": False,
                    "source_id": "riverside-1987-via-harvard",
                    "locator": f"Fragment I, General Prologue, l. {n}",
                },
            ],
            "evidence": [
                {
                    "source_id": "skeat-1900-text",
                    "locator": f"textual footnote to A {n}",
                    "quote": foot,
                }
            ],
            "confidence": conf,
            "note": note,
        }
        if v5:
            assert squash(v5[1]) in V5, (ref, v5)
            entry["evidence"].append(
                {"source_id": "skeat-1900-notes", "locator": v5[0], "quote": v5[1]}
            )
        if n == 8:
            q = (
                "Thus, in A 8, the grammar and scansion require _half-e_, not _half_; though, curiously "
                "enough, this correct form appears in Hl. only, among all the seven MSS."
            )
            assert q in V4
            entry["evidence"].append(
                {
                    "source_id": "skeat-1900-text",
                    "locator": "Introduction, § 4, p. xviii",
                    "quote": q,
                }
            )
        entries.append(entry)

    witness_text = {sig: read(path) for sig, path in FURNIVALL.items()}
    for n, lemma, e_reading, hn_reading, e_line, hn_line in FURNIVALL_UNITS:
        ref = f"GP.{n}"
        line = CORPUS[ref]
        assert lemma.lower() in line.lower(), (ref, lemma, line)
        assert f"{ref}\t{e_line}" in witness_text["E"], (ref, "E", e_line)
        assert f"{ref}\t{hn_line}" in witness_text["Hn"], (ref, "Hn", hn_line)
        slug = re.sub(r"[^a-z]+", "-", lemma.lower()).strip("-")
        readings = [R(e_reading, "E")]
        assert has_phrase(e_line, e_reading), (ref, "E", e_reading, e_line)
        if hn_reading is None:
            assert not has_phrase(hn_line, lemma), (ref, "Hn is said to omit", lemma, hn_line)
            readings.append(R(lemma, "Hn", kind="omission"))
        else:
            assert has_phrase(hn_line, hn_reading), (ref, "Hn", hn_reading, hn_line)
            readings.append(R(hn_reading, "Hn"))
        entries.append(
            {
                "id": f"{ref}-{slug}",
                "ref": ref,
                "lemma": lemma,
                "readings": readings,
                "editions": [
                    {
                        "witness": "Skeat",
                        "reading": lemma,
                        "line": line,
                        "emendation": False,
                        "source_id": "skeat-1900-text",
                        "locator": f"A {n}",
                    }
                ],
                "evidence": [
                    {
                        "source_id": "furnivall-ellesmere-1868",
                        "locator": f"General Prologue, Six-Text line A {n}",
                        "quote": e_line,
                    },
                    {
                        "source_id": "furnivall-hengwrt-1868",
                        "locator": f"General Prologue, Six-Text line A {n}",
                        "quote": hn_line,
                    },
                ],
                "confidence": "high",
                "note": "Read directly in both pinned Furnivall witness prints; no reading is inferred from another edition.",
            }
        )

    data = {
        "schema": "chaucer.variants/1",
        "corpus_id": "chaucer-gp-skeat",
        "corpus_edition": "Skeat",
        "confidence_levels": {
            "high": "Every reading, witness and edition line is quoted verbatim from a pinned, checksummed copy of the cited source, and the footnote's scope in the line is unambiguous.",
            "medium": "Every reading is quoted verbatim, but tying the footnote to one word or phrase of the line takes an inference, which the entry's note states.",
            "low": "The report rests on a secondary statement or on an inference about what a witness reads. No packaged entry is low; the level exists so contributed entries can be marked honestly.",
        },
        "sources": [
            {
                "id": "skeat-1900-text",
                "citation": "W. W. Skeat (ed.), The Complete Works of Geoffrey Chaucer, vol. 4, The Canterbury Tales: Text, 2nd ed., Oxford: Clarendon Press, 1900: text, textual footnotes, and Introduction § 4. Read from Project Gutenberg #22120 via GITenberg, file 22120-8.txt (ISO-8859-1) at commit 1e7f4c2ef672531d0676159202f2f9e2520e174c, retrieved 2026-12-01. Quotes keep the transcription's markup: _x_ is italic.",
                "url": "https://github.com/GITenberg/Chaucer-s-Works-Volume-4--of-7----The-Canterbury-Tales_22120",
                "sha256": "2506000b31a78ae72dd9d1dd755fb3f305c42516b293960c222ad78509fc00db",
            },
            {
                "id": "skeat-1900-notes",
                "citation": "W. W. Skeat (ed.), The Complete Works of Geoffrey Chaucer, vol. 5, Notes to the Canterbury Tales, 2nd ed., Oxford: Clarendon Press, 1900. Read from Project Gutenberg #43016 via GITenberg, file 43016-8.txt (ISO-8859-1) at commit f26c9e1470597a788ea77a3cd0d0cd1a5becdbb5, retrieved 2026-12-01. Quotes keep the transcription's markup.",
                "url": "https://github.com/GITenberg/Chaucer-s-Works-Volume-5--of-7----Notes-to-the-Canterbury-Tales_43016",
                "sha256": "2469b5084c3026a8671b6406ba43f4540968cfc77def19aefe0395aa41746bab",
            },
            {
                "id": "riverside-1987-via-harvard",
                "citation": "Larry D. Benson (gen. ed.), The Riverside Chaucer, 3rd ed., Boston: Houghton Mifflin, 1987, General Prologue (Fragment I). Read from Harvard's Geoffrey Chaucer Website, page '1.1 General Prologue', which states 'The Middle English text is from Larry D. Benson., Gen. ed., The Riverside Chaucer, Houghton-Mifflin Company'; Internet Archive capture 20241231204147, retrieved 2026-12-01. Not collated against the printed volume.",
                "url": "https://web.archive.org/web/20241231204147/https://chaucer.fas.harvard.edu/pages/general-prologue-0",
                "sha256": "41e44d0b84c6a74162f5dbf1f1fa440909762830e9bc67f68d4fcda2d2e2e774",
            },
            {
                "id": "furnivall-ellesmere-1868",
                "citation": "F. J. Furnivall (ed.), The Ellesmere MS. of Chaucer's Canterbury Tales, Part I, Chaucer Society, First Series (London: N. Trübner, 1868), General Prologue, Six-Text lines A 1-858. Read in the pinned Internet Archive scan named in src/chaucer/data/witnesses/gp_ellesmere.tsv.",
                "url": "https://archive.org/details/india.history.resource.106881",
                "sha256": "45dbf7678376df642b5fd79bc5634d32a83beb8a592784d21c4c95e568cdbff5",
            },
            {
                "id": "furnivall-hengwrt-1868",
                "citation": "F. J. Furnivall (ed.), The Hengwrt MS. of Chaucer's Canterbury Tales, Part I, Chaucer Society, First Series (London: N. Trübner, 1868), General Prologue, Six-Text lines A 1-858. Read in the pinned Internet Archive scan named in src/chaucer/data/witnesses/gp_hengwrt.tsv.",
                "url": "https://archive.org/details/india.history.resource.106883",
                "sha256": "94c02fbb198a955f8fe630c8421ee348f0cec69db538b85a25d513b1a7a38f7e",
            },
        ],
        "witnesses": [
            {
                "siglum": "E",
                "aliases": ["El"],
                "kind": "manuscript",
                "label": "Ellesmere MS. (Skeat's no. 40; the base of his text)",
                "source_id": "skeat-1900-text",
                "locator": "Introduction, list of MSS. no. 40, and § 4",
            },
            {
                "siglum": "Hn",
                "aliases": ["Hg"],
                "kind": "manuscript",
                "label": "Hengwrt MS. no. 154 (Skeat's no. 41)",
                "source_id": "skeat-1900-text",
                "locator": "Introduction, list of MSS. no. 41, and § 4",
            },
            {
                "siglum": "Cm",
                "kind": "manuscript",
                "label": "Cambridge University Library MS. Gg. 4. 27 (Skeat's no. 28)",
                "source_id": "skeat-1900-text",
                "locator": "Introduction, list of MSS. no. 28, and § 4",
            },
            {
                "siglum": "Cp",
                "kind": "manuscript",
                "label": "Corpus Christi College, Oxford, MS. 198 (Skeat's no. 24)",
                "source_id": "skeat-1900-text",
                "locator": "Introduction, list of MSS. no. 24, and § 4",
            },
            {
                "siglum": "Pt",
                "kind": "manuscript",
                "label": "Petworth MS. (Skeat's no. 42)",
                "source_id": "skeat-1900-text",
                "locator": "Introduction, list of MSS. no. 42, and § 4",
            },
            {
                "siglum": "Ln",
                "kind": "manuscript",
                "label": "Lansdowne MS. 851 (Skeat's no. 10)",
                "source_id": "skeat-1900-text",
                "locator": "Introduction, list of MSS. no. 10, and § 4",
            },
            {
                "siglum": "Hl",
                "kind": "manuscript",
                "label": "Harleian MS. 7334 (Skeat's no. 1)",
                "source_id": "skeat-1900-text",
                "locator": "Introduction, list of MSS. no. 1, and § 4",
            },
            {
                "siglum": "rest",
                "kind": "manuscript-group",
                "label": "Skeat's 'rest': the other manuscripts he collated for the line, which he does not name (not always all seven, since some have gaps)",
                "source_id": "skeat-1900-text",
                "locator": "Introduction, § 4",
            },
            {
                "siglum": "Skeat",
                "kind": "edition",
                "label": "Skeat's text (1900), the committed corpus",
                "source_id": "skeat-1900-text",
                "locator": "text",
            },
            {
                "siglum": "Riverside",
                "kind": "edition",
                "label": "The Riverside Chaucer (Benson, 1987)",
                "source_id": "riverside-1987-via-harvard",
                "locator": "Fragment I",
            },
        ],
        "entries": entries,
        "uncertain": [],
    }
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(
        len(entries),
        {c: sum(1 for e in entries if e["confidence"] == c) for c in ("high", "medium", "low")},
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:6]))
