"""Sourced scholarly tale-order catalogue, parallel comparator, and filter-sets."""

from __future__ import annotations

import html
import json
from collections.abc import Sequence
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

SCHEMA = "chaucer.tale-orders/1"
COMPARISON_SCHEMA = "chaucer.order-comparison/1"

WORK_KINDS = frozenset({"frame", "tale"})
FORMS = frozenset({"verse", "prose"})
VERSE_FORMS = frozenset({"heroic_couplet", "rhyme_royal", "monk_stanza", "tail_rhyme", "prose"})
COMPLETIONS = frozenset({"complete", "unfinished", "interrupted"})
GENRES = frozenset(
    {"frame", "romance", "fabliau", "hagiography", "exemplum", "beast_fable", "satire", "treatise"}
)
ORDER_KINDS = frozenset({"manuscript", "editorial", "reconstructed_manuscript", "derived"})
ORDER_DIFF_SCHEMA = "chaucer.order-diff/1"
ORDER_VIEW_SCHEMA = "chaucer.order-view/1"
GROUPINGS = ("fragment", "group")

_SOURCE_KEYS = ("id", "citation")
_WORK_KEYS = (
    "id",
    "title",
    "kind",
    "teller",
    "gp_order",
    "fragment_ellesmere",
    "group_skeat",
    "form",
    "verse_form",
    "completion",
    "genre",
    "linguistic_features",
    "narrative_themes",
    "roadside_marker",
    "corpus_id",
)
_ORDER_KEYS = (
    "id",
    "name",
    "witness_or_editor",
    "date",
    "kind",
    "source_ids",
    "rationale",
    "notes",
    "sequence",
    "additions",
)
_PILGRIM_KEYS = ("pilgrim", "gp_order", "note")

_CSS = """
:root {
  color-scheme: light dark;
  --bg: #faf7f0; --fg: #2a2520; --muted: #6f665b; --rule: #ddd5c6;
  --ok: #2f6b3a; --bad: #a3342b; --accent: #7a4a1e; --card: #f3ede0;
  --shift: #fff1cf; --absent: #ece6d8;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #1c1a17; --fg: #ebe4d6; --muted: #a39a8b; --rule: #3b362e;
    --ok: #7fc48b; --bad: #e57f74; --accent: #d9a872; --card: #24211c;
    --shift: #3b3019; --absent: #2a2620;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0; padding: 24px 16px 64px; background: var(--bg); color: var(--fg);
  font: 15px/1.5 Georgia, "Iowan Old Style", serif;
}
main { max-width: 1120px; margin: 0 auto; }
h1 { margin: 0 0 6px; font-size: 1.7rem; color: var(--accent); }
h2 { margin: 28px 0 10px; font-size: 1.1rem; color: var(--accent); }
.meta { color: var(--muted); font-size: 0.9rem; margin: 0 0 18px; }
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; }
.card {
  background: var(--card); border: 1px solid var(--rule); border-radius: 6px;
  padding: 12px 14px; font-size: 0.88rem;
}
.card h3 { margin: 0 0 4px; font-size: 1rem; color: var(--fg); }
.card .sub { color: var(--muted); font-size: 0.82rem; margin-bottom: 6px; }
.card p { margin: 6px 0 0; }
.tag {
  display: inline-block; padding: 1px 7px; border-radius: 10px;
  border: 1px solid var(--rule); font-size: 0.78rem; color: var(--muted);
  margin: 2px 4px 2px 0;
}
.ok { color: var(--ok); font-weight: bold; }
.bad { color: var(--bad); font-weight: bold; }
.filters-radio { position: absolute; opacity: 0; pointer-events: none; }
.filters { display: flex; flex-wrap: wrap; gap: 8px; margin: 16px 0 12px; }
.filters label {
  padding: 4px 12px; border: 1px solid var(--rule); border-radius: 14px;
  cursor: pointer; font-size: 0.88rem;
}
#f-all:checked ~ .filters label[for="f-all"],
#f-verse:checked ~ .filters label[for="f-verse"],
#f-prose:checked ~ .filters label[for="f-prose"],
#f-marriage:checked ~ .filters label[for="f-marriage"],
#f-roadside:checked ~ .filters label[for="f-roadside"],
#f-frag:checked ~ .filters label[for="f-frag"] {
  background: var(--accent); color: var(--bg); border-color: var(--accent);
}
#f-verse:checked ~ .matrix tbody tr:not(.is-verse),
#f-prose:checked ~ .matrix tbody tr:not(.is-prose),
#f-marriage:checked ~ .matrix tbody tr:not(.is-marriage),
#f-roadside:checked ~ .matrix tbody tr:not(.is-roadside),
#f-frag:checked ~ .matrix tbody tr:not(.is-frag) { display: none; }
.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 0.88rem; }
th, td {
  padding: 7px 8px; border-top: 1px solid var(--rule); text-align: left;
  vertical-align: top;
}
th {
  color: var(--muted); font-weight: bold;
  border-top: none; border-bottom: 2px solid var(--rule);
}
td.rank { text-align: center; font-variant-numeric: tabular-nums; white-space: nowrap; }
td.rank.shifted { background: var(--shift); font-weight: bold; }
td.rank.absent { background: var(--absent); color: var(--muted); }
.src-list { padding-left: 20px; font-size: 0.88rem; }
.src-list li { margin-bottom: 6px; }
"""


class OrderError(ValueError):
    """Raised when a tale-order catalogue, query, or comparison input is invalid."""


@dataclass(frozen=True)
class SourceRef:
    """A primary or scholarly bibliographic source cited by tale orders."""

    id: str
    citation: str
    uncertain: tuple[str, ...] = ()


@dataclass(frozen=True)
class Work:
    """One work (frame piece or tale) in the Canterbury Tales catalogue."""

    id: str
    title: str
    kind: str
    teller: str
    gp_order: int | None
    fragment_ellesmere: str
    group_skeat: str
    form: str
    verse_form: str
    completion: str
    genre: str
    linguistic_features: tuple[str, ...]
    narrative_themes: tuple[str, ...]
    roadside_marker: str | None
    corpus_id: str | None


@dataclass(frozen=True)
class TaleAddition:
    """An interpolated or non-Chaucerian work present in a witness order."""

    after: str
    work: str
    status: str


@dataclass(frozen=True)
class TaleOrder:
    """One sourced manuscript or editorial ordering of the Canterbury Tales."""

    id: str
    name: str
    witness_or_editor: str
    date: str
    kind: str
    source_ids: tuple[str, ...]
    rationale: str
    notes: str
    sequence: tuple[str, ...]
    additions: tuple[TaleAddition, ...]
    uncertain: tuple[str, ...] = ()


@dataclass(frozen=True)
class UnassignedPilgrim:
    """A pilgrim introduced in the General Prologue with no surviving tale."""

    pilgrim: str
    gp_order: int
    note: str


@dataclass(frozen=True)
class TaleOrderCatalogue:
    """Validated catalogue of Canterbury Tales works, sources, and scholarly orders."""

    sources: dict[str, SourceRef]
    roadside_itinerary: tuple[str, ...]
    works: dict[str, Work]
    orders: dict[str, TaleOrder]
    unassigned_pilgrims: tuple[UnassignedPilgrim, ...]


