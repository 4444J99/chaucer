"""Metrical profile of every corpus text: the same measurements for each, and how each differs.

Every figure is a count over the verse lines of a committed text (prose parts are not verse and
are left out, as everywhere else), divided by a stated denominator. Nothing is interpreted: the
page reports measurements and where each text stands against the corpus, not why. The full
definitions and their limits are in ``docs/metrical-profile-methods.md`` and in the ``method``
block of the JSON; in brief:

``regular``
    lines that pass the validator (10 syllables, or feminine 11; a tail-rhyme line its own
    metre), from the committed report, over verse lines.
``headless`` / ``broken_backed``
    failing lines the committed report diagnoses as headless or broken-backed
    (:mod:`chaucer.failures`), over verse lines.
``feminine``
    lines whose last word ends on an unstressed schwa as transcribed (the scansion's
    feminine-ending flag), over verse lines.
``enjambment``
    lines with no punctuation at the line end in Skeat's text, over verse lines that are not the
    last of their part.
``elision``
    medial final -e's (a word with a final -e that is not the last word of the line) that the
    validator elides before a vowel or weak h, over all medial final -e's.
``final_e``
    counted syllables that are a sounded final -e (medial or at the line end), over all counted
    syllables.
``rhyme_repetition``
    rhyme positions (lines in at least one rhyme pair of their form's scheme) whose rhyme word
    already stood at an earlier rhyme position of the same text, over rhyme positions.
``rhyme_repetition_window``
    the same idea made independent of text length: one minus the mean share of distinct rhyme
    words in every run of :data:`WINDOW` consecutive rhyme positions (a moving-average type-token
    ratio).
``identical_rhyme``
    rhyme pairs whose two rhyme words are the same form, over rhyme pairs.

Each proportion carries its numerator, denominator and a 95% Wilson interval, so a short text's
figure can be read with its uncertainty. "How each differs" gives, for every text and metric, the
difference from the pooled corpus value and a z-score against the spread of the 25 text values,
and names each text's three largest deviations.

The figures come from the scansion engine and the committed reports; :func:`build` refuses a
report whose checksum does not match its text, and re-scans every line to check that it gives the
report's syllable count. Outputs are deterministic: :func:`dumps` and :func:`render_html`.
"""

from __future__ import annotations

import hashlib
import html
import json
import math
import statistics
from collections import Counter
from dataclasses import dataclass
from typing import Any

from .corpus import CorpusLine, rhyme_pairs, runs
from .failures import BROKEN_BACKED, HEADLESS
from .middle_english.lexicon import Lexicon, merge
from .middle_english.scansion import (
    ABSENT,
    ELIDED_H,
    ELIDED_VOWEL,
    LINE_END,
    PRONOUNCED,
    scan_line,
)
from .validation import words

SCHEMA = "chaucer.metrical-profile/1"
WINDOW = 40
TOP_DEVIATIONS = 3
Z95 = 1.959964

# Trailing characters that close a quotation, a parenthesis, an editorial bracket or Skeat's
# italics; they are stepped over before the line end is read.
CLOSERS = "'\"’”)]_ "
# A line whose last character (after the closers) is one of these is end-stopped. ``-`` is
# Skeat's dash (``Til on a day----``).
STOPS = frozenset(",;:.!?-")


@dataclass(frozen=True)
class Metric:
    """One measurement: its key, its column label and its definition."""

    key: str
    label: str
    definition: str
    numerator: str
    denominator: str


