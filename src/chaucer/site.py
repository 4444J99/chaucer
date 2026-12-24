"""One static site from the committed data, and a link checker for it.

:func:`build` gathers the project's pages into one tree that opens from the file system
(``site/index.html``) and loads nothing over the network: the read-aloud reader, the glossary,
the graded reading courses through the General Prologue and the Knight's Tale, the
vocabulary lists, the rhyme index, the metrical profiles (by text and by form), the
pronunciation tables, the scansion reports and practice sheets, the tale orders, the sources and
analogues with the pilgrims who tell no tale, the variant readings and apparatus, the
reconstruction ledger and runs, and the project status page.

Pages that the other commands already write and commit (``corpus/reader/``, ``corpus/glossary/``
...) are copied byte for byte, apart from a navigation bar inserted after ``<body>``; tests keep
each of those committed pages equal to a fresh build, so the copy is the same as a rebuild.
Pages with no committed HTML form are rendered here from the data: the sources and analogues
(``src/chaucer/data/sources_analogues.json``), the variant readings
(``src/chaucer/data/variants.json``), the status page (``docs/STATUS.md``), the pronunciation
reports (``corpus/ipa/report.md``, ``corpus/other/ipa/report.md``), and the reader and report
pages for Troilus Book I and the short poems, which the printable glossaries in
``corpus/other/glossary/`` link to. Every line
reference on the new pages links to that line in the reader.

The output is deterministic: no timestamps, files in sorted order, the same bytes for the same
input. :func:`check` is the link checker: every ``href``/``src`` must resolve to a file inside the
site (and a ``#fragment`` to an ``id`` in that file), nothing may point outside the site or at the
network (no ``http:``/``https:`` URLs, no ``fetch``/``XMLHttpRequest``/``@import`` in scripts and
styles), and every file must be reachable by links from ``index.html``.
"""

from __future__ import annotations

import html
import json
import re
import shutil
from collections.abc import Iterable
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import quote, unquote, urlsplit

from . import orders as orders_mod
from . import reader as reader_mod
from . import render as render_mod
from . import sources as sources_mod
from . import variants as variants_mod
from .corpus import parse_corpus

MARKER = ".chaucer-site"
DEFAULT_OUTPUT = "site"

# The site's sections, in navigation order: (key, label, href from the site root).
SECTIONS: tuple[tuple[str, str, str], ...] = (
    ("home", "Home", "index.html"),
    ("reader", "Reader", "reader/index.html"),
    ("course", "Course", "course/index.html"),
    ("glossary", "Glossary", "glossary/index.html"),
    ("vocabulary", "Vocabulary", "vocabulary/index.html"),
    ("rhyme", "Rhyme index", "rhyme/index.html"),
    ("metre", "Metrical profile", "metre/index.html"),
    ("forms", "Profile by form", "forms/index.html"),
    ("ipa", "Pronunciation", "ipa/index.html"),
    ("sources", "Sources and analogues", "sources/index.html"),
    ("variants", "Variants", "variants/index.html"),
    ("orders", "Tale orders", "orders/index.html"),
    ("reconstructions", "Reconstructions", "reconstructions/index.html"),
    ("status", "Project status", "status/index.html"),
    ("files", "All files", "files.html"),
)

# Committed directories copied whole: corpus subdirectory -> site directory.
COPIED_DIRS: tuple[tuple[str, str], ...] = (
    ("reader", "reader"),
    ("glossary", "glossary"),
    ("vocabulary", "vocabulary"),
    ("rhyme", "rhyme"),
    ("metre", "metre"),
    ("forms", "forms"),
    ("ipa", "ipa"),
    ("other/glossary", "other/glossary"),
    ("other/rhyme", "other/rhyme"),
    ("other/ipa", "other/ipa"),
    ("other/vocabulary", "other/vocabulary"),
    ("reconstructions", "reconstructions"),
    ("course", "course"),
)

# Committed single pages: corpus file -> site path.
COPIED_PAGES: tuple[tuple[str, str], ...] = (
    ("canterbury_tale_orders.html", "orders/comparison.html"),
    ("tale_order_filters.html", "orders/filters.html"),
    ("chaucer_apparatus_gp252.html", "variants/apparatus_gp252.html"),
    (
        "chaucer_apparatus_gp-60-aryve-armee.html",
        "variants/apparatus_gp-60-aryve-armee.html",
    ),
    (
        "chaucer_apparatus_gp-49-as-in-hethenesse.html",
        "variants/apparatus_gp-49-as-in-hethenesse.html",
    ),
    (
        "chaucer_apparatus_gp-179-cloisterlees-recchelees.html",
        "variants/apparatus_gp-179-cloisterlees-recchelees.html",
    ),
    ("missing_tales_ledger.html", "reconstructions/ledger.html"),
)

# Texts outside the Tales: corpus stem -> where Skeat's text was read.
OTHER_SOURCES = {
    "chaucer_tc1_skeat": "W. W. Skeat (ed.), Boethius and Troilus, 2nd ed., 1900, via Project "
    "Gutenberg #44833",
    "chaucer_short_skeat": "W. W. Skeat (ed.), Romaunt of the Rose; Minor Poems, 2nd ed., 1899, "
    "via Project Gutenberg #43089",
}

_NETWORK_SCHEME = re.compile(r"^\s*(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)")
_SCRIPT_NETWORK = re.compile(
    r"\bfetch\s*\(|XMLHttpRequest|\bWebSocket\b|\bEventSource\b|sendBeacon|importScripts"
    r"|\bimport\s*\(|(?i:@import)|(?i:url)\(\s*['\"]?\s*(?!(?i:data):)(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)"
)
_URL_ATTRS = {"href", "src", "action", "data", "poster", "formaction", "cite", "background"}


class SiteError(ValueError):
    """Raised when the site cannot be built from the repository."""


# ---------------------------------------------------------------------------
# Page chrome
# ---------------------------------------------------------------------------

NAV_CSS = (
    ".chaucer-site-nav{font:14px/1.5 system-ui,sans-serif;padding:.5rem 1rem;margin:0 0 .5rem;"
    "display:flex;flex-wrap:wrap;gap:.15rem .9rem;"
    "border-bottom:1px solid #ddd5c6;background:#f3eee3;color:#2a2520}"
    ".chaucer-site-nav a{color:#7a4a1e;white-space:nowrap}"
    ".chaucer-site-nav a[aria-current=page]{font-weight:700;color:#2a2520}"
    "@media (prefers-color-scheme:dark){.chaucer-site-nav{background:#26221d;color:#eee6d8;"
    "border-color:#4a4238}.chaucer-site-nav a{color:#e0b48a}"
    ".chaucer-site-nav a[aria-current=page]{color:#eee6d8}}"
    "@media print{.chaucer-site-nav{display:none}}"
)

