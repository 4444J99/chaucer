"""Corpus ingestion: run the final -e scansion validator over a file of verse lines.

Input format, one verse line per row; blank rows and rows starting with ``#`` are skipped:

* ``ref<TAB>text`` uses ``ref`` as the text reference;
* a row without a tab gets the reference ``<file stem>:<row number>`` (1-based, counting
  every row of the file).

A row ``# form: FORM PART...`` declares that the parts named (a part is the ref up to its first
``.`` or ``:``, so ``MLT`` for ``MLT.134``) are in a stanzaic form, or in prose. Undeclared parts
are heroic couplets. The fixed stanzaic forms are ``rhyme_royal`` (seven-line stanzas rhyming
ababbcc), ``sixain`` (six-line stanzas rhyming ababcb, the Clerk's Envoy) and ``monk_stanza``
(eight-line stanzas rhyming ababbcbc, the Monk's Tale), counted from each part's first line, so a
declared part must be a whole number of stanzas.

``tail_rhyme`` (Sir Thopas) has stanzas of varying length and metre, so each is declared by a row
``# stanza: REF SCHEME FEET``: the stanza opens at ``REF``, ``SCHEME`` gives each line's rhyme
letter and ``FEET`` each line's feet (``443443`` for tetrameter couplets with trimeter tails, a
``1`` for a bob). The stanzas must cover the part exactly, in order. A line's metre is its feet:
a tail-rhyme line is scanned against 8, 6 or 2 syllables (or one more, feminine), every other
verse line against pentameter.

``lyric`` (the short poems' ballades with their envoys, roundels and quatrains) uses the same
``# stanza:`` rows as tail-rhyme: each stanza of a lyric part is declared with its scheme and feet,
so a part can mix stanzas of different shapes (three ballade stanzas and a shorter envoy).

``prose`` parts (Melibee, the Parson's Tale and the Retraction, one row per numbered prose line
of the edition) are not verse: :func:`parse_corpus` leaves them out, so nothing scans them, and
:func:`parse_prose` returns them. A report lists them under ``prose`` with the reason.

The report is deterministic: no timestamps, sorted keys, and a SHA-256 of the input bytes so a
report can be tied to the exact corpus file. The validator is run unchanged; failures are
recorded, not corrected.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .middle_english import Lexicon, scan_line, validate

SCHEMA = "chaucer.corpus-report/1"
COUPLET = "heroic_couplet"
# form -> rhyme scheme of one unit; the unit's length is the scheme's length
SCHEMES = {
    COUPLET: "aa",
    "rhyme_royal": "ababbcc",
    "sixain": "ababcb",
    "monk_stanza": "ababbcbc",
}
TAIL_RHYME = "tail_rhyme"
LYRIC = "lyric"
# forms whose stanzas are each declared by a ``# stanza:`` row
DECLARED = frozenset({TAIL_RHYME, LYRIC})
PROSE = "prose"
STANZAIC = frozenset(SCHEMES) - {COUPLET} | DECLARED
FORM_ROW = re.compile(r"^#\s*form:\s*(?P<form>\S+)(?P<parts>(?:\s+\S+)*)\s*$")
STANZA_ROW = re.compile(r"^#\s*stanza:\s*(?P<ref>\S+)\s+(?P<scheme>[a-z]+)\s+(?P<feet>[1-9]+)\s*$")
PROSE_REASON = (
    "prose, not verse: excluded from verse scansion (the validator tests metrical lines, and a "
    "prose line has no metre to test)"
)


class CorpusError(ValueError):
    """Raised when a corpus file cannot be ingested."""


@dataclass(frozen=True)
class CorpusLine:
    """One corpus row: a reference label and its verse text."""

    ref: str
    text: str
    form: str = COUPLET
    # stanzaic forms only: the stanza's number within its part and the line's place in it (1-based)
    stanza: int | None = None
    stanza_line: int | None = None
    # stanzaic forms only: the stanza's rhyme scheme (one letter per line)
    scheme: str | None = None
    # the line's metre in feet: 5 (pentameter) except in tail-rhyme
    feet: int = 5


def part_of(ref: str) -> str:
    """The part a reference belongs to: everything before its first ``.`` or ``:``."""
    return re.split(r"[.:]", ref, maxsplit=1)[0]


def _form_rows(text: str) -> dict[str, str]:
    forms: dict[str, str] = {}
    for number, row in enumerate(text.splitlines(), start=1):
        if not re.match(r"\s*#\s*form:", row):
            continue
        m = FORM_ROW.match(row.strip())
        if not m:
            raise CorpusError(f"row {number}: malformed form row {row.strip()!r}")
        form, parts = m.group("form"), m.group("parts").split()
        if form not in STANZAIC and form != PROSE:
            raise CorpusError(f"row {number}: unknown stanzaic form {form!r}")
        if not parts:
            raise CorpusError(f"row {number}: form row names no part")
        for part in parts:
            if part in forms:
                raise CorpusError(f"row {number}: part {part!r} already has a form")
            forms[part] = form
    return forms


def _stanza_rows(text: str) -> dict[str, tuple[str, str]]:
    stanzas: dict[str, tuple[str, str]] = {}
    for number, row in enumerate(text.splitlines(), start=1):
        if not re.match(r"\s*#\s*stanza:", row):
            continue
        m = STANZA_ROW.match(row.strip())
        if not m or len(m.group("scheme")) != len(m.group("feet")):
            raise CorpusError(f"row {number}: malformed stanza row {row.strip()!r}")
        if m.group("ref") in stanzas:
            raise CorpusError(f"row {number}: a stanza already opens at {m.group('ref')!r}")
        stanzas[m.group("ref")] = (m.group("scheme"), m.group("feet"))
    return stanzas


@dataclass
class _Stanza:
    number: int
    scheme: str
    feet: str
    filled: int = 0


def _number_stanzas(
    lines: list[CorpusLine], forms: dict[str, str], stanzas: dict[str, tuple[str, str]]
) -> list[CorpusLine]:
    out: list[CorpusLine] = []
    counts: dict[str, int] = {}
    # tail-rhyme: the stanza open in each part
    open_: dict[str, _Stanza] = {}
    for line in lines:
        part = part_of(line.ref)
        form = forms.get(part, COUPLET)
        if line.ref in stanzas and form not in DECLARED:
            raise CorpusError(
                f"stanza row at {line.ref!r}, which is not in a tail-rhyme or lyric part"
            )
        counts[part] = counts.get(part, 0) + 1
        if form in (COUPLET, PROSE):
            out.append(CorpusLine(line.ref, line.text, form))
            continue
        if form in DECLARED:
            current = open_.get(part)
            if line.ref in stanzas:
                if current is not None and current.filled != len(current.scheme):
                    raise CorpusError(
                        f"stanza {current.number} of part {part!r} has {current.filled} lines, "
                        f"its scheme {current.scheme!r} {len(current.scheme)}"
                    )
                scheme, feet = stanzas[line.ref]
                current = open_[part] = _Stanza(current.number + 1 if current else 1, scheme, feet)
            elif current is None:
                raise CorpusError(f"{form} part {part!r} opens at {line.ref!r} with no stanza")
            k = current.filled
            if k >= len(current.scheme):
                raise CorpusError(f"{line.ref!r} runs past its stanza's scheme {current.scheme!r}")
            current.filled += 1
            out.append(
                CorpusLine(
                    line.ref,
                    line.text,
                    form,
                    current.number,
                    k + 1,
                    current.scheme,
                    int(current.feet[k]),
                )
            )
            continue
        scheme = SCHEMES[form]
        size = len(scheme)
        k = counts[part] - 1
        out.append(CorpusLine(line.ref, line.text, form, k // size + 1, k % size + 1, scheme))
    for part, form in forms.items():
        if part not in counts:
            raise CorpusError(f"form row names part {part!r}, which has no lines")
        if form == PROSE:
            continue
        if form in DECLARED:
            last = open_[part]
            if last.filled != len(last.scheme):
                raise CorpusError(
                    f"the last stanza of part {part!r} has {last.filled} lines, "
                    f"its scheme {last.scheme!r} {len(last.scheme)}"
                )
            continue
        size = len(SCHEMES[form])
        if counts[part] % size:
            raise CorpusError(
                f"part {part!r} has {counts[part]} lines, not a whole number of "
                f"{size}-line {form} stanzas"
            )
    return out


def _parse(data: bytes, stem: str) -> list[CorpusLine]:
    """Every row of the corpus, verse and prose, with its form."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CorpusError(f"corpus is not valid UTF-8: {exc}") from exc
    forms = _form_rows(text)
    stanzas = _stanza_rows(text)
    lines: list[CorpusLine] = []
    seen: set[str] = set()
    for number, row in enumerate(text.splitlines(), start=1):
        if not row.strip() or row.lstrip().startswith("#"):
            continue
        if "\t" in row:
            ref, _, body = row.partition("\t")
            ref, body = ref.strip(), body.strip()
            if not ref or not body:
                raise CorpusError(f"row {number}: empty reference or text")
        else:
            ref, body = f"{stem}:{number}", row.strip()
        if ref in seen:
            raise CorpusError(f"row {number}: duplicate reference {ref!r}")
        seen.add(ref)
        lines.append(CorpusLine(ref, body))
    unknown = sorted(set(stanzas) - seen)
    if unknown:
        raise CorpusError(f"stanza row names {unknown[0]!r}, which is not a line of the corpus")
    return _number_stanzas(lines, forms, stanzas)


