"""Static HTML reader: hear and see how each line of a corpus text is read.

:func:`render_text` writes one self-contained page per corpus file. Every verse line shows

* the text, with each final -e marked by what the scansion validator did with it (counted,
  elided, kept at the line end), as in the report page;
* an optional literal word-by-word modern English gloss assembled from the glossary when every
  word of the line has a certain gloss (lines with any uncertain word show no gloss line and are
  counted; toggled on and off offline without network or script);
* the syllabified IPA from the transcriber, as spoken in the line (an elided -e is struck out);
* the syllable pattern: per counted syllable, ``/`` for the lexically stressed syllable of a
  word of more than one syllable, ``x`` for its other syllables, ``·`` for a monosyllable, whose
  stress depends on its place in the line and is not checked;
* the metrical verdict (10, or 11 with a feminine ending) and the reason when a line fails;
* a play button that renders the line with :mod:`chaucer.speech` in the browser.

Selecting a word (click, tap, or the keyboard: Tab to the text, arrow keys to move, Enter or Space
to open, Escape to close) opens a panel with its glossary entry (lemma, part of speech, every
sense; or the note that it is not glossed), the other lines it occurs on in this text and the
other texts, how it scans in this line (its syllables as spoken, which one bears the lexical
stress, what happened to its final -e) and, for the last word of a rhyming line, its rhyme
partners and the corpus rhyme evidence for its final -e. All of it is embedded in the page by
:func:`page_word_data`. :func:`unglossed_report` lists every form the pages show that the glossary
does not gloss.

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
from typing import Any
from urllib.parse import quote

from . import collation as collation_mod
from . import glossary as glossary_mod
from . import rhyme as rhyme_mod
from . import speech
from .corpus import LYRIC, SCHEMES, STANZAIC, CorpusLine, rhyme_units, runs
from .middle_english import Lexicon, scan_line, validate
from .middle_english.phonology import WORD_RE, normalize
from .middle_english.scansion import (
    ABSENT,
    ELIDED_H,
    ELIDED_VOWEL,
    LINE_END,
    PRONOUNCED,
    Scansion,
    WordScan,
)
from .render import RenderError, _word_html

TITLES = {
    "chaucer_gp_skeat": "The General Prologue",
    "chaucer_knt_skeat": "The Knight's Tale",
    "chaucer_mil_skeat": "The Miller's Prologue and Tale",
    "chaucer_rv_skeat": "The Reeve's Prologue and Tale",
    "chaucer_ck_skeat": "The Cook's Prologue and Tale",
    "chaucer_ml_skeat": "The Man of Law's Introduction, Prologue, Tale and Epilogue",
    "chaucer_wb_skeat": "The Wife of Bath's Prologue and Tale",
    "chaucer_fr_skeat": "The Friar's Prologue and Tale",
    "chaucer_sum_skeat": "The Summoner's Prologue and Tale",
    "chaucer_cl_skeat": "The Clerk's Prologue, Tale and Envoy",
    "chaucer_mer_skeat": "The Merchant's Prologue, Tale and Epilogue",
    "chaucer_sq_skeat": "The Squire's Prologue and Tale",
    "chaucer_fkl_skeat": "The Franklin's Prologue and Tale",
    "chaucer_phy_skeat": "The Physician's Tale",
    "chaucer_pard_skeat": "The Pardoner's Introduction, Prologue and Tale",
    "chaucer_shp_skeat": "The Shipman's Tale",
    "chaucer_pri_skeat": "The Prioress's Prologue and Tale",
    "chaucer_th_skeat": "The Prologue to Sir Thopas and Sir Thopas",
    "chaucer_mel_skeat": "The Prologue to Melibee and the Tale of Melibee",
    "chaucer_mk_skeat": "The Monk's Prologue and Tale",
    "chaucer_npt_skeat": "The Nun's Priest's Prologue, Tale and Epilogue",
    "chaucer_sn_skeat": "The Second Nun's Prologue and Tale",
    "chaucer_cy_skeat": "The Canon's Yeoman's Prologue and Tale",
    "chaucer_mcp_skeat": "The Manciple's Prologue and Tale",
    "chaucer_pars_skeat": "The Parson's Prologue and Tale and the Retraction",
    "chaucer_tc1_skeat": "Troilus and Criseyde, Book I",
    "chaucer_short_skeat": "The short poems",
}
# texts with a collated pair of manuscript witnesses (see chaucer.collation): a variants view each
VARIANT_TEXTS = frozenset({"chaucer_gp_skeat"})

STEMS = {
    "chaucer_gp_skeat": "gp",
    "chaucer_knt_skeat": "knt",
    "chaucer_mil_skeat": "mil",
    "chaucer_rv_skeat": "rv",
    "chaucer_ck_skeat": "ck",
    "chaucer_ml_skeat": "ml",
    "chaucer_wb_skeat": "wb",
    "chaucer_fr_skeat": "fr",
    "chaucer_sum_skeat": "sum",
    "chaucer_cl_skeat": "cl",
    "chaucer_mer_skeat": "mer",
    "chaucer_sq_skeat": "sq",
    "chaucer_fkl_skeat": "fkl",
    "chaucer_phy_skeat": "phy",
    "chaucer_pard_skeat": "pard",
    "chaucer_shp_skeat": "shp",
    "chaucer_pri_skeat": "pri",
    "chaucer_th_skeat": "th",
    "chaucer_mel_skeat": "mel",
    "chaucer_mk_skeat": "mk",
    "chaucer_npt_skeat": "npt",
    "chaucer_sn_skeat": "sn",
    "chaucer_cy_skeat": "cy",
    "chaucer_mcp_skeat": "mcp",
    "chaucer_pars_skeat": "pars",
}
# Committed texts outside the Canterbury Tales: read by name, never by the "every committed text"
# defaults, which are the Tales in STEMS.
OTHER_STEMS = {
    "chaucer_tc1_skeat": "tc1",
    "chaucer_short_skeat": "short",
}
# Every committed text's short name (file stem -> name used for pages and ids).
SHORT_NAMES = {**STEMS, **OTHER_STEMS}
# Texts whose reader page shows each stanza's form and rhyme scheme (see :func:`stanza_marks`).
STANZA_VIEW_TEXTS = frozenset(OTHER_STEMS)
# The parts of Troilus I and the short poems, with the titles Skeat gives them (corpus headers).
PART_TITLES = {
    "TC1": "Troilus and Criseyde, Book I",
    "ABC": "An A. B. C.",
    "Pity": "The Compleynte unto Pite",
    "Adam": "Chaucers Wordes unto Adam, his owne Scriveyn",
    "FormAge": "The Former Age",
    "Fort": "Fortune",
    "MercB": "Merciles Beaute: a triple roundel",
    "Ros": "To Rosemounde",
    "Truth": "Truth",
    "Gent": "Gentilesse",
    "Sted": "Lak of Stedfastnesse",
    "Scog": "Lenvoy de Chaucer a Scogan",
    "Buk": "Lenvoy de Chaucer a Bukton",
    "Ven": "The Compleynt of Venus",
    "Purse": "The Compleint of Chaucer to his empty Purse",
    "Prov": "Proverbs",
}

CSS = _CSS = """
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
.text{font-size:1.05rem}.mgloss,.ipa,.pat,.why{grid-column:3;font-size:.9rem}
.mgloss{font-size:.92rem;font-style:italic;color:var(--muted)}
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
.w{cursor:pointer}.w:hover{text-decoration:underline dotted}
.w:focus{outline:2px solid var(--accent);outline-offset:1px}
.w.sel{outline:2px solid var(--accent);background:var(--rule)}
#gloss{position:fixed;left:0;right:0;bottom:0;margin:0;padding:10px 16px;max-height:50vh;
overflow-y:auto;background:var(--accent);color:var(--bg);font-size:.95rem;z-index:2;
overflow-wrap:anywhere}
#gloss p{margin:2px 0}#gloss a{color:inherit}#gloss ol{margin:2px 0;padding-left:1.6em}
#gloss s{opacity:.7}#gloss .close{float:right;font:inherit;font-size:.85rem;color:inherit;
background:transparent;border:1px solid currentColor;border-radius:6px;padding:2px 8px;
margin:0 0 4px 8px;cursor:pointer}
#show-gloss{margin:0 6px 12px 0;vertical-align:middle;cursor:pointer}
label[for="show-gloss"]{display:inline-block;margin:0 0 12px;font-size:.92rem;cursor:pointer}
#show-gloss:not(:checked) ~ .line .mgloss{display:none}
.e-elided,.w-elided,.ipa s{text-decoration:line-through;color:var(--muted)}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{padding:4px 8px;border-top:1px solid var(--rule);text-align:left;vertical-align:top}
.scroll{overflow-x:auto}
@media (max-width:520px){.line{grid-template-columns:2.2em 1fr}
.text,.mgloss,.ipa,.pat,.why{grid-column:2}.v{grid-column:2}}
"""

_SCRIPT = """
const tip = document.getElementById("gloss");
function norm(s) {
  s = s.normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").toLowerCase();
  s = s.replace(/[þð]/g, "th").replace(/æ/g, "ae").replace(/^ȝ/, "y").replace(/ȝ/g, "gh");
  return s.replace(/[^a-z]/g, "");
}
const FINAL_E = {
  P: "sounded: counted as a syllable",
  V: "elided before the vowel of the next word: not counted",
  H: "elided before the h of the next word: not counted",
  L: "kept at the line end: sounded, giving a feminine ending",
  A: "no final -e",
};
const RHYME_KIND = {
  feminine: "feminine rhyme (on a closing schwa), as transcribed",
  masculine: "masculine rhyme, as transcribed",
  e_dependent: "rhymes only if a final -e is read otherwise than transcribed",
  no_ipa_rhyme: "no reading of the final -e makes the transcriptions rhyme",
};
const ORD = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth"];
function glossLine(form) {
  const g = WORDS.gloss[form];
  if (!g) return form + ": not yet glossed (needs verification)";
  return (g[0] || form) + (g[1] ? " (" + g[1] + ")" : "") + ": " + g[2].join("; ");
}
function details(raw, field, ref, last) {
  const form = norm(raw);
  const g = WORDS.gloss[form] || null;
  const [ipa, pattern, fe] = field.split("~");
  const o = WORDS.occ[form] || [1, [ref], []];
  const here = o[1].filter((r) => r !== ref).slice(0, HERE_LIMIT);
  const r = WORDS.rhyme[ref];
  const rhymes = last && r && r[0] === form ? r[1] : [];
  const stress = pattern.indexOf("/");
  let stressText;
  if (!pattern) stressText = "no syllable counted in this line";
  else if (pattern === "·")
    stressText = "one syllable; a monosyllable's stress depends on its place in the line "
      + "and is not checked";
  else
    stressText = pattern.length + " syllables, "
      + (stress < 0 ? "no lexical stress marked"
        : "lexical stress on the " + (ORD[stress] || stress + 1 + "th") + " syllable");
  return {
    form: form,
    glossed: g !== null,
    lemma: g ? g[0] : "",
    pos: g ? g[1] : "",
    senses: g ? g[2] : [],
    ipa: ipa,
    pattern: pattern,
    stress: stressText,
    finalE: FINAL_E[fe],
    here: here,
    more: Math.max(0, o[0] - 1 - here.length),
    elsewhere: o[2],
    rhymes: rhymes,
    evidence: rhymes.length && WORDS.evid[form] ? WORDS.evid[form] : null,
  };
}
function add(parent, tag, text, cls) {
  const e = document.createElement(tag);
  if (text) e.textContent = text;
  if (cls) e.className = cls;
  parent.appendChild(e);
  return e;
}
function link(parent, href, text) {
  const a = add(parent, "a", text);
  a.href = href;
  return a;
}
function row(parent, label) {
  const p = add(parent, "p");
  add(p, "b", label + ": ");
  return p;
}
function render(d, raw) {
  tip.textContent = "";
  const close = add(tip, "button", "Close", "close");
  close.type = "button";
  const h = add(tip, "p", "", "head");
  add(h, "b", raw);
  if (d.form !== raw) h.append(" (form " + d.form + ")");
  if (d.glossed) {
    row(tip, "Lemma").append(d.lemma || "not given (the form serves more than one word)");
    row(tip, "Part of speech").append(d.pos || "not given (the form serves more than one)");
    const p = row(tip, d.senses.length > 1 ? d.senses.length + " senses" : "Gloss");
    if (d.senses.length > 1) {
      const ol = add(p, "ol");
      d.senses.forEach((s) => add(ol, "li", s));
    } else p.append(d.senses[0]);
  } else {
    const p = row(tip, "Gloss");
    p.append("not in the glossary: needs verification, and no gloss is guessed. It is listed in ");
    link(p, "unglossed.tsv", "the report of unglossed words");
    p.append(".");
  }
  const sc = row(tip, "In this line");
  d.ipa.split(/([{][^}]*[}])/).forEach((piece) => {
    if (piece.startsWith("{")) add(sc, "s", piece.slice(1, -1));
    else if (piece) add(sc, "span", piece, "ipa");
  });
  sc.append(" " + (d.pattern ? d.pattern + " · " : "") + d.stress + ".");
  row(tip, "Final -e").append(d.finalE + ".");
  if (d.rhymes.length) {
    const p = row(tip, "Rhymes with");
    d.rhymes.forEach((x, n) => {
      if (n) p.append("; ");
      add(p, "i", x[1]);
      p.append(" (");
      link(p, "#" + x[0], x[0]);
      p.append(")" + (x[2] ? " on -" + x[2] : "") + ": " + RHYME_KIND[x[3]]);
      if (x[4]) p.append(" [" + x[4].split(",").join(", ").replace(/_/g, " ") + "]");
    });
    if (d.evidence) {
      row(tip, "Rhyme evidence for its final -e").append(
        d.evidence[0] + " (" + d.evidence[1] + " rhymes with -e words, " + d.evidence[2]
        + " with words without -e, across the texts read)");
    }
  }
  const here = row(tip, "Other lines here");
  if (!d.here.length) here.append("none");
  d.here.forEach((r, n) => {
    if (n) here.append(", ");
    link(here, "#" + r, r);
  });
  if (d.more) {
    here.append(" and " + d.more + " more (");
    link(here, GLOSSARY_HREF || "#key", "printable glossary");
    here.append(")");
  }
  const el = row(tip, "Elsewhere");
  if (!d.elsewhere.length) el.append("in no other text read here");
  d.elsewhere.forEach((x, n) => {
    if (n) el.append("; ");
    link(el, encodeURIComponent(x[0]) + ".html#" + x[2], WORDS.titles[x[0]] || x[0]);
    el.append(" (" + x[1] + (x[1] === 1 ? " line" : " lines") + ")");
  });
}
const WS = Array.from(document.querySelectorAll(".w"));
const AT = new Map(WS.map((w, n) => [w, n]));
let current = null;
function focusWord(w) {
  if (!w) return;
  if (current && current !== w) current.tabIndex = -1;
  w.tabIndex = 0;
  w.setAttribute("role", "button");
  current = w;
  w.focus();
}
function select(w) {
  const text = w.closest(".text");
  const words = Array.from(text.querySelectorAll(".w"));
  const n = words.indexOf(w);
  const fields = text.dataset.s.split("|");
  const last = words.slice(n + 1).every((x) => !norm(x.textContent));
  const ref = w.closest(".line").id;
  render(details(w.textContent, fields[n], ref, last), w.textContent);
  document.querySelectorAll(".w.sel").forEach((x) => x.classList.remove("sel"));
  w.classList.add("sel");
  tip.hidden = false;
  if (current !== w) focusWord(w);
  tip.querySelector(".close").focus();
}
function hide() {
  tip.hidden = true;
  document.querySelectorAll(".w.sel").forEach((x) => x.classList.remove("sel"));
}
if (WS.length) WS[0].tabIndex = 0;
document.addEventListener("mouseover", (e) => {
  const w = e.target.closest(".w");
  if (w && !w.title) w.title = glossLine(norm(w.textContent));
});
document.addEventListener("click", (e) => {
  const w = e.target.closest(".w");
  if (w) select(w);
  else if (e.target.closest("#gloss .close")) { hide(); if (current) current.focus(); }
  else if (!e.target.closest("#gloss")) hide();
});
function lineWord(w, step) {
  let line = w.closest(".line");
  do line = step > 0 ? line.nextElementSibling : line.previousElementSibling;
  while (line && !line.querySelector(".w"));
  return line ? line.querySelector(".w") : null;
}
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !tip.hidden) { hide(); if (current) current.focus(); return; }
<<<<<<< HEAD
  const targetWord = e.target.closest && e.target.closest(".w");
  const navigation = ["ArrowRight", "ArrowLeft", "ArrowDown", "ArrowUp", "Home", "End"]
    .includes(e.key);
  const w = targetWord || (navigation && !tip.hidden && e.target.closest &&
    e.target.closest("#gloss") ? current : null);