PAGE_CSS = (
    ":root{color-scheme:light dark;--bg:#faf7f0;--fg:#2a2520;--muted:#6f665b;--rule:#ddd5c6;"
    "--accent:#7a4a1e}"
    "@media (prefers-color-scheme:dark){:root{--bg:#1d1a16;--fg:#eee6d8;--muted:#a99f90;"
    "--rule:#4a4238;--accent:#e0b48a}}"
    "body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 Georgia,serif}"
    "main{max-width:62rem;margin:0 auto;padding:1rem}"
    "a{color:var(--accent)}h1,h2,h3{line-height:1.25}"
    ".muted{color:var(--muted)}.notice{border-left:3px solid var(--accent);padding-left:.75rem}"
    ".scroll{overflow-x:auto}table{border-collapse:collapse;margin:.5rem 0 1rem}"
    "th,td{border:1px solid var(--rule);padding:.2rem .45rem;vertical-align:top;text-align:left}"
    "td.num,th.num{text-align:right}td.mid,th.mid{text-align:center}"
    "code{font-size:.92em}blockquote{margin:.3rem 0 .3rem 1rem;font-style:italic}"
    "dl.entry{margin:.25rem 0 1rem;overflow-wrap:anywhere}dl.entry dt{font-weight:700}"
    "dl.entry dd{margin:0 0 .3rem 1rem}"
    ".tag{font:12px system-ui,sans-serif;border:1px solid var(--rule);border-radius:3px;"
    "padding:0 .3rem;margin-left:.3rem}"
)


def _prefix(site_path: str) -> str:
    """The relative path from ``site_path``'s directory back to the site root."""
    depth = len(PurePosixPath(site_path).parts) - 1
    return "../" * depth


def nav_html(site_path: str) -> str:
    """The navigation bar for the page at ``site_path`` (links relative to it)."""
    pre = _prefix(site_path)
    links = []
    for _key, label, href in SECTIONS:
        current = ' aria-current="page"' if href == site_path else ""
        links.append(f'<a href="{pre}{href}"{current}>{html.escape(label)}</a>')
    return '<nav class="chaucer-site-nav" aria-label="Site">' + "".join(links) + "</nav>"


_BODY_OPEN = re.compile(r"<body\b[^>]*>", re.IGNORECASE)


def inject_nav(page: str, site_path: str) -> str:
    """``page`` with the site's navigation bar after ``<body>`` and its style in ``<head>``."""
    m = _BODY_OPEN.search(page)
    if m is None:
        raise SiteError(f"{site_path}: no <body> tag to put the navigation in")
    head_end = page.lower().find("</head>", 0, m.start())
    style = f"<style>{NAV_CSS}</style>"
    if head_end < 0:
        page = page[: m.end()] + style + page[m.end() :]
        insert_at = m.end() + len(style)
    else:
        page = page[:head_end] + style + page[head_end:]
        insert_at = m.end() + len(style)
    return page[:insert_at] + nav_html(site_path) + page[insert_at:]


def page(title: str, body: Iterable[str], site_path: str) -> str:
    """A self-contained site page with the navigation bar."""
    parts = [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{html.escape(title)}</title>",
        f"<style>{PAGE_CSS}</style><style>{NAV_CSS}</style></head><body>",
        nav_html(site_path),
        "<main>",
        *body,
        "</main></body></html>",
    ]
    return "\n".join(parts) + "\n"


# ---------------------------------------------------------------------------
# A small Markdown reader for the generated Markdown pages (STATUS.md, ipa/report.md)
# ---------------------------------------------------------------------------

_INLINE = re.compile(r"`([^`]+)`|\*\*(.+?)\*\*|\*([^*\s][^*]*?)\*|\[([^\]]+)\]\(([^)\s]+)\)")


def _inline(text: str, link: Any = None) -> str:
    """Inline Markdown (code, bold, italic, links) to HTML; other text escaped.

    ``link(target)`` maps a link target to a site href, or None to keep only the link text.
    """
    out: list[str] = []
    pos = 0
    for m in _INLINE.finditer(text):
        out.append(html.escape(text[pos : m.start()], quote=False))
        code, bold, italic, label, target = m.groups()
        if code is not None:
            out.append(f"<code>{html.escape(code, quote=False)}</code>")
        elif bold is not None:
            out.append(f"<strong>{_inline(bold, link)}</strong>")
        elif italic is not None:
            out.append(f"<em>{_inline(italic, link)}</em>")
        else:
            href = link(target) if link else None
            inner = _inline(label, link)
            out.append(f'<a href="{html.escape(href, quote=True)}">{inner}</a>' if href else inner)
        pos = m.end()
    out.append(html.escape(text[pos:], quote=False))
    return "".join(out)


def _cells(row: str) -> list[str]:
    row = row.strip()
    row = row.removeprefix("|").removesuffix("|")
    return [c.strip() for c in row.split("|")]


def _align(spec: str) -> str:
    spec = spec.strip()
    if spec.startswith(":") and spec.endswith(":"):
        return "mid"
    if spec.endswith(":"):
        return "num"
    return ""


def markdown_to_html(md: str, link: Any = None) -> str:
    """The subset of Markdown the generated pages use: ATX headings, paragraphs, ``-`` lists,
    pipe tables with alignment rows, and inline code, bold, italic and links.

    Anything else is kept as escaped paragraph text, so nothing is lost; fenced code blocks are
    kept as ``<pre>``.
    """
    lines = md.splitlines()
    out: list[str] = []
    i = 0
    para: list[str] = []

    def flush() -> None:
        if para:
            out.append("<p>" + _inline(" ".join(para), link) + "</p>")
            para.clear()

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            flush()
            i += 1
            continue
        if stripped.startswith("```"):
            flush()
            block: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(lines[i])
                i += 1
            i += 1
            out.append("<pre>" + html.escape("\n".join(block), quote=False) + "</pre>")
            continue
        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            flush()
            level = len(heading.group(1))
            out.append(f"<h{level}>{_inline(heading.group(2), link)}</h{level}>")
            i += 1
            continue
        if (
            stripped.startswith("|")
            and i + 1 < len(lines)
            and re.match(r"^\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?$", lines[i + 1].strip())
        ):
            flush()
            header = _cells(stripped)
            aligns = [_align(s) for s in _cells(lines[i + 1])]
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(_cells(lines[i]))
                i += 1

            def cls(k: int, aligns: list[str] = aligns) -> str:
                a = aligns[k] if k < len(aligns) else ""
                return f' class="{a}"' if a else ""

            table = ['<div class="scroll"><table><thead><tr>']
            table += [f"<th{cls(k)}>{_inline(c, link)}</th>" for k, c in enumerate(header)]
            table.append("</tr></thead><tbody>")
            for r in rows:
                table.append(
                    "<tr>"
                    + "".join(f"<td{cls(k)}>{_inline(c, link)}</td>" for k, c in enumerate(r))
                    + "</tr>"
                )
            table.append("</tbody></table></div>")
            out.append("".join(table))
            continue
        if re.match(r"^[-*]\s+", stripped):
            flush()
            items: list[str] = []
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i].strip()):
                item = [re.sub(r"^[-*]\s+", "", lines[i].strip())]
                i += 1
                # continuation lines of a list item are indented
                while i < len(lines) and lines[i].startswith("  ") and lines[i].strip():
                    item.append(lines[i].strip())
                    i += 1
                items.append("<li>" + _inline(" ".join(item), link) + "</li>")
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        para.append(stripped)
        i += 1
    flush()
    return "\n".join(out)


