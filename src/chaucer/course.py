"""Graded reading courses through the General Prologue, Knight's Tale and Miller's Tale, from
the project's data.

:func:`build` splits a text (:data:`TEXTS`) into short passages and makes one lesson of each, in
the order of the poem, so that the course covers every line exactly once. In the General
Prologue the passages follow the pilgrim portraits recorded in
``src/chaucer/data/reconstruction.json`` (the narrative between them makes passages of its own);
in the Knight's Tale they follow Skeat's four parts (:data:`KNT_PARTS`). A passage longer than
:data:`MAX_LINES` is cut at the end of a sentence that closes a rhyme pair nearest an even split,
falling back to the end of a couplet. The Knight's Tale course continues the General Prologue
course: every word form, pronunciation rule and metrical feature the General Prologue uses counts
as met, so its lessons introduce only what is new after it. Each lesson holds:

- the passage, every line with its final -e marked as the validator reads it and its IPA from
  the cited pronunciation rules (the same IPA as ``corpus/ipa/gp.tsv`` and ``knt.tsv``);
- the **new words**: every word form of the passage that no earlier lesson used, by frequency in
  the whole text (the frequency list of ``chaucer vocabulary``), with the glossary's
  lemma, part of speech and gloss where the seed is sure of them and *needs verification*
  otherwise; nothing is guessed;
- the **pronunciation points**: every rule of :mod:`chaucer.pronunciation` that the passage uses
  for the first time in the course, with what it reads and writes, its citations and the first
  word in the passage it reads, and every line of the passage with a listed conflict;
- the **metrical points**: the passage's verdicts (lines that scan, masculine and feminine
  endings, the final -e's sounded, elided and kept at the line end), each failing line with the
  diagnosed cause from the committed scansion report, the passage's rhyme pairs by kind, and the
  metrical features met for the first time in the course;
- **self-check questions** whose answers are read off that data (syllable count and ending,
  what happens to a final -e, a gloss, a transcription, a rhyme, a failing line's cause), each
  answer naming the data it comes from.

Everything is computed from the corpus file, the seed glossary, the lexicon, the pronunciation
rules, the rhyme pairing and the committed scansion report; the output has no timestamps, so the
same input gives the same bytes. :func:`write` writes ``index.html``, one printable page per
lesson and ``course.json``: the General Prologue course in ``corpus/course/``, the Knight's Tale
course in ``corpus/course/knt/``, the Miller's course in ``corpus/course/mil/``, the Reeve's,
which answers the Miller's and continues all three, in ``corpus/course/rv/``, and the Cook's,
which completes Fragment I and continues all four, in ``corpus/course/ck/``.
"""

from __future__ import annotations

import hashlib
import html
import itertools
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from importlib import resources
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import quote

from . import failures as failures_mod
from . import glossary as glossary_mod
from . import pronunciation as pron_mod
from . import rhyme as rhyme_mod
from .corpus import CorpusLine, parse_corpus, rhyme_pairs
from .middle_english import Lexicon, scan_line, validate
from .middle_english.lexicon import merge
from .middle_english.phonology import WORD_RE
from .middle_english.scansion import (
    ABSENT,
    ELIDED_H,
    ELIDED_VOWEL,
    LINE_END,
    PRONOUNCED,
)
from .render import line_html

SCHEMA = "chaucer.course/1"
DEFAULT_CORPUS = "corpus/chaucer_gp_skeat.txt"
DEFAULT_REPORT = "corpus/chaucer_gp_skeat.report.json"
DEFAULT_OUTPUT = "corpus/course"
TEXT_ID = "gp"
MAX_LINES = 30  # a passage longer than this is cut
MIN_LINES = 6  # a shorter span joins its neighbour
SENTENCE_END = re.compile(r"[.?!][\"')\]]*\s*$")

# Metrical features, in the order a lesson lists them, with what each means.
FEATURES: dict[str, str] = {
    "masculine": "a masculine ending: ten syllables, the line ending on a stressed syllable",
    "feminine": "a feminine ending: eleven syllables, the last an unstressed weak syllable "
    "(the validator's test: a final -e kept at the line end, or an ending such as -er, -es, "
    "-en, as in brother)",
    "e_sounded": "a final -e sounded inside the line, as its own syllable",
    "e_elided_vowel": "a final -e elided before a word that begins with a vowel",
    "e_elided_h": "a final -e elided before h in a weak word (he, his, hath, have...) or a "
    "French word with a silent h",
    **{
        f"fail_{c}": f"a line that does not scan as printed: {d}"
        for c, d in failures_mod.DESCRIPTIONS.items()
    },
}
for _cause, _note in failures_mod.NOTES.items():
    FEATURES[f"fail_{_cause}"] = _note
_E_FEATURE = {PRONOUNCED: "e_sounded", ELIDED_VOWEL: "e_elided_vowel", ELIDED_H: "e_elided_h"}
_E_STATUS_TEXT = {
    PRONOUNCED: "sounded: it counts as a syllable",
    ELIDED_VOWEL: "elided before the vowel of the next word: it does not count",
    ELIDED_H: "elided before the weak or silent h of the next word: it does not count",
    LINE_END: "kept at the line end: the feminine ending",
}
_KIND_TEXT = {
    rhyme_mod.FEMININE: "a feminine rhyme: both words end in a sounded final -e",
    rhyme_mod.MASCULINE: "a masculine rhyme: neither word has a final -e",
    rhyme_mod.E_DEPENDENT: "it rhymes only with a final -e read the other way from the "
    "transcription",
    rhyme_mod.NO_IPA_RHYME: "the transcription does not make the two words rhyme",
}


class CourseError(ValueError):
    """Raised when the course cannot be built from the data."""


# Skeat's four parts of the Knight's Tale: (first line, title). He closes each part with a
# rubric, "EXPLICIT PRIMA PARS.   SEQUITUR PARS SECUNDA." before A 1355, "EXPLICIT SECUNDA PARS.
# SEQUITUR PARS TERCIA." before A 1881 and "EXPLICIT TERCIA PARS.   SEQUITUR PARS QUARTA." before
# A 2483 (Skeat, vol. 4, 1900, read in Project Gutenberg #22120, file 22120-8.txt, the SHA-256
# the corpus header records; the extraction drops the rubrics).
KNT_PARTS: tuple[tuple[str, str], ...] = (
    ("KnT.859", "Part One"),
    ("KnT.1355", "Part Two"),
    ("KnT.1881", "Part Three"),
    ("KnT.2483", "Part Four"),
)
KNT_PARTS_SOURCE = (
    "W. W. Skeat (ed.), The Complete Works of Geoffrey Chaucer, vol. 4, 2nd ed., 1900: the "
    "rubrics EXPLICIT PRIMA PARS, SECUNDA PARS and TERCIA PARS before A 1355, A 1881 and A 2483 "
    "(read in Project Gutenberg #22120, 22120-8.txt)"
)


@dataclass(frozen=True)
class CourseText:
    """A text with a course: where its data is, how it is named and what it continues."""

    id: str
    name: str  # as in a sentence: "the General Prologue"
    short: str  # a column heading: "In the GP"
    corpus: str
    report: str
    output: str
    reader: str  # the reader page, relative to the output directory
    parts: tuple[tuple[str, str], ...] = ()  # (first ref, title); empty: the GP portraits
    parts_source: str | None = None
    after: tuple[str, ...] = ()  # courses whose words, rules and features count as met

    @property
    def title(self) -> str:
        """The name at the start of a sentence."""
        return self.name[0].upper() + self.name[1:]


