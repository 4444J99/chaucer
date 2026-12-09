"""Variant readings per corpus line: witnesses, editions, quoted evidence and confidence.

Where :mod:`chaucer.apparatus` documents one disputed passage at length, this module records
many small variation units across the corpus. Each entry ties one word or phrase of a corpus
line (the *lemma*, as Skeat prints it) to:

* the readings of named manuscripts (by siglum) as an editor reports them;
* what each edition prints there, with the edition's whole line quoted;
* the evidence for every statement: a source id, a locator and a verbatim quote;
* a confidence level whose meaning is defined in the data file itself.

The first set records what Skeat reports rather than silently claiming a fresh manuscript
collation. The second set quotes Furnivall's pinned diplomatic prints of Ellesmere and Hengwrt
directly. :func:`verify_against_corpus` checks that an entry still matches the verse it annotates
(the corpus edition's line is the corpus line, and every edition's reading occurs in that
edition's line).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from .corpus import CorpusLine

SCHEMA = "chaucer.variants/1"
CONFIDENCE_ORDER = ("low", "medium", "high")
WITNESS_KINDS = frozenset({"manuscript", "manuscript-group", "edition"})
READING_KINDS = frozenset({"reading", "omission"})


class VariantsError(ValueError):
    """Raised when variant data is malformed or disagrees with the corpus."""


@dataclass(frozen=True)
class Source:
    """A cited source: a full citation, where it was read, and the checksum of that copy."""

    id: str
    citation: str
    url: str
    sha256: str


@dataclass(frozen=True)
class Witness:
    """A manuscript, a group of manuscripts as an editor names it, or an edition."""

    siglum: str
    aliases: tuple[str, ...]
    kind: str
    label: str
    source_id: str
    locator: str


@dataclass(frozen=True)
class Reading:
    """One reported reading and the sigla that carry it (``omission``: they lack ``text``)."""

    kind: str
    text: str
    witnesses: tuple[str, ...]


@dataclass(frozen=True)
class EditionReading:
    """What one edition prints at the lemma, with its whole line quoted."""

    witness: str
    reading: str
    line: str
    emendation: bool
    source_id: str
    locator: str


@dataclass(frozen=True)
class Evidence:
    """A verbatim quote from a source, with a locator, supporting the entry."""

    source_id: str
    locator: str
    quote: str


@dataclass(frozen=True)
class VariantEntry:
    """One variation unit in one corpus line."""

    id: str
    ref: str
    lemma: str
    readings: tuple[Reading, ...]
    editions: tuple[EditionReading, ...]
    evidence: tuple[Evidence, ...]
    confidence: str
    note: str

    def edition(self, siglum: str) -> EditionReading | None:
        """The reading of the edition with this siglum, if the entry records it."""
        return next((e for e in self.editions if e.witness == siglum), None)

    def sigla(self) -> set[str]:
        """Every siglum the entry mentions, in readings or editions."""
        found = {s for r in self.readings for s in r.witnesses}
        return found | {e.witness for e in self.editions}


@dataclass(frozen=True)
class VariantSet:
    """A validated variants file."""

    corpus_id: str
    corpus_edition: str
    confidence_levels: dict[str, str]
    sources: dict[str, Source]
    witnesses: dict[str, Witness]
    entries: tuple[VariantEntry, ...]

    def resolve_siglum(self, name: str) -> str:
        """Return the canonical siglum for ``name`` or an alias; raise if unknown."""
        if name in self.witnesses:
            return name
        for w in self.witnesses.values():
            if name in w.aliases:
                return w.siglum
        raise VariantsError(f"unknown witness {name!r}; expected one of {sorted(self.witnesses)}")


def _str(obj: Any, key: str, where: str) -> str:
    value = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise VariantsError(f"{where}: {key!r} must be a non-empty string")
    return value


def _list(obj: Any, key: str, where: str) -> list[Any]:
    value = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(value, list) or not value:
        raise VariantsError(f"{where}: {key!r} must be a non-empty list")
    return value


def _strings(obj: Any, key: str, where: str) -> tuple[str, ...]:
    values = _list(obj, key, where)
    if not all(isinstance(v, str) and v.strip() for v in values):
        raise VariantsError(f"{where}: {key!r} must hold non-empty strings")
    if len(set(values)) != len(values):
        raise VariantsError(f"{where}: {key!r} has duplicates")
    return tuple(values)


def contains_phrase(line: str, phrase: str) -> int:
    """How many times ``phrase`` occurs in ``line`` as whole words, ignoring case."""
    pattern = rf"(?<![\w-]){re.escape(phrase)}(?![\w-])"
    return len(re.findall(pattern, line, re.IGNORECASE))


def validate_variants(data: Any) -> VariantSet:
    """Validate raw variants JSON and return a :class:`VariantSet`; raise :class:`VariantsError`."""
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise VariantsError(f"schema must be {SCHEMA!r}")
    corpus_id = _str(data, "corpus_id", "variants")
    corpus_edition = _str(data, "corpus_edition", "variants")

    levels = data.get("confidence_levels")
    if not isinstance(levels, dict) or set(levels) != set(CONFIDENCE_ORDER):
        raise VariantsError(f"confidence_levels must define exactly {list(CONFIDENCE_ORDER)}")
    for name in CONFIDENCE_ORDER:
        _str(levels, name, "confidence_levels")

    sources: dict[str, Source] = {}
    for i, raw in enumerate(_list(data, "sources", "variants")):
        sid = _str(raw, "id", f"sources[{i}]")
        if sid in sources:
            raise VariantsError(f"duplicate source id {sid!r}")
        sha = _str(raw, "sha256", f"source {sid}")
        if not re.fullmatch(r"[0-9a-f]{64}", sha):
            raise VariantsError(f"source {sid}: sha256 must be 64 lowercase hex digits")
        sources[sid] = Source(
            sid, _str(raw, "citation", f"source {sid}"), _str(raw, "url", f"source {sid}"), sha
        )

    def need_source(sid: str, where: str) -> str:
        if sid not in sources:
            raise VariantsError(f"{where}: unknown source_id {sid!r}")
        return sid

    witnesses: dict[str, Witness] = {}
    names: set[str] = set()
    for i, raw in enumerate(_list(data, "witnesses", "variants")):
        siglum = _str(raw, "siglum", f"witnesses[{i}]")
        where = f"witness {siglum}"
        aliases = tuple(raw.get("aliases", ()))
        if not all(isinstance(a, str) and a.strip() for a in aliases):
            raise VariantsError(f"{where}: aliases must be non-empty strings")
        for name in (siglum, *aliases):
            if name in names:
                raise VariantsError(f"{where}: siglum or alias {name!r} used twice")
            names.add(name)
        kind = _str(raw, "kind", where)
        if kind not in WITNESS_KINDS:
            raise VariantsError(f"{where}: unknown kind {kind!r}")
        witnesses[siglum] = Witness(
            siglum,
            aliases,
            kind,
            _str(raw, "label", where),
            need_source(_str(raw, "source_id", where), where),
            _str(raw, "locator", where),
        )
    if witnesses.get(corpus_edition) is None or witnesses[corpus_edition].kind != "edition":
        raise VariantsError(f"corpus_edition {corpus_edition!r} must be an edition witness")

    entries: list[VariantEntry] = []
    ids: set[str] = set()
    for i, raw in enumerate(_list(data, "entries", "variants")):
        eid = _str(raw, "id", f"entries[{i}]")
        where = f"entry {eid}"
        if eid in ids:
            raise VariantsError(f"duplicate entry id {eid!r}")
        ids.add(eid)

        readings: list[Reading] = []
        for r in _list(raw, "readings", where):
            kind = _str(r, "kind", where)
            if kind not in READING_KINDS:
                raise VariantsError(f"{where}: unknown reading kind {kind!r}")
            sigla = _strings(r, "witnesses", where)
            for s in sigla:
                if s not in witnesses:
                    raise VariantsError(f"{where}: reading cites unknown witness {s!r}")
                if witnesses[s].kind == "edition":
                    raise VariantsError(f"{where}: edition {s!r} belongs under 'editions'")
            readings.append(Reading(kind, _str(r, "text", where), sigla))
        if len(readings) < 2:
            raise VariantsError(f"{where}: a variation unit needs at least two readings")

        editions: list[EditionReading] = []
        for e in _list(raw, "editions", where):
            siglum = _str(e, "witness", where)
            if witnesses.get(siglum) is None or witnesses[siglum].kind != "edition":
                raise VariantsError(f"{where}: {siglum!r} is not an edition witness")
            if not isinstance(e.get("emendation"), bool):
                raise VariantsError(f"{where}: edition {siglum} 'emendation' must be a boolean")
            ed = EditionReading(
                siglum,
                _str(e, "reading", where),
                _str(e, "line", where),
                e["emendation"],
                need_source(_str(e, "source_id", where), where),
                _str(e, "locator", where),
            )
            if not contains_phrase(ed.line, ed.reading):
                raise VariantsError(f"{where}: {siglum} reading {ed.reading!r} not in its line")
            editions.append(ed)
        if len({e.witness for e in editions}) != len(editions):
            raise VariantsError(f"{where}: an edition is listed twice")

        lemma = _str(raw, "lemma", where)
        base = next((e for e in editions if e.witness == corpus_edition), None)
        if base is None:
            raise VariantsError(f"{where}: needs the corpus edition {corpus_edition!r}")
        if base.reading != lemma:
            raise VariantsError(f"{where}: lemma {lemma!r} != {corpus_edition} {base.reading!r}")

        evidence = tuple(
            Evidence(
                need_source(_str(ev, "source_id", where), where),
                _str(ev, "locator", where),
                _str(ev, "quote", where),
            )
            for ev in _list(raw, "evidence", where)
        )
        confidence = _str(raw, "confidence", where)
        if confidence not in CONFIDENCE_ORDER:
            raise VariantsError(f"{where}: confidence must be one of {list(CONFIDENCE_ORDER)}")
        entries.append(
            VariantEntry(
                eid,
                _str(raw, "ref", where),
                lemma,
                tuple(readings),
                tuple(editions),
                evidence,
                confidence,
                _str(raw, "note", where),
            )
        )
    return VariantSet(
        corpus_id,
        corpus_edition,
        {k: levels[k] for k in CONFIDENCE_ORDER},
        sources,
        witnesses,
        tuple(entries),
    )


def load_variants(path: Path | None = None) -> VariantSet:
    """Load and validate a variants file (the packaged General Prologue set by default)."""
    if path is None:
        text = resources.files("chaucer").joinpath("data/variants.json").read_text("utf-8")
    else:
        text = Path(path).read_text("utf-8")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise VariantsError(f"variants file is not valid JSON: {exc}") from exc
    return validate_variants(data)


def verify_against_corpus(variants: VariantSet, lines: list[CorpusLine]) -> None:
    """Raise unless every entry's ref is in ``lines`` and the corpus edition quotes it exactly."""
    by_ref = {line.ref: line.text for line in lines}
    for entry in variants.entries:
        text = by_ref.get(entry.ref)
        if text is None:
            raise VariantsError(f"entry {entry.id}: {entry.ref} not in corpus")
        base = entry.edition(variants.corpus_edition)
        assert base is not None  # guaranteed by validate_variants
        if base.line != text:
            raise VariantsError(
                f"entry {entry.id}: {variants.corpus_edition} line {base.line!r} "
                f"differs from corpus {entry.ref} {text!r}"
            )


