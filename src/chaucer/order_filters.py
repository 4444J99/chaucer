"""Cited language and narrative filters over the scholarly tale orders.

``src/chaucer/data/tale_filters.json`` classifies every work in the tale-order catalogue by
genre, verse form, teller's estate and completeness, and lists the link passages that join one
tale to another. Every assignment carries its evidence: a source id from the file's own
``sources`` list and, where the text itself settles the question, a reference and a verbatim
quotation (General Prologue lines from the committed corpus, everything else from Skeat's
text and apparatus). ``scripts/check_tale_filters.py`` checks each quotation against the
pinned Skeat file.

Link evidence depends on the order: a link joins two particular works, so whether a work is
joined to its neighbours, or floats, is worked out for each order from its sequence.

Filters combine as in a search form: several values for one dimension are alternatives
(``--genre fabliau --genre romance``), and different dimensions must all hold.
"""

from __future__ import annotations

import html
import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace
from importlib import resources
from pathlib import Path
from typing import Any

from .orders import (
    GROUPINGS,
    OrderDiff,
    OrderError,
    SourceRef,
    TaleOrder,
    TaleOrderCatalogue,
    Work,
    diff_sequences,
    get_order,
    segment_label,
)

FILTERS_SCHEMA = "chaucer.tale-filters/1"
FILTERED_VIEW_SCHEMA = "chaucer.filtered-order/1"
FILTERED_DIFF_SCHEMA = "chaucer.filtered-order-diff/1"

DIMENSIONS = ("genre", "verse_form", "estate", "completeness")
LINK_STATUSES = ("explicit", "variant", "spurious")
LINK_FILTERS = ("joined", "joined-before", "joined-after", "variant", "floating")
LINK_FILTER_HELP = {
    "joined": "an explicit link joins it to the work before or after it in this order",
    "joined-before": "an explicit link joins it to the work before it in this order",
    "joined-after": "an explicit link joins it to the work after it in this order",
    "variant": "no explicit link; a link found only in some manuscripts joins it to a neighbour",
    "floating": "no explicit or manuscript-variant link to either neighbour in this order",
}
_CORPUS_REF = re.compile(r"^GP\.\d+$")
_SKEAT_REF = re.compile(r"^([A-I]) \d+(?:-\d+)?(?: colophon)?$")


@dataclass(frozen=True)
class Evidence:
    """One cited ground for an assignment: a source, optionally a reference and a quotation."""

    source_id: str
    ref: str | None = None
    quote: str | None = None
    note: str | None = None


@dataclass(frozen=True)
class Assignment:
    """A classification value with the evidence for it."""

    value: str
    evidence: tuple[Evidence, ...]
    detail: str | None = None


@dataclass(frozen=True)
class WorkClasses:
    """Genre(s), verse form, teller's estate and completeness of one work."""

    work_id: str
    genres: tuple[Assignment, ...]
    verse_form: Assignment
    estate: Assignment
    completeness: Assignment

    def values(self, dimension: str) -> tuple[str, ...]:
        """Return the value(s) this work has for ``dimension``."""
        if dimension == "genre":
            return tuple(a.value for a in self.genres)
        return (getattr(self, dimension).value,)


@dataclass(frozen=True)
class Link:
    """A link passage that joins the end of one work to the start of another."""

    from_id: str
    to_id: str
    status: str
    evidence: tuple[Evidence, ...]
    present_in: tuple[str, ...] = ()
    absent_in: tuple[str, ...] = ()
    witness: str | None = None


@dataclass(frozen=True)
class FilterData:
    """Validated classification and link data for the tale-order catalogue."""

    sources: dict[str, SourceRef]
    text: dict[str, str]
    vocabularies: dict[str, dict[str, str]]
    works: dict[str, WorkClasses]
    links: dict[tuple[str, str], Link]
    order_witnesses: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class FilterSet:
    """Selected values per dimension; empty means that dimension does not restrict."""

    genre: frozenset[str] = frozenset()
    verse_form: frozenset[str] = frozenset()
    estate: frozenset[str] = frozenset()
    completeness: frozenset[str] = frozenset()
    link: frozenset[str] = frozenset()

    @classmethod
    def from_lists(
        cls,
        genre: Iterable[str] | None = None,
        verse_form: Iterable[str] | None = None,
        estate: Iterable[str] | None = None,
        completeness: Iterable[str] | None = None,
        link: Iterable[str] | None = None,
    ) -> FilterSet:
        """Build a filter set from optional value lists (as argparse gives them)."""
        return cls(
            genre=frozenset(genre or ()),
            verse_form=frozenset(verse_form or ()),
            estate=frozenset(estate or ()),
            completeness=frozenset(completeness or ()),
            link=frozenset(link or ()),
        )

    def is_empty(self) -> bool:
        """True when no dimension restricts."""
        return not (self.genre or self.verse_form or self.estate or self.completeness or self.link)

    def to_dict(self) -> dict[str, list[str]]:
        """Deterministic JSON-ready mapping of the active values."""
        return {
            "completeness": sorted(self.completeness),
            "estate": sorted(self.estate),
            "genre": sorted(self.genre),
            "link": sorted(self.link),
            "verse_form": sorted(self.verse_form),
        }

    def describe(self) -> str:
        """One-line human description, e.g. ``genre=fabliau|romance; link=floating``."""
        parts = [f"{k}={'|'.join(v)}" for k, v in self.to_dict().items() if v]
        return "; ".join(parts) if parts else "none"


