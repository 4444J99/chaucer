"""Reconstruction pipeline, step 2: compose a labelled draft for a pilgrim who has no tale.

For one missing slot of a pilgrim with no surviving tale, :func:`reconstruct_tale`

1. assembles the evidence (:func:`dossier`): the pilgrim's General Prologue portrait quoted from
   the corpus, the portrait lines the draft draws on, every other corpus line that names the
   pilgrim, what the data records about links between tales, and the public-domain analogues
   chosen for the pilgrim, each with its edition and what was not checked;
2. plans a tale (:func:`plan_tale`): the analogue for this slot gives the beats, framed by a
   prologue drawn from the portrait and a closing couplet;
3. composes a draft (:func:`compose`): each beat is one couplet, filled from templates in
   ``data/composition.json`` and chosen, deterministically, as the first combination whose two
   lines both pass the final -e scansion validator;
4. writes the draft as a reconstruction file and scores it with
   :func:`chaucer.reconstruct.check_reconstruction`, the same gate any reconstruction must pass,
   and with :func:`chaucer.validation.validate_passage` (metre, final -e, rhyme, vocabulary,
   line length and stress against the corpus, each reported on its own).

Nothing is random: the same slot, data and corpus give the same draft byte for byte. Every line
carries the label ``machine reconstruction`` and the sources of its beat. The composer is a
template engine, not a model of Chaucer's style; the verse it makes is formulaic, the validator
checks syllable count and final -e, the stress check uses the transcriber's heuristic word stress,
and the analogue summaries are paraphrase.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import itertools
import json
import re
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from . import validation
from .corpus import CorpusLine
from .middle_english import Lexicon, scan_line, validate
from .orders import TaleOrderCatalogue
from .reconstruct import (
    Ledger,
    ReconstructionData,
    ReconstructionError,
    Slot,
    check_reconstruction,
    portrait_lines,
    slot_form,
    verify_against_corpus,
)

SCHEMA = "chaucer.composition/1"
DRAFT_SCHEMA = "chaucer.reconstruction-draft/1"
ANALOGUE_PREFIX = "analogue:"
FUNCTIONS = (
    "prologue",
    "opening",
    "hero",
    "trouble",
    "foe",
    "helper",
    "speech",
    "test",
    "turn",
    "reward",
    "moral",
    "close",
)
FILLER_SLOTS = ("hero", "place", "trouble", "foe", "helper", "deed", "reward", "virtue")
_FIELD = re.compile(r"\{(\w+)\}")
_CHOICE = re.compile(r"\[([^\[\]]*)\]")
MAX_COMBINATIONS = 20000


class CompositionError(ReconstructionError):
    """Raised for invalid composition data or a slot the composer cannot serve."""


@dataclass(frozen=True)
class Analogue:
    """A public-domain work used as a model for a reconstructed tale."""

    id: str
    title: str
    author: str
    date: str
    edition: str
    public_domain: str
    summary: str
    locator: str
    uncertain: tuple[str, ...]


@dataclass(frozen=True)
class Trait:
    """A portrait line the prologue may draw on, and the phrases that render it."""

    ref: str
    quote: str
    fill: tuple[str, ...]


@dataclass(frozen=True)
class PilgrimProfile:
    """Evidence and composition settings for one pilgrim with no surviving tale."""

    gp_order: int
    teller: str
    mention: str
    traits: tuple[Trait, ...]
    analogues: tuple[str, ...]
    links: str


@dataclass(frozen=True)
class Beat:
    """One step of an analogue's plot, rendered as one couplet."""

    function: str
    gloss: str


@dataclass(frozen=True)
class Adaptation:
    """How one analogue is turned into beats and filler phrases."""

    analogue: str
    genre: str
    fillers: dict[str, tuple[str, ...]]
    beats: tuple[Beat, ...]


@dataclass(frozen=True)
class Template:
    """A couplet with ``{field}`` slots and ``[a|b]`` choices; the rhyme words are fixed."""

    id: str
    function: str
    lines: tuple[str, str]