@dataclass(frozen=True)
class OrderFilter:
    """Linguistic and narrative filter criteria applied across tale orders."""

    form: str | None = None
    verse_form: str | None = None
    linguistic_feature: str | None = None
    kind: str | None = None
    genre: str | None = None
    completion: str | None = None
    narrative_theme: str | None = None
    roadside_only: bool = False

    def is_empty(self) -> bool:
        """Return True when no filter predicate is active."""
        return (
            self.form is None
            and self.verse_form is None
            and self.linguistic_feature is None
            and self.kind is None
            and self.genre is None
            and self.completion is None
            and self.narrative_theme is None
            and not self.roadside_only
        )

    def to_dict(self) -> dict[str, Any]:
        """Return a deterministic JSON-ready mapping of the filter settings."""
        return {
            "completion": self.completion,
            "form": self.form,
            "genre": self.genre,
            "kind": self.kind,
            "linguistic_feature": self.linguistic_feature,
            "narrative_theme": self.narrative_theme,
            "roadside_only": self.roadside_only,
            "verse_form": self.verse_form,
        }


@dataclass(frozen=True)
class OrderedWork:
    """A work paired with its rank in the full order and in the filtered view."""

    work: Work
    order_rank: int
    filtered_rank: int


@dataclass(frozen=True)
class ItineraryStop:
    """One geographic roadside reference encountered in an order."""

    work_id: str
    marker: str
    order_rank: int
    itinerary_index: int


@dataclass(frozen=True)
class ItineraryCheck:
    """Result of checking a tale order against the Southwark-to-Canterbury route."""

    order_id: str
    stops: tuple[ItineraryStop, ...]
    monotonic: bool
    inversions: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class DisplacedWork:
    """A work whose rank differs between two compared orders."""

    work_id: str
    rank_first: int
    rank_second: int
    delta: int


@dataclass(frozen=True)
class PairwiseDiff:
    """Quantified comparison between two orders over their filtered works."""

    first_id: str
    second_id: str
    shared_count: int
    only_in_first: tuple[str, ...]
    only_in_second: tuple[str, ...]
    inversions: int
    kendall_tau: float | None
    max_rank_shift: int
    max_shift_works: tuple[str, ...]
    displaced: tuple[DisplacedWork, ...]


@dataclass(frozen=True)
class ComparisonRow:
    """One work row in a side-by-side comparison across multiple orders."""

    work: Work
    order_ranks: dict[str, int | None]
    filtered_ranks: dict[str, int | None]


@dataclass(frozen=True)
class OrderComparison:
    """Full result of comparing two or more tale orders under an optional filter-set."""

    catalogue: TaleOrderCatalogue
    orders: tuple[TaleOrder, ...]
    filters: OrderFilter
    filtered_orders: dict[str, tuple[OrderedWork, ...]]
    rows: tuple[ComparisonRow, ...]
    itinerary_checks: dict[str, ItineraryCheck]
    pairwise_diffs: tuple[PairwiseDiff, ...]


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require_str(obj: dict[str, Any], key: str, where: str) -> str:
    val = obj.get(key)
    if not isinstance(val, str) or not val:
        raise OrderError(f"{where}.{key} must be a non-empty string")
    return val


def _require_optional_str(obj: dict[str, Any], key: str, where: str) -> str | None:
    val = obj.get(key)
    if val is None:
        return None
    if not isinstance(val, str) or not val:
        raise OrderError(f"{where}.{key} must be a non-empty string or null")
    return val


def _require_str_list(
    obj: dict[str, Any], key: str, where: str, *, allow_empty: bool = False
) -> tuple[str, ...]:
    val = obj.get(key)
    if not isinstance(val, list) or (not allow_empty and not val):
        raise OrderError(f"{where}.{key} must be a list of strings")
    items: list[str] = []
    for idx, entry in enumerate(val):
        if not isinstance(entry, str) or not entry:
            raise OrderError(f"{where}.{key}[{idx}] must be a non-empty string")
        items.append(entry)
    return tuple(items)


def _optional_str_list(obj: dict[str, Any], key: str, where: str) -> tuple[str, ...]:
    """Return ``obj[key]`` as a tuple of strings, or ``()`` when the key is absent."""
    if key not in obj:
        return ()
    return _require_str_list(obj, key, where, allow_empty=True)


def _require_enum(value: str, allowed: frozenset[str], where: str) -> str:
    if value not in allowed:
        raise OrderError(f"{where} {value!r} must be one of {sorted(allowed)}")
    return value


