"""Reconstruction scoreboard: every reconstructed line in the repository, re-scored on one page.

Every reconstruction in the repository is a modern **machine reconstruction**: text written by
a machine for this project, not by Geoffrey Chaucer and not by the project owner. The
scoreboard finds every reconstruction file under ``corpus/reconstructions/`` (the sample, the
daily runs and the full-length tales: every ``*.txt``) and re-runs the validation instrument on
each, as written, with one corpus for all:

* :func:`chaucer.reconstruct.check_reconstruction` (label, provenance, sources, no verbatim
  General Prologue line, scansion); a file it refuses has every line failing as ``refused``;
* a verbatim check against every committed corpus text (``verbatim``);
* :func:`chaucer.validation.validate_passage` against the whole committed corpus (the 25
  Canterbury texts), with the line-level failures of :func:`chaucer.fulltale.line_failures`
  (``metre``, ``final_e``, ``rhyme``, ``vocabulary``, ``line_length``, ``stress``).

A line *passes* when it fails none of these. Per pilgrim the page gives the lines in all, the
lines passing, and the lines failing for each named reason (a line failing for two reasons is
counted under both), then the ten weakest lines with their reasons: most reasons first, then
the order of the files and lines. None of the reasons measures quality or authorship.

``chaucer scoreboard -o docs/RECONSTRUCTION_SCOREBOARD.md`` regenerates the page; the same
files, data and corpus give the same bytes, and a test checks the committed page.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import compose, orders, reader, reconstruct, validation
from .corpus import CorpusError, CorpusLine, parse_corpus
from .fulltale import CRITERIA_ORDER, line_failures
from .middle_english import Lexicon

SCHEMA = "chaucer.reconstruction-scoreboard/1"
DEFAULT_OUTPUT = "docs/RECONSTRUCTION_SCOREBOARD.md"
RECONSTRUCTIONS = Path("corpus") / "reconstructions"
REASONS = ("refused", "verbatim", *CRITERIA_ORDER)
WEAKEST = 10
MODERN = "modern machine reconstruction"
DEFINITIONS = {
    "refused": "check-reconstruction refuses the file (label, provenance, sources or a copied "
    "General Prologue line); every line of it is counted here",
    "verbatim": "the line copies a line of a committed corpus text",
    "metre": "the final -e validator rejects the line",
    "final_e": "a word is spelt with or without -e where the corpus has only the other spelling",
    "rhyme": "its couplet is not a rhyme pair anywhere in the corpus, or the transcriber's IPA "
    "does not rhyme the two words",
    "vocabulary": "it uses a word form the corpus never uses",
    "line_length": "its word count is outside the corpus mean plus or minus two standard "
    "deviations",
    "stress": "it has nine to eleven syllables and its word stress (the transcriber's, "
    "monosyllables free) fits no allowed template: iambic, initial inversion, headless, "
    "broken-backed, feminine ending",
}


@dataclass(frozen=True)
class Context:
    """What every file is scored against: the reconstruction data, the ledger and the corpus."""

    catalogue: orders.TaleOrderCatalogue
    data: reconstruct.ReconstructionData
    extra_sources: dict[str, str]
    ledger: reconstruct.Ledger
    gp_lines: list[CorpusLine]
    known: dict[str, str]
    profile: validation.CorpusProfile
    texts: tuple[str, ...]
    lexicon: Lexicon | None


def load_context(corpus_dir: Path, lexicon: Lexicon | None = None) -> Context:
    """Load the packaged data and the committed corpus texts once for every file."""
    catalogue = orders.load_catalogue()
    data = reconstruct.load_data(catalogue)
    comp = compose.load_composition(catalogue, data)
    ledger = reconstruct.build_ledger(catalogue, data, "four-tales", "portraits", None)
    corpus = {
        stem: parse_corpus((corpus_dir / f"{stem}.txt").read_bytes(), stem) for stem in reader.STEMS
    }
    all_lines = [line for stem in sorted(corpus) for line in corpus[stem]]
    known: dict[str, str] = {}
    for stem in sorted(corpus):
        for line in corpus[stem]:
            known.setdefault(reconstruct._normalise(line.text), f"{stem}:{line.ref}")
    return Context(
        catalogue=catalogue,
        data=data,
        extra_sources=compose.analogue_sources(comp),
        ledger=ledger,
        gp_lines=corpus["chaucer_gp_skeat"],
        known=known,
        profile=validation.profile_corpus(all_lines, lexicon),
        texts=tuple(sorted(corpus)),
        lexicon=lexicon,
    )


def find_files(root: Path) -> list[Path]:
    """Every reconstruction file under ``corpus/reconstructions/``, in path order."""
    base = root / RECONSTRUCTIONS
    return sorted(base.rglob("*.txt"), key=lambda p: p.relative_to(base).as_posix())


def _teller(ctx: Context, slot_id: str) -> tuple[str, str]:
    for slot in ctx.ledger.slots:
        if slot.id == slot_id:
            return slot.teller.key, slot.teller.name
    key = slot_id.split(".", 1)[0] or "unknown"
    return key, key


def _lenient_header(text: str) -> tuple[dict[str, str], str]:
    """The header and body of a file whose header :func:`reconstruct._parse_header` refuses
    (an ``author`` row, a key given twice): every header-shaped row is taken out of the body,
    the first value of a key is kept, and the body keeps its row numbers."""
    header: dict[str, str] = {}
    body: list[str] = []
    in_header = True
    for row in text.splitlines():
        stripped = row.strip()
        if stripped.startswith("#"):
            key, sep, value = stripped.lstrip("#").partition(":")
            key = key.strip().lower()
            if sep and key in reconstruct.FORBIDDEN_HEADER_KEYS:
                body.append("")
                continue
            if in_header and sep and key in reconstruct.HEADER_KEYS:
                header.setdefault(key, value.strip())
                body.append("")
                continue
        elif stripped:
            in_header = False
        body.append(row)
    return header, "\n".join(body)


def score_file(text: str, path: str, ctx: Context) -> dict[str, Any]:
    """Re-score one reconstruction file as written: the check, then every line's failures.

    A file whose header is refused (an ``author`` row, a key given twice) is scored with every
    line failing ``refused``, not dropped."""
    refusal = None
    try:
        header, body = reconstruct._parse_header(text) if text else ({}, "")
    except reconstruct.ReconstructionError as exc:
        refusal = str(exc)
        header, body = _lenient_header(text)
    check = None
    try:
        check = reconstruct.check_reconstruction(
            text, ctx.catalogue, ctx.data, ctx.gp_lines, ctx.lexicon, ctx.extra_sources
        )
    except reconstruct.ReconstructionError as exc:
        refusal = refusal or str(exc)
    try:
        verse = parse_corpus(body.encode("utf-8"), "reconstruction")
    except CorpusError as exc:
        refusal = refusal or str(exc)
        verse = []
    key, name = _teller(ctx, header.get("slot", ""))
    lines = [{"ref": v.ref, "text": v.text} for v in verse]
    reasons: dict[str, list[dict[str, str]]] = {x["ref"]: [] for x in lines}
    if refusal is not None:
        for x in lines:
            reasons[x["ref"]].append({"criterion": "refused", "reason": refusal})
    for x in lines:
        if (where := ctx.known.get(reconstruct._normalise(x["text"]))) is not None:
            reasons[x["ref"]].append({"criterion": "verbatim", "reason": f"copies {where}"})
    if lines:
        # the parsed lines keep their declared form, stanza, scheme and feet
        report = validation.validate_passage(verse, ctx.profile, ctx.lexicon)
        for f in line_failures(lines, report, ctx.profile):
            reasons[f["ref"]].extend(f["fails"])
    meter = check["summary"] if check else None
    return {
        "path": path,
        "slot": header.get("slot") or None,
        "pilgrim": key,
        "teller": name,
        "generator": header.get("generator") or None,
        "refused": refusal,
        "check_meter": meter,
        "lines": [
            {
                "ref": x["ref"],
                "text": x["text"],
                "label": MODERN,
                "fails": reasons[x["ref"]],
            }
            for x in lines
        ],
    }


def _counts(lines: list[dict[str, Any]]) -> dict[str, Any]:
    failing = dict.fromkeys(REASONS, 0)
    for x in lines:
        for c in {r["criterion"] for r in x["fails"]}:
            failing[c] += 1
    passing = sum(1 for x in lines if not x["fails"])
    return {
        "lines": len(lines),
        "passing": passing,
        "failing": len(lines) - passing,
        "pass_rate": round(passing / len(lines), 4) if lines else None,
        "failing_by_reason": failing,
    }


def weakest(files: list[dict[str, Any]], n: int = WEAKEST) -> list[dict[str, Any]]:
    """The ``n`` failing lines with the most distinct reasons, then in file and line order."""
    rows = []
    for fi, f in enumerate(files):
        for li, x in enumerate(f["lines"]):
            if x["fails"]:
                distinct = len({r["criterion"] for r in x["fails"]})
                rows.append(((-distinct, -len(x["fails"]), fi, li), f, x))
    rows.sort(key=lambda r: r[0])
    return [
        {
            "path": f["path"],
            "pilgrim": f["pilgrim"],
            "teller": f["teller"],
            "ref": x["ref"],
            "text": x["text"],
            "label": MODERN,
            "fails": x["fails"],
        }
        for _, f, x in rows[:n]
    ]


def build(root: Path, ctx: Context) -> dict[str, Any]:
    """Score every reconstruction file under ``root`` and total the lines per pilgrim."""
    files = []
    for p in find_files(root):
        rel = p.relative_to(root).as_posix()
        files.append(score_file(p.read_text("utf-8"), rel, ctx))
    pilgrims: dict[str, dict[str, Any]] = {}
    for f in files:
        entry = pilgrims.setdefault(f["pilgrim"], {"teller": f["teller"], "files": [], "rows": []})
        entry["files"].append(f["path"])
        entry["rows"].extend(f["lines"])
    by_pilgrim = [
        {"pilgrim": k, "teller": v["teller"], "files": v["files"], **_counts(v["rows"])}
        for k, v in sorted(pilgrims.items())
    ]
    every = [x for f in files for x in f["lines"]]
    return {
        "schema": SCHEMA,
        "label": ctx.data.label,
        "notice": ctx.data.label_notice,
        "corpus": {
            "texts": list(ctx.texts),
            "lines": len(ctx.profile.lines),
            "stress_fit_rate": ctx.profile.stress["fit_rate"],
        },
        "definitions": {r: DEFINITIONS[r] for r in REASONS},
        "totals": {"files": len(files), **_counts(every)},
        "pilgrims": by_pilgrim,
        "files": [
            {k: v for k, v in f.items() if k != "lines"} | _counts(f["lines"]) for f in files
        ],
        "weakest": weakest(files),
        "lines": files,
    }


# --------------------------------------------------------------------------- output


def dumps(board: dict[str, Any]) -> str:
    return json.dumps(board, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def _rate(rate: float | None) -> str:
    return "-" if rate is None else f"{rate:.2%}"


def render_markdown(board: dict[str, Any]) -> str:
    """The scoreboard as one Markdown page."""
    t = board["totals"]
    head = "| " + " | ".join(f"`{r}`" for r in REASONS) + " |"
    out = [
        "# Reconstruction scoreboard",
        "",
        f"**Every line counted or quoted on this page is a {MODERN}**: modern text written by a "
        "machine for this project. It is not by Geoffrey Chaucer and it is not the project "
        "owner's writing.",
        "",
        "Generated by `chaucer scoreboard -o docs/RECONSTRUCTION_SCOREBOARD.md` from every "
        "reconstruction file under `corpus/reconstructions/`; a test fails when this page differs "
        "from a fresh render. Each file is re-scored as written with `check-reconstruction` and "
        f"with `validate-passage` against the {len(board['corpus']['texts'])} committed "
        f"Canterbury texts ({board['corpus']['lines']:,} verse lines). A line passes when it "
        "fails no reason below; a line failing for two reasons is counted under both. None of "
        "the reasons measures quality or authorship: the validator counts syllables and final "
        "-e, and the stress check uses the transcriber's heuristic word stress "
        f"(Chaucer's own aligned lines fit {_rate(board['corpus']['stress_fit_rate'])}).",
        "",
        f"**{t['files']} files, {t['lines']} {MODERN} lines: {t['passing']} pass, "
        f"{t['failing']} fail ({_rate(t['pass_rate'])} pass).**",
        "",
        "## By pilgrim",
        "",
        "| Pilgrim | Files | Lines | Passing | Failing | Pass rate " + head,
        "|---|---:|---:|---:|---:|---:|" + "---:|" * len(REASONS),
    ]
    for p in [*board["pilgrims"], {**t, "teller": "**All**", "files": [None] * t["files"]}]:
        cells = [
            p["teller"],
            str(len(p["files"])),
            str(p["lines"]),
            str(p["passing"]),
            str(p["failing"]),
            _rate(p["pass_rate"]),
            *(str(p["failing_by_reason"][r]) for r in REASONS),
        ]
        out.append("| " + " | ".join(cells) + " |")
    out += [
        "",
        "## By file",
        "",
        "| File | Slot | Pilgrim | Lines | Passing | Failing | Refused |",
        "|---|---|---|---:|---:|---:|---|",
    ]
    for f in board["files"]:
        out.append(
            f"| `{f['path']}` | `{f['slot'] or '-'}` | {f['teller']} | {f['lines']} | "
            f"{f['passing']} | {f['failing']} | {_cell(f['refused'] or 'no')} |"
        )
    n = len(board["weakest"])
    out += [
        "",
        f"## The {n} weakest lines",
        "",
        "Failing lines with the most distinct reasons, then in file and line order. Each is "
        f"a {MODERN}, quoted as written.",
        "",
        "| # | File | Line | Pilgrim | Text | Reasons |",
        "|---:|---|---|---|---|---|",
    ]
    for i, w in enumerate(board["weakest"], start=1):
        why = "; ".join(f"`{r['criterion']}`: {r['reason']}" for r in w["fails"])
        out.append(
            f"| {i} | `{w['path']}` | {w['ref']} | {w['teller']} | "
            f"[{MODERN}] {_cell(w['text'])} | {_cell(why)} |"
        )
    out += ["", "## Reasons", "", "| Reason | A line fails when |", "|---|---|"]
    for r, d in board["definitions"].items():
        out.append(f"| `{r}` | {d} |")
    out.append("")
    return "\n".join(out)


def format_text(board: dict[str, Any]) -> str:
    """A terminal summary: totals and the per-pilgrim lines."""
    t = board["totals"]
    out = [
        f"{MODERN}: {t['files']} files, {t['lines']} lines, {t['passing']} pass, "
        f"{t['failing']} fail ({_rate(t['pass_rate'])})"
    ]
    for p in board["pilgrims"]:
        reasons = ", ".join(f"{r} {p['failing_by_reason'][r]}" for r in REASONS)
        out.append(
            f"  {p['teller']}: {p['lines']} lines, {p['passing']} pass, {p['failing']} fail "
            f"({reasons})"
        )
    return "\n".join(out) + "\n"