METRICS = (
    Metric(
        "regular",
        "Regular lines",
        "lines the validator passes: 10 syllables or a feminine 11 (a tail-rhyme line: its own "
        "metre), from the committed report",
        "lines passing the validator",
        "verse lines",
    ),
    Metric(
        "headless",
        "Headless",
        "failing lines the committed report diagnoses as headless: nine syllables in the "
        "pattern /x/x/x/x/, the first unstressed syllable missing",
        "headless lines",
        "verse lines",
    ),
    Metric(
        "broken_backed",
        "Broken-backed",
        "failing lines the committed report diagnoses as broken-backed: nine syllables, an "
        "iambic half-line then a stressed syllable across the caesura",
        "broken-backed lines",
        "verse lines",
    ),
    Metric(
        "feminine",
        "Feminine endings",
        "lines whose last word is polysyllabic and ends on an unstressed schwa as transcribed "
        "(the scansion's feminine-ending flag), whether or not the line passes",
        "lines with a feminine ending",
        "verse lines",
    ),
    Metric(
        "enjambment",
        "Enjambment",
        "lines with no punctuation mark (, ; : . ! ? or a dash) at the line end in Skeat's "
        "text, after stepping over closing quotes, brackets and italics marks",
        "run-on lines",
        "verse lines that are not the last line of their part",
    ),
    Metric(
        "elision",
        "Elision of final -e",
        "medial final -e's the validator elides, before a vowel or before h in a weak or "
        "French word",
        "elided medial final -e's",
        "medial final -e's (on words that are not the last of the line)",
    ),
    Metric(
        "final_e",
        "Final -e syllables",
        "counted syllables that are a sounded final -e, medial or at the line end",
        "sounded final -e syllables",
        "counted syllables",
    ),
    Metric(
        "rhyme_repetition",
        "Rhyme-word repetition",
        "rhyme positions whose rhyme word (the line's last word, normalised) already stood at "
        "an earlier rhyme position of the same text",
        "repeated rhyme words",
        "rhyme positions (lines in at least one rhyme pair)",
    ),
    Metric(
        "rhyme_repetition_window",
        f"Rhyme repetition per {WINDOW}",
        f"one minus the mean share of distinct rhyme words over every run of {WINDOW} "
        "consecutive rhyme positions (moving-average type-token ratio), independent of text "
        "length",
        f"repeated rhyme words per window of {WINDOW}",
        f"windows of {WINDOW} rhyme positions",
    ),
    Metric(
        "identical_rhyme",
        "Identical rhymes",
        "rhyme pairs whose two rhyme words are the same normalised form (rime riche on one "
        "spelling, or a word rhymed with itself)",
        "identical rhyme pairs",
        "rhyme pairs",
    ),
)
KEYS = tuple(m.key for m in METRICS)
# metrics that are a plain count over a count, with a Wilson interval
PROPORTIONS = tuple(k for k in KEYS if k != "rhyme_repetition_window")

LIMITS = (
    "The validator counts syllables and final -e; it does not test stress, so 'regular' means "
    "the right count, not the right rhythm, and a failing line is not a bad line.",
    "Headless and broken-backed are diagnosed only among lines that fail, by a stress pattern "
    "inferred from lexical stress and a list of function words; tail-rhyme lines are not tested "
    "for either, so Sir Thopas's figures cover its rhyme-royal Prologue only.",
    "Every final -e decision is the rule set's and the lexicon's, made once per spelling, not per "
    "manuscript or per line: the elision and final -e rates measure that model run over Skeat's "
    "spelling, and change if the lexicon changes.",
    "Feminine endings are read off the transcription: a word whose -e the lexicon silences (were) "
    "gives a masculine ending, and a hidden -e (ye, 'eye') none.",
    "Enjambment is read from Skeat's punctuation, which is editorial (1900), not Chaucer's or a "
    "scribe's; a line ending in no mark is counted as run-on even where the syntax pauses, and a "
    "comma counts as a stop even where the sense runs on.",
    "Rhyme words are compared as normalised spellings: two spellings of one word count as two, "
    "and homographs as one. The plain repetition rate rises with text length; the windowed rate "
    f"does not, but needs at least {WINDOW} rhyme positions.",
    "Texts differ in length by a factor of up to 47 (48 to 2,250 verse lines): the Wilson "
    "interval shows how far a short text's figure could move by chance. The z-score compares a "
    "text with the other texts, not with any standard of Chaucer's practice.",
    "Headless and broken-backed lines are rare (0 to 3 in a text), so one line moves a text's "
    "z-score for them by a whole standard deviation or more.",
    "A text is a unit of the edition (a tale with its links), so a figure mixes the forms in it: "
    "couplets, rhyme royal, the Monk's stanza and tail-rhyme are pooled within a text.",
)


class MetricsError(ValueError):
    """Raised for unusable input: duplicate ids, a stale report, or a scan that disagrees."""


