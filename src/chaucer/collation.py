"""Hengwrt against Ellesmere: the General Prologue collated line by line.

The two witnesses are F. J. Furnivall's diplomatic prints for the Chaucer Society (1868), the
Ellesmere MS. (Huntington EL 26 C 9) and the Hengwrt MS. (National Library of Wales, Peniarth
392 D), transcribed from the scans and proofed page by page (see :data:`SOURCES` and the header of
each file in ``src/chaucer/data/witnesses/``). Both prints are in the public domain (published
1868; Furnivall d. 1910; Chaucer d. 1400). Lines carry the Six-Text numbering, which is also
Skeat's, so ``GP.n`` in a witness file is ``GP.n`` in the corpus.

What is compared
    Each line's words as the manuscript has them: Furnivall's virgules (``/``) are punctuation and
    are dropped, and a letter or word he supplies in square brackets (``half[e]``, ``[that]``) is
    left out, because it is his, not the scribe's. Abbreviations are compared as he expands them.

What counts as substantive
    A variation unit is a stretch of words where the two lines differ once spelling is set aside.
    :func:`same_form` decides when two words are the same word spelt differently; its rules are
    listed in :data:`SPELLING_RULES` and :data:`SAME_WORD` names each pair the rules do not reach,
    so every judgement is visible and tested. Differences of spelling, word division
    (``vn to`` / ``vnto``), an optional final ``-e``, ``-n`` or ``y-`` prefix, and numerals written
    as figures are *accidentals* and are not listed. Everything else is substantive and is
    classified as ``lexical`` (a different word), ``grammatical`` (the same word in another form:
    ``was`` / ``were``, ``dwelleth`` / ``dwelte``), ``addition`` (words one witness has and the
    other lacks), ``word_order`` (the same words in another order) or ``line`` (a whole line in
    one witness only).

Which reading the corpus uses
    The corpus is Skeat's 1900 text. For each line with substantive variation the corpus line is
    aligned with each witness by the same spelling rules, and every unit is marked with the
    witness whose reading the corpus prints there (``E``, ``Hg`` or ``neither``).

What each variant does to the scansion and the rhyme
    For each witness, the corpus line is rebuilt with that witness's substantive readings put in
    place of Skeat's (its accidentals are left in Skeat's spelling, so only the variant changes).
    The rebuilt line is scanned by the final -e validator (:mod:`chaucer.middle_english.scansion`)
    and, when the variant touches the last word, its rhyme with the partner line is classified by
    :func:`chaucer.rhyme.classify`, exactly as the corpus line's own is. The witness words are
    respelt for the transcriber only mechanically (``þ`` as ``th``, ``u`` / ``v`` and ``i`` / ``j``
    by position); nothing is regularised by hand.

Everything is deterministic: :func:`dumps` writes the JSON, :func:`render_html` the reader's
variants page.
"""

from __future__ import annotations

import difflib
import html
import json
import re
import unicodedata
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any

from .corpus import CorpusLine, rhyme_pairs
from .middle_english.lexicon import Lexicon
from .middle_english.scansion import scan_line, validate
from .rhyme import classify, ending

SCHEMA = "chaucer.collation/1"

E = "E"
HG = "Hg"
SIGLA = (E, HG)
NEITHER = "neither"

LEXICAL = "lexical"
GRAMMATICAL = "grammatical"
ADDITION = "addition"
WORD_ORDER = "word_order"
LINE = "line"
KINDS = (LEXICAL, GRAMMATICAL, ADDITION, WORD_ORDER, LINE)

FILES = {E: "gp_ellesmere.tsv", HG: "gp_hengwrt.tsv"}

SOURCES: dict[str, dict[str, Any]] = {
    E: {
        "siglum": E,
        "manuscript": "Ellesmere MS., San Marino, Huntington Library, EL 26 C 9",
        "print": (
            "F. J. Furnivall (ed.), The Ellesmere MS. of Chaucer's Canterbury Tales, Part I, "
            "Chaucer Society, First Series, London: N. Trübner, 1868 (General Prologue, pp. 1-25)"
        ),
        "licence": (
            "Public domain: published 1868, editor d. 1910; the Internet Archive records the "
            "Google scan as NOT_IN_COPYRIGHT"
        ),
        "scans": [
            {
                "url": "https://archive.org/details/india.history.resource.106881",
                "file": "106881.pdf",
                "sha256": "45dbf7678376df642b5fd79bc5634d32a83beb8a592784d21c4c95e568cdbff5",
                "pages": "PDF pages 9-33",
                "use": "proofed against, line by line",
            },
            {
                "url": "https://archive.org/details/ellesmeremschau00chaugoog",
                "file": "ellesmeremschau00chaugoog_djvu.txt",
                "sha256": "239cb641f77194431e073b1e18863884cb34827dde8df02f87b4db6034d65221",
                "pages": "a second copy of the same print",
                "use": "second OCR; its page image settled GP.12, where the first copy's type "
                "has lost the final s of pilgrimages",
            },
        ],
    },
    HG: {
        "siglum": HG,
        "manuscript": "Hengwrt MS., Aberystwyth, National Library of Wales, Peniarth 392 D",
        "print": (
            "F. J. Furnivall (ed.), The Hengwrt MS. of Chaucer's Canterbury Tales, Part I, "
            "Chaucer Society, First Series, London: N. Trübner, 1868 (General Prologue, pp. 1-25)"
        ),
        "licence": (
            "Public domain: published 1868, editor d. 1910; the Internet Archive records the "
            "scan as NOT_IN_COPYRIGHT"
        ),
        "scans": [
            {
                "url": "https://archive.org/details/india.history.resource.106883",
                "file": "106883.pdf",
                "sha256": "94c02fbb198a955f8fe630c8421ee348f0cec69db538b85a25d513b1a7a38f7e",
                "pages": "PDF pages 5-29",
                "use": "proofed against, line by line",
            },
            {
                "url": "https://archive.org/details/hengwrtmsofchauc00chaurich",
                "file": "hengwrtmsofchauc00chaurich_djvu.txt",
                "sha256": "d18dafbf19d00ad53621f7b8764d5ee57b9f1bac7254bffbfb2e8446750b2148",
                "pages": "a second copy of the same print",
                "use": "second OCR, compared word by word",
            },
            {
                "url": "https://archive.org/details/hengwrtmschauce00chaugoog",
                "file": "hengwrtmschauce00chaugoog_djvu.txt",
                "sha256": "368cf4b9a9996f1f5b62571bb269eef4ec29157d357872a0259a19e79cc24d4f",
                "pages": "a third copy of the same print",
                "use": "third OCR, compared word by word",
            },
        ],
    },
}

