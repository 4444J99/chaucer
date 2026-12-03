"""Evidence-based checks for a Middle English verse passage, each reported on its own.

:func:`validate_passage` measures a passage against a reference corpus (by default Skeat's
General Prologue) on six separate criteria. Each criterion has its own score in ``[0, 1]`` (or
``None`` when the passage gives it nothing to measure), the counts behind the score, the same
measurement on the reference corpus for comparison, and two fixed statements: what the
criterion can show and what it cannot. There is deliberately no combined score: the criteria
measure different things, none of them measures authorship, and averaging them would hide that.

1. ``metre``: the existing final -e scansion validator (:mod:`chaucer.middle_english.scansion`),
   run unchanged on every line.
2. ``final_e``: what the validator did with each final -e, and whether each word's spelling with
   or without -e is the one the corpus uses.
3. ``rhyme``: consecutive lines read as couplets (or, in a part a ``# form:`` row declares
   stanzaic, by the stanza's rhyme scheme: see :func:`chaucer.corpus.rhyme_pairs`); whether
   each rhyme pair occurs as a couplet in the corpus, whether each rhyme word occurs in rhyme
   position there, and whether the pair rhymes by the transcriber's IPA.
4. ``vocabulary``: the share of word tokens whose spelling occurs in the corpus.
5. ``line_length``: the distribution of syllables per line (from the validator) against the
   corpus distribution, plus words per line.
6. ``stress``: whether each pentameter line's word stress (from the transcriber; monosyllables
   free) fits the iambic line or an allowed variation (initial inversion, headless,
   broken-backed, feminine ending): see :mod:`chaucer.stress`.

Passage lines that are identical to corpus lines are listed first: such lines score perfectly on
every criterion by construction, so a reader must know about them before reading any score.
"""

from __future__ import annotations

import hashlib
import json
import statistics
from collections import Counter
from dataclasses import dataclass
from typing import Any

from . import stress as stress_mod
from .corpus import STANZAIC, CorpusLine, rhyme_pairs
from .middle_english import Lexicon, analyze, scan_line, validate
from .middle_english.phonology import WORD_RE, normalize
from .middle_english.scansion import (
    ELIDED_H,
    ELIDED_VOWEL,
    IPA_VOWELS,
    LINE_END,
    PRONOUNCED,
)

SCHEMA = "chaucer.passage-validation/1"
FINAL_E_STATUSES = (PRONOUNCED, ELIDED_VOWEL, ELIDED_H, LINE_END)

