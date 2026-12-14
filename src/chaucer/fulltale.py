"""A full-length machine reconstruction: evidence, plan, a tale of 200+ lines, scansion, scores.

The daily composer (:mod:`chaucer.compose`) fills one template couplet per beat, so its drafts
are about twenty lines. This module makes one complete tale for a pilgrim who tells none, from
``data/full_tales.json``: a sequence of episodes after the pilgrim's public-domain analogues,
each a run of heroic couplets written for this project by a machine. Nothing in it is
Chaucer's text or the project owner's writing, and every file says so.

:func:`build` runs the same instruments as every other reconstruction, on the text as written:

1. **Evidence.** The composer's dossier for the slot (portrait, traits, mentions, links,
   analogues), what ``sources_analogues.json`` quotes about the pilgrim, and the comparison
   that chose him: each pilgrim with no tale, with the length of their own portrait, how many
   General Prologue details the sources data quotes, and how many link quotations.
2. **Plan.** The episodes, each with its function, a gloss, and its sources (analogue ids and
   General Prologue refs).
3. **Draft.** Each line is the first of its ``[a|b]`` readings that passes the final -e
   validator and copies no line of any committed corpus text; a line with no scanning reading
   keeps its first reading and is reported as failing. The draft is written as a
   reconstruction file (the required header, then every couplet under a
   ``[machine reconstruction]`` episode row).
4. **Check and score.** :func:`chaucer.reconstruct.check_reconstruction` (label, provenance,
   sources, no verbatim General Prologue line, scansion per line), a verbatim check against
   every committed corpus text, and :func:`chaucer.validation.validate_passage` against the
   whole committed corpus (metre, final -e, rhyme, vocabulary, line length, stress; no
   combined score).
5. **Failures.** Every line that fails a criterion, with the criterion and the reason.

Line-level failures are defined from the passage report: ``metre`` (the validator rejects the
line), ``final_e`` (a word spelt with or without -e where the corpus only has the other
spelling), ``rhyme`` (the couplet's rhyme pair is not a rhyme pair anywhere in the corpus, or
the transcriber's IPA does not make the two words rhyme), ``vocabulary`` (a word form the corpus
never uses), ``line_length`` (more or fewer words than the corpus mean plus or minus two
standard deviations) and ``stress`` (a line of nine to eleven syllables whose word stress fits no
allowed template: see :mod:`chaucer.stress`). None of these measures quality or authorship.

The same data, corpus and lexicon give the same folder byte for byte (:func:`write_folder`).
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import hashlib
import html
import json
import re
import statistics
from collections import Counter
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

from . import validation
from .compose import (
    ANALOGUE_PREFIX,
    CompositionData,
    CompositionError,
    _choices,
    _normalise,
    _scan,
    _tidy,
    analogue_sources,
    dossier,
    render_file,
)
from .corpus import CorpusLine
from .middle_english import Lexicon, scan_line, validate
from .orders import TaleOrderCatalogue
from .reconstruct import (
    Ledger,
    ReconstructionData,
    check_reconstruction,
    portrait_lines,
    verify_against_corpus,
)
from .sources import SourcesData

SCHEMA = "chaucer.full-tale/1"
RESULT_SCHEMA = "chaucer.full-reconstruction/1"
MIN_LINES = 200
#: Lines of one tale that may share every word but the last (the committed tales reach two).
MAX_LINES_PER_OPENING = 2
DRAFT_FILE = "draft.txt"
EVIDENCE_FILE = "evidence.json"
PLAN_FILE = "plan.json"
SCANSION_FILE = "scansion.json"
VALIDATION_FILE = "validation.json"
FAILURES_FILE = "failures.json"
PAGE_FILE = "index.html"
README_FILE = "README.md"
CRITERIA_ORDER = ("metre", "final_e", "rhyme", "vocabulary", "line_length", "stress")
_REF = re.compile(r"^GP\.\d+[a-z]?(?:-GP\.\d+[a-z]?)?$")
_FOLDER = re.compile(r"^\d{4}-\d{2}-\d{2}(?:-[a-z0-9]+(?:-[a-z0-9]+)*)?$")


class FullTaleError(CompositionError):
    """Raised for invalid full-tale data or a tale that cannot be built."""


@dataclass(frozen=True)
class Episode:
    id: str
    function: str
    gloss: str
    sources: tuple[str, ...]
    couplets: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class FullTale:
    id: str
    slot: str
    pilgrim: str
    title: str
    made_on: str
    analogue: str
    genre: str
    choice: str
    episodes: tuple[Episode, ...]
    folder: str = ""
    #: Where in its analogue this tale's story stands, and what about that was not checked, for
    #: an analogue whose composition record covers more than the one story (both or neither).
    locator: str = ""
    uncertain: tuple[str, ...] = ()


@dataclass(frozen=True)
class FullTaleData:
    generator_name: str
    tales: dict[str, FullTale]
    sha256: str


# --------------------------------------------------------------------------- loading


def _s(obj: Any, key: str, where: str) -> str:
    value = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise FullTaleError(f"{where}.{key} must be a non-empty string")
    return value


def _list(obj: Any, key: str, where: str) -> list[Any]:
    value = obj.get(key) if isinstance(obj, dict) else None
    if not isinstance(value, list) or not value:
        raise FullTaleError(f"{where}.{key} must be a non-empty array")
    return value


def _couplet_key(couplet: tuple[str, str]) -> tuple[str, str]:
    """A couplet's words alone, so that a change of case or punctuation hides no copy."""
    first, second = (" ".join(re.findall(r"\w+", line.casefold())) for line in couplet)
    return first, second