# ---------------------------------------------------------------------------
# Line references -> reader pages
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Text:
    """One committed corpus text as the site shows it."""

    stem: str  # file stem, e.g. chaucer_gp_skeat
    name: str  # short name, e.g. gp
    title: str
    tales: bool  # one of the Canterbury Tales texts (the defaults of the other commands)

    @property
    def reader_href(self) -> str:
        return f"reader/{self.name}.html" if self.tales else f"other/reader/{self.name}.html"

    @property
    def glossary_href(self) -> str:
        return f"glossary/{self.name}.html" if self.tales else f"other/glossary/{self.name}.html"


def texts() -> list[Text]:
    """Every committed text: the Tales in their committed order, then Troilus and the short
    poems."""
    out = [Text(s, n, reader_mod.TITLES[s], True) for s, n in reader_mod.STEMS.items()]
    out += [Text(s, n, reader_mod.TITLES[s], False) for s, n in reader_mod.OTHER_STEMS.items()]
    return out


def line_index(root: Path, chosen: list[Text]) -> dict[str, str]:
    """``ref -> site path of the reader page that shows that line`` (verse lines only)."""
    out: dict[str, str] = {}
    for t in chosen:
        path = root / "corpus" / f"{t.stem}.txt"
        for line in parse_corpus(path.read_bytes(), t.stem):
            out[line.ref] = t.reader_href
    return out


def _ref_link(ref: str, lines: dict[str, str], site_path: str) -> str:
    """``ref`` linked to its line in the reader, or plain when the reader has no such line."""
    target = lines.get(ref)
    if target is None:
        return html.escape(ref)
    href = _prefix(site_path) + target + "#" + quote(ref, safe=".")
    return f'<a href="{html.escape(href, quote=True)}">{html.escape(ref)}</a>'


# ---------------------------------------------------------------------------
# Pages rendered here
# ---------------------------------------------------------------------------


