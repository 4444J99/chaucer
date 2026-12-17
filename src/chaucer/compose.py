"""Reconstruction pipeline, step 2: compose a labelled draft for any missing slot.

For one missing slot of the Host's plan, :func:`reconstruct_tale`

1. assembles the evidence (:func:`dossier`): the teller's General Prologue portrait quoted from
   the corpus, the portrait lines the draft draws on, every other corpus line that names the
   teller, what is known about links between tales, and the public-domain analogues chosen for
   the teller, each with its edition and what was not checked. For a teller with a surviving tale
   it also cites that tale by its range in the committed corpus text, the other parts of that
   text (the prologues and links, by range), and the tale's entries in
   ``data/sources_analogues.json``;
2. plans a tale (:func:`plan_tale`): the analogue for this slot gives the beats, framed by a
   prologue drawn from the portrait and a close. The verse form follows the teller's surviving
   tale where the composer writes that form (heroic couplet, rhyme royal or the Monk's eight-line
   stanza); otherwise the
   ``forms`` table of the composition data names the form used instead and why, and the plan
   records both;
3. composes a draft (:func:`compose`): each beat is one couplet or one stanza (rhyme royal, or the
   Monk's stanza, whose templates cite each rhyme pair from the committed rhyme index), filled
   from templates in ``data/composition.json`` and chosen, deterministically, as the first
   combination whose lines all pass the final -e scansion validator;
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
from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any

from . import fidelity, validation
from .corpus import SCHEMES, CorpusLine, parse_corpus, part_of, runs
from .corpus import _parse as _parse_rows
from .middle_english import Lexicon, scan_line, validate
from .orders import TaleOrderCatalogue
from .reconstruct import (
    Ledger,
    ReconstructionData,
    ReconstructionError,
    Slot,
    Teller,
    check_reconstruction,
    portrait_lines,
    slot_form,
    verify_against_corpus,
)
from .sources import SourcesData, load_sources_data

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
COUPLET_FORM = "heroic_couplet"
# The verse forms the composer writes, and the lines in one template (a couplet or a stanza).
COMPOSED_FORMS = {COUPLET_FORM: 2, "rhyme_royal": 7, "monk_stanza": 8, "tail_rhyme": 6}
# Forms whose templates must cite, for each rhyme pair of the scheme, a pair of the committed
# rhyme index (``corpus/rhyme/rhyme_index.json``) with the same two rhyme words.
CITED_RHYME_FORMS = frozenset({"monk_stanza", "tail_rhyme"})
# Who a template serves: every teller, or only tellers who have already told a tale (a
# ``told`` prologue says so). A teller with a surviving tale opens with a ``told`` prologue.
SCOPES = ("any", "told")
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
class TaleRange:
    """A surviving tale's lines in one committed corpus text (``corpus/<text>.txt``)."""

    work: str
    text: str
    start: str
    end: str

    @property
    def source_id(self) -> str:
        """The source id a reconstruction cites it by: ``<text>:<start>-<end>``."""
        return f"{self.text}:{self.start}-{self.end}"


@dataclass(frozen=True)
class TellerProfile(PilgrimProfile):
    """Evidence and composition settings for a teller who has a surviving tale."""

    tales: tuple[TaleRange, ...]
    choice: str


@dataclass(frozen=True)
class FormChoice:
    """The form the composer writes for a teller whose surviving tale is in ``recorded``."""

    recorded: str
    composed: str
    reason: str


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
class RhymeCitation:
    """A rhyme pair of a template (lines ``a`` and ``b``, 1-based, with their rhyme words) and
    the attested pair of the rhyme index it is drawn from (the two corpus line references)."""

    a: int
    b: int
    words: tuple[str, str]
    refs: tuple[str, str]


@dataclass(frozen=True)
class Template:
    """A couplet or stanza with ``{field}`` slots and ``[a|b]`` choices; rhyme words are fixed."""

    id: str
    function: str
    lines: tuple[str, ...]
    form: str = COUPLET_FORM
    scope: str = "any"
    rhymes: tuple[RhymeCitation, ...] = ()
    analogue: str | None = None  # a fixed passage written for one analogue only
    teller: str | None = None  # a fixed passage written for one teller only
    source: str | None = None  # literary model for a sourced stanza template


@dataclass(frozen=True)
class CompositionData:
    """Validated ``data/composition.json``."""

    generator_name: str
    analogues: dict[str, Analogue]
    pilgrims: dict[int, PilgrimProfile]
    adaptations: dict[str, Adaptation]
    templates: tuple[Template, ...]
    sha256: str
    tellers: dict[int, TellerProfile] = field(default_factory=dict)
    forms: dict[str, FormChoice] = field(default_factory=dict)

    def profile(self, gp_order: int | None) -> PilgrimProfile | None:
        """The profile of the teller at ``gp_order``, with a surviving tale or not."""
        if gp_order is None:
            return None
        return self.pilgrims.get(gp_order) or self.tellers.get(gp_order)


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


