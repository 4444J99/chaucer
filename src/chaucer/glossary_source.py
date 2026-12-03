"""The printed glossary the seed's glosses are cited to, pinned like the other printed volumes.

``data/glossary_sources.json`` pins Skeat's Glossarial Index and Index of Proper Names (vol. 6 of
the Oxford Chaucer) by URL and SHA-256, names the line range of each section in the pinned file,
and lists the running heads (``GLOSSARIAL INDEX.``, ``INDEX OF PROPER NAMES.``) that fix the page of
every cited line. A seed row's fifth cell, ``source``, cites one or more entries::

    Skeat 1894 vol. 6, Glossarial Index, p. 92, s.v. Fader (line 19816)

joined with `` | `` when a form's senses come from several entries. ``line`` is the line of the
pinned file on which the headword is printed (the OCR's spelling, copied exactly). The page is the
page of the nearest running head at or before that line; where the scan lost the running head of
the next page, the citation gives the range the line must lie in (``pp. 36-37``) rather than a
guessed page.

A page is *known* when its running head carries a legible page number in the longest run of
legible numbers that rises from head to head (a misread number that breaks the order is
dropped), or when its number is illegible but it is one of ``k`` such heads between legible
heads ``k + 1`` pages apart (so every page in between kept its head, and the numbers follow by
counting). Those are the only page numbers the module uses.

``corpus/printed/<volume>.txt`` holds the cited lines and the running heads they need, so
:func:`check_excerpt` checks every citation without the network;
``scripts/check_printed_sources.py`` checks the excerpt, the pages and every citation against the
full pinned file.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from importlib import resources
from itertools import pairwise
from pathlib import Path
from typing import Any

from .printed import EXCERPT_DIR, PrintedCheckError, Volume, parse_excerpt

SCHEMA = "chaucer.glossary-sources/1"
EDITION = "Skeat 1894 vol. 6"
_SECTION_HEADS = {
    "Glossarial Index": re.compile(r"GLOSSARIAL\s+INDEX"),
    "Index of Proper Names": re.compile(r"INDEX\s+OF\s+PROPER"),
}
_CITATION = re.compile(
    rf"^{re.escape(EDITION)}, (?P<section>{'|'.join(map(re.escape, _SECTION_HEADS))}), "
    r"(?:p\. (?P<page>\d+)|pp\. (?P<first>\d+)-(?P<last>\d+)), "
    r"s\.v\. (?P<head>[^\s()|]+) \(line (?P<line>\d+)\)$"
)
_NUMBER = re.compile(r"(?<![\w.^])(\d{1,3})(?![\w.])")
_NEAR = (-1, -2, -3, 1, 2, 3, -4, 4)  # where a page number may sit around its running head


class GlossarySourceError(ValueError):
    """Malformed glossary-source data or citation."""


@dataclass(frozen=True)
class Citation:
    """One cited entry: section, page range, headword as printed, line of the pinned file."""

    section: str
    first_page: int
    last_page: int
    headword: str
    line: int

    def __str__(self) -> str:
        pages = (
            f"p. {self.first_page}"
            if self.first_page == self.last_page
            else f"pp. {self.first_page}-{self.last_page}"
        )
        return f"{EDITION}, {self.section}, {pages}, s.v. {self.headword} (line {self.line})"


@dataclass(frozen=True)
class Page:
    """A running head: its page, its line, and the line its number is printed on (None when the
    number is illegible and the page follows from the heads either side)."""

    page: int
    head: int
    number: int | None


@dataclass(frozen=True)
class Section:
    name: str
    first: int
    last: int


@dataclass(frozen=True)
class GlossarySource:
    """The pinned volume, its sections and the running heads the citations need."""

    volume: Volume
    sections: tuple[Section, ...]
    pages: tuple[Page, ...]

    def section_of(self, line: int) -> Section | None:
        return next((s for s in self.sections if s.first <= line <= s.last), None)


def parse_citations(text: str) -> tuple[Citation, ...]:
    """The citations of a seed row's ``source`` cell (empty for an empty cell)."""
    if not text.strip():
        return ()
    out = []
    for part in text.split(" | "):
        m = _CITATION.match(part)
        if not m:
            raise GlossarySourceError(f"not a citation of {EDITION}: {part!r}")
        first = int(m["page"] or m["first"])
        last = int(m["page"] or m["last"])
        if m["page"] is None and not first < last:
            raise GlossarySourceError(f"page range must rise: {part!r}")
        out.append(Citation(m["section"], first, last, m["head"], int(m["line"])))
    if len(set(out)) != len(out):
        raise GlossarySourceError(f"a citation is repeated: {text!r}")
    return tuple(out)


