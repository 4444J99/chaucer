"""How rhyme royal and the short poems' forms differ from the couplets: a profile by form.

The metrical profile (:mod:`chaucer.metrics`) measures each text of the Canterbury Tales. This
module takes the same measurements with *one work's lines in one verse form* as the unit, so the
forms can be set side by side: the Tales' heroic couplets, the Tales' rhyme royal (the Man of Law,
the Clerk, the Prioress, the Prologue to Sir Thopas, the Second Nun), Troilus and Criseyde Book I
(all rhyme royal), the short poems in rhyme royal, the eight-line ballade stanza ababbcbc in the
Tales (the Monk) and in the short poems, the short poems' other lyric stanzas (Fortune, Merciles
Beaute, Venus, Purse, the Proverbs), the Clerk's sixain envoy and Sir Thopas's tail-rhyme.

Every group's counts pool its lines from every text (see :func:`chaucer.metrics.build_groups`);
each report must match its text. The baseline is the Tales' couplets: for every group and metric
the page gives the difference from the couplets in percentage points and whether the two 95%
Wilson intervals overlap. Overlapping intervals do not show that two forms are alike, and
separate ones are a descriptive flag, not a test corrected for the many comparisons made.
Measurements only: nothing here says why a form differs.
"""

from __future__ import annotations

import html
import json
from typing import Any

from .corpus import CorpusLine
from .metrics import KEYS, LIMITS, METRICS, PROPORTIONS, build_groups, render_html
from .middle_english.lexicon import Lexicon

SCHEMA = "chaucer.form-profile/1"
BASELINE = "tales:heroic_couplet"

# text id -> work; any other text is the Canterbury Tales
WORKS = {"tc1": "troilus", "short": "short"}
WORK_LABELS = {
    "tales": "Canterbury Tales",
    "troilus": "Troilus and Criseyde, Book I",
    "short": "Short poems",
}
FORM_LABELS = {
    "heroic_couplet": "heroic couplets",
    "rhyme_royal": "rhyme royal (ababbcc)",
    "monk_stanza": "eight-line ballade stanza (ababbcbc)",
    "lyric": "other lyric stanzas (ballade envoys, roundels, quatrains)",
    "sixain": "sixain (ababcb)",
    "tail_rhyme": "tail-rhyme",
}
ORDER = [
    "tales:heroic_couplet",
    "tales:rhyme_royal",
    "troilus:rhyme_royal",
    "short:rhyme_royal",
    "tales:monk_stanza",
    "short:monk_stanza",
    "short:lyric",
    "tales:sixain",
    "tales:tail_rhyme",
]
GROUP_LIMITS = [
    *LIMITS[:6],
    "A unit here is one work's lines in one form, pooled across the texts that have them: the "
    "Tales' rhyme royal pools five tales, the short poems' groups pool several poems each, and "
    "a text's couplet links count with the couplets.",
    "Rhyme-word repetition is counted within each text and then pooled; the windowed rate runs "
    "over the group's rhyme words in file order, so a window can span two texts.",
    "Groups differ greatly in size (the Clerk's 36-line sixain envoy against 13,000 couplet "
    "lines): read a small group's figure with its 95% interval.",
    "The lyric stanzas are varied (ballade envoys, three roundels whose refrains repeat their "
    "own lines, two tetrameter quatrains): their pooled figures describe a mixture. Refrain "
    "lines count every time Skeat prints them, so a roundel's rhyme words recur within it.",
    "Tail-rhyme lines and the Proverbs' tetrameter are not diagnosed for headless or "
    "broken-backed lines.",
    "Overlapping 95% intervals do not show two forms alike, and separate ones are a flag, not a "
    "significance test corrected for the many comparisons on the page.",
]


class FormsError(ValueError):
    """Raised for unusable input."""


def work_of(text_id: str) -> str:
    """The work a text belongs to: ``troilus``, ``short`` or ``tales``."""
    return WORKS.get(text_id, "tales")


def group_of(text_id: str, line: CorpusLine) -> str:
    """The group of one verse line: ``work:form``."""
    return f"{work_of(text_id)}:{line.form}"


def label(group: str) -> str:
    """A group's title, such as ``Short poems: rhyme royal (ababbcc)``."""
    work, form = group.split(":", 1)
    return f"{WORK_LABELS[work]}: {FORM_LABELS[form]}"


def _overlap(a: list[float] | None, b: list[float] | None) -> bool | None:
    if not a or not b:
        return None
    return a[0] <= b[1] and b[0] <= a[1]


def build(
    texts: list[tuple[str, list[CorpusLine], dict[str, Any], bytes]],
    lexicon: Lexicon | None = None,
) -> dict[str, Any]:
    """The profile by form over ``texts`` (as for :func:`chaucer.metrics.build`), with every
    group's difference from the couplets."""
    present = {group_of(tid, ln) for tid, lines, _, _ in texts for ln in lines}
    order = [g for g in ORDER if g in present]
    unknown = sorted(present - set(ORDER))
    if unknown:
        raise FormsError(f"no group for {unknown}")
    if BASELINE not in order:
        raise FormsError("the Tales' couplets, the baseline, are not among the texts")
    profile = build_groups(texts, group_of, order, list(GROUP_LIMITS), lexicon)
    base = profile["by_text"][BASELINE]["metrics"]
    for gid in order:
        g = profile["by_text"][gid]
        g["title"] = label(gid)
        vs: dict[str, Any] = {}
        for key in KEYS:
            v, b = g["metrics"][key]["value"], base[key]["value"]
            entry: dict[str, Any] = {
                "minus_couplets": None if v is None or b is None else round(v - b, 4)
            }
            if key in PROPORTIONS:
                entry["intervals_overlap"] = _overlap(g["metrics"][key]["ci95"], base[key]["ci95"])
            vs[key] = entry
        g["vs_couplets"] = vs
    profile["schema"] = SCHEMA
    profile["baseline"] = BASELINE
    profile["groups"] = profile.pop("texts")
    profile["by_group"] = profile.pop("by_text")
    profile["method"]["vs_couplets"] = (
        "minus_couplets: the group's value less the Tales' couplets' value; intervals_overlap: "
        "whether the two 95% Wilson intervals overlap"
    )
    return profile