||||||| e89e69b
  const w = e.target.closest && e.target.closest(".w");
=======
  const onClose = e.target.closest && e.target.closest("#gloss .close");
  if (onClose && (e.key === "Enter" || e.key === " ")) {
    if (e.repeat) e.preventDefault();  // a held key must not close the panel it just opened
    return;
  }
  const w = onClose ? current : e.target.closest && e.target.closest(".w");
>>>>>>> origin/main
  if (!w) return;
  const n = AT.get(w);
  const line = Array.from(w.closest(".text").querySelectorAll(".w"));
  let to = null;
  if (e.key === "ArrowRight") to = WS[n + 1];
  else if (e.key === "ArrowLeft") to = WS[n - 1];
  else if (e.key === "ArrowDown") to = lineWord(w, 1);
  else if (e.key === "ArrowUp") to = lineWord(w, -1);
  else if (e.key === "Home") to = line[0];
  else if (e.key === "End") to = line[line.length - 1];
  else if (targetWord && (e.key === "Enter" || e.key === " ")) {
    e.preventDefault(); select(w); return;
  }
  else return;
  e.preventDefault();
  if (to) focusWord(to);
});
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
    verdict = validate(scan, line.feet)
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
    return " ".join(p for p in (word_pattern(w) for w in scan.words) if p)


