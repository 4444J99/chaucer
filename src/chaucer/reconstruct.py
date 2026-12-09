"""Reconstruction pipeline, step 1: the missing-tale ledger, a daily brief, and a label check.

The Host's plan (GP.791-794) gives every pilgrim two tales on the way to Canterbury and two on
the way home; Chaucer wrote far fewer. This module works out which plan slots have no surviving
tale, from the tale-order catalogue (:mod:`chaucer.orders`) and the evidence lines in
``data/reconstruction.json``, under each plan and each way of counting the company. It does not
assert a single number: the total depends on the plan and the counting rule, and both are shown
with the lines that support them.

It then puts the missing slots on a fixed schedule, one per day, so a day maps to exactly one
slot, and writes a brief for that slot: the teller's General Prologue portrait quoted from the
corpus, the teller's surviving tales, and the header a reconstruction must carry.

No text is generated here (:mod:`chaucer.compose` is step 2). :func:`check_reconstruction` is the
gate every reconstruction passes: it
refuses a file unless it is labelled as machine reconstruction, names a missing slot, names its
generator, cites sources that resolve, and does not reuse a corpus line verbatim; then it runs
the scansion validator over the lines.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import re
from collections import Counter
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from . import stress as stress_mod
from .corpus import CorpusError, CorpusLine, parse_corpus
from .middle_english import Lexicon, scan_line, validate
from .orders import TaleOrderCatalogue, Work

SCHEMA = "chaucer.reconstruction/1"
LEDGER_SCHEMA = "chaucer.reconstruction-ledger/1"
BRIEF_SCHEMA = "chaucer.reconstruction-brief/1"
CHECK_SCHEMA = "chaucer.reconstruction-check/1"

LEGS = ("outbound", "homeward")
PENTAMETER_FORMS = frozenset({"heroic_couplet", "rhyme_royal", "monk_stanza"})
# Sir Thopas's stanza: aabccb with 4, 4, 3, 4, 4, 3 stresses; scanned line by line in that cycle.
TAIL_RHYME_FEET = (4, 4, 3, 4, 4, 3)
_PLACEHOLDERS = frozenset({"tbd", "todo", "unknown", "none", "n/a", "?", "-"})
_ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
HEADER_KEYS = frozenset({"label", "slot", "plan", "counting", "generator", "sources"})
REQUIRED_HEADER_KEYS = ("label", "slot", "plan", "counting", "generator", "sources")
FORBIDDEN_HEADER_KEYS = frozenset({"author", "by", "poet"})


class ReconstructionError(ValueError):
    """Raised for invalid reconstruction data, queries or reconstruction files."""


@dataclass(frozen=True)
class Evidence:
    """A quoted line or passage that supports a plan or a counting rule."""

    id: str
    refs: tuple[str, ...]
    text: tuple[str, ...]
    in_corpus: bool
    source_id: str
    locator: str
    note: str


@dataclass(frozen=True)
class Plan:
    """A storytelling plan: the slots each teller is owed."""

    id: str
    name: str
    slots: tuple[tuple[str, int], ...]
    evidence: tuple[str, ...]


@dataclass(frozen=True)
class CountingRule:
    """A way of counting the company of tellers."""

    id: str
    name: str
    exclude_gp_orders: frozenset[int]
    include_late_joiners: bool
    evidence: tuple[str, ...]


@dataclass(frozen=True)
class Portrait:
    """The General Prologue lines that introduce one pilgrim."""

    gp_order: int
    start: str
    end: str
    keyword: str


@dataclass(frozen=True)
class ReconstructionData:
    """Validated ``data/reconstruction.json``."""

    corpus_id: str
    start_date: dt.date
    default_order: str
    host_gp_order: int
    placement_rule: str
    label: str
    label_notice: str
    evidence: dict[str, Evidence]
    plans: dict[str, Plan]
    counting_rules: dict[str, CountingRule]
    portraits: dict[int, Portrait]


@dataclass(frozen=True)
class Teller:
    """A pilgrim who owes tales under the plan."""

    key: str
    name: str
    gp_order: int | None
    tales: tuple[Work, ...]


@dataclass(frozen=True)
class Slot:
    """One position in the plan for one teller; ``work`` is the surviving tale, if any."""

    id: str
    teller: Teller
    leg: str
    round: int
    work: Work | None


@dataclass(frozen=True)
class Ledger:
    """Every slot of one plan for one company, with the missing ones in schedule order."""

    plan: Plan
    rule: CountingRule
    order_id: str
    tellers: tuple[Teller, ...]
    slots: tuple[Slot, ...]
    missing: tuple[Slot, ...]
    unplaced: tuple[Work, ...]


# --------------------------------------------------------------------------- loading


def _str(obj: Any, key: str, where: str) -> str:
    value = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ReconstructionError(f"{where}.{key} must be a non-empty string")
    return value


def _list(obj: Any, key: str, where: str) -> list[Any]:
    value = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(value, list) or not value:
        raise ReconstructionError(f"{where}.{key} must be a non-empty array")
    return value


def _rows(obj: Any, key: str, where: str) -> list[dict[str, Any]]:
    rows = _list(obj, key, where)
    for n, row in enumerate(rows):
        if not isinstance(row, dict):
            raise ReconstructionError(f"{where}.{key}[{n}] must be an object")
    return rows


def _int(value: Any, where: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ReconstructionError(f"{where} must be an integer")
    return value


def validate_data(data: Any, catalogue: TaleOrderCatalogue) -> ReconstructionData:
    """Validate reconstruction data against itself and the tale-order catalogue."""
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ReconstructionError(f"schema must be {SCHEMA!r}")
    try:
        start = dt.date.fromisoformat(_str(data, "start_date", "data"))
    except ValueError as exc:
        raise ReconstructionError(f"data.start_date: {exc}") from exc
    default_order = _str(data, "default_order", "data")
    if default_order not in catalogue.orders:
        raise ReconstructionError(f"default_order {default_order!r} is not a catalogue order")

    evidence: dict[str, Evidence] = {}
    for n, raw in enumerate(_rows(data, "evidence", "data")):
        where = f"evidence[{n}]"
        eid = _str(raw, "id", where)
        refs = tuple(_list(raw, "refs", where))
        text = tuple(_list(raw, "text", where))
        if len(refs) != len(text) or not all(isinstance(x, str) for x in refs + text):
            raise ReconstructionError(f"{where}: refs and text must be equal-length string arrays")
        source_id = _str(raw, "source_id", where)
        if source_id not in catalogue.sources:
            raise ReconstructionError(f"{where}: unknown source_id {source_id!r}")
        if not isinstance(raw.get("in_corpus"), bool):
            raise ReconstructionError(f"{where}.in_corpus must be true or false")
        if eid in evidence:
            raise ReconstructionError(f"{where}: duplicate evidence id {eid!r}")
        evidence[eid] = Evidence(
            eid,
            refs,
            text,
            raw["in_corpus"],
            source_id,
            _str(raw, "locator", where),
            _str(raw, "note", where),
        )

    def _evidence_ids(raw: Any, where: str) -> tuple[str, ...]:
        ids = tuple(_list(raw, "evidence", where))
        for eid in ids:
            if not isinstance(eid, str) or eid not in evidence:
                raise ReconstructionError(f"{where}: unknown evidence id {eid!r}")
        return ids

    plans: dict[str, Plan] = {}
    for n, raw in enumerate(_rows(data, "plans", "data")):
        where = f"plans[{n}]"
        slots: list[tuple[str, int]] = []
        for k, s in enumerate(_rows(raw, "slots", where)):
            leg = _str(s, "leg", f"{where}.slots[{k}]")
            if leg not in LEGS:
                raise ReconstructionError(f"{where}.slots[{k}].leg must be one of {LEGS}")
            rnd = _int(s.get("round"), f"{where}.slots[{k}].round")
            if (leg, rnd) in slots or rnd < 1:
                raise ReconstructionError(f"{where}.slots[{k}]: duplicate or invalid slot")
            slots.append((leg, rnd))
        if slots != sorted(slots, key=lambda s: (LEGS.index(s[0]), s[1])):
            raise ReconstructionError(f"{where}.slots must run outbound before homeward")
        plan = Plan(
            _str(raw, "id", where),
            _str(raw, "name", where),
            tuple(slots),
            _evidence_ids(raw, where),
        )
        if plan.id in plans:
            raise ReconstructionError(f"{where}: duplicate plan id {plan.id!r}")
        plans[plan.id] = plan

    known_orders = {p.gp_order for p in catalogue.unassigned_pilgrims} | {
        w.gp_order for w in catalogue.works.values() if w.gp_order is not None
    }
    rules: dict[str, CountingRule] = {}
    for n, raw in enumerate(_rows(data, "counting_rules", "data")):
        where = f"counting_rules[{n}]"
        excluded = raw.get("exclude_gp_orders")
        if not isinstance(excluded, list) or not all(
            isinstance(x, int) and not isinstance(x, bool) and x in known_orders for x in excluded
        ):
            raise ReconstructionError(f"{where}.exclude_gp_orders must list catalogue gp_orders")
        if not isinstance(raw.get("include_late_joiners"), bool):
            raise ReconstructionError(f"{where}.include_late_joiners must be true or false")
        rule = CountingRule(
            _str(raw, "id", where),
            _str(raw, "name", where),
            frozenset(excluded),
            raw["include_late_joiners"],
            _evidence_ids(raw, where),
        )
        if rule.id in rules:
            raise ReconstructionError(f"{where}: duplicate counting rule id {rule.id!r}")
        rules[rule.id] = rule

    portraits: dict[int, Portrait] = {}
    for n, raw in enumerate(_rows(data, "portraits", "data")):
        where = f"portraits[{n}]"
        order = _int(raw.get("gp_order"), f"{where}.gp_order")
        if order in portraits:
            raise ReconstructionError(f"{where}: duplicate gp_order {order}")
        portraits[order] = Portrait(
            order, _str(raw, "start", where), _str(raw, "end", where), _str(raw, "keyword", where)
        )

    host = _int(data.get("host_gp_order"), "data.host_gp_order")
    missing_portraits = sorted(known_orders - set(portraits) - {host})
    if missing_portraits:
        raise ReconstructionError(f"no portrait for gp_order {missing_portraits}")
    return ReconstructionData(
        corpus_id=_str(data, "corpus_id", "data"),
        start_date=start,
        default_order=default_order,
        host_gp_order=host,
        placement_rule=_str(data, "placement_rule", "data"),
        label=_str(data, "label", "data"),
        label_notice=_str(data, "label_notice", "data"),
        evidence=evidence,
        plans=plans,
        counting_rules=rules,
        portraits=portraits,
    )


def load_data(catalogue: TaleOrderCatalogue, path: Path | None = None) -> ReconstructionData:
    """Load and validate the reconstruction data (packaged by default)."""
    if path is None:
        text = resources.files("chaucer").joinpath("data/reconstruction.json").read_text("utf-8")
    else:
        text = Path(path).read_text("utf-8")
    return validate_data(json.loads(text), catalogue)


def verify_against_corpus(data: ReconstructionData, lines: list[CorpusLine]) -> None:
    """Raise unless every in-corpus evidence line and every portrait matches ``lines``."""
    by_ref = {line.ref: line.text for line in lines}
    for ev in data.evidence.values():
        if not ev.in_corpus:
            continue
        for ref, text in zip(ev.refs, ev.text, strict=True):
            if by_ref.get(ref) != text:
                found = by_ref.get(ref)
                raise ReconstructionError(
                    f"evidence {ev.id}: {ref} reads {found!r} in the corpus, not {text!r}"
                )
    for portrait in data.portraits.values():
        quoted = portrait_lines(portrait, lines)
        if not any(portrait.keyword in line.text for line in quoted):
            raise ReconstructionError(
                f"portrait {portrait.gp_order} ({portrait.start}-{portrait.end}) "
                f"does not contain {portrait.keyword!r}"
            )


def portrait_lines(portrait: Portrait, lines: list[CorpusLine]) -> list[CorpusLine]:
    """The corpus lines from ``portrait.start`` to ``portrait.end`` inclusive, in file order."""
    refs = [line.ref for line in lines]
    try:
        first, last = refs.index(portrait.start), refs.index(portrait.end)
    except ValueError as exc:
        raise ReconstructionError(f"portrait {portrait.gp_order}: {exc}") from exc
    if last < first:
        raise ReconstructionError(f"portrait {portrait.gp_order}: end precedes start")
    return lines[first : last + 1]


# --------------------------------------------------------------------------- ledger


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower().replace("'", "")).strip("-")


def tellers(
    catalogue: TaleOrderCatalogue, data: ReconstructionData, rule: CountingRule
) -> list[Teller]:
    """The company under ``rule``, in General Prologue order, late joiners last."""
    tales: dict[int | None, list[Work]] = {}
    names: dict[int, str] = {}
    late: dict[str, list[Work]] = {}
    for work in catalogue.works.values():
        if work.kind != "tale":
            continue
        if work.gp_order is None:
            late.setdefault(work.teller, []).append(work)
        else:
            tales.setdefault(work.gp_order, []).append(work)
            names.setdefault(work.gp_order, work.teller)
    for pilgrim in catalogue.unassigned_pilgrims:
        names.setdefault(pilgrim.gp_order, pilgrim.pilgrim)
    company: list[Teller] = []
    for order in sorted(names):
        if order == data.host_gp_order or order in rule.exclude_gp_orders:
            continue
        company.append(
            Teller(_slug(names[order]), names[order], order, tuple(tales.get(order, [])))
        )
    if rule.include_late_joiners:
        for name in sorted(late):
            company.append(Teller(_slug(name), name, None, tuple(late[name])))
    keys = Counter(t.key for t in company)
    if clashes := sorted(k for k, n in keys.items() if n > 1):
        raise ReconstructionError(f"teller names give the same slot key: {clashes}")
    return company


def build_ledger(
    catalogue: TaleOrderCatalogue,
    data: ReconstructionData,
    plan_id: str = "four-tales",
    rule_id: str = "portraits",
    order_id: str | None = None,
) -> Ledger:
    """Assign surviving tales to plan slots and list the missing slots in schedule order."""
    if plan_id not in data.plans:
        raise ReconstructionError(f"unknown plan {plan_id!r}; expected one of {sorted(data.plans)}")
    if rule_id not in data.counting_rules:
        raise ReconstructionError(
            f"unknown counting rule {rule_id!r}; expected one of {sorted(data.counting_rules)}"
        )
    order_id = order_id or data.default_order
    if order_id not in catalogue.orders:
        raise ReconstructionError(
            f"unknown order {order_id!r}; expected one of {sorted(catalogue.orders)}"
        )
    plan, rule = data.plans[plan_id], data.counting_rules[rule_id]
    sequence = catalogue.orders[order_id].sequence
    position = {work_id: n for n, work_id in enumerate(sequence)}

    company = tellers(catalogue, data, rule)
    # Every surviving tale is told on the way out (the homeward journey is never begun), so a
    # teller's tales fill their outbound slots in the order the chosen witness places them.
    slots: list[Slot] = []
    unplaced: list[Work] = []
    for teller in company:
        told = sorted(teller.tales, key=lambda w: position.get(w.id, len(sequence)))
        outbound = [s for s in plan.slots if s[0] == "outbound"]
        for (leg, rnd), work in zip(outbound, told, strict=False):
            slots.append(Slot(f"{teller.key}.{leg}-{rnd}", teller, leg, rnd, work))
        unplaced.extend(told[len(outbound) :])
        for leg, rnd in plan.slots[min(len(told), len(outbound)) :]:
            slots.append(Slot(f"{teller.key}.{leg}-{rnd}", teller, leg, rnd, None))

    def teller_rank(teller: Teller) -> tuple[int, int]:
        placed = [position[w.id] for w in teller.tales if w.id in position]
        if placed:
            return (0, min(placed))
        gp = teller.gp_order if teller.gp_order is not None else len(company) + 100
        return (1 if teller.tales else 2, gp)

    rank = {t.key: teller_rank(t) for t in company}
    missing = sorted(
        (s for s in slots if s.work is None),
        key=lambda s: (LEGS.index(s.leg), s.round, rank[s.teller.key]),
    )
    return Ledger(
        plan, rule, order_id, tuple(company), tuple(slots), tuple(missing), tuple(unplaced)
    )


def count_matrix(catalogue: TaleOrderCatalogue, data: ReconstructionData) -> list[dict[str, Any]]:
    """Missing-slot totals for every plan under every counting rule."""
    rows = []
    for plan_id in data.plans:
        for rule_id in data.counting_rules:
            ledger = build_ledger(catalogue, data, plan_id, rule_id)
            rows.append(
                {
                    "plan": plan_id,
                    "counting": rule_id,
                    "tellers": len(ledger.tellers),
                    "slots": len(ledger.slots),
                    "filled": len(ledger.slots) - len(ledger.missing),
                    "missing": len(ledger.missing),
                    "surviving_tales_outside_plan": [w.id for w in ledger.unplaced],
                }
            )
    return rows


# --------------------------------------------------------------------------- schedule and brief


def day_index(data: ReconstructionData, ledger: Ledger, date: dt.date) -> tuple[int, int, int]:
    """Return ``(day, cycle, slot_number)`` for ``date``, all 1-based."""
    offset = (date - data.start_date).days
    if offset < 0:
        raise ReconstructionError(f"{date} is before the schedule starts on {data.start_date}")
    if not ledger.missing:
        raise ReconstructionError("this plan and counting rule leave no missing slots")
    cycle, slot = divmod(offset, len(ledger.missing))
    return offset + 1, cycle + 1, slot + 1


def _common_verse_form(catalogue: TaleOrderCatalogue) -> str:
    counts = Counter(w.verse_form for w in catalogue.works.values() if w.kind == "tale")
    if not counts:
        raise ReconstructionError("the catalogue has no surviving tales to take a verse form from")
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


def slot_form(catalogue: TaleOrderCatalogue, teller: Teller) -> tuple[str, str]:
    """The verse form a reconstruction for ``teller`` should follow, and why."""
    if teller.tales:
        model = teller.tales[0]
        return model.verse_form, f"the verse form of {model.title}"
    return (
        _common_verse_form(catalogue),
        "the most common verse form among the surviving tales",
    )


def _work_dict(work: Work) -> dict[str, Any]:
    return {
        "id": work.id,
        "title": work.title,
        "form": work.form,
        "verse_form": work.verse_form,
        "genre": work.genre,
        "completion": work.completion,
    }


def _evidence_dict(ev: Evidence, sources: dict[str, str]) -> dict[str, Any]:
    return {
        "id": ev.id,
        "lines": [{"ref": r, "text": t} for r, t in zip(ev.refs, ev.text, strict=True)],
        "source": sources[ev.source_id],
        "locator": ev.locator,
        "note": ev.note,
    }


def header_for(data: ReconstructionData, ledger: Ledger, slot: Slot, sources: list[str]) -> str:
    """The header block a reconstruction file for ``slot`` must begin with."""
    return "\n".join(
        [
            f"# label: {data.label}",
            f"# slot: {slot.id}",
            f"# plan: {ledger.plan.id}",
            f"# counting: {ledger.rule.id}",
            "# generator: <name the model or person and the date it was made>",
            f"# sources: {', '.join(sources)}",
        ]
    )


def brief(
    catalogue: TaleOrderCatalogue,
    data: ReconstructionData,
    ledger: Ledger,
    lines: list[CorpusLine],
    date: dt.date,
) -> dict[str, Any]:
    """Everything needed to reconstruct the slot scheduled for ``date``; no text is generated."""
    day, cycle, number = day_index(data, ledger, date)
    slot = ledger.missing[number - 1]
    teller = slot.teller
    sources = {sid: s.citation for sid, s in catalogue.sources.items()}
    if teller.gp_order is not None:
        portrait = data.portraits[teller.gp_order]
        quoted = portrait_lines(portrait, lines)
        portrait_ref = f"{data.corpus_id}:{portrait.start}-{portrait.end}"
        portrait_dict: dict[str, Any] = {
            "refs": f"{portrait.start}-{portrait.end}",
            "lines": [{"ref": line.ref, "text": line.text} for line in quoted],
        }
        cite = [portrait_ref, data.evidence[ledger.plan.evidence[0]].source_id]
    else:
        portrait_dict = {"refs": None, "lines": []}
        cite = [data.evidence[ledger.plan.evidence[0]].source_id]
    plan_evidence = list(dict.fromkeys(ledger.plan.evidence + ledger.rule.evidence))
    if teller.gp_order is None:
        plan_evidence.extend(e for e in ("canons-yeoman-joins",) if e not in plan_evidence)
    form, form_reason = slot_form(catalogue, teller)
    return {
        "schema": BRIEF_SCHEMA,
        "date": date.isoformat(),
        "day": day,
        "cycle": cycle,
        "slot_number": number,
        "slots_in_cycle": len(ledger.missing),
        "plan": ledger.plan.id,
        "counting": ledger.rule.id,
        "order": ledger.order_id,
        "slot": {"id": slot.id, "leg": slot.leg, "round": slot.round},
        "teller": {"key": teller.key, "name": teller.name, "gp_order": teller.gp_order},
        "portrait": portrait_dict,
        "surviving_tales": [_work_dict(w) for w in teller.tales],
        "constraints": {
            "verse_form": form,
            "verse_form_reason": form_reason,
            "meter_gate": (
                "chaucer check-reconstruction runs the final -e scansion validator"
                if form in PENTAMETER_FORMS
                else (
                    "chaucer check-reconstruction scans the 4-4-3-4-4-3 stanza lines"
                    if form == "tail_rhyme"
                    else f"none: the validator scans pentameter and {form} is not"
                )
            ),
            "no_verbatim_corpus_lines": True,
        },
        "evidence": [_evidence_dict(data.evidence[e], sources) for e in plan_evidence],
        "label_notice": data.label_notice,
        "required_header": header_for(data, ledger, slot, cite),
    }


# --------------------------------------------------------------------------- checker


def _parse_header(text: str) -> tuple[dict[str, str], str]:
    header: dict[str, str] = {}
    body: list[str] = []
    in_header = True
    for number, row in enumerate(text.splitlines(), start=1):
        stripped = row.strip()
        if stripped.startswith("#"):
            key, sep, value = stripped.lstrip("#").partition(":")
            key = key.strip().lower()
            if sep and key in FORBIDDEN_HEADER_KEYS:
                raise ReconstructionError(
                    f"row {number}: a reconstruction names no author; use 'generator'"
                )
            if in_header and sep and key in HEADER_KEYS:
                if key in header:
                    raise ReconstructionError(f"row {number}: header key {key!r} given twice")
                header[key] = value.strip()
                body.append("")  # keep file row numbers for unreferenced lines
                continue
        elif stripped:
            in_header = False
        body.append(row)
    return header, "\n".join(body)


def check_reconstruction(
    text: str,
    catalogue: TaleOrderCatalogue,
    data: ReconstructionData,
    corpus_lines: list[CorpusLine],
    lexicon: Lexicon | None = None,
    extra_sources: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Check a reconstruction's label and provenance, then scan its lines.

    ``extra_sources`` maps further resolvable source ids (such as the composer's
    ``analogue:<id>`` editions) to their citations. Raises :class:`ReconstructionError` when
    the file must not be accepted at all.
    """
    header, body = _parse_header(text)
    for key in REQUIRED_HEADER_KEYS:
        if not header.get(key):
            raise ReconstructionError(f"header is missing '# {key}: ...'")
    if header["label"].lower() != data.label:
        raise ReconstructionError(f"label must be {data.label!r}, not {header['label']!r}")
    generator = header["generator"]
    # Judge the name with its date taken out, so "TBD, 2026-11-30" is still a placeholder.
    bare = _ISO_DATE.sub(" ", generator).strip(" \t,;:-")
    named = _normalise(bare)
    if (
        not named
        or generator.startswith("<")
        or named in _PLACEHOLDERS
        or bare.lower() in _PLACEHOLDERS
        or named.startswith(("chaucer", "geoffrey chaucer"))
    ):
        raise ReconstructionError("generator must name what made the text and when, not Chaucer")
    if not _ISO_DATE.search(generator):
        raise ReconstructionError("generator must include the date the text was made (YYYY-MM-DD)")
    verify_against_corpus(data, corpus_lines)  # the corpus must be the one the data quotes
    ledger = build_ledger(catalogue, data, header["plan"], header["counting"])
    by_id = {s.id: s for s in ledger.slots}
    slot = by_id.get(header["slot"])
    if slot is None:
        raise ReconstructionError(f"slot {header['slot']!r} is not in plan {ledger.plan.id}")
    if slot.work is not None:
        raise ReconstructionError(f"slot {slot.id} is filled by {slot.work.title}")

    refs = [line.ref for line in corpus_lines]
    resolved: list[str] = []
    for source in (s.strip() for s in header["sources"].split(",")):
        if source in catalogue.sources or source in (extra_sources or {}):
            resolved.append(source)
            continue
        corpus_id, sep, span = source.partition(":")
        if not sep or corpus_id != data.corpus_id:
            raise ReconstructionError(f"source {source!r} is neither a source id nor a corpus ref")
        ends = span.split("-")
        if len(ends) > 2:
            raise ReconstructionError(f"source {source!r}: a range has one start and one end")
        for ref in ends:
            if ref not in refs:
                raise ReconstructionError(f"source {source!r}: {ref} is not in the corpus")
        if len(ends) == 2 and refs.index(ends[1]) < refs.index(ends[0]):
            raise ReconstructionError(f"source {source!r}: the range ends before it starts")
        resolved.append(source)

    known = {_normalise(line.text): line.ref for line in corpus_lines}
    try:
        verse = parse_corpus(body.encode("utf-8"), "reconstruction")
    except CorpusError as exc:
        raise ReconstructionError(str(exc)) from exc
    if not verse:
        raise ReconstructionError("no verse lines after the header")
    form, _ = slot_form(catalogue, slot.teller)
    tail = form == "tail_rhyme"
    scanned = form in PENTAMETER_FORMS or tail
    results = []
    stress_checks: list[stress_mod.StressCheck] = []
    for index, line in enumerate(verse):
        if (ref := known.get(_normalise(line.text))) is not None:
            raise ReconstructionError(f"{line.ref} copies {ref} verbatim")
        if not scanned:
            continue
        scan = scan_line(line.text, lexicon)
        if tail:  # the stanza's own line length; the stress check below is pentameter-only
            result = validate(scan, TAIL_RHYME_FEET[index % len(TAIL_RHYME_FEET)])
            results.append(
                {
                    "ref": line.ref,
                    "text": line.text,
                    "syllables": scan.syllables,
                    "ok": result.ok,
                    "kind": result.kind,
                    "reasons": list(result.reasons),
                    "stress": {
                        "ok": True,
                        "aligned": False,
                        "pattern": "",
                        "detail": "not checked for tail-rhyme lines",
                    },
                }
            )
            continue
        result = validate(scan)
        check = stress_mod.check_scan(scan)
        stress_checks.append(check)
        results.append(
            {
                "ref": line.ref,
                "text": line.text,
                "syllables": scan.syllables,
                "ok": result.ok,
                "kind": result.kind,
                "reasons": list(result.reasons),
                "stress": {**check.to_dict(), "detail": stress_mod.describe(check)},
            }
        )
    passed = sum(1 for r in results if r["ok"])
    meter = (
        {
            "total": len(results),
            "passed": passed,
            "failed": len(results) - passed,
            "pass_rate": round(passed / len(results), 4),
        }
        if scanned
        else None
    )
    return {
        "schema": CHECK_SCHEMA,
        "label": data.label,
        "slot": slot.id,
        "teller": slot.teller.name,
        "plan": ledger.plan.id,
        "counting": ledger.rule.id,
        "generator": header["generator"],
        "sources": resolved,
        "form": form,
        "lines_checked": len(verse),
        "summary": meter,
        "stress": stress_mod.tally(stress_checks) if stress_checks else None,
        "lines": results,
    }