@dataclass(frozen=True)
class CompositionData:
    """Validated ``data/composition.json``."""

    generator_name: str
    analogues: dict[str, Analogue]
    pilgrims: dict[int, PilgrimProfile]
    adaptations: dict[str, Adaptation]
    templates: tuple[Template, ...]
    sha256: str


# --------------------------------------------------------------------------- loading


def _s(obj: Any, key: str, where: str) -> str:
    value = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise CompositionError(f"{where}.{key} must be a non-empty string")
    return value


def _strings(obj: Any, key: str, where: str, *, empty: bool = False) -> tuple[str, ...]:
    value = obj.get(key) if isinstance(obj, dict) else None
    if (
        not isinstance(value, list)
        or (not value and not empty)
        or not all(isinstance(x, str) and x.strip() for x in value)
    ):
        raise CompositionError(f"{where}.{key} must be an array of non-empty strings")
    return tuple(value)


def _objects(obj: Any, key: str, where: str) -> list[dict[str, Any]]:
    value = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(value, list) or not value or not all(isinstance(x, dict) for x in value):
        raise CompositionError(f"{where}.{key} must be a non-empty array of objects")
    return value


def template_fields(template: Template) -> set[str]:
    """The ``{field}`` names a template uses."""
    return {f for line in template.lines for f in _FIELD.findall(line)}


