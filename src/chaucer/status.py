"""The state of the whole project, worked out from the committed code and data.

:func:`build_status` reads the corpus texts and their committed reports, the lexicon, the
glossary, the apparatus and variant readings, the tale orders and their filters, the sources
and analogues, and the reconstruction data and runs, and returns one dictionary. Every number in
it is counted from those files; nothing is typed in by hand. :func:`render_markdown` turns it
into ``docs/STATUS.md`` (``chaucer status -o docs/STATUS.md``), and a test checks the committed
page against a fresh render, so the page cannot drift from the data.

The four asks of the owner (read aloud in the original, tale orders, reconstruction,
validation) are reported as what the code and data have and what they lack. Each statement is
derived from the counts above it: for example, the read-aloud ask lacks every catalogue work
that has no committed corpus text.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

from . import apparatus as apparatus_mod
from . import compose as compose_mod
from . import glossary as glossary_mod
from . import glossary_source as glossary_source_mod
from . import order_filters as filters_mod
from . import orders as orders_mod
from . import printed as printed_mod
from . import reader as reader_mod
from . import reconstruct as reconstruct_mod
from . import sources as sources_mod
from . import speech as speech_mod
from . import stress as stress_mod
from . import validation as validation_mod
from . import variants as variants_mod
from .corpus import parse_corpus
from .middle_english import DEFAULT_LEXICON

SCHEMA = "chaucer.status/1"
# How the status page names the composer's templates of each verse form it writes.
TEMPLATE_FORM_NAMES = {
    "heroic_couplet": "couplet",
    "rhyme_royal": "rhyme-royal stanza",
    "monk_stanza": "Monk's-stanza",
    "tail_rhyme": "tail-rhyme stanza",
}
# The catalogue works each committed corpus text contains (prologues and links go with the tale
# they introduce, as in the tale-order catalogue).
CORPUS_WORKS: dict[str, tuple[str, ...]] = {
    "chaucer_gp_skeat": ("general-prologue",),
    "chaucer_knt_skeat": ("knight",),
    "chaucer_mil_skeat": ("miller",),
    "chaucer_rv_skeat": ("reeve",),
    "chaucer_ck_skeat": ("cook",),
    "chaucer_ml_skeat": ("man-of-law",),
    "chaucer_wb_skeat": ("wife-of-bath",),
    "chaucer_fr_skeat": ("friar",),
    "chaucer_sum_skeat": ("summoner",),
    "chaucer_cl_skeat": ("clerk",),
    "chaucer_mer_skeat": ("merchant",),
    "chaucer_sq_skeat": ("squire",),
    "chaucer_fkl_skeat": ("franklin",),
    "chaucer_phy_skeat": ("physician",),
    "chaucer_pard_skeat": ("pardoner",),
    "chaucer_shp_skeat": ("shipman",),
    "chaucer_pri_skeat": ("prioress",),
    "chaucer_th_skeat": ("sir-thopas",),
    "chaucer_mel_skeat": ("melibee",),
    "chaucer_mk_skeat": ("monk",),
    "chaucer_npt_skeat": ("nuns-priest",),
    "chaucer_sn_skeat": ("second-nun",),
    "chaucer_cy_skeat": ("canons-yeoman",),
    "chaucer_mcp_skeat": ("manciple",),
    "chaucer_pars_skeat": ("parson", "retraction"),
}


def _entries(n: int) -> str:
    return f"{n} entry" if n == 1 else f"{n} entries"


def _glossary_sources(root: Path) -> dict[str, Any]:
    """How many seed glosses cite the pinned printed glossary, and how many forms checked
    against it were left unglossed."""
    seed = glossary_mod.load_seed(_data(root, "glossary_seed.tsv"))
    unsettled = glossary_source_mod.load_unsettled(_data(root, "glossary_unsettled.tsv"))
    s = glossary_source_mod.summary(seed, unsettled)
    pin = glossary_source_mod.load(_data(root, "glossary_sources.json"))
    return {
        "cited": s["cited"],
        "citations": s["citations"],
        "unsettled": s["unsettled"],
        "unsettled_unglossed": len(set(unsettled) - set(seed)),
        "source": pin.volume.id,
    }


def _data(root: Path, name: str) -> Path | None:
    """The data file in the checkout at ``root``, or None (use the packaged copy).

    Reading the checkout's own ``src/chaucer/data`` keeps ``--root`` from mixing one checkout's
    corpus with another installation's data. The lexicon and the validation criteria are code,
    so they always come from the running installation.
    """
    path = root / "src" / "chaucer" / "data" / name
    return path if path.is_file() else None


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _texts(root: Path) -> list[dict[str, Any]]:
    out = []
    for stem in reader_mod.STEMS:
        path = root / "corpus" / f"{stem}.txt"
        lines = parse_corpus(path.read_bytes(), stem)
        report_path = root / "corpus" / f"{stem}.report.json"
        report = json.loads(report_path.read_text("utf-8"))
        summary = report["summary"]
        causes = report.get("causes")
        out.append(
            {
                "stem": stem,
                "title": reader_mod.TITLES[stem],
                "file": _rel(path, root),
                "works": list(CORPUS_WORKS[stem]),
                "lines": len(lines),
                "report": _rel(report_path, root),
                "report_current": report["source"]["sha256"] == _sha256(path),
                "passed": summary["passed"],
                "total": summary["total"],
                "pass_rate": summary["pass_rate"],
                # prose parts are in the text but not scanned; "lines" counts verse only
                "prose": [
                    {"part": p["part"], "lines": p["lines"], "reason": p["reason"]}
                    for p in report.get("prose", [])
                ],
                # the stress check on every pentameter line (chaucer.stress), counted afresh
                "stress": stress_mod.tally(
                    [stress_mod.check_line(line.text) for line in lines if line.feet == 5]
                ),
                "valid": summary.get("valid"),
                "valid_rate": summary.get("valid_rate"),
                "causes": (
                    None
                    if causes is None
                    else {
                        k: {"count": v["count"], "recognised": v["recognised"]}
                        for k, v in sorted(causes.items())
                    }
                ),
                "reader_page": (
                    root / "corpus" / "reader" / f"{reader_mod.STEMS[stem]}.html"
                ).is_file(),
            }
        )
    return out


def _stress_rate(passage: dict[str, Any]) -> float | None:
    """The stress criterion's score in a committed passage-validation report (None if absent)."""
    return next((c["score"] for c in passage["criteria"] if c["id"] == "stress"), None)