CRITERIA: dict[str, dict[str, str]] = {
    "metre": {
        "title": "Metre (final -e scansion validator)",
        "score": "share of lines the validator accepts (10 syllables, or 11 with a feminine end)",
        "can_show": (
            "Whether each line can be counted as a decasyllable under the validator's rules "
            "for final -e (elision before a vowel or weak h, retention at line end). A line it "
            "rejects is a line whose syllable count needs a reading the rules do not make."
        ),
        "cannot_show": (
            "It does not check stress or the iambic pattern (the separate stress criterion "
            "does), caesura, or headless and broken-backed lines. It counts syllables from "
            "spelling, so a line can pass with an ungrammatical -e and fail on a word that "
            "needs syncope or a lexicon entry. "
            "More than a fifth of Skeat's own General Prologue fails it (see corpus_baseline), "
            "so a failure is not evidence of a bad line and a pass is not evidence of a good one."
        ),
    },
    "final_e": {
        "title": "Final -e (scansion behaviour and spelling against the corpus)",
        "score": (
            "share of -e-relevant tokens whose spelling (with or without final -e) is the one "
            "the corpus uses, among tokens for which the corpus has either spelling"
        ),
        "can_show": (
            "How the validator treats each final -e (sounded, elided before a vowel, elided "
            "before weak h, kept at line end), how often a sounded or line-final -e occurs per "
            "line against the corpus rate, and which words are spelt with an -e the corpus "
            "never gives them, or without one the corpus always gives them."
        ),
        "cannot_show": (
            "It does not check the grammar of -e (weak and plural adjectives, the dative, "
            "infinitives, the preterite of weak verbs): it compares spellings, not functions, "
            "and Skeat's spelling largely follows one manuscript (Ellesmere). A word that takes "
            "-e in one grammatical position and not in another is accepted with either "
            "spelling if the corpus has both. Words absent from the corpus give no evidence."
        ),
    },
    "rhyme": {
        "title": "Rhyme-pair attestation (couplets)",
        "score": "share of couplets whose rhyme pair occurs as a couplet rhyme in the corpus",
        "can_show": (
            "Whether a rhyme pair is one the corpus itself uses, whether each rhyme word is "
            "used in rhyme position there, and whether the two words share the transcriber's "
            "rhyme (last full vowel and everything after it, IPA without length marks)."
        ),
        "cannot_show": (
            "An unattested pair is not a bad rhyme: one prologue of 860 lines holds a small "
            "fraction of Chaucer's rhymes. The IPA comparison inherits the transcriber's "
            "limits (vowel quality from spelling, so open and close long e and o and the "
            "y / i spellings can disagree; no stress shift in Romance words such as bacheler), "
            "so it can reject good rhymes; corpus_baseline gives its agreement rate on the corpus "
            "couplets. The passage is assumed to be in couplets; other rhyme schemes are not "
            "detected."
        ),
    },
    "vocabulary": {
        "title": "Vocabulary attestation against the corpus",
        "score": "share of word tokens whose spelling occurs in the corpus",
        "can_show": (
            "Which word forms are attested in the reference corpus with exactly this spelling "
            "(case-folded), and which are not."
        ),
        "cannot_show": (
            "An unattested form may be a good Middle English word Chaucer uses elsewhere, a "
            "spelling variant, or an inflected form of an attested word: there is no "
            "lemmatisation and no dictionary (such as the Middle English Dictionary) behind "
            "this check. Attested forms can still be used in senses or constructions the "
            "corpus does not have. It says nothing about date, dialect or authorship."
        ),
    },
    "line_length": {
        "title": "Line-length distribution",
        "score": (
            "1 minus the total variation distance between the passage's and the corpus's "
            "distributions of syllables per line"
        ),
        "can_show": (
            "Whether the passage's syllable counts (as the validator counts them) and words "
            "per line are distributed like the corpus's."
        ),
        "cannot_show": (
            "It is a coarse shape statistic: short passages give noisy distributions, it shares "
            "every limit of the validator's syllable count, and a passage can match the "
            "distribution with no other resemblance to the corpus."
        ),
    },
    "stress": {
        "title": "Stress (alternating pattern against word stress)",
        "score": (
            "share of pentameter lines of 9 to 11 syllables whose word stress fits the iambic "
            "line, an initial inversion, a headless or broken-backed line, or a feminine ending"
        ),
        "can_show": (
            "Whether each line's lexical stresses (the transcriber's: lexicon, then unstressed "
            "prefix, then Romance ending, else initial; monosyllables free) can sit on the beats "
            "of an allowed template with no stressed syllable on an off-beat and no schwa or "
            "stress-adjacent syllable on a beat, and which allowance (iambic, initial inversion, "
            "headless, broken-backed; Davis in the Riverside Chaucer, ten Brink) it needs."
        ),
        "cannot_show": (
            "The transcriber's stress is a heuristic: it misses unmarked prefixes (bigan) and "
            "stresses Romance words one way where Chaucer uses both (honour, vertu). Free "
            "monosyllables make the check permissive, and lines the validator counts outside 9 to "
            "11 syllables are unaligned and not scored. About a third of Chaucer's own aligned "
            "lines do not fit (see corpus_baseline), so a misfit is not evidence of a bad line "
            "and a fit is not evidence of a good one."
        ),
    },
}


class ValidationError(ValueError):
    """Raised when a passage cannot be validated."""


@dataclass(frozen=True)
class CorpusProfile:
    """Statistics of the reference corpus that the criteria compare against."""

    lines: tuple[CorpusLine, ...]
    forms: Counter[str]
    rhyme_pairs: frozenset[frozenset[str]]
    rhyme_words: frozenset[str]
    syllables: Counter[int]
    words_per_line: tuple[int, ...]
    pass_rate: float
    sounded_e_per_line: float
    ipa_rhyme_agreement: float
    verbatim: dict[tuple[str, ...], str]
    stress: dict[str, Any]