def wilson(k: int, n: int) -> tuple[float, float] | None:
    """95% Wilson score interval for ``k`` successes in ``n`` trials (None when ``n`` is 0)."""
    if n == 0:
        return None
    p = k / n
    z2 = Z95 * Z95
    centre = (p + z2 / (2 * n)) / (1 + z2 / n)
    half = Z95 * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / (1 + z2 / n)
    return (round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4))


def end_stopped(text: str) -> bool:
    """True when the line ends in a punctuation mark (after closing quotes, brackets, italics)."""
    stripped = text.rstrip(CLOSERS)
    return bool(stripped) and stripped[-1] in STOPS


def window_repetition(rhyme_words: list[str], window: int = WINDOW) -> float | None:
    """One minus the moving-average type-token ratio of ``rhyme_words`` (None if too short)."""
    if len(rhyme_words) < window:
        return None
    counts = Counter(rhyme_words[:window])
    ratios = [len(counts) / window]
    for i in range(window, len(rhyme_words)):
        old = rhyme_words[i - window]
        counts[old] -= 1
        if not counts[old]:
            del counts[old]
        counts[rhyme_words[i]] += 1
        ratios.append(len(counts) / window)
    return round(1 - sum(ratios) / len(ratios), 4)


def _proportion(k: int, n: int) -> dict[str, Any]:
    return {
        "count": k,
        "of": n,
        "value": round(k / n, 4) if n else None,
        "ci95": wilson(k, n),
    }


def _causes(report: dict[str, Any]) -> dict[str, str]:
    return {
        row["ref"]: row["cause"]["cause"] for row in report["lines"] if row.get("cause") is not None
    }


def _counts(
    lines: list[CorpusLine], report: dict[str, Any], lex: Lexicon, text_id: str
) -> dict[str, Any]:
    """Raw counts for one text."""
    rows = {row["ref"]: row for row in report["lines"]}
    if [ln.ref for ln in lines] != [row["ref"] for row in report["lines"]]:
        raise MetricsError(f"{text_id}: the report's lines are not the text's verse lines")
    causes = _causes(report)
    c: Counter[str] = Counter()
    last_of_part = {run[-1].ref for _part, run in runs(lines)}
    for line in lines:
        scan = scan_line(line.text, lex)
        row = rows[line.ref]
        if scan.syllables != row["syllables"]:
            raise MetricsError(
                f"{line.ref}: scans {scan.syllables} syllables, the report {row['syllables']}; "
                "was the report made with another lexicon?"
            )
        c["lines"] += 1
        c["regular"] += row["ok"]
        c["headless"] += causes.get(line.ref) == HEADLESS
        c["broken_backed"] += causes.get(line.ref) == BROKEN_BACKED
        c["feminine"] += scan.feminine_ending
        if line.ref not in last_of_part:
            c["enjambment_of"] += 1
            c["enjambment"] += not end_stopped(line.text)
        c["syllables"] += scan.syllables
        for w in scan.words:
            if w.final_e == ABSENT:
                continue
            if w.final_e == LINE_END:
                c["final_e"] += 1
                continue
            c["medial_e"] += 1
            if w.final_e == PRONOUNCED:
                c["final_e"] += 1
            elif w.final_e == ELIDED_VOWEL:
                c["elided_vowel"] += 1
            elif w.final_e == ELIDED_H:
                c["elided_h"] += 1
    pairs = rhyme_pairs(lines)
    in_pair: set[str] = {ln.ref for pair in pairs for ln in pair}
    rhyme_words = []
    for line in lines:
        if line.ref in in_pair and (found := words(line.text)):
            rhyme_words.append(found[-1])
    seen: set[str] = set()
    repeated = 0
    for w in rhyme_words:
        repeated += w in seen
        seen.add(w)
    identical = 0
    for a, b in pairs:
        wa, wb = words(a.text), words(b.text)
        identical += bool(wa and wb and wa[-1] == wb[-1])
    return {
        "counts": dict(c),
        "rhyme_words": rhyme_words,
        "repeated": repeated,
        "pairs": len(pairs),
        "identical": identical,
    }