def _opening_key(line: str) -> str:
    """A line's words but the last, so that swapping the rhyme word hides no repeat."""
    words = re.findall(r"\w+", line.casefold())
    return " ".join(words[:-1] or words)


def validate_full_tales(raw: Any, comp: CompositionData, text: str = "") -> FullTaleData:
    """Validate ``full_tales.json`` against itself and the composition data."""
    if not isinstance(raw, dict) or raw.get("schema") != SCHEMA:
        raise FullTaleError(f"schema must be {SCHEMA!r}")
    tales: dict[str, FullTale] = {}
    seen_couplets: dict[tuple[str, str], str] = {}
    for n, t in enumerate(_list(raw, "tales", "data")):
        where = f"tales[{n}]"
        episodes = []
        for k, e in enumerate(_list(t, "episodes", where)):
            ew = f"{where}.episodes[{k}]"
            sources = tuple(_list(e, "sources", ew))
            for src in sources:
                if not isinstance(src, str):
                    raise FullTaleError(f"{ew}.sources must be strings")
                if src.startswith(ANALOGUE_PREFIX):
                    if src[len(ANALOGUE_PREFIX) :] not in comp.analogues:
                        raise FullTaleError(f"{ew}: unknown analogue {src!r}")
                elif not _REF.match(src):
                    raise FullTaleError(f"{ew}: source {src!r} is not an analogue or GP ref")
            couplets = []
            for c in _list(e, "couplets", ew):
                if (
                    not isinstance(c, list)
                    or len(c) != 2
                    or not all(isinstance(x, str) and x.strip() for x in c)
                ):
                    raise FullTaleError(f"{ew}: a couplet is two non-empty lines")
                key = _couplet_key((c[0], c[1]))
                if key in seen_couplets:
                    raise FullTaleError(f"{ew}: a couplet repeats one in {seen_couplets[key]}")
                seen_couplets[key] = ew
                couplets.append((c[0], c[1]))
            episodes.append(
                Episode(
                    _s(e, "id", ew),
                    _s(e, "function", ew),
                    _s(e, "gloss", ew),
                    sources,
                    tuple(couplets),
                )
            )
        openings = Counter(_opening_key(x) for e in episodes for c in e.couplets for x in c)
        for opening, count in openings.most_common(1):
            if count > MAX_LINES_PER_OPENING:
                raise FullTaleError(
                    f"{where}: {count} lines differ only in their last word ({opening!r}); "
                    f"at most {MAX_LINES_PER_OPENING} may"
                )
        if len({e.id for e in episodes}) != len(episodes):
            raise FullTaleError(f"{where}: episode ids repeat")
        tale = FullTale(
            _s(t, "id", where),
            _s(t, "slot", where),
            _s(t, "pilgrim", where),
            _s(t, "title", where),
            _s(t, "made_on", where),
            _s(t, "analogue", where),
            _s(t, "genre", where),
            _s(t, "choice", where),
            tuple(episodes),
            t.get("folder", t.get("made_on")) if isinstance(t, dict) else "",
        )
        if "locator" in t or "uncertain" in t:
            unchecked = _list(t, "uncertain", where)
            if not all(isinstance(x, str) and x.strip() for x in unchecked):
                raise FullTaleError(f"{where}.uncertain must be non-empty strings")
            tale = dataclasses.replace(
                tale, locator=_s(t, "locator", where), uncertain=tuple(unchecked)
            )
        if not isinstance(tale.folder, str) or not _FOLDER.match(tale.folder):
            raise FullTaleError(f"{where}.folder must be the date, optionally with a -suffix")
        if not tale.folder.startswith(tale.made_on):
            raise FullTaleError(f"{where}.folder must begin with made_on ({tale.made_on})")
        if tale.folder in {x.folder for x in tales.values()}:
            raise FullTaleError(f"{where}: folder {tale.folder!r} is used by another tale")
        if tale.analogue not in comp.analogues:
            raise FullTaleError(f"{where}: unknown analogue {tale.analogue!r}")
        if tale.id in tales:
            raise FullTaleError(f"{where}: duplicate tale id {tale.id!r}")
        if 2 * sum(len(e.couplets) for e in episodes) < MIN_LINES:
            raise FullTaleError(f"{where}: a full tale has at least {MIN_LINES} lines")
        tales[tale.id] = tale
    return FullTaleData(
        _s(raw, "generator_name", "data"), tales, hashlib.sha256(text.encode("utf-8")).hexdigest()
    )