def render_sources(
    data: sources_mod.SourcesData, lines: dict[str, str], site_path: str = "sources/index.html"
) -> str:
    """Sources and analogues of every tale, then the pilgrims who tell no tale."""
    esc = html.escape
    view = sources_mod.select(data)
    as_dict = sources_mod.view_to_dict(data, view)
    pilgrims = sources_mod.pilgrims_to_dict(list(data.pilgrims))

    def cits(items: list[dict[str, str]]) -> str:
        return "; ".join(
            f'<a href="#src-{esc(c["source_id"], quote=True)}">{esc(c["source_id"])}</a>'
            f" ({esc(c['locator'])})"
            for c in items
        )

    def quote_html(q: dict[str, str], key: str) -> str:
        return (
            f"<li>{_ref_link(q['ref'], lines, site_path)}: <q>{esc(q['quote'])}</q>"
            f" &mdash; {esc(q[key])}</li>"
        )

    counts: dict[str, int] = {}
    total = uncertain = 0
    for tale in as_dict["tales"]:
        for e in tale["entries"]:
            counts[e["relationship"]] = counts.get(e["relationship"], 0) + 1
            total += 1
            uncertain += 0 if e["certain"] else 1
    body = [
        "<h1>Sources and analogues</h1>",
        f"<p>{total} entries over {len(as_dict['tales'])} tales "
        f"({', '.join(f'{esc(k)} {n}' for k, n in sorted(counts.items()))}); {uncertain} carry "
        "something recorded as unverified and are marked <em>uncertain</em>. Every entry cites a "
        "scholarly source; no page numbers are given, because none were checked against the "
        "printed volumes. Line references link to the line in the reader. Data: "
        "<code>src/chaucer/data/sources_analogues.json</code>; the same listing is "
        "<code>chaucer sources</code>.</p>",
        '<h2>Relationships</h2><dl class="entry">',
    ]
    for k, v in as_dict["relationships"].items():
        body.append(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>")
    body.append("</dl><h2>Tales</h2><ul>")
    body += [
        f'<li><a href="#tale-{esc(t["work_id"], quote=True)}">{esc(t["title"])}</a> '
        f"({len(t['entries'])})</li>"
        for t in as_dict["tales"]
    ]
    body.append('</ul><p><a href="#pilgrims">The pilgrims who tell no tale</a></p>')
    for t in as_dict["tales"]:
        body.append(
            f'<h2 id="tale-{esc(t["work_id"], quote=True)}">{esc(t["title"])}</h2>'
            f'<p class="muted">Told by {esc(t["teller"])}; catalogue id '
            f"<code>{esc(t['work_id'])}</code>.</p>"
        )
        for n in t["notes"]:
            body.append(f"<p>{esc(n['text'])} [{cits(n['citations'])}]</p>")
            if n["uncertain"]:
                body.append(
                    "<ul>"
                    + "".join(f"<li>Uncertain: {esc(u)}</li>" for u in n["uncertain"])
                    + "</ul>"
                )
        if not t["entries"]:
            body.append('<p class="muted">No source or analogue entry.</p>')
        for e in t["entries"]:
            flag = "" if e["certain"] else '<span class="tag">uncertain</span>'
            where = esc(e["part"]) + (f", {esc(e['locator'])}" if e["locator"] else "")
            body.append(
                f'<dl class="entry" id="entry-{esc(e["id"], quote=True)}">'
                f"<dt>{esc(e['author'])}, <em>{esc(e['work'])}</em>"
                f'<span class="tag">{esc(e["relationship"])}</span>{flag}</dt>'
                f"<dd>{esc(e['language'])}, {esc(e['date'])}; bears on {where}.</dd>"
                f"<dd>{esc(e['note'])}</dd>"
                f"<dd>Cited: {cits(e['citations'])}</dd>"
            )
            if e["corpus_evidence"]:
                body.append(
                    "<dd>In the text:<ul>"
                    + "".join(quote_html(q, "note") for q in e["corpus_evidence"])
                    + "</ul></dd>"
                )
            body += [f"<dd>Uncertain: {esc(u)}</dd>" for u in e["uncertain"]]
            body.append("</dl>")
    body.append(
        '<h2 id="pilgrims">The pilgrims who tell no tale</h2>'
        "<p>What the General Prologue and the links in the committed corpus say about each "
        "pilgrim who has no tale: every quotation is a verbatim part of the line it cites "
        "(<code>chaucer sources --check</code>). The same listing is "
        "<code>chaucer pilgrim-evidence</code>.</p>"
    )
    for p in pilgrims["pilgrims"]:
        body.append(
            f'<h3>{esc(p["pilgrim"])}</h3><p class="muted">General Prologue order '
            f"{p['gp_order']}; portrait {_ref_link(p['portrait']['start'], lines, site_path)}"
            f"&ndash;{_ref_link(p['portrait']['end'], lines, site_path)}.</p>"
        )
        body.append(
            "<p>General Prologue:</p><ul>"
            + "".join(quote_html(q, "says") for q in p["general_prologue"])
            + "</ul>"
        )
        if p["links"]:
            body.append(
                "<p>Links:</p><ul>" + "".join(quote_html(q, "says") for q in p["links"]) + "</ul>"
            )
        body.append(f"<p>{esc(p['links_note'])}</p>")
        if p["not_this_pilgrim"]:
            body.append(
                "<p>Mentions that are not this pilgrim:</p><ul>"
                + "".join(quote_html(q, "says") for q in p["not_this_pilgrim"])
                + "</ul>"
            )
        body += [f"<p>Uncertain: {esc(u)}</p>" for u in p["uncertain"]]
    body.append('<h2>Sources cited</h2><dl class="entry">')
    for s in as_dict["sources"]:
        body.append(
            f'<dt id="src-{esc(s["id"], quote=True)}">{esc(s["id"])}</dt>'
            f"<dd>{esc(s['citation'])}</dd>"
            + "".join(f"<dd>Uncertain: {esc(u)}</dd>" for u in s["uncertain"])
        )
    body.append("</dl>")
    return page("Sources and analogues", body, site_path)


def render_variants(
    vs: variants_mod.VariantSet, lines: dict[str, str], site_path: str = "variants/index.html"
) -> str:
    """Every variant reading in the variants data, with its witnesses, editions and evidence."""
    esc = html.escape
    entries = list(vs.entries)
    body = [
        "<h1>Variant readings</h1>",
        f"<p>{len(entries)} variation units against {esc(vs.corpus_edition)} "
        f"(<code>{esc(vs.corpus_id)}</code>): what the manuscripts and editions read at each "
        "lemma, quoted from the cited sources, with a confidence level. Line references link to "
        "the line in the reader. Data: <code>src/chaucer/data/variants.json</code>; the same "
        "listing is <code>chaucer variants</code>. The disputed readings have apparatus pages "
        'for <a href="apparatus_gp-49-as-in-hethenesse.html">GP.49</a>, '
        '<a href="apparatus_gp-60-aryve-armee.html">GP.60</a>, '
        '<a href="apparatus_gp-179-cloisterlees-recchelees.html">GP.179</a> and '
        '<a href="apparatus_gp252.html">GP.252b/c</a>.</p>',
        '<h2>Confidence levels</h2><dl class="entry">',
    ]
    for k, v in vs.confidence_levels.items():
        body.append(f"<dt>{esc(k)}</dt><dd>{esc(v)}</dd>")
    body.append("</dl><h2>Units</h2>")
    for e in entries:
        readings = "; ".join(
            ("om. " if r.kind == "omission" else "")
            + f"<em>{esc(r.text)}</em> {esc(' '.join(r.witnesses))}"
            for r in e.readings
        )
        body.append(
            f'<dl class="entry" id="var-{esc(e.id, quote=True)}">'
            f"<dt>{_ref_link(e.ref, lines, site_path)} <em>{esc(e.lemma)}</em>]"
            f'<span class="tag">{esc(e.confidence)}</span></dt><dd>{readings}</dd>'
        )
        if e.id == "GP.49-as-hethenesse":
            body.append(
                '<dd><a href="apparatus_gp-49-as-in-hethenesse.html">Editorial apparatus for '
                "GP.49</a></dd>"
            )
        if e.id == "GP.60-aryve":
            body.append(
                '<dd><a href="apparatus_gp-60-aryve-armee.html">Editorial apparatus for '
                "GP.60</a></dd>"
            )
        for ed in e.editions:
            mark = " (emendation)" if ed.emendation else ""
            body.append(
                f"<dd>{esc(ed.witness)}: <em>{esc(ed.reading)}</em>{mark} &mdash; "
                f'<q>{esc(ed.line)}</q> [<a href="#vsrc-{esc(ed.source_id, quote=True)}">'
                f"{esc(ed.source_id)}</a>, {esc(ed.locator)}]</dd>"
            )
        for ev in e.evidence:
            body.append(
                f'<dd><blockquote>{esc(ev.quote)}</blockquote>[<a href="#vsrc-'
                f'{esc(ev.source_id, quote=True)}">{esc(ev.source_id)}</a>, '
                f"{esc(ev.locator)}]</dd>"
            )
        body.append(f"<dd>Note: {esc(e.note)}</dd></dl>")
    used = sorted({s for e in entries for s in e.sigla()})
    body.append('<h2>Sigla</h2><dl class="entry">')
    for s in used:
        w = vs.witnesses[s]
        aliases = f" (also {esc(', '.join(w.aliases))})" if w.aliases else ""
        body.append(
            f"<dt>{esc(s)}{aliases}</dt><dd>{esc(w.label)} ({esc(w.kind)}); "
            f"{esc(w.source_id)}, {esc(w.locator)}</dd>"
        )
    body.append('</dl><h2>Sources</h2><dl class="entry">')
    cited = sorted(
        {ev.source_id for e in entries for ev in e.evidence}
        | {ed.source_id for e in entries for ed in e.editions}
        | {vs.witnesses[s].source_id for s in used}
    )
    for sid in cited:
        src = vs.sources.get(sid)
        if src is None:
            continue
        body.append(
            f'<dt id="vsrc-{esc(sid, quote=True)}">{esc(sid)}</dt><dd>{esc(src.citation)}</dd>'
            f"<dd>Read at <code>{esc(src.url)}</code> (SHA-256 <code>{esc(src.sha256)}</code>)"
            "</dd>"
        )
    body.append("</dl>")
    return page("Variant readings", body, site_path)


def render_markdown_page(title: str, md: str, site_path: str, source: str) -> str:
    """A generated Markdown page (``docs/STATUS.md``, ``corpus/ipa/report.md``) as a site page."""
    body = [
        markdown_to_html(md),
        f'<p class="muted">Rendered from <code>{html.escape(source)}</code>.</p>',
    ]
    return page(title, body, site_path)


def render_orders_index(site_path: str = "orders/index.html") -> str:
    count = len(orders_mod.load_catalogue().orders)
    body = [
        "<h1>Tale orders</h1>",
        f"<p>{count} sourced orders of the Canterbury Tales, with the manuscript and link "
        "evidence for each junction.</p><ul>",
        f'<li><a href="comparison.html">Parallel comparison of all {count} orders</a> '
        "(<code>chaucer compare-orders --format html</code>)</li>",
        '<li><a href="filters.html">The orders with every work\'s cited genre, verse form, '
        "estate, link evidence and completeness</a> (<code>chaucer tale-order --format html"
        "</code>)</li></ul>",
    ]
    return page("Tale orders", body, site_path)


def render_glossary_index(chosen: list[Text], site_path: str = "glossary/index.html") -> str:
    esc = html.escape
    pre = _prefix(site_path)
    body = [
        "<h1>Glossary</h1>",
        "<p>A printable glossary per text: every word form with the lines it occurs on, glossed "
        "only where the seed glossary is sure and otherwise marked <em>needs verification</em>. "
        "In the reader, hovering over or selecting a word shows the same gloss. The whole "
        'glossary is <a href="glossary.json">glossary.json</a> (Canterbury Tales) and '
        f'<a href="{pre}other/glossary/glossary.json">other/glossary/glossary.json</a> (Troilus '
        "Book I and the short poems); the forms without a gloss are listed in "
        f'<a href="{pre}reader/unglossed.tsv">reader/unglossed.tsv</a>.</p>',
        "<ul>",
    ]
    body += [
        f'<li><a href="{pre}{esc(t.glossary_href, quote=True)}">{esc(t.title)}</a> '
        f'(<a href="{pre}{esc(t.reader_href, quote=True)}">reader</a>)</li>'
        for t in chosen
    ]
    body.append("</ul>")
    return page("Glossary", body, site_path)


def render_reconstructions_index(root: Path, site_path: str = "reconstructions/index.html") -> str:
    esc = html.escape
    base = root / "corpus" / "reconstructions"
    body = [
        "<h1>Reconstructions</h1>",
        '<p class="notice">Everything in this section is <strong>machine reconstruction</strong>: '
        "text composed by this project's pipeline for tales Chaucer planned and did not write. "
        "None of it is Chaucer's text or the owner's.</p>",
        '<p><a href="ledger.html">The missing-tales ledger</a>: the slots of the Host\'s plan '
        "with no surviving tale, the evidence, and the daily schedule.</p>",
        "<h2>Full-length reconstructions</h2><ul>",
    ]
    full = base / "full"
    for run in sorted(p for p in full.iterdir() if p.is_dir()) if full.is_dir() else []:
        files = sorted(f.name for f in run.iterdir() if f.is_file())
        links = ", ".join(
            f'<a href="full/{quote(run.name)}/{quote(f)}">{esc(f)}</a>'
            for f in files
            if f != "index.html"
        )
        main = (
            f'<a href="full/{quote(run.name)}/index.html">{esc(run.name)}</a>'
            if "index.html" in files
            else esc(run.name)
        )
        body.append(f"<li>{main}: {links}</li>")
    body.append("</ul><h2>Daily runs</h2><ul>")
    daily = base / "daily"
    for run in sorted(p for p in daily.iterdir() if p.is_dir()) if daily.is_dir() else []:
        files = sorted(f.name for f in run.iterdir() if f.is_file())
        links = ", ".join(
            f'<a href="daily/{quote(run.name)}/{quote(f)}">{esc(f)}</a>' for f in files
        )
        body.append(f"<li>{esc(run.name)}: {links}</li>")
    body.append("</ul><h2>Single-tale samples</h2><ul>")
    for f in sorted(p.name for p in base.iterdir() if p.is_file()):
        body.append(f'<li><a href="{quote(f)}">{esc(f)}</a></li>')
    body.append("</ul>")
    return page("Reconstructions", body, site_path)


def render_home(
    chosen: list[Text],
    reports: dict[str, str],
    practice: dict[str, str],
    ipa: dict[str, str],
    vocabulary: dict[str, str],
) -> str:
    esc = html.escape
    sections = [
        (
            "reader/index.html",
            "Read aloud",
            "every line of every Tales text with its IPA, final "
            "-e, syllable pattern, verdict and synthesised playback; select a word for its gloss, "
            "other lines, rhyme and scansion. Troilus Book I and the short poems are in "
            '<a href="other/reader/index.html">their own reader</a>, each stanza named by its '
            "form with its rhyme scheme marked from the rhyme index.",
        ),
        (
            "course/index.html",
            "Reading course",
            "graded, printable lessons through the General Prologue, continued through "
            '<a href="course/knt/index.html">the Knight\'s Tale</a>, '
            '<a href="course/mil/index.html">the Miller\'s Prologue and Tale</a>, '
            '<a href="course/rv/index.html">the Reeve\'s Prologue and Tale</a> and '
            '<a href="course/ck/index.html">the Cook\'s Prologue and Tale</a>: each passage '
            "with its new words, pronunciation and metrical points, and questions answered "
            "from the data.",
        ),
        (
            "glossary/index.html",
            "Glossary",
            "every word form with its lines, glossed only where sure, printable per text.",
        ),
        (
            "vocabulary/index.html",
            "Vocabulary",
            "per tale, the forms new there in the Ellesmere order, by frequency; Troilus I and the "
            'short poems, read after the Tales, in <a href="other/vocabulary/index.html">their own '
            "lists</a>.",
        ),
        (
            "rhyme/index.html",
            "Rhyme index",
            "every rhyme pair by rhyme sound, with the rhyme "
            "evidence for final -e; Troilus and the short poems in "
            '<a href="other/rhyme/index.html">their own index</a>.',
        ),
        (
            "metre/index.html",
            "Metrical profile",
            "the same measurements for every text, each set against the others.",
        ),
        (
            "forms/index.html",
            "Profile by form",
            "Troilus I and the short poems against the Tales' couplets, form by form.",
        ),
        (
            "ipa/index.html",
            "Pronunciation",
            "a cited IPA line for every corpus line, coverage per text, and the conflicts listed; "
            'Troilus I and the short poems in <a href="other/ipa/index.html">their own report</a>.',
        ),
        (
            "sources/index.html",
            "Sources and analogues",
            "what each tale draws on and the texts "
            "that tell the same story, cited; and the pilgrims who tell no tale.",
        ),
        (
            "variants/index.html",
            "Variant readings",
            "manuscript and edition readings for General "
            "Prologue lines, quoted from their sources, and the GP.252b/c apparatus.",
        ),
        (
            "orders/index.html",
            "Tale orders",
            "sourced orders with link evidence and cited filters.",
        ),
        (
            "reconstructions/index.html",
            "Reconstructions",
            "the missing-tales ledger and the "
            "labelled machine reconstructions (not Chaucer's text).",
        ),
        (
            "status/index.html",
            "Project status",
            "every figure counted from the committed data: "
            "what each of the owner's four asks has and lacks.",
        ),
        ("files.html", "All files", "every file in this site, data files included."),
    ]
    body = [
        "<h1>Chaucer: read, scan and study the Canterbury Tales</h1>",
        "<p>One static site built from the repository's data by <code>chaucer build-site</code>. "
        "It opens from the file system and fetches nothing: every page, script and data file is "
        "here. Text: W. W. Skeat's editions (1899-1900), via Project Gutenberg.</p>",
        '<h2>Sections</h2><dl class="entry">',
    ]
    for href, label, blurb in sections:
        body.append(f'<dt><a href="{href}">{esc(label)}</a></dt><dd>{blurb}</dd>')
    body.append(
        '</dl><h2>Texts</h2><p>Each text in every view.</p><div class="scroll"><table><thead>'
        "<tr><th>Text</th><th>Reader</th><th>Glossary</th><th>Vocabulary</th>"
        "<th>Scansion report</th><th>Practice sheet</th><th>IPA table</th></tr></thead><tbody>"
    )

    def cell(href: str | None, label: str) -> str:
        return f'<td><a href="{esc(href, quote=True)}">{label}</a></td>' if href else "<td>-</td>"

    for t in chosen:
        body.append(
            f"<tr><td>{esc(t.title)}</td>"
            + cell(t.reader_href, "read")
            + cell(t.glossary_href, "glossary")
            + cell(vocabulary.get(t.name), "new words")
            + cell(reports.get(t.name), "report")
            + cell(practice.get(t.name), "sheet")
            + cell(ipa.get(t.name), f"{esc(t.name)}.tsv")
            + "</tr>"
        )
    body.append("</tbody></table></div>")
    return page("Chaucer", body, "index.html")


def _human(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f} MB"
    if n >= 1_000:
        return f"{n / 1_000:.1f} kB"
    return f"{n} B"


def render_files(files: dict[str, bytes]) -> str:
    """The site map: every file in the site with its size."""
    esc = html.escape
    names = sorted(set(files) | {"files.html"})
    body = [
        "<h1>All files</h1>",
        f"<p>{len(names)} files. Pages open in the browser; <code>.json</code>, <code>.tsv</code>,"
        " <code>.txt</code> and <code>.md</code> files are the data behind them.</p>",
        '<div class="scroll"><table><thead><tr><th>File</th><th class="num">Size</th></tr>'
        "</thead><tbody>",
    ]
    for n in names:
        size = _human(len(files[n])) if n in files else "this page"
        body.append(
            f'<tr><td><a href="{esc(quote(n), quote=True)}">{esc(n)}</a></td>'
            f'<td class="num">{size}</td></tr>'
        )
    body.append("</tbody></table></div>")
    return page("All files", body, "files.html")


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------


def _copy_dir(src: Path, dest: str, files: dict[str, bytes]) -> None:
    if not src.is_dir():
        raise SiteError(f"missing committed directory {src}")
    for f in sorted(src.rglob("*")):
        if f.is_file():
            rel = f"{dest}/{f.relative_to(src).as_posix()}"
            files[rel] = f.read_bytes()


def _nav_all(files: dict[str, bytes], skip: set[str]) -> None:
    for name in sorted(files):
        if name.endswith(".html") and name not in skip:
            files[name] = inject_nav(files[name].decode("utf-8"), name).encode("utf-8")


def build(root: Path | str = ".") -> dict[str, bytes]:
    """Every file of the site, ``{site path: bytes}``, from the repository at ``root``."""
    root = Path(root)
    corpus = root / "corpus"
    if not corpus.is_dir():
        raise SiteError(f"no corpus/ directory under {root}")
    chosen = texts()
    files: dict[str, bytes] = {}

    # Committed pages and data, copied.
    for src, dest in COPIED_DIRS:
        _copy_dir(corpus / src, dest, files)
    for src, dest in COPIED_PAGES:
        path = corpus / src
        if not path.is_file():
            raise SiteError(f"missing committed page {path}")
        files[dest] = path.read_bytes()
    reports: dict[str, str] = {}
    practice: dict[str, str] = {}
    vocabulary: dict[str, str] = {}
    ipa: dict[str, str] = {}
    for t in chosen:
        report_html = corpus / f"{t.stem}.report.html"
        report_json = corpus / f"{t.stem}.report.json"
        if report_html.is_file():
            files[f"reports/{t.name}.html"] = report_html.read_bytes()
        elif report_json.is_file():
            report = json.loads(report_json.read_text("utf-8"))
            files[f"reports/{t.name}.html"] = render_mod.render_report(report).encode("utf-8")
        else:
            raise SiteError(f"no scansion report for {t.stem}")
        reports[t.name] = f"reports/{t.name}.html"
        sheet = corpus / f"{t.stem}.practice.html"
        if sheet.is_file():
            files[f"practice/{t.name}.html"] = sheet.read_bytes()
            practice[t.name] = f"practice/{t.name}.html"
        where = "" if t.tales else "other/"
        if f"{where}vocabulary/{t.name}.html" in files:
            vocabulary[t.name] = f"{where}vocabulary/{t.name}.html"
        if f"{where}ipa/{t.name}.tsv" in files:
            ipa[t.name] = f"{where}ipa/{t.name}.tsv"

    # The reader for Troilus and the short poems (the printable glossaries link to it).
    others = [t for t in chosen if not t.tales]
    other_pages = reader_mod.build_pages(
        [corpus / f"{t.stem}.txt" for t in others],
        source_note="; ".join(OTHER_SOURCES[t.stem] for t in others),
    )
    for name, content in other_pages.items():
        files[f"other/reader/{name}"] = content.encode("utf-8")

    # Pages rendered here from the data.
    lines = line_index(root, chosen)
    sources_path = root / "src/chaucer/data/sources_analogues.json"
    variants_path = root / "src/chaucer/data/variants.json"
    files["sources/index.html"] = render_sources(
        sources_mod.load_sources_data(path=sources_path if sources_path.is_file() else None), lines
    ).encode("utf-8")
    files["variants/index.html"] = render_variants(
        variants_mod.load_variants(variants_path if variants_path.is_file() else None), lines
    ).encode("utf-8")
    status_md = root / "docs" / "STATUS.md"
    if not status_md.is_file():
        raise SiteError(f"missing {status_md}; run chaucer status -o docs/STATUS.md")
    files["status/index.html"] = render_markdown_page(
        "Project status", status_md.read_text("utf-8"), "status/index.html", "docs/STATUS.md"
    ).encode("utf-8")
    ipa_md = corpus / "ipa" / "report.md"
    files["ipa/index.html"] = render_markdown_page(
        "Pronunciation", ipa_md.read_text("utf-8"), "ipa/index.html", "corpus/ipa/report.md"
    ).encode("utf-8")
    other_ipa_md = corpus / "other" / "ipa" / "report.md"
    files["other/ipa/index.html"] = render_markdown_page(
        "Pronunciation: Troilus I and the short poems",
        other_ipa_md.read_text("utf-8"),
        "other/ipa/index.html",
        "corpus/other/ipa/report.md",
    ).encode("utf-8")
    files["orders/index.html"] = render_orders_index().encode("utf-8")
    files["glossary/index.html"] = render_glossary_index(chosen).encode("utf-8")
    files["reconstructions/index.html"] = render_reconstructions_index(root).encode("utf-8")
    files["index.html"] = render_home(chosen, reports, practice, ipa, vocabulary).encode("utf-8")

    generated = {
        "sources/index.html",
        "variants/index.html",
        "status/index.html",
        "ipa/index.html",
        "other/ipa/index.html",
        "orders/index.html",
        "glossary/index.html",
        "reconstructions/index.html",
        "index.html",
    }
    _nav_all(files, generated)
    files["files.html"] = render_files(files).encode("utf-8")
    return dict(sorted(files.items()))


def write(files: dict[str, bytes], out: Path | str) -> None:
    """Write the site to ``out``, replacing a site built there before.

    A directory that exists, is not empty and was not written by this function is refused, so a
    mistyped path cannot be emptied.
    """
    out = Path(out)
    if out.exists():
        if not out.is_dir():
            raise SiteError(f"{out} exists and is not a directory")
        if any(out.iterdir()):
            if not (out / MARKER).is_file():
                raise SiteError(
                    f"{out} is not empty and holds no {MARKER} marker: refusing to replace it"
                )
            shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / MARKER).write_text("Built by `chaucer build-site`; replaced on every build.\n", "utf-8")
    for name, content in files.items():
        dest = out / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)