def validate_composition(
    raw: Any, catalogue: TaleOrderCatalogue, data: ReconstructionData, text: str = ""
) -> CompositionData:
    """Validate composition data against itself, the catalogue and the reconstruction data."""
    if not isinstance(raw, dict) or raw.get("schema") != SCHEMA:
        raise CompositionError(f"schema must be {SCHEMA!r}")
    analogues: dict[str, Analogue] = {}
    for n, a in enumerate(_objects(raw, "analogues", "data")):
        where = f"analogues[{n}]"
        analogue = Analogue(
            _s(a, "id", where),
            _s(a, "title", where),
            _s(a, "author", where),
            _s(a, "date", where),
            _s(a, "edition", where),
            _s(a, "public_domain", where),
            _s(a, "summary", where),
            _s(a, "locator", where),
            _strings(a, "uncertain", where, empty=True),
        )
        if analogue.id in analogues or analogue.id in catalogue.sources:
            raise CompositionError(f"{where}: duplicate source id {analogue.id!r}")
        analogues[analogue.id] = analogue

    # Pilgrims the composer may serve: in the catalogue with no surviving tale, not the Host.
    taleless = {p.gp_order: p.pilgrim for p in catalogue.unassigned_pilgrims}
    taleless.pop(data.host_gp_order, None)
    pilgrims: dict[int, PilgrimProfile] = {}
    for n, p in enumerate(_objects(raw, "pilgrims", "data")):
        where = f"pilgrims[{n}]"
        order = p.get("gp_order")
        if not isinstance(order, int) or isinstance(order, bool) or order not in taleless:
            raise CompositionError(f"{where}.gp_order must be a pilgrim with no surviving tale")
        if order in pilgrims:
            raise CompositionError(f"{where}: duplicate gp_order {order}")
        traits = []
        for k, t in enumerate(_objects(p, "traits", where)):
            tw = f"{where}.traits[{k}]"
            traits.append(Trait(_s(t, "ref", tw), _s(t, "quote", tw), _strings(t, "fill", tw)))
        ids = _strings(p, "analogues", where)
        for aid in ids:
            if aid not in analogues:
                raise CompositionError(f"{where}: unknown analogue {aid!r}")
        pilgrims[order] = PilgrimProfile(
            order, _s(p, "teller", where), _s(p, "mention", where), tuple(traits), ids,
            _s(p, "links", where),
        )  # fmt: skip
    if missing := sorted(set(taleless) - set(pilgrims)):
        raise CompositionError(f"no pilgrim profile for gp_order {missing}")

    templates: list[Template] = []
    for n, t in enumerate(_objects(raw, "templates", "data")):
        where = f"templates[{n}]"
        lines = _strings(t, "lines", where)
        function = _s(t, "function", where)
        if len(lines) != 2:
            raise CompositionError(f"{where}: a template is one couplet (two lines)")
        if function not in FUNCTIONS:
            raise CompositionError(f"{where}.function must be one of {FUNCTIONS}")
        template = Template(_s(t, "id", where), function, (lines[0], lines[1]))
        allowed = {"teller", "trait"} if function == "prologue" else set(FILLER_SLOTS)
        if unknown := sorted(template_fields(template) - allowed):
            raise CompositionError(f"{where}: unknown fields {unknown}")
        for line in lines:
            if _CHOICE.sub("", line).count("[") or _CHOICE.sub("", line).count("]"):
                raise CompositionError(f"{where}: unbalanced or nested [choice]")
        if any(x.id == template.id for x in templates):
            raise CompositionError(f"{where}: duplicate template id {template.id!r}")
        templates.append(template)
    have = {t.function for t in templates}
    if missing_fn := [f for f in ("prologue", "close") if f not in have]:
        raise CompositionError(f"no template for {missing_fn}")

    adaptations: dict[str, Adaptation] = {}
    for n, a in enumerate(_objects(raw, "adaptations", "data")):
        where = f"adaptations[{n}]"
        aid = _s(a, "analogue", where)
        if aid not in analogues or aid in adaptations:
            raise CompositionError(f"{where}: unknown or repeated analogue {aid!r}")
        fillers_raw = a.get("fillers")
        if not isinstance(fillers_raw, dict) or set(fillers_raw) != set(FILLER_SLOTS):
            raise CompositionError(f"{where}.fillers must give exactly {list(FILLER_SLOTS)}")
        fillers = {k: _strings(fillers_raw, k, f"{where}.fillers") for k in FILLER_SLOTS}
        beats = []
        for k, b in enumerate(_objects(a, "beats", where)):
            bw = f"{where}.beats[{k}]"
            function = _s(b, "function", bw)
            if function in ("prologue", "close") or function not in have:
                raise CompositionError(f"{bw}.function {function!r} has no template")
            beats.append(Beat(function, _s(b, "gloss", bw)))
        adaptations[aid] = Adaptation(aid, _s(a, "genre", where), fillers, tuple(beats))
    for profile in pilgrims.values():
        for aid in profile.analogues:
            if aid not in adaptations:
                raise CompositionError(f"analogue {aid!r} has no adaptation")
    return CompositionData(
        _s(raw, "generator_name", "data"),
        analogues,
        pilgrims,
        adaptations,
        tuple(templates),
        hashlib.sha256(text.encode("utf-8")).hexdigest(),
    )


def load_composition(
    catalogue: TaleOrderCatalogue, data: ReconstructionData, path: Path | None = None
) -> CompositionData:
    """Load and validate the composition data (packaged by default)."""
    if path is None:
        text = resources.files("chaucer").joinpath("data/composition.json").read_text("utf-8")
    else:
        text = Path(path).read_text("utf-8")
    return validate_composition(json.loads(text), catalogue, data, text)


def analogue_sources(comp: CompositionData) -> dict[str, str]:
    """``analogue:<id>`` source ids and their edition citations, for the checker."""
    return {ANALOGUE_PREFIX + a.id: a.edition for a in comp.analogues.values()}


def verify_traits(comp: CompositionData, lines: list[CorpusLine]) -> None:
    """Raise unless every trait line exists in the corpus and contains its quoted word."""
    by_ref = {line.ref: line.text for line in lines}
    for profile in comp.pilgrims.values():
        for trait in profile.traits:
            text = by_ref.get(trait.ref)
            if text is None or trait.quote not in text:
                raise CompositionError(
                    f"gp_order {profile.gp_order}: {trait.ref} does not contain {trait.quote!r}"
                )


# --------------------------------------------------------------------------- evidence and plan


def _seed(text: str) -> int:
    return int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:12], 16)