def load_full_tales(comp: CompositionData, path: Path | None = None) -> FullTaleData:
    """Load and validate the full-tale data (packaged by default)."""
    if path is None:
        text = resources.files("chaucer").joinpath("data/full_tales.json").read_text("utf-8")
    else:
        text = Path(path).read_text("utf-8")
    return validate_full_tales(json.loads(text), comp, text)


# --------------------------------------------------------------------------- evidence


def _source_id(data: ReconstructionData, src: str) -> str:
    return src if src.startswith(ANALOGUE_PREFIX) else f"{data.corpus_id}:{src}"


def choice_table(
    data: ReconstructionData,
    comp: CompositionData,
    ledger: Ledger,
    sources: SourcesData,
    gp_lines: list[CorpusLine],
) -> list[dict[str, Any]]:
    """Every pilgrim the composer serves, with the evidence the choice of teller weighs."""
    evidence = {p.gp_order: p for p in sources.pilgrims}
    rows = []
    for teller in ledger.tellers:
        if teller.gp_order not in comp.pilgrims:
            continue
        portrait = data.portraits[teller.gp_order]
        shared = sum(
            1
            for other in ledger.tellers
            if other.gp_order is not None
            and other.gp_order in data.portraits
            and data.portraits[other.gp_order].start == portrait.start
        )
        pe = evidence.get(teller.gp_order)
        rows.append(
            {
                "key": teller.key,
                "name": teller.name,
                "portrait": f"{portrait.start}-{portrait.end}",
                "portrait_lines": len(portrait_lines(portrait, gp_lines)),
                "portrait_shared_with": shared - 1,
                "general_prologue_quotations": len(pe.general_prologue) if pe else 0,
                "link_quotations": len(pe.links) if pe else 0,
                "analogues": list(comp.pilgrims[teller.gp_order].analogues),
            }
        )
    return rows


def _pilgrim_evidence(sources: SourcesData, gp_order: int) -> dict[str, Any] | None:
    for p in sources.pilgrims:
        if p.gp_order == gp_order:
            return {
                "pilgrim": p.pilgrim,
                "general_prologue": [{"ref": q.ref, "quote": q.quote} for q in p.general_prologue],
                "links": [{"ref": q.ref, "quote": q.quote} for q in p.links],
                "links_note": p.links_note,
                "uncertain": list(p.uncertain),
            }
    return None


# --------------------------------------------------------------------------- draft


def _resolve(raw: str, lexicon: Lexicon | None, known: set[str]) -> tuple[str, bool]:
    """The first reading of ``raw`` that scans and copies no corpus line, and whether it scans."""
    readings = [_tidy(c) for c in _choices(raw)]
    fresh = [r for r in readings if _normalise(r) not in known]
    if not fresh:
        raise FullTaleError(f"every reading of {raw!r} copies a corpus line")
    for text in fresh:
        if validate(scan_line(text, lexicon)).ok:
            return text, True
    return fresh[0], False