def parse_corpus(data: bytes, stem: str = "corpus") -> list[CorpusLine]:
    """Parse corpus bytes (UTF-8) into verse lines; raise :class:`CorpusError` on bad input.

    Prose parts are checked but left out, so nothing downstream scans them: see
    :func:`parse_prose`.
    """
    lines = [ln for ln in _parse(data, stem) if ln.form != PROSE]
    if not lines:
        raise CorpusError("corpus has no verse lines")
    return lines


def parse_prose(data: bytes, stem: str = "corpus") -> list[CorpusLine]:
    """The prose lines of a corpus (parts declared ``# form: prose``), in order."""
    return [ln for ln in _parse(data, stem) if ln.form == PROSE]


def runs(lines: list[CorpusLine]) -> list[tuple[str, list[CorpusLine]]]:
    """Consecutive lines grouped by part, in file order."""
    out: list[tuple[str, list[CorpusLine]]] = []
    for line in lines:
        part = part_of(line.ref)
        if not out or out[-1][0] != part:
            out.append((part, []))
        out[-1][1].append(line)
    return out


def rhyme_units(lines: list[CorpusLine]) -> list[list[CorpusLine]]:
    """The lines in rhyme units: couplets (rows 1-2, 3-4, ... of each part) or stanzas.

    A couplet part with an odd number of lines leaves its last line as a unit of one.
    """
    units: list[list[CorpusLine]] = []
    for _part, run in runs(lines):
        form = run[0].form
        if form in STANZAIC:
            for line in run:
                if line.stanza_line == 1:
                    units.append([])
                units[-1].append(line)
        else:
            size = len(SCHEMES[form])
            units.extend(run[i : i + size] for i in range(0, len(run), size))
    return units


