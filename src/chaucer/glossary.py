"""Glossary over the committed corpus: every word form, its lines, and a gloss where one is sure.

Every distinct word form (normalised as the transcriber normalises it) gets an entry with each line
it occurs on. A form is *glossed* only when ``data/glossary_seed.tsv`` lists it: lemma, part of
speech (left empty where the form serves more than one) and a modern English gloss. The seed was
compiled from knowledge the compiler was sure of (function words and well-known Middle English
vocabulary). Every other form is reported with status ``needs verification`` and no gloss: nothing
is guessed. :func:`coverage` reports the share glossed, by form and by token.

Outputs are deterministic: :func:`dumps` for JSON, :func:`render_text_glossary` for a printable
HTML page per text, :func:`lookup` for the command line, and :func:`gloss_map` for the reader pages'
hover and tap glosses.
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any
from urllib.parse import quote

from .corpus import CorpusLine
from .glossary_source import GlossarySourceError, parse_citations
from .middle_english.phonology import WORD_RE, normalize

SCHEMA = "chaucer.glossary/1"
SEEDED = "seeded"
UNVERIFIED = "needs verification"
POS = frozenset(
    {"", "adj", "adv", "conj", "det", "interj", "n", "name", "num", "prefix", "prep", "pron", "v"}
)


class GlossaryError(ValueError):
    """Raised for a malformed seed file."""


@dataclass(frozen=True)
class Gloss:
    """A seeded gloss for one form."""

    lemma: str
    pos: str
    gloss: str
    source: str = ""


def parse_seed(text: str) -> dict[str, Gloss]:
    """Parse ``form<TAB>lemma<TAB>pos<TAB>gloss[<TAB>source]`` rows; ``#`` rows are comments.

    ``source`` cites the printed glossary entries the gloss was checked against
    (:mod:`chaucer.glossary_source`); it may be empty or left off.
    """
    seed: dict[str, Gloss] = {}
    for number, row in enumerate(text.splitlines(), start=1):
        if not row.strip() or row.startswith("#"):
            continue
        cells = row.split("\t")
        if len(cells) not in (4, 5):
            raise GlossaryError(
                f"row {number}: expected 4 or 5 tab-separated cells, got {len(cells)}"
            )
        form, lemma, pos, gloss, source = (c.strip() for c in [*cells, ""][:5])
        if not form or normalize(form) != form:
            raise GlossaryError(f"row {number}: form {form!r} is not a normalised word form")
        if pos not in POS:
            raise GlossaryError(f"row {number}: unknown part of speech {pos!r}")
        if not gloss:
            raise GlossaryError(f"row {number}: {form!r} has no gloss")
        if form in seed:
            raise GlossaryError(f"row {number}: {form!r} is listed twice")
        try:
            parse_citations(source)
        except GlossarySourceError as exc:
            raise GlossaryError(f"row {number}: {exc}") from None
        seed[form] = Gloss(lemma, pos, gloss, source)
    return seed


def load_seed(path: Path | None = None) -> dict[str, Gloss]:
    """Load the packaged seed glossary, or ``path``."""
    if path is None:
        text = resources.files("chaucer").joinpath("data/glossary_seed.tsv").read_text("utf-8")
    else:
        text = Path(path).read_text("utf-8")
    return parse_seed(text)


def words(text: str) -> list[str]:
    """The normalised word forms of a line, in order."""
    return [f for f in (normalize(w) for w in WORD_RE.findall(text)) if f]


def build(texts: list[tuple[str, list[CorpusLine]]], seed: dict[str, Gloss]) -> dict[str, Any]:
    """The glossary for ``texts`` (``(text id, lines)`` pairs, in order)."""
    ids = [text_id for text_id, _ in texts]
    if dupes := sorted({t for t in ids if ids.count(t) > 1}):
        raise GlossaryError(f"two inputs have the same text id: {dupes}")
    if "all" in ids:  # coverage["all"] holds the totals over every text
        raise GlossaryError("text id 'all' is reserved for the overall coverage; rename the file")
    entries: dict[str, dict[str, Any]] = {}
    for text_id, lines in texts:
        for line in lines:
            for form in words(line.text):
                entry = entries.setdefault(form, {"form": form, "occurrences": []})
                occ = {"text": text_id, "ref": line.ref}
                if not entry["occurrences"] or entry["occurrences"][-1] != occ:
                    entry["occurrences"].append(occ)
                entry["count"] = entry.get("count", 0) + 1
                by_text = entry.setdefault("by_text", {})
                by_text[text_id] = by_text.get(text_id, 0) + 1
    for form, entry in entries.items():
        g = seed.get(form)
        if g is None:
            entry.update(status=UNVERIFIED, lemma=None, pos=None, gloss=None, source=None)
        else:
            entry.update(
                status=SEEDED,
                lemma=g.lemma or None,
                pos=g.pos or None,
                gloss=g.gloss,
                source=g.source or None,
            )
    ordered = [entries[f] for f in sorted(entries)]
    return {
        "schema": SCHEMA,
        "texts": [text_id for text_id, _ in texts],
        "coverage": {
            "all": coverage(ordered),
            **{t: coverage(ordered, t) for t, _ in texts},
        },
        "cited": coverage_cited(ordered),
        "unused_seed_forms": sorted(set(seed) - set(entries)),
        "entries": ordered,
    }


def coverage(entries: list[dict[str, Any]], text_id: str | None = None) -> dict[str, Any]:
    """Forms and tokens glossed, overall or in one text."""
    forms = glossed_forms = tokens = glossed_tokens = 0
    for e in entries:
        n = e["count"] if text_id is None else e["by_text"].get(text_id, 0)
        if not n:
            continue
        forms += 1
        tokens += n
        if e["status"] == SEEDED:
            glossed_forms += 1
            glossed_tokens += n
    return {
        "forms": forms,
        "glossed_forms": glossed_forms,
        "form_share": round(glossed_forms / forms, 4) if forms else None,
        "tokens": tokens,
        "glossed_tokens": glossed_tokens,
        "token_share": round(glossed_tokens / tokens, 4) if tokens else None,
    }


def coverage_cited(entries: list[dict[str, Any]]) -> dict[str, Any]:
    """Glossed forms whose gloss cites a printed glossary, and the tokens they cover."""
    cited = [e for e in entries if e["status"] == SEEDED and e.get("source")]
    return {
        "forms": len(cited),
        "tokens": sum(e["count"] for e in cited),
    }


def dumps(glossary: dict[str, Any]) -> str:
    """Deterministic JSON; a whole glossary is written one entry per line."""
    if "entries" not in glossary:
        return json.dumps(glossary, ensure_ascii=False, indent=1) + "\n"
    head = {k: v for k, v in glossary.items() if k != "entries"}
    rows = [json.dumps(e, ensure_ascii=False, separators=(",", ":")) for e in glossary["entries"]]
    text = json.dumps(head, ensure_ascii=False, indent=1)
    return text[:-2] + ',\n "entries": [\n' + ",\n".join(rows) + "\n ]\n}\n"


def describe(entry: dict[str, Any]) -> str:
    """One-line gloss text: ``lemma (pos): gloss`` or the verification notice."""
    if entry["status"] != SEEDED:
        return f"{entry['form']}: not yet glossed ({UNVERIFIED})"
    head = entry["lemma"] or entry["form"]
    pos = f" ({entry['pos']})" if entry["pos"] else ""
    return f"{head}{pos}: {entry['gloss']}"


def gloss_map(glossary: dict[str, Any]) -> dict[str, str]:
    """``form -> description`` for every glossed form (for the reader pages)."""
    return {e["form"]: describe(e) for e in glossary["entries"] if e["status"] == SEEDED}


_COMMA_OUTSIDE_PARENS = re.compile(r",\s*(?![^()]*\))")


def _first_term(sense: str) -> str:
    # Seed glosses like "thou (you, singular)" carry a comma inside parentheses.
    return _COMMA_OUTSIDE_PARENS.split(sense.strip(), maxsplit=1)[0].strip()


def literal_gloss(entry: dict[str, Any]) -> str | None:
    """Short word-level literal gloss for a seeded entry, keeping all ``;``-separated senses."""
    if entry["status"] != SEEDED or not entry["gloss"]:
        return None
    if entry["pos"] == "name":
        return _first_term(entry["gloss"])
    return "/".join(_first_term(sense) for sense in entry["gloss"].split(";"))


def literal_gloss_map(glossary: dict[str, Any]) -> dict[str, str]:
    """``form -> literal word gloss`` for every seeded form (for parallel reader gloss lines)."""
    return {
        e["form"]: gloss for e in glossary["entries"] if (gloss := literal_gloss(e)) is not None
    }


def lookup(glossary: dict[str, Any], word: str) -> dict[str, Any] | None:
    """The entry for ``word`` (any spelling the transcriber normalises to a corpus form)."""
    form = normalize(word)
    return next((e for e in glossary["entries"] if e["form"] == form), None)


def format_entry(entry: dict[str, Any], limit: int = 12) -> str:
    """Plain-text entry for the command line."""
    refs = [f"{o['text']}:{o['ref']}" for o in entry["occurrences"]]
    shown = ", ".join(refs[:limit]) + (f", ... ({len(refs)} lines)" if len(refs) > limit else "")
    cited = "".join(f"  source: {c}\n" for c in (entry.get("source") or "").split(" | ") if c)
    return f"{describe(entry)}\n{cited}  {entry['count']} occurrences: {shown}\n"


_CSS = """
:root{color-scheme:light dark;--bg:#faf7f0;--fg:#2a2520;--muted:#6f665b;--rule:#ddd5c6;
--accent:#7a4a1e;--warn:#8a5a00}
@media (prefers-color-scheme:dark){:root{--bg:#1c1a17;--fg:#ebe4d6;--muted:#a39a8b;
--rule:#3b362e;--accent:#d9a872;--warn:#e0b35a}}
body{margin:0;padding:24px 16px 48px;background:var(--bg);color:var(--fg);
font:14px/1.45 Georgia,"Iowan Old Style",serif}
main{max-width:980px;margin:0 auto}h1{color:var(--accent);margin:0 0 4px}
.muted{color:var(--muted)}a{color:var(--accent)}
table{border-collapse:collapse;width:100%}
th,td{padding:3px 6px;border-top:1px solid var(--rule);text-align:left;vertical-align:top}
th{position:sticky;top:0;background:var(--bg)}
td.f{font-weight:bold;white-space:nowrap}td.r{font-size:.8rem;color:var(--muted)}
td.u{color:var(--warn);font-style:italic}td.s{font-size:.8rem;color:var(--muted)}.scroll{overflow-x:auto}
@media print{:root{--bg:#fff;--fg:#000;--muted:#444;--rule:#bbb;--accent:#000;--warn:#000}
body{padding:0;font-size:10pt}th{position:static}tr{break-inside:avoid}a{color:#000}}
"""


def render_text_glossary(glossary: dict[str, Any], text_id: str, title: str) -> str:
    """Printable HTML glossary of every form in one text, with the lines it occurs on."""
    esc = html.escape
    cov = glossary["coverage"][text_id]
    parts = [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>Glossary: {esc(title)}</title>",
        f"<style>{_CSS}</style></head><body><main>",
        f"<h1>Glossary: {esc(title)}</h1>",
        f'<p class="muted">{cov["forms"]} word forms, {cov["tokens"]} tokens. Glossed: '
        f"{cov['glossed_forms']} forms ({cov['form_share']:.2%}) covering "
        f"{cov['glossed_tokens']} tokens ({cov['token_share']:.2%}). A form without a gloss is "
        f"marked <i>{UNVERIFIED}</i>: it has not been glossed, and no guess is offered. A gloss "
        "with a source was checked against the printed glossary it cites (Skeat 1894, vol. 6: "
        "page, headword, and the line of the pinned scan). Forms are "
        "normalised (lower case, medieval letters folded). "
        f'<a href="../reader/{esc(quote(text_id + ".html"), quote=True)}">'
        "Read the text aloud</a></p>",
        '<div class="scroll"><table><thead><tr><th>Form</th><th>Lemma</th><th>Part of speech</th>'
        "<th>Gloss</th><th>Source</th><th>Lines</th></tr></thead><tbody>",
    ]
    for e in glossary["entries"]:
        refs = [o["ref"] for o in e["occurrences"] if o["text"] == text_id]
        if not refs:
            continue
        if e["status"] == SEEDED:
            cells = (
                f"<td>{esc(e['lemma'] or '')}</td><td>{esc(e['pos'] or '')}</td>"
                f"<td>{esc(e['gloss'])}</td>"
                f'<td class="s">{"<br>".join(esc(c) for c in (e.get("source") or "").split(" | "))}'
                "</td>"
            )
        else:
            cells = f'<td></td><td></td><td class="u">{UNVERIFIED}</td><td></td>'
        parts.append(
            f'<tr><td class="f">{esc(e["form"])}</td>{cells}'
            f'<td class="r">{esc(", ".join(refs))}</td></tr>'
        )
    parts += ["</tbody></table></div></main></body></html>"]
    return "\n".join(parts) + "\n"