def draft_lines(
    data: ReconstructionData,
    tale: FullTale,
    known: set[str],
    lexicon: Lexicon | None,
) -> list[dict[str, Any]]:
    """Every line of the tale with its episode, label, sources and scansion."""
    out: list[dict[str, Any]] = []
    for n, episode in enumerate(tale.episodes, start=1):
        for couplet in episode.couplets:
            for raw in couplet:
                text, _ = _resolve(raw, lexicon, known)
                out.append(
                    {
                        "ref": f"MR.{len(out) + 1}",
                        "text": text,
                        "label": "machine reconstruction",
                        "beat": n,
                        "episode": episode.id,
                        "function": episode.function,
                        "sources": [_source_id(data, s) for s in episode.sources],
                        "scansion": _scan(text, lexicon),
                    }
                )
    return out


def tale_plan(data: ReconstructionData, comp: CompositionData, tale: FullTale, form: str):
    """The plan: one beat per episode, with its gloss, sources and line count."""
    beats = [
        {
            "n": n,
            "id": e.id,
            "function": e.function,
            "gloss": e.gloss,
            "sources": [_source_id(data, s) for s in e.sources],
            "lines": 2 * len(e.couplets),
        }
        for n, e in enumerate(tale.episodes, start=1)
    ]
    return {
        "tale": tale.id,
        "title": tale.title,
        "analogue": tale.analogue,
        "analogue_title": comp.analogues[tale.analogue].title,
        "genre": tale.genre,
        "verse_form": form,
        "lines": sum(b["lines"] for b in beats),
        "beats": beats,
    }


# --------------------------------------------------------------------------- failures


def line_failures(
    lines: list[dict[str, Any]], report: dict[str, Any], profile: validation.CorpusProfile
) -> list[dict[str, Any]]:
    """Every line that fails a criterion, with each criterion it fails and why."""
    crit = {c["id"]: c for c in report["criteria"]}
    reasons: dict[str, list[dict[str, str]]] = {x["ref"]: [] for x in lines}

    for row in crit["metre"]["measured"]["per_line"]:
        if not row["ok"]:
            why = "; ".join(row["reasons"]) or "rejected by the validator"
            reasons[row["ref"]].append({"criterion": "metre", "reason": why})
    for row in crit["final_e"]["measured"]["contrary_tokens"]:
        reasons[row["ref"]].append(
            {
                "criterion": "final_e",
                "reason": f"spelt {row['passage']!r}; the corpus only has {row['corpus']!r}",
            }
        )
    for row in crit["rhyme"]["measured"]["per_couplet"]:
        a, b = row["words"]
        why = []
        if not row["pair_attested"]:
            why.append(f"the pair {a} / {b} is not a rhyme pair in the corpus")
        if not row["ipa_rhymes"]:
            ka, kb = row["ipa_rhyme"]
            why.append(f"the transcriber's rhymes differ (-{ka} / -{kb})")
        for ref in row["refs"] if why else ():
            reasons[ref].append({"criterion": "rhyme", "reason": "; ".join(why)})
    known_forms = profile.forms
    for x in lines:
        unattested = [w for w in validation.words(x["text"]) if w not in known_forms]
        if unattested:
            reasons[x["ref"]].append(
                {
                    "criterion": "vocabulary",
                    "reason": "not in the corpus: " + ", ".join(dict.fromkeys(unattested)),
                }
            )
    wpl = profile.words_per_line
    mean, sd = statistics.fmean(wpl), statistics.pstdev(wpl)
    low, high = mean - 2 * sd, mean + 2 * sd
    for x in lines:
        n = len(validation.words(x["text"]))
        if not low <= n <= high:
            reasons[x["ref"]].append(
                {
                    "criterion": "line_length",
                    "reason": f"{n} words; the corpus mean is {mean:.2f} "
                    f"(two standard deviations: {low:.2f} to {high:.2f})",
                }
            )
    for row in crit["stress"]["measured"]["per_line"]:
        if row["aligned"] and not row["ok"]:
            reasons[row["ref"]].append({"criterion": "stress", "reason": row["detail"]})
    order = {c: i for i, c in enumerate(CRITERIA_ORDER)}
    out = []
    for x in lines:
        found = sorted(reasons[x["ref"]], key=lambda r: order[r["criterion"]])
        if found:
            out.append({"ref": x["ref"], "text": x["text"], "fails": found})
    return out