TEXTS: dict[str, CourseText] = {
    "gp": CourseText(
        id="gp",
        name="the General Prologue",
        short="GP",
        corpus=DEFAULT_CORPUS,
        report=DEFAULT_REPORT,
        output=DEFAULT_OUTPUT,
        reader="../reader/gp.html",
    ),
    "knt": CourseText(
        id="knt",
        name="the Knight's Tale",
        short="KnT",
        corpus="corpus/chaucer_knt_skeat.txt",
        report="corpus/chaucer_knt_skeat.report.json",
        output="corpus/course/knt",
        reader="../../reader/knt.html",
        parts=KNT_PARTS,
        parts_source=KNT_PARTS_SOURCE,
        after=("gp",),
    ),
    "mil": CourseText(
        id="mil",
        name="the Miller's Prologue and Tale",
        short="Mil",
        corpus="corpus/chaucer_mil_skeat.txt",
        report="corpus/chaucer_mil_skeat.report.json",
        output="corpus/course/mil",
        reader="../../reader/mil.html",
        parts=(("MilP.3109", "The Miller's Prologue"), ("MilT.3187", "The Miller's Tale")),
        parts_source=(
            "W. W. Skeat (ed.), The Complete Works of Geoffrey Chaucer, vol. 4, 2nd ed., "
            "1900: The Wordes bitwene the Host and the Millere, A 3109-3186, and The "
            "Milleres Tale, A 3187-3854 (Project Gutenberg #22120, 22120-8.txt)"
        ),
        after=("gp", "knt"),
    ),
    "rv": CourseText(
        id="rv",
        name="the Reeve's Prologue and Tale",
        short="Rv",
        corpus="corpus/chaucer_rv_skeat.txt",
        report="corpus/chaucer_rv_skeat.report.json",
        output="corpus/course/rv",
        reader="../../reader/rv.html",
        parts=(("RvP.3855", "The Reeve's Prologue"), ("RvT.3921", "The Reeve's Tale")),
        parts_source=(
            "W. W. Skeat (ed.), The Complete Works of Geoffrey Chaucer, vol. 4, 2nd ed., "
            "1900: The Prologe of the Reves Tale, A 3855-3920, and The Reves Tale, "
            "A 3921-4324 (Project Gutenberg #22120, 22120-8.txt)"
        ),
        after=("gp", "knt", "mil"),
    ),
    "ck": CourseText(
        id="ck",
        name="the Cook's Prologue and Tale",
        short="Ck",
        corpus="corpus/chaucer_ck_skeat.txt",
        report="corpus/chaucer_ck_skeat.report.json",
        output="corpus/course/ck",
        reader="../../reader/ck.html",
        parts=(("CkP.4325", "The Cook's Prologue"), ("CkT.4365", "The Cook's Tale")),
        parts_source=(
            "W. W. Skeat (ed.), The Complete Works of Geoffrey Chaucer, vol. 4, 2nd ed., "
            "1900: The Prologe of the Cokes Tale, A 4325-4364, and The Cokes Tale, "
            "A 4365-4422, which Skeat leaves unfinished (Project Gutenberg #22120, "
            "22120-8.txt)"
        ),
        after=("gp", "knt", "mil", "rv"),
    ),
}


@dataclass(frozen=True)
class Passage:
    """A run of consecutive lines with a title."""

    title: str
    start: int  # index of the first line in the text
    end: int  # index after the last line


# ---------------------------------------------------------------------------
# Passages
# ---------------------------------------------------------------------------


def load_portraits() -> list[dict[str, Any]]:
    """The General Prologue portraits recorded in the reconstruction data."""
    data = json.loads(
        resources.files("chaucer").joinpath("data/reconstruction.json").read_text("utf-8")
    )
    found: list[dict[str, Any]] = []

    def walk(obj: Any) -> None:
        if isinstance(obj, dict):
            for key, value in obj.items():
                if key == "portraits" and isinstance(value, list):
                    found.extend(value)
                else:
                    walk(value)
        elif isinstance(obj, list):
            for value in obj:
                walk(value)

    walk(data)
    if not found:
        raise CourseError("no portraits in reconstruction.json")
    return found


def _title(names: list[str], narrative: bool) -> str:
    if not names:
        return "Narrative"
    head = ("Portraits: " if len(names) > 1 else "Portrait: ") + ", ".join(names)
    return head + (", with narrative" if narrative else "")


def _spans(lines: list[CorpusLine], portraits: list[dict[str, Any]]) -> list[Passage]:
    """Portraits and the narrative between them; overlapping portraits are merged and a span
    shorter than :data:`MIN_LINES` joins the one before it (or after, at the start)."""
    index = {line.ref: i for i, line in enumerate(lines)}
    spans: list[tuple[int, int, list[str]]] = []
    for p in portraits:
        if p["start"] not in index or p["end"] not in index:
            raise CourseError(f"portrait {p['keyword']!r}: {p['start']}-{p['end']} not in the text")
        if p["keyword"] == p["keyword"].lower():
            continue  # a theme (the pilgrimage), not a portrait
        spans.append((index[p["start"]], index[p["end"]] + 1, [p["keyword"]]))
    spans.sort(key=lambda s: (s[0], s[1]))
    merged: list[tuple[int, int, list[str]]] = []
    for start, end, names in spans:
        if merged and start < merged[-1][1]:
            ms, me, mn = merged[-1]
            merged[-1] = (ms, max(me, end), mn + [n for n in names if n not in mn])
        else:
            merged.append((start, end, names))
    full: list[tuple[int, int, list[str], bool]] = []  # (start, end, names, has narrative)
    pos = 0
    for start, end, names in merged:
        if start > pos:
            full.append((pos, start, [], True))
        full.append((start, end, names, False))
        pos = end
    if pos < len(lines):
        full.append((pos, len(lines), [], True))
    joined: list[tuple[int, int, list[str], bool]] = []
    for span in full:
        if joined and (span[1] - span[0] < MIN_LINES or joined[-1][1] - joined[-1][0] < MIN_LINES):
            ps, _pe, pn, pnar = joined[-1]
            joined[-1] = (ps, span[1], pn + [n for n in span[2] if n not in pn], pnar or span[3])
        else:
            joined.append(span)
    return [Passage(_title(n, nar and bool(n)), s, e) for s, e, n, nar in joined]


def _cut(
    passage: Passage, ends: set[int], sentence_ends: set[int], max_lines: int
) -> list[Passage]:
    """``passage`` in as few parts of at most ``max_lines`` lines as it needs, each cut placed
    at a sentence end that closes a rhyme pair, else at the close of a rhyme pair, else
    anywhere, nearest an even split."""
    n = passage.end - passage.start
    if n <= max_lines:
        return [passage]
    parts = math.ceil(n / max_lines)
    cuts = [passage.start]
    for k in range(1, parts):
        target = passage.start + round(k * n / parts)
        lo = max(cuts[-1] + 1, passage.end - max_lines * (parts - k))
        hi = min(cuts[-1] + max_lines, passage.end - 1)
        order = sorted(range(lo, hi + 1), key=lambda c: (abs(c - target), c))
        best = next((c for c in order if c in ends and c in sentence_ends), None)
        best = best if best is not None else next((c for c in order if c in ends), order[0])
        cuts.append(best)
    cuts.append(passage.end)
    return [
        Passage(f"{passage.title} ({k + 1} of {parts})", a, b)
        for k, (a, b) in enumerate(itertools.pairwise(cuts))
    ]