def _metrics(raw: dict[str, Any]) -> dict[str, Any]:
    c = raw["counts"]
    n = c.get("lines", 0)
    positions = len(raw["rhyme_words"])
    elided = c.get("elided_vowel", 0) + c.get("elided_h", 0)
    out = {
        "regular": _proportion(c.get("regular", 0), n),
        "headless": _proportion(c.get("headless", 0), n),
        "broken_backed": _proportion(c.get("broken_backed", 0), n),
        "feminine": _proportion(c.get("feminine", 0), n),
        "enjambment": _proportion(c.get("enjambment", 0), c.get("enjambment_of", 0)),
        "elision": _proportion(elided, c.get("medial_e", 0)),
        "final_e": _proportion(c.get("final_e", 0), c.get("syllables", 0)),
        "rhyme_repetition": _proportion(raw["repeated"], positions),
        "rhyme_repetition_window": {
            "value": window_repetition(raw["rhyme_words"]),
            "of": max(0, positions - WINDOW + 1),
        },
        "identical_rhyme": _proportion(raw["identical"], raw["pairs"]),
    }
    out["elision"]["before_vowel"] = c.get("elided_vowel", 0)
    out["elision"]["before_h"] = elided - c.get("elided_vowel", 0)
    return out


def _exact(metric: dict[str, Any]) -> float | None:
    """A metric's unrounded value (a proportion's count over its denominator)."""
    if "count" in metric:
        return metric["count"] / metric["of"] if metric["of"] else None
    return metric["value"]


def _top_rhyme_words(rhyme_words: list[str], k: int = 5) -> list[list[Any]]:
    counts = Counter(rhyme_words)
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [[w, n] for w, n in ranked[:k] if n > 1]


def build(
    texts: list[tuple[str, list[CorpusLine], dict[str, Any], bytes]],
    lexicon: Lexicon | None = None,
) -> dict[str, Any]:
    """The metrical profile of ``texts``: ``(text id, verse lines, report, text bytes)`` each.

    The report is the text's committed ``ingest-corpus`` report; its SHA-256 must match the text.
    """
    ids = [t[0] for t in texts]
    if dupes := sorted({t for t in ids if ids.count(t) > 1}):
        raise MetricsError(f"two inputs have the same text id: {dupes}")
    if "all" in ids:
        raise MetricsError("text id 'all' is reserved for the corpus figures; rename the file")
    if not texts:
        raise MetricsError("no texts")
    lex = merge(lexicon)
    raws = []
    for text_id, lines, report, data in texts:
        _check_fresh(text_id, report, data)
        raws.append((text_id, report["source"]["file"], _counts(lines, report, lex, text_id)))
    return _assemble(raws, list(LIMITS))


def _check_fresh(text_id: str, report: dict[str, Any], data: bytes) -> None:
    if report["source"]["sha256"] != hashlib.sha256(data).hexdigest():
        raise MetricsError(f"{text_id}: the report is stale (its SHA-256 is not the text's)")