def _runs(root: Path) -> list[dict[str, Any]]:
    runs = []
    rec = root / "corpus" / "reconstructions"
    for path in sorted(rec.glob("*.json")):
        d = json.loads(path.read_text("utf-8"))
        meter = d["score"]["meter"]
        runs.append(
            {
                "kind": "sample",
                "path": _rel(path, root),
                "slot": d["slot"]["id"],
                "accepted": d["score"]["accepted"],
                "lines": meter["total"],
                "metre_pass_rate": meter["pass_rate"],
                "stress_fit_rate": _stress_rate(d["score"]["passage_validation"]),
            }
        )
    for day in sorted(p for p in (rec / "daily").glob("*") if p.is_dir()):
        v = json.loads((day / "validation.json").read_text("utf-8"))
        summary = v["check"]["summary"]
        runs.append(
            {
                "kind": "daily",
                "path": _rel(day, root),
                "slot": v["slot"],
                "accepted": summary["failed"] == 0,
                "lines": summary["total"],
                "metre_pass_rate": summary["pass_rate"],
                "stress_fit_rate": _stress_rate(v["passage"]),
            }
        )
    for folder in sorted(p for p in (rec / "full").glob("*") if p.is_dir()):
        v = json.loads((folder / "validation.json").read_text("utf-8"))
        summary = v["check_reconstruction"]["summary"]
        runs.append(
            {
                "kind": "full",
                "path": _rel(folder, root),
                "slot": v["slot"]["id"],
                "accepted": summary["failed"] == 0,
                "lines": summary["total"],
                "metre_pass_rate": summary["pass_rate"],
                "stress_fit_rate": _stress_rate(v["passage_validation"]),
            }
        )
    return runs


# The committed pronunciation and vocabulary directories: (label, directory under corpus/).
STUDY_SETS = (("tales", "."), ("other", "other"))