def _cut_at_sentences(
    passage: Passage, ends: set[int], sentence_ends: set[int], max_lines: int
) -> list[Passage] | None:
    """``passage`` cut at closes of rhyme pairs (``ends``) into parts of :data:`MIN_LINES` to
    ``max_lines`` lines, with as few cuts as can be outside a sentence end, then as few parts as
    that allows, then as even as they can be (least squared distance from an even split, the
    earlier cut on a tie); None when no such cutting exists."""
    n = passage.end - passage.start
    if n <= max_lines:
        return [passage]
    stops = [*sorted(c for c in ends if passage.start < c < passage.end), passage.end]

    def mid(c: int) -> int:  # a cut that is not at a sentence end
        return int(c != passage.end and c not in sentence_ends)

    def reach(c: int) -> list[int]:
        return [a for a in [passage.start, *stops] if MIN_LINES <= c - a <= max_lines]

    # least (mid-sentence cuts, parts) to reach each stop
    least: dict[int, tuple[int, int]] = {passage.start: (0, 0)}
    for c in stops:
        options = [(least[a][0] + mid(c), least[a][1] + 1) for a in reach(c) if a in least]
        if options:
            least[c] = min(options)
    if passage.end not in least:
        return None
    bad, parts = least[passage.end]
    size = n / parts
    # best[k][c]: (mid-sentence cuts, cost, previous cut) of the best k parts ending at c
    best: list[dict[int, tuple[int, float, int]]] = [{passage.start: (0, 0.0, -1)}]
    for _k in range(parts):
        step: dict[int, tuple[int, float, int]] = {}
        for c in stops:
            options = [
                (b + mid(c), cost + (c - a - size) ** 2, a)
                for a in reach(c)
                if a in best[-1]
                for b, cost, _prev in [best[-1][a]]
            ]
            if options:
                step[c] = min(options)
        best.append(step)
    if best[-1][passage.end][0] != bad:  # pragma: no cover - the counts above guarantee it
        raise CourseError(f"{passage.title}: cutting failed")
    cuts = [passage.end]
    for k in range(parts, 0, -1):
        cuts.append(best[k][cuts[-1]][2])
    cuts.reverse()
    return [
        Passage(f"{passage.title} ({k + 1} of {parts})", a, b)
        for k, (a, b) in enumerate(itertools.pairwise(cuts))
    ]


def part_spans(lines: list[CorpusLine], parts: tuple[tuple[str, str], ...]) -> list[Passage]:
    """One span per part, from its first line to the line before the next part's."""
    index = {line.ref: i for i, line in enumerate(lines)}
    starts: list[int] = []
    for ref, title in parts:
        if ref not in index:
            raise CourseError(f"part {title!r}: {ref} not in the text")
        starts.append(index[ref])
    if not starts or starts[0] != 0 or starts != sorted(set(starts)):
        raise CourseError("the parts must start at the first line and follow in order")
    ends = [*starts[1:], len(lines)]
    return [Passage(t, a, b) for (_r, t), a, b in zip(parts, starts, ends, strict=True)]


def passages(
    lines: list[CorpusLine],
    portraits: list[dict[str, Any]],
    max_lines: int = MAX_LINES,
    parts: tuple[tuple[str, str], ...] = (),
) -> list[Passage]:
    """The course's passages, cut to size: the ``parts`` when given, each cut at closes of rhyme
    pairs with as few cuts outside a sentence end as ``max_lines`` allows; else the portraits and
    the narrative between them, cut nearest an even split."""
    if max_lines < MIN_LINES:
        raise CourseError(f"max_lines must be at least {MIN_LINES}")
    seconds = {b.ref for _a, b in rhyme_pairs(lines)}
    pair_ends = {i + 1 for i, line in enumerate(lines) if line.ref in seconds}
    sentence_ends = {i + 1 for i, line in enumerate(lines) if SENTENCE_END.search(line.text)}
    out: list[Passage] = []
    if not parts:
        for p in _spans(lines, portraits):
            out += _cut(p, pair_ends, sentence_ends, max_lines)
        return out
    for p in part_spans(lines, parts):
        sentences = _cut_at_sentences(p, pair_ends, sentence_ends, max_lines)
        out += sentences or _cut(p, pair_ends, sentence_ends, max_lines)
    return out


# ---------------------------------------------------------------------------
# Lessons
# ---------------------------------------------------------------------------


def _rule_dict(rule: pron_mod.Rule) -> dict[str, Any]:
    return {
        "id": rule.id,
        "category": rule.category,
        "reads": rule.reads,
        "writes": rule.writes,
        "cites": [{"source": k, "locator": loc} for k, loc in rule.cites],
    }


def _report_lines(report: dict[str, Any], lines: list[CorpusLine]) -> dict[str, dict[str, Any]]:
    rows = {r["ref"]: r for r in report["lines"]}
    for line in lines:
        row = rows.get(line.ref)
        if row is None or row["text"] != line.text:
            raise CourseError(f"{line.ref}: the scansion report does not match the corpus line")
    return rows


def met_in(course: dict[str, Any]) -> tuple[set[str], set[str], set[str]]:
    """The word forms, pronunciation rules and metrical features ``course`` introduces."""
    lessons = course["lessons"]
    return (
        {w["form"] for x in lessons for w in x["words"]["new"]},
        {r["id"] for x in lessons for r in x["pronunciation"]["new_rules"]},
        {f["feature"] for x in lessons for f in x["metre"]["new_features"]},
    )


def text_spec(text: str) -> CourseText:
    """The :class:`CourseText` named ``text``."""
    if text not in TEXTS:
        raise CourseError(f"no course for {text!r}; choose from {', '.join(TEXTS)}")
    return TEXTS[text]


def _accepted(detail: str, scan: Any, feet: int) -> str:
    """A final-e conflict detail ("12 syllables, 10 needed: ...") that names the count a
    feminine ending also accepts when the line has one."""
    target = 2 * feet
    if scan.feminine_ending:
        return detail.replace(
            f", {target} needed:", f", {target} needed (or {target + 1} with its feminine ending):"
        )
    return detail


def _cited_only(entry: dict[str, Any]) -> dict[str, Any]:
    """The glossary entry, or, for a seed row with no printed citation, the entry as needing
    verification with no gloss: the course shows a gloss only where a source backs it."""
    if entry["status"] == glossary_mod.SEEDED and not entry.get("source"):
        return {
            **entry,
            "status": glossary_mod.UNVERIFIED,
            "lemma": None,
            "pos": None,
            "gloss": None,
        }
    return entry