CONVENTIONS = (
    "Furnivall's spelling, capitals and word division are kept, with his expansions of "
    "abbreviations in plain letters (he prints them in italic).",
    "Virgules (/) are kept as he prints them; his other stops, the paraph marks and the "
    "otiose flourishes he prints over letters are not.",
    "& is written and; þ is kept.",
    "Square brackets are his: a letter or word he supplies. It is shown, and left out of the "
    "comparison.",
    "A line the manuscript lacks is recorded as omitted, with Furnivall's remark.",
)


class CollationError(ValueError):
    """Raised for a malformed witness file or an unknown reference."""


@dataclass(frozen=True)
class Witness:
    """One transcribed witness: its lines by reference, the lines it lacks and notes."""

    siglum: str
    lines: dict[str, str]
    omitted: dict[str, str] = field(default_factory=dict)
    notes: dict[str, str] = field(default_factory=dict)


def parse_witness(data: str, siglum: str) -> Witness:
    """Read a witness file: ``#`` comments, ``GP.n<TAB>text`` rows, and ``@omitted`` /
    ``@note`` rows (``@omitted<TAB>GP.n<TAB>remark``)."""
    lines: dict[str, str] = {}
    omitted: dict[str, str] = {}
    notes: dict[str, str] = {}
    for number, row in enumerate(data.splitlines(), 1):
        if not row.strip() or row.startswith("#"):
            continue
        cells = row.split("\t")
        if cells[0] in ("@omitted", "@note"):
            if len(cells) != 3 or not cells[2].strip():
                raise CollationError(f"{siglum} row {number}: {cells[0]} needs a ref and a text")
            target = omitted if cells[0] == "@omitted" else notes
            target[cells[1]] = cells[2]
            continue
        if len(cells) != 2 or not re.fullmatch(r"GP\.\d+[a-z]?", cells[0]) or not cells[1]:
            raise CollationError(f"{siglum} row {number}: expected GP.n<TAB>text")
        if cells[0] in lines:
            raise CollationError(f"{siglum} row {number}: {cells[0]} appears twice")
        lines[cells[0]] = cells[1]
    if clash := sorted(set(lines) & set(omitted)):
        raise CollationError(f"{siglum}: {clash} both present and omitted")
    if stray := sorted(set(notes) - set(lines) - set(omitted)):
        raise CollationError(f"{siglum}: notes on unknown lines {stray}")
    return Witness(siglum, lines, omitted, notes)


def load_witness(siglum: str, path: Path | None = None) -> Witness:
    """A packaged witness (``E`` or ``Hg``), or the file at ``path``."""
    if path is not None:
        return parse_witness(path.read_text("utf-8"), siglum)
    if siglum not in FILES:
        raise CollationError(f"unknown witness {siglum!r}; known: {', '.join(SIGLA)}")
    text = resources.files("chaucer").joinpath(f"data/witnesses/{FILES[siglum]}").read_text("utf-8")
    return parse_witness(text, siglum)


# ---------------------------------------------------------------------------------------------
# words and spelling

_TOKEN = re.compile(r"[A-Za-zþÞ]+(?:-[A-Za-zþÞ]+)*")
_CORPUS_TOKEN = re.compile(r"[A-Za-zþðȝæÞÐȜÆëïöüäÿËÏÖÜÄŸ]+(?:-[A-Za-zþðȝæëïöüäÿ]+)*")


def tokens(text: str) -> list[str]:
    """The manuscript's words in a witness line: virgules dropped, bracketed supplies left out."""
    return _TOKEN.findall(re.sub(r"\[[^\]]*\]", "", text).replace("&", " and "))


def corpus_tokens(text: str) -> list[str]:
    """The words of a corpus (Skeat) line, hyphenated compounds kept whole."""
    return _CORPUS_TOKEN.findall(text)


SPELLING_RULES = (
    "case, diaeresis and hyphens are ignored; þ is th; initial ff is f",
    "u and v, i, j and y, c and k are one letter each",
    "w after a vowel is u (toun / town, sawgh / saugh); ugh after a vowel is gh (nought / noght)",
    "aun is an (plesaunt / plesant); final oun is on (resoun / reson)",
    "a doubled letter is single (weere / were, soote / sote)",
    "a final -e and an inflexional -n after e are optional (hise / his, tellen / telle)",
    "a prefixed y- is optional (ycome / come, yshaue / shaue)",
    "between consonant frames that agree letter for letter, the vowels may differ in a word of "
    "four letters or more (parfit / perfit, hand / hond, myrthe / murthe)",
)

# Pairs the rules do not reach that are the same word: spelling and dialect forms, and numerals.
SAME_WORD: dict[tuple[str, str], str] = {
    ("aprille", "auerylle"): "April: the Latin and the French-derived form",
    ("eye", "iye"): "eye (Hengwrt's iye for ye)",
    ("nyne and twenty", "xxix"): "a numeral in words and in figures",
    ("twenty", "xx"): "a numeral in words and in figures",
    ("euerich", "euery"): "every (everich is the older form)",
    ("such", "swich"): "such",
    ("ny", "neigh"): "nigh",
    ("cristophere", "cristofre"): "a St Christopher medal",
    ("hunters", "hunterys"): "hunters",
    ("couerchiefs", "couerchiefes"): "kerchiefs",
    ("lodemenage", "lodmenage"): "pilotage",
    ("ercedekenes", "ercedeknes"): "archdeacon's",
    ("bretherhed", "breetherede"): "brotherhood (a guild)",
    ("boras", "borace"): "borax",
    ("therefore", "ther fore"): "therefore",
    ("fyr reed", "fyr-reed"): "fire-red",
    ("gat tothed", "gattothed"): "gap-toothed",
    ("wit", "with"): "with (E's wit outen)",
    ("ffron", "ffro"): "from",
    ("complexion", "complexcion"): "temperament",
    ("tretys", "tretez"): "well-shaped",
    ("per", "par"): "by (per chaunce, par chaunce)",
    ("water", "watre"): "water",
    ("foreward", "forward"): "agreement",
    ("duszeyne", "dozeyne"): "dozen",
    ("an", "and"): "and (E's an for and)",
    ("atte", "at the"): "at the (contracted)",
    ("celle", "selle"): "cell (a dependent house)",
    ("yiue", "yeue"): "give",
    ("spayne", "spaigne"): "Spain",
    ("boloigne", "boloyne"): "Boulogne",
    ("coloigne", "coloyne"): "Cologne",
    ("somnour", "somonour"): "summoner",
}