def failure_counts(failures: list[dict[str, Any]]) -> dict[str, int]:
    counts = dict.fromkeys(CRITERIA_ORDER, 0)
    for f in failures:
        for c in {r["criterion"] for r in f["fails"]}:
            counts[c] += 1
    return counts


# --------------------------------------------------------------------------- pipeline


def build(
    catalogue: TaleOrderCatalogue,
    data: ReconstructionData,
    comp: CompositionData,
    full: FullTaleData,
    sources: SourcesData,
    ledger: Ledger,
    gp_lines: list[CorpusLine],
    corpus: dict[str, list[CorpusLine]],
    tale_id: str,
    lexicon: Lexicon | None = None,
) -> dict[str, Any]:
    """Evidence, plan, draft, check, validation and failures for one full tale."""
    if tale_id not in full.tales:
        raise FullTaleError(f"unknown tale {tale_id!r}; expected one of {sorted(full.tales)}")
    tale = full.tales[tale_id]
    verify_against_corpus(data, gp_lines)
    slot = next((s for s in ledger.missing if s.id == tale.slot), None)
    if slot is None or slot.teller.key != tale.pilgrim:
        raise FullTaleError(f"{tale.slot} is not a missing slot of {tale.pilgrim}")
    evidence = dossier(catalogue, data, comp, ledger, slot, gp_lines)
    evidence["sources_analogues"] = _pilgrim_evidence(sources, slot.teller.gp_order)  # type: ignore[arg-type]
    if tale.locator:
        record = next((a for a in evidence["analogues"] if a["id"] == tale.analogue), None)
        if record is None:
            raise FullTaleError(f"{tale.id}: locator given for an analogue not the teller's")
        record["cited_here"] = True
        record["locator"] = tale.locator
        record["uncertain"] = list(tale.uncertain)
    evidence["choice"] = {
        "reason": tale.choice,
        "pilgrims": choice_table(data, comp, ledger, sources, gp_lines),
    }
    plan = tale_plan(data, comp, tale, evidence["verse_form"])
    all_lines = [line for lines in corpus.values() for line in lines]
    known = {_normalise(line.text) for line in all_lines}
    lines = draft_lines(data, tale, known, lexicon)
    file_plan = {
        "analogue": tale.analogue,
        "genre": tale.genre,
        "verse_form": plan["verse_form"],
        "beats": plan["beats"],
    }
    # the file header names this writer and the SHA-256 of the full-tale data it read
    file_comp = dataclasses.replace(comp, generator_name=full.generator_name, sha256=full.sha256)
    made_on = dt.date.fromisoformat(tale.made_on)
    text = render_file(data, file_comp, ledger, slot, file_plan, lines, made_on)
    text = text.replace("(composition data sha256", "(full-tale data sha256", 1)
    check = check_reconstruction(
        text, catalogue, data, gp_lines, lexicon, extra_sources=analogue_sources(comp)
    )
    verbatim_any = sorted(x["ref"] for x in lines if _normalise(x["text"]) in known)
    profile = validation.profile_corpus(all_lines, lexicon)
    passage = [CorpusLine(x["ref"], x["text"]) for x in lines]
    report = validation.validate_passage(passage, profile, lexicon, "committed corpus")
    report["corpus"]["texts"] = sorted(corpus)
    failures = line_failures(lines, report, profile)
    return {
        "schema": RESULT_SCHEMA,
        "label": data.label,
        "notice": data.label_notice,
        "tale": tale.id,
        "title": tale.title,
        "slot": {"id": slot.id, "leg": slot.leg, "round": slot.round},
        "made_on": tale.made_on,
        "folder": tale.folder,
        "generator": full.generator_name,
        "data_sha256": full.sha256,
        "evidence": evidence,
        "plan": plan,
        "lines": lines,
        "check": check,
        "verbatim_in_any_corpus_text": verbatim_any,
        "validation": report,
        "failures": failures,
        "failure_counts": failure_counts(failures),
        "file": text,
    }


# --------------------------------------------------------------------------- output


def _dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _score(report: dict[str, Any], cid: str) -> float | None:
    return next(c["score"] for c in report["criteria"] if c["id"] == cid)


