"""Edition-linked apparatus: where a disputed reading sits in the manuscripts and editions.

Each entry ties lines of the corpus to the named witnesses (manuscripts, print editions,
critical editions) that attest or omit them, and to what each editor did about it. Every
witness report cites a source and a locator; nothing here is inferred. The apparatus is data,
not an authority: an entry says "Skeat reports X", never "X is so".

Entries can be checked against a corpus file (:func:`verify_against_corpus`): every disputed
line must be present, with the same reference and text, so an apparatus cannot drift from the
verse it annotates.
"""

from __future__ import annotations

import html
import json
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from .corpus import CorpusLine

SCHEMA = "chaucer.apparatus/1"
WITNESS_KINDS = frozenset({"manuscript", "manuscript-group", "print-edition", "critical-edition"})


class ApparatusError(ValueError):
    """Raised when the apparatus data is malformed or disagrees with the corpus."""


@dataclass(frozen=True)
class Witness:
    """One manuscript or edition and what it does with the disputed lines."""

    id: str
    label: str
    kind: str
    attests: bool
    counted_in_numbering: bool | None
    source_id: str
    locator: str
    report: str
    reading: str | None = None


@dataclass(frozen=True)
class Decision:
    """What one editor did with the disputed lines."""

    editor: str
    treatment: str
    judgement: str
    source_id: str


@dataclass(frozen=True)
class DisputedLine:
    """A corpus row under dispute, quoted exactly as the corpus has it."""

    ref: str
    text: str


@dataclass(frozen=True)
class Entry:
    """One disputed reading with its witnesses and editorial decisions."""

    id: str
    title: str
    corpus_id: str
    context_refs: tuple[str, ...]
    disputed_lines: tuple[DisputedLine, ...]
    question: str
    witnesses: tuple[Witness, ...]
    decisions: tuple[Decision, ...]
    meter_note: str
    meter_refs: tuple[str, ...]
    gloss: str
    verification: str


@dataclass(frozen=True)
class Apparatus:
    """The validated apparatus: sources by id and entries by id."""

    sources: dict[str, str]
    entries: dict[str, Entry]


def _str(obj: Any, key: str, where: str) -> str:
    value = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ApparatusError(f"{where}: {key!r} must be a non-empty string")
    return value


def _list(obj: Any, key: str, where: str) -> list[Any]:
    value = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(value, list) or not value:
        raise ApparatusError(f"{where}: {key!r} must be a non-empty list")
    return value


def validate_apparatus(data: Any) -> Apparatus:
    """Validate raw apparatus JSON and return typed entries; raise :class:`ApparatusError`."""
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ApparatusError(f"schema must be {SCHEMA!r}")
    sources: dict[str, str] = {}
    for i, src in enumerate(_list(data, "sources", "apparatus")):
        sid = _str(src, "id", f"sources[{i}]")
        if sid in sources:
            raise ApparatusError(f"duplicate source id {sid!r}")
        sources[sid] = _str(src, "citation", f"source {sid}")

    def need_source(sid: str, where: str) -> None:
        if sid not in sources:
            raise ApparatusError(f"{where}: unknown source_id {sid!r}")

    entries: dict[str, Entry] = {}
    for i, raw in enumerate(_list(data, "entries", "apparatus")):
        eid = _str(raw, "id", f"entries[{i}]")
        where = f"entry {eid}"
        if eid in entries:
            raise ApparatusError(f"duplicate entry id {eid!r}")
        lines = tuple(
            DisputedLine(_str(d, "ref", where), _str(d, "text", where))
            for d in _list(raw, "disputed_lines", where)
        )
        witnesses: list[Witness] = []
        for w in _list(raw, "witnesses", where):
            wid = _str(w, "id", where)
            kind = _str(w, "kind", f"{where} witness {wid}")
            if kind not in WITNESS_KINDS:
                raise ApparatusError(f"{where} witness {wid}: unknown kind {kind!r}")
            if not isinstance(w.get("attests"), bool):
                raise ApparatusError(f"{where} witness {wid}: 'attests' must be a boolean")
            counted = w.get("counted_in_numbering")
            if counted is not None and not isinstance(counted, bool):
                raise ApparatusError(f"{where} witness {wid}: bad 'counted_in_numbering'")
            if counted is not None and not w["attests"]:
                raise ApparatusError(f"{where} witness {wid}: cannot number lines it omits")
            reading = w.get("reading")
            if reading is not None and (not isinstance(reading, str) or not reading.strip()):
                raise ApparatusError(f"{where} witness {wid}: bad 'reading'")
            if reading is not None and not w["attests"]:
                raise ApparatusError(f"{where} witness {wid}: cannot give a reading it omits")
            sid = _str(w, "source_id", f"{where} witness {wid}")
            need_source(sid, f"{where} witness {wid}")
            witnesses.append(
                Witness(
                    wid,
                    _str(w, "label", f"{where} witness {wid}"),
                    kind,
                    w["attests"],
                    counted,
                    sid,
                    _str(w, "locator", f"{where} witness {wid}"),
                    _str(w, "report", f"{where} witness {wid}"),
                    reading,
                )
            )
        if len({w.id for w in witnesses}) != len(witnesses):
            raise ApparatusError(f"{where}: duplicate witness id")
        decisions: list[Decision] = []
        for d in _list(raw, "editorial_decisions", where):
            sid = _str(d, "source_id", where)
            need_source(sid, where)
            decisions.append(
                Decision(
                    _str(d, "editor", where),
                    _str(d, "treatment", where),
                    _str(d, "judgement", where),
                    sid,
                )
            )
        meter = raw.get("meter")
        if not isinstance(meter, dict):
            raise ApparatusError(f"{where}: 'meter' must be an object")
        meter_refs = tuple(_list(meter, "ingest_refs", where))
        context = _list(raw, "context_refs", where)
        if not all(isinstance(r, str) for r in (*meter_refs, *context)):
            raise ApparatusError(f"{where}: refs must be strings")
        known = {line.ref for line in lines}
        if not set(meter_refs) <= known:
            raise ApparatusError(f"{where}: meter ingest_refs must be disputed lines")
        entries[eid] = Entry(
            eid,
            _str(raw, "title", where),
            _str(raw, "corpus_id", where),
            tuple(_list(raw, "context_refs", where)),
            lines,
            _str(raw, "question", where),
            tuple(witnesses),
            tuple(decisions),
            _str(meter, "note", where),
            meter_refs,
            _str(raw, "gloss", where),
            _str(raw, "verification", where),
        )
    return Apparatus(sources, entries)