def _rotate(items: tuple[Any, ...] | list[Any], by: int) -> list[Any]:
    items = list(items)
    if not items:
        return items
    k = by % len(items)
    return items[k:] + items[:k]


def _span(data: ReconstructionData, start: str, end: str) -> str:
    return f"{data.corpus_id}:{start}" if start == end else f"{data.corpus_id}:{start}-{end}"


def dossier(
    catalogue: TaleOrderCatalogue,
    data: ReconstructionData,
    comp: CompositionData,
    ledger: Ledger,
    slot: Slot,
    lines: list[CorpusLine],
) -> dict[str, Any]:
    """The source evidence for ``slot``: portrait, traits, mentions, links and analogues."""
    teller = slot.teller
    if teller.gp_order is None or teller.gp_order not in comp.pilgrims:
        raise CompositionError(
            f"{teller.name} has a surviving tale or no profile; the composer serves "
            f"pilgrims with no tale: {sorted(_taleless_keys(ledger, comp))}"
        )
    profile = comp.pilgrims[teller.gp_order]
    portrait = data.portraits[teller.gp_order]
    quoted = portrait_lines(portrait, lines)
    inside = {line.ref for line in quoted}
    word = re.compile(rf"\b{re.escape(profile.mention)}\b", re.IGNORECASE)
    mentions = [
        {"ref": line.ref, "text": line.text}
        for line in lines
        if line.ref not in inside and word.search(line.text)
    ]
    by_ref = {line.ref: line.text for line in lines}
    rnd = ledger.plan.slots.index((slot.leg, slot.round))
    analogue_id = profile.analogues[rnd % len(profile.analogues)]
    form, form_reason = slot_form(catalogue, teller)
    return {
        "teller": {"key": teller.key, "name": teller.name, "gp_order": teller.gp_order},
        "portrait": {
            "source": _span(data, portrait.start, portrait.end),
            "lines": [{"ref": line.ref, "text": line.text} for line in quoted],
        },
        "traits": [
            {"ref": t.ref, "quote": t.quote, "line": by_ref[t.ref], "renderings": list(t.fill)}
            for t in profile.traits
        ],
        "mentions_outside_portrait": mentions,
        "links": profile.links,
        "links_scope": (
            "Only the General Prologue is in the local corpus; the statement about links is "
            "recorded in the data, not computed from the text of the links."
        ),
        "verse_form": form,
        "verse_form_reason": form_reason,
        "analogues": [_analogue_dict(comp.analogues[a]) for a in profile.analogues],
        "analogue_for_slot": analogue_id,
    }


def _taleless_keys(ledger: Ledger, comp: CompositionData) -> set[str]:
    return {t.key for t in ledger.tellers if t.gp_order in comp.pilgrims}


def _analogue_dict(a: Analogue) -> dict[str, Any]:
    return {
        "id": a.id,
        "source_id": ANALOGUE_PREFIX + a.id,
        "title": a.title,
        "author": a.author,
        "date": a.date,
        "edition": a.edition,
        "public_domain": a.public_domain,
        "locator": a.locator,
        "summary": a.summary,
        "uncertain": list(a.uncertain),
    }


def plan_tale(
    data: ReconstructionData, comp: CompositionData, slot: Slot, evidence: dict[str, Any]
) -> dict[str, Any]:
    """Beats for the tale: a portrait prologue, the analogue's beats, and a closing couplet."""
    profile = comp.pilgrims[slot.teller.gp_order]  # type: ignore[index]
    adaptation = comp.adaptations[evidence["analogue_for_slot"]]
    analogue_src = ANALOGUE_PREFIX + adaptation.analogue
    seed = _seed(slot.id)
    trait = _rotate(profile.traits, seed)[0]
    beats = [
        {
            "function": "prologue",
            "gloss": f"The {profile.teller} is introduced from the portrait ({trait.ref}).",
            "sources": [_span(data, trait.ref, trait.ref)],
            "trait": trait.ref,
        }
    ]
    beats += [
        {"function": b.function, "gloss": b.gloss, "sources": [analogue_src]}
        for b in adaptation.beats
    ]
    beats.append(
        {
            "function": "close",
            "gloss": "The teller ends and hands on to the next tale.",
            "sources": [evidence["portrait"]["source"]],
        }
    )
    for n, beat in enumerate(beats, start=1):
        beat["n"] = n
    return {
        "analogue": adaptation.analogue,
        "genre": adaptation.genre,
        "verse_form": evidence["verse_form"],
        "beats": beats,
    }