def render_readme(result: dict[str, Any]) -> str:
    meter = result["check"]["summary"]
    rep = result["validation"]
    out = [
        f"# {result['title']}",
        "",
        f"**Machine reconstruction.** {result['notice']}",
        "",
        f"Every one of the {len(result['lines'])} lines in `{DRAFT_FILE}` is machine "
        f"reconstruction, written by `{result['generator']}` and checked by the project's "
        "instruments. None of it is Chaucer's text and none of it is the owner's writing.",
        "",
        f"- Pilgrim: {result['evidence']['teller']['name']} "
        f"(`{result['evidence']['teller']['key']}`), slot `{result['slot']['id']}`",
        f"- Model: {result['plan']['analogue_title']} ({result['plan']['genre']}), with "
        f"{len(result['plan']['beats'])} episodes in {result['plan']['verse_form']}",
        f"- check-reconstruction: accepted; {meter['passed']}/{meter['total']} lines scan "
        f"({meter['pass_rate']:.2%})",
        "- Lines copied from any committed corpus text: "
        f"{len(result['verbatim_in_any_corpus_text'])}",
        "",
        "Why this pilgrim: " + result["evidence"]["choice"]["reason"],
        "",
        "Passage validation against the whole committed corpus "
        f"({rep['corpus']['lines']} lines; each criterion on its own, no combined score):",
        "",
        "| Criterion | Score | Lines failing |",
        "|-----------|-------|---------------|",
    ]
    for cid in CRITERIA_ORDER:
        s = _score(rep, cid)
        out.append(
            f"| `{cid}` | {'n/a' if s is None else f'{s:.4f}'} | {result['failure_counts'][cid]} |"
        )
    out += [
        "",
        f"{len(result['failures'])} of {len(result['lines'])} lines fail at least one criterion; "
        f"`{FAILURES_FILE}` lists each with its reasons. The validator checks syllable count and "
        "final -e; the stress criterion checks word stress against the allowed templates, by the "
        "transcriber's heuristic stress; rhyme and vocabulary scores measure attestation in the "
        "corpus, not quality; no criterion measures authorship.",
        "",
        f"Files: `{PAGE_FILE}` (readable page), `{DRAFT_FILE}` (the labelled reconstruction), "
        f"`{EVIDENCE_FILE}` (evidence and the choice of pilgrim), `{PLAN_FILE}` (episodes and "
        f"sources), `{SCANSION_FILE}` (every line scanned), `{VALIDATION_FILE}` "
        f"(check-reconstruction and passage validation), `{FAILURES_FILE}` (every failing line "
        "with the reason).",
        "",
    ]
    return "\n".join(out)


_CSS = (
    ":root{color-scheme:light dark;--bg:#faf7f0;--fg:#2a2520;--muted:#6f665b;--rule:#ddd5c6;"
    "--accent:#7a4a1e;--bad:#a3342b;--ok:#2f6b3a}"
    "@media (prefers-color-scheme:dark){:root{--bg:#1c1a17;--fg:#ebe4d6;--muted:#a39a8b;"
    "--rule:#3b362e;--accent:#d9a872;--bad:#e57f74;--ok:#7fc48b}}"
    "*{box-sizing:border-box}"
    "body{margin:0;padding:24px 16px 64px;background:var(--bg);color:var(--fg);"
    'font:16px/1.55 Georgia,"Iowan Old Style",serif}'
    "main{max-width:860px;margin:0 auto}h1,h2,h3{color:var(--accent);line-height:1.25}"
    ".notice{padding:10px 14px;border-left:4px solid var(--accent);background:rgba(122,74,30,.08)}"
    ".muted{color:var(--muted);font-size:.9rem}"
    "table{width:100%;border-collapse:collapse;font-size:.9rem}"
    "th,td{padding:5px 8px;border-top:1px solid var(--rule);text-align:left;vertical-align:top}"
    ".scroll{overflow-x:auto}"
    ".ep{margin:22px 0 6px;padding-top:10px;border-top:1px solid var(--rule)}"
    ".ep .src{font-size:.8rem;color:var(--muted);overflow-wrap:anywhere}"
    ".l{display:flex;gap:10px;align-items:baseline}"
    ".l .ref{flex:0 0 3.6em;font-size:.75rem;color:var(--muted);font-family:ui-monospace,monospace}"
    ".l .tx{flex:1 1 auto;min-width:0}"
    ".l .sy{flex:0 0 auto;font-size:.75rem;color:var(--ok);font-family:ui-monospace,monospace}"
    ".l.fail .sy{color:var(--bad)}"
    ".tag{font-size:.7rem;color:var(--muted);letter-spacing:.04em;text-transform:uppercase}"
    "ul.fails{padding-left:18px}ul.fails li{margin:4px 0}"
    "@media print{.notice{background:none}}"
)