def _norm(word: str) -> str:
    w = "".join(ch for ch in unicodedata.normalize("NFD", word) if not unicodedata.combining(ch))
    w = w.lower().replace("þ", "th").replace("-", "")
    if w.startswith("ff"):
        w = w[1:]
    w = re.sub(r"(?<=[aeiou])w", "u", w)
    w = w.replace("v", "u").replace("j", "i").replace("y", "i").replace("k", "c")
    w = re.sub(r"(?<=[aeiou])ugh", "gh", w)
    w = w.replace("aun", "an")
    w = re.sub(r"oun$", "on", w)
    w = re.sub(r"(.)\1+", r"\1", w)
    return w


def _stems(word: str) -> set[str]:
    """The forms ``word`` may take with its optional -e, -n and y- (rules 6 and 7)."""
    w = _norm(word)
    out = {w}
    if len(w) > 3 and w.endswith("en"):
        out.add(w[:-1])
        out.add(w[:-2])
    for x in list(out):
        if len(x) > 2 and x.endswith("e"):
            out.add(x[:-1])
    for x in list(out):
        if len(x) > 4 and x.startswith("i") and x[1] not in "aeiou":
            out.add(x[1:])
    return out


def _frame(word: str) -> str:
    return re.sub(r"[aeiou]+", "V", word)


def same_word(a: str, b: str) -> bool:
    """True when ``a`` and ``b`` are one word spelt differently (see :data:`SPELLING_RULES`).

    Either may be a run of words written apart (``with outen``), compared as one word."""
    if (a.lower(), b.lower()) in SAME_WORD or (b.lower(), a.lower()) in SAME_WORD:
        return True
    if " " in a or " " in b:
        return "".join(_norm(x) for x in a.split(" ")) == "".join(_norm(x) for x in b.split(" "))
    sa, sb = _stems(a), _stems(b)
    if sa & sb:
        return True
    return any(len(x) >= 4 and len(y) >= 4 and _frame(x) == _frame(y) for x in sa for y in sb)


def same_form(a: list[str], b: list[str]) -> bool:
    """True when two runs of words differ only in accidentals (spelling or word division)."""
    if [w.lower() for w in a] and (" ".join(a).lower(), " ".join(b).lower()) in SAME_WORD:
        return True
    if (" ".join(b).lower(), " ".join(a).lower()) in SAME_WORD:
        return True
    if len(a) == len(b) and all(same_word(x, y) for x, y in zip(a, b, strict=True)):
        return True
    words_a = [w for g in a for w in g.split(" ")]
    words_b = [w for g in b for w in g.split(" ")]
    joined_a, joined_b = "".join(_norm(x) for x in words_a), "".join(_norm(x) for x in words_b)
    if bool(a) and bool(b) and joined_a == joined_b:
        return True
    ga, gb = _divisions(words_a, words_b), _divisions(words_b, words_a)
    if (ga, gb) != (a, b) and len(ga) == len(gb):
        return all(same_word(x, y) for x, y in zip(ga, gb, strict=True))
    return False


# Same word, another grammatical form. Each pair is the editor's judgement and is listed here so
# that it can be read and tested; any other substitution is lexical.
GRAMMATICAL_PAIRS: dict[tuple[str, str], str] = {
    ("were", "was"): "plural / singular verb",
    ("nas", "was"): "negated / plain verb",
    ("nas nat", "was noght"): "negated verb with nat / plain verb with noght",
    ("seyd", "spoke"): "said / spoken",
    ("hy", "heigh"): "high",
    ("is", "was"): "present / past",
    ("dwelleth", "dwelte"): "present / past",
    ("kepeth", "kepte"): "present / past",
    ("waiteth", "wayted"): "present / past",
    ("shal", "sholde"): "shall / should",
    ("man", "men"): "singular / plural",
    ("hond", "hondes"): "singular / plural",
    ("taak", "taketh"): "singular / plural imperative",
    ("thynke", "bithynke"): "think / bethink",
    ("lough", "lowe"): "low (two forms of the adjective)",
    ("han", "haue"): "have (two forms of the plural)",
    ("he", "hym"): "he / him (personal and impersonal construction)",
    ("ne wolde", "noolde"): "would not, separate and contracted",
    ("hym", "þat he"): "impersonal / personal construction",
    ("muchel", "muche"): "much (two forms)",
    ("maad", "maked"): "made (two forms of the participle)",
    ("lordynges", "lordes"): "lordings / lords",
    ("gan for", "bigan"): "gan / began",
    ("nat", "noght"): "not (two forms)",
    ("saugh", "sawe"): "saw (two forms)",
    ("be", "been"): "be (two infinitive forms)",
}


def _key(words: list[str]) -> str:
    return " ".join(words).lower()


def _kind(a: list[str], b: list[str]) -> str:
    if not a or not b:
        return ADDITION
    if (_key(a), _key(b)) in GRAMMATICAL_PAIRS or (_key(b), _key(a)) in GRAMMATICAL_PAIRS:
        return GRAMMATICAL
    return LEXICAL


# ---------------------------------------------------------------------------------------------
# collation


@dataclass(frozen=True)
class Unit:
    """One substantive variation unit between E and Hg in one line."""

    ref: str
    kind: str
    e: str
    hg: str
    # word spans [start, end) in each witness's token list; for word order, the moved words
    e_span: tuple[int, int]
    hg_span: tuple[int, int]


def _canon(word: str) -> str:
    """One key per word for alignment: the shortest of its optional-ending forms."""
    return min(_stems(word), key=lambda x: (len(x), x))


def _divisions(a: list[str], b: list[str]) -> list[str]:
    """``a`` with runs of two or three words joined where ``b`` writes them as one word."""
    whole = {_canon(w) for w in b} | {_norm(w) for w in b}
    lower_b = {w.lower() for w in b}
    out: list[str] = []
    i = 0
    while i < len(a):
        for k in (3, 2):
            run = a[i : i + k]
            if len(run) != k:
                continue
            phrase = " ".join(run).lower()
            if "".join(_norm(w) for w in run) in whole or any(
                (phrase, w) in SAME_WORD or (w, phrase) in SAME_WORD for w in lower_b
            ):
                out.append(" ".join(run))
                i += k
                break
        else:
            out.append(a[i])
            i += 1
    return out