def rhyme_word(line: str) -> str | None:
    """The fixed rhyme word ending a template line, lower-cased, or ``None`` when the line ends
    in a ``{field}`` or a ``[choice]`` (so its rhyme word is not fixed)."""
    tail = line.rstrip(" .,;:!?\"'")
    if tail.endswith(("}", "]")):
        return None
    found = re.findall(r"[^\W\d_]+", tail)
    return found[-1].lower() if found else None


def scheme_pairs(form: str) -> list[tuple[int, int]]:
    """The rhyme pairs of one unit of ``form`` (1-based line numbers), each line paired with the
    next line on the same rhyme, as :func:`chaucer.corpus.rhyme_pairs` pairs corpus lines."""
    last: dict[str, int] = {}
    out = []
    scheme = "aabccb" if form == "tail_rhyme" else SCHEMES[form]
    for n, letter in enumerate(scheme, start=1):
        if letter in last:
            out.append((last[letter], n))
        last[letter] = n
    return out


def _rhyme_citations(t: dict[str, Any], lines: tuple[str, ...], form: str, where: str):
    raw = t.get("rhymes")
    if form not in CITED_RHYME_FORMS:
        if raw is not None:
            raise CompositionError(f"{where}.rhymes is given only for {sorted(CITED_RHYME_FORMS)}")
        return ()
    if not isinstance(raw, list) or not all(isinstance(x, dict) for x in raw):
        raise CompositionError(f"{where}.rhymes must cite every rhyme pair of the {form} scheme")
    expected = scheme_pairs(form)
    if len(raw) != len(expected):
        raise CompositionError(f"{where}.rhymes must cite the {len(expected)} pairs {expected}")
    cites = []
    for k, (r, (a, b)) in enumerate(zip(raw, expected, strict=True)):
        rw = f"{where}.rhymes[{k}]"
        if r.get("lines") != [a, b]:
            raise CompositionError(f"{rw}.lines must be [{a}, {b}]")
        words = _strings(r, "words", rw)
        refs = _strings(r, "refs", rw)
        if len(words) != 2 or len(refs) != 2:
            raise CompositionError(f"{rw}: words and refs must each be a pair")
        fixed = (rhyme_word(lines[a - 1]), rhyme_word(lines[b - 1]))
        if None in fixed:
            raise CompositionError(f"{rw}: lines {a} and {b} must end in a fixed rhyme word")
        if tuple(words) != fixed:
            raise CompositionError(f"{rw}.words {list(words)} are not the rhyme words {fixed}")
        if fixed[0] == fixed[1]:
            raise CompositionError(f"{rw}: a word does not rhyme with itself")
        cites.append(RhymeCitation(a, b, (words[0], words[1]), (refs[0], refs[1])))
    return tuple(cites)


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

    def profile_fields(p: dict[str, Any], where: str) -> tuple[Any, ...]:
        traits = []
        for k, t in enumerate(_objects(p, "traits", where)):
            tw = f"{where}.traits[{k}]"
            traits.append(Trait(_s(t, "ref", tw), _s(t, "quote", tw), _strings(t, "fill", tw)))
        ids = _strings(p, "analogues", where)
        for aid in ids:
            if aid not in analogues:
                raise CompositionError(f"{where}: unknown analogue {aid!r}")
        return _s(p, "teller", where), _s(p, "mention", where), tuple(traits), ids

    pilgrims: dict[int, PilgrimProfile] = {}
    for n, p in enumerate(_objects(raw, "pilgrims", "data")):
        where = f"pilgrims[{n}]"
        order = p.get("gp_order")
        if not isinstance(order, int) or isinstance(order, bool) or order not in taleless:
            raise CompositionError(f"{where}.gp_order must be a pilgrim with no surviving tale")
        if order in pilgrims:
            raise CompositionError(f"{where}: duplicate gp_order {order}")
        pilgrims[order] = PilgrimProfile(order, *profile_fields(p, where), _s(p, "links", where))
    if missing := sorted(set(taleless) - set(pilgrims)):
        raise CompositionError(f"no pilgrim profile for gp_order {missing}")

    # Tellers with a surviving tale (General Prologue pilgrims only; not the Host).
    told: dict[int, set[str]] = {}
    for work in catalogue.works.values():
        if work.kind == "tale" and work.gp_order is not None:
            told.setdefault(work.gp_order, set()).add(work.id)
    told.pop(data.host_gp_order, None)
    tellers: dict[int, TellerProfile] = {}
    for n, p in enumerate(_objects(raw, "tellers", "data")):
        where = f"tellers[{n}]"
        order = p.get("gp_order")
        if not isinstance(order, int) or isinstance(order, bool) or order not in told:
            raise CompositionError(f"{where}.gp_order must be a pilgrim with a surviving tale")
        if order in tellers:
            raise CompositionError(f"{where}: duplicate gp_order {order}")
        if order not in data.portraits:
            raise CompositionError(f"{where}: gp_order {order} has no portrait in the data")
        ranges = []
        for k, t in enumerate(_objects(p, "tales", where)):
            tw = f"{where}.tales[{k}]"
            ranges.append(
                TaleRange(
                    _s(t, "work", tw), _s(t, "text", tw), _s(t, "start", tw), _s(t, "end", tw)
                )
            )
        if sorted(r.work for r in ranges) != sorted(told[order]):
            raise CompositionError(
                f"{where}.tales must cite exactly the surviving tales {sorted(told[order])}"
            )
        links = (
            "The links are read from the committed corpus: every part of the text(s) holding "
            + ", ".join(r.work for r in ranges)
            + " other than the tale itself, each cited by its range."
        )
        tellers[order] = TellerProfile(
            order, *profile_fields(p, where), links, tuple(ranges), _s(p, "choice", where)
        )
    if missing := sorted(set(told) - set(tellers)):
        raise CompositionError(f"no teller profile for gp_order {missing}")

    templates: list[Template] = []
    for n, t in enumerate(_objects(raw, "templates", "data")):
        where = f"templates[{n}]"
        lines = _strings(t, "lines", where)
        function = _s(t, "function", where)
        form = t.get("form", COUPLET_FORM)
        if form not in COMPOSED_FORMS:
            raise CompositionError(f"{where}.form must be one of {sorted(COMPOSED_FORMS)}")
        if len(lines) != COMPOSED_FORMS[form]:
            raise CompositionError(
                f"{where}: a {form} template is one couplet (two lines)"
                if form == COUPLET_FORM
                else f"{where}: a {form} template is one stanza ({COMPOSED_FORMS[form]} lines)"
            )
        if function not in FUNCTIONS:
            raise CompositionError(f"{where}.function must be one of {FUNCTIONS}")
        scope = t.get("scope", "any")
        if scope not in SCOPES:
            raise CompositionError(f"{where}.scope must be one of {SCOPES}")
        rhymes = _rhyme_citations(t, lines, form, where)
        only_analogue = t.get("analogue")
        only_teller = t.get("teller")
        if only_analogue is not None and not isinstance(only_analogue, str):
            raise CompositionError(f"{where}.analogue must be a string")
        if only_teller is not None and not isinstance(only_teller, str):
            raise CompositionError(f"{where}.teller must be a string")
        template = Template(
            _s(t, "id", where),
            function,
            tuple(lines),
            form,
            scope,
            rhymes,
            only_analogue,
            only_teller,
            t.get("source"),
        )
        if template.source is not None and not isinstance(template.source, str):
            raise CompositionError(f"{where}.source must be a string")
        if form == "tail_rhyme" and not template.source:
            raise CompositionError(f"{where}.source must cite the tail-rhyme literary model")
        if form == "tail_rhyme":
            _check_source_covers_rhymes(template, where)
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

    # The form written for each verse form a surviving tale is in.
    forms: dict[str, FormChoice] = {}
    raw_forms = raw.get("forms")
    if not isinstance(raw_forms, dict):
        raise CompositionError("data.forms must map each recorded verse form to a choice")
    recorded = {w.verse_form for w in catalogue.works.values() if w.kind == "tale"}
    if missing_forms := sorted(recorded - set(raw_forms)):
        raise CompositionError(f"data.forms gives no choice for {missing_forms}")
    for name, choice in sorted(raw_forms.items()):
        where = f"forms.{name}"
        composed = _s(choice, "compose", where)
        if composed not in COMPOSED_FORMS:
            raise CompositionError(f"{where}.compose must be one of {sorted(COMPOSED_FORMS)}")
        if name in COMPOSED_FORMS and composed != name:
            raise CompositionError(f"{where}: the composer writes {name}, so it follows it")
        forms[name] = FormChoice(name, composed, _s(choice, "reason", where))
    for composed in sorted({c.composed for c in forms.values()} | {COUPLET_FORM}):
        for function in ("prologue", "close"):
            if not any(t.form == composed and t.function == function for t in templates):
                raise CompositionError(f"no {composed} template for {function}")
        if not any(
            t.form == composed and t.function == "prologue" and t.scope == "told" for t in templates
        ):
            raise CompositionError(f"no {composed} prologue template with scope 'told'")
    if any(t.form != COUPLET_FORM and t.scope != "told" for t in templates):
        raise CompositionError("only tellers with a surviving tale get stanzas: scope 'told'")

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
            for composed in sorted({c.composed for c in forms.values()} | {COUPLET_FORM}):
                if not any(t.form == composed and t.function == function for t in templates):
                    raise CompositionError(f"{bw}.function {function!r} has no {composed} template")
            beats.append(Beat(function, _s(b, "gloss", bw)))
        adaptations[aid] = Adaptation(aid, _s(a, "genre", where), fillers, tuple(beats))
    for template in templates:
        if template.analogue is not None and template.analogue not in adaptations:
            raise CompositionError(f"template {template.id!r}: no adaptation {template.analogue!r}")
    known_tellers = {p.teller for p in [*pilgrims.values(), *tellers.values()]}
    for template in templates:
        if template.teller is not None and template.teller not in known_tellers:
            raise CompositionError(f"template {template.id!r}: unknown teller {template.teller!r}")
    for profile in [*pilgrims.values(), *tellers.values()]:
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
        tellers,
        forms,
    )