def render_html(result: dict[str, Any]) -> str:
    """A self-contained, readable page: label, choice, evidence, plan, tale, scores, failures."""
    esc = html.escape
    ev, plan, rep = result["evidence"], result["plan"], result["validation"]
    meter = result["check"]["summary"]
    out = [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{esc(result['title'])}</title>",
        f"<style>{_CSS}</style></head><body><main>",
        f"<h1>{esc(result['title'])}</h1>",
        f'<p class="notice"><b>Machine reconstruction.</b> {esc(result["notice"])} Every line '
        "below is labelled machine reconstruction and carries the sources of its episode.</p>",
        f"<p>Pilgrim: <b>{esc(ev['teller']['name'])}</b>. Slot "
        f"<code>{esc(result['slot']['id'])}</code>. Made {esc(result['made_on'])} by "
        f"{esc(result['generator'])}. {len(result['lines'])} lines in "
        f"{esc(plan['verse_form'].replace('_', ' '))}s; {meter['passed']} of {meter['total']} "
        f"scan ({meter['pass_rate']:.2%}).</p>",
        "<h2>Why this pilgrim</h2>",
        f"<p>{esc(ev['choice']['reason'])}</p>",
        '<div class="scroll"><table><tr><th>Pilgrim</th><th>Portrait</th><th>Lines</th>'
        "<th>Shared with</th><th>GP quotations</th><th>Link quotations</th></tr>",
    ]
    for row in ev["choice"]["pilgrims"]:
        chosen = " <b>(chosen)</b>" if row["key"] == ev["teller"]["key"] else ""
        out.append(
            f"<tr><td>{esc(row['name'])}{chosen}</td><td>{esc(row['portrait'])}</td>"
            f"<td>{row['portrait_lines']}</td><td>{row['portrait_shared_with']}</td>"
            f"<td>{row['general_prologue_quotations']}</td><td>{row['link_quotations']}</td></tr>"
        )
    out += [
        "</table></div>",
        "<h2>Evidence</h2>",
        f"<h3>Portrait ({esc(ev['portrait']['source'])})</h3>",
        '<p class="muted">Quoted from the committed General Prologue; Chaucer\'s text, not part '
        "of the reconstruction.</p>",
    ]
    out += [
        f'<div class="l"><span class="ref">{esc(x["ref"])}</span>'
        f'<span class="tx"><i>{esc(x["text"])}</i></span></div>'
        for x in ev["portrait"]["lines"]
    ]
    out.append(f"<p>Links: {esc(ev['links'])}</p>")
    out.append("<h3>Analogues</h3><ul>")
    for a in ev["analogues"]:
        here = f"Cited here: {esc(a['locator'])}. " if a.get("cited_here") else ""
        out.append(
            f"<li><b>{esc(a['title'])}</b> ({esc(a['date'])}). {esc(a['edition'])} "
            f'{esc(a["summary"])} {here}<span class="muted">Not checked: '
            f"{esc('; '.join(a['uncertain']) or 'nothing recorded')}</span></li>"
        )
    out += ["</ul>", "<h2>Plan</h2>", '<div class="scroll"><table>']
    out.append("<tr><th>#</th><th>Function</th><th>Episode</th><th>Lines</th><th>Sources</th></tr>")
    for b in plan["beats"]:
        out.append(
            f"<tr><td>{b['n']}</td><td>{esc(b['function'])}</td><td>{esc(b['gloss'])}</td>"
            f"<td>{b['lines']}</td><td>{esc(', '.join(b['sources']))}</td></tr>"
        )
    out += ["</table></div>", "<h2>The tale</h2>"]
    for b in plan["beats"]:
        out.append(
            f'<div class="ep"><span class="tag">{b["n"]}. {esc(b["function"])} · machine '
            f"reconstruction</span><br>{esc(b['gloss'])}<br>"
            f'<span class="src">after {esc(", ".join(b["sources"]))}</span></div>'
        )
        for x in result["lines"]:
            if x["beat"] != b["n"]:
                continue
            s = x["scansion"]
            cls = "l" if s["ok"] else "l fail"
            verdict = f"{s['syllables']} ok" if s["ok"] else f"{s['syllables']} fail"
            out.append(
                f'<div class="{cls}" id="{esc(x["ref"])}"><span class="ref">{esc(x["ref"])}'
                f'</span><span class="tx">{esc(x["text"])}</span>'
                f'<span class="sy">{verdict}</span></div>'
            )
    out += [
        "<h2>Validation</h2>",
        f"<p>Against the whole committed corpus ({rep['corpus']['lines']} lines, "
        f"{len(rep['corpus']['texts'])} texts). Each criterion stands alone; there is no "
        "combined score.</p>",
        '<div class="scroll"><table><tr><th>Criterion</th><th>Score</th><th>Lines failing</th>'
        "<th>What it cannot show</th></tr>",
    ]
    for c in rep["criteria"]:
        score = "n/a" if c["score"] is None else f"{c['score']:.2%}"
        out.append(
            f"<tr><td>{esc(c['id'])}</td><td>{score}</td>"
            f"<td>{result['failure_counts'][c['id']]}</td><td>{esc(c['cannot_show'])}</td></tr>"
        )
    out += [
        "</table></div>",
        f"<p>Lines copied from any committed corpus text: "
        f"{len(result['verbatim_in_any_corpus_text'])}.</p>",
        f"<h2>Every line that fails a criterion ({len(result['failures'])})</h2>",
        '<ul class="fails">',
    ]
    for f in result["failures"]:
        why = "; ".join(f"<b>{esc(r['criterion'])}</b>: {esc(r['reason'])}" for r in f["fails"])
        out.append(
            f'<li><a href="#{esc(f["ref"])}">{esc(f["ref"])}</a> <i>{esc(f["text"])}</i><br>'
            f"{why}</li>"
        )
    out += ["</ul>", "</main></body></html>", ""]
    return "\n".join(out)


