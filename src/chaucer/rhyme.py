"""Rhyme index over the committed corpus, and what the rhymes say about final -e.

Every rhyme pair (couplet lines 1-2, 3-4, ... of each part; in a rhyme-royal part the stanza's
ababbcc pairs 1-3, 2-4, 4-5, 6-7, in a sixain its ababcb pairs 1-3, 2-4, 4-6, in the Monk's
stanza its ababbcbc pairs 1-3, 2-4, 4-5, 5-7, 6-8, and in a tail-rhyme stanza the pairs of its
declared scheme, from :func:`chaucer.corpus.rhyme_pairs`; prose has none) is listed with its two
lines and grouped by rhyme sound. The sound is the transcriber's rhyme
(:func:`chaucer.validation.rhyme_key`: the last full vowel and everything after it, IPA without
stress or length marks), so the grouping inherits the transcriber's limits.

Each rhyme word has a final -e question when its spelling ends in an -e after another vowel (the
transcriber's final -e) or the lexicon gives it one. Such a word has two possible endings, with
the -e sounded (a closing schwa) and with it silent; the word's *transcribed* ending is the one the
lexicon and rules choose. A pair is classified by the endings that make it rhyme:

``feminine``
    rhymes as transcribed, on a closing schwa (``sote`` / ``rote``);
``masculine``
    rhymes as transcribed, with no closing schwa (``licour`` / ``flour``);
``e_dependent``
    does not rhyme as transcribed but would with a final -e sounded where the transcription
    leaves it silent (flag ``rhymes_if_e_sounded``) or silent where it is sounded (flag
    ``rhymes_if_e_silent``); ``repairs`` names each choice (``were`` / ``gere`` has both);
``no_ipa_rhyme``
    no choice of endings rhymes: a vowel quality or length the transcriber guesses differently on
    the two sides, an eye rhyme, or a word whose -e the spelling hides (GP.9-10 ``melodye`` /
    ``ye``, "eye").

Chaucer's rhymes are the standard evidence for his final -e: words with an etymological final -e
rhyme with each other, not with words that never had one. :func:`word_evidence` counts, for every
rhyme word with a final -e question, its partners that rhyme with both -e sounded (partners with
an -e of their own) and its partners that rhyme only if its own -e is silent (partners with none).
Rhymes of a word with itself prove nothing and are left out, and so are pairs that do not rhyme in
the IPA at all. :func:`lexicon_check` sets that evidence against every lexicon entry that decides a
final -e and reports agreement or conflict with the line references. For a conflict it also
re-scans every corpus line containing the word with the entry's decision reversed. The rhymes speak
only for the line end; a lexicon entry is global and was chosen for medial clipping (Skeat, *Notes*,
Introduction, §§ 19 and 21). So a change is called for only when the rhyme evidence is
unambiguous: every usable rhyme points one way, from at least two different partners, and the
reversal breaks no line that scans now.

Outputs are deterministic: :func:`dumps` for JSON (one pair per line) and :func:`render_html` for a
self-contained page with no scripts.
"""

from __future__ import annotations

import html
import json
from collections import defaultdict
from dataclasses import dataclass, replace
from typing import Any

from .corpus import CorpusLine, rhyme_pairs
from .middle_english.lexicon import LexEntry, Lexicon, merge
from .middle_english.phonology import analyze, normalize, tokenize
from .middle_english.scansion import scan_line, validate
from .validation import rhyme_key, words

SCHEMA = "chaucer.rhyme-index/1"

FEMININE = "feminine"
MASCULINE = "masculine"
E_DEPENDENT = "e_dependent"
NO_IPA_RHYME = "no_ipa_rhyme"
KINDS = (FEMININE, MASCULINE, E_DEPENDENT, NO_IPA_RHYME)
E_SOUNDED = "rhymes_if_e_sounded"
E_SILENT = "rhymes_if_e_silent"

SOUNDED = "sounded"
SILENT = "silent"
NONE = "none"

# verdicts of the rhyme evidence for one word's final -e
WITH_E = "rhymes with -e words"
WITHOUT_E = "rhymes with words without -e"
MIXED = "mixed"
NO_EVIDENCE = "no rhyme evidence"

AGREES = "agrees"
CONFLICTS = "conflicts"
MIN_PARTNERS = 2