@dataclass(frozen=True)
class AnnotatedWork:
    """A work in one order with its rank, classes and the links to its neighbours there."""

    work: Work
    rank: int
    classes: WorkClasses
    previous_id: str | None
    next_id: str | None
    link_before: Link | None
    link_after: Link | None

    @property
    def joined_before(self) -> bool:
        return self.link_before is not None and self.link_before.status == "explicit"

    @property
    def joined_after(self) -> bool:
        return self.link_after is not None and self.link_after.status == "explicit"

    @property
    def link_state(self) -> str:
        """``joined``, ``variant`` or ``floating`` (spurious links count as none)."""
        if self.joined_before or self.joined_after:
            return "joined"
        statuses = {link.status for link in (self.link_before, self.link_after) if link is not None}
        return "variant" if "variant" in statuses else "floating"

    def link_tags(self) -> tuple[str, ...]:
        """Every link-filter value this work satisfies in its order."""
        tags = [self.link_state]
        if self.joined_before:
            tags.append("joined-before")
        if self.joined_after:
            tags.append("joined-after")
        return tuple(tags)


@dataclass(frozen=True)
class FilteredOrder:
    """One order seen through a filter set: the works that pass, with their full ranks."""

    order: TaleOrder
    filters: FilterSet
    total: int
    works: tuple[AnnotatedWork, ...]

    @property
    def sequence(self) -> tuple[str, ...]:
        return tuple(item.work.id for item in self.works)


@dataclass(frozen=True)
class FilteredDiff:
    """Two orders compared under the same filter set.

    ``diff`` ranks are positions in each filtered sequence (1 = first work that passes).
    """

    first: FilteredOrder
    second: FilteredOrder
    diff: OrderDiff
    link_changes: tuple[tuple[str, str, str], ...] = field(default=())


# ---------------------------------------------------------------------------
# Loading and validation
# ---------------------------------------------------------------------------


def _str(obj: dict[str, Any], key: str, where: str, *, optional: bool = False) -> str | None:
    val = obj.get(key)
    if val is None and optional:
        return None
    if not isinstance(val, str) or not val.strip():
        raise OrderError(f"{where}.{key} must be a non-empty string")
    return val


def _evidence(raw: Any, where: str, sources: dict[str, SourceRef]) -> tuple[Evidence, ...]:
    if not isinstance(raw, list) or not raw:
        raise OrderError(f"{where}.evidence must be a non-empty array")
    out: list[Evidence] = []
    for idx, item in enumerate(raw):
        ewhere = f"{where}.evidence[{idx}]"
        if not isinstance(item, dict):
            raise OrderError(f"{ewhere} must be an object")
        unknown = set(item) - {"source_id", "ref", "quote", "note"}
        if unknown:
            raise OrderError(f"{ewhere} has unknown keys {sorted(unknown)}")
        sid = _str(item, "source_id", ewhere)
        if sid not in sources:
            raise OrderError(f"{ewhere}.source_id references unknown source {sid!r}")
        ref = _str(item, "ref", ewhere, optional=True)
        quote = _str(item, "quote", ewhere, optional=True)
        note = _str(item, "note", ewhere, optional=True)
        if quote is not None and ref is None:
            raise OrderError(f"{ewhere}: a quote needs a ref")
        if ref is not None and not (_CORPUS_REF.match(ref) or _SKEAT_REF.match(ref)):
            raise OrderError(f"{ewhere}.ref {ref!r} is neither a corpus ref nor a Skeat ref")
        if quote is None and note is None:
            raise OrderError(f"{ewhere} needs a quote or a note")
        out.append(Evidence(source_id=sid, ref=ref, quote=quote, note=note))
    return tuple(out)


def _assignment(
    raw: Any,
    where: str,
    vocab: dict[str, str],
    sources: dict[str, SourceRef],
    *,
    with_detail: bool = False,
) -> Assignment:
    if not isinstance(raw, dict):
        raise OrderError(f"{where} must be an object")
    value = _str(raw, "value", where)
    if value not in vocab:
        raise OrderError(f"{where}.value {value!r} must be one of {sorted(vocab)}")
    detail = _str(raw, "detail", where) if with_detail else None
    return Assignment(
        value=value, evidence=_evidence(raw.get("evidence"), where, sources), detail=detail
    )