_REF = re.compile(r"^([A-Za-z]+)\.(\d+)$")


def _check_source_covers_rhymes(template: Template, where: str) -> None:
    """Raise unless ``template.source`` is ``<text>:<ref>-<ref>`` and every rhyme pair the
    template cites lies inside that range, so the header never cites lines it did not use."""
    _text, sep, span = (template.source or "").partition(":")
    ends = span.split("-")
    parsed = [_REF.match(e) for e in ends]
    if not sep or len(ends) != 2 or not all(parsed):
        raise CompositionError(f"{where}.source must be '<text>:<first ref>-<last ref>'")
    (pa, na), (pb, nb) = (m.groups() for m in parsed if m)
    if pa != pb or int(na) > int(nb):
        raise CompositionError(f"{where}.source {template.source!r} is not an ascending range")
    for cite in template.rhymes:
        for ref in cite.refs:
            m = _REF.match(ref)
            if m is None or m.group(1) != pa or not int(na) <= int(m.group(2)) <= int(nb):
                raise CompositionError(
                    f"{where}: cited line {ref} is outside the source range {template.source!r}"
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
    """Source ids the composer cites beyond the catalogue and the General Prologue, for the
    checker: ``analogue:<id>`` with its edition, and each surviving tale's corpus range
    (``<text>:<start>-<end>``, a committed corpus text) with what it is."""
    out = {ANALOGUE_PREFIX + a.id: a.edition for a in comp.analogues.values()}
    for profile in comp.tellers.values():
        for tale in profile.tales:
            out[tale.source_id] = (
                f"{tale.work}: lines {tale.start}-{tale.end} of corpus/{tale.text}.txt"
            )
    for template in comp.templates:
        if template.source:
            text, _, span = template.source.partition(":")
            first, _, last = span.partition("-")
            out[template.source] = (
                f"machine stanza template modelled on W. W. Skeat's text of Sir Thopas, "
                f"corpus/{text}.txt, lines {first}-{last}"
            )
    return out


def verify_template_rhymes(comp: CompositionData, index: dict[str, Any]) -> int:
    """Raise unless every cited rhyme pair of a template is a pair of the rhyme index ``index``
    (``corpus/rhyme/rhyme_index.json``) at the cited lines with the same two rhyme words, in
    either order; return the number of citations checked."""
    by_refs = {(p["a"]["ref"], p["b"]["ref"]): p for p in index["pairs"]}
    checked = 0
    for template in comp.templates:
        for cite in template.rhymes:
            pair = by_refs.get(cite.refs)
            where = f"{template.id} lines {cite.a}-{cite.b}"
            if pair is None:
                raise CompositionError(f"{where}: {'/'.join(cite.refs)} is not an indexed pair")
            attested = sorted(w.lower() for w in (pair["a"]["word"], pair["b"]["word"]))
            if attested != sorted(cite.words):
                raise CompositionError(
                    f"{where}: {'/'.join(cite.refs)} rhymes {attested}, not {sorted(cite.words)}"
                )
            checked += 1
    return checked


def verify_tale_ranges(comp: CompositionData, texts: Mapping[str, list[CorpusLine]]) -> None:
    """Raise unless every surviving tale's range is a run of lines in its committed text."""
    for profile in comp.tellers.values():
        for tale in profile.tales:
            if tale.text not in texts:
                raise CompositionError(f"{tale.work}: corpus text {tale.text!r} is not loaded")
            refs = [line.ref for line in texts[tale.text]]
            if tale.start not in refs or tale.end not in refs:
                raise CompositionError(f"{tale.source_id}: not a range of corpus/{tale.text}.txt")
            if refs.index(tale.end) < refs.index(tale.start):
                raise CompositionError(f"{tale.source_id}: the range ends before it starts")


def tale_texts(comp: CompositionData) -> list[str]:
    """The committed corpus texts (file stems) the tellers' surviving tales are cited in."""
    return sorted({t.text for p in comp.tellers.values() for t in p.tales})


def verify_traits(comp: CompositionData, lines: list[CorpusLine]) -> None:
    """Raise unless every trait line exists in the corpus and contains its quoted word."""
    by_ref = {line.ref: line.text for line in lines}
    for profile in [*comp.pilgrims.values(), *comp.tellers.values()]:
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


class LazyTexts(Mapping[str, list[CorpusLine]]):
    """The committed corpus texts named in ``stems``, each read from ``corpus_dir`` only when it
    is first looked up: a reconstruction for a pilgrim with no surviving tale reads none."""

    def __init__(self, corpus_dir: Path, stems: list[str]) -> None:
        self._dir = Path(corpus_dir)
        self._stems = tuple(stems)
        self._loaded: dict[str, list[CorpusLine]] = {}

    def __getitem__(self, stem: str) -> list[CorpusLine]:
        if stem not in self._stems:
            raise KeyError(stem)
        if stem not in self._loaded:
            self._loaded[stem] = load_texts(self._dir, [stem])[stem]
        return self._loaded[stem]

    def __iter__(self) -> Iterator[str]:
        return iter(self._stems)

    def __len__(self) -> int:
        return len(self._stems)

    def __contains__(self, stem: object) -> bool:
        return stem in self._stems


def load_texts(corpus_dir: Path, stems: list[str]) -> dict[str, list[CorpusLine]]:
    """Every row (verse and prose) of each committed corpus text named, in file order."""
    return {
        stem: _parse_rows((Path(corpus_dir) / f"{stem}.txt").read_bytes(), stem) for stem in stems
    }


def _forms_for(
    catalogue: TaleOrderCatalogue, comp: CompositionData, teller: Teller
) -> tuple[str, str, str]:
    """``(composed form, recorded form, reason)`` for a reconstruction for ``teller``."""
    recorded, reason = slot_form(catalogue, teller)
    if not teller.tales:
        return recorded, recorded, reason
    choice = comp.forms[recorded]
    if choice.composed == recorded:
        return recorded, recorded, f"{reason}, which the composer follows"
    return choice.composed, recorded, f"{reason} is {recorded}; {choice.reason}"


def _surviving_tales(
    catalogue: TaleOrderCatalogue,
    profile: TellerProfile,
    texts: Mapping[str, list[CorpusLine]],
    sources: SourcesData,
) -> dict[str, Any]:
    """The teller's surviving tales by corpus range, the links around them, and their sources."""
    tales, links, cited = [], [], []
    for tale in profile.tales:
        work = catalogue.works[tale.work]
        rows = texts[tale.text]
        refs = [row.ref for row in rows]
        first, last = refs.index(tale.start), refs.index(tale.end)
        tales.append(
            {
                "work": work.id,
                "title": work.title,
                "verse_form": work.verse_form,
                "source": tale.source_id,
                "lines": last - first + 1,
                "first_line": {"ref": rows[first].ref, "text": rows[first].text},
                "last_line": {"ref": rows[last].ref, "text": rows[last].text},
            }
        )
        inside = set(refs[first : last + 1])
        for part, run in runs([row for row in rows if row.ref not in inside]):
            links.append(
                {
                    "text": tale.text,
                    "part": part,
                    "source": f"{tale.text}:{run[0].ref}-{run[-1].ref}",
                    "lines": len(run),
                    "first_line": {"ref": run[0].ref, "text": run[0].text},
                }
            )
        entry = sources.tales.get(tale.work)
        cited.append(
            {
                "work": tale.work,
                "title": work.title,
                "notes": [] if entry is None else [n.text for n in entry.notes],
                "entries": []
                if entry is None
                else [
                    {
                        "id": e.id,
                        "author": e.author,
                        "work": e.work,
                        "language": e.language,
                        "date": e.date,
                        "relationship": e.relationship,
                        "part": e.part,
                        "citations": [
                            {"source_id": c.source_id, "locator": c.locator} for c in e.citations
                        ],
                        "uncertain": list(e.uncertain),
                    }
                    for e in entry.entries
                ],
            }
        )
    return {"tales": tales, "links": links, "sources_analogues": cited}


def dossier(
    catalogue: TaleOrderCatalogue,
    data: ReconstructionData,
    comp: CompositionData,
    ledger: Ledger,
    slot: Slot,
    lines: list[CorpusLine],
    texts: Mapping[str, list[CorpusLine]] | None = None,
    sources: SourcesData | None = None,
) -> dict[str, Any]:
    """The source evidence for ``slot``: portrait, traits, mentions, links and analogues.

    For a teller with a surviving tale, ``texts`` must hold the committed corpus texts the tale
    is cited in (see :func:`load_texts`); ``sources`` defaults to the packaged sources data.
    """
    teller = slot.teller
    profile = comp.profile(teller.gp_order)
    if profile is None:
        raise CompositionError(
            f"{teller.name} has no profile in the composition data; the composer serves "
            f"{sorted(served_keys(ledger, comp))}"
        )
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
    form, recorded, form_reason = _forms_for(catalogue, comp, teller)
    out = {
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
            "This dossier reports the link claim recorded in the composition data. The separate "
            "source check covers the Miller's, Reeve's and Cook's Prologues and the Man of Law's "
            "Introduction and Epilogue in the committed corpus."
        ),
        "verse_form": form,
        "verse_form_reason": form_reason,
        "analogues": [_analogue_dict(comp.analogues[a]) for a in profile.analogues],
        "analogue_for_slot": analogue_id,
    }
    if isinstance(profile, TellerProfile):
        if texts is None or any(t.text not in texts for t in profile.tales):
            raise CompositionError(
                f"{teller.name} has a surviving tale: the corpus texts "
                f"{sorted(t.text for t in profile.tales)} are needed to cite it"
            )
        verify_tale_ranges(
            CompositionData(comp.generator_name, {}, {}, {}, (), "", {teller.gp_order: profile}),
            texts,
        )
        if sources is None:
            sources = load_sources_data(catalogue)
        told = _surviving_tales(catalogue, profile, texts, sources)
        out["links_scope"] = (
            "Computed from the committed corpus text of each surviving tale: its parts other "
            "than the tale itself (prologues, links, envoys), each by range."
        )
        out["link_parts"] = told["links"]
        out["model_verse_form"] = recorded
        out["surviving_tales"] = told["tales"]
        out["sources_analogues"] = told["sources_analogues"]
        out["analogue_choice"] = profile.choice
    return out


