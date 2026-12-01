"""A graded reading course through the General Prologue, generated from the project's data.

:func:`build` splits the General Prologue into short passages and makes one lesson of each, in
the order of the poem, so that the course covers every line exactly once. Passages follow the
pilgrim portraits recorded in ``src/chaucer/data/reconstruction.json`` (the narrative between
them makes passages of its own); a passage longer than :data:`MAX_LINES` is cut at the end of a
sentence nearest an even split, falling back to the end of a couplet. Each lesson holds:

- the passage, every line with its final -e marked as the validator reads it and its IPA from
  the cited pronunciation rules (the same IPA as ``corpus/ipa/gp.tsv``);
- the **new words**: every word form of the passage that no earlier lesson used, by frequency in
  the whole General Prologue (the frequency list of ``chaucer vocabulary``), with the glossary's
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
lesson and ``course.json``.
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
from pathlib import Path
from typing import Any
from urllib.parse import quote

from . import failures as failures_mod
from . import glossary as glossary_mod
from . import pronunciation as pron_mod
from . import rhyme as rhyme_mod
from .corpus import CorpusLine, parse_corpus, rhyme_pairs
from .middle_english import Lexicon, scan_line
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
    "feminine": "a feminine ending: eleven syllables, the last a final -e kept at the line end "
    "(Chaucer's -e is sounded there)",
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


def passages(
    lines: list[CorpusLine], portraits: list[dict[str, Any]], max_lines: int = MAX_LINES
) -> list[Passage]:
    """The course's passages: the portraits and the narrative between them, cut to size."""
    if max_lines < MIN_LINES:
        raise CourseError(f"max_lines must be at least {MIN_LINES}")
    seconds = {b.ref for _a, b in rhyme_pairs(lines)}
    pair_ends = {i + 1 for i, line in enumerate(lines) if line.ref in seconds}
    sentence_ends = {i + 1 for i, line in enumerate(lines) if SENTENCE_END.search(line.text)}
    out: list[Passage] = []
    for p in _spans(lines, portraits):
        out += _cut(p, pair_ends, sentence_ends, max_lines)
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


