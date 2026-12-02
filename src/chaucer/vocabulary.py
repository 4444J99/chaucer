"""Vocabulary by frequency: a study list per tale, in a chosen tale order.

A reader working through the Canterbury Tales in one of the catalogued orders (``tale_orders.json``)
meets most of a tale's words in the tales before it. This module lists, for each corpus text in the
chosen order, the word forms that text introduces: every form it uses that no earlier text in the
order used, ranked by how often the text uses it. Each form carries its gloss from the glossary
(lemma, part of speech and modern English sense where the seed is sure of them, otherwise the
glossary's ``needs verification`` status and no gloss), the ref of its first line in the text (its
first attestation in that reading order), and the cumulative share of the text's tokens a reader
knows after learning the list down to that rank.

Everything is read from a built glossary (:func:`chaucer.glossary.build`): forms are the
glossary's normalised forms, counts its per-text counts, glosses its glosses, so the lists cannot
disagree with it. Forms are compared as forms, not lemmas: *knyght* and *knyghtes* are separate
entries, as they are in the glossary. Texts the order does not place (the Hengwrt order has no
Canon's Yeoman) follow the placed ones in corpus order and are marked ``placed_by_order: false``.

Texts outside the Canterbury Tales (Troilus Book I, the short poems) are in no tale order. They are
read ``after`` the Tales, in the sequence given (:data:`OTHER_SEQUENCE` for the committed lists):
their new forms are counted against every Tales text in the chosen order and then against each
other text before them. :func:`select` keeps only some texts of a built list, recording the texts
read before them, so that those lists can be written apart from the Tales' lists.

Outputs are deterministic: :func:`dumps` for JSON, :func:`render_tsv` for a data file per text,
:func:`render_text_page` for a printable page per text and :func:`render_index` for the order.
"""

from __future__ import annotations

import html
import json
from typing import Any
from urllib.parse import quote

from .glossary import SEEDED, UNVERIFIED
from .orders import TaleOrderCatalogue, get_order

SCHEMA = "chaucer.vocabulary/1"
DEFAULT_ORDER = "ellesmere"
# Texts read after the Tales, in this sequence (short names, as in chaucer.reader.OTHER_STEMS).
OTHER_SEQUENCE = ("tc1", "short")
TSV_COLUMNS = (
    "rank",
    "form",
    "count",
    "lemma",
    "pos",
    "gloss",
    "status",
    "first_ref",
    "cumulative_share",
)


class VocabularyError(ValueError):
    """Raised for an order or text mapping the vocabulary lists cannot be built from."""


def text_sequence(
    catalogue: TaleOrderCatalogue,
    order_id: str,
    works_by_text: dict[str, tuple[str, ...]],
) -> list[dict[str, Any]]:
    """The texts of ``works_by_text`` in the order ``order_id`` reads them.

    ``works_by_text`` maps each text id, in corpus order, to the catalogue works it contains. A
    text takes the position of the first of its works the order lists; texts the order does not
    list follow, in corpus order, with ``placed_by_order`` false.
    """
    order = get_order(catalogue, order_id)
    owner: dict[str, str] = {}
    for text_id, works in works_by_text.items():
        for work in works:
            if work not in catalogue.works:
                raise VocabularyError(f"text {text_id!r} names unknown work {work!r}")
            if work in owner:
                raise VocabularyError(
                    f"work {work!r} is in two texts: {owner[work]!r} and {text_id!r}"
                )
            owner[work] = text_id
    placed: list[str] = []
    for work in order.sequence:
        text_id = owner.get(work)
        if text_id is not None and text_id not in placed:
            placed.append(text_id)
    rest = [t for t in works_by_text if t not in placed]
    return [
        {"text": t, "works": list(works_by_text[t]), "placed_by_order": t in placed}
        for t in placed + rest
    ]