def word_pattern(w: WordScan) -> str:
    """One word's marks in :func:`syllable_pattern` (empty when it counts no syllable)."""
    if w.syllables <= 0:
        return ""
    if w.syllables == 1:
        return "·"
    sylls = w.ipa.split(".")
    stressed = next((n for n, s in enumerate(sylls) if s.startswith("ˈ")), None)
    return "".join("/" if n == stressed else "x" for n in range(w.syllables))


# One letter per final -e status for the page data (decoded by the page script's FINAL_E).
FINAL_E_CODES = {PRONOUNCED: "P", ELIDED_VOWEL: "V", ELIDED_H: "H", LINE_END: "L", ABSENT: "A"}
# How many other lines of the same text the word panel lists before pointing to the glossary.
HERE_LIMIT = 50


def word_scan_field(w: WordScan) -> str:
    """``spoken IPA~pattern~final -e code`` for one word; silent IPA pieces are put in braces."""
    pieces = speech.spoken_pieces(w.ipa, w.syllables, speech.is_elided(w))
    ipa = "".join(f"{{{t}}}" if quiet else t for t, quiet in pieces)
    return f"{ipa}~{word_pattern(w)}~{FINAL_E_CODES[w.final_e]}"


def line_scan_data(scan: Scansion) -> str:
    """Every word's :func:`word_scan_field`, joined by ``|`` (the line's ``data-s`` attribute)."""
    return "|".join(word_scan_field(w) for w in scan.words)


def _senses(gloss: str) -> list[str]:
    return [s.strip() for s in gloss.split(";") if s.strip()]


