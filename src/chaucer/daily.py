"""The daily reconstruction run: one dated folder per day, deterministic from the date.

:func:`daily_run` picks, from the date alone, the day's missing slot of the Host's plan; runs
the reconstruction pipeline (:func:`chaucer.compose.reconstruct_tale`: evidence, plan, composed
draft); validates the draft *as written to disk* with the instruments on main, independently of
the composer (:func:`chaucer.reconstruct.check_reconstruction` for the label, provenance and
final -e scansion, and :func:`chaucer.validation.validate_passage` for metre, final -e, rhyme
attestation, vocabulary attestation and line length); and returns the files for one folder
named after the date:

``draft.txt``
    the labelled reconstruction file (every couplet under a ``[machine reconstruction]`` row);
``evidence.json``
    how the slot was chosen, the evidence dossier, the tale plan and every line with its label,
    sources and verdict;
``validation.json``
    the check-reconstruction report and the passage-validation report on the draft file;
``README.md``
    a short summary that states, first, that the text is machine reconstruction.

Choosing the slot: the missing slots the composer serves (every teller with a General Prologue
portrait and a profile in the composition data, with or without a surviving tale; under the
default plan and counting rule that is all 101 missing slots) are taken in schedule order, and
day ``n`` of the schedule (counting from the reconstruction data's ``start_date``) takes the slot
at 0-based position ``(n - 1) mod count``. So consecutive days walk the whole missing-tale
schedule one slot at a time and the cycle repeats; the same date, data and corpus give the same
folder byte for byte. The day's slot in the full missing-tale schedule is recorded beside it;
the two differ only under a counting rule that adds a teller the composer cannot serve (the
Canon's Yeoman, who has no General Prologue portrait), whose slots the cycle skips.

Until 2026-12-01 the cycle was the 36 slots of the nine pilgrims with no surviving tale; the
first day (2026-12-01, the Knight's Yeoman's first slot) is the same slot in both cycles.

Nothing in the folder is Chaucer's text or the owner's writing; the label says so in every file.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from collections.abc import Mapping
from typing import Any

from . import validation
from .compose import (
    CompositionData,
    CompositionError,
    analogue_sources,
    reconstruct_tale,
    served_keys,
)
from .corpus import CorpusLine, parse_corpus
from .middle_english import Lexicon
from .orders import TaleOrderCatalogue
from .reconstruct import (
    Ledger,
    ReconstructionData,
    ReconstructionError,
    Slot,
    check_reconstruction,
    day_index,
)

SCHEMA = "chaucer.daily-reconstruction/1"
DRAFT_FILE = "draft.txt"
EVIDENCE_FILE = "evidence.json"
VALIDATION_FILE = "validation.json"
README_FILE = "README.md"


def served_cycle(ledger: Ledger, comp: CompositionData) -> list[Slot]:
    """The missing slots the composer serves, in schedule order (all of them by default)."""
    keys = served_keys(ledger, comp)
    return [s for s in ledger.missing if s.teller.key in keys]


def pick_slot(
    data: ReconstructionData, ledger: Ledger, comp: CompositionData, date: dt.date
) -> dict[str, Any]:
    """The slot ``date`` reconstructs, and where it sits in both schedules."""
    day, cycle, number = day_index(data, ledger, date)
    slots = served_cycle(ledger, comp)
    if not slots:
        raise CompositionError(
            "the composer serves no missing slot under this plan and counting rule"
        )
    t_cycle, t_index = divmod(day - 1, len(slots))
    slot = slots[t_index]
    scheduled = ledger.missing[number - 1]
    return {
        "slot": slot,
        "selection": {
            "date": date.isoformat(),
            "rule": (
                "Day n of the schedule (counted from start_date) takes the missing slot "
                "(n - 1) mod count among the missing slots the composer serves, in schedule "
                "order."
            ),
            "start_date": data.start_date.isoformat(),
            "day": day,
            "slot_id": slot.id,
            "pilgrim": slot.teller.key,
            "position_in_cycle": t_index + 1,
            "cycle_length": len(slots),
            "cycle": t_cycle + 1,
            "full_schedule": {
                "slot_id": scheduled.id,
                "teller": scheduled.teller.key,
                "slot_number": number,
                "slots": len(ledger.missing),
                "cycle": cycle,
                "served_by_composer": scheduled.teller.key
                in {served.teller.key for served in slots},
            },
        },
    }


def _dumps(obj: Any) -> str:
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def _readme(result: dict[str, Any], selection: dict[str, Any], report: dict[str, Any]) -> str:
    ev = result["evidence"]
    meter = report["check"]["summary"]
    verdict = (
        f"accepted; {meter['passed']}/{meter['total']} lines scan ({meter['pass_rate']:.2%})"
        if meter
        else f"accepted; no meter gate for {report['check']['form']}"
    )
    out = [
        f"# Daily reconstruction, {selection['date']}: {selection['slot_id']}",
        "",
        f"**{result['label'].capitalize()}.** {result['notice']}",
        "",
        "Every line in `draft.txt` is machine reconstruction made by "
        f"`{result['generator']}`. None of it is Chaucer's text and none of it is the "
        "owner's writing.",
        "",
        f"- Pilgrim: {ev['teller']['name']} (`{selection['pilgrim']}`), "
        f"slot `{selection['slot_id']}`",
        f"- Chosen from the date: day {selection['day']} of the schedule from "
        f"{selection['start_date']}, slot {selection['position_in_cycle']} of "
        f"{selection['cycle_length']} among the missing slots the composer serves "
        f"(cycle {selection['cycle']}).",
        f"- Model: {result['tale_plan']['analogue']} ({result['tale_plan']['genre']}), "
        f"{result['tale_plan']['verse_form']}",
        *[
            f"- Surviving tale: {t['title']}, `{t['source']}` ({t['lines']} lines)"
            for t in ev.get("surviving_tales", [])
        ],
        *(
            [f"- Verse form: {result['tale_plan']['verse_form_reason']}"]
            if "verse_form_reason" in result["tale_plan"]
            else []
        ),
        f"- check-reconstruction: {verdict}",
        "",
        "Passage validation against the reference corpus (each criterion on its own; no "
        "combined score):",
        "",
        "| Criterion | Score |",
        "|-----------|-------|",
    ]
    for c in report["passage"]["criteria"]:
        score = "n/a" if c["score"] is None else f"{c['score']:.4f}"
        out.append(f"| `{c['id']}` | {score} |")
    out += [
        "",
        f"Verbatim corpus lines: {len(report['passage']['verbatim_corpus_lines'])}.",
        "",
        report["limits"],
        "",
        "Files: `draft.txt` (the labelled reconstruction), `evidence.json` (selection, "
        "evidence, plan, lines with labels and sources), `validation.json` (both reports).",
    ]
    return "\n".join(out) + "\n"


def daily_run(
    catalogue: TaleOrderCatalogue,
    data: ReconstructionData,
    comp: CompositionData,
    ledger: Ledger,
    corpus_lines: list[CorpusLine],
    date: dt.date,
    corpus_name: str,
    corpus_sha256: str,
    lexicon: Lexicon | None = None,
    texts: Mapping[str, list[CorpusLine]] | None = None,
    judging_lines: list[CorpusLine] | None = None,
) -> dict[str, str]:
    """Run the day's reconstruction; return ``{file name: content}`` for the dated folder.

    Raises :class:`chaucer.reconstruct.ReconstructionError` if the date is before the schedule,
    no slot can be served, or the written draft is refused by check-reconstruction.
    """
    picked = pick_slot(data, ledger, comp, date)
    slot, selection = picked["slot"], picked["selection"]
    result = reconstruct_tale(
        catalogue,
        data,
        comp,
        ledger,
        corpus_lines,
        slot.teller.key,
        slot.id,
        date,
        lexicon,
        texts,
        judging_lines=judging_lines,
    )
    draft = result["file"]

    # Validate the file as written, not the composer's in-memory lines.
    check = check_reconstruction(
        draft, catalogue, data, corpus_lines, lexicon, extra_sources=analogue_sources(comp)
    )
    draft_lines = parse_corpus(draft.encode("utf-8"), "draft")
    if [(x.ref, x.text) for x in draft_lines] != [(x["ref"], x["text"]) for x in result["lines"]]:
        raise ReconstructionError("the written draft does not hold the composed lines")
    passage = validation.validate_passage(
        draft_lines,
        validation.profile_corpus(corpus_lines, lexicon),
        lexicon,
        corpus_name,
        corpus_sha256,
    )
    unlabelled = [x["ref"] for x in result["lines"] if x["label"] != data.label]
    if unlabelled:
        raise ReconstructionError(f"lines without the {data.label!r} label: {unlabelled}")
    report = {
        "schema": SCHEMA,
        "label": data.label,
        "notice": data.label_notice,
        "date": date.isoformat(),
        "slot": slot.id,
        "draft_sha256": hashlib.sha256(draft.encode("utf-8")).hexdigest(),
        "check": check,
        "passage": passage,
        "limits": (
            "The scansion validator checks syllable count and final -e; the stress criterion "
            "checks word stress by the transcriber's heuristic, with monosyllables free; rhyme "
            "and vocabulary scores measure attestation in the reference corpus, not quality, "
            "and no criterion measures authorship."
        ),
    }
    evidence = {
        "schema": SCHEMA,
        "label": data.label,
        "notice": data.label_notice,
        "date": date.isoformat(),
        "selection": selection,
        "plan_id": result["plan_id"],
        "counting": result["counting"],
        "order": result["order"],
        "generator": result["generator"],
        "composition_sha256": result["composition_sha256"],
        "corpus": {"file": corpus_name, "sha256": corpus_sha256},
        "evidence": result["evidence"],
        "tale_plan": result["tale_plan"],
        "lines": result["lines"],
    }
    return {
        DRAFT_FILE: draft,
        EVIDENCE_FILE: _dumps(evidence),
        VALIDATION_FILE: _dumps(report),
        README_FILE: _readme(result, selection, report),
    }
