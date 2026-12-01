"""Static HTML reader: hear and see how each line of a corpus text is read.

:func:`render_text` writes one self-contained page per corpus file. Every verse line shows

* the text, with each final -e marked by what the scansion validator did with it (counted,
  elided, kept at the line end), as in the report page;
* the syllabified IPA from the transcriber, as spoken in the line (an elided -e is struck out);
* the syllable pattern: per counted syllable, ``/`` for the lexically stressed syllable of a
  word of more than one syllable, ``x`` for its other syllables, ``·`` for a monosyllable, whose
  stress depends on its place in the line and is not checked;
* the metrical verdict (10, or 11 with a feminine ending) and the reason when a line fails;
* a play button that renders the line with :mod:`chaucer.speech` in the browser.

A phoneme key lists every sound the page uses, with an articulatory description, an example
word from the text and its own play button, so the page is usable without sound too.
:func:`render_index` links the pages. Everything is deterministic and works offline: the pages
load nothing, and the only script is the synthesiser and a click handler.
"""

from __future__ import annotations

import html
import json
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from . import speech
from .corpus import CorpusLine
from .middle_english import Lexicon, scan_line, validate
from .middle_english.phonology import WORD_RE
from .middle_english.scansion import Scansion
from .render import line_html

TITLES = {
    "chaucer_gp_skeat": "The General Prologue",
    "chaucer_knt_skeat": "The Knight's Tale",
    "chaucer_mil_skeat": "The Miller's Prologue and Tale",
    "chaucer_rv_skeat": "The Reeve's Prologue and Tale",
    "chaucer_ck_skeat": "The Cook's Prologue and Tale",
    "chaucer_ml_skeat": "The Man of Law's Introduction, Prologue, Tale and Epilogue",
}
STEMS = {
    "chaucer_gp_skeat": "gp",
    "chaucer_knt_skeat": "knt",
    "chaucer_mil_skeat": "mil",
    "chaucer_rv_skeat": "rv",
    "chaucer_ck_skeat": "ck",
    "chaucer_ml_skeat": "ml",
}

_CSS = """
:root{color-scheme:light dark;--bg:#faf7f0;--fg:#2a2520;--muted:#6f665b;--rule:#ddd5c6;
--ok:#2f6b3a;--bad:#a3342b;--accent:#7a4a1e;--sound:#d6ebd2;--lineend:#cfe0f3}
@media (prefers-color-scheme:dark){:root{--bg:#1c1a17;--fg:#ebe4d6;--muted:#a39a8b;
--rule:#3b362e;--ok:#7fc48b;--bad:#e57f74;--accent:#d9a872;--sound:#274a2d;--lineend:#23405e}}
*{box-sizing:border-box}
body{margin:0;padding:24px 16px 64px;background:var(--bg);color:var(--fg);
font:16px/1.5 Georgia,"Iowan Old Style",serif}
main{max-width:900px;margin:0 auto}h1,h2{color:var(--accent)}h1{margin:0 0 4px}
a{color:var(--accent)}.muted{color:var(--muted);font-size:.9rem}
.notice{padding:8px 14px;border-left:3px solid var(--accent);font-size:.92rem}
.line{display:grid;grid-template-columns:2.2em 6.6em 1fr;gap:2px 10px;padding:8px 0;
border-top:1px solid var(--rule);align-items:baseline}
.ref{color:var(--muted);font-size:.85rem;font-variant-numeric:tabular-nums}
.line.st{border-top:3px double var(--rule);margin-top:10px}
.text{font-size:1.05rem}.ipa,.pat,.why{grid-column:3;font-size:.9rem}
.ipa{font-family:"Doulos SIL","Charis SIL","Gentium Plus","Noto Serif",serif}
.pat{color:var(--muted);letter-spacing:.15em;font-family:ui-monospace,Menlo,monospace}
.v{font-size:.8rem;font-weight:bold;white-space:nowrap}.ok .v{color:var(--ok)}
.fail .v,.why{color:var(--bad)}
button.play{font:inherit;font-size:.9rem;line-height:1;padding:4px 7px;
border:1px solid var(--rule);border-radius:6px;background:transparent;color:var(--fg);
cursor:pointer}
button.play:hover{border-color:var(--accent)}
.e-sounded,.w-sounded{background:var(--sound);border-radius:2px}
.e-lineend,.w-lineend{background:var(--lineend);border-radius:2px}
.e-elided,.w-elided,.ipa s{text-decoration:line-through;color:var(--muted)}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{padding:4px 8px;border-top:1px solid var(--rule);text-align:left;vertical-align:top}
.scroll{overflow-x:auto}
@media (max-width:520px){.line{grid-template-columns:2.2em 1fr}
.text,.ipa,.pat,.why{grid-column:2}.v{grid-column:2}}
"""

