"""Sources and analogues of each tale, and the corpus evidence for pilgrims who tell no tale.

``src/chaucer/data/sources_analogues.json`` lists, for every tale in the tale-order catalogue,
the texts Chaucer worked from (``direct-source``), texts that tell the same story without being
shown to be his source (``analogue``), and texts whose relation to the tale scholars dispute
(``disputed``). Each entry names author, work, language and date and cites at least one
scholarly source from the file's own ``sources`` list; anything not verified is recorded in the
entry's ``uncertain`` list, and an entry with a non-empty list is reported as uncertain. Where
a committed corpus text points at its own source (the Knight's Tale names Statius), the line is
quoted.

For each General Prologue pilgrim who tells no tale (the catalogue's ``unassigned_pilgrims``),
the file quotes what the General Prologue says about them and what the links in the committed
corpus say: every quotation is a corpus reference and a verbatim part of that line.
:func:`check_quotations` verifies them against the corpus files, and :func:`check_link_silence`
verifies that a pilgrim recorded as absent from the links is not named in them.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from .corpus import parse_corpus, part_of
from .orders import OrderError, SourceRef, TaleOrderCatalogue, load_catalogue

SOURCES_SCHEMA = "chaucer.sources-analogues/1"
VIEW_SCHEMA = "chaucer.sources-view/1"
PILGRIM_VIEW_SCHEMA = "chaucer.pilgrim-evidence-view/1"
RELATIONSHIPS = ("direct-source", "analogue", "disputed")
PARTS = ("prologue", "tale")
# The link passages in the committed corpus: speech between the pilgrims outside the tales.
LINK_PARTS = ("MilP", "RvP", "CkP", "MLI", "MLE")
# The edition of the committed corpus, which every corpus quotation is from.
CORPUS_SOURCE = "skeat-1900"
_CORPUS_REF = re.compile(r"^[A-Za-z]+\.\d+[a-z]?$")


@dataclass(frozen=True)
class Citation:
    """A scholarly source for a claim, with where in it to look."""

    source_id: str
    locator: str


@dataclass(frozen=True)
class CorpusQuote:
    """A verbatim part of one committed corpus line, with what it shows."""

    ref: str
    quote: str
    note: str


@dataclass(frozen=True)
class SourceEntry:
    """One source or analogue of a tale."""

    id: str
    author: str
    work: str
    language: str
    date: str
    relationship: str
    part: str
    locator: str | None
    note: str
    citations: tuple[Citation, ...]
    corpus_evidence: tuple[CorpusQuote, ...]
    uncertain: tuple[str, ...]

    @property
    def certain(self) -> bool:
        """True when nothing about the entry is recorded as unverified."""
        return not self.uncertain


@dataclass(frozen=True)
class TaleNote:
    """A cited statement about a tale's sources as a whole (for example, that none is known)."""

    text: str
    citations: tuple[Citation, ...]
    uncertain: tuple[str, ...] = ()


@dataclass(frozen=True)
class TaleSources:
    """The sources and analogues of one tale."""

    work_id: str
    title: str
    teller: str
    notes: tuple[TaleNote, ...]
    entries: tuple[SourceEntry, ...]


@dataclass(frozen=True)
class PilgrimEvidence:
    """What the corpus says about a pilgrim who tells no tale."""

    pilgrim: str
    gp_order: int
    portrait_start: str
    portrait_end: str
    terms: tuple[str, ...]
    general_prologue: tuple[CorpusQuote, ...]
    links: tuple[CorpusQuote, ...]
    links_note: str
    not_this_pilgrim: tuple[CorpusQuote, ...]
    uncertain: tuple[str, ...]