def dumps(profile: dict[str, Any]) -> str:
    """Deterministic JSON."""
    return json.dumps(profile, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def _pct(v: float | None) -> str:
    return "n/a" if v is None else f"{100 * v:.2f}%"


def _pts(v: float | None) -> str:
    return "n/a" if v is None else f"{100 * v:+.2f}"


def _diff_cell(entry: dict[str, Any]) -> str:
    mark = "" if entry.get("intervals_overlap") in (True, None) else " †"
    return _pts(entry["minus_couplets"]) + mark


def render_markdown(profile: dict[str, Any]) -> str:
    """The comparison as Markdown: each group's values, then its differences from the couplets."""
    labels = {m.key: m.label for m in METRICS}
    groups = profile["groups"]
    out = [
        "# How the forms differ: the metrical profile by form",
        "",
        "Generated by `chaucer compare-forms`; do not edit by hand. The same measurements as the "
        "metrical profile (`corpus/metre/`), with one work's lines in one verse form as the unit: "
        "the Canterbury Tales by form, Troilus and Criseyde Book I, and the short poems by form. "
        "Definitions and limits are in `forms_profile.json` (`method`) and "
        "`docs/metrical-profile-methods.md`. Measurements only: nothing here says why a form "
        "differs.",
        "",
        "## Values",
        "",
        "| Group | Lines | " + " | ".join(labels[k] for k in KEYS) + " |",
        "|-------|------:|" + "------:|" * len(KEYS),
    ]
    for gid in groups:
        g = profile["by_group"][gid]
        out.append(
            f"| {g['title']} | {g['verse_lines']} | "
            + " | ".join(_pct(g["metrics"][k]["value"]) for k in KEYS)
            + " |"
        )
    c = profile["corpus"]
    out.append(
        f"| **All** | {c['verse_lines']} | "
        + " | ".join(_pct(c["metrics"][k]["value"]) for k in KEYS)
        + " |"
    )
    out += [
        "",
        "## Difference from the Tales' couplets",
        "",
        "Percentage points (the group less the couplets). † marks a difference whose two 95% "
        "Wilson intervals do not overlap: a descriptive flag, not a significance test.",
        "",
        "| Group | Lines | " + " | ".join(labels[k] for k in KEYS) + " |",
        "|-------|------:|" + "------:|" * len(KEYS),
    ]
    for gid in groups:
        if gid == profile["baseline"]:
            continue
        g = profile["by_group"][gid]
        out.append(
            f"| {g['title']} | {g['verse_lines']} | "
            + " | ".join(_diff_cell(g["vs_couplets"][k]) for k in KEYS)
            + " |"
        )
    out += ["", "## Limits", ""]
    out += [f"- {limit}" for limit in profile["method"]["limits"]]
    return "\n".join(out) + "\n"


def render(profile: dict[str, Any]) -> str:
    """Self-contained HTML page (the metrical-profile page, by form, with the couplet table)."""
    esc = html.escape
    labels = {m.key: m.label for m in METRICS}
    rows = []
    for gid in profile["groups"]:
        if gid == profile["baseline"]:
            continue
        g = profile["by_group"][gid]
        cells = "".join(f"<td class=n>{esc(_diff_cell(g['vs_couplets'][k]))}</td>" for k in KEYS)
        rows.append(
            f"<tr><td>{esc(g['title'])}</td><td class=n>{g['verse_lines']}</td>{cells}</tr>"
        )
    extra = "\n".join(
        [
            "<h2>Difference from the Tales' couplets</h2>",
            '<p class="muted">Percentage points, the group less the couplets. † marks a '
            "difference whose two 95% Wilson intervals do not overlap: a descriptive flag, not a "
            "significance test.</p>",
            '<div class="scroll"><table><thead><tr><th>Group</th><th>Verse lines</th>',
            *(f"<th>{esc(labels[k])}</th>" for k in KEYS),
            "</tr></thead><tbody>",
            *rows,
            "</tbody></table></div>",
        ]
    )
    shaped = dict(profile, texts=profile["groups"], by_text=profile["by_group"])
    titles = {gid: profile["by_group"][gid]["title"] for gid in profile["groups"]}
    intro = (
        "The same measurements as the metrical profile, with one work's lines in one verse form "
        "as the unit: the <i>Canterbury Tales</i> by form, <i>Troilus and Criseyde</i> Book I, "
        f"and the short poems by form ({profile['corpus']['verse_lines']} verse lines in all). "
        "Each group pools its lines from every text; the z-scores compare the groups with each "
        'other. Measurements only: each is defined under <a href="#methods">Methods</a> with '
        "its limits."
    )
    return render_html(shaped, titles, title="Metrical profile by form", intro=intro, extra=extra)