_SCRIPT = """
let ctx = null;
function play(plan) {
  const Ctx = window.AudioContext || window.webkitAudioContext;
  if (!Ctx) return;
  ctx = ctx || new Ctx();
  const samples = renderPlan(plan);
  const buffer = ctx.createBuffer(1, Math.max(1, samples.length), SAMPLE_RATE);
  buffer.getChannelData(0).set(samples);
  const src = ctx.createBufferSource();
  src.buffer = buffer;
  src.connect(ctx.destination);
  src.start();
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("button[data-plan]");
  if (b) play(JSON.parse(b.dataset.plan));
});
"""


@dataclass(frozen=True)
class ReadLine:
    """Everything the reader shows for one verse line."""

    ref: str
    text: str
    scan: Scansion
    ok: bool
    kind: str | None
    reasons: tuple[str, ...]
    plan: tuple[int, ...]


def read_line(line: CorpusLine, lexicon: Lexicon | None = None) -> ReadLine:
    """Scan, validate and plan one corpus line."""
    scan = scan_line(line.text, lexicon)
    verdict = validate(scan)
    return ReadLine(
        line.ref,
        line.text,
        scan,
        verdict.ok,
        verdict.kind,
        verdict.reasons,
        tuple(speech.plan_line(line.text, lexicon)),
    )


def spoken_ipa_html(scan: Scansion) -> str:
    """The line's IPA word by word, each schwa the scansion does not count struck through."""
    words = []
    for w in scan.words:
        pieces = speech.spoken_pieces(w.ipa, w.syllables, speech.is_elided(w))
        words.append(
            "".join(f"<s>{html.escape(t)}</s>" if quiet else html.escape(t) for t, quiet in pieces)
        )
    return " ".join(words)


def syllable_pattern(scan: Scansion) -> str:
    """Per counted syllable: ``/`` stressed, ``x`` unstressed, ``·`` monosyllable; words spaced."""
    out = []
    for w in scan.words:
        if w.syllables <= 0:
            continue
        if w.syllables == 1:
            out.append("·")
            continue
        sylls = w.ipa.split(".")
        stressed = next((n for n, s in enumerate(sylls) if s.startswith("ˈ")), None)
        out.append("".join("/" if n == stressed else "x" for n in range(w.syllables)))
    return " ".join(out)


def _examples(lines: list[ReadLine]) -> dict[str, str]:
    """For each phone symbol, the first word in the text whose spoken IPA uses it."""
    found: dict[str, str] = {}
    for line in lines:
        for raw, w in zip(WORD_RE.findall(line.text), line.scan.words, strict=True):
            spoken = speech.spoken_ipa(w.ipa, w.syllables, speech.is_elided(w))
            for seg in speech.parse_ipa(spoken):
                found.setdefault(seg.symbol, raw)
    return found


def _plan_attr(plan: tuple[int, ...] | list[int]) -> str:
    return html.escape(json.dumps(list(plan), separators=(",", ":")), quote=True)


def _head(title: str) -> list[str]:
    return [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{html.escape(title)}</title>",
        f"<style>{_CSS}</style></head><body><main>",
    ]