def _pronunciation(root: Path) -> dict[str, Any]:
    """Coverage of every committed pronunciation report (Tales; Troilus and the short poems)."""
    out: dict[str, Any] = {}
    for label, sub in STUDY_SETS:
        path = root / "corpus" / sub / "ipa" / "pronunciation_report.json"
        report = json.loads(path.read_text("utf-8"))
        c = report["corpus"]
        out[label] = {
            "texts": report["texts"],
            "lines": c["lines"],
            "covered": c["covered"],
            "covered_share": c["covered_share"],
        }
    return out


def _vocabulary(root: Path) -> dict[str, Any]:
    """The committed study lists (Tales; Troilus and the short poems, read after the Tales)."""
    out: dict[str, Any] = {}
    for label, sub in STUDY_SETS:
        path = root / "corpus" / sub / "vocabulary" / "vocabulary.json"
        vocab = json.loads(path.read_text("utf-8"))
        out[label] = {
            "order": vocab["order"]["id"],
            "texts": [t["text"] for t in vocab["texts"]],
            "new_forms": sum(t["new_forms"] for t in vocab["texts"]),
        }
    return out


def build_status(root: Path | str = ".") -> dict[str, Any]:
    """Count the state of the project from the files under ``root`` (the repository)."""
    root = Path(root)
    catalogue = orders_mod.load_catalogue(_data(root, "tale_orders.json"))
    texts = _texts(root)

    glossary = json.loads((root / "corpus" / "glossary" / "glossary.json").read_text("utf-8"))
    apparatus = apparatus_mod.load_apparatus(_data(root, "apparatus.json"))
    variants = variants_mod.load_variants(_data(root, "variants.json"))
    filters = filters_mod.load_filter_data(catalogue, _data(root, "tale_filters.json"))
    sources = sources_mod.load_sources_data(catalogue, _data(root, "sources_analogues.json"))
    rdata = reconstruct_mod.load_data(catalogue, _data(root, "reconstruction.json"))
    ledger = reconstruct_mod.build_ledger(catalogue, rdata)
    comp = compose_mod.load_composition(catalogue, rdata, _data(root, "composition.json"))
    runs = _runs(root)

    covered = {w for t in texts for w in t["works"]}
    works = list(catalogue.works.values())
    entries = [e for t in sources.tales.values() for e in t.entries]
    taleless = [t for t in ledger.tellers if not t.tales]
    run_slots = {r["slot"] for r in runs}

    status: dict[str, Any] = {
        "schema": SCHEMA,
        "texts": texts,
        "corpus": {
            "texts": len(texts),
            "lines": sum(t["lines"] for t in texts),
            "passed": sum(t["passed"] for t in texts),
            "stress": {
                k: sum(t["stress"][k] for t in texts)
                for k in ("lines", "aligned", "unaligned", "fit", "feminine")
            },
            "prose_lines": sum(p["lines"] for t in texts for p in t["prose"]),
            "works_covered": [w.id for w in works if w.id in covered],
            "works_missing": [w.id for w in works if w.id not in covered],
            "works_total": len(works),
            "reports_current": all(t["report_current"] for t in texts),
        },
        "lexicon": {"entries": len(DEFAULT_LEXICON)},
        "pronunciation": _pronunciation(root),
        "vocabulary": _vocabulary(root),
        "glossary": {
            **_glossary_sources(root),
            "seed_entries": len(glossary_mod.load_seed(_data(root, "glossary_seed.tsv"))),
            "forms": glossary["coverage"]["all"]["forms"],
            "glossed_forms": glossary["coverage"]["all"]["glossed_forms"],
            "tokens": glossary["coverage"]["all"]["tokens"],
            "glossed_tokens": glossary["coverage"]["all"]["glossed_tokens"],
            "token_share": glossary["coverage"]["all"]["token_share"],
        },
        "apparatus": {
            "entries": len(apparatus.entries),
            "entry_ids": sorted(apparatus.entries),
            "variant_units": len(variants.entries),
            "variant_refs": sorted({e.ref for e in variants.entries}, key=_ref_key),
        },
        "orders": {
            "works": len(works),
            "orders": [
                {"id": o.id, "name": o.name, "kind": o.kind} for o in catalogue.orders.values()
            ],
            "filter_dimensions": {k: len(v) for k, v in filters.vocabularies.items()},
            "links": len(filters.links),
            "uncertain_notes": sum(len(o.uncertain) for o in catalogue.orders.values())
            + sum(len(s.uncertain) for s in catalogue.sources.values()),
        },
        "sources": {
            "tales": len(sources.tales),
            "entries": len(entries),
            "by_relationship": dict(sorted(Counter(e.relationship for e in entries).items())),
            "uncertain_entries": sum(1 for e in entries if not e.certain),
            "tales_without_entries": [t.work_id for t in sources.tales.values() if not t.entries],
            "pilgrims_with_evidence": len(sources.pilgrims),
            "printed_checks": printed_mod.summary(printed_mod.load_checks()),
        },
        "reconstruction": {
            "plan": ledger.plan.id,
            "slots": len(ledger.slots),
            "missing_slots": len(ledger.missing),
            "tellers": len(ledger.tellers),
            "taleless_tellers": len(taleless),
            "composition_pilgrims": len(comp.pilgrims),
            "composition_tellers": len(comp.tellers),
            "served_missing_slots": len(
                [s for s in ledger.missing if comp.profile(s.teller.gp_order) is not None]
            ),
            "forms_not_followed": sorted(
                f.recorded for f in comp.forms.values() if f.composed != f.recorded
            ),
            "analogues": len(comp.analogues),
            "templates": len(comp.templates),
            "templates_by_form": {
                form: sum(1 for t in comp.templates if t.form == form)
                for form in TEMPLATE_FORM_NAMES
            },
            "generator": comp.generator_name,
            "runs": runs,
            "missing_slots_with_runs": sum(1 for s in ledger.missing if s.id in run_slots),
        },
        "validation": {
            "criteria": list(validation_mod.CRITERIA),
            "combined_score": None,
        },
    }
    status["asks"] = _asks(status, catalogue)
    return status