def build(
    corpus_path: Path | str | None = None,
    report_path: Path | str | None = None,
    lexicon: Lexicon | None = None,
    seed: dict[str, glossary_mod.Gloss] | None = None,
    max_lines: int = MAX_LINES,
    text: str = TEXT_ID,
    root: Path | str = ".",
) -> dict[str, Any]:
    """The whole course through ``text`` as data (see the module docstring). Paths default to
    the text's committed files under ``root``; a course that continues another builds that one
    from its committed files under ``root`` to know what was met there."""
    spec = text_spec(text)
    root = Path(root)
    corpus_path = Path(corpus_path) if corpus_path is not None else root / spec.corpus
    report_path = Path(report_path) if report_path is not None else root / spec.report
    data = corpus_path.read_bytes()
    lines = parse_corpus(data, corpus_path.stem)
    if not lines:
        raise CourseError(f"{corpus_path}: no verse lines")
    report = json.loads(report_path.read_text("utf-8"))
    if report.get("source", {}).get("sha256") not in (None, hashlib.sha256(data).hexdigest()):
        raise CourseError(f"{report_path} was made from another version of {corpus_path}")
    rows = _report_lines(report, lines)
    lex = merge(lexicon)
    variant_lex = pron_mod.effective_lexicon(lexicon)
    seed = glossary_mod.load_seed() if seed is None else seed
    gloss = glossary_mod.build([(spec.id, lines)], seed)
    entries = {e["form"]: _cited_only(e) for e in gloss["entries"]}
    ipa_lines = pron_mod.transcribe_text(lines, [], lex)
    rhymes = rhyme_mod.build([(spec.id, lines)], lex)["pairs"]
    rhyme_by_ref = {p["a"]["ref"]: p for p in rhymes}
    scans = [scan_line(line.text, lex) for line in lines]
    for line, scan in zip(lines, scans, strict=True):
        verdict, row = validate(scan, line.feet), rows[line.ref]
        if (row["ok"], row["kind"], row["syllables"]) != (
            verdict.ok,
            verdict.kind,
            verdict.syllables,
        ):
            raise CourseError(
                f"{line.ref}: {report_path} scans the line as {row['syllables']} syllables "
                f"({row['kind']}), the lexicon given as {verdict.syllables} ({verdict.kind}); "
                "give a report made with the same lexicon (--report)"
            )
    chosen = passages(lines, [] if spec.parts else load_portraits(), max_lines, spec.parts)

    seen_forms: set[str] = set()
    seen_rules: set[str] = set()
    seen_features: set[str] = set()
    used_rules: set[str] = set()
    before: list[dict[str, Any]] = []
    for prior in spec.after:
        forms, rules, feats = met_in(build(lexicon=lexicon, seed=seed, text=prior, root=root))
        before.append(
            {"text": prior, "forms": len(forms), "rules": len(rules), "features": len(feats)}
        )
        seen_forms |= forms
        seen_rules |= rules
        seen_features |= feats
    lessons: list[dict[str, Any]] = []
    for number, p in enumerate(chosen, start=1):
        span = range(p.start, p.end)
        refs = [lines[i].ref for i in span]
        # --- words
        tokens: list[tuple[str, str]] = []  # (form, ref)
        for i in span:
            tokens += [(f, lines[i].ref) for f in glossary_mod.words(lines[i].text)]
        counts = Counter(f for f, _ in tokens)
        known = sum(n for f, n in counts.items() if f in seen_forms)
        first_ref: dict[str, str] = {}
        for f, ref in tokens:
            first_ref.setdefault(f, ref)
        new_forms = sorted(
            (f for f in counts if f not in seen_forms),
            key=lambda f: (-entries[f]["count"], f),
        )
        new_words = [
            {
                "form": f,
                "count": counts[f],
                "count_in_text": entries[f]["count"],
                "first_ref": first_ref[f],
                "status": entries[f]["status"],
                "lemma": entries[f]["lemma"],
                "pos": entries[f]["pos"],
                "gloss": entries[f]["gloss"],
            }
            for f in new_forms
        ]
        # --- pronunciation
        rule_examples: dict[str, dict[str, str]] = {}
        conflicts: list[dict[str, str]] = []
        line_rows: list[dict[str, Any]] = []
        for i in span:
            li = ipa_lines[i]
            raw = WORD_RE.findall(lines[i].text)
            for token, w in zip(raw, li.words, strict=True):
                for rid in w.rules:
                    rule_examples.setdefault(
                        rid, {"word": token, "form": w.word, "ref": li.ref, "ipa": w.ipa}
                    )
            conflicts += [
                {"ref": li.ref, "kind": k, "detail": _accepted(d, scans[i], lines[i].feet)}
                for k, d in li.conflicts
            ]
        new_rules = [
            {**_rule_dict(r), "example": rule_examples[r.id]}
            for r in pron_mod.RULES
            if r.id in rule_examples and r.id not in seen_rules
        ]
        again = [r.id for r in pron_mod.RULES if r.id in rule_examples and r.id in seen_rules]
        # --- metre
        e_counts: Counter[str] = Counter()
        features: dict[str, str] = {}
        failing: list[dict[str, Any]] = []
        passed = masculine = feminine = 0
        for i in span:
            row = rows[lines[i].ref]
            scan = scans[i]
            words = WORD_RE.findall(lines[i].text)
            for token, w in zip(words, scan.words, strict=True):
                if w.final_e != ABSENT:
                    e_counts[w.final_e] += 1
                if w.final_e in _E_FEATURE:
                    features.setdefault(_E_FEATURE[w.final_e], f"{lines[i].ref} {token}")
            if row["ok"]:
                passed += 1
                masculine += row["kind"] == "masculine"
                feminine += row["kind"] == "feminine"
                features.setdefault(row["kind"], lines[i].ref)
            else:
                cause = row.get("cause") or {}
                name = cause.get("cause", "irregular")
                features.setdefault(f"fail_{name}", lines[i].ref)
                entry = {
                    "ref": lines[i].ref,
                    "syllables": row["syllables"],
                    "reasons": row["reasons"],
                    "cause": name,
                    "recognised": bool(cause.get("recognised")),
                    "evidence": cause.get("evidence", []),
                }
                taught = validate(scan_line(lines[i].text, variant_lex), lines[i].feet)
                if taught.syllables != row["syllables"]:
                    entry["with_spelling_variants"] = {
                        "syllables": taught.syllables,
                        "ok": taught.ok,
                        "words": _variant_words(lines[i], variant_lex, taught.syllables),
                    }
                failing.append(entry)
            line_rows.append(
                {
                    "ref": lines[i].ref,
                    "text": lines[i].text,
                    "ipa": ipa_lines[i].ipa,
                    "syllables": row["syllables"],
                    "ok": row["ok"],
                    "kind": row["kind"],
                }
            )
        pairs = [rhyme_by_ref[r] for r in refs if r in rhyme_by_ref]
        pair_kinds = Counter(pr["kind"] for pr in pairs)
        new_features = [
            {"feature": k, "means": FEATURES[k], "first": features[k]}
            for k in FEATURES
            if k in features and k not in seen_features
        ]
        lesson = {
            "number": number,
            "title": p.title,
            "start": refs[0],
            "end": refs[-1],
            "lines": line_rows,
            "words": {
                "tokens": sum(counts.values()),
                "forms": len(counts),
                "known_tokens": known,
                "known_share": round(known / sum(counts.values()), 4) if counts else None,
                "new": new_words,
            },
            "pronunciation": {
                "new_rules": new_rules,
                "rules_again": again,
                "conflicts": conflicts,
            },
            "metre": {
                "lines": len(refs),
                "passed": passed,
                "masculine": masculine,
                "feminine": feminine,
                "final_e": {
                    "sounded": e_counts[PRONOUNCED],
                    "elided_vowel": e_counts[ELIDED_VOWEL],
                    "elided_h": e_counts[ELIDED_H],
                    "line_end": e_counts[LINE_END],
                },
                "failing": failing,
                "rhymes": {k: pair_kinds.get(k, 0) for k in rhyme_mod.KINDS},
                "rhymes_to_note": [
                    {
                        "a": pr["a"]["ref"],
                        "b": pr["b"]["ref"],
                        "words": [pr["a"]["word"], pr["b"]["word"]],
                        "kind": pr["kind"],
                        "keys": pr["endings"],
                    }
                    for pr in pairs
                    if pr["kind"] in (rhyme_mod.E_DEPENDENT, rhyme_mod.NO_IPA_RHYME)
                ],
                "new_features": new_features,
            },
        }
        lesson["questions"] = _questions(
            lines,
            span,
            scans,
            rows,
            ipa_lines,
            new_words,
            new_rules,
            pairs,
            failing,
            continued=bool(spec.after),
        )
        lessons.append(lesson)
        seen_forms |= set(counts)
        seen_rules |= set(rule_examples)
        used_rules |= set(rule_examples)
        seen_features |= set(features)
    covered = [r["ref"] for lesson in lessons for r in lesson["lines"]]
    if covered != [line.ref for line in lines]:  # pragma: no cover - guarded by passages()
        raise CourseError("the lessons do not cover every line once, in order")
    course: dict[str, Any] = {
        "schema": SCHEMA,
        "text": spec.id,
        "source": {
            "file": corpus_path.name,
            "sha256": hashlib.sha256(data).hexdigest(),
            "report": report_path.name,
        },
        "max_lines": max_lines,
    }
    if spec.parts:
        course["parts"] = [
            {"title": t, "start": lines[p.start].ref, "end": lines[p.end - 1].ref}
            for (_r, t), p in zip(spec.parts, part_spans(lines, spec.parts), strict=True)
        ]
        course["parts_source"] = spec.parts_source
        last = {lines[p.end - 1].ref for p in part_spans(lines, spec.parts)}
        course["mid_sentence_cuts"] = [
            x["end"]
            for x in lessons
            if x["end"] not in last and not SENTENCE_END.search(x["lines"][-1]["text"])
        ]
        seconds = {b.ref for _a, b in rhyme_pairs(lines)}
        split = [x["end"] for x in lessons if x["end"] not in last and x["end"] not in seconds]
        if split:  # only a cap too small to keep every couplet whole puts a cut inside one
            course["pair_splits"] = split
    if before:
        course["continues"] = before
    return course | {
        "totals": {
            "lessons": len(lessons),
            "lines": len(lines),
            "forms": len(entries),
            "glossed_forms": sum(1 for e in entries.values() if e["status"] == glossary_mod.SEEDED),
            "rules_used": len(used_rules),
            "rules": len(pron_mod.RULES),
            "questions": sum(len(lesson["questions"]) for lesson in lessons),
        },
        "features": FEATURES,
        "sources": {s.key: s.citation for s in pron_mod.SOURCES},
        "lessons": lessons,
    }