def _normalise(text: str) -> str:
    return re.sub(r"[^\w]+", " ", text.lower()).strip()


# --------------------------------------------------------------------------- output


def ledger_to_dict(
    catalogue: TaleOrderCatalogue, data: ReconstructionData, ledger: Ledger
) -> dict[str, Any]:
    """JSON-ready ledger, with the count matrix and the evidence it rests on."""
    sources = {sid: s.citation for sid, s in catalogue.sources.items()}
    return {
        "schema": LEDGER_SCHEMA,
        "plan": {"id": ledger.plan.id, "name": ledger.plan.name},
        "counting": {"id": ledger.rule.id, "name": ledger.rule.name},
        "order": ledger.order_id,
        "start_date": data.start_date.isoformat(),
        "placement_rule": data.placement_rule,
        "label_notice": data.label_notice,
        "totals": {
            "tellers": len(ledger.tellers),
            "slots": len(ledger.slots),
            "filled": len(ledger.slots) - len(ledger.missing),
            "missing": len(ledger.missing),
        },
        "surviving_tales_outside_plan": [w.id for w in ledger.unplaced],
        "matrix": count_matrix(catalogue, data),
        "schedule": [
            {
                "slot_number": n,
                "date_in_first_cycle": (data.start_date + dt.timedelta(days=n - 1)).isoformat(),
                "slot": s.id,
                "teller": s.teller.name,
                "leg": s.leg,
                "round": s.round,
            }
            for n, s in enumerate(ledger.missing, start=1)
        ],
        "filled": [
            {"slot": s.id, "teller": s.teller.name, "work": s.work.id}
            for s in ledger.slots
            if s.work is not None
        ],
        "evidence": [_evidence_dict(ev, sources) for ev in data.evidence.values()],
    }