def build(
    glossary: dict[str, Any],
    catalogue: TaleOrderCatalogue,
    order_id: str,
    works_by_text: dict[str, tuple[str, ...]],
    titles: dict[str, str] | None = None,
    after: tuple[str, ...] = (),
) -> dict[str, Any]:
    """The study lists for every text of ``glossary``, read in the order ``order_id``.

    ``after`` names glossary texts that are in no tale order (they have no entry in
    ``works_by_text``); they are read after every Tales text, in the sequence given.
    """
    if len(set(after)) != len(after):
        raise VocabularyError(f"a text is named twice in after: {list(after)}")
    if both := sorted(set(after) & set(works_by_text)):
        raise VocabularyError(f"texts {both} have catalogue works and cannot be read after")
    missing = sorted(set(glossary["texts"]) - set(works_by_text) - set(after))
    if missing:
        raise VocabularyError(f"no catalogue works given for glossary texts {missing}")
    extra = sorted((set(works_by_text) | set(after)) - set(glossary["texts"]))
    if extra:
        raise VocabularyError(f"texts {extra} are not in the glossary")
    titles = titles or {}
    order = get_order(catalogue, order_id)
    ordered_works = {t: works_by_text[t] for t in glossary["texts"] if t in works_by_text}
    sequence = text_sequence(catalogue, order_id, ordered_works) if ordered_works else []
    sequence += [{"text": t, "works": [], "placed_by_order": False, "after": True} for t in after]
    seen: set[str] = set()
    texts: list[dict[str, Any]] = []
    for position, item in enumerate(sequence, start=1):
        text_id = item["text"]
        tokens = known_tokens = 0
        new: list[dict[str, Any]] = []
        for entry in glossary["entries"]:
            n = entry["by_text"].get(text_id, 0)
            if not n:
                continue
            tokens += n
            if entry["form"] in seen:
                known_tokens += n
                continue
            first = next(o["ref"] for o in entry["occurrences"] if o["text"] == text_id)
            new.append(
                {
                    "form": entry["form"],
                    "count": n,
                    "lemma": entry["lemma"],
                    "pos": entry["pos"],
                    "gloss": entry["gloss"],
                    "status": entry["status"],
                    "first_ref": first,
                }
            )
        new.sort(key=lambda w: (-w["count"], w["form"]))
        running = known_tokens
        for rank, word in enumerate(new, start=1):
            running += word["count"]
            word["rank"] = rank
            word["cumulative_share"] = round(running / tokens, 4) if tokens else None
        seen.update(w["form"] for w in new)
        glossed = [w for w in new if w["status"] == SEEDED]
        texts.append(
            {
                "position": position,
                "text": text_id,
                "title": titles.get(text_id, text_id),
                "works": item["works"],
                "placed_by_order": item["placed_by_order"],
                **({"read_after_tales": True} if item.get("after") else {}),
                "tokens": tokens,
                "known_tokens": known_tokens,
                "known_share": round(known_tokens / tokens, 4) if tokens else None,
                "new_forms": len(new),
                "new_tokens": tokens - known_tokens,
                "glossed_new_forms": len(glossed),
                "glossed_new_tokens": sum(w["count"] for w in glossed),
                "words": [{k: w[k] for k in ("rank", *TSV_COLUMNS[1:])} for w in new],
            }
        )
    out: dict[str, Any] = {
        "schema": SCHEMA,
        "order": {
            "id": order.id,
            "name": order.name,
            "witness_or_editor": order.witness_or_editor,
            "date": order.date,
            "citations": [catalogue.sources[s].citation for s in order.source_ids],
        },
        "unplaced_texts": [
            t["text"] for t in texts if not t["placed_by_order"] and not t.get("read_after_tales")
        ],
    }
    if after:
        out["read_after_tales"] = list(after)
    out["texts"] = texts
    return out


def select(vocabulary: dict[str, Any], text_ids: list[str]) -> dict[str, Any]:
    """The lists of ``text_ids`` only, each keeping its position in the full reading.

    ``read_before`` names every text read before the first selected one, in reading order, so
    the selection still says what its forms were counted against.
    """
    by_id = {t["text"]: t for t in vocabulary["texts"]}
    if unknown := [t for t in text_ids if t not in by_id]:
        raise VocabularyError(f"texts {unknown} are not in the vocabulary lists")
    chosen = sorted(text_ids, key=lambda t: by_id[t]["position"])
    first = by_id[chosen[0]]["position"]
    head = {k: v for k, v in vocabulary.items() if k != "texts"}
    head["read_before"] = [t["text"] for t in vocabulary["texts"] if t["position"] < first]
    head["texts"] = [by_id[t] for t in chosen]
    return head