def _questions(
    lines: list[CorpusLine],
    span: range,
    scans: list[Any],
    rows: dict[str, dict[str, Any]],
    ipa_lines: list[pron_mod.LineIPA],
    new_words: list[dict[str, Any]],
    new_rules: list[dict[str, Any]],
    pairs: list[dict[str, Any]],
    failing: list[dict[str, Any]],
    continued: bool = False,
) -> list[dict[str, Any]]:
    """Self-check questions with answers read off the lesson's data. In a course that continues
    another, where most rules were met before, a passage with no new rule is asked instead for
    the transcription of its first new word that a rule beyond the lexicon spells out."""
    out: list[dict[str, Any]] = []

    def ask(question: str, answer: str, ref: str, source: str) -> None:
        out.append({"question": question, "answer": answer, "ref": ref, "source": source})

    # 1. syllables and ending of the first line that scans
    for i in span:
        row = rows[lines[i].ref]
        if row["ok"]:
            ask(
                f"Count the syllables of {row['ref']} as the validator reads it, final -e's "
                "included. Is its ending masculine or feminine?",
                f"{row['syllables']} syllables; a {row['kind']} ending.",
                row["ref"],
                "scansion report",
            )
            break
    # 2. an elided final -e, 3. a sounded one inside the line
    for statuses in ((ELIDED_VOWEL, ELIDED_H), (PRONOUNCED,)):
        found = False
        for i in span:
            words = WORD_RE.findall(lines[i].text)
            for k, (token, w) in enumerate(zip(words, scans[i].words, strict=True)):
                if w.final_e in statuses:
                    nxt = f" (before *{words[k + 1]}*)" if k + 1 < len(words) else ""
                    where = (
                        f", the one before *{words[k + 1]}*"
                        if k + 1 < len(words) and words.count(token) > 1
                        else ""
                    )
                    ipa_n = ipa_lines[i].words[k].ipa.count(".") + 1
                    split = (
                        f" The IPA above splits *{token}* into {ipa_n} syllables: the rules "
                        "and the validator count it differently."
                        if ipa_n != w.syllables
                        else ""
                    )
                    ask(
                        f"In {lines[i].ref}, is the final -e of *{token}*{where} sounded or not?",
                        f"As the validator reads it, {_E_STATUS_TEXT[w.final_e]}{nxt}; "
                        f"*{token}* has {w.syllables} syllable{'s' if w.syllables != 1 else ''} "
                        f"here.{split}",
                        lines[i].ref,
                        "scansion",
                    )
                    found = True
                    break
            if found:
                break
    # 4. a gloss: the most frequent new word the glossary is sure of
    glossed = [w for w in new_words if w["status"] == glossary_mod.SEEDED]
    if glossed:
        w = glossed[0]
        head = w["lemma"] or w["form"]
        pos = f" ({w['pos']})" if w["pos"] else ""
        ask(
            f"What does *{w['form']}* mean (first in this passage at {w['first_ref']})?",
            f"{head}{pos}: {w['gloss']}.",
            w["first_ref"],
            "glossary seed",
        )
    # 5. a transcription: the first new rule's example word
    shown = [r for r in new_rules if r["id"] not in ("lexicon", "monosyllable")]
    if shown:
        r = shown[0]
        ex = r["example"]
        ask(
            f"How is *{ex['word']}* in {ex['ref']} pronounced? Which rule does it show?",
            f"[{ex['ipa']}]. Rule `{r['id']}`: {r['reads']} gives {r['writes']}.",
            ex["ref"],
            "pronunciation rules",
        )
    elif continued:
        fresh = {w["form"] for w in new_words}
        for i in span:
            raw = WORD_RE.findall(lines[i].text)
            hit = next(
                (
                    (token, w)
                    for token, w in zip(raw, ipa_lines[i].words, strict=True)
                    if w.word in fresh and set(w.rules) - {"lexicon", "monosyllable"}
                ),
                None,
            )
            if hit is not None:
                token, w = hit
                ask(
                    f"How is *{token}*, new in {lines[i].ref}, pronounced? Which rules give it?",
                    f"[{w.ipa}]. Rules: {', '.join(f'`{r}`' for r in w.rules)}.",
                    lines[i].ref,
                    "pronunciation rules",
                )
                break
    # 6. a rhyme
    if pairs:
        pr = pairs[0]
        ask(
            f"Which word rhymes with *{pr['a']['word']}* ({pr['a']['ref']})? What kind of rhyme "
            "is it?",
            f"*{pr['b']['word']}* ({pr['b']['ref']})"
            # the General Prologue course is kept byte for byte; it prints [None] for a pair
            # the transcription gives no rhyme sound
            + (f", on [{pr['sound']}]" if pr["sound"] is not None or not continued else "")
            + f": {_KIND_TEXT[pr['kind']]}"
            + (
                f" (the rhyme index compared the keys [{pr['endings'][0]}] and "
                f"[{pr['endings'][1]}])"
                if continued and pr["kind"] == rhyme_mod.NO_IPA_RHYME
                else ""
            )
            + ".",
            pr["a"]["ref"],
            "rhyme index",
        )
    # 7. a failing line
    if failing:
        f = failing[0]
        evidence = f"; {'; '.join(f['evidence'])}" if f["evidence"] else ""
        ask(
            f"{f['ref']} does not scan as printed ({f['syllables']} syllables). What is the "
            "diagnosed cause?",
            f"`{f['cause']}`: {failures_mod.DESCRIPTIONS.get(f['cause'], f['cause'])}{evidence}.",
            f["ref"],
            "scansion report (failure causes)",
        )
    return out