def dumps(obj: dict[str, Any]) -> str:
    """Deterministic JSON text."""
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def format_ledger_text(ledger_dict: dict[str, Any]) -> str:
    """Plain-text ledger summary and schedule."""
    t = ledger_dict["totals"]
    out = [
        f"Plan: {ledger_dict['plan']['name']} ({ledger_dict['plan']['id']})",
        f"Counting: {ledger_dict['counting']['name']} ({ledger_dict['counting']['id']})",
        f"Order: {ledger_dict['order']}",
        f"{t['tellers']} tellers, {t['slots']} slots, {t['filled']} filled, {t['missing']} missing",
        "",
        "Missing slots under every plan and counting rule:",
    ]
    for row in ledger_dict["matrix"]:
        out.append(f"  {row['plan']:<10} {row['counting']:<28} {row['missing']:>4} missing")
    out += ["", f"Schedule (one slot a day from {ledger_dict['start_date']}):"]
    for row in ledger_dict["schedule"]:
        out.append(
            f"  {row['slot_number']:>4}  {row['date_in_first_cycle']}  {row['slot']:<36} "
            f"{row['teller']}"
        )
    out += ["", ledger_dict["label_notice"], ""]
    return "\n".join(out)


def format_brief_text(b: dict[str, Any]) -> str:
    """Plain-text daily brief."""
    out = [
        f"Day {b['day']} ({b['date']}), cycle {b['cycle']}, slot {b['slot_number']} "
        f"of {b['slots_in_cycle']}",
        f"Slot: {b['slot']['id']} ({b['teller']['name']}, {b['slot']['leg']} tale "
        f"{b['slot']['round']})",
        f"Plan {b['plan']}, counting {b['counting']}, order {b['order']}",
        "",
        f"Portrait ({b['portrait']['refs'] or 'none in the General Prologue'}):",
    ]
    out += [f"  {line['ref']:<8} {line['text']}" for line in b["portrait"]["lines"]]
    out.append("")
    out.append("Surviving tales by this teller:")
    if b["surviving_tales"]:
        out += [
            f"  {w['title']} ({w['genre']}, {w['verse_form']}, {w['completion']})"
            for w in b["surviving_tales"]
        ]
    else:
        out.append("  none")
    c = b["constraints"]
    out += ["", f"Verse form: {c['verse_form']} ({c['verse_form_reason']})", "", "Evidence:"]
    for ev in b["evidence"]:
        for line in ev["lines"]:
            out.append(f"  {line['ref']:<8} {line['text']}")
        out.append(f"           {ev['note']} [{ev['locator']}]")
    out += ["", b["label_notice"], "", "Begin the reconstruction file with:", b["required_header"]]
    return "\n".join(out) + "\n"