def validate_filter_data(data: dict[str, Any], catalogue: TaleOrderCatalogue) -> FilterData:
    """Validate raw filter data against the tale-order catalogue and return typed data."""
    if not isinstance(data, dict):
        raise OrderError("filter data must be a JSON object")
    if data.get("schema") != FILTERS_SCHEMA:
        raise OrderError(f"schema must be {FILTERS_SCHEMA!r}, got {data.get('schema')!r}")
    for key in ("text", "sources", "vocabularies", "order_witnesses", "works", "links"):
        if key not in data:
            raise OrderError(f"missing key {key!r}")

    sources: dict[str, SourceRef] = {}
    if not isinstance(data["sources"], list) or not data["sources"]:
        raise OrderError("sources must be a non-empty array")
    for idx, item in enumerate(data["sources"]):
        where = f"sources[{idx}]"
        if not isinstance(item, dict):
            raise OrderError(f"{where} must be an object")
        sid = _str(item, "id", where)
        if sid in sources:
            raise OrderError(f"duplicate source id {sid!r}")
        uncertain = item.get("uncertain", [])
        if not isinstance(uncertain, list) or not all(isinstance(u, str) and u for u in uncertain):
            raise OrderError(f"{where}.uncertain must be a list of strings")
        sources[sid] = SourceRef(sid, _str(item, "citation", where), tuple(uncertain))

    text = data["text"]
    if not isinstance(text, dict):
        raise OrderError("text must be an object")
    for key in ("source_id", "upstream_file", "upstream_sha256", "refs"):
        _str(text, key, "text")
    if text["source_id"] not in sources:
        raise OrderError(f"text.source_id references unknown source {text['source_id']!r}")

    vocab_raw = data["vocabularies"]
    if not isinstance(vocab_raw, dict) or set(vocab_raw) != set(DIMENSIONS):
        raise OrderError(f"vocabularies must have exactly the keys {sorted(DIMENSIONS)}")
    vocabularies: dict[str, dict[str, str]] = {}
    for dim in DIMENSIONS:
        terms = vocab_raw[dim]
        if not isinstance(terms, dict) or not terms:
            raise OrderError(f"vocabularies.{dim} must be a non-empty object")
        for term, label in terms.items():
            if not isinstance(label, str) or not label or not re.fullmatch(r"[a-z][a-z-]*", term):
                raise OrderError(
                    f"vocabularies.{dim}.{term} must be a kebab-case term with a label"
                )
        vocabularies[dim] = dict(terms)

    works_raw = data["works"]
    if not isinstance(works_raw, dict):
        raise OrderError("works must be an object keyed by work id")
    missing = sorted(set(catalogue.works) - set(works_raw))
    extra = sorted(set(works_raw) - set(catalogue.works))
    if missing:
        raise OrderError(f"works not classified: {missing}")
    if extra:
        raise OrderError(f"works not in the tale-order catalogue: {extra}")
    works: dict[str, WorkClasses] = {}
    for wid in catalogue.works:
        raw = works_raw[wid]
        where = f"works.{wid}"
        if not isinstance(raw, dict):
            raise OrderError(f"{where} must be an object")
        expected = {"genres", "verse_form", "estate", "completeness"}
        if set(raw) != expected:
            raise OrderError(f"{where} must have exactly the keys {sorted(expected)}")
        genres_raw = raw["genres"]
        if not isinstance(genres_raw, list) or not genres_raw:
            raise OrderError(f"{where}.genres must be a non-empty array")
        genres = tuple(
            _assignment(g, f"{where}.genres[{i}]", vocabularies["genre"], sources)
            for i, g in enumerate(genres_raw)
        )
        if len({g.value for g in genres}) != len(genres):
            raise OrderError(f"{where}.genres repeats a genre")
        verse_form = _assignment(
            raw["verse_form"], f"{where}.verse_form", vocabularies["verse_form"], sources
        )
        work = catalogue.works[wid]
        if (work.form == "prose") != (verse_form.value == "prose"):
            raise OrderError(f"{where}.verse_form disagrees with the catalogue form {work.form!r}")
        completeness = _assignment(
            raw["completeness"], f"{where}.completeness", vocabularies["completeness"], sources
        )
        if completeness.value != "finished" and not any(e.quote for e in completeness.evidence):
            raise OrderError(f"{where}.completeness {completeness.value!r} needs a quotation")
        works[wid] = WorkClasses(
            work_id=wid,
            genres=genres,
            verse_form=verse_form,
            estate=_assignment(
                raw["estate"], f"{where}.estate", vocabularies["estate"], sources, with_detail=True
            ),
            completeness=completeness,
        )

    links_raw = data["links"]
    if not isinstance(links_raw, list):
        raise OrderError("links must be an array")
    links: dict[tuple[str, str], Link] = {}
    for idx, item in enumerate(links_raw):
        where = f"links[{idx}]"
        if not isinstance(item, dict):
            raise OrderError(f"{where} must be an object")
        frm = _str(item, "from", where)
        to = _str(item, "to", where)
        for end in (frm, to):
            if end not in catalogue.works:
                raise OrderError(f"{where} references unknown work {end!r}")
        if frm == to:
            raise OrderError(f"{where} links a work to itself")
        status = _str(item, "status", where)
        if status not in LINK_STATUSES:
            raise OrderError(f"{where}.status {status!r} must be one of {list(LINK_STATUSES)}")
        evidence = _evidence(item.get("evidence"), where, sources)
        if not any(e.quote for e in evidence):
            raise OrderError(f"{where} needs at least one quotation")
        sigla: dict[str, tuple[str, ...]] = {}
        for key in ("present_in", "absent_in"):
            vals = item.get(key, [])
            if not isinstance(vals, list) or not all(isinstance(v, str) and v for v in vals):
                raise OrderError(f"{where}.{key} must be a list of manuscript sigla")
            sigla[key] = tuple(vals)
        if set(sigla["present_in"]) & set(sigla["absent_in"]):
            raise OrderError(f"{where}: a siglum is both present and absent")
        if status != "variant" and (sigla["present_in"] or sigla["absent_in"]):
            raise OrderError(f"{where}: only a variant link lists witnesses")
        if (frm, to) in links:
            raise OrderError(f"duplicate link {frm} -> {to}")
        links[(frm, to)] = Link(frm, to, status, evidence, sigla["present_in"], sigla["absent_in"])

    witnesses_raw = data["order_witnesses"]
    if not isinstance(witnesses_raw, dict):
        raise OrderError("order_witnesses must be an object")
    for oid, siglum in witnesses_raw.items():
        if oid not in catalogue.orders:
            raise OrderError(f"order_witnesses names unknown order {oid!r}")
        if catalogue.orders[oid].kind != "manuscript":
            raise OrderError(f"order_witnesses.{oid} is not a manuscript order")
        if not isinstance(siglum, str) or not siglum:
            raise OrderError(f"order_witnesses.{oid} must be a siglum")

    return FilterData(
        sources=sources,
        text=dict(text),
        vocabularies=vocabularies,
        works=works,
        links=links,
        order_witnesses=dict(witnesses_raw),
    )


def load_filter_data(catalogue: TaleOrderCatalogue, path: Path | None = None) -> FilterData:
    """Load and validate the filter data (packaged by default)."""
    if path is None:
        raw = resources.files("chaucer").joinpath("data/tale_filters.json").read_text("utf-8")
    else:
        raw = Path(path).read_text("utf-8")
    return validate_filter_data(json.loads(raw), catalogue)


# ---------------------------------------------------------------------------
# Quotation checks
# ---------------------------------------------------------------------------


def squash(text: str) -> str:
    """Remove Skeat's italic underscores and collapse whitespace, as quotations are stored."""
    return re.sub(r"\s+", " ", text.replace("_", "")).strip()