def validate_catalogue(data: dict[str, Any]) -> TaleOrderCatalogue:
    """Validate a raw tale-order catalogue mapping and return typed structures."""
    if not isinstance(data, dict):
        raise OrderError("catalogue must be a JSON object")
    if data.get("schema") != SCHEMA:
        raise OrderError(f"schema must be {SCHEMA!r}, got {data.get('schema')!r}")
    for key in ("sources", "roadside_itinerary", "works", "orders", "unassigned_pilgrims"):
        if key not in data:
            raise OrderError(f"missing key {key!r}")

    itinerary = _require_str_list(data, "roadside_itinerary", "catalogue")
    if len(set(itinerary)) != len(itinerary):
        raise OrderError("roadside_itinerary contains duplicate stops")
    itinerary_set = set(itinerary)

    sources_raw = data["sources"]
    if not isinstance(sources_raw, list) or not sources_raw:
        raise OrderError("sources must be a non-empty array")
    sources: dict[str, SourceRef] = {}
    for idx, item in enumerate(sources_raw):
        where = f"sources[{idx}]"
        if not isinstance(item, dict):
            raise OrderError(f"{where} must be an object")
        for key in _SOURCE_KEYS:
            if key not in item:
                raise OrderError(f"{where} missing {key!r}")
        sid = _require_str(item, "id", where)
        if sid in sources:
            raise OrderError(f"duplicate source id {sid!r}")
        sources[sid] = SourceRef(
            id=sid,
            citation=_require_str(item, "citation", where),
            uncertain=_optional_str_list(item, "uncertain", where),
        )

    works_raw = data["works"]
    if not isinstance(works_raw, list) or not works_raw:
        raise OrderError("works must be a non-empty array")
    works: dict[str, Work] = {}
    for idx, item in enumerate(works_raw):
        where = f"works[{idx}]"
        if not isinstance(item, dict):
            raise OrderError(f"{where} must be an object")
        for key in _WORK_KEYS:
            if key not in item:
                raise OrderError(f"{where} missing {key!r}")
        wid = _require_str(item, "id", where)
        if wid in works:
            raise OrderError(f"duplicate work id {wid!r}")
        gp_order = item["gp_order"]
        if gp_order is not None and (not _is_int(gp_order) or gp_order < 1):
            raise OrderError(f"{where}.gp_order must be a positive integer or null")
        marker = _require_optional_str(item, "roadside_marker", where)
        if marker is not None and marker not in itinerary_set:
            raise OrderError(f"{where}.roadside_marker {marker!r} not in roadside_itinerary")
        form = _require_enum(_require_str(item, "form", where), FORMS, f"{where}.form")
        verse_form = _require_enum(
            _require_str(item, "verse_form", where), VERSE_FORMS, f"{where}.verse_form"
        )
        if (form == "prose") != (verse_form == "prose"):
            raise OrderError(f"{where}: prose form and prose verse_form must agree")
        works[wid] = Work(
            id=wid,
            title=_require_str(item, "title", where),
            kind=_require_enum(_require_str(item, "kind", where), WORK_KINDS, f"{where}.kind"),
            teller=_require_str(item, "teller", where),
            gp_order=gp_order,
            fragment_ellesmere=_require_str(item, "fragment_ellesmere", where),
            group_skeat=_require_str(item, "group_skeat", where),
            form=form,
            verse_form=verse_form,
            completion=_require_enum(
                _require_str(item, "completion", where), COMPLETIONS, f"{where}.completion"
            ),
            genre=_require_enum(_require_str(item, "genre", where), GENRES, f"{where}.genre"),
            linguistic_features=_require_str_list(item, "linguistic_features", where),
            narrative_themes=_require_str_list(item, "narrative_themes", where, allow_empty=True),
            roadside_marker=marker,
            corpus_id=_require_optional_str(item, "corpus_id", where),
        )

    orders_raw = data["orders"]
    if not isinstance(orders_raw, list) or not orders_raw:
        raise OrderError("orders must be a non-empty array")
    orders: dict[str, TaleOrder] = {}
    for idx, item in enumerate(orders_raw):
        where = f"orders[{idx}]"
        if not isinstance(item, dict):
            raise OrderError(f"{where} must be an object")
        for key in _ORDER_KEYS:
            if key not in item:
                raise OrderError(f"{where} missing {key!r}")
        oid = _require_str(item, "id", where)
        if oid in orders:
            raise OrderError(f"duplicate order id {oid!r}")
        sids = _require_str_list(item, "source_ids", where)
        for sid in sids:
            if sid not in sources:
                raise OrderError(f"{where}.source_ids references unknown source {sid!r}")
        seq = _require_str_list(item, "sequence", where)
        if len(set(seq)) != len(seq):
            raise OrderError(f"{where}.sequence contains duplicate work ids")
        for wid in seq:
            if wid not in works:
                raise OrderError(f"{where}.sequence references unknown work {wid!r}")
        additions_raw = item["additions"]
        if not isinstance(additions_raw, list):
            raise OrderError(f"{where}.additions must be an array")
        additions: list[TaleAddition] = []
        for aidx, add in enumerate(additions_raw):
            awhere = f"{where}.additions[{aidx}]"
            if not isinstance(add, dict):
                raise OrderError(f"{awhere} must be an object")
            after = _require_str(add, "after", awhere)
            if after not in works:
                raise OrderError(f"{awhere}.after references unknown work {after!r}")
            additions.append(
                TaleAddition(
                    after=after,
                    work=_require_str(add, "work", awhere),
                    status=_require_str(add, "status", awhere),
                )
            )
        orders[oid] = TaleOrder(
            id=oid,
            name=_require_str(item, "name", where),
            witness_or_editor=_require_str(item, "witness_or_editor", where),
            date=_require_str(item, "date", where),
            kind=_require_enum(_require_str(item, "kind", where), ORDER_KINDS, f"{where}.kind"),
            source_ids=sids,
            rationale=_require_str(item, "rationale", where),
            notes=_require_str(item, "notes", where),
            sequence=seq,
            additions=tuple(additions),
            uncertain=_optional_str_list(item, "uncertain", where),
        )

    pilgrims_raw = data["unassigned_pilgrims"]
    if not isinstance(pilgrims_raw, list):
        raise OrderError("unassigned_pilgrims must be an array")
    pilgrims: list[UnassignedPilgrim] = []
    for idx, item in enumerate(pilgrims_raw):
        where = f"unassigned_pilgrims[{idx}]"
        if not isinstance(item, dict):
            raise OrderError(f"{where} must be an object")
        for key in _PILGRIM_KEYS:
            if key not in item:
                raise OrderError(f"{where} missing {key!r}")
        gp_order = item["gp_order"]
        if not _is_int(gp_order) or gp_order < 1:
            raise OrderError(f"{where}.gp_order must be a positive integer")
        pilgrims.append(
            UnassignedPilgrim(
                pilgrim=_require_str(item, "pilgrim", where),
                gp_order=gp_order,
                note=_require_str(item, "note", where),
            )
        )

    return TaleOrderCatalogue(
        sources=sources,
        roadside_itinerary=itinerary,
        works=works,
        orders=orders,
        unassigned_pilgrims=tuple(pilgrims),
    )


def load_catalogue(path: Path | None = None) -> TaleOrderCatalogue:
    """Load and validate the tale-order catalogue (packaged by default)."""
    if path is None:
        text = resources.files("chaucer").joinpath("data/tale_orders.json").read_text("utf-8")
    else:
        text = Path(path).read_text("utf-8")
    return validate_catalogue(json.loads(text))


def _validate_filters(catalogue: TaleOrderCatalogue, filters: OrderFilter) -> None:
    if filters.form is not None and filters.form not in FORMS:
        raise OrderError(f"unknown form {filters.form!r}; expected one of {sorted(FORMS)}")
    if filters.verse_form is not None and filters.verse_form not in VERSE_FORMS:
        raise OrderError(
            f"unknown verse_form {filters.verse_form!r}; expected one of {sorted(VERSE_FORMS)}"
        )
    if filters.kind is not None and filters.kind not in WORK_KINDS:
        raise OrderError(f"unknown kind {filters.kind!r}; expected one of {sorted(WORK_KINDS)}")
    if filters.genre is not None and filters.genre not in GENRES:
        raise OrderError(f"unknown genre {filters.genre!r}; expected one of {sorted(GENRES)}")
    if filters.completion is not None and filters.completion not in COMPLETIONS:
        raise OrderError(
            f"unknown completion {filters.completion!r}; expected one of {sorted(COMPLETIONS)}"
        )
    known_ling = sorted({f for w in catalogue.works.values() for f in w.linguistic_features})
    if filters.linguistic_feature is not None and filters.linguistic_feature not in known_ling:
        raise OrderError(
            f"unknown linguistic_feature {filters.linguistic_feature!r}; "
            f"expected one of {known_ling}"
        )
    known_themes = sorted({t for w in catalogue.works.values() for t in w.narrative_themes})
    if filters.narrative_theme is not None and filters.narrative_theme not in known_themes:
        raise OrderError(
            f"unknown narrative_theme {filters.narrative_theme!r}; expected one of {known_themes}"
        )


def _matches_filter(work: Work, filters: OrderFilter) -> bool:
    if filters.form is not None and work.form != filters.form:
        return False
    if filters.verse_form is not None and work.verse_form != filters.verse_form:
        return False
    if (
        filters.linguistic_feature is not None
        and filters.linguistic_feature not in work.linguistic_features
    ):
        return False
    if filters.kind is not None and work.kind != filters.kind:
        return False
    if filters.genre is not None and work.genre != filters.genre:
        return False
    if filters.completion is not None and work.completion != filters.completion:
        return False
    if filters.narrative_theme is not None and filters.narrative_theme not in work.narrative_themes:
        return False
    return not (filters.roadside_only and work.roadside_marker is None)