def _taleless_keys(ledger: Ledger, comp: CompositionData) -> set[str]:
    return {t.key for t in ledger.tellers if t.gp_order in comp.pilgrims}


def served_keys(ledger: Ledger, comp: CompositionData) -> set[str]:
    """The tellers in ``ledger`` the composer has a profile for, with or without a tale."""
    return {t.key for t in ledger.tellers if comp.profile(t.gp_order) is not None}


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
    profile = comp.profile(slot.teller.gp_order)
    assert profile is not None  # dossier() has refused a teller with no profile
    adaptation = comp.adaptations[evidence["analogue_for_slot"]]
    analogue_src = ANALOGUE_PREFIX + adaptation.analogue
    seed = _seed(slot.id)
    trait = _rotate(profile.traits, seed)[0]
    gloss = f"The {profile.teller} is introduced from the portrait ({trait.ref})."
    sources = [_span(data, trait.ref, trait.ref)]
    if isinstance(profile, TellerProfile):
        told = "; ".join(f"{t['title']} ({t['source']})" for t in evidence["surviving_tales"])
        gloss = (
            f"The {profile.teller} is introduced from the portrait ({trait.ref}) as a teller "
            f"who has already told {told}."
        )
        sources += [t.source_id for t in profile.tales]
    beats = [{"function": "prologue", "gloss": gloss, "sources": sources, "trait": trait.ref}]
    beats += [
        {"function": b.function, "gloss": b.gloss, "sources": [analogue_src]}
        for b in adaptation.beats
    ]
    if adaptation.analogue == "golden-legend-eustace":
        # Caxton's Life ends with the reunited family refusing sacrifice and dying in
        # the heated brazen ox. Reunion alone would give a materially false ending.
        moral = next((i for i, beat in enumerate(beats) if beat["function"] == "moral"), len(beats))
        beats.insert(
            moral,
            {
                "function": "test",
                "gloss": "The family refuses sacrifice and is martyred in a heated brazen ox.",
                "sources": [analogue_src],
            },
        )
    beats.append(
        {
            "function": "close",
            "gloss": "The teller ends and hands on to the next tale.",
            "sources": [evidence["portrait"]["source"]],
        }
    )
    for n, beat in enumerate(beats, start=1):
        beat["n"] = n
    plan = {
        "analogue": adaptation.analogue,
        "genre": adaptation.genre,
        "verse_form": evidence["verse_form"],
        "beats": beats,
    }
    if "model_verse_form" in evidence:
        plan["model_verse_form"] = evidence["model_verse_form"]
        plan["verse_form_reason"] = evidence["verse_form_reason"]
    return plan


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