@dataclass(frozen=True)
class SourcesData:
    """Validated sources-and-analogues data, tales in catalogue order."""

    sources: dict[str, SourceRef]
    relationships: dict[str, str]
    tales: dict[str, TaleSources]
    pilgrims: tuple[PilgrimEvidence, ...]

    def quotations(self) -> Iterable[tuple[str, CorpusQuote]]:
        """Every corpus quotation in the file, with a label saying where it is."""
        for tale in self.tales.values():
            for entry in tale.entries:
                for q in entry.corpus_evidence:
                    yield f"{tale.work_id}/{entry.id}", q
        for p in self.pilgrims:
            for section, quotes in (
                ("general_prologue", p.general_prologue),
                ("links", p.links),
                ("not_this_pilgrim", p.not_this_pilgrim),
            ):
                for q in quotes:
                    yield f"{p.pilgrim}/{section}", q


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def _obj(raw: Any, where: str, keys: set[str], required: set[str]) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise OrderError(f"{where} must be an object")
    unknown = set(raw) - keys
    if unknown:
        raise OrderError(f"{where} has unknown keys {sorted(unknown)}")
    missing = required - set(raw)
    if missing:
        raise OrderError(f"{where} is missing {sorted(missing)}")
    return raw


def _str(obj: dict[str, Any], key: str, where: str, *, optional: bool = False) -> str | None:
    val = obj.get(key)
    if val is None and optional:
        return None
    if not isinstance(val, str) or not val.strip():
        raise OrderError(f"{where}.{key} must be a non-empty string")
    return val


def _strs(obj: dict[str, Any], key: str, where: str, *, nonempty: bool = False) -> tuple[str, ...]:
    val = obj.get(key, [])
    if not isinstance(val, list) or not all(isinstance(v, str) and v.strip() for v in val):
        raise OrderError(f"{where}.{key} must be an array of non-empty strings")
    if nonempty and not val:
        raise OrderError(f"{where}.{key} must not be empty")
    return tuple(val)


def _citations(raw: Any, where: str, sources: dict[str, SourceRef]) -> tuple[Citation, ...]:
    if not isinstance(raw, list) or not raw:
        raise OrderError(f"{where}.citations must be a non-empty array")
    out = []
    for i, item in enumerate(raw):
        cw = f"{where}.citations[{i}]"
        item = _obj(item, cw, {"source_id", "locator"}, {"source_id", "locator"})
        sid = _str(item, "source_id", cw)
        if sid not in sources:
            raise OrderError(f"{cw}.source_id references unknown source {sid!r}")
        out.append(Citation(sid, _str(item, "locator", cw)))
    return tuple(out)


def _quotes(raw: Any, where: str, note_key: str = "note") -> tuple[CorpusQuote, ...]:
    if not isinstance(raw, list):
        raise OrderError(f"{where} must be an array")
    out = []
    for i, item in enumerate(raw):
        qw = f"{where}[{i}]"
        item = _obj(item, qw, {"ref", "quote", note_key}, {"ref", "quote", note_key})
        ref = _str(item, "ref", qw)
        if not _CORPUS_REF.match(ref):
            raise OrderError(f"{qw}.ref {ref!r} is not a corpus reference")
        out.append(CorpusQuote(ref, _str(item, "quote", qw), _str(item, note_key, qw)))
    return tuple(out)


_ENTRY_KEYS = {
    "id",
    "author",
    "work",
    "language",
    "date",
    "relationship",
    "part",
    "locator",
    "note",
    "citations",
    "corpus_evidence",
    "uncertain",
}


def _entry(raw: Any, where: str, sources: dict[str, SourceRef]) -> SourceEntry:
    raw = _obj(raw, where, _ENTRY_KEYS, _ENTRY_KEYS - {"locator", "corpus_evidence"})
    rel = _str(raw, "relationship", where)
    if rel not in RELATIONSHIPS:
        raise OrderError(f"{where}.relationship {rel!r} must be one of {list(RELATIONSHIPS)}")
    part = _str(raw, "part", where)
    if part not in PARTS:
        raise OrderError(f"{where}.part {part!r} must be one of {list(PARTS)}")
    return SourceEntry(
        id=_str(raw, "id", where),
        author=_str(raw, "author", where),
        work=_str(raw, "work", where),
        language=_str(raw, "language", where),
        date=_str(raw, "date", where),
        relationship=rel,
        part=part,
        locator=_str(raw, "locator", where, optional=True),
        note=_str(raw, "note", where),
        citations=_citations(raw.get("citations"), where, sources),
        corpus_evidence=_quotes(raw.get("corpus_evidence", []), f"{where}.corpus_evidence"),
        uncertain=_strs(raw, "uncertain", where),
    )