def _assemble(raws: list[tuple[str, str, dict[str, Any]]], limits: list[str]) -> dict[str, Any]:
    """The profile of ``(id, file, raw counts)`` units: their metrics, the pooled corpus figures,
    the spread of the unit values and how each unit differs."""
    ids = [r[0] for r in raws]
    per_text: dict[str, Any] = {}
    pooled: Counter[str] = Counter()
    all_raw = {"counts": pooled, "rhyme_words": [], "repeated": 0, "pairs": 0, "identical": 0}
    for text_id, file, raw in raws:
        pooled.update(raw["counts"])
        all_raw["repeated"] += raw["repeated"]
        all_raw["pairs"] += raw["pairs"]
        all_raw["identical"] += raw["identical"]
        per_text[text_id] = {
            "file": file,
            "verse_lines": raw["counts"]["lines"],
            "rhyme_positions": len(raw["rhyme_words"]),
            "rhyme_pairs": raw["pairs"],
            "syllables": raw["counts"]["syllables"],
            "metrics": _metrics(raw),
            "top_rhyme_words": _top_rhyme_words(raw["rhyme_words"]),
            "_rhyme_words": raw["rhyme_words"],
        }
    corpus = _metrics(all_raw)
    # repetition is counted within a text (a word repeated across two texts is new in each), so
    # the corpus figure pools each text's own counts
    positions = sum(len(t["_rhyme_words"]) for t in per_text.values())
    corpus["rhyme_repetition"] = _proportion(all_raw["repeated"], positions)
    windows = [
        (t["metrics"]["rhyme_repetition_window"]["value"], t["metrics"]["rhyme_repetition_window"])
        for t in per_text.values()
    ]
    weighted = [(v, w["of"]) for v, w in windows if v is not None]
    total_w = sum(n for _, n in weighted)
    corpus["rhyme_repetition_window"] = {
        "value": round(sum(v * n for v, n in weighted) / total_w, 4) if total_w else None,
        "of": total_w,
    }
    for t in per_text.values():
        del t["_rhyme_words"]
    spread = {}
    stats: dict[str, tuple[float, float]] = {}
    for key in KEYS:
        exact = [_exact(t["metrics"][key]) for t in per_text.values()]
        values = [v for v in exact if v is not None]
        mean = statistics.fmean(values) if values else 0.0
        sd = statistics.pstdev(values) if len(values) > 1 else 0.0
        stats[key] = (mean, sd)
        spread[key] = {
            "min": round(min(values), 4) if values else None,
            "max": round(max(values), 4) if values else None,
            "mean_of_texts": round(mean, 4) if values else None,
            "sd_of_texts": round(sd, 4),
        }
    for t in per_text.values():
        diffs = {}
        for key in KEYS:
            v, ref = t["metrics"][key]["value"], corpus[key]["value"]
            if v is None or ref is None:
                diffs[key] = {"minus_corpus": None, "z": None}
                continue
            mean, sd = stats[key]
            z = (_exact(t["metrics"][key]) - mean) / sd if sd else 0.0
            diffs[key] = {"minus_corpus": round(v - ref, 4), "z": round(z, 2)}
        t["differs"] = diffs
        ranked = sorted(
            (k for k in KEYS if diffs[k]["z"] is not None),
            key=lambda k: (-abs(diffs[k]["z"]), KEYS.index(k)),
        )
        t["largest_deviations"] = ranked[:TOP_DEVIATIONS]
    return {
        "schema": SCHEMA,
        "texts": ids,
        "window": WINDOW,
        "method": {
            "metrics": {
                m.key: {
                    "label": m.label,
                    "definition": m.definition,
                    "numerator": m.numerator,
                    "denominator": m.denominator,
                }
                for m in METRICS
            },
            "interval": "95% Wilson score interval for each proportion",
            "differs": "minus_corpus: the text's value less the pooled corpus value; z: the "
            "text's value less the mean of the text values, over their population standard "
            "deviation",
            "corpus": "pooled counts over all texts; the windowed rhyme repetition is the mean "
            "of the texts' values weighted by their number of windows",
            "limits": limits,
        },
        "corpus": {
            "verse_lines": pooled["lines"],
            "rhyme_positions": sum(t["rhyme_positions"] for t in per_text.values()),
            "rhyme_pairs": all_raw["pairs"],
            "syllables": pooled["syllables"],
            "metrics": corpus,
            "spread": spread,
        },
        "by_text": per_text,
    }


def _merge(raws: list[dict[str, Any]]) -> dict[str, Any]:
    """Pool the raw counts of several texts' lines: counts and pairs add, rhyme words run on in
    order, and repetition stays counted within each text."""
    counts: Counter[str] = Counter()
    out: dict[str, Any] = {"rhyme_words": [], "repeated": 0, "pairs": 0, "identical": 0}
    for raw in raws:
        counts.update(raw["counts"])
        out["rhyme_words"] += raw["rhyme_words"]
        for key in ("repeated", "pairs", "identical"):
            out[key] += raw[key]
    out["counts"] = dict(counts)
    return out