def skeat_groups(skeat_text: str) -> dict[str, str]:
    """Split Skeat vol. 4 into its Group sections (``A``..``I``), squashed for searching.

    Group headings start a line (``GROUP B.``); the contents list indents them, so it is
    skipped. Group I ends at the Appendix (the Tale of Gamelyn).
    """
    heads = [(m.start(), m.group(1)) for m in re.finditer(r"(?m)^GROUP ([A-I])\b", skeat_text)]
    if [g for _, g in heads] != list("ABCDEFGHI"):
        raise OrderError("Skeat text does not have Group headings A-I in order")
    out: dict[str, str] = {}
    for idx, (start, group) in enumerate(heads):
        if idx + 1 < len(heads):
            end = heads[idx + 1][0]
        else:
            appendix = skeat_text.find("\nAPPENDIX TO GROUP A.", start)
            end = appendix if appendix != -1 else len(skeat_text)
        out[group] = squash(skeat_text[start:end])
    return out


def _found(quote: str, haystack: str) -> bool:
    """True when ``quote`` occurs in ``haystack``; `` / `` marks a verse-line break, which may
    be followed by a margin line number such as ``710`` or ``(40)``."""
    if " / " not in quote:
        return quote in haystack
    pattern = r" (?:\(?\d+\)? )?".join(re.escape(part) for part in quote.split(" / "))
    return re.search(pattern, haystack) is not None


def iter_quotations(data: FilterData) -> Iterable[tuple[str, Evidence]]:
    """Yield ``(where, evidence)`` for every evidence item that quotes the text."""
    for wid, classes in data.works.items():
        for dim in DIMENSIONS:
            assignments = classes.genres if dim == "genre" else (getattr(classes, dim),)
            for assignment in assignments:
                for ev in assignment.evidence:
                    if ev.quote:
                        yield f"works.{wid}.{dim}={assignment.value}", ev
    for (frm, to), link in data.links.items():
        for ev in link.evidence:
            if ev.quote:
                yield f"links.{frm}->{to}", ev


def check_quotations(
    data: FilterData, skeat_text: str | None = None, gp_corpus: dict[str, str] | None = None
) -> list[str]:
    """Return a list of problems; empty when every checkable quotation is found.

    A ``GP.n`` quotation must be a substring of that corpus line (when ``gp_corpus`` is
    given) and occur in Group A of Skeat; any other ref names a Skeat Group, and the
    quotation must occur in that Group (when ``skeat_text`` is given).
    """
    groups = skeat_groups(skeat_text) if skeat_text is not None else None
    problems: list[str] = []
    for where, ev in iter_quotations(data):
        assert ev.quote is not None and ev.ref is not None
        quote = squash(ev.quote)
        if _CORPUS_REF.match(ev.ref):
            group = "A"
            if gp_corpus is not None:
                line = gp_corpus.get(ev.ref)
                if line is None:
                    problems.append(f"{where}: {ev.ref} is not a corpus line")
                elif not _found(quote, squash(line)):
                    problems.append(f"{where}: quote not in corpus line {ev.ref}: {ev.quote!r}")
        else:
            group = ev.ref.split(" ", 1)[0]
        if groups is not None and not _found(quote, groups[group]):
            problems.append(f"{where}: quote not in Skeat Group {group}: {ev.quote!r}")
    return problems


# ---------------------------------------------------------------------------
# Filtering
# ---------------------------------------------------------------------------


def validate_filters(data: FilterData, filters: FilterSet) -> None:
    """Raise :class:`OrderError` naming the allowed values for any unknown filter value."""
    for dim in DIMENSIONS:
        unknown = sorted(getattr(filters, dim) - set(data.vocabularies[dim]))
        if unknown:
            raise OrderError(
                f"unknown {dim} {', '.join(map(repr, unknown))}; "
                f"expected one of {sorted(data.vocabularies[dim])}"
            )
    unknown_links = sorted(filters.link - set(LINK_FILTERS))
    if unknown_links:
        raise OrderError(
            f"unknown link {', '.join(map(repr, unknown_links))}; "
            f"expected one of {list(LINK_FILTERS)}"
        )


def resolve_link(data: FilterData, order_id: str, link: Link | None) -> Link | None:
    """Settle a variant link for a manuscript order whose siglum the apparatus names.

    In an order that follows a manuscript (``order_witnesses``), a variant link that the
    quoted apparatus places in that manuscript counts as explicit there, and one it says the
    manuscript lacks counts as no link. Other links, and every link in editorial or
    reconstructed orders, keep their catalogued status.
    """
    if link is None or link.status != "variant":
        return link
    siglum = data.order_witnesses.get(order_id)
    if siglum is None:
        return link
    if siglum in link.present_in:
        return replace(link, status="explicit", witness=siglum)
    if siglum in link.absent_in:
        return None
    return link


def annotate_order(
    catalogue: TaleOrderCatalogue, data: FilterData, order_id: str
) -> tuple[AnnotatedWork, ...]:
    """Every work of ``order_id`` with its classes and the links to its neighbours there."""
    order = get_order(catalogue, order_id)
    seq = order.sequence
    out: list[AnnotatedWork] = []
    for idx, wid in enumerate(seq):
        prev_id = seq[idx - 1] if idx > 0 else None
        next_id = seq[idx + 1] if idx + 1 < len(seq) else None
        out.append(
            AnnotatedWork(
                work=catalogue.works[wid],
                rank=idx + 1,
                classes=data.works[wid],
                previous_id=prev_id,
                next_id=next_id,
                link_before=resolve_link(data, order_id, data.links.get((prev_id, wid)))
                if prev_id
                else None,
                link_after=resolve_link(data, order_id, data.links.get((wid, next_id)))
                if next_id
                else None,
            )
        )
    return tuple(out)


def matches(item: AnnotatedWork, filters: FilterSet) -> bool:
    """True when ``item`` satisfies every active dimension of ``filters``."""
    for dim in DIMENSIONS:
        wanted = getattr(filters, dim)
        if wanted and not wanted.intersection(item.classes.values(dim)):
            return False
    return not (filters.link and not filters.link.intersection(item.link_tags()))