def render_text(
    lines: list[CorpusLine], title: str, source: str, lexicon: Lexicon | None = None
) -> str:
    """One self-contained reader page for a corpus text."""
    esc = html.escape
    read = [read_line(line, lexicon) for line in lines]
    passed = sum(1 for r in read if r.ok)
    parts = _head(f"Read aloud: {title}")
    parts += [
        f"<h1>{esc(title)}</h1>",
        f'<p class="muted">{esc(source)}: {len(read)} lines, {passed} pass the final -e '
        f"scansion validator ({passed / len(read):.2%}). "
        '<a href="index.html">All texts</a> · <a href="#key">Phoneme key</a></p>',
        f'<p class="notice">{esc(speech.NOTICE)}</p>',
        '<p class="muted">Final -e: <span class="e-sounded">e</span> counted, '
        '<span class="e-elided">e</span> elided, <span class="e-lineend">e</span> kept at the '
        "line end. Pattern: <b>/</b> stressed and <b>x</b> unstressed syllable of a longer "
        "word (lexical stress from the transcriber), <b>·</b> a monosyllable (its stress depends "
        "on its place in the line and is not checked). The validator counts syllables; it does "
        "not check stress.</p>",
    ]
    for line, r in zip(lines, read, strict=True):
        cls = "ok" if r.ok else "fail"
        if line.stanza_line == 1:
            # the first line of a rhyme-royal stanza: a heavier rule marks the break
            cls += " st"
        verdict = f"{r.scan.syllables} ✓" if r.ok else f"{r.scan.syllables} ✗"
        title_attr = esc(r.kind or "; ".join(r.reasons), quote=True)
        parts.append(
            f'<div class="line {cls}" id="{esc(r.ref, quote=True)}">'
            f'<button class="play" type="button" aria-label="play {esc(r.ref, quote=True)}" '
            f'data-plan="{_plan_attr(r.plan)}">▶</button>'
            f'<span class="ref">{esc(r.ref)} <span class="v" title="{title_attr}">'
            f"{verdict}</span></span>"
            f'<span class="text">{line_html(r.text, r.scan)}</span>'
            f'<span class="ipa">{spoken_ipa_html(r.scan)}</span>'
            f'<span class="pat">{esc(syllable_pattern(r.scan))}</span>'
            + (f'<span class="why">{esc("; ".join(r.reasons))}</span>' if r.reasons else "")
            + "</div>"
        )
    examples = _examples(read)
    parts += [
        '<h2 id="key">Phoneme key</h2>',
        '<p class="muted">Every sound used on this page. The example is the first word in this '
        "text that uses it; its button plays that word.</p>",
        '<div class="scroll"><table><thead><tr><th></th><th>IPA</th><th>Sound</th>'
        "<th>Example</th></tr></thead><tbody>",
    ]
    for phone in speech.PHONES:
        if phone.symbol not in examples:
            continue
        word = examples[phone.symbol]
        parts.append(
            f'<tr><td><button class="play" type="button" aria-label="play {esc(word, quote=True)}"'
            f' data-plan="{_plan_attr(speech.plan_line(word, lexicon))}">▶</button></td>'
            f"<td>{esc(phone.symbol)}</td><td>{esc(phone.description)}</td>"
            f"<td>{esc(word)}</td></tr>"
        )
    parts += [
        "</tbody></table></div>",
        f"<script>{speech.player_js()}{_SCRIPT}</script>",
        "</main></body></html>",
    ]
    return "\n".join(parts) + "\n"


def render_index(entries: list[dict[str, object]]) -> str:
    """Index page linking each text's reader page."""
    esc = html.escape
    parts = _head("Read Chaucer aloud")
    parts += [
        "<h1>Read Chaucer aloud</h1>",
        "<p>Each page shows every line of one text with its IPA, its final -e decisions, its "
        "syllable pattern and its metrical verdict, and plays the line on request.</p>",
        f'<p class="notice">{esc(speech.NOTICE)}</p>',
        '<div class="scroll"><table><thead><tr><th>Text</th><th>Lines</th>'
        "<th>Pass the validator</th></tr></thead><tbody>",
    ]
    for e in entries:
        parts.append(
            f'<tr><td><a href="{esc(quote(str(e["href"])), quote=True)}">{esc(str(e["title"]))}</a>'
            f"</td><td>{e['lines']}</td><td>{e['passed']} ({e['rate']})</td></tr>"
        )
    parts += [
        "</tbody></table></div>",
        '<p class="muted">Text: W. W. Skeat (ed.), 1900, via Project Gutenberg #22120. '
        "IPA and scansion: this project's rule-based transcriber and final -e validator.</p>",
        "</main></body></html>",
    ]
    return "\n".join(parts) + "\n"


def build(paths: list[Path], out_dir: Path, lexicon: Lexicon | None = None) -> dict[str, str]:
    """Render a page per corpus file plus ``index.html``; returns ``{file name: html}``."""
    from .corpus import parse_corpus

    pages: dict[str, str] = {}
    entries: list[dict[str, object]] = []
    names = [STEMS.get(p.stem, p.stem) + ".html" for p in paths]
    if "index.html" in names:
        raise ValueError("a corpus file named 'index' would overwrite the index page; rename it")
    if dupes := sorted({n for n in names if names.count(n) > 1}):
        raise ValueError(f"two inputs would write the same page: {dupes}")
    for path, name in zip(paths, names, strict=True):
        lines = parse_corpus(path.read_bytes(), path.stem)
        title = TITLES.get(path.stem, path.stem)
        pages[name] = render_text(lines, title, path.name, lexicon)
        passed = sum(1 for line in lines if validate(scan_line(line.text, lexicon)).ok)
        entries.append(
            {
                "href": name,
                "title": title,
                "lines": len(lines),
                "passed": passed,
                "rate": f"{passed / len(lines):.2%}",
            }
        )
    pages["index.html"] = render_index(entries)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, page in pages.items():
        (out_dir / name).write_text(page, "utf-8")
    return pages