# --------------------------------------------------------------------------- composition


def _choices(line: str) -> list[str]:
    """Every way of resolving the ``[a|b]`` choices in ``line``, first options first."""
    parts = _CHOICE.split(line)
    options = [[p] if i % 2 == 0 else p.split("|") for i, p in enumerate(parts)]
    return ["".join(combo) for combo in itertools.product(*options)]


def _tidy(line: str) -> str:
    line = re.sub(r"\s+", " ", line).strip()
    line = re.sub(r"\s+([,;:.!?])", r"\1", line)
    for n, ch in enumerate(line):  # capitalise the first letter, after any opening quote
        if ch.isalpha():
            return line[:n] + ch.upper() + line[n + 1 :]
    return line


def _fill(line: str, values: dict[str, str]) -> str:
    return _FIELD.sub(lambda m: values[m.group(1)], line)


def _scan(line: str, lexicon: Lexicon | None) -> dict[str, Any]:
    scan = scan_line(line, lexicon)
    verdict = validate(scan)
    return {
        "syllables": scan.syllables,
        "ok": verdict.ok,
        "kind": verdict.kind,
        "reasons": list(verdict.reasons),
        "final_e": [{"word": w, "status": s} for w, s in scan.final_e_report()],
    }


def _first_scanning(line: str, lexicon: Lexicon | None, known: set[str]) -> str | None:
    for candidate in _choices(line):
        text = _tidy(candidate)
        if _normalise(text) not in known and validate(scan_line(text, lexicon)).ok:
            return text
    return None


def _normalise(text: str) -> str:
    return re.sub(r"[^\w]+", " ", text.lower()).strip()


def _couplet(
    template: Template,
    fields: dict[str, tuple[str, ...]],
    seed: int,
    lexicon: Lexicon | None,
    known: set[str],
) -> tuple[tuple[str, str], dict[str, str]] | None:
    """The first filling of ``template`` whose two lines both scan, or ``None``."""
    names = sorted(template_fields(template))
    pools = [_rotate(fields[name], seed + i) for i, name in enumerate(names)]
    for count, combo in enumerate(itertools.product(*pools)):
        if count >= MAX_COMBINATIONS:
            break
        values = dict(zip(names, combo, strict=True))
        first = _first_scanning(_fill(template.lines[0], values), lexicon, known)
        if first is None:
            continue
        second = _first_scanning(_fill(template.lines[1], values), lexicon, known)
        if second is not None:
            return (first, second), values
    return None


def compose(
    comp: CompositionData,
    slot: Slot,
    plan: dict[str, Any],
    corpus_lines: list[CorpusLine],
    lexicon: Lexicon | None = None,
) -> list[dict[str, Any]]:
    """One couplet per beat, every line scanned; deterministic for a given slot and data."""
    profile = comp.pilgrims[slot.teller.gp_order]  # type: ignore[index]
    adaptation = comp.adaptations[plan["analogue"]]
    known = {_normalise(line.text) for line in corpus_lines}
    seed = _seed(slot.id)
    used: set[str] = set()
    out: list[dict[str, Any]] = []
    for beat in plan["beats"]:
        fields: dict[str, tuple[str, ...]] = dict(adaptation.fillers)
        if beat["function"] == "prologue":
            trait = next(t for t in profile.traits if t.ref == beat["trait"])
            fields = {"teller": (profile.teller,), "trait": trait.fill}
        candidates = [t for t in comp.templates if t.function == beat["function"]]
        fresh = [t for t in candidates if t.id not in used] or candidates
        chosen = None
        for template in _rotate(fresh, seed + beat["n"]):
            found = _couplet(template, fields, seed + beat["n"], lexicon, known)
            if found is not None:
                chosen = (template, *found)
                break
        if chosen is None:
            raise CompositionError(
                f"no template for beat {beat['n']} ({beat['function']}) gives a couplet that "
                f"scans with the {adaptation.analogue} fillers"
            )
        template, couplet, values = chosen
        used.add(template.id)
        for text in couplet:
            out.append(
                {
                    "ref": f"MR.{len(out) + 1}",
                    "text": text,
                    "label": "machine reconstruction",
                    "beat": beat["n"],
                    "function": beat["function"],
                    "template": template.id,
                    "fillers": values,
                    "sources": list(beat["sources"]),
                    "scansion": _scan(text, lexicon),
                }
            )
    return out