def page_word_data(
    text_id: str,
    lines: list[CorpusLine],
    built_glossary: dict[str, Any],
    rhyme_index: dict[str, Any] | None = None,
    titles: dict[str, str] | None = None,
) -> dict[str, Any]:
    """What the word panel of ``text_id``'s page needs, for the forms that page uses.

    * ``gloss``: ``form -> [lemma, part of speech, [senses]]`` for every glossed form (empty
      lemma or part of speech where the glossary leaves them empty, as for a homograph);
    * ``occ``: ``form -> [lines in this text, [first refs here], [[text, lines, first ref]...]]``
      for every form, the refs here capped at :data:`HERE_LIMIT` + 1 (the current line may be
      among them), the other texts in the glossary's order;
    * ``rhyme``: ``ref -> [rhyme word, [[partner ref, partner word, sound, kind, flags]...]]``
      for every line of this text in a rhyme pair;
    * ``evid``: ``form -> [verdict, partners with -e, partners without]`` for each rhyme word of
      this text with a final -e question (its corpus rhyme evidence);
    * ``titles``: ``text id -> title`` for the texts ``occ`` names.
    """
    titles = titles or {}
    forms = sorted({f for line in lines for f in glossary_mod.words(line.text)})
    by_form = {e["form"]: e for e in built_glossary["entries"]}
    order = {t: n for n, t in enumerate(built_glossary["texts"])}
    gloss: dict[str, list[Any]] = {}
    occ: dict[str, list[Any]] = {}
    named: set[str] = set()
    for form in forms:
        entry = by_form[form]
        if entry["status"] == glossary_mod.SEEDED:
            gloss[form] = [entry["lemma"] or "", entry["pos"] or "", _senses(entry["gloss"])]
        here = [o["ref"] for o in entry["occurrences"] if o["text"] == text_id]
        first: dict[str, str] = {}
        lines_in: dict[str, int] = {}
        for o in entry["occurrences"]:
            if o["text"] == text_id:
                continue
            first.setdefault(o["text"], o["ref"])
            lines_in[o["text"]] = lines_in.get(o["text"], 0) + 1
        others = [[t, lines_in[t], first[t]] for t in sorted(first, key=order.__getitem__)]
        named.update(first)
        occ[form] = [len(here), here[: HERE_LIMIT + 1], others]
    rhymes: dict[str, list[Any]] = {}
    evid: dict[str, list[Any]] = {}
    if rhyme_index is not None:
        evidence = {w["word"]: w for w in rhyme_index["words"]}
        for p in rhyme_index["pairs"]:
            if p["text"] != text_id:
                continue
            flags = ",".join(p["flags"])
            for me, other in (("a", "b"), ("b", "a")):
                word = p[me]["word"]
                rhymes.setdefault(p[me]["ref"], [word, []])[1].append(
                    [p[other]["ref"], p[other]["word"], p["sound"] or "", p["kind"], flags]
                )
                if word in evidence and word not in evid:
                    w = evidence[word]
                    evid[word] = [w["verdict"], len(w["with_e"]), len(w["without_e"])]
    return {
        "gloss": gloss,
        "occ": occ,
        "rhyme": rhymes,
        "evid": dict(sorted(evid.items())),
        "titles": {t: titles.get(t, t) for t in sorted(named, key=order.__getitem__)},
    }


def unglossed_report(built_glossary: dict[str, Any]) -> str:
    """TSV of every form the glossary does not gloss: most frequent first, then alphabetical.

    Columns: ``form``, ``tokens``, ``lines``, ``texts`` (``text:tokens`` in the glossary's text
    order) and ``first`` (``text:ref`` of its first line).
    """
    order = built_glossary["texts"]
    rows = [e for e in built_glossary["entries"] if e["status"] != glossary_mod.SEEDED]
    rows.sort(key=lambda e: (-e["count"], e["form"]))
    out = ["form\ttokens\tlines\ttexts\tfirst"]
    for e in rows:
        texts = " ".join(f"{t}:{e['by_text'][t]}" for t in order if t in e["by_text"])
        first = e["occurrences"][0]
        out.append(
            f"{e['form']}\t{e['count']}\t{len(e['occurrences'])}\t{texts}\t"
            f"{first['text']}:{first['ref']}"
        )
    return "\n".join(out) + "\n"


def _script_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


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


def _head(title: str, extra_css: str = "") -> list[str]:
    return [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{html.escape(title)}</title>",
        f"<style>{_CSS}{extra_css}</style></head><body><main>",
    ]


# the marker on a line that links its entry in the variants view
_VARIANT_LINK_CSS = ".ref a.var{font-size:.75rem;white-space:nowrap}\n"

SKEAT_TALES = "W. W. Skeat (ed.), 1900, via Project Gutenberg #22120"

GLOSS_NOTICE = (
    "Literal word-by-word gloss: assembled mechanically from the glossary only for lines where "
    "every word has a certain gloss; lines with any uncertain word show no gloss line. "
    "This is not a free translation and is not presented as a published translation."
)


def literal_line_gloss(text: str, word_glosses: dict[str, str]) -> str | None:
    """Assemble a word-by-word modern English gloss when every word in ``text`` is glossed."""
    matches = list(WORD_RE.finditer(text))
    if not matches:
        return None
    if any(normalize(m.group(0)) not in word_glosses for m in matches):
        return None
    return WORD_RE.sub(lambda m: word_glosses[normalize(m.group(0))], text)


def gloss_coverage(lines: list[CorpusLine], word_glosses: dict[str, str]) -> dict[str, Any]:
    """Count lines with a complete literal gloss and lines omitted for uncertain words."""
    total = len(lines)
    glossed = sum(1 for line in lines if literal_line_gloss(line.text, word_glosses) is not None)
    return {
        "total_lines": total,
        "glossed_lines": glossed,
        "omitted_lines": total - glossed,
        "line_share": round(glossed / total, 4) if total else None,
    }


def glossed_line_html(text: str, scan: Scansion) -> str:
    """``text`` with each final -e marked (as in the report page) and each word in a gloss span."""
    matches = list(WORD_RE.finditer(text))
    if len(matches) != len(scan.words):
        raise RenderError(f"{text!r}: {len(matches)} words in text, {len(scan.words)} scanned")
    out: list[str] = []
    cursor = 0
    for match, word in zip(matches, scan.words, strict=True):
        out.append(html.escape(text[cursor : match.start()]))
        raw = match.group(0)
        inner = html.escape(raw) if word.final_e == ABSENT else _word_html(raw, word.final_e)
        out.append(f'<span class="w">{inner}</span>')
        cursor = match.end()
    out.append(html.escape(text[cursor:]))
    return "".join(out)


# ---------------------------------------------------------------------------
# Stanza forms and rhyme schemes (Troilus and the short poems)
# ---------------------------------------------------------------------------