def words(text: str) -> list[str]:
    """The normalised word forms of a line, in order."""
    return [n for n in (normalize(w) for w in WORD_RE.findall(text)) if n]


def rhyme_key(word: str, lexicon: Lexicon | None = None) -> str:
    """The transcriber's rhyme for ``word``: its last full (non-schwa) vowel and everything
    after it, in IPA without stress or length marks.

    Taking the last full vowel rather than the stressed one lets Romance words rhyme on their
    final syllable (``everichon`` / ``anon``) as they do in Chaucer's couplets; dropping length
    marks tolerates the transcriber's syllable-shape guesses about vowel length.
    """
    return ipa_rhyme_key(analyze(word, lexicon).ipa)


def ipa_rhyme_key(ipa: str) -> str:
    """The rhyme of a syllabified IPA word, by the rule :func:`rhyme_key` describes."""
    syllables = [s.replace("ˈ", "").replace("ˌ", "") for s in ipa.split(".")]
    start = 0
    for i, syl in enumerate(syllables):
        vowels = [ch for ch in syl if ch in IPA_VOWELS]
        if vowels and vowels[0] != "ə":
            start = i
    head = syllables[start]
    for i, ch in enumerate(head):
        if ch in IPA_VOWELS:
            head = head[i:]
            break
    return (head + "".join(syllables[start + 1 :])).replace("ː", "")


def _last_word(text: str) -> str | None:
    found = words(text)
    return found[-1] if found else None


def _stanzaic(lines: list[CorpusLine]) -> bool:
    return any(line.form in STANZAIC for line in lines)


def _couplets(lines: list[CorpusLine]) -> list[tuple[CorpusLine, CorpusLine]]:
    """The rhyme pairs: rows 1-2, 3-4, ... in file order, unless a part is stanzaic, when each
    part is read by its own form (a rhyme-royal stanza gives pairs 1-3, 2-4, 4-5, 6-7, a sixain
    1-3, 2-4, 4-6)."""
    if _stanzaic(lines):
        return rhyme_pairs(lines)
    return [(lines[i], lines[i + 1]) for i in range(0, len(lines) - 1, 2)]


def profile_corpus(lines: list[CorpusLine], lexicon: Lexicon | None = None) -> CorpusProfile:
    """Measure the reference corpus once; the result can be reused for many passages.

    The corpus is read in couplets: rows 1-2, 3-4, ... in file order (the General Prologue's
    bracketed GP.252b/c are themselves a couplet, so file order keeps the pairing). A corpus with
    a stanzaic part (the Man of Law's rhyme royal) is read by each part's form instead, so its
    stanzas give their ababbcc pairs, not a false pairing of lines 1-2, 3-4, 5-6.
    """
    if not lines:
        raise ValidationError("reference corpus has no lines")
    forms: Counter[str] = Counter()
    syllables: Counter[int] = Counter()
    per_line: list[int] = []
    passed = 0
    sounded = 0
    verbatim: dict[tuple[str, ...], str] = {}
    stress_checks: list[stress_mod.StressCheck] = []
    for line in lines:
        ws = words(line.text)
        forms.update(ws)
        per_line.append(len(ws))
        verbatim.setdefault(tuple(ws), line.ref)
        scan = scan_line(line.text, lexicon)
        syllables[scan.syllables] += 1
        passed += validate(scan, line.feet).ok
        sounded += sum(1 for w in scan.words if w.final_e in (PRONOUNCED, LINE_END))
        if line.feet == 5:
            stress_checks.append(stress_mod.check_scan(scan))
    pairs: set[frozenset[str]] = set()
    rhyme_words: set[str] = set()
    agree = 0
    couplets = _couplets(lines)
    for a, b in couplets:
        wa, wb = _last_word(a.text), _last_word(b.text)
        if wa is None or wb is None:
            continue
        pairs.add(frozenset((wa, wb)))
        rhyme_words.update((wa, wb))
        agree += rhyme_key(wa, lexicon) == rhyme_key(wb, lexicon)
    return CorpusProfile(
        tuple(lines),
        forms,
        frozenset(pairs),
        frozenset(rhyme_words),
        syllables,
        tuple(per_line),
        passed / len(lines),
        sounded / len(lines),
        agree / len(couplets) if couplets else 0.0,
        verbatim,
        stress_mod.tally(stress_checks),
    )