def _int(raw: dict[str, Any], key: str, where: str, *, null: bool = False) -> int | None:
    value = raw.get(key)
    if value is None and null:
        return None
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise GlossarySourceError(f"{where}.{key} must be a positive integer")
    return value


def validate(data: Any) -> GlossarySource:
    """Validate the raw ``glossary_sources.json`` data."""
    keys = {"schema", "description", "volume", "sections", "pages"}
    if not isinstance(data, dict) or set(data) != keys:
        raise GlossarySourceError(f"glossary sources must be an object with keys {sorted(keys)}")
    if data["schema"] != SCHEMA:
        raise GlossarySourceError(f"schema must be {SCHEMA!r}, got {data['schema']!r}")
    raw = data["volume"]
    vkeys = {"id", "citation", "url", "encoding", "sha256", "excerpt"}
    if not isinstance(raw, dict) or set(raw) != vkeys:
        raise GlossarySourceError(f"volume must be an object with keys {sorted(vkeys)}")
    if not all(isinstance(raw[k], str) and raw[k].strip() for k in vkeys):
        raise GlossarySourceError("every volume field must be a non-empty string")
    if not re.fullmatch(r"[0-9a-f]{64}", raw["sha256"]):
        raise GlossarySourceError("volume.sha256 must be 64 lowercase hex digits")
    if not raw["url"].startswith("https://"):
        raise GlossarySourceError("volume.url must be an https URL")
    if raw["encoding"] not in ("utf-8", "iso-8859-1"):
        raise GlossarySourceError("volume.encoding must be 'utf-8' or 'iso-8859-1'")
    if raw["excerpt"] != f"{EXCERPT_DIR.as_posix()}/{raw['id']}.txt":
        raise GlossarySourceError(f"volume.excerpt must be {EXCERPT_DIR.as_posix()}/<id>.txt")
    volume = Volume(**raw)
    sections = []
    for i, s in enumerate(data["sections"]):
        w = f"sections[{i}]"
        if not isinstance(s, dict) or set(s) != {"name", "first", "last"}:
            raise GlossarySourceError(f"{w} must have name, first and last")
        if s["name"] not in _SECTION_HEADS:
            raise GlossarySourceError(f"{w}.name must be one of {sorted(_SECTION_HEADS)}")
        first, last = _int(s, "first", w), _int(s, "last", w)
        if not first < last or (sections and first <= sections[-1].last):  # type: ignore[operator]
            raise GlossarySourceError(f"{w}: sections must be ordered, non-empty ranges")
        sections.append(Section(s["name"], first, last))  # type: ignore[arg-type]
    if [s.name for s in sections] != list(_SECTION_HEADS):
        raise GlossarySourceError(f"sections must be {list(_SECTION_HEADS)}, in that order")
    pages = []
    for i, p in enumerate(data["pages"]):
        w = f"pages[{i}]"
        if not isinstance(p, dict) or set(p) != {"page", "head", "number"}:
            raise GlossarySourceError(f"{w} must have page, head and number")
        page = Page(_int(p, "page", w), _int(p, "head", w), _int(p, "number", w, null=True))  # type: ignore[arg-type]
        if pages and not (page.page > pages[-1].page and page.head > pages[-1].head):
            raise GlossarySourceError(f"{w}: pages must rise in page and line")
        pages.append(page)
    return GlossarySource(volume, tuple(sections), tuple(pages))


def load(path: Path | str | None = None) -> GlossarySource:
    """Load and validate the pinned glossary source (packaged by default)."""
    if path is None:
        raw = resources.files("chaucer").joinpath("data/glossary_sources.json").read_text("utf-8")
    else:
        raw = Path(path).read_text("utf-8")
    return validate(json.loads(raw))


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------