def filter_order(
    catalogue: TaleOrderCatalogue, order_id: str, filters: OrderFilter | None = None
) -> list[OrderedWork]:
    """Return works in ``order_id`` matching ``filters``, preserving sequence order."""
    if order_id not in catalogue.orders:
        raise OrderError(f"unknown order {order_id!r}; expected one of {sorted(catalogue.orders)}")
    active = filters or OrderFilter()
    _validate_filters(catalogue, active)
    order = catalogue.orders[order_id]
    out: list[OrderedWork] = []
    for order_rank, wid in enumerate(order.sequence, start=1):
        work = catalogue.works[wid]
        if _matches_filter(work, active):
            out.append(OrderedWork(work=work, order_rank=order_rank, filtered_rank=len(out) + 1))
    return out


def check_itinerary(catalogue: TaleOrderCatalogue, order_id: str) -> ItineraryCheck:
    """Check whether roadside markers in ``order_id`` move monotonically toward Canterbury."""
    if order_id not in catalogue.orders:
        raise OrderError(f"unknown order {order_id!r}; expected one of {sorted(catalogue.orders)}")
    itinerary_rank = {stop: idx for idx, stop in enumerate(catalogue.roadside_itinerary)}
    stops: list[ItineraryStop] = []
    for rank, wid in enumerate(catalogue.orders[order_id].sequence, start=1):
        marker = catalogue.works[wid].roadside_marker
        if marker is not None:
            stops.append(
                ItineraryStop(
                    work_id=wid,
                    marker=marker,
                    order_rank=rank,
                    itinerary_index=itinerary_rank[marker],
                )
            )
    inversions: list[tuple[str, str]] = []
    for i, earlier in enumerate(stops):
        for later in stops[i + 1 :]:
            if earlier.itinerary_index > later.itinerary_index:
                inversions.append((earlier.marker, later.marker))
    return ItineraryCheck(
        order_id=order_id,
        stops=tuple(stops),
        monotonic=not inversions,
        inversions=tuple(inversions),
    )


def _pairwise_diff(
    first_id: str,
    first_items: Sequence[OrderedWork],
    second_id: str,
    second_items: Sequence[OrderedWork],
) -> PairwiseDiff:
    """Compute relative ordering inversions (Kendall tau) and rank shifts between two orders.

    ``inversions`` and ``kendall_tau`` evaluate relative order across shared filtered works.
    ``displaced`` and ``max_rank_shift`` record differences in full-order position (``order_rank``)
    so shifts introduced by surrounding tales remain visible even under narrow filters.
    """
    first_filtered = {item.work.id: item.filtered_rank for item in first_items}
    second_filtered = {item.work.id: item.filtered_rank for item in second_items}
    first_order = {item.work.id: item.order_rank for item in first_items}
    second_order = {item.work.id: item.order_rank for item in second_items}

    only_first = tuple(item.work.id for item in first_items if item.work.id not in second_filtered)
    only_second = tuple(item.work.id for item in second_items if item.work.id not in first_filtered)
    shared = [item.work.id for item in first_items if item.work.id in second_filtered]

    concordant = 0
    discordant = 0
    for i, wid_a in enumerate(shared):
        for wid_b in shared[i + 1 :]:
            # shared follows first_filtered ascending order; compare second_filtered positions
            if second_filtered[wid_a] < second_filtered[wid_b]:
                concordant += 1
            else:
                discordant += 1
    total_pairs = concordant + discordant
    tau = round((concordant - discordant) / total_pairs, 4) if total_pairs else None

    displaced: list[DisplacedWork] = []
    max_shift = 0
    max_shift_works: list[str] = []
    for wid in shared:
        r1 = first_order[wid]
        r2 = second_order[wid]
        if r1 != r2:
            delta = r2 - r1
            displaced.append(DisplacedWork(work_id=wid, rank_first=r1, rank_second=r2, delta=delta))
            abs_delta = abs(delta)
            if abs_delta > max_shift:
                max_shift = abs_delta
                max_shift_works = [wid]
            elif abs_delta == max_shift:
                max_shift_works.append(wid)

    # Keep first_filtered referenced so unused warnings never occur if logic evolves
    _ = first_filtered
    return PairwiseDiff(
        first_id=first_id,
        second_id=second_id,
        shared_count=len(shared),
        only_in_first=only_first,
        only_in_second=only_second,
        inversions=discordant,
        kendall_tau=tau,
        max_rank_shift=max_shift,
        max_shift_works=tuple(max_shift_works),
        displaced=tuple(displaced),
    )


def compare_orders(
    catalogue: TaleOrderCatalogue,
    order_ids: Sequence[str] | None = None,
    filters: OrderFilter | None = None,
) -> OrderComparison:
    """Compare two or more scholarly orders in parallel under optional filters."""
    chosen_ids = list(catalogue.orders) if order_ids is None else list(order_ids)
    if len(set(chosen_ids)) != len(chosen_ids):
        raise OrderError("duplicate order id in comparison")
    if len(chosen_ids) < 2:
        raise OrderError("comparing orders requires at least two distinct order ids")
    for oid in chosen_ids:
        if oid not in catalogue.orders:
            raise OrderError(f"unknown order {oid!r}; expected one of {sorted(catalogue.orders)}")

    active = filters or OrderFilter()
    _validate_filters(catalogue, active)

    filtered_orders: dict[str, tuple[OrderedWork, ...]] = {
        oid: tuple(filter_order(catalogue, oid, active)) for oid in chosen_ids
    }
    order_rank_maps: dict[str, dict[str, int]] = {
        oid: {item.work.id: item.order_rank for item in items}
        for oid, items in filtered_orders.items()
    }
    filtered_rank_maps: dict[str, dict[str, int]] = {
        oid: {item.work.id: item.filtered_rank for item in items}
        for oid, items in filtered_orders.items()
    }

    seen_works: list[str] = []
    seen_set: set[str] = set()
    for oid in chosen_ids:
        for item in filtered_orders[oid]:
            if item.work.id not in seen_set:
                seen_set.add(item.work.id)
                seen_works.append(item.work.id)

    rows = tuple(
        ComparisonRow(
            work=catalogue.works[wid],
            order_ranks={oid: order_rank_maps[oid].get(wid) for oid in chosen_ids},
            filtered_ranks={oid: filtered_rank_maps[oid].get(wid) for oid in chosen_ids},
        )
        for wid in seen_works
    )

    itinerary_checks = {oid: check_itinerary(catalogue, oid) for oid in chosen_ids}
    diffs: list[PairwiseDiff] = []
    for i, first_id in enumerate(chosen_ids):
        for second_id in chosen_ids[i + 1 :]:
            diffs.append(
                _pairwise_diff(
                    first_id, filtered_orders[first_id], second_id, filtered_orders[second_id]
                )
            )

    return OrderComparison(
        catalogue=catalogue,
        orders=tuple(catalogue.orders[oid] for oid in chosen_ids),
        filters=active,
        filtered_orders=filtered_orders,
        rows=rows,
        itinerary_checks=itinerary_checks,
        pairwise_diffs=tuple(diffs),
    )