def _ratio(num: int, den: int) -> float | None:
    return round(num / den, 4) if den else None


def _criterion(cid: str, score: float | None, measured: dict[str, Any], baseline: dict[str, Any]):
    info = CRITERIA[cid]
    return {
        "id": cid,
        "title": info["title"],
        "score": score,
        "score_definition": info["score"],
        "measured": measured,
        "corpus_baseline": baseline,
        "can_show": info["can_show"],
        "cannot_show": info["cannot_show"],
    }


def _metre(passage: list[CorpusLine], profile: CorpusProfile, lexicon: Lexicon | None):
    rows = []
    for line in passage:
        scan = scan_line(line.text, lexicon)
        verdict = validate(scan, line.feet)
        rows.append(
            {
                "ref": line.ref,
                "ok": verdict.ok,
                "kind": verdict.kind,
                "syllables": verdict.syllables,
                "reasons": list(verdict.reasons),
            }
        )
    passed = sum(r["ok"] for r in rows)
    return _criterion(
        "metre",
        _ratio(passed, len(rows)),
        {"lines": len(rows), "passed": passed, "per_line": rows},
        {"pass_rate": round(profile.pass_rate, 4)},
    )


def _final_e(passage: list[CorpusLine], profile: CorpusProfile, lexicon: Lexicon | None):
    status: Counter[str] = Counter()
    for line in passage:
        status.update(w.final_e for w in scan_line(line.text, lexicon).words)
    consistent = 0
    contrary: list[dict[str, str]] = []
    no_evidence: set[str] = set()
    for line in passage:
        for w in words(line.text):
            other = w[:-1] if w.endswith("e") else w + "e"
            relevant = analyze(w, lexicon).final_e or (other in profile.forms)
            if not relevant:
                continue
            if w in profile.forms:
                consistent += 1
            elif other in profile.forms:
                contrary.append({"ref": line.ref, "passage": w, "corpus": other})
            else:
                no_evidence.add(w)
    return _criterion(
        "final_e",
        _ratio(consistent, consistent + len(contrary)),
        {
            "status_counts": {s: status[s] for s in FINAL_E_STATUSES},
            "sounded_e_per_line": _ratio(status[PRONOUNCED] + status[LINE_END], len(passage)),
            "consistent_tokens": consistent,
            "contrary_tokens": contrary,
            "no_corpus_evidence": sorted(no_evidence),
        },
        {"sounded_e_per_line": round(profile.sounded_e_per_line, 4)},
    )


def _rhyme(passage: list[CorpusLine], profile: CorpusProfile, lexicon: Lexicon | None):
    rows = []
    for a, b in _couplets(passage):
        wa, wb = _last_word(a.text), _last_word(b.text)
        if wa is None or wb is None:
            continue
        ka, kb = rhyme_key(wa, lexicon), rhyme_key(wb, lexicon)
        rows.append(
            {
                "refs": [a.ref, b.ref],
                "words": [wa, wb],
                "pair_attested": frozenset((wa, wb)) in profile.rhyme_pairs,
                "words_in_rhyme_position": [wa in profile.rhyme_words, wb in profile.rhyme_words],
                "identical_word": wa == wb,
                "ipa_rhyme": [ka, kb],
                "ipa_rhymes": ka == kb,
            }
        )
    attested = sum(r["pair_attested"] for r in rows)
    unpaired = passage[-1].ref if len(passage) % 2 and not _stanzaic(passage) else None
    return _criterion(
        "rhyme",
        _ratio(attested, len(rows)),
        {
            "couplets": len(rows),
            "pairs_attested": attested,
            "ipa_rhymes": sum(r["ipa_rhymes"] for r in rows),
            "unpaired_line": unpaired,
            "per_couplet": rows,
        },
        {
            "couplet_pairs": len(profile.rhyme_pairs),
            "ipa_rhyme_agreement": round(profile.ipa_rhyme_agreement, 4),
        },
    )


