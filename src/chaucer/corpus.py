"""Corpus ingestion: run the final -e scansion validator over a file of verse lines.

Input format, one verse line per row; blank rows and rows starting with ``#`` are skipped:

* ``ref<TAB>text`` uses ``ref`` as the text reference;
* a row without a tab gets the reference ``<file stem>:<row number>`` (1-based, counting
  every row of the file).

A row ``# form: FORM PART...`` declares that the parts named (a part is the ref up to its first
``.`` or ``:``, so ``MLT`` for ``MLT.134``) are in a stanzaic form. Undeclared parts are heroic
couplets. The stanzaic forms are ``rhyme_royal`` (seven-line stanzas rhyming ababbcc) and
``sixain`` (six-line stanzas rhyming ababcb, the Clerk's Envoy), counted from each part's first
line, so a declared part must be a whole number of stanzas.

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
SCHEMES = {COUPLET: "aa", "rhyme_royal": "ababbcc", "sixain": "ababcb"}
STANZAIC = frozenset(SCHEMES) - {COUPLET}
FORM_ROW = re.compile(r"^#\s*form:\s*(?P<form>\S+)(?P<parts>(?:\s+\S+)*)\s*$")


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
        if form not in STANZAIC:
            raise CorpusError(f"row {number}: unknown stanzaic form {form!r}")
        if not parts:
            raise CorpusError(f"row {number}: form row names no part")
        for part in parts:
            if part in forms:
                raise CorpusError(f"row {number}: part {part!r} already has a form")
            forms[part] = form
    return forms


def _number_stanzas(lines: list[CorpusLine], forms: dict[str, str]) -> list[CorpusLine]:
    out: list[CorpusLine] = []
    counts: dict[str, int] = {}
    for line in lines:
        part = part_of(line.ref)
        form = forms.get(part)
        if form is None:
            out.append(line)
            continue
        size = len(SCHEMES[form])
        k = counts.get(part, 0)
        counts[part] = k + 1
        out.append(CorpusLine(line.ref, line.text, form, k // size + 1, k % size + 1))
    for part, form in forms.items():
        size = len(SCHEMES[form])
        if part not in counts:
            raise CorpusError(f"form row names part {part!r}, which has no lines")
        if counts[part] % size:
            raise CorpusError(
                f"part {part!r} has {counts[part]} lines, not a whole number of "
                f"{size}-line {form} stanzas"
            )
    return out


def parse_corpus(data: bytes, stem: str = "corpus") -> list[CorpusLine]:
    """Parse corpus bytes (UTF-8) into lines; raise :class:`CorpusError` on bad input."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CorpusError(f"corpus is not valid UTF-8: {exc}") from exc
    forms = _form_rows(text)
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
    if not lines:
        raise CorpusError("corpus has no verse lines")
    return _number_stanzas(lines, forms)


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
        size = len(SCHEMES[form])
        if form in STANZAIC:
            for line in run:
                if line.stanza_line == 1:
                    units.append([])
                units[-1].append(line)
        else:
            units.extend(run[i : i + size] for i in range(0, len(run), size))
    return units


def rhyme_pairs(lines: list[CorpusLine]) -> list[tuple[CorpusLine, CorpusLine]]:
    """Pairs of lines that rhyme by their form's scheme, in order.

    A couplet gives one pair; a rhyme-royal stanza (ababbcc) gives four: lines 1-3, 2-4, 4-5
    and 6-7, and a sixain (ababcb) three: lines 1-3, 2-4 and 4-6, each line paired with the next
    line on the same rhyme.
    """
    pairs: list[tuple[CorpusLine, CorpusLine]] = []
    for unit in rhyme_units(lines):
        scheme = SCHEMES[unit[0].form]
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

    Each line is scanned on its own, whatever its form: rhyme royal is pentameter like the
    couplets, so the same rules and the same 10/11 test apply. A line in a stanzaic part also
    records its ``form``, ``stanza`` and ``stanza_line``; ``parts`` gives the pass rate of each
    part (and, for a stanzaic part, how many stanzas pass in every line).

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
        verdict = validate(scan)
        row: dict[str, Any] = {
            "ref": line.ref,
            "text": line.text,
            "ok": verdict.ok,
            "kind": verdict.kind,
            "syllables": verdict.syllables,
            "reasons": list(verdict.reasons),
        }
        if not verdict.ok:
            diagnosis = diagnose(line.text, line.ref, lexicon, variants)
            assert diagnosis is not None
            row["cause"] = diagnosis.to_dict()
        if line.form in STANZAIC:
            row.update(form=line.form, stanza=line.stanza, stanza_line=line.stanza_line)
        results.append(row)
    passed = sum(1 for r in results if r["ok"])
    recognised = sum(1 for r in results if r.get("cause", {}).get("recognised"))
    total = len(results)
    return {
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


def ingest_file(path: Path, lexicon: Lexicon | None = None) -> dict[str, Any]:
    """Read a corpus file and ingest it."""
    return ingest(path.read_bytes(), path.name, path.stem, lexicon)


def dumps(report: dict[str, Any]) -> str:
    """Serialise a report deterministically."""
    return json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