# --------------------------------------------------------------------------- the pipeline


def choose_slot(ledger: Ledger, comp: CompositionData, pilgrim: str, slot_id: str | None) -> Slot:
    """The slot to reconstruct: ``slot_id``, or the pilgrim's first missing slot."""
    serviceable = sorted(_taleless_keys(ledger, comp))
    if pilgrim not in serviceable:
        raise CompositionError(
            f"pilgrim {pilgrim!r} is not a teller without a tale under this counting rule; "
            f"expected one of {serviceable}"
        )
    own = [s for s in ledger.missing if s.teller.key == pilgrim]
    if slot_id is None:
        return min(own, key=lambda s: ledger.plan.slots.index((s.leg, s.round)))
    for s in own:
        if s.id == slot_id:
            return s
    raise CompositionError(f"slot {slot_id!r} is not a missing slot of {pilgrim}")


def schedule_date(data: ReconstructionData, ledger: Ledger, slot: Slot) -> dt.date:
    """The slot's date in the first cycle of the one-a-day schedule."""
    return data.start_date + dt.timedelta(days=ledger.missing.index(slot))


def render_file(
    data: ReconstructionData,
    comp: CompositionData,
    ledger: Ledger,
    slot: Slot,
    plan: dict[str, Any],
    lines: list[dict[str, Any]],
    made_on: dt.date,
) -> str:
    """The reconstruction file: the required header, then each beat's couplet with its sources."""
    sources = list(
        dict.fromkeys(src for beat in plan["beats"] for src in beat["sources"])
        | dict.fromkeys(data.evidence[e].source_id for e in ledger.plan.evidence[:1])
    )
    out = [
        f"# label: {data.label}",
        f"# slot: {slot.id}",
        f"# plan: {ledger.plan.id}",
        f"# counting: {ledger.rule.id}",
        f"# generator: {comp.generator_name} (composition data sha256 {comp.sha256[:12]}), "
        f"{made_on.isoformat()}",
        f"# sources: {', '.join(sources)}",
        f"# notice: {data.label_notice}",
        f"# model: {plan['analogue']} ({plan['genre']}); verse form {plan['verse_form']}",
    ]
    for beat in plan["beats"]:
        out.append("")
        out.append(
            f"# beat {beat['n']} {beat['function']} [machine reconstruction] "
            f"after {', '.join(beat['sources'])} = {beat['gloss']}"
        )
        out += [f"{x['ref']}\t{x['text']}" for x in lines if x["beat"] == beat["n"]]
    return "\n".join(out) + "\n"