def build_groups(
    texts: list[tuple[str, list[CorpusLine], dict[str, Any], bytes]],
    group_of: Any,
    order: list[str],
    limits: list[str],
    lexicon: Lexicon | None = None,
) -> dict[str, Any]:
    """The same profile with groups of lines as its units instead of texts.

    ``texts`` are as for :func:`build` (each report must match its text); ``group_of(text_id,
    line)`` names the group of each verse line, and every line of a part must fall in one group
    (so couplets and stanzas stay whole). ``order`` lists the groups in the order to report them;
    a group with no lines is an error, and so is a line in a group not in ``order``. Each group's
    counts pool its lines from every text; repetition of rhyme words is counted within a text.
    """
    if not texts:
        raise MetricsError("no texts")
    ids = [t[0] for t in texts]
    if dupes := sorted({t for t in ids if ids.count(t) > 1}):
        raise MetricsError(f"two inputs have the same text id: {dupes}")
    if "all" in order:
        raise MetricsError("group id 'all' is reserved for the corpus figures")
    lex = merge(lexicon)
    pieces: dict[str, list[dict[str, Any]]] = {g: [] for g in order}
    files: dict[str, list[str]] = {g: [] for g in order}
    for text_id, lines, report, data in texts:
        _check_fresh(text_id, report, data)
        if [ln.ref for ln in lines] != [row["ref"] for row in report["lines"]]:
            raise MetricsError(f"{text_id}: the report's lines are not the text's verse lines")
        rows = {row["ref"]: row for row in report["lines"]}
        chosen: dict[str, list[CorpusLine]] = {}
        for _part, run in runs(lines):
            groups = {group_of(text_id, ln) for ln in run}
            if len(groups) != 1:
                raise MetricsError(f"{text_id}: part {_part} falls in groups {sorted(groups)}")
            group = groups.pop()
            if group not in pieces:
                raise MetricsError(f"{text_id}: group {group!r} is not in the order")
            chosen.setdefault(group, []).extend(run)
        for group, sub in chosen.items():
            sub_report = {"lines": [rows[ln.ref] for ln in sub]}
            pieces[group].append(_counts(sub, sub_report, lex, text_id))
            files[group].append(report["source"]["file"])
    if empty := [g for g in order if not pieces[g]]:
        raise MetricsError(f"groups with no lines: {empty}")
    raws = [(g, ", ".join(files[g]), _merge(pieces[g])) for g in order]
    return _assemble(raws, limits)