class RhymeError(ValueError):
    """Raised for unusable input (duplicate or reserved text ids, no rhyme pairs)."""


@dataclass(frozen=True)
class Ending:
    """The rhyme ending of one word, as transcribed and with its final -e sounded or silent."""

    word: str
    transcribed: str
    final_e: str  # SOUNDED or SILENT (as transcribed) when the word has a final -e, else NONE
    sounded: str | None
    silent: str | None

    def options(self) -> dict[str, str]:
        """``status -> ending`` for every reading of the word's final -e."""
        if self.final_e == NONE:
            return {NONE: self.transcribed}
        assert self.sounded is not None and self.silent is not None
        return {SOUNDED: self.sounded, SILENT: self.silent}


def spelled_final_e(word: str) -> bool:
    """True when the spelling ends in an -e after another vowel (the transcriber's final -e)."""
    units = tokenize(word)
    return bool(units) and units[-1].final_e


def ending(word: str, lexicon: Lexicon | None = None) -> Ending:
    """The rhyme ending of ``word`` and, if it has a final -e, its two readings."""
    lex = merge(lexicon)
    form = normalize(word)
    key = rhyme_key(form, lex)
    phon = analyze(form, lex)
    if not (spelled_final_e(form) or phon.final_e):
        return Ending(form, key, NONE, None, None)
    # the rule IPA keeps a final -e's schwa even when a lexicon entry silences the -e
    bare = key[:-1] if key.endswith("ə") else key
    if phon.final_e:
        return Ending(form, bare + "ə", SOUNDED, bare + "ə", bare)
    return Ending(form, bare, SILENT, bare + "ə", bare)


def classify(a: Ending, b: Ending) -> dict[str, Any]:
    """Kind, rhyme sound, flags and repairs for a pair of rhyme endings."""
    if a.transcribed == b.transcribed:
        kind = FEMININE if a.transcribed.endswith("ə") else MASCULINE
        return {"kind": kind, "sound": a.transcribed, "flags": [], "repairs": []}
    combos = [
        (sa, sb, ka) for sa, ka in a.options().items() for sb, kb in b.options().items() if ka == kb
    ]
    if not combos:
        return {"kind": NO_IPA_RHYME, "sound": None, "flags": [], "repairs": []}
    flags: set[str] = set()
    repairs: list[str] = []
    for sa, sb, _ in combos:
        steps = []
        for end, status in ((a, sa), (b, sb)):
            if status == end.final_e:
                continue
            flags.add(E_SOUNDED if status == SOUNDED else E_SILENT)
            steps.append(f"{end.word} with its -e {status}")
        repairs.append(" and ".join(steps))
    # group under the reading with the most -e sounded (the feminine rhyme when there is one)
    sound = max(combos, key=lambda c: (c[0] == SOUNDED) + (c[1] == SOUNDED))[2]
    return {"kind": E_DEPENDENT, "sound": sound, "flags": sorted(flags), "repairs": repairs}


def _side(line: CorpusLine, end: Ending) -> dict[str, Any]:
    return {"ref": line.ref, "line": line.text, "word": end.word, "final_e": end.final_e}