def dumps(course: dict[str, Any]) -> str:
    """Deterministic JSON text."""
    return json.dumps(course, indent=1, ensure_ascii=False) + "\n"


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

_CSS = """
:root{color-scheme:light dark;--bg:#faf7f0;--fg:#2a2520;--muted:#6f665b;--rule:#ddd5c6;
--accent:#7a4a1e;--ok:#2f6b3a;--bad:#a3342b;--sound:#d6ebd2;--lineend:#cfe0f3}
@media (prefers-color-scheme:dark){:root{--bg:#1c1a17;--fg:#ebe4d6;--muted:#a39a8b;
--rule:#3b362e;--accent:#d9a872;--ok:#7fc48b;--bad:#e57f74;--sound:#274a2d;--lineend:#23405e}}
*{box-sizing:border-box}
body{margin:0;padding:24px 16px 48px;background:var(--bg);color:var(--fg);
font:15px/1.5 Georgia,"Iowan Old Style",serif}
main{max-width:860px;margin:0 auto}h1{color:var(--accent);margin:0 0 4px;font-size:1.5rem}
h2{font-size:1.1rem;margin:1.4rem 0 .4rem;border-bottom:1px solid var(--rule)}
a{color:var(--accent)}.muted{color:var(--muted);font-size:.9rem}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.92rem}
th,td{padding:3px 6px;border-top:1px solid var(--rule);text-align:left;vertical-align:top}
td.n{text-align:right;font-variant-numeric:tabular-nums}td.u{color:var(--muted);font-style:italic}
.line{display:grid;grid-template-columns:5.2em 1fr 3.2em;gap:0 10px;padding:4px 0;
border-top:1px solid var(--rule)}
.ref{color:var(--muted);font-size:.85rem;font-variant-numeric:tabular-nums}
.ipa{grid-column:2;font-size:.88rem;color:var(--muted);
font-family:"Doulos SIL","Charis SIL","Gentium Plus","Noto Serif",serif}
.v{font-size:.8rem;text-align:right}.v.ok{color:var(--ok)}.v.bad{color:var(--bad)}
.e-sounded,.w-sounded{background:var(--sound);border-radius:2px}
.e-lineend,.w-lineend{background:var(--lineend);border-radius:2px}
.e-elided,.w-elided{text-decoration:line-through;color:var(--muted)}
ol.q li{margin:.3rem 0}.answers{margin-top:1.5rem}
nav.pager{display:flex;justify-content:space-between;gap:12px;margin:1rem 0;flex-wrap:wrap}
@media (max-width:520px){.line{grid-template-columns:4.4em 1fr}.v{grid-column:2;text-align:left}}
@media print{:root{--bg:#fff;--fg:#000;--muted:#444;--rule:#bbb;--accent:#000;--sound:#ddd;
--lineend:#eee}body{padding:0;font-size:10.5pt}nav.pager{display:none}a{color:#000;
text-decoration:none}.line,tr{break-inside:avoid}.answers{break-before:page}}
"""


def _md(text: str) -> str:
    """Escape ``text`` and render the *italic* and `code` marks the questions use."""
    out = html.escape(text, quote=False)
    out = re.sub(r"`([^`]+)`", r"<code>\1</code>", out)
    return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", out)


def _page(title: str, body: list[str]) -> str:
    return (
        "\n".join(
            [
                "<!doctype html>",
                '<html lang="en"><head><meta charset="utf-8">',
                '<meta name="viewport" content="width=device-width, initial-scale=1">',
                f"<title>{html.escape(title)}</title>",
                f"<style>{_CSS}</style></head><body><main>",
                *body,
                "</main></body></html>",
            ]
        )
        + "\n"
    )


def lesson_file(number: int) -> str:
    """The page name of lesson ``number``."""
    return f"lesson-{number:02d}.html"


def _reader(spec: CourseText, ref: str) -> str:
    return f"{spec.reader}#{quote(ref, safe='.')}"


def _variant_words(line: CorpusLine, variant_lex: Lexicon, taught: int) -> list[dict[str, str]]:
    """The spelling-variant words of ``line`` that change its syllable count.

    A word counts when it is one of :data:`pronunciation.SPELLING_VARIANTS`, is read from that
    built-in entry, and the line scans to a count other than ``taught`` (its count with every
    variant) once that one entry is taken out.
    """
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    for token in WORD_RE.findall(line.text):
        key = token.lower()
        if key in seen or key not in pron_mod.SPELLING_VARIANTS:
            continue
        seen.add(key)
        if variant_lex.get(key) != pron_mod.SPELLING_VARIANTS[key]:
            continue
        without = pron_mod._EffectiveLexicon(variant_lex)
        del without[key]
        if validate(scan_line(line.text, without), line.feet).syllables != taught:
            out.append({"word": token, "ipa": pron_mod.SPELLING_VARIANTS[key].ipa})
    return out


def _variant_examples(words: list[dict[str, str]]) -> str:
    """The note's example clause, naming the variants that changed this line's count."""
    named = ", ".join(f"{html.escape(w['word'])} [{html.escape(w['ipa'])}]" for w in words)
    return f"such as {named}" if named else "in this line"