def comparison_to_dict(comparison: OrderComparison) -> dict[str, Any]:
    """Serialize an :class:`OrderComparison` to a deterministic JSON-ready mapping."""
    return {
        "schema": COMPARISON_SCHEMA,
        "orders": [
            {
                "id": order.id,
                "name": order.name,
                "witness_or_editor": order.witness_or_editor,
                "date": order.date,
                "kind": order.kind,
                "source_ids": list(order.source_ids),
                "total_works": len(order.sequence),
                "filtered_works": len(comparison.filtered_orders[order.id]),
                "additions": [
                    {"after": add.after, "work": add.work, "status": add.status}
                    for add in order.additions
                ],
            }
            for order in comparison.orders
        ],
        "filters": comparison.filters.to_dict(),
        "itinerary": {
            oid: {
                "monotonic": check.monotonic,
                "inversions": [list(pair) for pair in check.inversions],
                "stops": [
                    {"work_id": stop.work_id, "marker": stop.marker, "order_rank": stop.order_rank}
                    for stop in check.stops
                ],
            }
            for oid, check in comparison.itinerary_checks.items()
        },
        "rows": [
            {
                "id": row.work.id,
                "title": row.work.title,
                "teller": row.work.teller,
                "kind": row.work.kind,
                "form": row.work.form,
                "verse_form": row.work.verse_form,
                "genre": row.work.genre,
                "completion": row.work.completion,
                "linguistic_features": list(row.work.linguistic_features),
                "narrative_themes": list(row.work.narrative_themes),
                "roadside_marker": row.work.roadside_marker,
                "order_ranks": dict(row.order_ranks),
                "filtered_ranks": dict(row.filtered_ranks),
            }
            for row in comparison.rows
        ],
        "pairwise": [
            {
                "first": diff.first_id,
                "second": diff.second_id,
                "shared_count": diff.shared_count,
                "only_in_first": list(diff.only_in_first),
                "only_in_second": list(diff.only_in_second),
                "inversions": diff.inversions,
                "kendall_tau": diff.kendall_tau,
                "max_rank_shift": diff.max_rank_shift,
                "max_shift_works": list(diff.max_shift_works),
                "displaced": [
                    {
                        "work_id": d.work_id,
                        "rank_first": d.rank_first,
                        "rank_second": d.rank_second,
                        "delta": d.delta,
                    }
                    for d in diff.displaced
                ],
            }
            for diff in comparison.pairwise_diffs
        ],
        "unassigned_pilgrims": [
            {"pilgrim": p.pilgrim, "gp_order": p.gp_order, "note": p.note}
            for p in comparison.catalogue.unassigned_pilgrims
        ],
    }


def dumps(comparison: OrderComparison) -> str:
    """Format an :class:`OrderComparison` as deterministic, pretty-printed JSON."""
    return (
        json.dumps(comparison_to_dict(comparison), indent=2, sort_keys=True, ensure_ascii=False)
        + "\n"
    )


def format_comparison_text(comparison: OrderComparison) -> str:
    """Format an :class:`OrderComparison` as a readable plain-text report."""
    lines: list[str] = ["Canterbury Tales — Scholarly Order Comparison"]
    lines.append("Orders: " + ", ".join(f"{o.id} ({len(o.sequence)})" for o in comparison.orders))
    active = {k: v for k, v in comparison.filters.to_dict().items() if v not in (None, False)}
    if active:
        lines.append("Filters: " + ", ".join(f"{k}={v}" for k, v in sorted(active.items())))
    else:
        lines.append("Filters: none")

    lines.append("")
    lines.append("Roadside itinerary (Southwark -> Canterbury):")
    for order in comparison.orders:
        chk = comparison.itinerary_checks[order.id]
        status = "monotonic" if chk.monotonic else f"inverted {chk.inversions}"
        route = " -> ".join(f"{s.marker} (#{s.order_rank})" for s in chk.stops)
        lines.append(f"  {order.id}: {status} | {route}")

    lines.append("")
    lines.append(f"Works ({len(comparison.rows)} matching):")
    col_ids = [o.id for o in comparison.orders]
    header = "  " + f"{'Work':<24}" + " ".join(f"{oid:>12}" for oid in col_ids)
    lines.append(header)
    for row in comparison.rows:
        cells = []
        for oid in col_ids:
            rk = row.order_ranks[oid]
            cells.append(f"{rk:>12}" if rk is not None else f"{'--':>12}")
        lines.append(f"  {row.work.id:<24}" + " ".join(cells))

    lines.append("")
    lines.append("Pairwise divergence:")
    for diff in comparison.pairwise_diffs:
        tau_str = f"{diff.kendall_tau:.4f}" if diff.kendall_tau is not None else "n/a"
        lines.append(
            f"  {diff.first_id} vs {diff.second_id}: shared={diff.shared_count}, "
            f"inversions={diff.inversions}, tau={tau_str}, max_shift={diff.max_rank_shift}"
        )
        if diff.only_in_first:
            lines.append(f"    only in {diff.first_id}: {', '.join(diff.only_in_first)}")
        if diff.only_in_second:
            lines.append(f"    only in {diff.second_id}: {', '.join(diff.only_in_second)}")
    return "\n".join(lines) + "\n"


def _row_classes(work: Work) -> str:
    classes = ["is-verse" if work.form == "verse" else "is-prose"]
    if "marriage-group" in work.narrative_themes:
        classes.append("is-marriage")
    if work.roadside_marker is not None:
        classes.append("is-roadside")
    if work.completion != "complete":
        classes.append("is-frag")
    return " ".join(classes)