def _vocabulary(passage: list[CorpusLine], profile: CorpusProfile):
    tokens = [w for line in passage for w in words(line.text)]
    attested = sum(1 for w in tokens if w in profile.forms)
    unattested = Counter(w for w in tokens if w not in profile.forms)
    return _criterion(
        "vocabulary",
        _ratio(attested, len(tokens)),
        {
            "tokens": len(tokens),
            "attested_tokens": attested,
            "types": len(set(tokens)),
            "unattested_types": [{"form": w, "count": n} for w, n in sorted(unattested.items())],
        },
        {"tokens": sum(profile.forms.values()), "types": len(profile.forms)},
    )


def _distribution(counts: Counter[int]) -> dict[str, float]:
    total = sum(counts.values())
    return {str(k): round(counts[k] / total, 4) for k in sorted(counts)}


def _line_length(passage: list[CorpusLine], profile: CorpusProfile, lexicon: Lexicon | None):
    counts: Counter[int] = Counter(scan_line(line.text, lexicon).syllables for line in passage)
    n, m = len(passage), len(profile.lines)
    keys = set(counts) | set(profile.syllables)
    tvd = 0.5 * sum(abs(counts[k] / n - profile.syllables[k] / m) for k in keys)
    per_line = [len(words(line.text)) for line in passage]
    corpus_wpl = profile.words_per_line
    return _criterion(
        "line_length",
        round(1 - tvd, 4),
        {
            "syllables": _distribution(counts),
            "total_variation_distance": round(tvd, 4),
            "words_per_line_mean": round(statistics.fmean(per_line), 4),
        },
        {
            "syllables": _distribution(profile.syllables),
            "words_per_line_mean": round(statistics.fmean(corpus_wpl), 4),
            "words_per_line_stdev": round(statistics.pstdev(corpus_wpl), 4),
        },
    )


def _stress(passage: list[CorpusLine], profile: CorpusProfile, lexicon: Lexicon | None):
    rows = []
    checks = []
    for line in passage:
        if line.feet != 5:
            continue
        check = stress_mod.check_scan(scan_line(line.text, lexicon))
        checks.append(check)
        rows.append({"ref": line.ref, **check.to_dict(), "detail": stress_mod.describe(check)})
    counts = stress_mod.tally(checks)
    return _criterion(
        "stress",
        counts["fit_rate"],
        {**counts, "per_line": rows},
        {
            k: profile.stress[k]
            for k in ("lines", "aligned", "fit", "fit_rate", "feminine", "allowances")
        },
    )


def validate_passage(
    passage: list[CorpusLine],
    profile: CorpusProfile,
    lexicon: Lexicon | None = None,
    corpus_name: str = "corpus",
    corpus_sha256: str | None = None,
) -> dict[str, Any]:
    """Score ``passage`` on every criterion against ``profile``; return the report mapping."""
    if not passage:
        raise ValidationError("passage has no lines")
    verbatim = [
        {"ref": line.ref, "corpus_ref": profile.verbatim[key]}
        for line in passage
        if (key := tuple(words(line.text))) in profile.verbatim
    ]
    text = "\n".join(line.text for line in passage).encode("utf-8")
    return {
        "schema": SCHEMA,
        "corpus": {"file": corpus_name, "sha256": corpus_sha256, "lines": len(profile.lines)},
        "passage": {"lines": len(passage), "sha256": hashlib.sha256(text).hexdigest()},
        "verbatim_corpus_lines": verbatim,
        "criteria": [
            _metre(passage, profile, lexicon),
            _final_e(passage, profile, lexicon),
            _rhyme(passage, profile, lexicon),
            _vocabulary(passage, profile),
            _line_length(passage, profile, lexicon),
            _stress(passage, profile, lexicon),
        ],
        "combined_score": None,
        "combined_score_note": (
            "Not computed. The criteria measure different things; none measures authorship, "
            "date or quality, and an average would read as a verdict none of them can give."
        ),
    }


def dumps(report: dict[str, Any]) -> str:
    """Serialise a report deterministically."""
    return json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def _fmt(score: float | None) -> str:
    return "n/a (nothing to measure)" if score is None else f"{score:.4f}"