def reconstruct_tale(
    catalogue: TaleOrderCatalogue,
    data: ReconstructionData,
    comp: CompositionData,
    ledger: Ledger,
    corpus_lines: list[CorpusLine],
    pilgrim: str,
    slot_id: str | None = None,
    made_on: dt.date | None = None,
    lexicon: Lexicon | None = None,
) -> dict[str, Any]:
    """Evidence, plan, draft and score for one missing slot of a pilgrim with no tale."""
    verify_against_corpus(data, corpus_lines)
    verify_traits(comp, corpus_lines)
    slot = choose_slot(ledger, comp, pilgrim, slot_id)
    made_on = made_on or schedule_date(data, ledger, slot)
    evidence = dossier(catalogue, data, comp, ledger, slot, corpus_lines)
    plan = plan_tale(data, comp, slot, evidence)
    lines = compose(comp, slot, plan, corpus_lines, lexicon)
    text = render_file(data, comp, ledger, slot, plan, lines, made_on)
    check = check_reconstruction(
        text, catalogue, data, corpus_lines, lexicon, extra_sources=analogue_sources(comp)
    )
    passage = validation.validate_passage(
        [CorpusLine(x["ref"], x["text"]) for x in lines],
        validation.profile_corpus(corpus_lines, lexicon),
        lexicon,
        data.corpus_id,
    )
    return {
        "schema": DRAFT_SCHEMA,
        "label": data.label,
        "notice": data.label_notice,
        "slot": {"id": slot.id, "leg": slot.leg, "round": slot.round},
        "plan_id": ledger.plan.id,
        "counting": ledger.rule.id,
        "order": ledger.order_id,
        "made_on": made_on.isoformat(),
        "generator": comp.generator_name,
        "composition_sha256": comp.sha256,
        "evidence": evidence,
        "tale_plan": plan,
        "lines": lines,
        "score": {
            "check": "chaucer check-reconstruction",
            "accepted": True,
            "sources_resolved": check["sources"],
            "meter": check["summary"],
            "passage_validation": passage,
            "limits": (
                "The validator checks syllable count and final -e; the stress criterion checks "
                "word stress by the transcriber's heuristic, with monosyllables free. A line "
                "that passes is metrically countable, not good verse."
            ),
        },
        "file": text,
    }


def format_draft_text(result: dict[str, Any]) -> str:
    """Human-readable summary: evidence, plan, and each line with its label, sources, verdict."""
    ev = result["evidence"]
    out = [
        f"{result['label']}: {result['slot']['id']} ({ev['teller']['name']})",
        result["notice"],
        "",
        f"Portrait {ev['portrait']['source']}:",
    ]
    out += [f"  {x['ref']:<8} {x['text']}" for x in ev["portrait"]["lines"]]
    out.append("Mentions outside the portrait:")
    out += [f"  {x['ref']:<8} {x['text']}" for x in ev["mentions_outside_portrait"]] or ["  none"]
    out += ["Links:", f"  {ev['links']}", f"  ({ev['links_scope']})", "Analogues:"]
    for a in ev["analogues"]:
        mark = "*" if a["id"] == ev["analogue_for_slot"] else " "
        out.append(f" {mark}{a['source_id']}: {a['title']} ({a['date']}); {a['edition']}")
    plan = result["tale_plan"]
    out += ["", f"Plan after {plan['analogue']} ({plan['genre']}), {plan['verse_form']}:"]
    out += [f"  {b['n']:>2}. {b['function']:<9} {b['gloss']}" for b in plan["beats"]]
    out += ["", "Draft (every line machine reconstruction):"]
    for x in result["lines"]:
        s = x["scansion"]
        verdict = f"ok {s['kind']}" if s["ok"] else "FAIL"
        out.append(f"  {x['ref']:<6} {s['syllables']:>2} {verdict:<13} {x['text']}")
        out.append(f"  {'':<6}    [machine reconstruction; {', '.join(x['sources'])}]")
    meter = result["score"]["meter"]
    out += [
        "",
        f"Score: accepted by check-reconstruction; {meter['passed']}/{meter['total']} lines "
        f"scan ({meter['pass_rate']:.2%}).",
        result["score"]["limits"],
        "Passage validation against the corpus (separate criteria, no combined score):",
    ]
    for c in result["score"]["passage_validation"]["criteria"]:
        score = "n/a" if c["score"] is None else f"{c['score']:.2%}"
        out.append(f"  {c['id']:<12} {score}")
    return "\n".join(out) + "\n"
