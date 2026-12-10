"""Batch couplet checker: candidate couplets with several variants per slot, checked at once.

Drafting a long reconstruction by hand fails most couplets on the corpus gates (syllable count,
final -e, attested rhyme pair, vocabulary, line length, stress). This module checks a file of
candidate couplets against the same gates the full-tale pipeline uses
(:func:`chaucer.validation.validate_passage` and :func:`chaucer.fulltale.line_failures`), with
the corpus profile built once, reports every failing criterion per variant, picks the first
passing variant of each slot, and lists the attested rhyme partners of a word.

It checks verse; it does not write it. It reads corpus data and writes nothing, and the same
input gives the same output. Any verse it is given stays a modern machine reconstruction, never
Chaucer's text.

Candidate file format (UTF-8 text)::

    # comment lines and blank lines between blocks are ignored
    @ slot-id
    first line of variant one | second line of variant one
    first line of variant two | second line of variant two

A block opens with ``@ <slot id>``; each following row is one variant, its two verse lines
separated by `` | ``. Slot ids are unique.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from . import validation
from .corpus import CorpusLine
from .fulltale import line_failures
from .middle_english import Lexicon

SCHEMA = "chaucer.couplet-check/1"
SEPARATOR = " | "


class CoupletFileError(ValueError):
    """Raised when a candidate file cannot be read."""


@dataclass(frozen=True)
class Slot:
    """One slot of a candidate file: its id and its variants, each a (first, second) pair."""

    id: str
    variants: tuple[tuple[str, str], ...]


def parse_candidates(text: str) -> list[Slot]:
    """Read the candidate-file format described in the module docstring."""
    slots: list[Slot] = []
    current: str | None = None
    variants: list[tuple[str, str]] = []
    seen: set[str] = set()

    def close() -> None:
        if current is not None:
            if not variants:
                raise CoupletFileError(f"slot {current!r} has no variants")
            slots.append(Slot(current, tuple(variants)))

    for n, raw in enumerate(text.splitlines(), start=1):
        row = raw.strip()
        if not row or row.startswith("#"):
            continue
        if row.startswith("@"):
            close()
            current = row[1:].strip()
            variants = []
            if not current or " " in current:
                raise CoupletFileError(f"line {n}: a slot id is one word after '@'")
            if current in seen:
                raise CoupletFileError(f"line {n}: slot {current!r} appears twice")
            seen.add(current)
            continue
        if current is None:
            raise CoupletFileError(f"line {n}: a variant before any '@ slot-id' row")
        parts = [p.strip() for p in row.split("|")]
        if len(parts) != 2 or not all(parts):
            raise CoupletFileError(f"line {n}: a variant is two verse lines joined by ' | '")
        variants.append((parts[0], parts[1]))
    close()
    if not slots:
        raise CoupletFileError("no slots: start a block with '@ slot-id'")
    return slots


def check_variant(
    slot: str,
    index: int,
    pair: tuple[str, str],
    profile: validation.CorpusProfile,
    lexicon: Lexicon | None = None,
) -> dict[str, Any]:
    """Check one couplet; ``fails`` is empty when it passes every gate."""
    lines = [
        {"ref": f"{slot}.{index}.{side}", "text": text}
        for side, text in zip("ab", pair, strict=True)
    ]
    passage = [CorpusLine(x["ref"], x["text"]) for x in lines]
    report = validation.validate_passage(passage, profile, lexicon, "committed corpus")
    failures = line_failures(lines, report, profile)
    for v in report["verbatim_corpus_lines"]:
        text = next(x["text"] for x in lines if x["ref"] == v["ref"])
        entry = next((f for f in failures if f["ref"] == v["ref"]), None)
        reason = {"criterion": "verbatim", "reason": f"identical to corpus line {v['corpus_ref']}"}
        if entry is None:
            failures.append({"ref": v["ref"], "text": text, "fails": [reason]})
        else:
            entry["fails"].append(reason)
    failures.sort(key=lambda f: f["ref"])
    return {
        "variant": index,
        "lines": [pair[0], pair[1]],
        "passes": not failures,
        "failures": failures,
    }


def check_slots(
    slots: list[Slot], profile: validation.CorpusProfile, lexicon: Lexicon | None = None
) -> dict[str, Any]:
    """Check every variant of every slot; ``chosen`` is the first passing variant, or None."""
    out = []
    for slot in slots:
        results = [
            check_variant(slot.id, i, pair, profile, lexicon)
            for i, pair in enumerate(slot.variants, start=1)
        ]
        chosen = next((r["variant"] for r in results if r["passes"]), None)
        out.append({"slot": slot.id, "chosen": chosen, "variants": results})
    return {
        "schema": SCHEMA,
        "slots": out,
        "summary": {
            "slots": len(out),
            "resolved": sum(s["chosen"] is not None for s in out),
            "unresolved": [s["slot"] for s in out if s["chosen"] is None],
        },
    }


def rhyme_partners(profile: validation.CorpusProfile, word: str) -> list[str]:
    """The forms the corpus rhymes with ``word`` in a couplet or stanza pair, sorted."""
    key = validation.words(word)
    if len(key) != 1:
        raise CoupletFileError(f"{word!r} is not one word")
    target = key[0]
    return sorted(
        next(iter(pair - {target}), target) for pair in profile.rhyme_pairs if target in pair
    )


def format_text(result: dict[str, Any]) -> str:
    """A plain-text report: each variant with its failures, then the chosen couplets."""
    out: list[str] = []
    for slot in result["slots"]:
        out.append(f"== {slot['slot']}")
        for v in slot["variants"]:
            out.append(f"  variant {v['variant']}: {'PASS' if v['passes'] else 'FAIL'}")
            out.append(f"    {v['lines'][0]}")
            out.append(f"    {v['lines'][1]}")
            for f in v["failures"]:
                for r in f["fails"]:
                    out.append(f"    ! {f['ref']} {r['criterion']}: {r['reason']}")
        chosen = slot["chosen"]
        out.append(f"  chosen: {'none' if chosen is None else f'variant {chosen}'}")
    s = result["summary"]
    out.append("")
    out.append(f"{s['resolved']}/{s['slots']} slots have a passing variant")
    if s["unresolved"]:
        out.append("unresolved: " + ", ".join(s["unresolved"]))
    return "\n".join(out) + "\n"


def format_chosen(result: dict[str, Any]) -> str:
    """The first passing variant of each resolved slot, as ``slot | line | line`` rows."""
    rows = []
    for slot in result["slots"]:
        if slot["chosen"] is not None:
            a, b = slot["variants"][slot["chosen"] - 1]["lines"]
            rows.append(f"{slot['slot']}{SEPARATOR}{a}{SEPARATOR}{b}")
    return "\n".join(rows) + ("\n" if rows else "")


def dumps(result: dict[str, Any]) -> str:
    """Serialise a result deterministically."""
    return json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