def known_pages(lines: Mapping[int, str], sections: Iterable[Section]) -> list[Page]:
    """Every running head of the sections, and the heads after each up to the first with a
    legible number, whose page is known.

    ``lines`` is the full pinned file. The legible numbers kept are the longest run of them
    that rises with the heads, so a misread number that breaks the order is dropped. A run of
    ``k`` heads whose numbers are illegible (or dropped) is numbered only when the kept heads
    either side are ``k + 1`` pages apart (one head per page, none lost), or when the run opens
    the first section and the first kept head is page ``k + 1``.
    """
    found: list[tuple[int, int | None, int | None]] = []  # head, page, number line
    last = max(lines) if lines else 0
    for section in sections:
        heads = [n for n in range(section.first, section.last + 1) if _is_head(lines.get(n, ""))]
        for n in range(section.last + 1, last + 1):
            if _is_head(lines.get(n, "")):
                heads.append(n)
                if _number_near(lines, n)[0] is not None:
                    break
        found += [(n, *_number_near(lines, n)) for n in heads]
    found = sorted(set(found))
    legible = [i for i, f in enumerate(found) if f[1] is not None]
    trusted = {i: found[i][1] for i in _rising(legible, [found[i][1] for i in legible])}
    out = [Page(page, found[i][0], found[i][2]) for i, page in trusted.items()]
    anchors = sorted(trusted)
    if found and anchors and anchors[0] > 0 and trusted[anchors[0]] == anchors[0] + 1:
        anchors.insert(0, -1)  # the index opens on page 1: its heads before the first number
    for a, b in pairwise(anchors):
        run = range(a + 1, b)
        start = 0 if a == -1 else trusted[a]
        if run and trusted[b] - start == len(run) + 1:
            out += [Page(start + k, found[i][0], None) for k, i in enumerate(run, 1)]
    return sorted(out, key=lambda p: p.head)


def _rising(keys: list[int], values: list[Any]) -> list[int]:
    """The keys of the longest strictly rising run of ``values`` (earliest on a tie)."""
    best: list[list[int]] = []
    for k, v in enumerate(values):
        prev = [best[j] for j in range(k) if values[j] < v]
        best.append([*max(prev, key=len, default=[]), k])
    chosen = max(best, key=len, default=[])
    return [keys[k] for k in chosen]


_HEAD = re.compile(r"GLOSSARIAL\s+INDEX|INDEX\s+OF\s+[A-Z]")


def _is_head(text: str) -> bool:
    return bool(_HEAD.search(text))


def _number_near(lines: Mapping[int, str], head: int) -> tuple[int | None, int | None]:
    m = _NUMBER.search(lines.get(head, ""))
    if m:
        return int(m.group(1)), head
    for d in _NEAR:
        text = lines.get(head + d, "").strip()
        if re.fullmatch(r"\d{1,3}", text):
            return int(text), head + d
    return None, None


def page_range(pages: Iterable[Page], line: int) -> tuple[int, int] | None:
    """The pages a line can be on: from the last known head at or before it to the page before
    the next known head; None if either is missing."""
    ordered = sorted(pages, key=lambda p: p.head)
    before = [p for p in ordered if p.head <= line]
    after = [p for p in ordered if p.head > line]
    if not before or not after:
        return None
    return before[-1].page, after[0].page - 1


def _bounds(pages: Iterable[Page], line: int) -> list[Page]:
    ordered = sorted(pages, key=lambda p: p.head)
    before = [p for p in ordered if p.head <= line]
    after = [p for p in ordered if p.head > line]
    return before[-1:] + after[:1]


def needed_pages(known: Iterable[Page], citations: Iterable[Citation]) -> list[Page]:
    """The known heads the citations need: each citation's bounding heads, and for any of those
    whose number is illegible, its whole run and the legible heads that bound it."""
    known = sorted(known, key=lambda p: p.head)
    index = {p: i for i, p in enumerate(known)}
    keep: set[Page] = set()
    for c in citations:
        keep.update(_bounds(known, c.line))
    for p in list(keep):
        if p.number is None:
            j = k = index[p]
            while j > 0 and known[j - 1].number is None:
                j -= 1
            while k + 1 < len(known) and known[k + 1].number is None:
                k += 1
            keep.update(known[max(j - 1, 0) : k + 2])
    return sorted(keep, key=lambda p: p.head)