def filter_order(
    catalogue: TaleOrderCatalogue,
    data: FilterData,
    order_id: str,
    filters: FilterSet | None = None,
) -> FilteredOrder:
    """Return ``order_id`` through ``filters`` (all works when no filter is active)."""
    active = filters or FilterSet()
    validate_filters(data, active)
    annotated = annotate_order(catalogue, data, order_id)
    return FilteredOrder(
        order=get_order(catalogue, order_id),
        filters=active,
        total=len(annotated),
        works=tuple(item for item in annotated if matches(item, active)),
    )


def diff_filtered(
    catalogue: TaleOrderCatalogue,
    data: FilterData,
    first_id: str,
    second_id: str,
    filters: FilterSet | None = None,
    grouping: str = "fragment",
) -> FilteredDiff:
    """Compare two orders under the same filter set.

    Each order is filtered on its own (a link filter depends on each order's neighbours, so
    a work can pass in one order and not the other); the two filtered sequences are then
    diffed exactly as :func:`chaucer.orders.diff_orders` diffs whole orders. Works in both
    filtered orders whose link state differs between the orders are listed separately.
    """
    first = filter_order(catalogue, data, first_id, filters)
    second = filter_order(catalogue, data, second_id, filters)
    diff = diff_sequences(catalogue, first_id, first.sequence, second_id, second.sequence, grouping)
    second_state = {item.work.id: item.link_state for item in second.works}
    changes = tuple(
        (item.work.id, item.link_state, second_state[item.work.id])
        for item in first.works
        if item.work.id in second_state and second_state[item.work.id] != item.link_state
    )
    return FilteredDiff(first=first, second=second, diff=diff, link_changes=changes)


def value_counts(
    catalogue: TaleOrderCatalogue, data: FilterData, order_id: str = "ellesmere"
) -> dict[str, dict[str, int]]:
    """How many works carry each value; link counts are for ``order_id``."""
    counts: dict[str, dict[str, int]] = {}
    for dim in DIMENSIONS:
        counts[dim] = {term: 0 for term in data.vocabularies[dim]}
        for classes in data.works.values():
            for value in classes.values(dim):
                counts[dim][value] += 1
    counts["link"] = {term: 0 for term in LINK_FILTERS}
    for item in annotate_order(catalogue, data, order_id):
        for tag in item.link_tags():
            counts["link"][tag] += 1
    return counts


# ---------------------------------------------------------------------------
# Serialisation
# ---------------------------------------------------------------------------


def _ev_dict(ev: Evidence) -> dict[str, Any]:
    return {"source_id": ev.source_id, "ref": ev.ref, "quote": ev.quote, "note": ev.note}


def _assignment_dict(a: Assignment) -> dict[str, Any]:
    out: dict[str, Any] = {"value": a.value}
    if a.detail is not None:
        out["detail"] = a.detail
    out["evidence"] = [_ev_dict(ev) for ev in a.evidence]
    return out


def _link_dict(link: Link | None) -> dict[str, Any] | None:
    if link is None:
        return None
    return {
        "from": link.from_id,
        "to": link.to_id,
        "status": link.status,
        "witness": link.witness,
        "present_in": list(link.present_in),
        "absent_in": list(link.absent_in),
        "evidence": [_ev_dict(ev) for ev in link.evidence],
    }


def _annotated_dict(item: AnnotatedWork, filtered_rank: int) -> dict[str, Any]:
    return {
        "id": item.work.id,
        "title": item.work.title,
        "teller": item.work.teller,
        "rank": item.rank,
        "filtered_rank": filtered_rank,
        "genres": [_assignment_dict(a) for a in item.classes.genres],
        "verse_form": _assignment_dict(item.classes.verse_form),
        "estate": _assignment_dict(item.classes.estate),
        "completeness": _assignment_dict(item.classes.completeness),
        "link_state": item.link_state,
        "previous": item.previous_id,
        "next": item.next_id,
        "link_before": _link_dict(item.link_before),
        "link_after": _link_dict(item.link_after),
    }


def _sources_used(data: FilterData, items: Iterable[AnnotatedWork]) -> list[SourceRef]:
    used: set[str] = set()
    for item in items:
        for a in (
            *item.classes.genres,
            item.classes.verse_form,
            item.classes.estate,
            item.classes.completeness,
        ):
            used.update(ev.source_id for ev in a.evidence)
        for link in (item.link_before, item.link_after):
            if link is not None:
                used.update(ev.source_id for ev in link.evidence)
    return [src for sid, src in data.sources.items() if sid in used]


def _source_dicts(sources: Iterable[SourceRef]) -> list[dict[str, Any]]:
    return [{"id": s.id, "citation": s.citation, "uncertain": list(s.uncertain)} for s in sources]


def filtered_order_to_dict(data: FilterData, view: FilteredOrder) -> dict[str, Any]:
    """Serialise a :class:`FilteredOrder` with every assignment's evidence."""
    return {
        "schema": FILTERED_VIEW_SCHEMA,
        "order": view.order.id,
        "name": view.order.name,
        "filters": view.filters.to_dict(),
        "total_works": view.total,
        "matching_works": len(view.works),
        "works": [_annotated_dict(item, i) for i, item in enumerate(view.works, start=1)],
        "sources": _source_dicts(_sources_used(data, view.works)),
    }


def filtered_diff_to_dict(data: FilterData, fdiff: FilteredDiff) -> dict[str, Any]:
    """Serialise a :class:`FilteredDiff`; block ranks are filtered positions."""
    diff = fdiff.diff
    return {
        "schema": FILTERED_DIFF_SCHEMA,
        "first": diff.first_id,
        "second": diff.second_id,
        "filters": fdiff.first.filters.to_dict(),
        "grouping": diff.grouping,
        "identical": diff.identical,
        "first_sequence": list(fdiff.first.sequence),
        "second_sequence": list(fdiff.second.sequence),
        "only_in_first": list(diff.only_in_first),
        "only_in_second": list(diff.only_in_second),
        "blocks": [
            {
                "works": list(block.work_ids),
                "labels": list(block.labels),
                "first_positions": [block.first_start, block.first_end],
                "second_positions": [block.second_start, block.second_end],
                "first_after": block.first_after,
                "second_after": block.second_after,
                "moved": block.moved,
            }
            for block in diff.blocks
        ],
        "link_state_changes": [
            {"work": wid, "first": a, "second": b} for wid, a, b in fdiff.link_changes
        ],
        "sources": _source_dicts(_sources_used(data, (*fdiff.first.works, *fdiff.second.works))),
    }