def _template_counts(by_form: dict[str, int]) -> str:
    """``42 couplet, 25 rhyme-royal stanza and 12 Monk's-stanza``: the forms with templates."""
    parts = [f"{n} {TEMPLATE_FORM_NAMES[form]}" for form, n in by_form.items() if n]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def _ref_key(ref: str) -> tuple[str, int, str]:
    part, _, rest = ref.partition(".")
    digits = "".join(ch for ch in rest if ch.isdigit())
    return (part, int(digits or 0), rest)


def _pct(x: float) -> str:
    return f"{x * 100:.2f}%"


def _stress_cell(st: dict[str, Any]) -> str:
    return _pct(st["fit"] / st["aligned"]) if st["aligned"] else "-"


def _pronunciation_line(p: dict[str, Any]) -> str:
    t, o = p["tales"], p["other"]
    return (
        f"Pronunciation (IPA) tables for {len(t['texts']) + len(o['texts'])} texts: the Tales "
        f"{t['covered']:,} of {t['lines']:,} lines covered ({_pct(t['covered_share'])}), Troilus "
        f"Book I and the short poems {o['covered']:,} of {o['lines']:,} "
        f"({_pct(o['covered_share'])})."
    )


def _vocabulary_line(v: dict[str, Any]) -> str:
    t, o = v["tales"], v["other"]
    return (
        f"Vocabulary study lists for {len(t['texts']) + len(o['texts'])} texts: the "
        f"{len(t['texts'])} Tales texts in the {t['order']} order ({t['new_forms']:,} forms), "
        f"then Troilus Book I and the short poems after them ({o['new_forms']:,} forms)."
    )