# a rhyme pair's kind (chaucer.rhyme) -> the class that marks it, worst first when combined
_RHYME_CLASS = {
    "feminine": "rk-ok",
    "masculine": "rk-ok",
    "e_dependent": "rk-e",
    "no_ipa_rhyme": "rk-no",
}
_RHYME_RANK = {"rk-ok": 0, "rk-e": 1, "rk-no": 2, "rk-none": 3}
_RHYME_WORDS = {
    "rk-ok": "rhymes as transcribed",
    "rk-e": "rhymes only with a final -e read otherwise than transcribed",
    "rk-no": "no reading of the final -e makes the transcriptions rhyme",
    "rk-none": "not in the rhyme index",
}
_METRE = {4: "tetrameter", 5: "pentameter", 3: "trimeter", 2: "dimeter"}
_FIXED_NAMES = {
    "rhyme_royal": "rhyme royal",
    "monk_stanza": "eight-line ballade stanza",
    "sixain": "six-line stanza",
    "tail_rhyme": "tail-rhyme stanza",
}

STANZA_CSS = """
.stanza{margin:18px 0 0;padding:6px 0 2px;border-top:3px double var(--rule);font-size:.9rem;
color:var(--muted)}
.stanza+.line.st{border-top:1px solid var(--rule);margin-top:0}
.stanza .sname{color:var(--fg);font-weight:bold}
.scheme b,.rl{font-family:ui-monospace,Menlo,monospace;font-weight:bold;padding:0 3px;
border-radius:3px;color:var(--fg)}
.rk-ok{background:var(--sound)}.rk-e{background:var(--lineend)}
.rk-no{outline:1px dashed var(--bad);color:var(--bad)!important}
.rk-none{outline:1px dotted var(--muted)}
.rl{font-size:.8rem;margin-left:2px}
"""


def stanza_name(form: str, scheme: str, feet: str, envoy: bool = False) -> str:
    """A stanza's form as a reader names it: the fixed forms by their names; a declared (lyric
    or tail-rhyme) stanza by its scheme and metre, ``envoy`` when it closes its poem in a
    scheme of its own."""
    if form in _FIXED_NAMES and form not in (LYRIC, "tail_rhyme"):
        return _FIXED_NAMES[form]
    if envoy:
        return "envoy"
    uniform = len(set(feet)) == 1
    if form == LYRIC and uniform and feet[0] == "5":
        if scheme == SCHEMES["rhyme_royal"]:
            return "rhyme royal"
        if len(scheme) == 8 and scheme.startswith("ababb"):
            return "eight-line ballade stanza"
        if len(scheme) == 13:
            return "roundel"
    if form == LYRIC and len(scheme) == 4 and uniform:
        return f"{_METRE.get(int(feet[0]), feet[0] + '-foot')} quatrain"
    return _FIXED_NAMES.get(form, f"{len(scheme)}-line stanza")


def _metre(feet: str) -> str:
    if len(set(feet)) == 1:
        return _METRE.get(int(feet[0]), f"{feet[0]} feet")
    return "feet " + feet


def stanza_marks(
    text_id: str, lines: list[CorpusLine], rhyme_index: dict[str, Any] | None
) -> dict[str, Any]:
    """What a reader page shows of each stanza's form and rhyme scheme.

    Every stanza of a stanzaic part is named (:func:`stanza_name`) and its scheme is spelled out
    letter by letter, each letter marked by the rhyme index's verdict on that rhyme's pairs in
    this stanza (the worst of them: as transcribed, only with a final -e read otherwise, or no
    rhyme in the IPA), and each line carries its own letter, marked by its own pairs. Returns
    ``heads`` (first ref of a stanza -> its heading HTML), ``badges`` (ref -> the line's letter
    HTML) and ``parts`` (one summary row per stanzaic part, in order).
    """
    esc = html.escape
    pairs: dict[tuple[str, str], dict[str, Any]] = {}
    for p in (rhyme_index or {}).get("pairs", []):
        if p["text"] == text_id:
            pairs[(p["a"]["ref"], p["b"]["ref"])] = p
    heads: dict[str, str] = {}
    badges: dict[str, str] = {}
    parts: list[dict[str, Any]] = []
    for part, run in runs(lines):
        form = run[0].form
        if form not in STANZAIC:
            continue
        units = rhyme_units(run)
        kinds: dict[str, int] = {"rk-ok": 0, "rk-e": 0, "rk-no": 0, "rk-none": 0}
        named: list[list[Any]] = []  # [name, scheme, count] in order of first use
        for n, unit in enumerate(units):
            first = unit[0]
            scheme = first.scheme or SCHEMES[form]
            feet = "".join(str(ln.feet) for ln in unit)
            previous = units[n - 1][0].scheme if n else None
            envoy = form == LYRIC and n > 0 and n == len(units) - 1 and scheme != previous
            name = stanza_name(form, scheme, feet, envoy)
            if named and named[-1][0] == name and named[-1][1] == scheme:
                named[-1][2] += 1
            else:
                named.append([name, scheme, 1])
            line_cls: dict[str, list[str]] = {ln.ref: [] for ln in unit}
            line_partners: dict[str, list[str]] = {ln.ref: [] for ln in unit}
            letter_cls: dict[str, list[str]] = {}
            complete = len(unit) == len(scheme)
            if complete:
                last: dict[str, CorpusLine] = {}
                for letter, ln in zip(scheme, unit, strict=True):
                    if letter in last:
                        a = last[letter]
                        p = pairs.get((a.ref, ln.ref))
                        cls = _RHYME_CLASS[p["kind"]] if p else "rk-none"
                        kinds[cls] += 1
                        letter_cls.setdefault(letter, []).append(cls)
                        for me, other in ((a, ln), (ln, a)):
                            line_cls[me.ref].append(cls)
                            line_partners[me.ref].append(other.ref)
                    last[letter] = ln
            counts: dict[str, int] = {}
            for cls_list in letter_cls.values():
                for cls in cls_list:
                    counts[cls] = counts.get(cls, 0) + 1
            letters = []
            for letter in scheme:
                cls_list = letter_cls.get(letter, [])
                cls = max(cls_list, key=_RHYME_RANK.__getitem__) if cls_list else "rk-none"
                note = f"{letter}: {_RHYME_WORDS[cls]}" if cls_list else f"{letter}: unpaired"
                letters.append(f'<b class="{cls}" title="{esc(note, quote=True)}">{letter}</b>')
            summary = "; ".join(
                f"{counts[c]} {_RHYME_WORDS[c]}"
                for c in ("rk-ok", "rk-e", "rk-no", "rk-none")
                if counts.get(c)
            )
            total = sum(counts.values())
            pair_note = (
                f"{total} rhyme pair{'s' if total != 1 else ''}: {summary}"
                if complete
                else f"incomplete: {len(unit)} of {len(scheme)} lines, no rhyme pairs"
            )
            sid = f"stanza-{first.ref}"
            heads[first.ref] = (
                f'<p class="stanza" id="{esc(sid, quote=True)}" lang="enm"><span class="sname">'
                f"{esc(part)} stanza {first.stanza}: {esc(name)}</span> "
                f'<span class="scheme" aria-label="rhyme scheme {scheme}">{"".join(letters)}'
                f"</span> · {esc(_metre(feet))} · {esc(pair_note)}</p>"
            )
            for letter, ln in zip(scheme, unit, strict=False):
                cls_list = line_cls[ln.ref]
                cls = max(cls_list, key=_RHYME_RANK.__getitem__) if cls_list else "rk-none"
                with_ = ", ".join(line_partners[ln.ref])
                note = (
                    f"rhyme {letter} with {with_}: {_RHYME_WORDS[cls]}"
                    if with_
                    else f"rhyme {letter}: unpaired"
                )
                badges[ln.ref] = (
                    f'<span class="rl {cls}" title="{esc(note, quote=True)}">{letter}</span>'
                )
        parts.append(
            {
                "part": part,
                "title": PART_TITLES.get(part, part),
                "first": run[0].ref,
                "lines": len(run),
                "stanzas": len(units),
                "forms": [(name, scheme, count) for name, scheme, count in named],
                "pairs": {c[3:]: kinds[c] for c in ("rk-ok", "rk-e", "rk-no", "rk-none")},
            }
        )
    return {"heads": heads, "badges": badges, "parts": parts}