def dumps(obj: dict[str, Any]) -> str:
    """Deterministic JSON text."""
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


# ---------------------------------------------------------------------------
# Text output
# ---------------------------------------------------------------------------


def _link_mark(link: Link | None) -> str:
    if link is None:
        return "no link"
    ev = link.evidence[0]
    where = f" (in {link.witness})" if link.witness else ""
    return f"{link.status} link{where}, {ev.ref}: {ev.quote}"


def _genres(classes: WorkClasses) -> str:
    return "/".join(a.value for a in classes.genres)


def format_filtered_order_text(data: FilterData, view: FilteredOrder, grouping: str) -> str:
    """Print one order through a filter set, with each work's classes and its links there."""
    order = view.order
    lines = [f"{order.id}: {order.name}"]
    lines.append(f"Filters: {view.filters.describe()}")
    lines.append(f"Matching works: {len(view.works)} of {view.total}")
    lines.append("")
    if not view.works:
        lines.append("  (no work in this order passes the filters)")
    last_label = None
    for idx, item in enumerate(view.works, start=1):
        label = segment_label(item.work, grouping)
        if label != last_label:
            heading = "Fragment" if grouping == "fragment" else "Group"
            lines.append(f"  {heading} {label}")
            last_label = label
        c = item.classes
        lines.append(f"    {idx:>2}. #{item.rank:<2} {item.work.id}  {item.work.title}")
        lines.append(
            f"        genre {_genres(c)}; {c.verse_form.value}; "
            f"estate {c.estate.value} ({c.estate.detail}); {c.completeness.value}; "
            f"link {item.link_state}"
        )
        before = item.previous_id or "start"
        after = item.next_id or "end"
        lines.append(f"        before ({before}): {_link_mark(item.link_before)}")
        lines.append(f"        after ({after}): {_link_mark(item.link_after)}")
    sources = _sources_used(data, view.works)
    if sources:
        lines.append("")
        lines.append("Sources cited for these works:")
        for src in sources:
            lines.append(f"  [{src.id}] {src.citation}")
            for note in src.uncertain:
                lines.append(f"    uncertain: {note}")
    return "\n".join(lines) + "\n"


def _span(start: int, end: int) -> str:
    return f"#{start}" if start == end else f"#{start}-{end}"


def format_filtered_diff_text(fdiff: FilteredDiff) -> str:
    """Compare two orders under one filter set: both sequences, then exactly what differs."""
    diff = fdiff.diff
    first, second = fdiff.first, fdiff.second
    lines = [f"{diff.first_id} vs {diff.second_id}"]
    lines.append(f"Filters: {first.filters.describe()}")
    lines.append(
        f"Matching works: {len(first.works)} of {first.total} in {diff.first_id}, "
        f"{len(second.works)} of {second.total} in {diff.second_id}"
    )
    lines.append("")
    width = max(len(diff.first_id), len(diff.second_id))
    for view in (first, second):
        seq = " > ".join(f"{i.work.id}(#{i.rank})" for i in view.works) or "(none)"
        lines.append(f"{view.order.id:<{width}}  {seq}")
    lines.append("")
    if diff.identical:
        lines.append("Under these filters the two orders are identical.")
    else:
        shared = sum(len(b.work_ids) for b in diff.blocks)
        kept = sum(len(b.work_ids) for b in diff.blocks if not b.moved)
        lines.append(f"Shared works: {shared}; kept in the same relative order: {kept}")
        lines.append(f"Only in {diff.first_id}: {', '.join(diff.only_in_first) or 'none'}")
        lines.append(f"Only in {diff.second_id}: {', '.join(diff.only_in_second) or 'none'}")
        lines.append(f"Moved blocks ({len(diff.moved)}, positions in the filtered sequences):")
        if not diff.moved:
            lines.append("  none")
        for block in diff.moved:
            works = " .. ".join(dict.fromkeys((block.work_ids[0], block.work_ids[-1])))
            count = len(block.work_ids)
            lines.append(f"  {works} ({count} {'work' if count == 1 else 'works'})")
            for oid, start, end, after in (
                (diff.first_id, block.first_start, block.first_end, block.first_after),
                (diff.second_id, block.second_start, block.second_end, block.second_after),
            ):
                where = f"after {after}" if after else "at the start"
                lines.append(f"    {oid:<{width}}  {_span(start, end):<7} {where}")
    lines.append("")
    lines.append("Link state changes (same work, different neighbours):")
    if not fdiff.link_changes:
        lines.append("  none")
    for wid, a, b in fdiff.link_changes:
        lines.append(f"  {wid}: {a} in {diff.first_id}, {b} in {diff.second_id}")
    return "\n".join(lines) + "\n"


def format_vocabularies_text(catalogue: TaleOrderCatalogue, data: FilterData) -> str:
    """List every filter value with its meaning and how many works carry it."""
    counts = value_counts(catalogue, data)
    flags = {
        "genre": "--genre",
        "verse_form": "--verse-form",
        "estate": "--estate",
        "completeness": "--completeness",
    }
    lines: list[str] = []
    for dim in DIMENSIONS:
        lines.append(f"{flags[dim]} (works carrying each value)")
        width = max(len(t) for t in data.vocabularies[dim])
        for term, label in data.vocabularies[dim].items():
            lines.append(f"  {term:<{width}}  {counts[dim][term]:>2}  {label}")
        lines.append("")
    lines.append("--link (works in the ellesmere order; depends on each order's neighbours)")
    width = max(len(t) for t in LINK_FILTERS)
    for term in LINK_FILTERS:
        lines.append(f"  {term:<{width}}  {counts['link'][term]:>2}  {LINK_FILTER_HELP[term]}")
    lines.append("")
    lines.append("Several values for one flag are alternatives; different flags must all hold.")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# HTML comparison page