def build(
    texts: list[tuple[str, list[CorpusLine]]], lexicon: Lexicon | None = None
) -> dict[str, Any]:
    """The rhyme index for ``texts`` (``(text id, lines)`` pairs, in order)."""
    ids = [text_id for text_id, _ in texts]
    if dupes := sorted({t for t in ids if ids.count(t) > 1}):
        raise RhymeError(f"two inputs have the same text id: {dupes}")
    if "all" in ids:
        raise RhymeError("text id 'all' is reserved for the overall summary; rename the file")
    lex = merge(lexicon)
    cache: dict[str, Ending] = {}

    def end_of(line: CorpusLine) -> Ending | None:
        found = words(line.text)
        if not found:
            return None
        if found[-1] not in cache:
            cache[found[-1]] = ending(found[-1], lex)
        return cache[found[-1]]

    pairs: list[dict[str, Any]] = []
    for text_id, lines in texts:
        for la, lb in rhyme_pairs(lines):
            ea, eb = end_of(la), end_of(lb)
            if ea is None or eb is None:
                continue
            row = {"text": text_id, "form": la.form, "a": _side(la, ea), "b": _side(lb, eb)}
            row["endings"] = [ea.transcribed, eb.transcribed]
            row.update(classify(ea, eb))
            pairs.append(row)
    if not pairs:
        raise RhymeError("no rhyme pairs in the input")
    evidence = word_evidence(pairs, cache)
    all_lines = [line for _, lines in texts for line in lines]
    return {
        "schema": SCHEMA,
        "texts": ids,
        "method": {
            "pairs": "couplets by part; rhyme royal by its ababbcc scheme (1-3, 2-4, 4-5, 6-7); "
            "sixain by its ababcb scheme (1-3, 2-4, 4-6); the Monk's stanza by its ababbcbc "
            "scheme (1-3, 2-4, 4-5, 5-7, 6-8); tail-rhyme by each stanza's declared scheme; "
            "prose is not paired",
            "sound": "transcriber's rhyme: last full vowel onward, IPA without stress or length",
            "final_e": "a word has a final -e question if its spelling ends in -e after another "
            "vowel or the lexicon gives it one; it is read with the -e sounded and silent",
            "evidence": "a partner with an -e of its own that rhymes with both sounded counts for "
            "the -e; a partner with no -e that rhymes only if the word's -e is silent counts "
            "against it; self-rhymes and pairs that do not rhyme in the IPA are not counted",
            "change_rule": f"a lexicon entry is changed only if every usable rhyme points one "
            f"way, from at least {MIN_PARTNERS} different partners, and reversing the entry "
            "breaks no line of the corpus that scans now",
        },
        "summary": {
            "all": _summary(pairs),
            **{t: _summary([p for p in pairs if p["text"] == t]) for t in ids},
        },
        "lexicon_check": lexicon_check(evidence, all_lines, lex),
        "sounds": _sounds(pairs),
        "words": evidence,
        "pairs": pairs,
    }