def _scan(line: str, lexicon: Lexicon | None, feet: int = 5) -> dict[str, Any]:
    scan = scan_line(line, lexicon)
    verdict = validate(scan, feet)
    return {
        "syllables": scan.syllables,
        "ok": verdict.ok,
        "kind": verdict.kind,
        "reasons": list(verdict.reasons),
        "final_e": [{"word": w, "status": s} for w, s in scan.final_e_report()],
    }


def _first_scanning(
    line: str, lexicon: Lexicon | None, known: set[str], feet: int = 5
) -> str | None:
    for candidate in _choices(line):
        text = _tidy(candidate)
        if _normalise(text) not in known and validate(scan_line(text, lexicon), feet).ok:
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
) -> tuple[tuple[str, ...], dict[str, str]] | None:
    """The first filling of ``template`` whose lines all scan, or ``None``.

    The template is a couplet or a stanza; the name is kept from when it was always a couplet.
    """
    names = sorted(template_fields(template))
    pools = [_rotate(fields[name], seed + i) for i, name in enumerate(names)]
    for count, combo in enumerate(itertools.product(*pools)):
        if count >= MAX_COMBINATIONS:
            break
        values = dict(zip(names, combo, strict=True))
        made: list[str] = []
        feet = (4, 4, 3, 4, 4, 3) if template.form == "tail_rhyme" else (5,) * len(template.lines)
        for line, line_feet in zip(template.lines, feet, strict=True):
            text = _first_scanning(_fill(line, values), lexicon, known, line_feet)
            if text is None:
                break
            made.append(text)
        else:
            return tuple(made), values
    return None