def render_comparison_html(comparison: OrderComparison) -> str:
    """Render a self-contained, deterministic HTML comparison page (no scripts, no network)."""
    orders = comparison.orders
    anchor_id = orders[0].id
    active = {k: v for k, v in comparison.filters.to_dict().items() if v not in (None, False)}
    filter_note = (
        "Active CLI filters: " + ", ".join(f"{k}={v}" for k, v in sorted(active.items()))
        if active
        else "All surviving works shown; use the linguistic and narrative pills below to filter."
    )

    order_cards: list[str] = []
    cited_source_ids: list[str] = []
    for order in orders:
        for sid in order.source_ids:
            if sid not in cited_source_ids:
                cited_source_ids.append(sid)
        add_note = ""
        if order.additions:
            parts = [f"+ {a.work} after {a.after} ({a.status})" for a in order.additions]
            add_note = f"<p><strong>Witness additions:</strong> {html.escape('; '.join(parts))}</p>"
        order_cards.append(
            "\n".join(
                [
                    '<article class="card">',
                    f"<h3>{html.escape(order.name)}</h3>",
                    f'<div class="sub"><code>{html.escape(order.id)}</code> · '
                    f"{html.escape(order.kind)} · {html.escape(order.date)} · "
                    f"{len(order.sequence)} works</div>",
                    f"<div>{html.escape(order.witness_or_editor)}</div>",
                    f"<p>{html.escape(order.rationale)}</p>",
                    add_note,
                    "</article>",
                ]
            )
        )

    itinerary_rows: list[str] = []
    for order in orders:
        chk = comparison.itinerary_checks[order.id]
        verdict = (
            '<span class="ok">monotonic</span>'
            if chk.monotonic
            else '<span class="bad">inverted: '
            + html.escape(", ".join(f"{a} -> {b}" for a, b in chk.inversions))
            + "</span>"
        )
        route = " → ".join(f"{s.marker} (#{s.order_rank})" for s in chk.stops)
        itinerary_rows.append(
            f"<tr><td><code>{html.escape(order.id)}</code></td>"
            f"<td>{verdict}</td><td>{html.escape(route)}</td></tr>"
        )

    matrix_head = "".join(f"<th>{html.escape(order.id)}</th>" for order in orders)
    matrix_rows: list[str] = []
    for row in comparison.rows:
        w = row.work
        anchor_rank = row.order_ranks[anchor_id]
        rank_cells: list[str] = []
        for order in orders:
            rk = row.order_ranks[order.id]
            if rk is None:
                rank_cells.append('<td class="rank absent">—</td>')
            elif anchor_rank is not None and rk != anchor_rank:
                delta = rk - anchor_rank
                sign = "+" if delta > 0 else ""
                rank_cells.append(f'<td class="rank shifted">{rk} ({sign}{delta})</td>')
            else:
                rank_cells.append(f'<td class="rank">{rk}</td>')
        ling = " ".join(
            f'<span class="tag">{html.escape(tag)}</span>' for tag in w.linguistic_features
        )
        themes = " ".join(
            f'<span class="tag">{html.escape(tag)}</span>' for tag in w.narrative_themes
        )
        stop = html.escape(w.roadside_marker) if w.roadside_marker else "—"
        matrix_rows.append(
            f'<tr class="{_row_classes(w)}">'
            f"<td><strong>{html.escape(w.title)}</strong><br>"
            f'<span class="sub">{html.escape(w.teller)} · {html.escape(w.fragment_ellesmere)} / '
            f"{html.escape(w.group_skeat)}</span></td>"
            f"<td>{html.escape(w.form)} · {html.escape(w.verse_form)}<br>{ling}</td>"
            f"<td>{html.escape(w.genre)} · {html.escape(w.completion)}<br>{themes}</td>"
            f"<td>{stop}</td>" + "".join(rank_cells) + "</tr>"
        )

    pairwise_rows: list[str] = []
    for diff in comparison.pairwise_diffs:
        tau_str = f"{diff.kendall_tau:.4f}" if diff.kendall_tau is not None else "n/a"
        omissions = []
        if diff.only_in_first:
            omissions.append(f"only {diff.first_id}: {', '.join(diff.only_in_first)}")
        if diff.only_in_second:
            omissions.append(f"only {diff.second_id}: {', '.join(diff.only_in_second)}")
        omit_cell = html.escape("; ".join(omissions)) if omissions else "—"
        shift_cell = (
            f"{diff.max_rank_shift} ({html.escape(', '.join(diff.max_shift_works))})"
            if diff.max_rank_shift
            else "0"
        )
        pairwise_rows.append(
            f"<tr><td><code>{html.escape(diff.first_id)}</code> vs "
            f"<code>{html.escape(diff.second_id)}</code></td>"
            f'<td class="rank">{diff.shared_count}</td>'
            f'<td class="rank">{diff.inversions}</td>'
            f'<td class="rank">{tau_str}</td>'
            f"<td>{shift_cell}</td>"
            f"<td>{omit_cell}</td></tr>"
        )

    pilgrim_rows = [
        f"<tr><td>{p.gp_order}</td><td>{html.escape(p.pilgrim)}</td>"
        f"<td>{html.escape(p.note)}</td></tr>"
        for p in comparison.catalogue.unassigned_pilgrims
    ]

    source_items = [
        f"<li><code>{html.escape(sid)}</code>: "
        f"{html.escape(comparison.catalogue.sources[sid].citation)}</li>"
        for sid in cited_source_ids
    ]

    doc = [
        "<!doctype html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Canterbury Tales — Scholarly Tale Orders</title>",
        f"<style>{_CSS}</style>",
        "</head>",
        "<body><main>",
        "<h1>Canterbury Tales — Scholarly Tale Orders</h1>",
        f'<p class="meta">{html.escape(filter_note)}</p>',
        '<section><h2>Compared Witnesses and Editions</h2><div class="cards">',
        *order_cards,
        "</div></section>",
        '<section><h2>Kent Roadside Itinerary Check</h2><div class="table-wrap"><table>',
        "<thead><tr><th>Order</th><th>Progress</th><th>Observed Stops</th></tr></thead>",
        "<tbody>",
        *itinerary_rows,
        "</tbody></table></div></section>",
        "<section><h2>Parallel Order Matrix &amp; Filter-Sets</h2>",
        '<input class="filters-radio" type="radio" name="f" id="f-all" checked>',
        '<input class="filters-radio" type="radio" name="f" id="f-verse">',
        '<input class="filters-radio" type="radio" name="f" id="f-prose">',
        '<input class="filters-radio" type="radio" name="f" id="f-marriage">',
        '<input class="filters-radio" type="radio" name="f" id="f-roadside">',
        '<input class="filters-radio" type="radio" name="f" id="f-frag">',
        '<div class="filters">'
        '<label for="f-all">all</label>'
        '<label for="f-verse">linguistic: verse</label>'
        '<label for="f-prose">linguistic: prose</label>'
        '<label for="f-marriage">narrative: marriage group</label>'
        '<label for="f-roadside">narrative: roadside geography</label>'
        '<label for="f-frag">narrative: unfinished / interrupted</label>'
        "</div>",
        '<div class="table-wrap matrix"><table>',
        f"<thead><tr><th>Work &amp; Teller</th><th>Linguistic Filter-Set</th>"
        f"<th>Narrative Filter-Set</th><th>Roadside</th>{matrix_head}</tr></thead>",
        "<tbody>",
        *matrix_rows,
        "</tbody></table></div></section>",
        '<section><h2>Pairwise Rank Divergence</h2><div class="table-wrap"><table>',
        "<thead><tr><th>Pair</th><th>Shared</th><th>Inversions</th>"
        "<th>Kendall tau</th><th>Max Shift</th><th>Omissions</th></tr></thead>",
        "<tbody>",
        *pairwise_rows,
        "</tbody></table></div></section>",
        "<section><h2>General Prologue Pilgrims Without Surviving Tales</h2>"
        '<div class="table-wrap"><table>',
        "<thead><tr><th>GP #</th><th>Pilgrim</th><th>Status</th></tr></thead>",
        "<tbody>",
        *pilgrim_rows,
        "</tbody></table></div></section>",
        '<section><h2>Sources</h2><ul class="src-list">',
        *source_items,
        "</ul></section>",
        "</main></body>",
        "</html>",
        "",
    ]
    return "\n".join(doc)