def render_lesson(course: dict[str, Any], number: int, lexicon: Lexicon | None = None) -> str:
    """One printable lesson page."""
    esc = html.escape
    spec = text_spec(course["text"])
    lessons = course["lessons"]
    lesson = lessons[number - 1]
    total = len(lessons)
    w, pr, me = lesson["words"], lesson["pronunciation"], lesson["metre"]
    lex = merge(lexicon)
    pager = ['<nav class="pager">']
    if number > 1:
        pager.append(f'<a href="{lesson_file(number - 1)}">&larr; Lesson {number - 1}</a>')
    elif spec.after:
        prior = text_spec(spec.after[-1])
        pager.append(f'<a href="{_course_href(spec, prior)}">&larr; {esc(prior.title)}</a>')
    else:
        pager.append("<span></span>")
    pager.append('<a href="index.html">All lessons</a>')
    pager.append(
        f'<a href="{lesson_file(number + 1)}">Lesson {number + 1} &rarr;</a>'
        if number < total
        else "<span></span>"
    )
    pager.append("</nav>")
    body = list(pager)
    body += [
        f"<h1>Lesson {number}: {esc(lesson['title'])}</h1>",
        f'<p class="muted">{esc(spec.title)}, {esc(lesson["start"])}&ndash;'
        f"{esc(lesson['end'])} ({me['lines']} lines). Lesson {number} of {total}. "
        f"{w['known_tokens']} of {w['tokens']} words "
        f"({_share(w['known_share'])}) are forms met in earlier lessons"
        + "".join(f" (or in the course through {esc(text_spec(t).name)})" for t in spec.after)
        + f"; {len(w['new'])} forms "
        f'are new. Read the lines in the <a href="{_reader(spec, lesson["start"])}">read-aloud '
        "reader</a> to hear them.</p>",
        "<h2>The passage</h2>",
        '<p class="muted">Final -e: <span class="e-sounded">e</span> sounded, '
        '<span class="e-elided">e</span> elided, <span class="e-lineend">e</span> kept at the '
        "line end. Under each line, its IPA by the cited rules. On the right, the syllables "
        "the validator counts (&check; scans, &times; does not).</p>",
    ]
    for row in lesson["lines"]:
        scan = scan_line(row["text"], lex)
        mark = "&check;" if row["ok"] else "&times;"
        body.append(
            f'<div class="line" lang="enm"><span class="ref">{esc(row["ref"])}</span>'
            f'<span class="text">{line_html(row["text"], scan)}</span>'
            f'<span class="v {"ok" if row["ok"] else "bad"}">{row["syllables"]} {mark}</span>'
            f'<span class="ipa">{esc(row["ipa"])}</span></div>'
        )
    body.append("<h2>New words</h2>")
    if w["new"]:
        body += [
            '<p class="muted">Every form this passage uses that no earlier lesson did, most '
            f"frequent in {esc(spec.name)} first. A gloss is given only where the "
            "glossary's seed is sure of it; the rest are marked <em>needs verification</em>.</p>",
            '<div class="scroll"><table><thead><tr><th>Form</th><th>Gloss</th>'
            f"<th>Here</th><th>In the {esc(spec.short)}</th><th>First</th></tr></thead><tbody>",
        ]
        for nw in w["new"]:
            if nw["status"] == glossary_mod.SEEDED:
                head = esc(nw["lemma"] or nw["form"])
                pos = f" <i>{esc(nw['pos'])}</i>" if nw["pos"] else ""
                g = f"<td>{head}{pos}: {esc(nw['gloss'])}</td>"
            else:
                g = f'<td class="u">{esc(glossary_mod.UNVERIFIED)}</td>'
            body.append(
                f'<tr><td><b>{esc(nw["form"])}</b></td>{g}<td class="n">{nw["count"]}</td>'
                f'<td class="n">{nw["count_in_text"]}</td><td>{esc(nw["first_ref"])}</td></tr>'
            )
        body.append("</tbody></table></div>")
    else:
        body.append("<p>None: every form here was met in an earlier lesson.</p>")
    body.append("<h2>Pronunciation points</h2>")
    if pr["new_rules"]:
        body.append(
            '<p class="muted">Rules this passage uses for the first time in the course, each '
            "with the first word it reads here.</p><ul>"
        )
        for r in pr["new_rules"]:
            ex = r["example"]
            cites = "; ".join(f"{esc(c['source'])}, {esc(c['locator'])}" for c in r["cites"])
            body.append(
                f"<li><b>{esc(r['reads'])}</b>: {esc(r['writes'])}. "
                f"Here: <em>{esc(ex['word'])}</em> [{esc(ex['ipa'])}] ({esc(ex['ref'])}). "
                f'<span class="muted">Rule <code>{esc(r["id"])}</code>; {cites}.</span></li>'
            )
        body.append("</ul>")
    else:
        body.append("<p>No rule is new here.</p>")
    if pr["rules_again"]:
        body.append(
            f'<p class="muted">Rules met before and used again: '
            f"{', '.join(f'<code>{esc(r)}</code>' for r in pr['rules_again'])}.</p>"
        )
    if pr["conflicts"]:
        body.append(
            "<p>Lines whose transcription the rules leave open (listed, not guessed; a final -e "
            "written (ə) is undecided):</p><ul>"
        )
        body += [
            f"<li>{esc(c['ref'])}: <code>{esc(c['kind'])}</code>: {esc(c['detail'])}</li>"
            for c in pr["conflicts"]
        ]
        body.append("</ul>")
    fe = me["final_e"]
    body += [
        "<h2>Metrical points</h2>",
        f"<p>{me['passed']} of {me['lines']} lines scan as printed: {me['masculine']} with a "
        f"masculine ending, {me['feminine']} with a feminine one. Final -e: {fe['sounded']} "
        f"sounded inside the line, {fe['elided_vowel']} elided before a vowel, "
        f"{fe['elided_h']} elided before h, {fe['line_end']} kept at the line end. Rhyme pairs: "
        + ", ".join(f"{n} {esc(k.replace('_', ' '))}" for k, n in me["rhymes"].items())
        + ".</p>",
    ]
    if me["new_features"]:
        body.append("<p>Met for the first time in the course:</p><ul>")
        body += [
            f"<li>{esc(f['means'])} (first here: {esc(f['first'])})</li>"
            for f in me["new_features"]
        ]
        body.append("</ul>")
    if me["failing"]:
        body.append("<p>Lines that do not scan as printed, with the diagnosed cause:</p><ul>")
        for f in me["failing"]:
            valid = " (a recognised variant: valid)" if f["recognised"] else ""
            taught = f.get("with_spelling_variants")
            ev = f": {esc('; '.join(f['evidence']))}" if f["evidence"] else ""
            body.append(
                f"<li>{esc(f['ref'])}, {f['syllables']} syllables: "
                f"<code>{esc(f['cause'])}</code>{valid}{ev}"
                + (
                    f" (the report scans without the spelling variants this course teaches, "
                    f"{_variant_examples(taught['words'])}; with them the line counts "
                    f"{taught['syllables']} syllables and "
                    f"{'scans' if taught['ok'] else 'still does not scan'})"
                    if taught
                    else ""
                )
                + "</li>"
            )
        body.append("</ul>")
    if me["rhymes_to_note"]:
        body.append("<p>Rhymes to note:</p><ul>")
        body += [
            f"<li>{esc(x['a'])}&ndash;{esc(x['b'])} <em>{esc(x['words'][0])} / "
            f"{esc(x['words'][1])}</em>: {esc(_KIND_TEXT[x['kind']])} "
            f"(the rhyme index compared the keys [{esc(x['keys'][0])}] and "
            f"[{esc(x['keys'][1])}], which drop stress and length)</li>"
            for x in me["rhymes_to_note"]
        ]
        body.append("</ul>")
    body.append('<h2>Check yourself</h2><ol class="q">')
    body += [f"<li>{_md(q['question'])}</li>" for q in lesson["questions"]]
    body.append('</ol><section class="answers"><h2>Answers</h2><ol class="q">')
    body += [
        f'<li>{_md(q["answer"])} <span class="muted">({esc(q["source"])}, '
        f"{esc(q['ref'])})</span></li>"
        for q in lesson["questions"]
    ]
    body.append("</ol></section>")
    body += pager
    return _page(f"Lesson {number}: {lesson['title']}", body)


def _share(x: float | None) -> str:
    return "-" if x is None else f"{x:.2%}"