# ---------------------------------------------------------------------------
# Checking citations
# ---------------------------------------------------------------------------


def seed_citations(seed: Mapping[str, Any]) -> list[tuple[str, Citation]]:
    """``(form, citation)`` for every citation in a parsed seed (form -> Gloss)."""
    return [(form, c) for form, g in sorted(seed.items()) for c in parse_citations(g.source)]


def check_citations(
    source: GlossarySource,
    citations: Iterable[tuple[str, Citation]],
    lines: Mapping[int, str],
    pages: Iterable[Page] | None = None,
) -> list[str]:
    """Problems with the citations against ``lines`` (the excerpt or the full pinned file): a line
    missing, a headword not printed on its line, a line outside its section, a wrong page."""
    pages = source.pages if pages is None else tuple(pages)
    problems = []
    for form, c in citations:
        text = lines.get(c.line)
        if text is None:
            problems.append(f"{form}: line {c.line} ({c.headword}) is not in the pinned text")
            continue
        if not re.search(rf"(?<![\w'-]){re.escape(c.headword)}(?![\w'])", text):
            problems.append(f"{form}: headword {c.headword!r} is not printed on line {c.line}")
        section = source.section_of(c.line)
        if section is None or section.name != c.section:
            problems.append(f"{form}: line {c.line} is not in the {c.section}")
        want = page_range(pages, c.line)
        if want != (c.first_page, c.last_page):
            problems.append(f"{form}: {c.headword} (line {c.line}) is on pages {want}, not cited")
    return problems


def check_pages(pages: Iterable[Page], lines: Mapping[int, str]) -> list[str]:
    """Each listed head is a running head on its line and a legible number is printed on its
    line; each run of illegible numbers lies between listed legible heads that are exactly as many
    pages apart as the run needs (or opens the index on page 1)."""
    pages = sorted(pages, key=lambda p: p.head)
    problems = []
    for i, p in enumerate(pages):
        if not _is_head(lines.get(p.head, "")):
            problems.append(f"page {p.page}: line {p.head} is not a running head")
        if p.number is not None:
            if str(p.page) not in _NUMBER.findall(lines.get(p.number, "")):
                problems.append(f"page {p.page}: the number is not printed on line {p.number}")
            continue
        j = i
        while j > 0 and pages[j - 1].number is None:
            j -= 1
        k = i
        while k + 1 < len(pages) and pages[k + 1].number is None:
            k += 1
        run = pages[j : k + 1]
        prev = pages[j - 1].page if j else 0
        nxt = pages[k + 1] if k + 1 < len(pages) else None
        consecutive = [q.page for q in run] == list(range(prev + 1, prev + 1 + len(run)))
        if (
            nxt is None
            or not consecutive
            or nxt.page != prev + len(run) + 1
            or (not j and run[0].page != 1)
        ):
            problems.append(f"page {p.page}: an illegible number not fixed by the heads around it")
    return problems


def excerpt_lines(
    source: GlossarySource, citations: Iterable[tuple[str, Citation]], lines: Mapping[int, str]
) -> dict[int, str]:
    """The lines of the pinned file the excerpt keeps: cited lines and the listed heads."""
    wanted = {c.line for _, c in citations}
    for p in source.pages:
        wanted.add(p.head)
        if p.number is not None:
            wanted.add(p.number)
    return {n: lines[n] for n in sorted(wanted) if n in lines}


def format_excerpt(volume: Volume, lines: Mapping[int, str]) -> str:
    """The committed excerpt: header, then ``<line>\\t<text>`` rows."""
    out = [
        f"# volume: {volume.id}",
        f"# url: {volume.url}",
        f"# sha256: {volume.sha256}",
        f"# encoding: {volume.encoding}",
        "# The lines of the pinned file that the glossary seed's sources cite, and the running",
        "# heads that fix their pages, numbered as in that file. Rebuild with",
        "# scripts/check_printed_sources.py --write.",
    ]
    out += [f"{n}\t{text}" for n, text in sorted(lines.items())]
    return "\n".join(out) + "\n"