def folder_files(result: dict[str, Any]) -> dict[str, str]:
    """The files of the dated folder, name -> content."""
    scansion = [
        {
            "ref": x["ref"],
            "text": x["text"],
            "label": x["label"],
            "episode": x["episode"],
            "sources": x["sources"],
            **x["scansion"],
        }
        for x in result["lines"]
    ]
    head = {
        "schema": RESULT_SCHEMA,
        "label": result["label"],
        "notice": result["notice"],
        "tale": result["tale"],
        "slot": result["slot"],
        "made_on": result["made_on"],
        "generator": result["generator"],
    }
    return {
        DRAFT_FILE: result["file"],
        EVIDENCE_FILE: _dumps({**head, "evidence": result["evidence"]}),
        PLAN_FILE: _dumps({**head, "plan": result["plan"]}),
        SCANSION_FILE: _dumps({**head, "lines": scansion}),
        VALIDATION_FILE: _dumps(
            {
                **head,
                "check_reconstruction": result["check"],
                "verbatim_in_any_corpus_text": result["verbatim_in_any_corpus_text"],
                "passage_validation": result["validation"],
            }
        ),
        FAILURES_FILE: _dumps(
            {
                **head,
                "definitions": {
                    "metre": "the final -e validator rejects the line",
                    "final_e": "a word spelt with or without -e where the corpus has only the "
                    "other spelling",
                    "rhyme": "the couplet's pair is not a rhyme pair in the corpus, or the "
                    "transcriber's IPA does not make the words rhyme (both lines are listed)",
                    "vocabulary": "a word form the corpus never uses",
                    "line_length": "a word count outside the corpus mean plus or minus two "
                    "standard deviations",
                    "stress": "a line of nine to eleven syllables whose word stress fits no "
                    "allowed template (iambic, initial inversion, headless, broken-backed, "
                    "feminine ending)",
                },
                "counts": result["failure_counts"],
                "lines": result["failures"],
            }
        ),
        PAGE_FILE: render_html(result),
        README_FILE: render_readme(result),
    }


def write_folder(result: dict[str, Any], out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, content in folder_files(result).items():
        path = out_dir / name
        path.write_text(content, "utf-8")
        written.append(path)
    return written
