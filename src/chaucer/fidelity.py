"""Reviewed, literal renderings of individual analogue beats.

The registry is deliberately conservative: matching a label or keywords does not prove that
verse tells a story. Only the literal passage reviewed with a particular beat is accepted.
Adding a passage requires checking it against the cited analogue and all the usual verse gates.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ReviewedBeat:
    analogue: str
    beat: int  # one-based position in the adaptation, excluding the prologue
    gloss: str
    form: str
    lines: tuple[str, ...]
    source: str


# The opening of the Life of St Eustace, Golden Legend, Caxton translation, vol. 6.
# These are only the first two beats; the remaining beats have no reviewed passages yet.
# They are not enough to permit the composer to output an Eustace draft.
REVIEWED = (
    ReviewedBeat(
        analogue="golden-legend-eustace",
        beat=1,
        gloss="A Roman captain lives in honour.",
        form="rhyme_royal",
        lines=(
            "At Rome a knyght was maister of the host",
            "He fedde the poore men of his good",
            "He was ful kind and merciful to most",
            "His wyf and bothe sones with hym stood",
            "And mercy was the werk he understood",
            "A myghty hert he folwed forth that day",
            "And fro his knyghtes rode he on his way",
        ),
        source="https://sourcebooks.web.fordham.edu/basis/goldenlegend/GoldenLegend-Volume6.asp",
    ),
    ReviewedBeat(
        analogue="golden-legend-eustace",
        beat=2,
        gloss="He is just and merciful, though not yet a Christian.",
        form="rhyme_royal",
        lines=(
            "He was a paynym, yet he yaf almesse",
            "His wyf and sones held the same old lay",
            "To poore folk he shewed gentilnesse",
            "He had nat yit yfound the Cristen way",
            "And mercy wrought he after his noblesse",
            "His almesse was a ful goodly deed",
            "And helped hem that stood in greetest need",
        ),
        source="https://sourcebooks.web.fordham.edu/basis/goldenlegend/GoldenLegend-Volume6.asp",
    ),
)


def reviewed_passage(analogue: str, beat: int, gloss: str, form: str) -> ReviewedBeat | None:
    """Return the exact reviewed passage; a changed beat cannot inherit an old approval."""
    return next(
        (
            r
            for r in REVIEWED
            if (r.analogue, r.beat, r.gloss, r.form) == (analogue, beat, gloss, form)
        ),
        None,
    )


def tells_beat(analogue: str, beat: int, gloss: str, form: str, lines: tuple[str, ...]) -> bool:
    """Check the actual text, not a draft's assertion about what its lines mean."""
    reviewed = reviewed_passage(analogue, beat, gloss, form)
    return reviewed is not None and lines == reviewed.lines


def check_draft(plan: dict, lines: list[dict]) -> None:
    """Refuse missing, altered or unreviewed narrative passages in a composed draft."""
    for beat in plan["beats"]:
        if beat["function"] in {"prologue", "moral", "close"}:
            continue
        actual = tuple(line["text"] for line in lines if line["beat"] == beat["n"])
        if not tells_beat(
            plan["analogue"], beat["n"] - 1, beat["gloss"], plan["verse_form"], actual
        ):
            raise ValueError(f"draft does not tell beat {beat['n']}: {beat['gloss']}")