def select(
    variants: VariantSet,
    ref: str | None = None,
    witness: str | None = None,
    min_confidence: str = "low",
    editions_differ: bool = False,
) -> list[VariantEntry]:
    """Entries filtered by ref, by a witness (siglum or alias), by confidence floor, and by
    whether the recorded editions print different readings."""
    if min_confidence not in CONFIDENCE_ORDER:
        raise VariantsError(f"min confidence must be one of {list(CONFIDENCE_ORDER)}")
    floor = CONFIDENCE_ORDER.index(min_confidence)
    siglum = variants.resolve_siglum(witness) if witness is not None else None
    chosen = []
    for e in variants.entries:
        if ref is not None and e.ref != ref:
            continue
        if siglum is not None and siglum not in e.sigla():
            continue
        if CONFIDENCE_ORDER.index(e.confidence) < floor:
            continue
        if editions_differ and len({ed.reading.lower() for ed in e.editions}) < 2:
            continue
        chosen.append(e)
    return chosen


def entry_to_dict(entry: VariantEntry) -> dict[str, Any]:
    """Plain-data form of an entry."""
    return {
        "id": entry.id,
        "ref": entry.ref,
        "lemma": entry.lemma,
        "confidence": entry.confidence,
        "readings": [
            {"kind": r.kind, "text": r.text, "witnesses": list(r.witnesses)} for r in entry.readings
        ],
        "editions": [
            {
                "witness": e.witness,
                "reading": e.reading,
                "line": e.line,
                "emendation": e.emendation,
                "source_id": e.source_id,
                "locator": e.locator,
            }
            for e in entry.editions
        ],
        "evidence": [
            {"source_id": ev.source_id, "locator": ev.locator, "quote": ev.quote}
            for ev in entry.evidence
        ],
        "note": entry.note,
    }