# ---------------------------------------------------------------------------

_CSS = """
:root {
  color-scheme: light dark;
  --bg: #faf7f0; --fg: #2a2520; --muted: #6f665b; --rule: #ddd5c6;
  --accent: #7a4a1e; --card: #f3ede0; --joined: #2f6b3a; --variant: #9a6a12;
  --floating: #a3342b; --absent: #ece6d8;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #1c1a17; --fg: #ebe4d6; --muted: #a39a8b; --rule: #3b362e;
    --accent: #d9a872; --card: #24211c; --joined: #7fc48b; --variant: #e0b45a;
    --floating: #e57f74; --absent: #2a2620;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0; padding: 24px 16px 64px; background: var(--bg); color: var(--fg);
  font: 15px/1.5 Georgia, "Iowan Old Style", serif;
}
main { max-width: 1180px; margin: 0 auto; }
h1 { margin: 0 0 6px; font-size: 1.7rem; color: var(--accent); }
h2 { margin: 30px 0 10px; font-size: 1.15rem; color: var(--accent); }
.meta { color: var(--muted); font-size: 0.9rem; margin: 0 0 14px; }
.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 0.86rem; }
th, td {
  padding: 6px 7px; border-top: 1px solid var(--rule); text-align: left; vertical-align: top;
}
th { color: var(--muted); border-top: none; border-bottom: 2px solid var(--rule); }
.cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 10px; }
.col { background: var(--card); border: 1px solid var(--rule); border-radius: 6px; padding: 10px; }
.col h3 { margin: 0 0 2px; font-size: 0.95rem; }
.col .sub { color: var(--muted); font-size: 0.78rem; margin-bottom: 6px; }
.col ol { margin: 0; padding: 0; list-style: none; font-size: 0.84rem; }
.col li { padding: 2px 0 2px 8px; border-left: 3px solid var(--rule); margin: 0; }
.col li.joined { border-left-color: var(--joined); }
.col li.variant { border-left-color: var(--variant); }
.col li.floating { border-left-color: var(--floating); }
.col li .rk { color: var(--muted); font-variant-numeric: tabular-nums; }
.junction { font-size: 0.72rem; color: var(--muted); padding-left: 14px; }
.junction.explicit { color: var(--joined); }
.junction.variant { color: var(--variant); }
.junction.gap { color: var(--floating); }
.state-joined { color: var(--joined); font-weight: bold; }
.state-variant { color: var(--variant); font-weight: bold; }
.state-floating { color: var(--floating); font-weight: bold; }
td.absent { background: var(--absent); color: var(--muted); text-align: center; }
.tag {
  display: inline-block; padding: 0 6px; border-radius: 9px; border: 1px solid var(--rule);
  font-size: 0.76rem; color: var(--muted); margin: 1px 3px 1px 0;
}
q, .q { font-style: italic; }
.ev { font-size: 0.78rem; color: var(--muted); }
.legend span { margin-right: 14px; }
code { font-size: 0.85em; }
.src-list { padding-left: 20px; font-size: 0.88rem; }
.src-list li { margin-bottom: 6px; }
"""


def _esc(text: str | None) -> str:
    return html.escape(text or "")


def _ev_html(ev: Evidence) -> str:
    parts = [f"[{_esc(ev.source_id)}]"]
    if ev.ref:
        parts.append(_esc(ev.ref))
    if ev.quote:
        parts.append(f"<q>{_esc(ev.quote)}</q>")
    if ev.note:
        parts.append(_esc(ev.note))
    return " ".join(parts)


def _assignment_html(a: Assignment) -> str:
    detail = f" ({_esc(a.detail)})" if a.detail else ""
    evs = "<br>".join(_ev_html(ev) for ev in a.evidence)
    return f'<span class="tag">{_esc(a.value)}</span>{detail}<div class="ev">{evs}</div>'