def _summary(pairs: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {"pairs": len(pairs)}
    for kind in KINDS:
        out[kind] = sum(p["kind"] == kind for p in pairs)
    for flag in (E_SOUNDED, E_SILENT):
        out[flag] = sum(flag in p["flags"] for p in pairs)
    # which sides of a pair that rhymes (as transcribed or repaired) have a final -e question
    pairing = {"e_with_e": 0, "e_with_none": 0, "none_with_none": 0}
    for p in pairs:
        if p["kind"] == NO_IPA_RHYME:
            continue
        has = (p["a"]["final_e"] != NONE) + (p["b"]["final_e"] != NONE)
        pairing[("none_with_none", "e_with_none", "e_with_e")[has]] += 1
    out["rhyming_pairs_by_final_e"] = pairing
    out["sounds"] = len({p["sound"] for p in pairs if p["sound"] is not None})
    return out


def _sounds(pairs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for p in pairs:
        if p["sound"] is not None:
            groups[p["sound"]].append(p)
    out = []
    for sound in sorted(groups):
        rows = groups[sound]
        out.append(
            {
                "sound": sound,
                "pairs": len(rows),
                "words": sorted({p[s]["word"] for p in rows for s in "ab"}),
                "refs": [p["a"]["ref"] for p in rows],
            }
        )
    return out


def word_evidence(pairs: list[dict[str, Any]], endings: dict[str, Ending]) -> list[dict[str, Any]]:
    """Rhyme evidence for the final -e of every rhyme word that has a final -e question."""
    rows: dict[str, dict[str, Any]] = {}
    for p in pairs:
        for me, other in (("a", "b"), ("b", "a")):
            word, partner = p[me]["word"], p[other]["word"]
            end = endings[word]
            if end.final_e == NONE:
                continue
            row = rows.setdefault(
                word,
                {
                    "word": word,
                    "transcribed": end.final_e,
                    "with_e": [],
                    "without_e": [],
                    "unusable": [],
                },
            )
            occ = {"ref": p[me]["ref"], "partner": partner, "partner_ref": p[other]["ref"]}
            pend = endings[partner]
            if partner == word or p["kind"] == NO_IPA_RHYME:
                row["unusable"].append(occ)
            elif pend.final_e != NONE and pend.sounded == end.sounded:
                row["with_e"].append(occ)
            elif pend.final_e == NONE and end.silent == pend.transcribed:
                row["without_e"].append(occ)
            else:
                row["unusable"].append(occ)
    out = []
    for word in sorted(rows):
        row = rows[word]
        w, wo = row["with_e"], row["without_e"]
        if w and wo:
            verdict = MIXED
        elif w:
            verdict = WITH_E
        elif wo:
            verdict = WITHOUT_E
        else:
            verdict = NO_EVIDENCE
        row["verdict"] = verdict
        row["partners"] = len({o["partner"] for o in w + wo})
        out.append(row)
    return out


def _flip(entry: LexEntry, sounded: bool) -> LexEntry:
    # the entry's IPA is dropped so the rules render the word; only the count matters to scansion
    return replace(entry, ipa=None, final_e=sounded)


def _scan_effect(
    word: str, entry: LexEntry, lines: list[CorpusLine], lex: Lexicon
) -> dict[str, list[str]]:
    flipped = dict(lex)
    flipped[word] = _flip(entry, not entry.final_e)
    breaks, fixes = [], []
    for line in lines:
        if word not in words(line.text):
            continue
        before = validate(scan_line(line.text, lex), line.feet).ok
        after = validate(scan_line(line.text, flipped), line.feet).ok
        if before and not after:
            breaks.append(line.ref)
        elif after and not before:
            fixes.append(line.ref)
    return {"breaks": breaks, "fixes": fixes}


def lexicon_check(
    evidence: list[dict[str, Any]], lines: list[CorpusLine], lexicon: Lexicon | None = None
) -> dict[str, Any]:
    """Every lexicon decision about a final -e set against the rhyme evidence for it.

    An entry decides a final -e when it sets ``final_e`` for a word whose spelling has one.
    Entries that set ``final_e`` for a word without a spelled final -e (``every``, ``loved``) are
    listed as not applicable: rhyme cannot test them.
    """
    lex = merge(lexicon)
    by_word = {row["word"]: row for row in evidence}
    checked, not_applicable = [], []
    for word in sorted(lex):
        entry = lex[word]
        if entry.final_e is None:
            continue
        if not spelled_final_e(word):
            not_applicable.append(word)
            continue
        decision = SOUNDED if entry.final_e else SILENT
        row = by_word.get(word)
        verdict = row["verdict"] if row else NO_EVIDENCE
        item: dict[str, Any] = {
            "word": word,
            "decision": decision,
            "verdict": verdict,
            "with_e": row["with_e"] if row else [],
            "without_e": row["without_e"] if row else [],
            "unusable": row["unusable"] if row else [],
        }
        expected = WITH_E if entry.final_e else WITHOUT_E
        if verdict == NO_EVIDENCE:
            item["result"] = NO_EVIDENCE
        elif verdict == expected:
            item["result"] = AGREES
        else:
            item["result"] = CONFLICTS
            effect = _scan_effect(word, entry, lines, lex)
            item.update(effect)
            one_way = verdict != MIXED
            enough = row is not None and row["partners"] >= MIN_PARTNERS
            item["unambiguous"] = one_way and enough and not effect["breaks"]
            if not one_way:
                item["reason"] = "the rhymes point both ways"
            elif not enough:
                item["reason"] = f"fewer than {MIN_PARTNERS} different rhyme partners"
            elif effect["breaks"]:
                item["reason"] = (
                    f"reversing the entry breaks {len(effect['breaks'])} line(s) that scan now: "
                    "the rhymes speak for the line end, the entry for medial position"
                )
            else:
                item["reason"] = "every usable rhyme points one way and nothing breaks"
        checked.append(item)
    counts = {r: sum(i["result"] == r for i in checked) for r in (AGREES, CONFLICTS, NO_EVIDENCE)}
    return {"checked": checked, "counts": counts, "not_applicable": not_applicable}


def lookup(index: dict[str, Any], word: str) -> dict[str, Any] | None:
    """Every pair ``word`` rhymes in, its rhyme sound(s) and its final -e evidence."""
    form = normalize(word)
    pairs = [p for p in index["pairs"] if form in (p["a"]["word"], p["b"]["word"])]
    if not pairs:
        return None
    evidence = next((w for w in index["words"] if w["word"] == form), None)
    return {
        "word": form,
        "sounds": sorted({p["sound"] for p in pairs if p["sound"] is not None}),
        "evidence": evidence,
        "pairs": pairs,
    }


def dumps(index: dict[str, Any]) -> str:
    """Deterministic JSON; the pairs are written one per line."""
    head = {k: v for k, v in index.items() if k != "pairs"}
    rows = [json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in index["pairs"]]
    text = json.dumps(head, ensure_ascii=False, indent=1, sort_keys=True)
    return text[:-2] + ',\n "pairs": [\n' + ",\n".join(rows) + "\n ]\n}\n"


def _refs(occ: list[dict[str, Any]]) -> str:
    return ", ".join(f"{o['ref']} ({o['partner']} {o['partner_ref']})" for o in occ)


def format_check(check: dict[str, Any]) -> str:
    """Plain-text lexicon check for the command line."""
    c = check["counts"]
    out = [
        f"Lexicon final -e decisions against the rhymes: {c[AGREES]} agree, "
        f"{c[CONFLICTS]} conflict, {c[NO_EVIDENCE]} without rhyme evidence."
    ]
    for item in check["checked"]:
        head = f"{item['word']}: lexicon -e {item['decision']}; rhymes: {item['verdict']}"
        out.append(f"{head} -> {item['result']}")
        if item["with_e"]:
            out.append(f"  with -e words: {_refs(item['with_e'])}")
        if item["without_e"]:
            out.append(f"  with words without -e: {_refs(item['without_e'])}")
        if item["result"] == CONFLICTS:
            action = "change the entry" if item["unambiguous"] else "entry kept"
            out.append(f"  {action}: {item['reason']}")
            if item["breaks"]:
                out.append(f"  reversing breaks: {', '.join(item['breaks'])}")
            if item["fixes"]:
                out.append(f"  reversing fixes: {', '.join(item['fixes'])}")
    if check["not_applicable"]:
        out.append(
            "Not testable by rhyme (no final -e in the spelling): "
            + ", ".join(check["not_applicable"])
        )
    return "\n".join(out) + "\n"


def format_lookup(found: dict[str, Any]) -> str:
    """Plain-text rhyme lookup for one word."""
    out = [f"{found['word']}: rhyme sound(s) {', '.join(found['sounds']) or 'none'}"]
    ev = found["evidence"]
    if ev:
        out.append(
            f"  final -e (transcribed {ev['transcribed']}): {ev['verdict']}; "
            f"{len(ev['with_e'])} with -e words, {len(ev['without_e'])} without"
        )
    for p in found["pairs"]:
        extra = f" [{', '.join(p['flags'])}]" if p["flags"] else ""
        out.append(
            f"  {p['a']['ref']} {p['a']['word']} / {p['b']['ref']} {p['b']['word']}: "
            f"{p['kind']}{extra}"
        )
    return "\n".join(out) + "\n"


_CSS = """
:root{color-scheme:light dark;--bg:#faf7f0;--fg:#2a2520;--muted:#6f665b;--rule:#ddd5c6;
--accent:#7a4a1e;--warn:#8a5a00;--ok:#2f6b3a}
@media (prefers-color-scheme:dark){:root{--bg:#1c1a17;--fg:#ebe4d6;--muted:#a39a8b;
--rule:#3b362e;--accent:#d9a872;--warn:#e0b35a;--ok:#8fc79a}}
body{margin:0;padding:24px 16px 48px;background:var(--bg);color:var(--fg);
font:14px/1.45 Georgia,"Iowan Old Style",serif}
main{max-width:980px;margin:0 auto}h1,h2{color:var(--accent)}h1{margin:0 0 4px}
h2{margin-top:2em}h3{margin:1.4em 0 .3em;font-size:1rem}
.muted{color:var(--muted)}a{color:var(--accent)}.ipa{font-family:"Doulos SIL","Charis SIL",serif}
table{border-collapse:collapse;width:100%}
th,td{padding:3px 6px;border-top:1px solid var(--rule);text-align:left;vertical-align:top}
td.n{text-align:right;white-space:nowrap}td.r{font-size:.8rem;color:var(--muted)}
.conflicts{color:var(--warn);font-weight:bold}.agrees{color:var(--ok);font-weight:bold}
.scroll{overflow-x:auto}.pair{margin:.2em 0 .6em;padding-left:8px;border-left:3px solid var(--rule)}
.pair .l{display:block}.ref{color:var(--muted);font-size:.8rem;margin-right:.4em}
.flag{color:var(--warn);font-size:.85rem}nav.sounds{line-height:1.9}nav.sounds a{margin-right:.5em}
@media print{:root{--bg:#fff;--fg:#000;--muted:#444;--rule:#bbb;--accent:#000;--warn:#000;
--ok:#000}body{padding:0;font-size:10pt}.pair{break-inside:avoid}a{color:#000}}
"""


def _anchor(sound: str) -> str:
    return "s-" + "-".join(f"{ord(ch):x}" for ch in sound)


def _pair_html(p: dict[str, Any]) -> str:
    esc = html.escape
    lines = "".join(
        f'<span class="l"><span class="ref">{esc(p[s]["ref"])}</span>{esc(p[s]["line"])}</span>'
        for s in "ab"
    )
    note = f"{p['kind']}"
    if p["repairs"]:
        note += ": rhymes with " + "; or ".join(p["repairs"])
    if p["kind"] == NO_IPA_RHYME:
        note += f": {p['endings'][0]} / {p['endings'][1]}"
    cls = "flag" if p["kind"] in (E_DEPENDENT, NO_IPA_RHYME) else "muted"
    head = f"{esc(p['a']['word'])} / {esc(p['b']['word'])}"
    return f'<div class="pair"><b>{head}</b> <span class="{cls}">{esc(note)}</span>{lines}</div>'


def render_html(
    index: dict[str, Any], titles: dict[str, str] | None = None, *, work: str = ""
) -> str:
    """Self-contained HTML page: summary, lexicon check, -e evidence and the index by sound.

    ``work`` names what the texts are from (default: the *Canterbury Tales*)."""
    esc = html.escape
    titles = titles or {}
    s = index["summary"]["all"]
    pe = s["rhyming_pairs_by_final_e"]
    check = index["lexicon_check"]
    parts = [
        "<!doctype html>",
        '<html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>Rhyme index</title>",
        f"<style>{_CSS}</style></head><body><main>",
        "<h1>Rhyme index</h1>",
        f'<p class="muted">Every rhyme pair in {len(index["texts"])} texts of Skeat\'s '
        f"{work or '<i>Canterbury Tales</i>'}, grouped by the transcriber's rhyme sound (last "
        "full vowel onward, IPA without stress or length), with the evidence the rhymes give for "
        "final -e. The sounds are the transcriber's reconstruction, not a recording, and a pair "
        "it fails to match is listed apart rather than forced into a group.</p>",
        "<h2>Summary</h2>",
        '<div class="scroll"><table><thead><tr><th>Text</th><th>Pairs</th><th>Feminine</th>'
        "<th>Masculine</th><th>Rhyme only with a final -e sounded</th>"
        "<th>Rhyme only with a final -e silent</th><th>No IPA rhyme</th></tr></thead><tbody>",
    ]
    for tid in [*index["texts"], "all"]:
        t = index["summary"][tid]
        name = "All texts" if tid == "all" else titles.get(tid, tid)
        parts.append(
            f"<tr><td>{esc(name)}</td><td class=n>{t['pairs']}</td><td class=n>{t[FEMININE]}</td>"
            f"<td class=n>{t[MASCULINE]}</td><td class=n>{t[E_SOUNDED]}</td>"
            f"<td class=n>{t[E_SILENT]}</td><td class=n>{t[NO_IPA_RHYME]}</td></tr>"
        )
    parts += [
        "</tbody></table></div>",
        f"<p>Of the pairs that rhyme (as transcribed or with a final -e read the other way), "
        f"<b>{pe['e_with_e']}</b> pair two words that both have a final -e, "
        f"<b>{pe['none_with_none']}</b> pair two words with none, and <b>{pe['e_with_none']}</b> "
        "pair a word with a final -e and a word without. Chaucer keeps the two classes apart in "
        "rhyme: that is the rhyme evidence for his final -e.</p>",
        "<h2>The lexicon's final -e decisions</h2>",
        f'<p class="muted">{check["counts"][AGREES]} agree with the rhymes, '
        f"{check['counts'][CONFLICTS]} conflict, {check['counts'][NO_EVIDENCE]} have no rhyme "
        "evidence. "
        + esc(index["method"]["change_rule"][0].upper() + index["method"]["change_rule"][1:])
        + ". Entries for words not spelt with a final -e cannot be tested by rhyme: "
        + esc(", ".join(check["not_applicable"]))
        + ".</p>",
        '<div class="scroll"><table><thead><tr><th>Word</th><th>Lexicon</th><th>Rhymes</th>'
        "<th>Result</th><th>Evidence</th></tr></thead><tbody>",
    ]
    for item in check["checked"]:
        ev = []
        if item["with_e"]:
            ev.append("with -e words: " + _refs(item["with_e"]))
        if item["without_e"]:
            ev.append("with words without -e: " + _refs(item["without_e"]))
        if item["result"] == CONFLICTS:
            action = "Changed" if item["unambiguous"] else "Kept"
            ev.append(f"{action}: {item['reason']}.")
            if item["breaks"]:
                ev.append("Reversing breaks " + ", ".join(item["breaks"]))
            if item["fixes"]:
                ev.append("and fixes " + ", ".join(item["fixes"]))
        parts.append(
            f"<tr><td><b>{esc(item['word'])}</b></td><td>-e {item['decision']}</td>"
            f"<td>{esc(item['verdict'])}</td><td class={item['result'].replace(' ', '-')}>"
            f"{esc(item['result'])}</td><td class=r>{esc(' '.join(ev))}</td></tr>"
        )
    parts.append("</tbody></table></div>")

    flagged = [p for p in index["pairs"] if p["kind"] == E_DEPENDENT]
    parts += [
        "<h2>Pairs that rhyme only with a final -e read the other way</h2>",
        f'<p class="muted">{len(flagged)} pairs do not rhyme as transcribed but do with a final '
        "-e sounded where the lexicon or rules leave it silent, or silent where they sound it.</p>",
        *(_pair_html(p) for p in flagged),
    ]

    counted = [w for w in index["words"] if w["verdict"] != NO_EVIDENCE]
    with_e = sum(w["verdict"] == WITH_E for w in counted)
    parts += [
        "<h2>Final -e words in rhyme</h2>",
        f'<p class="muted">{len(index["words"])} rhyme words have a final -e question; '
        f"{len(counted)} have usable rhyme evidence, and {with_e} of those rhyme only with "
        "words that also have a final -e. The rest rhyme only with themselves or in pairs the "
        "transcription does not match. Line references for every word are in the JSON and in "
        "the index below.</p>",
        '<div class="scroll"><table><thead><tr><th>Word</th><th>Transcribed</th><th>Rhymes</th>'
        "<th>Partners with -e</th><th>Partners without -e</th></tr></thead><tbody>",
    ]
    for w in counted:
        cells = []
        for key in ("with_e", "without_e"):
            partners = sorted({o["partner"] for o in w[key]})
            cells.append(f"{len(w[key])}: {', '.join(partners)}" if partners else "0")
        parts.append(
            f"<tr><td><b>{esc(w['word'])}</b></td><td>-e {w['transcribed']}</td>"
            f"<td>{esc(w['verdict'])}</td><td class=r>{esc(cells[0])}</td>"
            f"<td class=r>{esc(cells[1])}</td></tr>"
        )
    parts.append("</tbody></table></div>")

    by_sound: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for p in index["pairs"]:
        if p["sound"] is not None:
            by_sound[p["sound"]].append(p)
    parts += [
        "<h2>Index by rhyme sound</h2>",
        f'<p class="muted">{len(index["sounds"])} sounds. Each pair is filed under the sound '
        "the two words share; a pair that rhymes only with a final -e read the other way is "
        "filed under that reading.</p>",
        '<nav class="sounds ipa">',
        *(
            f'<a href="#{_anchor(g["sound"])}">-{esc(g["sound"])}</a>'
            f'<span class="muted">{g["pairs"]}</span> '
            for g in index["sounds"]
        ),
        "</nav>",
    ]
    for g in index["sounds"]:
        parts.append(
            f'<h3 id="{_anchor(g["sound"])}"><span class="ipa">-{esc(g["sound"])}</span> '
            f'<span class="muted">{g["pairs"]} pairs: {esc(", ".join(g["words"]))}</span></h3>'
        )
        parts.extend(_pair_html(p) for p in by_sound[g["sound"]])
    none = [p for p in index["pairs"] if p["kind"] == NO_IPA_RHYME]
    parts += [
        "<h2>Pairs the transcription does not rhyme</h2>",
        f'<p class="muted">{len(none)} pairs: the transcriber gives the two words different '
        "endings under every reading of their final -e (usually a vowel length or quality it "
        "guesses from the spelling).</p>",
        *(_pair_html(p) for p in none),
        "</main></body></html>",
    ]
    return "\n".join(parts) + "\n"