def _serves(template: Template, profile: PilgrimProfile, analogue: str | None = None) -> bool:
    """A ``told`` template serves only a teller with a surviving tale, whose prologue must be
    one (it says the teller has told a tale before); every other template serves anyone.  A
    template written for one analogue or one teller serves only that analogue or teller."""
    if template.analogue is not None and template.analogue != analogue:
        return False
    if template.teller is not None and template.teller != profile.teller:
        return False
    if not isinstance(profile, TellerProfile):
        return template.scope == "any"
    return template.function != "prologue" or template.scope == "told"


def compose(
    comp: CompositionData,
    slot: Slot,
    plan: dict[str, Any],
    corpus_lines: list[CorpusLine],
    lexicon: Lexicon | None = None,
    texts: Mapping[str, list[CorpusLine]] | None = None,
) -> list[dict[str, Any]]:
    """One couplet (or stanza) per beat, every line scanned; deterministic for a slot and data."""
    profile = comp.profile(slot.teller.gp_order)
    assert profile is not None  # dossier() has refused a teller with no profile
    adaptation = comp.adaptations[plan["analogue"]]
    form = plan["verse_form"] if plan["verse_form"] in COMPOSED_FORMS else COUPLET_FORM
    known = {_normalise(line.text) for line in corpus_lines}
    if isinstance(profile, TellerProfile):  # nor a line of the teller's own surviving tale's text
        for tale in profile.tales:
            known |= {_normalise(line.text) for line in (texts or {}).get(tale.text, [])}
    seed = _seed(slot.id)
    used: set[str] = set()
    out: list[dict[str, Any]] = []
    # Fail before making any draft: every narrative beat needs an individually reviewed,
    # literal passage. A function match or an analogue citation alone proves nothing.
    for beat in plan["beats"]:
        if beat["function"] in {"prologue", "moral", "close"}:
            continue
        if (
            fidelity.reviewed_passage(adaptation.analogue, beat["n"] - 1, beat["gloss"], form)
            is None
        ):
            raise CompositionError(
                f"no reviewed {form} passage for {adaptation.analogue} beat "
                f"{beat['n']} ({beat['function']}): {beat['gloss']}"
            )
    for beat in plan["beats"]:
        reviewed = fidelity.reviewed_passage(
            adaptation.analogue, beat["n"] - 1, beat["gloss"], form
        )
        fields: dict[str, tuple[str, ...]] = dict(adaptation.fillers)
        if beat["function"] == "prologue":
            trait = next(t for t in profile.traits if t.ref == beat["trait"])
            fields = {"teller": (profile.teller,), "trait": trait.fill}
        candidates = [
            t
            for t in comp.templates
            if t.function == beat["function"]
            and t.form == form
            and _serves(t, profile, adaptation.analogue)
        ]
        if beat["function"] not in {"prologue", "moral", "close"}:
            assert reviewed is not None
            candidates = [
                Template(
                    f"reviewed-{adaptation.analogue}-{reviewed.beat}",
                    beat["function"],
                    reviewed.lines,
                    form,
                )
            ]
        fresh = [t for t in candidates if t.id not in used] or candidates
        # Templates suffixed ``-validated`` are composed couplets already shown by the full
        # reconstruction instrument to pass every passage criterion.  Prefer them for the short
        # drafts; rotation remains the deterministic fallback for forms without such a template.
        rotated = _rotate(fresh, seed + beat["n"])
        ordered = [t for t in rotated if t.id.endswith("-validated")] + [
            t for t in rotated if not t.id.endswith("-validated")
        ]
        chosen = None
        for template in ordered:
            found = _couplet(template, fields, seed + beat["n"], lexicon, known)
            if found is not None:
                chosen = (template, *found)
                break
        if chosen is None:
            raise CompositionError(
                f"no {form} template for beat {beat['n']} ({beat['function']}) gives lines "
                f"that scan with the {adaptation.analogue} fillers"
            )
        template, couplet, values = chosen
        if beat["function"] not in {"prologue", "moral", "close"} and not fidelity.tells_beat(
            adaptation.analogue, beat["n"] - 1, beat["gloss"], form, couplet
        ):
            raise CompositionError(f"draft lines do not tell beat {beat['n']}: {beat['gloss']}")
        used.add(template.id)
        feet = (4, 4, 3, 4, 4, 3) if form == "tail_rhyme" else (5,) * len(couplet)
        for text, line_feet in zip(couplet, feet, strict=True):
            out.append(
                {
                    "ref": f"MR.{len(out) + 1}",
                    "text": text,
                    "label": "machine reconstruction",
                    "beat": beat["n"],
                    "function": beat["function"],
                    "template": template.id,
                    "fillers": values,
                    "sources": list(
                        dict.fromkeys(
                            [*beat["sources"], *([template.source] if template.source else [])]
                        )
                    ),
                    "scansion": _scan(text, lexicon, line_feet),
                }
            )
    return out