def _asks(s: dict[str, Any], catalogue: orders_mod.TaleOrderCatalogue) -> list[dict[str, Any]]:
    corpus, texts = s["corpus"], s["texts"]
    titles = {w.id: w.title for w in catalogue.works.values()}
    missing_titles = [titles[w] for w in corpus["works_missing"]]
    failing = sum(t["total"] - t["passed"] for t in texts)
    unrecognised = sum(
        c["count"]
        for t in texts
        if t["causes"]
        for c in t["causes"].values()
        if not c["recognised"]
    )
    unclassified = [t["title"] for t in texts if t["causes"] is None]
    st = corpus["stress"]
    reader = [t["title"] for t in texts if t["reader_page"]]
    rec = s["reconstruction"]
    runs = rec["runs"]
    src = s["sources"]
    pc = src["printed_checks"]

    read_aloud = {
        "ask": "Read aloud in the original",
        "has": [
            f"Reader pages with per-line IPA, final -e, syllable pattern, verdict and synthesised "
            f"playback for {len(reader)} of {corpus['texts']} committed texts "
            f"({corpus['lines']:,} lines).",
            f"Glossary over every corpus form: {s['glossary']['glossed_forms']:,} of "
            f"{s['glossary']['forms']:,} forms glossed, covering "
            f"{_pct(s['glossary']['token_share'])} of tokens; {s['glossary']['cited']:,} glosses "
            f"cite the pinned printed glossary ({s['glossary']['source']}).",
            f"Lexicon of {s['lexicon']['entries']} explicit entries for irregular words.",
            _pronunciation_line(s["pronunciation"]),
            _vocabulary_line(s["vocabulary"]),
        ],
        "lacks": [
            *(
                [
                    f"Corpus texts for {len(missing_titles)} of {corpus['works_total']} catalogue "
                    "works: " + ", ".join(missing_titles) + "."
                ]
                if missing_titles
                else []
            ),
            f"Playback: {speech_mod.NOTICE}",
            f"{s['glossary']['forms'] - s['glossary']['glossed_forms']:,} corpus forms have no "
            f"gloss yet ({s['glossary']['unsettled_unglossed']} of them checked against the "
            "printed glossary and left unsettled).",
            f"{s['glossary']['seed_entries'] - s['glossary']['cited']:,} seed glosses compiled "
            "before the pinned glossary cite no printed source.",
        ],
    }
    orders = {
        "ask": "Tale orders",
        "has": [
            f"{len(s['orders']['orders'])} sourced orders over {s['orders']['works']} works: "
            + ", ".join(o["id"] for o in s["orders"]["orders"])
            + ".",
            "Cited filters on "
            + ", ".join(f"{k} ({n} values)" for k, n in s["orders"]["filter_dimensions"].items())
            + f", and {s['orders']['links']} link passages.",
            f"Sources and analogues for all {src['tales']} tales: {src['entries']} cited entries.",
            f"{pc['checks']} recorded uncertainties and claims checked against "
            f"{pc['volumes']} pinned public-domain printed volumes ({pc['quotations']} verbatim "
            "quotations): " + ", ".join(f"{n} {o}" for o, n in pc["outcomes"].items()) + ".",
        ],
        "lacks": [
            f"{s['orders']['uncertain_notes']} recorded uncertainties in the orders and their "
            "sources that no pinned public-domain volume settles (each check names the volume "
            "that would).",
            f"{src['uncertain_entries']} of {src['entries']} source and analogue entries are "
            "marked uncertain.",
        ],
    }
    reconstruction = {
        "ask": "Reconstruction of the tales Chaucer planned and did not write",
        "has": [
            f"A ledger of {rec['missing_slots']} missing slots of {rec['slots']} under the "
            f"Host's plan ({rec['tellers']} tellers, {rec['taleless_tellers']} with no tale).",
            f"A template composer with {rec['analogues']} cited analogues and "
            + _template_counts(rec["templates_by_form"])
            + " templates, with evidence for "
            f"{rec['composition_pilgrims']} pilgrims who have no tale and "
            f"{rec['composition_tellers']} tellers who have one; it serves "
            f"{rec['served_missing_slots']} of the {rec['missing_slots']} missing slots.",
            f"{len(runs)} labelled machine reconstruction runs so far, "
            f"{sum(1 for r in runs if r['accepted'])} accepted by the reconstruction check.",
        ],
        "lacks": [
            f"{rec['missing_slots'] - rec['missing_slots_with_runs']} of "
            f"{rec['missing_slots']} missing slots have no run yet.",
            f"The composer ({rec['generator']}) fills its {rec['templates']} fixed templates; "
            "it does not write free verse.",
        ]
        + (
            [
                "The composer does not write these forms of the surviving tales, and uses "
                "another for their tellers: " + ", ".join(rec["forms_not_followed"]) + "."
            ]
            if rec["forms_not_followed"]
            else []
        ),
    }
    full = [r for r in runs if r["kind"] == "full"]
    if full:
        reconstruction["has"].append(
            f"{len(full)} full-length reconstruction(s) of at least 200 lines, with evidence, "
            "plan, scansion, validation and every failing line: "
            + ", ".join(f"{r['slot']} ({r['lines']} lines)" for r in full)
            + "."
        )
    gap = rec["taleless_tellers"] - rec["composition_pilgrims"]
    if gap > 0:
        reconstruction["lacks"].append(
            f"Composition evidence for {gap} of the {rec['taleless_tellers']} tellers with no tale."
        )
    validation = {
        "ask": "Validation",
        "has": [
            f"Passage validation on {len(s['validation']['criteria'])} separate criteria ("
            + ", ".join(s["validation"]["criteria"])
            + "), each against a corpus baseline.",
            f"Scansion of every corpus line: {corpus['passed']:,} of {corpus['lines']:,} pass "
            "the final -e validator.",
            f"A stress check (iambic, initial inversion, headless, broken-backed, feminine "
            f"ending; monosyllables free): {st['fit']:,} of {st['aligned']:,} aligned corpus "
            f"pentameter lines fit ({_pct(st['fit'] / st['aligned'])}), the corpus baseline.",
            f"An apparatus ({_entries(s['apparatus']['entries'])}) and "
            f"{s['apparatus']['variant_units']} variant-reading units.",
        ],
        "lacks": [
            "No combined score: by design the criteria are not averaged, and none measures "
            "authorship or quality.",
            f"{failing:,} corpus lines fail the validator, {unrecognised:,} of them for causes "
            "it does not recognise as valid metre.",
            f"{st['aligned'] - st['fit']:,} of {st['aligned']:,} aligned corpus pentameter "
            "lines fit no stress template: the check uses the transcriber's heuristic word "
            "stress, so its misfits are not errors in Chaucer's lines.",
            f"{st['unaligned']:,} corpus pentameter lines have a syllable count outside 9 to 11 "
            "and are not stress-checked.",
        ],
    }
    if unclassified:
        validation["lacks"].append(
            "Failure causes not classified for: " + ", ".join(unclassified) + "."
        )
    if not corpus["reports_current"]:
        validation["lacks"].append("Some committed reports do not match their corpus text.")
    return [read_aloud, orders, reconstruction, validation]