def rhyme_pairs(lines: list[CorpusLine]) -> list[tuple[CorpusLine, CorpusLine]]:
    """Pairs of lines that rhyme by their form's scheme, in order.

    A couplet gives one pair; a rhyme-royal stanza (ababbcc) gives four: lines 1-3, 2-4, 4-5
    and 6-7, a sixain (ababcb) three: lines 1-3, 2-4 and 4-6, and a Monk's stanza (ababbcbc)
    five: 1-3, 2-4, 4-5, 5-7 and 6-8, each line paired with the next line on the same rhyme. A
    tail-rhyme stanza is paired by its own declared scheme the same way.
    """
    pairs: list[tuple[CorpusLine, CorpusLine]] = []
    for unit in rhyme_units(lines):
        scheme = unit[0].scheme or SCHEMES[unit[0].form]
        if len(unit) != len(scheme):
            continue
        last: dict[str, CorpusLine] = {}
        for letter, line in zip(scheme, unit, strict=True):
            if letter in last:
                pairs.append((last[letter], line))
            last[letter] = line
    return pairs


def _parts(results: list[dict[str, Any]], lines: list[CorpusLine]) -> list[dict[str, Any]]:
    out = []
    by_ref = {r["ref"]: r for r in results}
    for part, run in runs(lines):
        rows = [by_ref[ln.ref] for ln in run]
        passed = sum(1 for r in rows if r["ok"])
        entry: dict[str, Any] = {
            "part": part,
            "first": run[0].ref,
            "last": run[-1].ref,
            "form": run[0].form,
            "total": len(rows),
            "passed": passed,
            "failed": len(rows) - passed,
            "pass_rate": round(passed / len(rows), 4),
        }
        if run[0].form in STANZAIC:
            stanzas: dict[int, bool] = {}
            for ln, r in zip(run, rows, strict=True):
                assert ln.stanza is not None
                stanzas[ln.stanza] = stanzas.get(ln.stanza, True) and r["ok"]
            entry["stanzas"] = len(stanzas)
            entry["stanzas_all_pass"] = sum(stanzas.values())
        out.append(entry)
    return out