# --------------------------------------------------------------------------- the pipeline


def choose_slot(ledger: Ledger, comp: CompositionData, pilgrim: str, slot_id: str | None) -> Slot:
    """The slot to reconstruct: ``slot_id``, or the pilgrim's first missing slot."""
    serviceable = sorted(served_keys(ledger, comp))
    if pilgrim not in serviceable:
        raise CompositionError(
            f"pilgrim {pilgrim!r} is not a teller the composer serves under this counting rule "
            f"(a General Prologue pilgrim with a profile); expected one of {serviceable}"
        )
    own = [s for s in ledger.missing if s.teller.key == pilgrim]
    if not own:
        raise CompositionError(f"{pilgrim} has no missing slot under plan {ledger.plan.id}")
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
        dict.fromkeys(
            [src for beat in plan["beats"] for src in beat["sources"]]
            + [src for line in lines for src in line["sources"]]
        )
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
        f"# model: {plan['analogue']} ({plan['genre']}); verse form {plan['verse_form']}"
        + (
            f" (the surviving tale is in {plan['model_verse_form']})"
            if plan.get("model_verse_form", plan["verse_form"]) != plan["verse_form"]
            else ""
        ),
    ]
    if plan["verse_form"] != COUPLET_FORM:
        parts = sorted({part_of(x["ref"]) for x in lines})
        out.append(f"# form: {plan['verse_form']} {' '.join(parts)}")
    for beat in plan["beats"]:
        out.append("")
        beat_lines = [x for x in lines if x["beat"] == beat["n"]]
        if plan["verse_form"] == "tail_rhyme":
            out.append(f"# stanza: {beat_lines[0]['ref']} aabccb 443443")
        beat_sources = dict.fromkeys(src for line in beat_lines for src in line["sources"])
        out.append(
            f"# beat {beat['n']} {beat['function']} [machine reconstruction] "
            f"after {', '.join(beat_sources)} "
            f"= {beat['gloss']}"
        )
        out += [f"{x['ref']}\t{x['text']}" for x in beat_lines]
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
    texts: Mapping[str, list[CorpusLine]] | None = None,
    sources: SourcesData | None = None,
) -> dict[str, Any]:
    """Evidence, plan, draft and score for one missing slot.

    ``texts`` (committed corpus texts by file stem, see :func:`load_texts`) is needed for a
    teller with a surviving tale, whose tale the evidence cites by range.
    """
    verify_against_corpus(data, corpus_lines)
    verify_traits(comp, corpus_lines)
    slot = choose_slot(ledger, comp, pilgrim, slot_id)
    made_on = made_on or schedule_date(data, ledger, slot)
    evidence = dossier(catalogue, data, comp, ledger, slot, corpus_lines, texts, sources)
    plan = plan_tale(data, comp, slot, evidence)
    lines = compose(comp, slot, plan, corpus_lines, lexicon, texts)
    text = render_file(data, comp, ledger, slot, plan, lines, made_on)
    written = parse_corpus(text.encode("utf-8"), "draft")
    if [(x.ref, x.text) for x in written] != [(x["ref"], x["text"]) for x in lines]:
        raise CompositionError("the written draft does not hold the composed lines")
    fidelity.check_draft(plan, lines)
    check = check_reconstruction(
        text, catalogue, data, corpus_lines, lexicon, extra_sources=analogue_sources(comp)
    )
    passage = validation.validate_passage(
        parse_corpus(text.encode("utf-8"), "draft"),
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
            "form": check["form"],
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
    out += ["Links:", f"  {ev['links']}"]
    out += [f"  {x['source']} ({x['lines']} lines)" for x in ev.get("link_parts", [])]
    out += [f"  ({ev['links_scope']})"]
    for t in ev.get("surviving_tales", []):
        out.append(f"Surviving tale: {t['title']}, {t['source']} ({t['lines']} lines)")
    for t in ev.get("sources_analogues", []):
        out.append(f"Sources and analogues of {t['title']} (data/sources_analogues.json):")
        out += [
            f"  {e['id']}: {e['author']}, {e['work']} ({e['relationship']})" for e in t["entries"]
        ] or ["  none recorded"]
    out += ["Analogues:"]
    for a in ev["analogues"]:
        mark = "*" if a["id"] == ev["analogue_for_slot"] else " "
        out.append(f" {mark}{a['source_id']}: {a['title']} ({a['date']}); {a['edition']}")
    plan = result["tale_plan"]
    out += ["", f"Plan after {plan['analogue']} ({plan['genre']}), {plan['verse_form']}:"]
    if "verse_form_reason" in plan:
        out.append(f"  Verse form: {plan['verse_form_reason']}")
    out += [f"  {b['n']:>2}. {b['function']:<9} {b['gloss']}" for b in plan["beats"]]
    out += ["", "Draft (every line machine reconstruction):"]
    for x in result["lines"]:
        s = x["scansion"]
        verdict = f"ok {s['kind']}" if s["ok"] else "FAIL"
        out.append(f"  {x['ref']:<6} {s['syllables']:>2} {verdict:<13} {x['text']}")
        out.append(f"  {'':<6}    [machine reconstruction; {', '.join(x['sources'])}]")
    meter = result["score"]["meter"]
    scanned = sum(1 for x in result["lines"] if x["scansion"]["ok"])
    gate = (
        f"{meter['passed']}/{meter['total']} lines scan ({meter['pass_rate']:.2%})"
        if meter
        else f"no meter gate for the slot's recorded form ({result['score']['form']}); "
        f"{scanned}/{len(result['lines'])} lines scan"
    )
    out += [
        "",
        f"Score: accepted by check-reconstruction; {gate}.",
        result["score"]["limits"],
        "Passage validation against the corpus (separate criteria, no combined score):",
    ]
    for c in result["score"]["passage_validation"]["criteria"]:
        score = "n/a" if c["score"] is None else f"{c['score']:.2%}"
        out.append(f"  {c['id']:<12} {score}")
    return "\n".join(out) + "\n"