def dumps(profile: dict[str, Any]) -> str:
    """Deterministic JSON."""
    return json.dumps(profile, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def _pct(v: float | None) -> str:
    return "n/a" if v is None else f"{100 * v:.2f}%"


def _pts(v: float | None) -> str:
    return "n/a" if v is None else f"{100 * v:+.2f}"


def format_text(profile: dict[str, Any], titles: dict[str, str] | None = None) -> str:
    """Plain-text comparison table for the command line."""
    titles = titles or {}
    heads = ["text", "lines", *KEYS]
    rows = [heads]
    for tid in [*profile["texts"], "all"]:
        t = profile["corpus"] if tid == "all" else profile["by_text"][tid]
        rows.append([tid, str(t["verse_lines"]), *(_pct(t["metrics"][k]["value"]) for k in KEYS)])
    widths = [max(len(r[i]) for r in rows) for i in range(len(heads))]
    out = ["  ".join(c.rjust(w) for c, w in zip(r, widths, strict=True)) for r in rows]
    out.append("")
    for tid in profile["texts"]:
        t = profile["by_text"][tid]
        corpus = profile["corpus"]["metrics"]
        bits = [
            f"{k} {_pct(t['metrics'][k]['value'])} (corpus {_pct(corpus[k]['value'])}, "
            f"z {t['differs'][k]['z']:+.2f})"
            for k in t["largest_deviations"]
        ]
        out.append(f"{titles.get(tid, tid)}: " + "; ".join(bits))
    return "\n".join(out) + "\n"


_CSS = """
:root{color-scheme:light dark;--bg:#faf7f0;--fg:#2a2520;--muted:#6f665b;--rule:#ddd5c6;
--accent:#7a4a1e;--hi:#8a3b12;--lo:#1f5a7a;--hibg:#f6e3d4;--lobg:#dcebf3}
@media (prefers-color-scheme:dark){:root{--bg:#1c1a17;--fg:#ebe4d6;--muted:#a39a8b;
--rule:#3b362e;--accent:#d9a872;--hi:#f0a878;--lo:#8cc4e6;--hibg:#4a2c1a;--lobg:#1a3442}}
body{margin:0;padding:24px 16px 48px;background:var(--bg);color:var(--fg);
font:14px/1.45 Georgia,"Iowan Old Style",serif}
main{max-width:1100px;margin:0 auto}h1,h2{color:var(--accent)}h1{margin:0 0 4px}
h2{margin-top:2em}h3{margin:1.4em 0 .3em;font-size:1rem}.muted{color:var(--muted)}
table{border-collapse:collapse;width:100%}
th,td{padding:3px 6px;border-top:1px solid var(--rule);text-align:left;vertical-align:top}
th{font-weight:normal;color:var(--muted);font-size:.85rem}
td.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
td.hi{background:var(--hibg);color:var(--hi)}td.lo{background:var(--lobg);color:var(--lo)}
tr.all td{font-weight:bold;border-top:2px solid var(--fg)}
.scroll{overflow-x:auto}dt{font-weight:bold;margin-top:.6em}dd{margin:0 0 0 1.2em}
.ci{color:var(--muted);font-size:.8rem}
@media print{:root{--bg:#fff;--fg:#000;--muted:#444;--rule:#bbb;--accent:#000;--hi:#000;
--lo:#000;--hibg:#eee;--lobg:#fff}body{padding:0;font-size:9pt}section{break-inside:avoid}}
"""

# |z| at or above this marks a cell in the comparison table
MARK_Z = 1.5


def render_html(
    profile: dict[str, Any],
    titles: dict[str, str] | None = None,
    *,
    title: str = "Metrical profile",
    intro: str | None = None,
    extra: str = "",
) -> str:
    """Self-contained HTML page: the comparison table, each text's differences, the methods.

    ``title`` and ``intro`` (HTML) replace the heading and the opening paragraph, and ``extra``
    (HTML) is inserted after the comparison table, for a profile whose units are not the Tales.
    """
    esc = html.escape
    titles = titles or {}
    corpus = profile["corpus"]
    labels = {m.key: m.label for m in METRICS}
    if intro is None:
        intro = (
            f"The same measurements for each of the {len(profile['texts'])} texts of Skeat's "
            f"<i>Canterbury Tales</i> ({corpus['verse_lines']} verse lines; prose is not "
            "scanned), and how each text differs from the corpus. Measurements only: each is "
            'defined under <a href="#methods">Methods</a> with its limits, and none is a '
            "judgement of the verse. The validator counts syllables and final -e; it does not "
            "test stress."
        )
    parts = [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{esc(title)}</title>",
        f"<style>{_CSS}</style></head><body><main>",
        f"<h1>{esc(title)}</h1>",
        f'<p class="muted">{intro}</p>',
        "<h2>Comparison</h2>",
        f'<p class="muted">Percentages of each metric\'s denominator. A shaded cell lies '
        f"{MARK_Z} or more standard deviations of the text values above (warm) or below (cool) "
        "their mean. The last row pools every text's counts.</p>",
        '<div class="scroll"><table><thead><tr><th>Text</th><th>Verse lines</th>',
        *(f"<th>{esc(labels[k])}</th>" for k in KEYS),
        "</tr></thead><tbody>",
    ]
    for tid in profile["texts"]:
        t = profile["by_text"][tid]
        cells = []
        for k in KEYS:
            m, d = t["metrics"][k], t["differs"][k]
            cls = "n"
            if d["z"] is not None and d["z"] >= MARK_Z:
                cls += " hi"
            elif d["z"] is not None and d["z"] <= -MARK_Z:
                cls += " lo"
            tip = f"z {d['z']:+.2f}" if d["z"] is not None else "too few rhyme positions"
            if m.get("ci95"):
                tip += f"; 95% interval {_pct(m['ci95'][0])} to {_pct(m['ci95'][1])}"
            cells.append(f'<td class="{cls}" title="{esc(tip)}">{_pct(m["value"])}</td>')
        parts.append(
            f'<tr><td><a href="#t-{esc(tid)}">{esc(titles.get(tid, tid))}</a></td>'
            f"<td class=n>{t['verse_lines']}</td>{''.join(cells)}</tr>"
        )
    parts.append(
        f'<tr class="all"><td>All texts</td><td class=n>{corpus["verse_lines"]}</td>'
        + "".join(f"<td class=n>{_pct(corpus['metrics'][k]['value'])}</td>" for k in KEYS)
        + "</tr>"
    )
    parts.append(
        '<tr><td class="muted">Range of the texts</td><td></td>'
        + "".join(
            f'<td class="n muted">{_pct(corpus["spread"][k]["min"])}–'
            f"{_pct(corpus['spread'][k]['max'])}</td>"
            for k in KEYS
        )
        + "</tr></tbody></table></div>"
    )
    if extra:
        parts.append(extra)

    parts += [
        "<h2>How each text differs</h2>",
        '<p class="muted">For each text, every metric with its count, its 95% interval, the '
        "difference from the pooled corpus value in percentage points and its z-score among "
        f"the texts. The {TOP_DEVIATIONS} largest deviations by |z| are listed first.</p>",
    ]
    for tid in profile["texts"]:
        t = profile["by_text"][tid]
        lead = "; ".join(
            f"{labels[k]} {_pct(t['metrics'][k]['value'])} against "
            f"{_pct(corpus['metrics'][k]['value'])} (z {t['differs'][k]['z']:+.2f})"
            for k in t["largest_deviations"]
        )
        top = ", ".join(f"{w} ×{n}" for w, n in t["top_rhyme_words"]) or "none repeated"
        parts += [
            f'<section><h3 id="t-{esc(tid)}">{esc(titles.get(tid, tid))}</h3>',
            f'<p><span class="muted">{esc(t["file"])}: {t["verse_lines"]} verse lines, '
            f"{t['rhyme_positions']} rhyme positions, {t['rhyme_pairs']} rhyme pairs, "
            f"{t['syllables']} counted syllables.</span> Largest deviations: {esc(lead)}. "
            f'<span class="muted">Most frequent rhyme words: {esc(top)}.</span></p>',
            '<div class="scroll"><table><thead><tr><th>Metric</th><th>Value</th><th>Count</th>'
            "<th>95% interval</th><th>Corpus</th><th>Difference (points)</th><th>z</th></tr>"
            "</thead><tbody>",
        ]
        for k in KEYS:
            m, d = t["metrics"][k], t["differs"][k]
            if k == "rhyme_repetition_window":
                count = f"{m['of']} windows"
                ci = "—"
            else:
                count = f"{m['count']} / {m['of']}"
                ci = f"{_pct(m['ci95'][0])}–{_pct(m['ci95'][1])}" if m["ci95"] else "—"
            z = "—" if d["z"] is None else f"{d['z']:+.2f}"
            parts.append(
                f"<tr><td>{esc(labels[k])}</td><td class=n>{_pct(m['value'])}</td>"
                f'<td class=n>{count}</td><td class="n ci">{ci}</td>'
                f"<td class=n>{_pct(corpus['metrics'][k]['value'])}</td>"
                f"<td class=n>{_pts(d['minus_corpus'])}</td><td class=n>{z}</td></tr>"
            )
        parts.append("</tbody></table></div></section>")

    method = profile["method"]
    parts += [
        '<h2 id="methods">Methods</h2>',
        '<p class="muted">Each metric is a count over a count. Everything is computed from the '
        "committed corpus text, its committed report (which must match the text's checksum) "
        "and the scansion engine with its default lexicon; every line is re-scanned and must "
        "give the report's syllable count. The full note is "
        "<code>docs/metrical-profile-methods.md</code>.</p>",
        "<dl>",
    ]
    for m in METRICS:
        parts.append(
            f"<dt>{esc(m.label)} <code>{m.key}</code></dt><dd>{esc(m.definition)}. "
            f"Numerator: {esc(m.numerator)}; denominator: {esc(m.denominator)}.</dd>"
        )
    parts += [
        "</dl>",
        f"<p>{esc(method['interval'][0].upper() + method['interval'][1:])}. Differences: "
        f"{esc(method['differs'])}. Corpus row: {esc(method['corpus'])}.</p>",
        "<h3>Limits</h3><ul>",
        *(f"<li>{esc(limit)}</li>" for limit in method["limits"]),
        "</ul></main></body></html>",
    ]
    return "\n".join(parts) + "\n"