def dumps(status: dict[str, Any]) -> str:
    """Deterministic JSON text."""
    return json.dumps(status, indent=2, ensure_ascii=False) + "\n"


def render_markdown(s: dict[str, Any]) -> str:
    """``docs/STATUS.md``: the status as a page."""
    out = [
        "# Project status",
        "",
        "Generated by `chaucer status -o docs/STATUS.md` from the committed code and data; a "
        "test fails when this page and the data disagree. Do not edit it by hand.",
        "",
        "## Corpus texts",
        "",
        "| Text | File | Lines | Pass | Pass rate | Valid rate | Stress fit | Report current "
        "| Reader page |",
        "|------|------|------:|-----:|----------:|-----------:|-----------:|:--------------:"
        "|:-----------:|",
    ]
    for t in s["texts"]:
        valid = "-" if t["valid_rate"] is None else _pct(t["valid_rate"])
        out.append(
            f"| {t['title']} | `{t['file']}` | {t['lines']:,} | {t['passed']:,} | "
            f"{_pct(t['pass_rate'])} | {valid} | {_stress_cell(t['stress'])} | "
            f"{'yes' if t['report_current'] else 'NO'} | "
            f"{'yes' if t['reader_page'] else 'no'} |"
        )
    c = s["corpus"]
    rate = c["passed"] / c["lines"] if c["lines"] else 0.0
    out += [
        f"| **All** | | **{c['lines']:,}** | **{c['passed']:,}** | **{_pct(rate)}** | | "
        f"**{_stress_cell(c['stress'])}** | | |",
        "",
        "Stress fit: the share of pentameter lines of 9 to 11 syllables (as the validator counts "
        "them) whose word stress fits the iambic line, an initial inversion, a headless or "
        "broken-backed line, or a feminine ending (`chaucer.stress`); lines of other lengths are "
        f"not aligned ({c['stress']['unaligned']:,} in all). It is the corpus baseline for the "
        "`stress` criterion of `validate-passage`.",
        "",
        f"The corpus covers {len(c['works_covered'])} of the {c['works_total']} catalogue works.",
        "",
    ]
    prose = [(t, p) for t in s["texts"] for p in t["prose"]]
    if prose:
        out += [
            f"Lines and pass counts are verse only. {c['prose_lines']:,} prose lines are in the "
            "corpus but not scanned: "
            + "; ".join(f"{p['part']} in {t['title']} ({p['lines']:,} lines)" for t, p in prose)
            + f". Reason: {prose[0][1]['reason']}.",
            "",
        ]
    out += [
        "### Failure causes",
        "",
    ]
    causes = sorted({k for t in s["texts"] if t["causes"] for k in t["causes"]})
    if causes:
        out.append("| Text | " + " | ".join(f"`{k}`" for k in causes) + " |")
        out.append("|------|" + "|".join("-----:" for _ in causes) + "|")
        for t in s["texts"]:
            if t["causes"] is None:
                out.append(f"| {t['title']} | " + " | ".join("-" for _ in causes) + " |")
            else:
                cells = [str(t["causes"].get(k, {}).get("count", 0)) for k in causes]
                out.append(f"| {t['title']} | " + " | ".join(cells) + " |")
        recognised = sorted(
            {
                k
                for t in s["texts"]
                if t["causes"]
                for k, v in t["causes"].items()
                if v["recognised"]
            }
        )
        out += [
            "",
            "Causes recognised as valid metre (not errors): "
            + (", ".join(f"`{k}`" for k in recognised) or "none")
            + ".",
        ]
    else:
        out.append("No text has classified failure causes.")
    g, a, o, so, r = s["glossary"], s["apparatus"], s["orders"], s["sources"], s["reconstruction"]
    out += [
        "",
        "## Lexicon, glossary, apparatus",
        "",
        f"- Lexicon: {s['lexicon']['entries']} explicit entries.",
        "- " + _pronunciation_line(s["pronunciation"]),
        "- " + _vocabulary_line(s["vocabulary"]),
        f"- Glossary: {g['seed_entries']} seed glosses; {g['glossed_forms']:,} of {g['forms']:,} "
        f"forms glossed; {g['glossed_tokens']:,} of {g['tokens']:,} tokens "
        f"({_pct(g['token_share'])}); {g['cited']:,} glosses cited ({g['citations']:,} "
        f"citations of {g['source']}); {g['unsettled']} forms checked and left unsettled "
        f"({g['unsettled'] - g['unsettled_unglossed']} seed glosses without a printed source, "
        f"{g['unsettled_unglossed']} unglossed forms).",
        f"- Apparatus: {_entries(a['entries'])} ({', '.join(a['entry_ids'])}).",
        f"- Variant readings: {a['variant_units']} units, "
        f"{a['variant_refs'][0]} to {a['variant_refs'][-1]}."
        if a["variant_refs"]
        else "- Variant readings: none.",
        "",
        "## Tale orders and filters",
        "",
        "| Order | Name | Kind |",
        "|-------|------|------|",
    ]
    out += [f"| `{x['id']}` | {x['name']} | {x['kind']} |" for x in o["orders"]]
    out += [
        "",
        f"- Works catalogued: {o['works']}.",
        "- Filter dimensions: "
        + ", ".join(f"`{k}` ({n})" for k, n in o["filter_dimensions"].items())
        + f"; link passages: {o['links']}.",
        f"- Recorded uncertainties in orders and their sources: {o['uncertain_notes']}.",
        "",
        "## Sources and analogues",
        "",
        f"- Tales covered: {so['tales']}; entries: {so['entries']} ("
        + ", ".join(f"{k} {n}" for k, n in so["by_relationship"].items())
        + f"); marked uncertain: {so['uncertain_entries']}.",
        "- Tales with no source or analogue entry: "
        + (", ".join(f"`{t}`" for t in so["tales_without_entries"]) or "none")
        + ".",
        "- Pilgrims who tell no tale, with quoted corpus evidence: "
        f"{so['pilgrims_with_evidence']}.",
        f"- Checked against pinned public-domain printed volumes "
        f"(`src/chaucer/data/printed_checks.json`): {so['printed_checks']['checks']} checks, "
        f"{so['printed_checks']['quotations']} quotations from "
        f"{so['printed_checks']['volumes']} volumes; "
        + ", ".join(f"{o} {n}" for o, n in so["printed_checks"]["outcomes"].items())
        + ".",
        "",
        "## Reconstruction",
        "",
        f"- Plan `{r['plan']}`: {r['slots']} slots, {r['missing_slots']} missing; "
        f"{r['tellers']} tellers, {r['taleless_tellers']} with no surviving tale.",
        f"- Composer: {r['analogues']} analogues, {r['templates']} templates, evidence for "
        f"{r['composition_pilgrims']} pilgrims with no tale and {r['composition_tellers']} "
        f"tellers with one; serves {r['served_missing_slots']} of {r['missing_slots']} "
        "missing slots.",
        f"- Runs so far: {len(r['runs'])}.",
        "",
    ]
    if r["runs"]:
        out += [
            "| Run | Kind | Slot | Lines | Metre pass rate | Stress fit | Accepted |",
            "|-----|------|------|------:|----------------:|-----------:|:--------:|",
        ]
        out += [
            f"| `{x['path']}` | {x['kind']} | `{x['slot']}` | {x['lines']} | "
            f"{_pct(x['metre_pass_rate'])} | "
            f"{'-' if x['stress_fit_rate'] is None else _pct(x['stress_fit_rate'])} | "
            f"{'yes' if x['accepted'] else 'no'} |"
            for x in r["runs"]
        ]
        out.append("")
    out += [
        "## Validation",
        "",
        "- Passage-validation criteria, reported separately: "
        + ", ".join(f"`{k}`" for k in s["validation"]["criteria"])
        + ". Combined score: none.",
        "",
        "## The owner's four asks",
        "",
    ]
    for ask in s["asks"]:
        out += [f"### {ask['ask']}", "", "Has:", ""]
        out += [f"- {x}" for x in ask["has"]]
        out += ["", "Lacks:", ""]
        out += [f"- {x}" for x in ask["lacks"]]
        out.append("")
    return "\n".join(out).rstrip("\n") + "\n"