def forms_summary(parts: list[dict[str, Any]]) -> str:
    """The stanzas of a text by form, in order of first use: ``156 rhyme royal``."""
    counts: dict[str, int] = {}
    for p in parts:
        for name, _scheme, count in p["forms"]:
            counts[name] = counts.get(name, 0) + count
    return ", ".join(f"{n} {name}" for name, n in counts.items())


def stanza_table_html(parts: list[dict[str, Any]]) -> list[str]:
    """The table of a page's stanzaic parts: title, forms in order, lines, rhyme pairs."""
    esc = html.escape
    out = [
        '<h2 id="forms">Stanza forms</h2>',
        '<p class="muted">Each stanza opens with its form and its rhyme scheme. Every letter is '
        "marked by the rhyme index's verdict on that rhyme's pairs in the stanza: "
        '<b class="rl rk-ok">a</b> rhymes as transcribed, <b class="rl rk-e">a</b> rhymes only '
        'with a final -e read otherwise than transcribed, <b class="rl rk-no">a</b> no reading of '
        "the final -e makes the transcriptions rhyme. Each line carries its own letter, marked by "
        "its own pairs (hover for its partners).</p>",
        '<div class="scroll"><table><thead><tr><th>Part</th><th>Forms</th><th>Lines</th>'
        "<th>Rhyme pairs</th></tr></thead><tbody>",
    ]
    for p in parts:
        forms = "; ".join(
            f"{count} × {esc(name)} ({scheme})" if count > 1 else f"{esc(name)} ({scheme})"
            for name, scheme, count in p["forms"]
        )
        pairs = p["pairs"]
        total = sum(pairs.values())
        pair_cell = (
            f"{total}: {pairs['ok']} as transcribed, {pairs['e']} only with -e read otherwise, "
            f"{pairs['no']} no IPA rhyme"
        )
        if pairs["none"]:
            pair_cell += f", {pairs['none']} not indexed"
        out.append(
            f'<tr><td><a href="#{esc("stanza-" + p["first"], quote=True)}">{esc(p["title"])}</a>'
            f" ({esc(p['part'])})</td><td>{forms}</td><td>{p['lines']}</td>"
            f"<td>{pair_cell}</td></tr>"
        )
    out.append("</tbody></table></div>")
    return out