def ingest(
    data: bytes, source_name: str, stem: str, lexicon: Lexicon | None = None
) -> dict[str, Any]:
    """Validate every line and return the report mapping.

    Each line is scanned on its own: rhyme royal, the sixain and the Monk's stanza are
    pentameter like the couplets, so the same rules and the same 10/11 test apply; a tail-rhyme
    line is tested against its own metre (8/9, 6/7 or 2/3 syllables) and also records ``feet``.
    A line in a stanzaic part also records its ``form``, ``stanza`` and ``stanza_line``;
    ``parts`` gives the pass rate of each part (and, for a stanzaic part, how many stanzas pass
    in every line).

    Prose parts are not scanned and are not in ``summary``: ``prose`` lists each one with its
    first and last ref, its line and word counts and the reason it is left out.

    Every failing line also carries a ``cause`` block from :func:`chaucer.failures.diagnose`, and
    ``causes`` counts and lists the failing lines under each cause. Headless and broken-backed
    lines are legitimate Chaucerian variants: the summary's ``recognised`` counts them as valid
    (``valid`` = ``passed`` + ``recognised``) and ``failed_excluding_recognised`` leaves them
    out, while ``passed``/``failed`` keep the validator's strict verdict.
    """
    from .failures import diagnose, summarise  # failures -> variants -> corpus: import late
    from .variants import load_variants

    variants = load_variants()
    results = []
    lines = parse_corpus(data, stem)
    for line in lines:
        scan = scan_line(line.text, lexicon)
        verdict = validate(scan, line.feet)
        row: dict[str, Any] = {
            "ref": line.ref,
            "text": line.text,
            "ok": verdict.ok,
            "kind": verdict.kind,
            "syllables": verdict.syllables,
            "reasons": list(verdict.reasons),
        }
        if not verdict.ok:
            diagnosis = diagnose(line.text, line.ref, lexicon, variants, line.feet)
            assert diagnosis is not None
            row["cause"] = diagnosis.to_dict()
        if line.form in STANZAIC:
            row.update(form=line.form, stanza=line.stanza, stanza_line=line.stanza_line)
        if line.form in DECLARED:
            row["feet"] = line.feet
        results.append(row)
    passed = sum(1 for r in results if r["ok"])
    recognised = sum(1 for r in results if r.get("cause", {}).get("recognised"))
    total = len(results)
    report: dict[str, Any] = {
        "schema": SCHEMA,
        "source": {"file": source_name, "sha256": hashlib.sha256(data).hexdigest()},
        "summary": {
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": round(passed / total, 4),
            "recognised": recognised,
            "failed_excluding_recognised": total - passed - recognised,
            "valid": passed + recognised,
            "valid_rate": round((passed + recognised) / total, 4),
        },
        "causes": summarise(results),
        "parts": _parts(results, lines),
        "lines": results,
    }
    prose = parse_prose(data, stem)
    if prose:
        report["prose"] = [
            {
                "part": part,
                "first": run[0].ref,
                "last": run[-1].ref,
                "lines": len(run),
                "words": sum(len(ln.text.split()) for ln in run),
                "reason": PROSE_REASON,
            }
            for part, run in runs(prose)
        ]
    return report


def ingest_file(path: Path, lexicon: Lexicon | None = None) -> dict[str, Any]:
    """Read a corpus file and ingest it."""
    return ingest(path.read_bytes(), path.name, path.stem, lexicon)


def dumps(report: dict[str, Any]) -> str:
    """Serialise a report deterministically."""
    return json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