def format_text(s: dict[str, Any]) -> str:
    """A short terminal summary."""
    c = s["corpus"]
    out = [
        f"Corpus: {c['texts']} texts, {c['lines']:,} lines, {c['passed']:,} pass "
        f"({_pct(c['passed'] / c['lines'] if c['lines'] else 0)}); "
        f"{len(c['works_covered'])}/{c['works_total']} works",
    ]
    for t in s["texts"]:
        causes = (
            "causes not classified"
            if t["causes"] is None
            else ", ".join(f"{k} {v['count']}" for k, v in t["causes"].items() if v["count"])
        )
        out.append(
            f"  {t['title']}: {t['lines']:,} lines, {_pct(t['pass_rate'])} pass; {causes}"
            + ("" if t["report_current"] else " [report out of date]")
        )
    g = s["glossary"]
    out += [
        f"Lexicon: {s['lexicon']['entries']} entries",
        f"Glossary: {g['glossed_forms']:,}/{g['forms']:,} forms, {_pct(g['token_share'])} tokens, "
        f"{g['cited']:,} cited",
        f"Apparatus: {_entries(s['apparatus']['entries'])}; variants: "
        f"{s['apparatus']['variant_units']} units",
        f"Tale orders: {len(s['orders']['orders'])}; filters: "
        + ", ".join(s["orders"]["filter_dimensions"]),
        f"Sources and analogues: {s['sources']['entries']} entries over "
        f"{s['sources']['tales']} tales",
        f"Reconstruction: {s['reconstruction']['missing_slots']} missing slots, "
        f"{len(s['reconstruction']['runs'])} runs",
        "",
    ]
    for ask in s["asks"]:
        out.append(f"{ask['ask']}")
        out += [f"  has:   {x}" for x in ask["has"]]
        out += [f"  lacks: {x}" for x in ask["lacks"]]
    return "\n".join(out) + "\n"