# ---------------------------------------------------------------------------
# Single-order view and exact two-order diff
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OrderSegment:
    """A maximal run of consecutive works in one order sharing a fragment or group label."""

    label: str
    work_ids: tuple[str, ...]
    start_rank: int
    end_rank: int


@dataclass(frozen=True)
class AlignedBlock:
    """A run of works adjacent and in the same order in both compared sequences.

    Ranks are 1-based positions in each order's full sequence. ``first_after`` and
    ``second_after`` name the work immediately before the block in each order (``None``
    when the block opens the order). ``moved`` is True when the block is not part of the
    largest set of works the two orders keep in the same relative order.
    """

    work_ids: tuple[str, ...]
    labels: tuple[str, ...]
    first_start: int
    first_end: int
    second_start: int
    second_end: int
    first_after: str | None
    second_after: str | None
    moved: bool


@dataclass(frozen=True)
class OrderDiff:
    """Exact difference between two orders: works present in only one, and moved blocks."""

    first_id: str
    second_id: str
    grouping: str
    only_in_first: tuple[str, ...]
    only_in_second: tuple[str, ...]
    blocks: tuple[AlignedBlock, ...]

    @property
    def moved(self) -> tuple[AlignedBlock, ...]:
        """Blocks that change relative position between the two orders."""
        return tuple(block for block in self.blocks if block.moved)

    @property
    def identical(self) -> bool:
        """True when both orders contain the same works in the same sequence."""
        return not self.only_in_first and not self.only_in_second and not self.moved


def get_order(catalogue: TaleOrderCatalogue, order_id: str) -> TaleOrder:
    """Return the order ``order_id`` or raise :class:`OrderError` naming the known ids."""
    try:
        return catalogue.orders[order_id]
    except KeyError:
        raise OrderError(
            f"unknown order {order_id!r}; expected one of {sorted(catalogue.orders)}"
        ) from None


def order_citations(catalogue: TaleOrderCatalogue, order_id: str) -> tuple[SourceRef, ...]:
    """Return the cited sources for ``order_id`` in the order the catalogue lists them."""
    return tuple(catalogue.sources[sid] for sid in get_order(catalogue, order_id).source_ids)


def segment_label(work: Work, grouping: str = "fragment") -> str:
    """Return the Ellesmere fragment (``"VII"``) or Chaucer Society group (``"B2"``) of a work."""
    if grouping == "fragment":
        return work.fragment_ellesmere.split(".", 1)[0]
    if grouping == "group":
        return work.group_skeat.split(".", 1)[0]
    raise OrderError(f"unknown grouping {grouping!r}; expected one of {list(GROUPINGS)}")


def order_segments(
    catalogue: TaleOrderCatalogue, order_id: str, grouping: str = "fragment"
) -> tuple[OrderSegment, ...]:
    """Split an order into maximal consecutive runs of works sharing a fragment/group label.

    A fragment that an order splits (Hengwrt places Monk and Nun's Priest far from the
    rest of Fragment VII) appears as more than one segment, so the view shows the order
    as the witness or editor actually arranges it.
    """
    order = get_order(catalogue, order_id)
    segments: list[OrderSegment] = []
    run: list[str] = []
    run_label = ""
    run_start = 1
    for rank, wid in enumerate(order.sequence, start=1):
        label = segment_label(catalogue.works[wid], grouping)
        if run and label != run_label:
            segments.append(OrderSegment(run_label, tuple(run), run_start, rank - 1))
            run = []
        if not run:
            run_label = label
            run_start = rank
        run.append(wid)
    if run:
        segments.append(OrderSegment(run_label, tuple(run), run_start, len(order.sequence)))
    return tuple(segments)


def _unique_in_order(items: Sequence[str]) -> tuple[str, ...]:
    out: list[str] = []
    for item in items:
        if not out or out[-1] != item:
            out.append(item)
    return tuple(out)


def diff_orders(
    catalogue: TaleOrderCatalogue,
    first_id: str,
    second_id: str,
    grouping: str = "fragment",
) -> OrderDiff:
    """Show exactly where two orders differ.

    Works present in only one order are listed first. The shared works are then cut into
    blocks that are adjacent and in the same sequence in both orders. The largest total
    number of works whose blocks keep the same relative order stays fixed (a weighted
    longest common subsequence over blocks); every other block is reported as moved, with
    its position and its preceding work in each order. Ties prefer keeping blocks that
    come earlier in ``first_id``, so the result is deterministic.
    """
    first = get_order(catalogue, first_id)
    second = get_order(catalogue, second_id)
    return diff_sequences(catalogue, first_id, first.sequence, second_id, second.sequence, grouping)


def diff_sequences(
    catalogue: TaleOrderCatalogue,
    first_id: str,
    first_sequence: Sequence[str],
    second_id: str,
    second_sequence: Sequence[str],
    grouping: str = "fragment",
) -> OrderDiff:
    """Diff two sequences of catalogue works as :func:`diff_orders` diffs whole orders.

    Ranks in the result are 1-based positions in the given sequences, so a filtered view
    of an order can be compared with another filtered view.
    """
    if grouping not in GROUPINGS:
        raise OrderError(f"unknown grouping {grouping!r}; expected one of {list(GROUPINGS)}")
    first_seq = tuple(first_sequence)
    second_seq = tuple(second_sequence)
    for wid in (*first_seq, *second_seq):
        if wid not in catalogue.works:
            raise OrderError(f"unknown work {wid!r}")
    first_rank = {wid: rank for rank, wid in enumerate(first_seq, start=1)}
    second_rank = {wid: rank for rank, wid in enumerate(second_seq, start=1)}
    only_first = tuple(wid for wid in first_seq if wid not in second_rank)
    only_second = tuple(wid for wid in second_seq if wid not in first_rank)

    shared_first = [wid for wid in first_seq if wid in second_rank]
    shared_second = [wid for wid in second_seq if wid in first_rank]
    pos_second = {wid: idx for idx, wid in enumerate(shared_second)}

    tiles: list[list[str]] = []
    for wid in shared_first:
        if tiles and pos_second[wid] == pos_second[tiles[-1][-1]] + 1:
            tiles[-1].append(wid)
        else:
            tiles.append([wid])

    # Weighted longest increasing subsequence of tiles keyed by their position in second.
    keys = [pos_second[tile[0]] for tile in tiles]
    weights = [len(tile) for tile in tiles]
    best: list[int] = []
    prev: list[int | None] = []
    for i in range(len(tiles)):
        score = weights[i]
        link: int | None = None
        for j in range(i):
            if keys[j] < keys[i] and best[j] + weights[i] > score:
                score = best[j] + weights[i]
                link = j
        best.append(score)
        prev.append(link)
    kept: set[int] = set()
    if tiles:
        top = max(best)
        cursor: int | None = best.index(top)
        while cursor is not None:
            kept.add(cursor)
            cursor = prev[cursor]

    def _before(sequence: tuple[str, ...], rank: int) -> str | None:
        return sequence[rank - 2] if rank > 1 else None

    blocks: list[AlignedBlock] = []
    for idx, tile in enumerate(tiles):
        f_start, f_end = first_rank[tile[0]], first_rank[tile[-1]]
        s_start, s_end = second_rank[tile[0]], second_rank[tile[-1]]
        blocks.append(
            AlignedBlock(
                work_ids=tuple(tile),
                labels=_unique_in_order(
                    [segment_label(catalogue.works[wid], grouping) for wid in tile]
                ),
                first_start=f_start,
                first_end=f_end,
                second_start=s_start,
                second_end=s_end,
                first_after=_before(first_seq, f_start),
                second_after=_before(second_seq, s_start),
                moved=idx not in kept,
            )
        )
    return OrderDiff(
        first_id=first_id,
        second_id=second_id,
        grouping=grouping,
        only_in_first=only_first,
        only_in_second=only_second,
        blocks=tuple(blocks),
    )