def check_excerpt(
    source: GlossarySource, citations: list[tuple[str, Citation]], root: Path | str
) -> list[str]:
    """Problems with the committed excerpt: a header that disagrees with the pin, lines that
    differ from what the citations need, or a citation the excerpt does not bear out."""
    vol = source.volume
    path = Path(root) / vol.excerpt
    if not path.is_file():
        return [f"{vol.id}: excerpt {vol.excerpt} is missing"]
    try:
        header, lines = parse_excerpt(path.read_text("utf-8"))
    except PrintedCheckError as exc:
        return [f"{vol.id}: {exc}"]
    problems = [
        f"{vol.id}: excerpt header {key} is {header.get(key)!r}"
        for key, want in (("volume", vol.id), ("url", vol.url), ("sha256", vol.sha256))
        if header.get(key) != want
    ]
    needed = {c.line for _, c in citations}
    needed |= {p.head for p in source.pages} | {p.number for p in source.pages if p.number}
    if set(lines) != needed:
        problems.append(f"{vol.id}: excerpt lines differ from the lines the citations need")
    if needed_pages(source.pages, (c for _, c in citations)) != list(source.pages):
        problems.append(f"{vol.id}: the pages listed are not exactly those the citations need")
    return problems + check_pages(source.pages, lines) + check_citations(source, citations, lines)


def parse_unsettled(text: str) -> dict[str, str]:
    """``form -> reason`` from the unsettled list (``form<TAB>reason`` rows; ``#`` comments)."""
    out: dict[str, str] = {}
    for number, row in enumerate(text.splitlines(), start=1):
        if not row.strip() or row.startswith("#"):
            continue
        form, sep, reason = row.partition("\t")
        if not sep or not form.strip() or not reason.strip() or "\t" in reason:
            raise GlossarySourceError(f"unsettled row {number}: expected form<TAB>reason")
        if form in out:
            raise GlossarySourceError(f"unsettled row {number}: {form!r} is listed twice")
        out[form] = reason.strip()
    return out


def load_unsettled(path: Path | str | None = None) -> dict[str, str]:
    """The forms checked against the printed glossary and left unglossed, with the reason."""
    if path is None:
        text = resources.files("chaucer").joinpath("data/glossary_unsettled.tsv").read_text("utf-8")
    else:
        text = Path(path).read_text("utf-8")
    return parse_unsettled(text)


def summary(seed: Mapping[str, Any], unsettled: Mapping[str, str]) -> dict[str, int]:
    """How many seed glosses are cited, how many citations they carry, how many cited pages are
    a range, and how many checked forms were left unglossed."""
    cites = [c for _, c in seed_citations(seed)]
    return {
        "glosses": len(seed),
        "cited": sum(1 for g in seed.values() if g.source),
        "citations": len(cites),
        "page_ranges": sum(1 for c in cites if c.first_page != c.last_page),
        "unsettled": len(unsettled),
    }


def check_packaged(root: Path | str) -> list[str]:
    """Every offline check of the packaged seed's citations against the committed excerpt, and
    of the unsettled list against the seed: the unsettled list names exactly the seed rows that
    carry no printed source (each with a reason), and none of those rows carries a source."""
    from .glossary import load_seed  # glossary imports this module for parse_citations

    source = load()
    seed = load_seed()
    problems = check_excerpt(source, seed_citations(seed), root)
    unsettled = load_unsettled()
    unsourced = {form for form, g in seed.items() if not g.source}
    # every unsourced seed row must be listed with a reason
    missing = sorted(unsourced - set(unsettled))
    if missing:
        problems.append(
            "glossary_unsettled.tsv is missing these unsourced seed rows: " + ", ".join(missing)
        )
    # no sourced seed row may be unsettled
    for form in sorted(set(unsettled) & set(seed)):
        if seed[form].source:
            problems.append(f"{form}: listed unsettled but carries a printed source")
    # every unsettled entry needs a reason
    for form, reason in unsettled.items():
        if not reason:
            problems.append(f"{form}: unsettled without a reason")
    return problems