def load_apparatus(path: Path | None = None) -> Apparatus:
    """Load and validate the apparatus (packaged by default)."""
    if path is None:
        text = resources.files("chaucer").joinpath("data/apparatus.json").read_text("utf-8")
    else:
        text = Path(path).read_text("utf-8")
    return validate_apparatus(json.loads(text))


def verify_against_corpus(entry: Entry, lines: list[CorpusLine]) -> None:
    """Raise unless every disputed and context line exists in ``lines`` with identical text."""
    by_ref = {line.ref: line.text for line in lines}
    for ref in entry.context_refs:
        if ref not in by_ref:
            raise ApparatusError(f"entry {entry.id}: context ref {ref} not in corpus")
    for d in entry.disputed_lines:
        if ref_text := by_ref.get(d.ref):
            if ref_text != d.text:
                raise ApparatusError(
                    f"entry {entry.id}: {d.ref} reads {ref_text!r} in the corpus, not {d.text!r}"
                )
        else:
            raise ApparatusError(f"entry {entry.id}: {d.ref} not in corpus")


def select(apparatus: Apparatus, entry_id: str | None, ref: str | None = None) -> list[Entry]:
    """Return entries by id, or those that cover ``ref``; all entries when neither is given."""
    if entry_id is not None:
        if entry_id not in apparatus.entries:
            raise ApparatusError(
                f"unknown entry {entry_id!r}; expected one of {sorted(apparatus.entries)}"
            )
        return [apparatus.entries[entry_id]]
    entries = list(apparatus.entries.values())
    if ref is not None:
        entries = [
            e
            for e in entries
            if ref in e.context_refs or any(d.ref == ref for d in e.disputed_lines)
        ]
        if not entries:
            raise ApparatusError(f"no apparatus entry covers {ref!r}")
    return entries


def entry_to_dict(entry: Entry, sources: dict[str, str]) -> dict[str, Any]:
    """Plain-data form of an entry, with each cited source's citation resolved."""
    cited = sorted({w.source_id for w in entry.witnesses} | {d.source_id for d in entry.decisions})
    return {
        "id": entry.id,
        "title": entry.title,
        "corpus_id": entry.corpus_id,
        "question": entry.question,
        "context_refs": list(entry.context_refs),
        "disputed_lines": [{"ref": d.ref, "text": d.text} for d in entry.disputed_lines],
        "witnesses": [
            {
                "id": w.id,
                "label": w.label,
                "kind": w.kind,
                "attests": w.attests,
                "counted_in_numbering": w.counted_in_numbering,
                "source_id": w.source_id,
                "locator": w.locator,
                "report": w.report,
                "reading": w.reading,
            }
            for w in entry.witnesses
        ],
        "editorial_decisions": [
            {
                "editor": d.editor,
                "treatment": d.treatment,
                "judgement": d.judgement,
                "source_id": d.source_id,
            }
            for d in entry.decisions
        ],
        "tally": {
            "attesting": [w.id for w in entry.witnesses if w.attests],
            "omitting": [w.id for w in entry.witnesses if not w.attests],
            "by_reading": _by_reading(entry),
        },
        "meter": {"note": entry.meter_note, "ingest_refs": list(entry.meter_refs)},
        "gloss": entry.gloss,
        "verification": entry.verification,
        "sources": {sid: sources[sid] for sid in cited},
    }


def dumps(apparatus: Apparatus, entries: list[Entry]) -> str:
    """Deterministic JSON for the chosen entries."""
    payload = {
        "schema": SCHEMA,
        "entries": [entry_to_dict(e, apparatus.sources) for e in entries],
    }
    return json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def _by_reading(entry: Entry) -> dict[str, list[str]]:
    """Witness ids grouped by the variant they read (unstated readings are left out)."""
    groups: dict[str, list[str]] = {}
    for w in entry.witnesses:
        if w.reading is not None:
            groups.setdefault(w.reading, []).append(w.id)
    return groups