def order_view_to_dict(
    catalogue: TaleOrderCatalogue, order_id: str, grouping: str = "fragment"
) -> dict[str, Any]:
    """Serialize one order, its citations, uncertainty notes and segments for JSON output."""
    order = get_order(catalogue, order_id)
    return {
        "schema": ORDER_VIEW_SCHEMA,
        "id": order.id,
        "name": order.name,
        "witness_or_editor": order.witness_or_editor,
        "date": order.date,
        "kind": order.kind,
        "rationale": order.rationale,
        "notes": order.notes,
        "uncertain": list(order.uncertain),
        "citations": [
            {"id": src.id, "citation": src.citation, "uncertain": list(src.uncertain)}
            for src in order_citations(catalogue, order_id)
        ],
        "grouping": grouping,
        "segments": [
            {
                "label": seg.label,
                "start_rank": seg.start_rank,
                "end_rank": seg.end_rank,
                "works": list(seg.work_ids),
            }
            for seg in order_segments(catalogue, order_id, grouping)
        ],
        "sequence": list(order.sequence),
        "additions": [
            {"after": add.after, "work": add.work, "status": add.status} for add in order.additions
        ],
    }


def order_diff_to_dict(diff: OrderDiff) -> dict[str, Any]:
    """Serialize an :class:`OrderDiff` to a deterministic JSON-ready mapping."""
    return {
        "schema": ORDER_DIFF_SCHEMA,
        "first": diff.first_id,
        "second": diff.second_id,
        "grouping": diff.grouping,
        "identical": diff.identical,
        "only_in_first": list(diff.only_in_first),
        "only_in_second": list(diff.only_in_second),
        "blocks": [
            {
                "works": list(block.work_ids),
                "labels": list(block.labels),
                "first_ranks": [block.first_start, block.first_end],
                "second_ranks": [block.second_start, block.second_end],
                "first_after": block.first_after,
                "second_after": block.second_after,
                "moved": block.moved,
            }
            for block in diff.blocks
        ],
    }


def _grouping_name(grouping: str) -> str:
    return "Ellesmere fragment" if grouping == "fragment" else "Chaucer Society group"


def _segment_heading(label: str, grouping: str) -> str:
    return f"Fragment {label}" if grouping == "fragment" else f"Group {label}"


def format_order_text(
    catalogue: TaleOrderCatalogue, order_id: str, grouping: str = "fragment"
) -> str:
    """Format one order with its citations, notes, uncertainty and fragment/group runs."""
    order = get_order(catalogue, order_id)
    lines = [f"{order.id}: {order.name}"]
    lines.append(f"Witness/editor: {order.witness_or_editor}")
    lines.append(f"Date: {order.date}   Kind: {order.kind}")
    lines.append("Citations:")
    for src in order_citations(catalogue, order_id):
        lines.append(f"  [{src.id}] {src.citation}")
        for note in src.uncertain:
            lines.append(f"    uncertain: {note}")
    lines.append(f"Distinguishing: {order.rationale}")
    lines.append(f"Note: {order.notes}")
    if order.uncertain:
        lines.append("Uncertain:")
        for note in order.uncertain:
            lines.append(f"  - {note}")
    lines.append("")
    lines.append(f"Sequence ({len(order.sequence)} works, by {_grouping_name(grouping)}):")
    width = max(len(wid) for wid in order.sequence)
    additions_after: dict[str, list[TaleAddition]] = {}
    for add in order.additions:
        additions_after.setdefault(add.after, []).append(add)
    rank = 0
    for seg in order_segments(catalogue, order_id, grouping):
        lines.append(f"  {_segment_heading(seg.label, grouping)}")
        for wid in seg.work_ids:
            rank += 1
            lines.append(f"    {rank:>2}. {wid:<{width}}  {catalogue.works[wid].title}")
            for add in additions_after.get(wid, []):
                lines.append(f"        + {add.work} ({add.status})")
    return "\n".join(lines) + "\n"


def _span(start: int, end: int) -> str:
    return f"#{start}" if start == end else f"#{start}-{end}"


def _block_name(block: AlignedBlock, grouping: str) -> str:
    works = (
        block.work_ids[0]
        if len(block.work_ids) == 1
        else (f"{block.work_ids[0]} .. {block.work_ids[-1]}")
    )
    prefix = "Fragment" if grouping == "fragment" else "Group"
    plural = "s" if len(block.labels) > 1 else ""
    count = len(block.work_ids)
    noun = "work" if count == 1 else "works"
    return f"{works} ({prefix}{plural} {', '.join(block.labels)}; {count} {noun})"


def format_diff_text(diff: OrderDiff) -> str:
    """Format an :class:`OrderDiff` as a plain-text report of exactly what differs."""
    lines = [f"{diff.first_id} vs {diff.second_id}"]
    if diff.identical:
        lines.append("The two orders are identical.")
        return "\n".join(lines) + "\n"
    shared = sum(len(block.work_ids) for block in diff.blocks)
    fixed = sum(len(block.work_ids) for block in diff.blocks if not block.moved)
    lines.append(f"Shared works: {shared}; kept in the same relative order: {fixed}")
    lines.append(f"Only in {diff.first_id}: {', '.join(diff.only_in_first) or 'none'}")
    lines.append(f"Only in {diff.second_id}: {', '.join(diff.only_in_second) or 'none'}")

    width = max(len(diff.first_id), len(diff.second_id))
    lines.append("")
    lines.append(f"Moved blocks ({len(diff.moved)}):")
    if not diff.moved:
        lines.append("  none")
    for block in diff.moved:
        lines.append(f"  {_block_name(block, diff.grouping)}")
        for oid, start, end, after in (
            (diff.first_id, block.first_start, block.first_end, block.first_after),
            (diff.second_id, block.second_start, block.second_end, block.second_after),
        ):
            where = f"after {after}" if after else "at the start"
            lines.append(f"    {oid:<{width}}  {_span(start, end):<7} {where}")

    lines.append("")
    lines.append("Alignment (shared works, in the order of the first):")
    for block in diff.blocks:
        mark = "moved" if block.moved else "kept "
        lines.append(
            f"  {mark}  {_span(block.first_start, block.first_end):<7} "
            f"{_span(block.second_start, block.second_end):<7} {_block_name(block, diff.grouping)}"
        )
    return "\n".join(lines) + "\n"