def build(
    corpus_path: Path | str = DEFAULT_CORPUS,
    report_path: Path | str = DEFAULT_REPORT,
    lexicon: Lexicon | None = None,
    seed: dict[str, glossary_mod.Gloss] | None = None,
    max_lines: int = MAX_LINES,
) -> dict[str, Any]:
    """The whole course as data (see the module docstring)."""
    corpus_path, report_path = Path(corpus_path), Path(report_path)
    data = corpus_path.read_bytes()
    lines = parse_corpus(data, corpus_path.stem)
    if not lines:
        raise CourseError(f"{corpus_path}: no verse lines")
    report = json.loads(report_path.read_text("utf-8"))
    if report.get("source", {}).get("sha256") not in (None, hashlib.sha256(data).hexdigest()):
        raise CourseError(f"{report_path} was made from another version of {corpus_path}")
    rows = _report_lines(report, lines)
    lex = merge(lexicon)
    seed = glossary_mod.load_seed() if seed is None else seed
    gloss = glossary_mod.build([(TEXT_ID, lines)], seed)
    entries = {e["form"]: e for e in gloss["entries"]}
    ipa_lines = pron_mod.transcribe_text(lines, [], lex)
    rhymes = rhyme_mod.build([(TEXT_ID, lines)], lex)["pairs"]
    rhyme_by_ref = {p["a"]["ref"]: p for p in rhymes}
    scans = [scan_line(line.text, lex) for line in lines]
    chosen = passages(lines, load_portraits(), max_lines)

    seen_forms: set[str] = set()
    seen_rules: set[str] = set()
    seen_features: set[str] = set()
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
            conflicts += [{"ref": li.ref, "kind": k, "detail": d} for k, d in li.conflicts]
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
                failing.append(
                    {
                        "ref": lines[i].ref,
                        "syllables": row["syllables"],
                        "reasons": row["reasons"],
                        "cause": name,
                        "recognised": bool(cause.get("recognised")),
                        "evidence": cause.get("evidence", []),
                    }
                )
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
                    }
                    for pr in pairs
                    if pr["kind"] in (rhyme_mod.E_DEPENDENT, rhyme_mod.NO_IPA_RHYME)
                ],
                "new_features": new_features,
            },
        }
        lesson["questions"] = _questions(
            lines, span, scans, rows, ipa_lines, new_words, new_rules, pairs, failing
        )
        lessons.append(lesson)
        seen_forms |= set(counts)
        seen_rules |= set(rule_examples)
        seen_features |= set(features)
    covered = [r["ref"] for lesson in lessons for r in lesson["lines"]]
    if covered != [line.ref for line in lines]:  # pragma: no cover - guarded by passages()
        raise CourseError("the lessons do not cover every line once, in order")
    return {
        "schema": SCHEMA,
        "text": TEXT_ID,
        "source": {
            "file": corpus_path.name,
            "sha256": hashlib.sha256(data).hexdigest(),
            "report": report_path.name,
        },
        "max_lines": max_lines,
        "totals": {
            "lessons": len(lessons),
            "lines": len(lines),
            "forms": len(entries),
            "glossed_forms": sum(1 for e in entries.values() if e["status"] == glossary_mod.SEEDED),
            "rules_used": len(seen_rules),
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
) -> list[dict[str, Any]]:
    """Self-check questions with answers read off the lesson's data."""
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
                    ask(
                        f"In {lines[i].ref}, is the final -e of *{token}* sounded or not?",
                        f"{_E_STATUS_TEXT[w.final_e].capitalize()}{nxt}; *{token}* has "
                        f"{w.syllables} syllable{'s' if w.syllables != 1 else ''} here.",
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
    # 6. a rhyme
    if pairs:
        pr = pairs[0]
        ask(
            f"Which word rhymes with *{pr['a']['word']}* ({pr['a']['ref']})? What kind of rhyme "
            "is it?",
            f"*{pr['b']['word']}* ({pr['b']['ref']}), on [{pr['sound']}]: "
            f"{_KIND_TEXT[pr['kind']]}.",
            pr["a"]["ref"],
            "rhyme index",
        )
    # 7. a failing line
    if failing:
        f = failing[0]
        evidence = f"; {f['evidence'][0]}" if f["evidence"] else ""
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


def _reader(ref: str) -> str:
    return f"../reader/gp.html#{quote(ref, safe='.')}"


def render_lesson(course: dict[str, Any], number: int, lexicon: Lexicon | None = None) -> str:
    """One printable lesson page."""
    esc = html.escape
    lessons = course["lessons"]
    lesson = lessons[number - 1]
    total = len(lessons)
    w, pr, me = lesson["words"], lesson["pronunciation"], lesson["metre"]
    lex = merge(lexicon)
    pager = ['<nav class="pager">']
    pager.append(
        f'<a href="{lesson_file(number - 1)}">&larr; Lesson {number - 1}</a>'
        if number > 1
        else "<span></span>"
    )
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
        f'<p class="muted">The General Prologue, {esc(lesson["start"])}&ndash;'
        f"{esc(lesson['end'])} ({me['lines']} lines). Lesson {number} of {total}. "
        f"{w['known_tokens']} of {w['tokens']} words "
        f"({_share(w['known_share'])}) are forms met in earlier lessons; {len(w['new'])} forms "
        f'are new. Read the lines in the <a href="{_reader(lesson["start"])}">read-aloud '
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
            f'<div class="line"><span class="ref">{esc(row["ref"])}</span>'
            f'<span class="text">{line_html(row["text"], scan)}</span>'
            f'<span class="v {"ok" if row["ok"] else "bad"}">{row["syllables"]} {mark}</span>'
            f'<span class="ipa">{esc(row["ipa"])}</span></div>'
        )
    body.append("<h2>New words</h2>")
    if w["new"]:
        body += [
            '<p class="muted">Every form this passage uses that no earlier lesson did, most '
            "frequent in the General Prologue first. A gloss is given only where the "
            "glossary's seed is sure of it; the rest are marked <em>needs verification</em>.</p>",
            '<div class="scroll"><table><thead><tr><th>Form</th><th>Gloss</th>'
            "<th>Here</th><th>In the GP</th><th>First</th></tr></thead><tbody>",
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
            ev = f": {esc(f['evidence'][0])}" if f["evidence"] else ""
            body.append(
                f"<li>{esc(f['ref'])}, {f['syllables']} syllables: "
                f"<code>{esc(f['cause'])}</code>{valid}{ev}</li>"
            )
        body.append("</ul>")
    if me["rhymes_to_note"]:
        body.append("<p>Rhymes to note:</p><ul>")
        body += [
            f"<li>{esc(x['a'])}&ndash;{esc(x['b'])} <em>{esc(x['words'][0])} / "
            f"{esc(x['words'][1])}</em>: {esc(_KIND_TEXT[x['kind']])}</li>"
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


def render_index(course: dict[str, Any]) -> str:
    """The course's contents page."""
    esc = html.escape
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
        '<div class="scroll"><table><thead><tr><th>Lesson</th><th>Passage</th><th>Lines</th>'
        "<th>New forms</th><th>Words known</th><th>New rules</th><th>Scan</th></tr></thead>"
        "<tbody>",
    ]
    for lesson in course["lessons"]:
        n = lesson["number"]
        body.append(
            f'<tr><td class="n">{n}</td><td><a href="{lesson_file(n)}">'
            f"{esc(lesson['title'])}</a></td><td>{esc(lesson['start'])}&ndash;"
            f'{esc(lesson["end"])}</td><td class="n">{len(lesson["words"]["new"])}</td>'
            f'<td class="n">{_share(lesson["words"]["known_share"])}</td>'
            f'<td class="n">{len(lesson["pronunciation"]["new_rules"])}</td>'
            f'<td class="n">{lesson["metre"]["passed"]}/{lesson["metre"]["lines"]}</td></tr>'
        )
    body.append("</tbody></table></div>")
    body.append(
        '<p class="muted">Text: W. W. Skeat (ed.), 1900, via Project Gutenberg #22120 '
        f"(<code>{esc(course['source']['file'])}</code>, SHA-256 "
        f"<code>{esc(course['source']['sha256'][:16])}&hellip;</code>). Pronunciation sources: "
        + "; ".join(esc(c) for c in course["sources"].values())
        + "</p>"
    )
    return _page("Reading the General Prologue", body)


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