def _tale(
    work_id: str, raw: Any, catalogue: TaleOrderCatalogue, sources: dict[str, SourceRef]
) -> TaleSources:
    where = f"tales.{work_id}"
    raw = _obj(raw, where, {"notes", "entries"}, {"entries"})
    notes_raw = raw.get("notes", [])
    if not isinstance(notes_raw, list):
        raise OrderError(f"{where}.notes must be an array")
    notes = []
    for i, n in enumerate(notes_raw):
        nw = f"{where}.notes[{i}]"
        n = _obj(n, nw, {"text", "citations", "uncertain"}, {"text", "citations"})
        notes.append(
            TaleNote(
                _str(n, "text", nw),
                _citations(n.get("citations"), nw, sources),
                _strs(n, "uncertain", nw),
            )
        )
    entries_raw = raw["entries"]
    if not isinstance(entries_raw, list):
        raise OrderError(f"{where}.entries must be an array")
    entries = tuple(_entry(e, f"{where}.entries[{i}]", sources) for i, e in enumerate(entries_raw))
    ids = [e.id for e in entries]
    if len(set(ids)) != len(ids):
        raise OrderError(f"{where}: duplicate entry ids")
    if not entries and not notes:
        raise OrderError(f"{where} needs entries or a cited note saying why there are none")
    work = catalogue.works[work_id]
    return TaleSources(work_id, work.title, work.teller, tuple(notes), entries)


_PILGRIM_KEYS = {
    "pilgrim",
    "gp_order",
    "portrait",
    "terms",
    "general_prologue",
    "links",
    "links_note",
    "not_this_pilgrim",
    "uncertain",
}


def _pilgrim(raw: Any, where: str) -> PilgrimEvidence:
    raw = _obj(raw, where, _PILGRIM_KEYS, _PILGRIM_KEYS - {"not_this_pilgrim", "uncertain"})
    gp_order = raw["gp_order"]
    if not isinstance(gp_order, int) or isinstance(gp_order, bool):
        raise OrderError(f"{where}.gp_order must be an integer")
    portrait = _obj(raw["portrait"], f"{where}.portrait", {"start", "end"}, {"start", "end"})
    gp = _quotes(raw["general_prologue"], f"{where}.general_prologue", "says")
    if not gp:
        raise OrderError(f"{where}.general_prologue must not be empty")
    for q in gp:
        if not q.ref.startswith("GP."):
            raise OrderError(f"{where}.general_prologue ref {q.ref!r} is not a GP line")
    links = _quotes(raw["links"], f"{where}.links", "says")
    for q in links:
        if part_of(q.ref) not in LINK_PARTS:
            raise OrderError(f"{where}.links ref {q.ref!r} is not in a link {list(LINK_PARTS)}")
    return PilgrimEvidence(
        pilgrim=_str(raw, "pilgrim", where),
        gp_order=gp_order,
        portrait_start=_str(portrait, "start", f"{where}.portrait"),
        portrait_end=_str(portrait, "end", f"{where}.portrait"),
        terms=tuple(t.lower() for t in _strs(raw, "terms", where, nonempty=True)),
        general_prologue=gp,
        links=links,
        links_note=_str(raw, "links_note", where),
        not_this_pilgrim=_quotes(
            raw.get("not_this_pilgrim", []), f"{where}.not_this_pilgrim", "says"
        ),
        uncertain=_strs(raw, "uncertain", where),
    )