def _cited(entries: list[VariantEntry]) -> list[str]:
    ids = {ev.source_id for e in entries for ev in e.evidence}
    ids |= {ed.source_id for e in entries for ed in e.editions}
    return sorted(ids)


def dumps(variants: VariantSet, entries: list[VariantEntry]) -> str:
    """Deterministic JSON for the chosen entries, with the sources and levels they use."""
    payload = {
        "schema": SCHEMA,
        "corpus_id": variants.corpus_id,
        "corpus_edition": variants.corpus_edition,
        "confidence_levels": variants.confidence_levels,
        "entries": [entry_to_dict(e) for e in entries],
        "sources": {
            sid: {
                "citation": variants.sources[sid].citation,
                "url": variants.sources[sid].url,
                "sha256": variants.sources[sid].sha256,
            }
            for sid in _cited(entries)
        },
    }
    return json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def _reading_text(r: Reading) -> str:
    sigla = " ".join(r.witnesses)
    return f"om. {r.text} {sigla}" if r.kind == "omission" else f"{r.text} {sigla}"


def format_text(variants: VariantSet, entries: list[VariantEntry]) -> str:
    """Plain-text apparatus: one block per entry, then the sources cited."""
    out: list[str] = []
    for e in entries:
        out.append(f"{e.ref}  {e.lemma}]  {'; '.join(_reading_text(r) for r in e.readings)}")
        out.append(f"  id {e.id}  confidence {e.confidence}")
        for ed in e.editions:
            mark = " (emendation)" if ed.emendation else ""
            out.append(f"  {ed.witness}: {ed.reading}{mark}  | {ed.line}")
        for ev in e.evidence:
            out.append(f"  [{ev.source_id}, {ev.locator}] {ev.quote}")
        out.append(f"  Note: {e.note}")
        out.append("")
    if not entries:
        out.append("no entries match")
        out.append("")
    else:
        out.append(f"{len(entries)} entries. Sigla:")
        used = sorted({s for e in entries for s in e.sigla()})
        for s in used:
            out.append(f"  {s}: {variants.witnesses[s].label}")
        out.append("Sources:")
        for sid in _cited(entries):
            out.append(f"  {sid}: {variants.sources[sid].citation}")
        out.append("")
    return "\n".join(out)