def render_text(
    lines: list[CorpusLine],
    title: str,
    source: str,
    lexicon: Lexicon | None = None,
    word_data: dict[str, Any] | None = None,
    glossary_href: str | None = None,
    line_glosses: dict[str, str] | None = None,
    variants_href: str | None = None,
    variant_refs: set[str] | None = None,
    stanzas: dict[str, Any] | None = None,
    study_links: tuple[str, str] | None = None,
) -> str:
    """One self-contained reader page for a corpus text.

    With ``study_links`` (the text's vocabulary study list and its IPA table), the page links
    both beside the printable glossary.

    ``word_data`` is :func:`page_word_data` for this text: a word shows its gloss on hover, and
    selecting it (click, tap, or Enter on the focused word) opens the word panel. Without it the
    page is built from these lines alone, with no glosses and no rhymes. ``line_glosses`` maps
    normalised forms to short literal glosses; lines where every word is glossed carry a parallel
    literal gloss line below the Middle English text.

    With ``variants_href``, the page links the manuscript variants view, and every line in
    ``variant_refs`` carries a link to its entry there.

    With ``stanzas`` (:func:`stanza_marks` for these lines), the page opens with a table of its
    stanza forms, each stanza with a heading that names its form and marks its rhyme scheme from
    the rhyme index, and each line with its rhyme letter.
    """
    esc = html.escape
    read = [read_line(line, lexicon) for line in lines]
    passed = sum(1 for r in read if r.ok)
    if word_data is None:
        word_data = page_word_data("text", lines, glossary_mod.build([("text", lines)], {}))
    line_glosses = line_glosses or {}
    tokens = [normalize(w) for line in lines for w in WORD_RE.findall(line.text)]
    glossed = sum(1 for t in tokens if t in word_data["gloss"])
    per_line_gloss = [literal_line_gloss(r.text, line_glosses) for r in read]
    glossed_lines = sum(1 for g in per_line_gloss if g is not None)
    omitted_lines = len(read) - glossed_lines
    pass_rate = f"{passed / len(read):.2%}" if read else "0.00%"
    token_share = f"{glossed / len(tokens):.2%}" if tokens else "0.00%"
    line_share = f"{glossed_lines / len(read):.2%}" if read else "0.00%"
    gloss_link = (
        f' · <a href="{esc(glossary_href, quote=True)}">Printable glossary</a>'
        if glossary_href
        else ""
    )
    variant_refs = variant_refs or set()
    if variants_href:
        gloss_link += f' · <a href="{esc(variants_href, quote=True)}">Manuscript variants</a>'
    if study_links:
        vocab_href, ipa_href = study_links
        gloss_link += (
            f' · <a href="{esc(vocab_href, quote=True)}">Vocabulary study list</a>'
            f' · <a href="{esc(ipa_href, quote=True)}">IPA table</a>'
        )

    extra_css = (_VARIANT_LINK_CSS if variants_href else "") + (STANZA_CSS if stanzas else "")
    parts = _head(f"Read aloud: {title}", extra_css)
    parts += [
        f"<h1>{esc(title)}</h1>",
        f'<p class="muted">{esc(source)}: {len(read)} lines, {passed} pass the final -e '
        f"scansion validator ({pass_rate}). "
        '<a href="index.html">All texts</a> · <a href="#key">Phoneme key</a>'
        f"{gloss_link}</p>",
        f'<p class="muted">Glosses: hover over a word, or tap it. {glossed} of {len(tokens)} '
        f"word tokens ({token_share}) have a gloss; the rest are marked as needing "
        'verification, none is guessed, and every one is listed in <a href="unglossed.tsv">'
        "the report of unglossed words</a>.</p>",
        '<p class="muted">Select a word to see its gloss, part of speech and senses, the other '
        "lines it occurs on, how it scans in this line (syllables as spoken, lexical stress, "
        "final -e) and, at the line end, what it rhymes with. Click or tap it; or Tab to the "
        "text, move with the arrow keys (Home and End for the ends of a line), open with Enter "
        "or Space and close with Escape. Everything is in this page: nothing is fetched.</p>",
        f'<p class="muted">Literal gloss lines: {glossed_lines} of {len(read)} lines '
        f"({line_share}) have every word glossed; {omitted_lines} lines with an uncertain word "
        "show no gloss line.</p>",
        f'<p class="notice">{esc(speech.NOTICE)}</p>',
        f'<p class="notice">{esc(GLOSS_NOTICE)}</p>',
        '<p class="muted">Final -e: <span class="e-sounded">e</span> counted, '
        '<span class="e-elided">e</span> elided, <span class="e-lineend">e</span> kept at the '
        "line end. Pattern: <b>/</b> stressed and <b>x</b> unstressed syllable of a longer "
        "word (lexical stress from the transcriber), <b>·</b> a monosyllable (its stress depends "
        "on its place in the line and is not checked). The validator counts syllables; it does "
        "not check stress.</p>",
        '<input id="show-gloss" type="checkbox" checked>'
        '<label for="show-gloss">Show literal word-by-word gloss line</label>',
    ]
    if variants_href:
        parts.append(
            f'<p class="muted">Hengwrt and Ellesmere differ in substance on {len(variant_refs)} '
            f"of these lines; each is marked <b>E/Hg</b> and links to the variants view.</p>"
        )
    heads: dict[str, str] = {}
    badges: dict[str, str] = {}
    if stanzas:
        heads, badges = stanzas["heads"], stanzas["badges"]
        parts += stanza_table_html(stanzas["parts"])
    for line, r, mgloss in zip(lines, read, per_line_gloss, strict=True):
        if line.ref in heads:
            parts.append(heads[line.ref])
        cls = "ok" if r.ok else "fail"
        if line.stanza_line == 1:
            # the first line of a stanza (rhyme royal or sixain): a heavier rule marks the break
            cls += " st"
        verdict = f"{r.scan.syllables} ✓" if r.ok else f"{r.scan.syllables} ✗"
        title_attr = esc(r.kind or "; ".join(r.reasons), quote=True)
        gloss_span = f'<span class="mgloss">{esc(mgloss)}</span>' if mgloss is not None else ""
        parts.append(
            f'<div class="line {cls}" id="{esc(r.ref, quote=True)}" lang="enm">'
            f'<button class="play" type="button" aria-label="play {esc(r.ref, quote=True)}" '
            f'data-plan="{_plan_attr(r.plan)}">▶</button>'
            f'<span class="ref">{esc(r.ref)} <span class="v" title="{title_attr}">'
            f"{verdict}</span>"
            + (
                f' <a class="var" href="{esc(variants_href, quote=True)}#'
                f'{esc(r.ref, quote=True)}" title="Hengwrt and Ellesmere differ here">E/Hg</a>'
                if variants_href and r.ref in variant_refs
                else ""
            )
            + (f" {badges[r.ref]}" if r.ref in badges else "")
            + "</span>"
            f'<span class="text" data-s="{esc(line_scan_data(r.scan), quote=True)}">'
            f"{glossed_line_html(r.text, r.scan)}</span>"
            f"{gloss_span}"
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
        '<div id="gloss" role="region" aria-label="Word details" aria-live="polite" hidden></div>',
        f"<script>const WORDS = {_script_json(word_data)};\n"
        f"const HERE_LIMIT = {HERE_LIMIT};\n"
        f"const GLOSSARY_HREF = {_script_json(glossary_href)};"
        f"{speech.player_js()}{_SCRIPT}</script>",
        "</main></body></html>",
    ]
    return "\n".join(parts) + "\n"


def render_index(
    entries: list[dict[str, object]],
    coverage: dict[str, Any] | None = None,
    source_note: str | None = None,
    variants: list[dict[str, object]] | None = None,
) -> str:
    """Index page linking each text's reader page and each manuscript variants view;
    ``coverage`` is the glossary's overall one.

    ``source_note`` names the edition the texts were read from (default: Skeat's Canterbury
    Tales, Project Gutenberg #22120).
    """
    esc = html.escape
    total_lines = sum(int(e["lines"]) for e in entries)
    total_glossed = sum(int(e.get("glossed_lines", 0)) for e in entries)
    total_omitted = sum(int(e.get("omitted_lines", 0)) for e in entries)
    parts = _head("Read Chaucer aloud")
    parts += [
        "<h1>Read Chaucer aloud</h1>",
        "<p>Each page shows every line of one text with its IPA, its final -e decisions, its "
        "syllable pattern, its metrical verdict and an optional literal word-by-word gloss "
        "(only where every word is certain), and plays the line on request.</p>",
        f'<p class="notice">{esc(speech.NOTICE)}</p>',
        f'<p class="notice">{esc(GLOSS_NOTICE)}</p>',
        '<div class="scroll"><table><thead><tr><th>Text</th><th>Lines</th>'
        "<th>Pass the validator</th><th>Literal gloss lines</th>"
        "<th>No gloss (uncertain word)</th><th>Word forms not in the glossary</th>"
        + ("<th>Stanza forms</th>" if any("forms" in e for e in entries) else "")
        + "</tr></thead><tbody>",
    ]
    with_forms = any("forms" in e for e in entries)
    for e in entries:
        glossed_lines = int(e.get("glossed_lines", 0))
        omitted_lines = int(e.get("omitted_lines", 0))
        gloss_rate = str(e.get("gloss_rate", "0.00%"))
        parts.append(
            f'<tr><td><a href="{esc(quote(str(e["href"])), quote=True)}">{esc(str(e["title"]))}</a>'
            f"</td><td>{e['lines']}</td><td>{e['passed']} ({e['rate']})</td>"
            f"<td>{glossed_lines} ({gloss_rate})</td><td>{omitted_lines}</td>"
            f"<td>{int(e.get('unglossed', 0))}</td>"
            + (f"<td>{esc(str(e.get('forms', '')))}</td>" if with_forms else "")
            + "</tr>"
        )
    parts.append("</tbody></table></div>")
    if total_lines:
        parts.append(
            f'<p class="muted">Literal gloss coverage across all listed texts: '
            f"{total_glossed} of {total_lines} lines ({total_glossed / total_lines:.2%}) "
            f"have every word glossed; {total_omitted} lines have at least one uncertain word and "
            "show no gloss line.</p>"
        )
    if coverage is not None:
        missing = coverage["forms"] - coverage["glossed_forms"]
        parts.append(
            f'<p class="muted">Words missing from the glossary: {missing} of {coverage["forms"]} '
            f"word forms ({coverage['tokens'] - coverage['glossed_tokens']} of "
            f"{coverage['tokens']} tokens) have no gloss. Every one is listed, most frequent "
            'first, in <a href="unglossed.tsv">unglossed.tsv</a> (form, tokens, lines, tokens '
            "per text, first line). Selecting a word on a text page shows its gloss, part of "
            "speech, senses, other lines, rhyme and scansion in that line.</p>"
        )
    for v in variants or []:
        parts.append(
            f'<p><a href="{esc(quote(str(v["href"])), quote=True)}">{esc(str(v["title"]))}</a>: '
            f"{v['lines']} lines where the Hengwrt and Ellesmere manuscripts differ in substance, "
            "with the reading the text prints and what each variant does to the metre and the "
            "rhyme.</p>"
        )
    parts += [
        f'<p class="muted">Text: {esc(source_note or SKEAT_TALES)}. '
        "IPA and scansion: this project's rule-based transcriber and final -e validator.</p>",
        "</main></body></html>",
    ]
    return "\n".join(parts) + "\n"