def validate_sources_data(data: Any, catalogue: TaleOrderCatalogue) -> SourcesData:
    """Validate raw sources-and-analogues data against the tale-order catalogue."""
    keys = {"schema", "description", "refs", "relationships", "sources", "tales", "pilgrims"}
    data = _obj(data, "sources data", keys, keys)
    if data["schema"] != SOURCES_SCHEMA:
        raise OrderError(f"schema must be {SOURCES_SCHEMA!r}, got {data['schema']!r}")
    rels = data["relationships"]
    if not isinstance(rels, dict) or tuple(rels) != RELATIONSHIPS:
        raise OrderError(f"relationships must define exactly {list(RELATIONSHIPS)}, in order")
    sources: dict[str, SourceRef] = {}
    if not isinstance(data["sources"], list):
        raise OrderError("sources must be an array")
    for i, s in enumerate(data["sources"]):
        sw = f"sources[{i}]"
        s = _obj(s, sw, {"id", "citation", "uncertain"}, {"id", "citation"})
        sid = _str(s, "id", sw)
        if sid in sources:
            raise OrderError(f"{sw}: duplicate source id {sid!r}")
        sources[sid] = SourceRef(sid, _str(s, "citation", sw), _strs(s, "uncertain", sw))

    tales_raw = data["tales"]
    if not isinstance(tales_raw, dict):
        raise OrderError("tales must be an object keyed by work id")
    tale_ids = [w.id for w in catalogue.works.values() if w.kind == "tale"]
    missing = [t for t in tale_ids if t not in tales_raw]
    extra = sorted(set(tales_raw) - set(tale_ids))
    if missing or extra:
        raise OrderError(f"tales must cover every tale exactly: missing {missing}, extra {extra}")
    tales = {t: _tale(t, tales_raw[t], catalogue, sources) for t in tale_ids}

    if not isinstance(data["pilgrims"], list):
        raise OrderError("pilgrims must be an array")
    pilgrims = tuple(_pilgrim(p, f"pilgrims[{i}]") for i, p in enumerate(data["pilgrims"]))
    want = {(p.pilgrim, p.gp_order) for p in catalogue.unassigned_pilgrims}
    have = [(p.pilgrim, p.gp_order) for p in pilgrims]
    if len(set(have)) != len(have) or set(have) != want:
        raise OrderError(
            "pilgrims must be exactly the catalogue's unassigned pilgrims: "
            f"missing {sorted(want - set(have))}, extra {sorted(set(have) - want)}"
        )
    used = {c.source_id for t in tales.values() for e in t.entries for c in e.citations}
    used |= {c.source_id for t in tales.values() for n in t.notes for c in n.citations}
    if CORPUS_SOURCE not in sources:
        raise OrderError(f"sources must include the corpus edition {CORPUS_SOURCE!r}")
    used.add(CORPUS_SOURCE)
    unused = sorted(set(sources) - used)
    if unused:
        raise OrderError(f"sources never cited: {unused}")
    return SourcesData(sources, dict(rels), tales, pilgrims)


def load_sources_data(
    catalogue: TaleOrderCatalogue | None = None, path: Path | str | None = None
) -> SourcesData:
    """Load and validate the sources-and-analogues data (packaged by default)."""
    if catalogue is None:
        catalogue = load_catalogue()
    if path is None:
        raw = resources.files("chaucer").joinpath("data/sources_analogues.json").read_text("utf-8")
    else:
        raw = Path(path).read_text("utf-8")
    return validate_sources_data(json.loads(raw), catalogue)


# ---------------------------------------------------------------------------
# Checks against the committed corpus
# ---------------------------------------------------------------------------


def corpus_lines(paths: Sequence[Path | str]) -> dict[str, str]:
    """Every ``ref -> text`` row of the given corpus files."""
    out: dict[str, str] = {}
    for p in paths:
        path = Path(p)
        for line in parse_corpus(path.read_bytes(), path.stem):
            out[line.ref] = line.text
    return out


def check_quotations(data: SourcesData, lines: dict[str, str]) -> list[str]:
    """Problems with the file's corpus quotations: a missing line, or a quote not on it."""
    problems = []
    for where, q in data.quotations():
        text = lines.get(q.ref)
        if text is None:
            problems.append(f"{where}: {q.ref} is not a line of the corpus")
        elif q.quote not in text:
            problems.append(f"{where}: {q.ref} does not contain {q.quote!r} (line: {text!r})")
    return problems


def _mentions(text: str, term: str) -> bool:
    return re.search(r"\b" + re.escape(term), text, flags=re.IGNORECASE) is not None


def check_link_silence(data: SourcesData, lines: dict[str, str]) -> list[str]:
    """Link lines naming a pilgrim recorded as absent from the links, unless explained.

    A pilgrim with no ``links`` quotations is checked: no line of a link passage may contain
    one of the pilgrim's search terms (at a word start) unless that line is listed under
    ``not_this_pilgrim``, which records mentions of someone else (the Miller's carpenter is not
    the guildsman).
    """
    problems = []
    link_lines = [(r, t) for r, t in lines.items() if part_of(r) in LINK_PARTS]
    if not link_lines:
        return ["no link lines in the corpus given"]
    for p in data.pilgrims:
        if p.links:
            continue
        explained = {q.ref for q in p.not_this_pilgrim}
        for ref, text in link_lines:
            if ref in explained:
                continue
            for term in p.terms:
                if _mentions(text, term):
                    problems.append(f"{p.pilgrim}: {ref} mentions {term!r}: {text!r}")
    return problems