def _stance(w: Witness) -> str:
    if not w.attests:
        return "omits"
    if w.reading is not None:
        return f"reads '{w.reading}'"
    if w.counted_in_numbering is True:
        return "has, numbered"
    if w.counted_in_numbering is False:
        return "has, not counted"
    return "has"


def format_text(apparatus: Apparatus, entries: list[Entry]) -> str:
    """Plain-text apparatus for the terminal."""
    out: list[str] = []
    for e in entries:
        out.append(f"{e.title}  [{e.id}]")
        out.append(f"  Question: {e.question}")
        for d in e.disputed_lines:
            out.append(f"  {d.ref}\t{d.text}")
        out.append("  Witnesses (as reported):")
        for w in e.witnesses:
            out.append(f"    {_stance(w):<17} {w.label}")
            out.append(f"      {w.report}  ({w.source_id}, {w.locator})")
        out.append("  Editorial decisions:")
        for d in e.decisions:
            out.append(f"    {d.editor}: {d.treatment}")
            out.append(f"      {d.judgement}  ({d.source_id})")
        out.append(f"  Gloss: {e.gloss}")
        out.append(f"  Meter: {e.meter_note}")
        out.append(f"  Verification status: {e.verification}")
        out.append("  Sources:")
        for sid in sorted({w.source_id for w in e.witnesses} | {d.source_id for d in e.decisions}):
            out.append(f"    {sid}: {apparatus.sources[sid]}")
        out.append("")
    return "\n".join(out)


def render_html(apparatus: Apparatus, entries: list[Entry]) -> str:
    """Self-contained HTML page for the chosen entries."""
    esc = html.escape
    parts = [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Chaucer apparatus</title>",
        "<style>",
        ":root{color-scheme:light dark;--bg:#faf7f0;--fg:#2a2520;--muted:#6f665b;"
        "--rule:#ddd5c6;--accent:#7a4a1e}",
        "@media (prefers-color-scheme:dark){:root{--bg:#1c1a17;--fg:#ebe4d6;"
        "--muted:#a39a8b;--rule:#3b362e;--accent:#d9a872}}",
        "body{margin:0;padding:24px 16px 64px;background:var(--bg);color:var(--fg);"
        'font:15px/1.5 Georgia,"Iowan Old Style",serif}',
        "main{max-width:860px;margin:0 auto}h1,h2{color:var(--accent)}",
        ".muted{color:var(--muted);font-size:.9rem}",
        "blockquote{margin:8px 0;padding:6px 14px;border-left:3px solid var(--accent)}",
        "table{width:100%;border-collapse:collapse;font-size:.9rem}",
        "th,td{padding:6px 8px;border-top:1px solid var(--rule);text-align:left;"
        "vertical-align:top}",
        "</style></head><body><main>",
        "<h1>Edition-linked apparatus</h1>",
        '<p class="muted">Each witness report is quoted from a cited source; '
        "nothing is inferred or collated from manuscript images.</p>",
    ]
    for e in entries:
        parts.append(f'<section id="{esc(e.id)}"><h2>{esc(e.title)}</h2>')
        parts.append(f"<p>{esc(e.question)}</p><blockquote>")
        for d in e.disputed_lines:
            parts.append(f"<div><b>{esc(d.ref)}</b> &nbsp;{esc(d.text)}</div>")
        parts.append("</blockquote><table><thead><tr><th>Witness</th><th>Stance</th>")
        parts.append("<th>Report</th><th>Source</th></tr></thead><tbody>")
        for w in e.witnesses:
            parts.append(
                f'<tr><td>{esc(w.label)}<br><span class="muted">{esc(w.kind)}</span></td>'
                f"<td>{esc(_stance(w))}</td><td>{esc(w.report)}</td>"
                f'<td>{esc(w.source_id)}<br><span class="muted">{esc(w.locator)}</span></td></tr>'
            )
        parts.append("</tbody></table><h3>Editorial decisions</h3><ul>")
        for d in e.decisions:
            parts.append(f"<li><b>{esc(d.editor)}</b>: {esc(d.treatment)}. {esc(d.judgement)}</li>")
        parts.append("</ul>")
        parts.append(f"<p><b>Gloss.</b> {esc(e.gloss)}</p>")
        parts.append(f'<p class="muted"><b>Meter.</b> {esc(e.meter_note)}</p>')
        parts.append(f'<p class="muted"><b>Verification status.</b> {esc(e.verification)}</p>')
        parts.append('<h3>Sources</h3><ul class="muted">')
        for sid in sorted({w.source_id for w in e.witnesses} | {d.source_id for d in e.decisions}):
            parts.append(f"<li><b>{esc(sid)}</b>: {esc(apparatus.sources[sid])}</li>")
        parts.append("</ul></section>")
    parts.append("</main></body></html>\n")
    return "\n".join(parts)