def render_ledger_html(ledger_dict: dict[str, Any]) -> str:
    """Self-contained HTML page for a ledger."""
    esc = html.escape
    t = ledger_dict["totals"]
    parts = [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Missing tales ledger</title>",
        "<style>",
        ":root{color-scheme:light dark;--bg:#faf7f0;--fg:#2a2520;--muted:#6f665b;"
        "--rule:#ddd5c6;--accent:#7a4a1e}",
        "@media (prefers-color-scheme:dark){:root{--bg:#1c1a17;--fg:#ebe4d6;"
        "--muted:#a39a8b;--rule:#3b362e;--accent:#d9a872}}",
        "body{margin:0;padding:24px 16px 64px;background:var(--bg);color:var(--fg);"
        'font:15px/1.5 Georgia,"Iowan Old Style",serif}',
        "main{max-width:900px;margin:0 auto}h1,h2{color:var(--accent)}",
        ".muted{color:var(--muted);font-size:.9rem}",
        ".notice{padding:8px 14px;border-left:3px solid var(--accent)}",
        "table{width:100%;border-collapse:collapse;font-size:.9rem}",
        "th,td{padding:5px 8px;border-top:1px solid var(--rule);text-align:left;"
        "vertical-align:top}",
        ".scroll{overflow-x:auto}",
        "</style></head><body><main>",
        "<h1>The missing Canterbury tales</h1>",
        f'<p class="notice">{esc(ledger_dict["label_notice"])}</p>',
        f"<p>Plan: <b>{esc(ledger_dict['plan']['name'])}</b>. Counting: "
        f"<b>{esc(ledger_dict['counting']['name'])}</b>. Order: "
        f"<b>{esc(ledger_dict['order'])}</b>.</p>",
        f"<p>{t['tellers']} tellers, {t['slots']} slots, {t['filled']} filled by a surviving "
        f"tale, <b>{t['missing']} missing</b>.</p>",
        "<h2>How the total depends on the reading</h2>",
        '<div class="scroll"><table><thead><tr><th>Plan</th><th>Counting</th><th>Tellers</th>'
        "<th>Slots</th><th>Filled</th><th>Missing</th></tr></thead><tbody>",
    ]
    for row in ledger_dict["matrix"]:
        parts.append(
            f"<tr><td>{esc(row['plan'])}</td><td>{esc(row['counting'])}</td>"
            f"<td>{row['tellers']}</td><td>{row['slots']}</td><td>{row['filled']}</td>"
            f"<td>{row['missing']}</td></tr>"
        )
    parts.append("</tbody></table></div><h2>Evidence</h2>")
    for ev in ledger_dict["evidence"]:
        lines = "<br>".join(f"<b>{esc(x['ref'])}</b> {esc(x['text'])}" for x in ev["lines"])
        parts.append(
            f'<p>{lines}<br><span class="muted">{esc(ev["note"])} {esc(ev["locator"])}.</span></p>'
        )
    parts += [
        "<h2>Schedule</h2>",
        f'<p class="muted">{esc(ledger_dict["placement_rule"])}</p>',
        '<div class="scroll"><table><thead><tr><th>#</th><th>First date</th><th>Slot</th>'
        "<th>Teller</th></tr></thead><tbody>",
    ]
    for row in ledger_dict["schedule"]:
        parts.append(
            f"<tr><td>{row['slot_number']}</td><td>{esc(row['date_in_first_cycle'])}</td>"
            f"<td>{esc(row['slot'])}</td><td>{esc(row['teller'])}</td></tr>"
        )
    parts.append(
        "</tbody></table></div><h2>Slots filled by surviving tales</h2>"
        '<div class="scroll"><table><thead><tr><th>Slot</th><th>Teller</th><th>Work</th>'
        "</tr></thead><tbody>"
    )
    for row in ledger_dict["filled"]:
        parts.append(
            f"<tr><td>{esc(row['slot'])}</td><td>{esc(row['teller'])}</td>"
            f"<td>{esc(row['work'])}</td></tr>"
        )
    parts.append('</tbody></table></div><h2>Sources</h2><ul class="muted">')
    for source in sorted({ev["source"] for ev in ledger_dict["evidence"]}):
        parts.append(f"<li>{esc(source)}</li>")
    parts.append("</ul></main></body></html>\n")
    return "\n".join(parts)