def check_portraits(data: SourcesData, lines: dict[str, str]) -> list[str]:
    """General Prologue quotations of a pilgrim whose portrait span is missing from the corpus."""
    problems = []
    for p in data.pilgrims:
        for ref in (p.portrait_start, p.portrait_end):
            if ref not in lines:
                problems.append(f"{p.pilgrim}: portrait bound {ref} is not a corpus line")
    return problems


# ---------------------------------------------------------------------------
# Selection and output
# ---------------------------------------------------------------------------


def select(
    data: SourcesData,
    work_ids: Sequence[str] = (),
    *,
    relationships: Sequence[str] = (),
    languages: Sequence[str] = (),
    certain_only: bool = False,
) -> list[tuple[TaleSources, tuple[SourceEntry, ...]]]:
    """The tales asked for (all by default) with the entries that pass the filters.

    With filters and no tale ids, tales left with no matching entry are dropped; tales named
    explicitly are always kept.

    Several relationships or languages are alternatives; a language matches when it is a
    case-insensitive part of the entry's language ("French" matches "Old French").
    """
    unknown = [w for w in work_ids if w not in data.tales]
    if unknown:
        raise OrderError(f"unknown tale id(s) {unknown}; known: {list(data.tales)}")
    bad = [r for r in relationships if r not in RELATIONSHIPS]
    if bad:
        raise OrderError(f"unknown relationship(s) {bad}; known: {list(RELATIONSHIPS)}")
    out = []
    for tid in work_ids or list(data.tales):
        tale = data.tales[tid]
        kept = tuple(
            e
            for e in tale.entries
            if (not relationships or e.relationship in relationships)
            and (not languages or any(lang.lower() in e.language.lower() for lang in languages))
            and (not certain_only or e.certain)
        )
        filtered = bool(relationships or languages or certain_only)
        if kept or work_ids or not filtered:
            out.append((tale, kept))
    return out


def find_pilgrims(data: SourcesData, names: Sequence[str] = ()) -> list[PilgrimEvidence]:
    """Pilgrims whose name contains any of ``names`` (case-insensitive); all when none given."""
    if not names:
        return list(data.pilgrims)
    found = [p for p in data.pilgrims if any(n.lower() in p.pilgrim.lower() for n in names)]
    if not found:
        raise OrderError(
            f"no pilgrim matches {list(names)}; known: {[p.pilgrim for p in data.pilgrims]}"
        )
    return found


def _cit(c: Citation) -> dict[str, str]:
    return {"source_id": c.source_id, "locator": c.locator}


def _quote(q: CorpusQuote, note_key: str = "note") -> dict[str, str]:
    return {"ref": q.ref, "quote": q.quote, note_key: q.note}


def entry_to_dict(e: SourceEntry) -> dict[str, Any]:
    """JSON form of an entry, with its derived ``certain`` flag."""
    return {
        "id": e.id,
        "author": e.author,
        "work": e.work,
        "language": e.language,
        "date": e.date,
        "relationship": e.relationship,
        "part": e.part,
        "locator": e.locator,
        "note": e.note,
        "certain": e.certain,
        "uncertain": list(e.uncertain),
        "citations": [_cit(c) for c in e.citations],
        "corpus_evidence": [_quote(q) for q in e.corpus_evidence],
    }


def _sources_used(data: SourcesData, ids: Iterable[str]) -> list[dict[str, Any]]:
    wanted = set(ids)
    return [
        {"id": s.id, "citation": s.citation, "uncertain": list(s.uncertain)}
        for s in data.sources.values()
        if s.id in wanted
    ]