def _opcodes(a: list[str], b: list[str]) -> list[tuple[str, int, int, int, int]]:
    """Aligned spans of two word lists, with spelling differences counted as agreement.

    Spans index the word lists as given; a run that one side divides and the other writes as one
    word (``with outen`` / ``withouten``) is aligned as one word."""
    ga, gb = _divisions(a, b), _divisions(b, a)
    pos_a = [0]
    for g in ga:
        pos_a.append(pos_a[-1] + len(g.split(" ")))
    pos_b = [0]
    for g in gb:
        pos_b.append(pos_b[-1] + len(g.split(" ")))
    ops = _group_opcodes(ga, gb)
    return [(t, pos_a[i1], pos_a[i2], pos_b[j1], pos_b[j2]) for t, i1, i2, j1, j2 in ops]


def _group_opcodes(a: list[str], b: list[str]) -> list[tuple[str, int, int, int, int]]:
    keys_a = [_canon(g.replace(" ", "")) for g in a]
    keys_b = [_canon(g.replace(" ", "")) for g in b]
    out: list[tuple[str, int, int, int, int]] = []
    sm = difflib.SequenceMatcher(None, keys_a, keys_b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal" or same_form(a[i1:i2], b[j1:j2]):
            out.append(("equal", i1, i2, j1, j2))
        elif tag == "replace" and i2 - i1 == j2 - j1:
            # split a same-length replacement into word pairs so that spelt-alike words agree
            for k in range(i2 - i1):
                same = same_word(a[i1 + k], b[j1 + k])
                out.append(("equal" if same else "replace", i1 + k, i1 + k + 1, j1 + k, j1 + k + 1))
        elif tag == "replace" and 1 in (i2 - i1, j2 - j1):
            out.extend(_split_one(a, b, i1, i2, j1, j2))
        else:
            out.append((tag, i1, i2, j1, j2))
    merged: list[tuple[str, int, int, int, int]] = []
    for op in out:
        if merged and merged[-1][0] == op[0] == "replace" and merged[-1][2] == op[1]:
            last = merged.pop()
            op = ("replace", last[1], op[2], last[3], op[4])
        merged.append(op)
    return merged


def _split_one(
    a: list[str], b: list[str], i1: int, i2: int, j1: int, j2: int
) -> list[tuple[str, int, int, int, int]]:
    """A replacement of one word by several (or several by one), split where the one word is
    closest in spelling to one of the several (``ful muche`` / ``muchel``: an addition and a
    replacement), so that the extra words stand as an addition of their own."""
    whole = (_key(a[i1:i2]), _key(b[j1:j2]))
    if any(p in table for p in (whole, whole[::-1]) for table in (GRAMMATICAL_PAIRS, SAME_WORD)):
        return [("replace", i1, i2, j1, j2)]
    one_on_a = i2 - i1 == 1
    single = a[i1] if one_on_a else b[j1]
    many = b[j1:j2] if one_on_a else a[i1:i2]
    ratios = [difflib.SequenceMatcher(None, _canon(single), _canon(w)).ratio() for w in many]
    best = max(range(len(many)), key=lambda k: (ratios[k], -k))
    if ratios[best] < 0.8:
        return [("replace", i1, i2, j1, j2)]
    out: list[tuple[str, int, int, int, int]] = []
    for k in range(len(many)):
        if one_on_a:
            pos_a = i1 if k <= best else i2
            span = ("equal" if same_word(single, many[k]) else "replace") if k == best else "insert"
            out.append((span, pos_a, i2 if k == best else pos_a, j1 + k, j1 + k + 1))
        else:
            pos_b = j1 if k <= best else j2
            span = ("equal" if same_word(many[k], single) else "replace") if k == best else "delete"
            out.append((span, i1 + k, i1 + k + 1, pos_b, j2 if k == best else pos_b))
    return out


def collate_line(ref: str, e_text: str, hg_text: str) -> list[Unit]:
    """The substantive units between one Ellesmere and one Hengwrt line."""
    a, b = tokens(e_text), tokens(hg_text)
    raw = [op for op in _opcodes(a, b) if op[0] != "equal"]
    units: list[Unit] = []
    used: set[int] = set()
    # a deletion on one side and an insertion of the same words on the other is a transposition
    for x, op in enumerate(raw):
        if x in used or op[0] != "delete":
            continue
        for y, other in enumerate(raw):
            if y in used or other[0] != "insert":
                continue
            if same_form(a[op[1] : op[2]], b[other[3] : other[4]]):
                used |= {x, y}
                lo_e, hi_e = min(op[1], other[1]), max(op[2], other[2])
                lo_h, hi_h = min(op[3], other[3]), max(op[4], other[4])
                units.append(
                    Unit(
                        ref,
                        WORD_ORDER,
                        " ".join(a[lo_e:hi_e]),
                        " ".join(b[lo_h:hi_h]),
                        (lo_e, hi_e),
                        (lo_h, hi_h),
                    )
                )
                break
    # two replacements that exchange the same words (He ... ne / Ne ... he) are a transposition
    for x, op in enumerate(raw):
        for y in range(x + 1, len(raw)):
            other = raw[y]
            if {x, y} & used or op[0] != "replace" or other[0] != "replace":
                continue
            if same_form(a[op[1] : op[2]], b[other[3] : other[4]]) and same_form(
                a[other[1] : other[2]], b[op[3] : op[4]]
            ):
                used |= {x, y}
                units.append(
                    Unit(
                        ref,
                        WORD_ORDER,
                        " ".join(a[op[1] : other[2]]),
                        " ".join(b[op[3] : other[4]]),
                        (op[1], other[2]),
                        (op[3], other[4]),
                    )
                )
    for x, (_tag, i1, i2, j1, j2) in enumerate(raw):
        if x in used:
            continue
        ea, hb = a[i1:i2], b[j1:j2]
        units.append(Unit(ref, _kind(ea, hb), " ".join(ea), " ".join(hb), (i1, i2), (j1, j2)))
    return sorted(units, key=lambda u: (u.e_span, u.hg_span))


def _ref_key(ref: str) -> tuple[int, str]:
    m = re.fullmatch(r"GP\.(\d+)([a-z]?)", ref)
    if not m:
        raise CollationError(f"bad reference {ref!r}")
    return int(m.group(1)), m.group(2)


# ---------------------------------------------------------------------------------------------
# the corpus reading, scansion and rhyme


def respell(word: str) -> str:
    """A manuscript spelling put into the letters the transcriber reads (mechanically)."""
    w = word.replace("þ", "th").replace("Þ", "Th").replace("-", "")
    if w[:2] in ("ff", "FF"):
        w = w[1:]
    # u between vowels, or after r/l before a vowel, is the consonant v (euere, seruice)
    w = re.sub(r"(?<=[aeiouyAEIOUY])u(?=[aeiouy])", "v", w)
    w = re.sub(r"(?<=[rl])u(?=[aeiy])", "v", w)
    # initial v before a consonant is the vowel u (vp, vnder)
    w = re.sub(r"^([vV])(?=[^aeiouyAEIOUY])", lambda m: "u" if m.group(1) == "v" else "U", w)
    # initial I before a, e, o or u is the consonant j (Iuge, Iapes); not the pronoun I
    if len(w) > 1 and w[0] == "I" and w[1] in "aeou":
        w = "J" + w[1:]
    return w


def _scan(words: list[str], lexicon: Lexicon | None, feet: int) -> dict[str, Any]:
    scan = scan_line(" ".join(words), lexicon)
    verdict = validate(scan, feet)
    return {
        "line": " ".join(words),
        "syllables": scan.syllables,
        "ok": verdict.ok,
        "kind": verdict.kind,
    }


def _rhyme(word_a: str, word_b: str, lexicon: Lexicon | None) -> str:
    return str(classify(ending(word_a, lexicon), ending(word_b, lexicon))["kind"])


def _refine(
    ops: list[tuple[str, int, int, int, int]], a: list[str], b: list[str]
) -> list[tuple[str, int, int, int, int]]:
    """Split each replacement of several words by several others at the words both sides spell
    alike, so that a variant inside it does not carry the rest of the replacement with it.

    GP.603: Skeat's ``ne herde ne`` against Hengwrt's ``hierde nor`` becomes the omission of
    ``ne``, ``herde`` = ``hierde``, and ``ne`` / ``nor``; Ellesmere has ``nor`` too, so only the
    omission is Hengwrt's own reading."""
    out: list[tuple[str, int, int, int, int]] = []
    for tag, i1, i2, j1, j2 in ops:
        if tag != "replace" or i2 - i1 < 2 or j2 - j1 < 2:
            out.append((tag, i1, i2, j1, j2))
            continue
        # longest run of spelt-alike word pairs, in order (a small LCS over same_word)
        n, m = i2 - i1, j2 - j1
        best = [[0] * (m + 1) for _ in range(n + 1)]
        for x in range(n - 1, -1, -1):
            for y in range(m - 1, -1, -1):
                if same_word(a[i1 + x], b[j1 + y]):
                    best[x][y] = best[x + 1][y + 1] + 1
                else:
                    best[x][y] = max(best[x + 1][y], best[x][y + 1])
        anchors: list[tuple[int, int]] = []
        x = y = 0
        while x < n and y < m:
            if same_word(a[i1 + x], b[j1 + y]) and best[x][y] == best[x + 1][y + 1] + 1:
                anchors.append((i1 + x, j1 + y))
                x, y = x + 1, y + 1
            elif best[x + 1][y] >= best[x][y + 1]:
                x += 1
            else:
                y += 1
        if not anchors:
            out.append((tag, i1, i2, j1, j2))
            continue
        pa, pb = i1, j1
        for ai, bj in [*anchors, (i2, j2)]:
            if pa < ai or pb < bj:
                gap = "replace" if pa < ai and pb < bj else ("delete" if pa < ai else "insert")
                out.append((gap, pa, ai, pb, bj))
            if ai < i2:
                out.append(("equal", ai, ai + 1, bj, bj + 1))
            pa, pb = ai + 1, bj + 1
    return out


def _apply(
    corpus_words: list[str],
    witness_words: list[str],
    only: list[tuple[tuple[int, int], bool]] | None = None,
) -> tuple[list[str], list[tuple[int, int, int, int]]]:
    """The corpus line with the witness's substantive readings put in place of Skeat's.

    With ``only`` (word spans in the witness, each flagged when its words are moved), a reading
    is put in only where it overlaps one of those spans, so that where both manuscripts agree
    against Skeat his words stay; a word put in that Skeat has elsewhere in the line is taken out
    there, so it is not read twice. Returns the rebuilt words and every substantive span (corpus
    i1, i2, witness j1, j2)."""
    ops = _refine(_opcodes(corpus_words, witness_words), corpus_words, witness_words)
    spans = [(i1, i2, j1, j2) for tag, i1, i2, j1, j2 in ops if tag != "equal"]
    chosen = set(spans) if only is None else {s for u, m in only for s in _touching(spans, u, m)}
    for ins in [x for x in chosen if x[0] == x[1]]:
        for dele in spans:
            if dele[2] == dele[3] and same_form(
                witness_words[ins[2] : ins[3]], corpus_words[dele[0] : dele[1]]
            ):
                chosen.add(dele)
    out: list[str] = []
    for tag, i1, i2, j1, j2 in ops:
        if tag != "equal" and (i1, i2, j1, j2) in chosen:
            out.extend(respell(w) for w in witness_words[j1:j2])
        else:
            out.extend(corpus_words[i1:i2])
    return out, spans


def _agreement(unit: Unit, e_words: list[str], hg_words: list[str], corpus: list[str]) -> str:
    """Which witness's reading of ``unit`` the corpus prints."""
    moved = unit.kind == WORD_ORDER
    e_spans = _touching(_apply(corpus, e_words)[1], unit.e_span, moved)
    hg_spans = _touching(_apply(corpus, hg_words)[1], unit.hg_span, moved)
    if hg_spans and not e_spans:
        return E
    if e_spans and not hg_spans:
        return HG
    return NEITHER


def _overlaps(span: tuple[int, int], unit: tuple[int, int]) -> bool:
    lo, hi = span
    ulo, uhi = unit
    if ulo == uhi or lo == hi:  # an insertion point meets a point or the span it starts
        if ulo == uhi and lo == hi:
            return lo == ulo
        return lo <= ulo < hi if ulo == uhi else ulo <= lo < uhi
    return lo < uhi and ulo < hi


def _touching(
    spans: list[tuple[int, int, int, int]], unit: tuple[int, int], moved: bool = False
) -> list[tuple[int, int, int, int]]:
    """The substantive spans (corpus i1, i2, witness j1, j2) that a witness unit falls in.

    For an insertion point, a span that is itself an insertion or deletion at that point is
    preferred over a wider replacement that merely starts there. For moved words (``moved``),
    a deletion just after the unit belongs to it: it is where the words stood."""
    hits = [
        s
        for s in spans
        if _overlaps(s[2:], unit) or (moved and s[2] == s[3] == unit[1] and unit[0] < unit[1])
    ]
    if unit[0] == unit[1]:
        exact = [s for s in hits if s[2] == s[3] == unit[0]]
        return exact or hits
    return hits


def build(
    corpus_lines: list[CorpusLine],
    e: Witness | None = None,
    hg: Witness | None = None,
    lexicon: Lexicon | None = None,
    excerpt: bool = False,
) -> dict[str, Any]:
    """The collation report: every line aligned, every substantive unit, and its effects.

    With ``excerpt``, ``corpus_lines`` may be part of the text: only its lines are collated."""
    e = e or load_witness(E)
    hg = hg or load_witness(HG)
    by_ref = {line.ref: line for line in corpus_lines}
    refs = sorted(set(e.lines) | set(e.omitted) | set(hg.lines) | set(hg.omitted), key=_ref_key)
    for wit in (e, hg):
        if gaps := [r for r in refs if r not in wit.lines and r not in wit.omitted]:
            raise CollationError(f"{wit.siglum} neither has nor omits {gaps}")
    if both := [r for r in refs if r in e.omitted and r in hg.omitted]:
        raise CollationError(f"both witnesses omit {both}: nothing to collate there")
    if excerpt:
        refs = [r for r in refs if r in by_ref]
    if missing := [r for r in refs if r not in by_ref]:
        raise CollationError(f"witness lines not in the corpus: {missing}")
    if unwitnessed := [r for r in by_ref if r not in refs]:
        raise CollationError(f"corpus lines neither witness accounts for: {unwitnessed}")
    partner: dict[str, CorpusLine] = {}
    # GP couplets are fixed by their original line numbers.  Pairing from the beginning of an
    # excerpt would shift every couplet when the excerpt starts on its second line.
    if excerpt:
        for line in corpus_lines:
            prefix, _, raw_number = line.ref.rpartition(".")
            if not raw_number.isdigit():
                continue
            number = int(raw_number)
            mate = f"{prefix}.{number + (1 if number % 2 else -1)}"
            if mate in by_ref:
                partner[line.ref] = by_ref[mate]
    else:
        for first, second in rhyme_pairs(corpus_lines):
            partner[first.ref] = second
            partner[second.ref] = first

    lines_out: list[dict[str, Any]] = []
    units_out: list[dict[str, Any]] = []
    for ref in refs:
        cline = by_ref[ref]
        row: dict[str, Any] = {
            "ref": ref,
            "corpus": cline.text,
            E: e.lines.get(ref),
            HG: hg.lines.get(ref),
        }
        for wit in (e, hg):
            if ref in wit.omitted:
                row[f"{wit.siglum}_omitted"] = wit.omitted[ref]
            if ref in wit.notes:
                row[f"{wit.siglum}_note"] = wit.notes[ref]
        if ref not in e.lines or ref not in hg.lines:
            has = E if ref in e.lines else HG
            lacks = HG if has == E else E
            unit = {
                "id": f"{ref}-line",
                "ref": ref,
                "kind": LINE,
                E: e.lines.get(ref, ""),
                HG: hg.lines.get(ref, ""),
                "corpus": cline.text,
                "corpus_agrees": has,
                "note": f"{lacks} lacks the line ({(e if lacks == E else hg).omitted[ref]}); "
                "the corpus prints it",
            }
            row["units"] = [unit["id"]]
            units_out.append(unit)
            lines_out.append(row)
            continue
        units = collate_line(ref, e.lines[ref], hg.lines[ref])
        row["units"] = []
        if units:
            corpus_words = corpus_tokens(cline.text)
            e_words, hg_words = tokens(e.lines[ref]), tokens(hg.lines[ref])
            effects: dict[str, Any] = {"corpus": _scan(corpus_words, lexicon, cline.feet)}
            rebuilt: dict[str, list[str]] = {}
            for sig, words, spans in (
                (E, e_words, [(u.e_span, u.kind == WORD_ORDER) for u in units]),
                (HG, hg_words, [(u.hg_span, u.kind == WORD_ORDER) for u in units]),
            ):
                rebuilt[sig] = _apply(corpus_words, words, spans)[0]
                effects[sig] = _scan(rebuilt[sig], lexicon, cline.feet)
            if (other := partner.get(ref)) is not None:
                their = corpus_tokens(other.text)[-1]
                rhyme: dict[str, Any] = {
                    "partner": other.ref,
                    "partner_word": their,
                    "corpus": {
                        "word": corpus_words[-1],
                        "kind": _rhyme(corpus_words[-1], their, lexicon),
                    },
                }
                for sig in SIGLA:
                    word = rebuilt[sig][-1]
                    rhyme[sig] = {"word": word, "kind": _rhyme(word, their, lexicon)}
                effects["rhyme"] = rhyme
            row["effects"] = effects
            for n, unit in enumerate(units, 1):
                uid = f"{ref}-{n}"
                row["units"].append(uid)
                units_out.append(
                    {
                        "id": uid,
                        "ref": ref,
                        "kind": unit.kind,
                        E: unit.e,
                        HG: unit.hg,
                        "corpus_agrees": _agreement(unit, e_words, hg_words, corpus_words),
                        "touches_rhyme": unit.e_span[1] == len(e_words)
                        or unit.hg_span[1] == len(hg_words),
                    }
                )
        lines_out.append(row)

    counts = {k: sum(1 for u in units_out if u["kind"] == k) for k in KINDS}
    agree = {k: sum(1 for u in units_out if u["corpus_agrees"] == k) for k in (E, HG, NEITHER)}
    varied = [r for r in lines_out if r["units"]]
    scan_changes = [
        r["ref"]
        for r in varied
        if "effects" in r and r["effects"][E]["ok"] != r["effects"][HG]["ok"]
    ]
    rhyme_changes = [
        r["ref"]
        for r in varied
        if "effects" in r
        and "rhyme" in r["effects"]
        and r["effects"]["rhyme"][E]["kind"] != r["effects"]["rhyme"][HG]["kind"]
    ]
    return {
        "schema": SCHEMA,
        "text": "General Prologue",
        "corpus_edition": "W. W. Skeat (ed.), 1900 (corpus/chaucer_gp_skeat.txt)",
        "sources": [SOURCES[E], SOURCES[HG]],
        "conventions": list(CONVENTIONS),
        "spelling_rules": list(SPELLING_RULES),
        "same_word": [{"a": a, "b": b, "why": why} for (a, b), why in SAME_WORD.items()],
        "grammatical_pairs": [
            {"a": a, "b": b, "why": why} for (a, b), why in GRAMMATICAL_PAIRS.items()
        ],
        "summary": {
            "lines": len(lines_out),
            E: len(e.lines),
            HG: len(hg.lines),
            "lines_with_variants": len(varied),
            "units": len(units_out),
            "by_kind": counts,
            "corpus_agrees": agree,
            "metre_differs": scan_changes,
            "rhyme_differs": rhyme_changes,
        },
        "units": units_out,
        "lines": lines_out,
    }


def dumps(report: dict[str, Any]) -> str:
    """Deterministic JSON: one line per aligned line and per unit."""
    head = {k: v for k, v in report.items() if k not in ("units", "lines")}
    out = json.dumps(head, ensure_ascii=False, indent=1)[:-2]
    for key in ("units", "lines"):
        rows = ",\n".join(
            "  " + json.dumps(x, ensure_ascii=False, sort_keys=True) for x in report[key]
        )
        out += f',\n "{key}": [\n{rows}\n ]'
    return out + "\n}\n"


def filtered(report: dict[str, Any], ids: list[str]) -> dict[str, Any]:
    """Return a self-consistent report containing only the selected variant units."""
    wanted = set(ids)
    if wanted == {unit["id"] for unit in report["units"]}:
        return report
    out = {**report, "summary": {**report["summary"]}}
    out["units"] = [u for u in report["units"] if u["id"] in wanted]
    out["lines"] = []
    for line in report["lines"]:
        unit_ids = [unit_id for unit_id in line.get("units", []) if unit_id in wanted]
        if unit_ids:
            out["lines"].append({**line, "units": unit_ids})
    summary = out["summary"]
    summary["units"] = len(out["units"])
    summary["lines"] = len(out["lines"])
    for witness in (E, HG):
        summary[witness] = sum(1 for x in out["lines"] if x.get(witness) is not None)
    summary["lines_with_variants"] = len(out["lines"])
    summary["by_kind"] = {
        kind: sum(u["kind"] == kind for u in out["units"]) for kind in KIND_LABELS
    }
    summary["corpus_agrees"] = {
        k: sum(1 for u in out["units"] if u["corpus_agrees"] == k) for k in (E, HG, NEITHER)
    }
    for key in ("metre_differs", "rhyme_differs"):
        summary[key] = [ref for ref in summary[key] if any(x["ref"] == ref for x in out["lines"])]
    return out


# ---------------------------------------------------------------------------------------------
# the reader's variants page

KIND_LABELS = {
    LEXICAL: "lexical",
    GRAMMATICAL: "grammatical form",
    ADDITION: "addition / omission",
    WORD_ORDER: "word order",
    LINE: "whole line",
}


def _verdict(effect: dict[str, Any]) -> str:
    mark = "✓" if effect["ok"] else "✗"
    return f"{effect['syllables']} {mark}"


def render_html(report: dict[str, Any], css: str, reader_href: str = "gp.html") -> str:
    """The variants view: every line with substantive variation, E over Hg, the corpus reading,
    each unit and what it does to the metre and the rhyme."""
    esc = html.escape
    s = report["summary"]
    units = {u["id"]: u for u in report["units"]}
    # The variants catalogue now has a second, directly witnessed set after GP.803.  Mark it in
    # the reading view so readers can distinguish these fully cited units from the exhaustive
    # mechanical collation around them.
    from .variants import load_variants

    # Only the lines this report actually renders (it may be filtered), and only entries whose
    # evidence is the two Furnivall prints, so the notice below is true of what the page shows.
    shown_refs = {row["ref"] for row in report["lines"] if row["units"]}
    prints = {"furnivall-ellesmere-1868", "furnivall-hengwrt-1868"}
    cited_late = [
        entry
        for entry in load_variants().entries
        if entry.ref in shown_refs
        and (match := re.match(r"GP\.(\d+)", entry.ref))
        and int(match.group(1)) > 803
        and {evidence.source_id for evidence in entry.evidence} == prints
    ]
    cited_late_refs = {entry.ref for entry in cited_late}
    cited_notice = (
        f'<p class="notice">The cited variants catalogue includes a second set after GP.803; '
        f"this page shows {len(cited_late)} of its units on {len(cited_late_refs)} of its lines, "
        "marked <b>cited set</b> below; each quotes both pinned Furnivall witness prints.</p>"
    )
    parts = [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Variants: The General Prologue</title>",
        f"<style>{css}{_VARIANT_CSS}</style></head><body><main>",
        "<h1>Hengwrt and Ellesmere: The General Prologue</h1>",
        f'<p class="muted"><a href="{esc(reader_href, quote=True)}">Read the text</a> · '
        '<a href="index.html">All texts</a></p>',
        f"<p>{s['lines_with_variants']} of {s['lines']} lines differ in substance between the "
        f"Ellesmere (E) and Hengwrt (Hg) manuscripts: {s['units']} variation units "
        f"({', '.join(f'{n} {KIND_LABELS[k]}' for k, n in s['by_kind'].items())}). "
        f"Skeat's text, the corpus, follows E in {s['corpus_agrees'][E]}, Hg in "
        f"{s['corpus_agrees'][HG]} and neither in {s['corpus_agrees'][NEITHER]}. Each witness's "
        f"readings change the validator's pass/fail verdict on {len(s['metre_differs'])} lines "
        f"and the rhyme on {len(s['rhyme_differs'])}.</p>",
        '<p class="notice">Spelling, word division, an optional final -e or -n, a y- prefix and '
        "numerals in figures are not counted as variants. Scansion: Skeat's line, then the same "
        "line with each witness's substantive readings put in (its spelling otherwise kept), "
        "each scanned by the final -e validator, which counts syllables and does not check "
        "stress. Rhyme: the last word against its partner line's, classified as on the rhyme "
        "pages; <i>no ipa rhyme</i> can be the transcriber's guess at a vowel rather than a "
        "true failure.</p>",
        '<p class="muted">Sources: '
        + "; ".join(esc(src["print"]) for src in report["sources"])
        + ". Transcribed from the scans and proofed page by page.</p>",
    ]
    if cited_late:
        parts.append(cited_notice)
    for row in report["lines"]:
        if not row["units"]:
            continue
        ref = row["ref"]
        parts.append(f'<section class="var" id="{esc(ref, quote=True)}">')
        parts.append(
            f'<h2><a href="{esc(reader_href, quote=True)}#{esc(ref, quote=True)}">'
            f"{esc(ref)}</a>"
            + (' <span class="muted">cited set</span>' if ref in cited_late_refs else "")
            + "</h2>"
        )
        parts.append('<div class="wits">')
        for sig in SIGLA:
            text = row.get(sig)
            shown = (
                esc(text)
                if text is not None
                else f"<i>lacks the line ({esc(row[f'{sig}_omitted'])})</i>"
            )
            parts.append(f'<span class="sig">{sig}</span><span class="wt">{shown}</span>')
        parts.append(f'<span class="sig">Skeat</span><span class="wt">{esc(row["corpus"])}</span>')
        parts.append("</div>")
        for sig in SIGLA:
            if f"{sig}_note" in row:
                parts.append(f'<p class="muted">{sig}: {esc(row[f"{sig}_note"])}</p>')
        parts.append('<ul class="units">')
        for uid in row["units"]:
            u = units[uid]
            if u["kind"] == LINE:
                parts.append(f"<li><b>{esc(KIND_LABELS[LINE])}</b>: {esc(u['note'])}.</li>")
                continue
            e_text = esc(u[E]) or "<i>(nothing)</i>"
            hg_text = esc(u[HG]) or "<i>(nothing)</i>"
            parts.append(
                f"<li><b>{esc(KIND_LABELS[u['kind']])}</b>: "
                f"E <q>{e_text}</q>, Hg <q>{hg_text}</q>; "
                f"Skeat follows {esc(u['corpus_agrees'])}.</li>"
            )
        parts.append("</ul>")
        if "effects" in row:
            fx = row["effects"]
            parts.append(
                '<div class="scroll"><table><thead><tr><th></th><th>line scanned</th>'
                "<th>syllables</th>"
            )
            rhyme = fx.get("rhyme")
            if rhyme:
                parts.append(
                    f"<th>rhyme with {esc(rhyme['partner'])} "
                    f"<q>{esc(rhyme['partner_word'])}</q></th>"
                )
            parts.append("</tr></thead><tbody>")
            for sig, label in (("corpus", "Skeat"), (E, "with E"), (HG, "with Hg")):
                eff = fx[sig]
                cls = "ok" if eff["ok"] else "fail"
                cells = (
                    f'<tr class="{cls}"><td>{label}</td><td>{esc(eff["line"])}</td>'
                    f'<td class="v">{esc(_verdict(eff))}</td>'
                )
                if rhyme:
                    r = rhyme[sig]
                    cells += f"<td>{esc(r['word'])}: {esc(r['kind'].replace('_', ' '))}</td>"
                parts.append(cells + "</tr>")
            parts.append("</tbody></table></div>")
        parts.append("</section>")
    parts.append("</main></body></html>")
    return "\n".join(parts) + "\n"


_VARIANT_CSS = """
.var{border-top:1px solid var(--rule);padding:6px 0 10px}
.var h2{font-size:1rem;margin:4px 0}
.wits{display:grid;grid-template-columns:3.6em 1fr;gap:2px 10px}
.sig{color:var(--muted);font-size:.85rem}.wt{font-size:1.02rem}
.units{margin:6px 0;padding-left:1.2em;font-size:.92rem}
tr.ok .v{color:var(--ok)}tr.fail .v{color:var(--bad)}
"""


def variant_refs(report: dict[str, Any]) -> list[str]:
    """The references of every line with a substantive variant, in order."""
    return [row["ref"] for row in report["lines"] if row["units"]]


def select(report: dict[str, Any], ref: str | None = None, kind: str | None = None) -> list[str]:
    """The ids of the units for ``ref`` and of ``kind`` (each filter optional), in order."""
    if kind is not None and kind not in KINDS:
        raise CollationError(f"unknown kind {kind!r}; known: {', '.join(KINDS)}")
    if ref is not None and not any(row["ref"] == ref for row in report["lines"]):
        raise CollationError(f"no line {ref!r} in the collation")
    return [
        u["id"]
        for u in report["units"]
        if (ref is None or u["ref"] == ref) and (kind is None or u["kind"] == kind)
    ]


def format_text(report: dict[str, Any], ids: list[str] | None = None) -> str:
    """A terminal summary and one row per unit (all units, or those in ``ids``)."""
    s = report["summary"]
    rows = {row["ref"]: row for row in report["lines"]}
    out = [
        f"{report['text']}: {s['lines']} lines; E has {s[E]}, Hg {s[HG]}.",
        f"{s['lines_with_variants']} lines differ in substance: {s['units']} units ("
        + ", ".join(f"{k} {n}" for k, n in s["by_kind"].items())
        + ").",
        f"The corpus (Skeat) follows E {s['corpus_agrees'][E]}, Hg {s['corpus_agrees'][HG]}, "
        f"neither {s['corpus_agrees'][NEITHER]}.",
        f"Pass/fail verdict differs between the witnesses' readings: {len(s['metre_differs'])} "
        f"lines; rhyme differs: {', '.join(s['rhyme_differs']) or 'none'}.",
        "",
    ]
    wanted = set(ids) if ids is not None else None
    for u in report["units"]:
        if wanted is not None and u["id"] not in wanted:
            continue
        line = f"{u['ref']:<8} {u['kind']:<12} E: {u[E] or '-'} | Hg: {u[HG] or '-'}"
        line += f" | corpus follows {u['corpus_agrees']}"
        fx = rows[u["ref"]].get("effects")
        if fx:
            line += " | syllables " + "/".join(
                f"{k} {fx[k]['syllables']}{'' if fx[k]['ok'] else '!'}" for k in ("corpus", E, HG)
            )
            if u.get("touches_rhyme") and "rhyme" in fx:
                line += " | rhyme " + "/".join(f"{k} {fx['rhyme'][k]['kind']}" for k in (E, HG))
        out.append(line)
    return "\n".join(out) + "\n"