# ---------------------------------------------------------------------------
# Link checker
# ---------------------------------------------------------------------------


# Tags that are natively focusable (keyboard stops) in HTML.
_FOCUSABLE_TAGS = {"a", "button", "input", "select", "textarea", "details", "summary"}

# Heading levels in order.
_HEADING_TAGS = {f"h{n}" for n in range(1, 7)}

# Event-handler attributes that make an element interactive.
_HANDLER_ATTRS = {
    "onclick",
    "ondblclick",
    "onmousedown",
    "onmouseup",
    "onmouseover",
    "onmouseout",
    "onkeydown",
    "onkeyup",
    "onkeypress",
    "onfocus",
    "onblur",
    "onchange",
    "onsubmit",
}


class _Collector(HTMLParser):
    """Ids, URL attributes, script/style text, and accessibility markup of one page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_lang: str | None = None  # value of the <html> lang attribute
        self.title: str = ""
        self.ids: list[tuple[str, int]] = []  # (id, line)
        self._id_set: set[str] = set()
        self.urls: list[tuple[str, str, str, int]] = []  # (tag, attr, value, line)
        self.imgs: list[tuple[str | None, int]] = []  # (alt value or None, line)
        self.controls: list[dict[str, Any]] = []  # form controls and buttons
        self.labels: dict[str, int] = {}  # label "for" id -> line
        self.handlers: list[tuple[str, str, int]] = []  # (tag, on* attribute, line)
        self.headings: list[tuple[int, int]] = []  # (level, line)
        self.anchors: list[dict[str, Any]] = []  # <a> tags with text and name hints
        self.code: list[tuple[str, int]] = []  # script/style text, attribute styles
        self._in: str | None = None
        self._title_depth = 0
        self._button_depth = 0
        self._a_depth = 0
        self._button_text = ""
        self._a_text = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        line = self.getpos()[0]
        attr = dict(attrs)
        for name, value in attrs:
            if value is None:
                continue
            if name == "id" or (name == "name" and tag == "a"):
                self.ids.append((value, line))
                self._id_set.add(value)
            elif name in _URL_ATTRS:
                self.urls.append((tag, name, value, line))
            elif name == "srcset":
                for part in value.split(","):
                    if part.strip():
                        self.urls.append((tag, name, part.strip().split()[0], line))
            elif name == "style" or name.startswith("on"):
                self.code.append((value, line))
                if name.startswith("on"):
                    self.handlers.append((tag, name, line))
        if tag == "html":
            self.html_lang = attr.get("lang")
        if tag == "img":
            self.imgs.append((attr.get("alt"), line))
        if tag in ("input", "select", "textarea", "button"):
            self.controls.append(
                {
                    "tag": tag,
                    "line": line,
                    "id": attr.get("id"),
                    "aria-label": attr.get("aria-label"),
                    "aria-labelledby": attr.get("aria-labelledby"),
                    "title": attr.get("title"),
                    "type": attr.get("type"),
                    "value": attr.get("value"),
                }
            )
        if tag == "label" and attr.get("for"):
            self.labels[attr["for"]] = line
        if tag == "title":
            self._title_depth += 1
        if tag == "button":
            self._button_depth += 1
            if self._button_depth == 1:
                self._button_text = ""
        if tag == "a":
            self._a_depth += 1
            if self._a_depth == 1:
                self._a_text = ""
                self.anchors.append(
                    {
                        "line": line,
                        "href": attr.get("href"),
                        "aria-label": attr.get("aria-label"),
                        "aria-labelledby": attr.get("aria-labelledby"),
                        "title": attr.get("title"),
                    }
                )
        if tag in _HEADING_TAGS:
            self.headings.append((int(tag[1]), line))
        if tag in ("script", "style"):
            self._in = tag

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag == "title":
            self._title_depth = max(self._title_depth - 1, 0)
        if tag == "button":
            self._button_depth = max(self._button_depth - 1, 0)
        if tag == "a":
            self._a_depth = max(self._a_depth - 1, 0)
        self._in = None

    def handle_data(self, data: str) -> None:
        if self._in:
            self.code.append((data, self.getpos()[0]))
        if self._title_depth:
            self.title += data
        if self._button_depth:
            self._button_text += data
        if self._a_depth:
            self._a_text += data
            if self.anchors and self._a_depth == 1:
                self.anchors[-1]["text"] = self._a_text

    def handle_endtag(self, tag: str) -> None:
        if tag == self._in:
            self._in = None
        if tag == "title":
            self._title_depth = max(self._title_depth - 1, 0)
        if tag == "button":
            if self.controls and self.controls[-1]["tag"] == "button":
                self.controls[-1]["text"] = self._button_text
            self._button_depth = max(self._button_depth - 1, 0)
        if tag == "a":
            self._a_depth = max(self._a_depth - 1, 0)


def _control_has_name(ctrl: dict[str, Any], ids: set[str], labels: dict[str, int]) -> bool:
    """Whether a form control or button has an accessible name."""
    if ctrl["aria-label"] and ctrl["aria-label"].strip():
        return True
    if ctrl["aria-labelledby"] and ctrl["aria-labelledby"].strip() in ids:
        return True
    if ctrl["title"] and ctrl["title"].strip():
        return True
    if ctrl["id"] and ctrl["id"] in labels:
        return True
    tag = ctrl["tag"]
    button_named = tag == "button" and (ctrl.get("text") or "").strip()
    input_named = (
        tag == "input"
        and ctrl["type"] in ("submit", "button", "reset", "image")
        and (ctrl["value"] or "").strip()
    )
    return bool(button_named or input_named)


def _check_accessibility(name: str, c: _Collector, problems: list[str]) -> None:
    """Append one problem per accessibility rule the page breaks."""

    def at(line: int, message: str) -> None:
        problems.append(f"{name}:{line}: {message}")

    # 1. Page language: <html> must carry a non-empty lang. Pages that mix
    #    languages mark Middle English passages lang="enm" and keep the page
    #    language on <html>.
    if c.html_lang is None:
        at(1, "<html> has no lang attribute")
    elif not c.html_lang.strip():
        at(1, "empty <html lang>")

    # 2. Every page has a non-empty title.
    if not c.title.strip():
        at(1, "missing <title>")

    # 3. No id is used twice on a page.
    seen_ids: dict[str, int] = {}
    for id_, line in c.ids:
        if id_ in seen_ids:
            at(line, f"duplicate id {id_!r}")
        else:
            seen_ids[id_] = line

    # 4. Images carry alt text (a missing attribute; an empty alt is valid for decorative images).
    for alt, line in c.imgs:
        if alt is None:
            at(line, " has no alt")

    # 5. Form controls and buttons have an accessible name.
    for ctrl in c.controls:
        if _control_has_name(ctrl, c._id_set, c.labels):
            continue
        tag = ctrl["tag"]
        extra = f" type={ctrl['type']!r}" if ctrl["type"] else ""
        at(ctrl["line"], f"<{tag}{extra}> has no accessible name")

    # 6. Heading levels are not skipped (h2 directly under h1, never h3).
    previous_level: int | None = None
    for level, line in c.headings:
        if previous_level is not None and level > previous_level + 1:
            at(line, f"heading level skips from h{previous_level} to h{level}")
        previous_level = level

    # 7. Links have text (or an explicit accessible name).
    for anchor in c.anchors:
        text = (anchor.get("text") or "").strip()
        if text or anchor["aria-label"] or anchor["aria-labelledby"] or anchor["title"]:
            continue
        at(anchor["line"], "link has no text")

    # 8. Interactive elements are focusable: an event handler on an element
    #    that is not natively focusable locks keyboard users out.
    for tag, _attribute, line in c.handlers:
        if tag not in _FOCUSABLE_TAGS:
            at(line, f"<{tag}> handles events but is not focusable")


@dataclass
class CheckResult:
    """What the link checker found."""

    files: int
    pages: int
    links: int
    problems: list[str]

    @property
    def ok(self) -> bool:
        return not self.problems


def check(site: Path | str) -> CheckResult:
    """Check every link in the site at ``site``; see the module docstring for the rules."""
    site = Path(site).resolve()
    if not (site / "index.html").is_file():
        return CheckResult(0, 0, 0, [f"{site}: no index.html"])
    all_files = sorted(
        p.relative_to(site).as_posix() for p in site.rglob("*") if p.is_file() and p.name != MARKER
    )
    pages: dict[str, _Collector] = {}
    for name in all_files:
        if name.endswith((".html", ".htm")):
            c = _Collector()
            c.feed((site / name).read_text("utf-8"))
            c.close()
            pages[name] = c
    problems: list[str] = []
    edges: dict[str, set[str]] = {name: set() for name in all_files}
    known = set(all_files)
    links = 0
    for name in all_files:
        if name.endswith((".js", ".css")):
            text = (site / name).read_text("utf-8")
            if match := _SCRIPT_NETWORK.search(text):
                line = text[: match.start()].count("\n") + 1
                problems.append(
                    f"{name}:{line}: script or style may load from the network ({match.group(0)!r})"
                )
    for name, c in pages.items():
        here = PurePosixPath(name).parent
        for tag, attr, value, line in c.urls:
            links += 1
            where = f"{name}:{line}: <{tag} {attr}={value!r}>"
            if value.startswith("data:"):
                continue
            if _NETWORK_SCHEME.match(value):
                problems.append(f"{where}: points outside the site (network or other scheme)")
                continue
            parts = urlsplit(value)
            path, frag = unquote(parts.path), unquote(parts.fragment)
            if not path:
                target = name
            else:
                if path.startswith("/"):
                    problems.append(f"{where}: absolute path; the site must use relative links")
                    continue
                joined: list[str] = []
                escaped = False
                for seg in (*here.parts, *PurePosixPath(path).parts):
                    if seg == "..":
                        if not joined:
                            escaped = True
                            break
                        joined.pop()
                    elif seg != ".":
                        joined.append(seg)
                if escaped:
                    problems.append(f"{where}: leaves the site")
                    continue
                target = "/".join(joined)
                if path.endswith("/") or (target and (site / target).is_dir()):
                    target = f"{target}/index.html" if target else "index.html"
                if target not in known:
                    problems.append(f"{where}: no such file {target}")
                    continue
            edges[name].add(target)
            if frag and target in pages and frag not in pages[target]._id_set:
                problems.append(f"{where}: no id {frag!r} in {target}")
        for text, line in c.code:
            m = _SCRIPT_NETWORK.search(text)
            if m:
                problems.append(
                    f"{name}:{line}: script or style may load from the network ({m.group(0)!r})"
                )
        _check_accessibility(name, c, problems)
    seen = {"index.html"}
    todo = ["index.html"]
    while todo:
        for nxt in sorted(edges.get(todo.pop(), ())):
            if nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    problems += [
        f"{name}: not reachable by links from index.html" for name in all_files if name not in seen
    ]
    return CheckResult(len(all_files), len(pages), links, problems)