def build(
    paths: list[Path],
    out_dir: Path,
    lexicon: Lexicon | None = None,
    seed: dict[str, glossary_mod.Gloss] | None = None,
) -> dict[str, str]:
    """Render a page per corpus file, ``index.html`` and ``unglossed.tsv`` into ``out_dir``;
    returns ``{file name: content}`` (see :func:`build_pages`)."""
    pages = build_pages(paths, lexicon, seed)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, page in pages.items():
        (out_dir / name).write_text(page, "utf-8")
    return pages


def build_pages(
    paths: list[Path],
    lexicon: Lexicon | None = None,
    seed: dict[str, glossary_mod.Gloss] | None = None,
    source_note: str | None = None,
) -> dict[str, str]:
    """A page per corpus file, ``index.html`` and ``unglossed.tsv``, as ``{file name: content}``.

    Glosses come from the seed glossary (packaged by default) over all the given files, rhymes
    from :func:`chaucer.rhyme.build` over them (none when they hold no rhyme pair); each page
    links to ``../glossary/<page>``, the printable glossary ``chaucer glossary`` writes; the
    pages of Troilus and the short poems also link ``../vocabulary/<page>`` and
    ``../ipa/<text>.tsv``, their study list and IPA table.
    ``unglossed.tsv`` is :func:`unglossed_report`: every form the pages show without a gloss.
    """
    from .corpus import parse_corpus

    pages: dict[str, str] = {}
    entries: list[dict[str, object]] = []
    names = [SHORT_NAMES.get(p.stem, p.stem) + ".html" for p in paths]
    every = names + [
        n.removesuffix(".html") + "-variants.html"
        for p, n in zip(paths, names, strict=True)
        if p.stem in VARIANT_TEXTS
    ]
    if "index.html" in names:
        raise ValueError("a corpus file named 'index' would overwrite the index page; rename it")
    if dupes := sorted({n for n in every if every.count(n) > 1}):
        raise ValueError(f"two inputs would write the same page: {dupes}")
    texts = [
        (n.removesuffix(".html"), parse_corpus(p.read_bytes(), p.stem))
        for p, n in zip(paths, names, strict=True)
    ]
    built_glossary = glossary_mod.build(texts, glossary_mod.load_seed() if seed is None else seed)
    line_glosses = glossary_mod.literal_gloss_map(built_glossary)
    try:
        rhyme_index: dict[str, Any] | None = rhyme_mod.build(texts, lexicon)
    except rhyme_mod.RhymeError:
        rhyme_index = None  # no rhyme pair in the input (prose, or single lines)
    titles = {t: TITLES.get(p.stem, p.stem) for p, (t, _) in zip(paths, texts, strict=True)}
    variants: list[dict[str, object]] = []
    for (path, name), (text_id, lines) in zip(zip(paths, names, strict=True), texts, strict=True):
        title = TITLES.get(path.stem, path.stem)
        data = page_word_data(text_id, lines, built_glossary, rhyme_index, titles)
        variants_href = None
        refs: set[str] = set()
        marks = (
            stanza_marks(text_id, lines, rhyme_index) if path.stem in STANZA_VIEW_TEXTS else None
        )
        if path.stem in VARIANT_TEXTS:
            variants_href = name.removesuffix(".html") + "-variants.html"
            # an excerpt of the text collates only the lines it has
            report = collation_mod.build(lines, lexicon=lexicon, excerpt=True)
            refs = set(collation_mod.variant_refs(report))
            pages[variants_href] = collation_mod.render_html(report, _CSS, name)
            variants.append(
                {
                    "href": variants_href,
                    "title": f"{title}: Hengwrt and Ellesmere",
                    "lines": len(refs),
                }
            )
        pages[name] = render_text(
            lines,
            title,
            path.name,
            lexicon,
            data,
            f"../glossary/{quote(name)}",
            line_glosses,
            variants_href,
            refs,
            marks,
            # Troilus and the short poems: their study list and IPA table sit beside their
            # glossary under other/ (chaucer vocabulary and chaucer pronounce write them there)
            (f"../vocabulary/{quote(name)}", f"../ipa/{quote(text_id)}.tsv")
            if path.stem in OTHER_STEMS
            else None,
        )
        passed = sum(1 for line in lines if validate(scan_line(line.text, lexicon), line.feet).ok)
        cov = gloss_coverage(lines, line_glosses)
        entries.append(
            {
                "href": name,
                "title": title,
                "lines": len(lines),
                "passed": passed,
                "rate": f"{passed / len(lines):.2%}",
                "glossed_lines": cov["glossed_lines"],
                "omitted_lines": cov["omitted_lines"],
                "gloss_rate": f"{cov['glossed_lines'] / len(lines):.2%}" if lines else "0.00%",
                "unglossed": len(data["occ"]) - len(data["gloss"]),
            }
        )
        if marks is not None:
            entries[-1]["forms"] = forms_summary(marks["parts"])
    unglossed = unglossed_report(built_glossary)
    pages["index.html"] = render_index(
        entries, built_glossary["coverage"]["all"], source_note, variants
    )
    pages["unglossed.tsv"] = unglossed
    return pages