def _lessons_table(course: dict[str, Any]) -> list[str]:
    """The index's table of lessons and the note on the text and sources."""
    esc = html.escape
    out = [
        '<div class="scroll"><table><thead><tr><th>Lesson</th><th>Passage</th><th>Lines</th>'
        "<th>New forms</th><th>Words known</th><th>New rules</th><th>Scan</th></tr></thead>"
        "<tbody>"
    ]
    for lesson in course["lessons"]:
        n = lesson["number"]
        out.append(
            f'<tr><td class="n">{n}</td><td><a href="{lesson_file(n)}">'
            f"{esc(lesson['title'])}</a></td><td>{esc(lesson['start'])}&ndash;"
            f'{esc(lesson["end"])}</td><td class="n">{len(lesson["words"]["new"])}</td>'
            f'<td class="n">{_share(lesson["words"]["known_share"])}</td>'
            f'<td class="n">{len(lesson["pronunciation"]["new_rules"])}</td>'
            f'<td class="n">{lesson["metre"]["passed"]}/{lesson["metre"]["lines"]}</td></tr>'
        )
    out.append("</tbody></table></div>")
    out.append(
        '<p class="muted">Text: W. W. Skeat (ed.), 1900, via Project Gutenberg #22120 '
        f"(<code>{esc(course['source']['file'])}</code>, SHA-256 "
        f"<code>{esc(course['source']['sha256'][:16])}&hellip;</code>). Pronunciation sources: "
        + "; ".join(esc(c) for c in course["sources"].values())
        + "</p>"
    )
    return out


def _course_href(here: CourseText, there: CourseText) -> str:
    """The index page of the course through ``there``, from the directory of ``here``."""
    up = PurePosixPath(here.output).relative_to(DEFAULT_OUTPUT)
    back = "../" * len(up.parts)
    down = PurePosixPath(there.output).relative_to(DEFAULT_OUTPUT).as_posix()
    return back + ("" if down == "." else down + "/") + "index.html"


def _courses_html(here: CourseText) -> str:
    """The list of every course, this one unlinked."""
    items = []
    for spec in TEXTS.values():
        label = f"Reading {html.escape(spec.name)}"
        if spec.id == here.id:
            items.append(f"<li><b>{label}</b> (this course)</li>")
        else:
            items.append(f'<li><a href="{_course_href(here, spec)}">{label}</a></li>')
    return "<h2>The courses</h2><ol>" + "".join(items) + "</ol>"


def render_index(course: dict[str, Any]) -> str:
    """The course's contents page."""
    if course["text"] != TEXT_ID:
        return _render_continued_index(course)
    t = course["totals"]
    body = [
        "<h1>Reading the General Prologue: a graded course</h1>",
        f"<p>{t['lessons']} short lessons through all {t['lines']:,} lines of the General "
        "Prologue, in order: each takes one passage (a pilgrim's portrait, or the narrative "
        "between portraits) and gives its new words with their glosses, the pronunciation "
        "rules it uses for the first time, its metrical points, and questions to check "
        "yourself, with answers read off the project's data. Words, rules and metrical "
        "features are introduced once, in the lesson where they first occur, so the load "
        "falls as the course goes on.</p>",
        f'<p class="muted">{t["forms"]:,} word forms, {t["glossed_forms"]:,} of them glossed '
        f"by the seed glossary (the rest are marked needs verification); {t['rules_used']} of "
        f"the {t['rules']} pronunciation rules; {t['questions']} questions. Generated by "
        "<code>chaucer course</code> from the corpus, the glossary seed, the lexicon, the "
        "pronunciation rules, the rhyme pairs and the committed scansion report; print any "
        "page (the answers start on a new sheet).</p>",
        *_lessons_table(course),
    ]
    return _page("Reading the General Prologue", body)


def _render_continued_index(course: dict[str, Any]) -> str:
    """The contents page of a course that continues an earlier course."""
    esc = html.escape
    spec = text_spec(course["text"])
    t = course["totals"]
    new_forms = sum(len(x["words"]["new"]) for x in course["lessons"])
    new_rules = sum(len(x["pronunciation"]["new_rules"]) for x in course["lessons"])
    earlier = "the earlier course" if len(spec.after) == 1 else "the earlier courses"

    def _n(count: int, noun: str) -> str:
        return f"{count:,} {noun}{'' if count == 1 else 's'}"

    before = "; ".join(
        f"{_n(c['forms'], 'word form')}, {_n(c['rules'], 'pronunciation rule')} and "
        f"{_n(c['features'], 'metrical feature')} first met in the course through "
        f"{esc(text_spec(c['text']).name)}"
        for c in course.get("continues", [])
    )
    body = [
        f"<h1>Reading {esc(spec.name)}: a graded course</h1>",
        f"<p>{t['lessons']} short lessons through all {t['lines']:,} lines of {esc(spec.name)}, "
        "in order, continuing the course through "
        + " and ".join(esc(text_spec(a).name) for a in spec.after)
        + ". The passages follow the text's cited divisions, "
        + (
            f"{len(course['pair_splits'])} of the cuts ("
            + ", ".join(esc(r) for r in course["pair_splits"])
            + ") fall inside a rhyme pair because a cap of "
            f"{course['max_lines']} lines cannot keep every pair whole; the others are cut "
            "where a rhyme pair closes, "
            if course.get("pair_splits")
            else "each cut where a rhyme pair closes, "
        )
        + f"at the end of a sentence wherever one falls within {course['max_lines']} lines ("
        + (
            f"all but {mid}: " + ", ".join(esc(r) for r in course["mid_sentence_cuts"])
            if (mid := len(course.get("mid_sentence_cuts", [])))
            else "every cut"
        )
        + "); each lesson gives the passage's new words with their "
        "glosses, the pronunciation rules it uses for the first time, its metrical points, and "
        "questions to check yourself, with answers read off the project's data. Everything met "
        f"in {earlier} counts as met here ({before}), so a lesson introduces only what "
        "is new after it.</p>",
        f'<p class="muted">{t["forms"]:,} word forms in {esc(spec.name)}, {new_forms:,} of them '
        f"new after {earlier}; {t['glossed_forms']:,} of the tale's forms glossed by "
        f"the seed glossary (the rest are marked needs verification); {t['rules_used']} of the "
        f"{t['rules']} pronunciation rules, {new_rules} of them new here; {t['questions']} "
        "questions. Generated by <code>chaucer course --text "
        f"{esc(spec.id)}</code> from the corpus, the glossary seed, the lexicon, the "
        "pronunciation rules, the rhyme pairs and the committed scansion report; print any "
        "page (the answers start on a new sheet).</p>",
        _courses_html(spec),
    ]
    if course.get("parts"):
        body.append("<h2>Parts</h2><ul>")
        for part in course["parts"]:
            first = next(x["number"] for x in course["lessons"] if x["start"] == part["start"])
            body.append(
                f'<li><a href="{lesson_file(first)}">{esc(part["title"])}</a>: '
                f"{esc(part['start'])}&ndash;{esc(part['end'])}</li>"
            )
        body.append(f'</ul><p class="muted">Parts: {esc(course["parts_source"])}.</p>')
    body += [
        "<h2>Lessons</h2>",
        *_lessons_table(course),
    ]
    return _page(f"Reading {spec.title}", body)


def render(course: dict[str, Any], lexicon: Lexicon | None = None) -> dict[str, str]:
    """Every file of the course, ``{name: content}``."""
    files = {"index.html": render_index(course), "course.json": dumps(course)}
    for lesson in course["lessons"]:
        files[lesson_file(lesson["number"])] = render_lesson(course, lesson["number"], lexicon)
    return files


def write(files: dict[str, str], out_dir: Path | str) -> None:
    """Write the course files; stale lesson pages from an earlier, longer course are removed."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("lesson-*.html"):
        if old.name not in files:
            old.unlink()
    for name, content in files.items():
        (out / name).write_text(content, "utf-8")