def format_text(report: dict[str, Any]) -> str:
    """Plain-text summary: each criterion with its score, evidence and stated limits."""
    out = [
        f"Passage: {report['passage']['lines']} lines; reference corpus: "
        f"{report['corpus']['file']} ({report['corpus']['lines']} lines)",
    ]
    verbatim = report["verbatim_corpus_lines"]
    if verbatim:
        pairs = ", ".join(f"{v['ref']}={v['corpus_ref']}" for v in verbatim)
        out.append(f"WARNING: {len(verbatim)} line(s) identical to corpus lines: {pairs}")
    out.append("No combined score: each criterion stands alone.")
    for c in report["criteria"]:
        m, b = c["measured"], c["corpus_baseline"]
        out += ["", f"== {c['title']}: {_fmt(c['score'])}", f"   score: {c['score_definition']}"]
        if c["id"] == "metre":
            out.append(
                f"   {m['passed']}/{m['lines']} lines pass; corpus pass rate {b['pass_rate']:.4f}"
            )
            for r in m["per_line"]:
                verdict = f"ok ({r['kind']})" if r["ok"] else "FAIL: " + "; ".join(r["reasons"])
                out.append(f"     {r['ref']}: {r['syllables']} syllables, {verdict}")
        elif c["id"] == "final_e":
            counts = ", ".join(f"{k} {v}" for k, v in m["status_counts"].items())
            out.append(f"   -e statuses: {counts}")
            out.append(
                f"   sounded or line-final -e per line {m['sounded_e_per_line']}; "
                f"corpus {b['sounded_e_per_line']}"
            )
            out.append(f"   spelling agrees with corpus on {m['consistent_tokens']} tokens")
            for x in m["contrary_tokens"]:
                out.append(
                    f"     {x['ref']}: passage {x['passage']!r}, corpus only {x['corpus']!r}"
                )
            if m["no_corpus_evidence"]:
                out.append(f"   no corpus evidence: {', '.join(m['no_corpus_evidence'])}")
        elif c["id"] == "rhyme":
            out.append(
                f"   {m['pairs_attested']}/{m['couplets']} pairs attested in the corpus; "
                f"{m['ipa_rhymes']}/{m['couplets']} rhyme by IPA "
                f"(corpus IPA agreement {b['ipa_rhyme_agreement']:.4f})"
            )
            for r in m["per_couplet"]:
                flags = [
                    "pair attested" if r["pair_attested"] else "pair not attested",
                    "IPA rhyme" if r["ipa_rhymes"] else "IPA differs " + "/".join(r["ipa_rhyme"]),
                ]
                if r["identical_word"]:
                    flags.append("identical word")
                out.append(
                    f"     {'-'.join(r['refs'])}: {' / '.join(r['words'])}: " + ", ".join(flags)
                )
            if m["unpaired_line"]:
                out.append(f"   unpaired last line: {m['unpaired_line']}")
        elif c["id"] == "vocabulary":
            out.append(f"   {m['attested_tokens']}/{m['tokens']} tokens attested")
            if m["unattested_types"]:
                forms = ", ".join(u["form"] for u in m["unattested_types"])
                out.append(f"   unattested: {forms}")
        elif c["id"] == "line_length":
            out.append(f"   syllables per line: {m['syllables']}")
            out.append(f"   corpus:             {b['syllables']}")
            out.append(
                f"   words per line {m['words_per_line_mean']}; corpus "
                f"{b['words_per_line_mean']} (sd {b['words_per_line_stdev']})"
            )
        elif c["id"] == "stress":
            rate = "n/a" if b["fit_rate"] is None else f"{b['fit_rate']:.4f}"
            out.append(
                f"   {m['fit']}/{m['aligned']} aligned lines fit ({m['unaligned']} unaligned); "
                f"corpus {b['fit']}/{b['aligned']} ({rate})"
            )
            for r in m["per_line"]:
                verdict = "ok" if r["ok"] else ("unaligned" if not r["aligned"] else "MISFIT")
                out.append(f"     {r['ref']}: {r['pattern']} {verdict}: {r['detail']}")
        out.append(f"   can show: {c['can_show']}")
        out.append(f"   cannot show: {c['cannot_show']}")
    out.append("")
    return "\n".join(out)