def dumps(vocabulary: dict[str, Any]) -> str:
    """Deterministic JSON, one word per line."""
    head = {k: v for k, v in vocabulary.items() if k != "texts"}
    blocks = []
    for t in vocabulary["texts"]:
        meta = {k: v for k, v in t.items() if k != "words"}
        rows = [json.dumps(w, ensure_ascii=False, separators=(",", ":")) for w in t["words"]]
        body = json.dumps(meta, ensure_ascii=False, separators=(",", ":"))
        words = "[\n   " + ",\n   ".join(rows) + "\n  ]" if rows else "[]"
        blocks.append(body[:-1] + ',"words":' + words + "}")
    text = json.dumps(head, ensure_ascii=False, indent=1)
    return text[:-2] + ',\n "texts": [\n  ' + ",\n  ".join(blocks) + "\n ]\n}\n"


def _cell(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def render_tsv(text: dict[str, Any]) -> str:
    """One text's study list as tab-separated rows under a header row."""
    rows = ["\t".join(TSV_COLUMNS)]
    for w in text["words"]:
        cells = [_cell(w[c]) for c in TSV_COLUMNS]
        if w["cumulative_share"] is not None:
            cells[-1] = f"{w['cumulative_share']:.4f}"
        rows.append("\t".join(cells))
    return "\n".join(rows) + "\n"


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
td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
td.f{font-weight:bold;white-space:nowrap}td.r{font-size:.8rem;color:var(--muted)}
td.u{color:var(--warn);font-style:italic}.scroll{overflow-x:auto}
@media print{:root{--bg:#fff;--fg:#000;--muted:#444;--rule:#bbb;--accent:#000;--warn:#000}
body{padding:0;font-size:10pt}th{position:static}tr{break-inside:avoid}a{color:#000}}
"""


def _head(title: str) -> list[str]:
    esc = html.escape
    return [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{esc(title)}</title>",
        f"<style>{_CSS}</style></head><body><main>",
        f"<h1>{esc(title)}</h1>",
    ]


def _pct(share: float | None) -> str:
    return "" if share is None else f"{share:.2%}"


def _href(name: str) -> str:
    return html.escape(quote(name), quote=True)


def _after_note(vocabulary: dict[str, Any], text: dict[str, Any]) -> str:
    """For a text read after the Tales: the other such texts read before it, if any."""
    after = vocabulary.get("read_after_tales", [])
    before = after[: after.index(text["text"])] if text["text"] in after else []
    titles = {t["text"]: t["title"] for t in vocabulary["texts"]}
    if not before:
        return ""
    return " and " + ", then ".join(html.escape(titles.get(b, b)) for b in before)


def render_text_page(vocabulary: dict[str, Any], text_id: str) -> str:
    """Printable study list for one text."""
    esc = html.escape
    order = vocabulary["order"]
    t = next((x for x in vocabulary["texts"] if x["text"] == text_id), None)
    if t is None:
        raise VocabularyError(f"text {text_id!r} is not in the vocabulary lists")
    if t.get("read_after_tales"):
        where = (
            f"text {t['position']} in reading: after the Canterbury Tales in the "
            f"{esc(order['name'])} order{_after_note(vocabulary, t)}"
        )
    elif t["placed_by_order"]:
        where = (
            f"text {t['position']} of {len(vocabulary['texts'])} in the {esc(order['name'])} order"
        )
    else:
        where = f"not placed by the {esc(order['name'])} order; read here after the placed texts"
    parts = _head(f"Vocabulary: {t['title']}")
    parts += [
        f'<p class="muted">{where}. {t["tokens"]} tokens; {t["known_tokens"]} '
        f"({_pct(t['known_share'])}) are forms met in earlier texts. This list holds the "
        f"{t['new_forms']} forms new here ({t['new_tokens']} tokens), most frequent first; "
        f"{t['glossed_new_forms']} of them ({t['glossed_new_tokens']} tokens) have a gloss in "
        f"the glossary, the rest are marked <i>{UNVERIFIED}</i> and no guess is offered. "
        "<i>Known</i> is the share of this text's tokens a reader knows after learning the list "
        "down to that row. <i>First line</i> is the form's first line in this text. "
        f'<a href="index.html">All texts</a> · '
        f'<a href="../glossary/{_href(text_id + ".html")}">Full glossary of this text</a> · '
        f'<a href="{_href(text_id + ".tsv")}">Data (TSV)</a></p>',
        '<div class="scroll"><table><thead><tr><th>#</th><th>Form</th><th>Count</th>'
        "<th>Lemma</th><th>Part of speech</th><th>Gloss</th><th>First line</th><th>Known</th>"
        "</tr></thead><tbody>",
    ]
    for w in t["words"]:
        if w["status"] == SEEDED:
            cells = (
                f"<td>{esc(w['lemma'] or '')}</td><td>{esc(w['pos'] or '')}</td>"
                f"<td>{esc(w['gloss'])}</td>"
            )
        else:
            cells = f'<td></td><td></td><td class="u">{UNVERIFIED}</td>'
        parts.append(
            f'<tr><td class="n">{w["rank"]}</td><td class="f">{esc(w["form"])}</td>'
            f'<td class="n">{w["count"]}</td>{cells}<td class="r">{esc(w["first_ref"])}</td>'
            f'<td class="n">{_pct(w["cumulative_share"])}</td></tr>'
        )
    parts += ["</tbody></table></div></main></body></html>"]
    return "\n".join(parts) + "\n"


def _reading_note(vocabulary: dict[str, Any]) -> list[str]:
    """The paragraph saying what texts read after the Tales are counted against."""
    after = vocabulary.get("read_after_tales")
    if not after:
        return []
    esc = html.escape
    titles = {t["text"]: t["title"] for t in vocabulary["texts"]}
    tales = [t for t in vocabulary.get("read_before", []) if t not in after]
    named = ", then ".join(esc(titles.get(t, t)) for t in after)
    counted = (
        f"the {len(tales)} Canterbury Tales texts in this order"
        if "read_before" in vocabulary
        else "every Canterbury Tales text in this order"
    )
    return [
        f'<p class="muted">The texts outside the Canterbury Tales are in no tale order. They are '
        f"read after the Tales, in this sequence: {named}. A form is new in one of them when "
        f"none of {counted}, and no text of that sequence before it, used it.</p>"
    ]


def render_index(vocabulary: dict[str, Any]) -> str:
    """Printable overview: every text in reading order with the size of its study list."""
    esc = html.escape
    order = vocabulary["order"]
    parts = _head(f"Vocabulary by frequency: {order['name']} order")
    cites = "; ".join(esc(c) for c in order["citations"])
    parts += [
        f'<p class="muted">Texts in the order of {esc(order["name"])} '
        f"({esc(order['witness_or_editor'])}, {esc(order['date'])}; {cites}). Each text's list "
        "holds the word forms no earlier text in this order used, ranked by frequency in the "
        "text, with the glossary's gloss where it has one and the form's first line. Forms are "
        "the glossary's normalised forms, not lemmas.</p>",
        *_reading_note(vocabulary),
        '<div class="scroll"><table><thead><tr><th>#</th><th>Text</th><th>Tokens</th>'
        "<th>Known from earlier texts</th><th>New forms</th><th>New tokens</th>"
        "<th>New forms glossed</th></tr></thead><tbody>",
    ]
    for t in vocabulary["texts"]:
        if t.get("read_after_tales"):
            pos = f"{t['position']} (after the Tales)"
        elif t["placed_by_order"]:
            pos = str(t["position"])
        else:
            pos = f"{t['position']} (not placed)"
        parts.append(
            f'<tr><td class="n">{esc(pos)}</td>'
            f'<td><a href="{_href(t["text"] + ".html")}">{esc(t["title"])}</a></td>'
            f'<td class="n">{t["tokens"]}</td><td class="n">{_pct(t["known_share"])}</td>'
            f'<td class="n">{t["new_forms"]}</td><td class="n">{t["new_tokens"]}</td>'
            f'<td class="n">{t["glossed_new_forms"]}</td></tr>'
        )
    parts += ["</tbody></table></div></main></body></html>"]
    return "\n".join(parts) + "\n"


def format_text(vocabulary: dict[str, Any], top: int = 10) -> str:
    """Plain-text summary: each text's counts and its ``top`` most frequent new forms."""
    out = [f"Order: {vocabulary['order']['name']} ({vocabulary['order']['id']})"]
    for t in vocabulary["texts"]:
        if t.get("read_after_tales"):
            flag = " [read after the Tales]"
        elif t["placed_by_order"]:
            flag = ""
        else:
            flag = " [not placed by the order]"
        out.append(
            f"{t['position']:>2}. {t['text']}{flag}: {t['new_forms']} new forms, "
            f"{t['new_tokens']}/{t['tokens']} tokens new, {t['glossed_new_forms']} glossed"
        )
        for w in t["words"][:top]:
            gloss = w["gloss"] if w["status"] == SEEDED else f"({UNVERIFIED})"
            out.append(f"     {w['form']} x{w['count']} {w['first_ref']}: {gloss}")
    return "\n".join(out) + "\n"