def view_to_dict(
    data: SourcesData, view: list[tuple[TaleSources, tuple[SourceEntry, ...]]]
) -> dict[str, Any]:
    """JSON form of a selection, with every cited source in full."""
    tales = []
    cited: list[str] = []
    for tale, entries in view:
        for e in entries:
            cited += [c.source_id for c in e.citations]
            cited += [CORPUS_SOURCE] if e.corpus_evidence else []
        for n in tale.notes:
            cited += [c.source_id for c in n.citations]
        tales.append(
            {
                "work_id": tale.work_id,
                "title": tale.title,
                "teller": tale.teller,
                "notes": [
                    {
                        "text": n.text,
                        "citations": [_cit(c) for c in n.citations],
                        "uncertain": list(n.uncertain),
                    }
                    for n in tale.notes
                ],
                "entries": [entry_to_dict(e) for e in entries],
            }
        )
    return {
        "schema": VIEW_SCHEMA,
        "relationships": data.relationships,
        "tales": tales,
        "sources": _sources_used(data, cited),
    }


def pilgrims_to_dict(pilgrims: Sequence[PilgrimEvidence]) -> dict[str, Any]:
    """JSON form of pilgrim evidence."""
    return {
        "schema": PILGRIM_VIEW_SCHEMA,
        "pilgrims": [
            {
                "pilgrim": p.pilgrim,
                "gp_order": p.gp_order,
                "portrait": {"start": p.portrait_start, "end": p.portrait_end},
                "general_prologue": [_quote(q, "says") for q in p.general_prologue],
                "links": [_quote(q, "says") for q in p.links],
                "links_note": p.links_note,
                "not_this_pilgrim": [_quote(q, "says") for q in p.not_this_pilgrim],
                "uncertain": list(p.uncertain),
            }
            for p in pilgrims
        ],
    }


def dumps(obj: dict[str, Any]) -> str:
    """Deterministic JSON text."""
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def format_view_text(
    data: SourcesData, view: list[tuple[TaleSources, tuple[SourceEntry, ...]]]
) -> str:
    """Plain-text listing of a selection, citations by source id, sources in full at the end."""
    out: list[str] = []
    cited: list[str] = []
    for tale, entries in view:
        out.append(f"{tale.title} ({tale.work_id}; told by {tale.teller})")
        for n in tale.notes:
            cited += [c.source_id for c in n.citations]
            ids = ", ".join(c.source_id for c in n.citations)
            out.append(f"  note: {n.text} [{ids}]")
            out += [f"    uncertain: {u}" for u in n.uncertain]
        if not entries:
            out.append("  (no entries match)")
        for e in entries:
            cited += [c.source_id for c in e.citations]
            cited += [CORPUS_SOURCE] if e.corpus_evidence else []
            flag = "" if e.certain else "  [uncertain]"
            out.append(f"  {e.relationship}: {e.author}, {e.work}{flag}")
            where = f"; {e.part}" + (f", {e.locator}" if e.locator else "")
            out.append(f"    {e.language}, {e.date}{where}")
            out.append(f"    {e.note}")
            for c in e.citations:
                out.append(f"    cited: {c.source_id} ({c.locator})")
            for q in e.corpus_evidence:
                out.append(f'    {q.ref}: "{q.quote}" - {q.note}')
            out += [f"    uncertain: {u}" for u in e.uncertain]
        out.append("")
    out.append("Sources:")
    for s in _sources_used(data, cited):
        out.append(f"  [{s['id']}] {s['citation']}")
        out += [f"    uncertain: {u}" for u in s["uncertain"]]
    return "\n".join(out) + "\n"


def format_pilgrims_text(pilgrims: Sequence[PilgrimEvidence]) -> str:
    """Plain-text listing of the corpus evidence for pilgrims who tell no tale."""
    out: list[str] = []
    for p in pilgrims:
        out.append(
            f"{p.pilgrim} (General Prologue order {p.gp_order}; "
            f"portrait {p.portrait_start}-{p.portrait_end})"
        )
        out.append("  General Prologue:")
        out += [f'    {q.ref}: "{q.quote}" - {q.note}' for q in p.general_prologue]
        out.append("  Links:")
        out += [f'    {q.ref}: "{q.quote}" - {q.note}' for q in p.links]
        out.append(f"    {p.links_note}")
        if p.not_this_pilgrim:
            out.append("  Mentions that are not this pilgrim:")
            out += [f'    {q.ref}: "{q.quote}" - {q.note}' for q in p.not_this_pilgrim]
        out += [f"  uncertain: {u}" for u in p.uncertain]
        out.append("")
    return "\n".join(out)