def render_filters_html(
    catalogue: TaleOrderCatalogue,
    data: FilterData,
    order_ids: Sequence[str] | None = None,
    filters: FilterSet | None = None,
    grouping: str = "fragment",
) -> str:
    """Render a self-contained page comparing orders under one filter set (no scripts)."""
    if grouping not in GROUPINGS:
        raise OrderError(f"unknown grouping {grouping!r}; expected one of {list(GROUPINGS)}")
    ids = list(order_ids) if order_ids else list(catalogue.orders)
    if len(set(ids)) != len(ids):
        raise OrderError("duplicate order id in the comparison")
    active = filters or FilterSet()
    views = [filter_order(catalogue, data, oid, active) for oid in ids]

    columns: list[str] = []
    for view in views:
        items: list[str] = []
        for idx, item in enumerate(view.works):
            if idx > 0:
                prev = view.works[idx - 1]
                if prev.rank + 1 == item.rank:
                    link = item.link_before
                    if link is None:
                        items.append('<li class="junction gap">no link</li>')
                    else:
                        cls = "explicit" if link.status == "explicit" else "variant"
                        if link.status == "spurious":
                            cls = "gap"
                        where = f" (in {link.witness})" if link.witness else ""
                        items.append(
                            f'<li class="junction {cls}">{_esc(link.status)} link{_esc(where)} '
                            f"{_esc(link.evidence[0].ref)}</li>"
                        )
                else:
                    gap = item.rank - prev.rank - 1
                    noun = "work" if gap == 1 else "works"
                    items.append(f'<li class="junction">… {gap} {noun} filtered out</li>')
            items.append(
                f'<li class="{item.link_state}"><span class="rk">{item.rank:>2}</span> '
                f"{_esc(item.work.title.removeprefix('The '))}"
                f' <span class="tag">{_esc(segment_label(item.work, grouping))}</span></li>'
            )
        body = "\n".join(items) or "<li>(no work passes the filters)</li>"
        columns.append(
            '<section class="col">'
            f"<h3>{_esc(view.order.name)}</h3>"
            f'<div class="sub"><code>{_esc(view.order.id)}</code> · '
            f"{len(view.works)} of {view.total} works</div>"
            f"<ol>\n{body}\n</ol></section>"
        )

    # Classification table: one row per work passing in at least one order.
    passing: dict[str, dict[str, AnnotatedWork]] = {}
    for view in views:
        for item in view.works:
            passing.setdefault(item.work.id, {})[view.order.id] = item
    row_ids = [wid for wid in catalogue.works if wid in passing]
    head = "".join(f"<th><code>{_esc(oid)}</code></th>" for oid in ids)
    rows: list[str] = []
    for wid in row_ids:
        work = catalogue.works[wid]
        c = data.works[wid]
        cells: list[str] = []
        for oid in ids:
            item = passing[wid].get(oid)
            if item is None:
                cells.append('<td class="absent">—</td>')
            else:
                cells.append(
                    f'<td>#{item.rank} <span class="state-{item.link_state}">'
                    f"{item.link_state}</span></td>"
                )
        genres = "".join(_assignment_html(a) for a in c.genres)
        rows.append(
            "<tr>"
            f"<td><strong>{_esc(work.title)}</strong><br>"
            f'<span class="ev">{_esc(work.teller)}</span></td>'
            f"<td>{genres}</td>"
            f"<td>{_assignment_html(c.verse_form)}</td>"
            f"<td>{_assignment_html(c.estate)}</td>"
            f"<td>{_assignment_html(c.completeness)}</td>" + "".join(cells) + "</tr>"
        )

    link_rows: list[str] = []
    for link in data.links.values():
        evs = "<br>".join(_ev_html(ev) for ev in link.evidence)
        sigla = ""
        if link.present_in or link.absent_in:
            sigla = (
                f"<br>present in {_esc(' '.join(link.present_in) or '—')}; "
                f"absent from {_esc(' '.join(link.absent_in) or '—')}"
            )
        link_rows.append(
            f"<tr><td><code>{_esc(link.from_id)}</code> → <code>{_esc(link.to_id)}</code></td>"
            f'<td><span class="state-{"joined" if link.status == "explicit" else "variant"}">'
            f'{_esc(link.status)}</span>{sigla}</td><td class="ev">{evs}</td></tr>'
        )

    counts = value_counts(catalogue, data, ids[0])
    vocab_rows: list[str] = []
    for dim in DIMENSIONS:
        for term, label in data.vocabularies[dim].items():
            vocab_rows.append(
                f"<tr><td><code>--{dim.replace('_', '-')} {_esc(term)}</code></td>"
                f"<td>{_esc(label)}</td><td>{counts[dim][term]}</td></tr>"
            )
    for term in LINK_FILTERS:
        vocab_rows.append(
            f"<tr><td><code>--link {term}</code></td><td>{_esc(LINK_FILTER_HELP[term])}</td>"
            f"<td>{counts['link'][term]} (in <code>{_esc(ids[0])}</code>)</td></tr>"
        )

    shown = [v.works for v in views]
    sources = _sources_used(data, [item for works in shown for item in works])
    if not sources:
        sources = list(data.sources.values())
    source_items = []
    for src in sources:
        unc = "".join(f"<br><em>Uncertain:</em> {_esc(u)}" for u in src.uncertain)
        source_items.append(f"<li><code>{_esc(src.id)}</code> {_esc(src.citation)}{unc}</li>")

    filter_note = (
        f"Filters: {_esc(active.describe())}."
        if not active.is_empty()
        else "No filter: every work is shown. Re-render with filters, for example "
        "<code>chaucer tale-order ellesmere hengwrt --genre fabliau --format html</code>."
    )
    return "\n".join(
        [
            "<!DOCTYPE html>",
            '<html lang="en">',
            "<head>",
            '<meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            "<title>Tale Order Filters</title>",
            f"<style>{_CSS}</style>",
            "</head>",
            "<body><main>",
            "<h1>Tale orders through language and narrative filters</h1>",
            f'<p class="meta">{len(ids)} orders · {filter_note} Generated by '
            "<code>chaucer tale-order --format html</code> from "
            "<code>tale_orders.json</code> and <code>tale_filters.json</code>.</p>",
            '<p class="meta legend">Left rule and state: '
            '<span class="state-joined">joined</span> an explicit link joins the work to a '
            "neighbour in that order; "
            '<span class="state-variant">variant</span> only a link found in some manuscripts; '
            '<span class="state-floating">floating</span> no link to either neighbour. '
            "Between consecutive works the link (or its absence) is shown with its Skeat "
            "reference.</p>",
            "<h2>Orders side by side</h2>",
            f'<div class="cols">{"".join(columns)}</div>',
            "<h2>Classification and evidence</h2>",
            '<div class="table-wrap"><table><thead><tr><th>Work</th><th>Genre</th>'
            "<th>Verse form</th><th>Teller's estate</th><th>Completeness</th>"
            f"{head}</tr></thead><tbody>",
            "\n".join(rows),
            "</tbody></table></div>",
            "<h2>Link passages</h2>",
            f'<p class="meta">{_esc(data.text["refs"])}</p>',
            '<div class="table-wrap"><table><thead><tr><th>Joins</th><th>Status</th>'
            "<th>Evidence</th></tr></thead><tbody>",
            "\n".join(link_rows),
            "</tbody></table></div>",
            "<h2>Filter values</h2>",
            '<div class="table-wrap"><table><thead><tr><th>Flag</th><th>Meaning</th>'
            "<th>Works</th></tr></thead><tbody>",
            "\n".join(vocab_rows),
            "</tbody></table></div>",
            "<h2>Sources</h2>",
            f'<ul class="src-list">{"".join(source_items)}</ul>',
            "</main></body></html>",
            "",
        ]
    )
