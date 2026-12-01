"""Every committed Group A corpus: provenance, refs, and artefacts equal to fresh renders."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

from chaucer import corpus, manifest, practice, render, triage

ROOT = Path(__file__).parent.parent
UPSTREAM_SHA256 = "2506000b31a78ae72dd9d1dd755fb3f305c42516b293960c222ad78509fc00db"
UPSTREAM_COMMIT = "1e7f4c2ef672531d0676159202f2f9e2520e174c"

# corpus id, file stem, ref ranges (prefix, first, last), extraction section, practice start
TEXTS = [
    ("chaucer-gp-skeat", "chaucer_gp_skeat", [("GP", 1, 858)], "gp", "GP.1"),
    ("chaucer-knt-skeat", "chaucer_knt_skeat", [("KnT", 859, 3108)], "knt", "KnT.859"),
    (
        "chaucer-mil-skeat",
        "chaucer_mil_skeat",
        [("MilP", 3109, 3186), ("MilT", 3187, 3854)],
        "mil",
        "MilP.3109",
    ),
]
IDS = [t[0] for t in TEXTS]


def _path(stem: str, suffix: str) -> Path:
    return ROOT / "corpus" / f"{stem}{suffix}"


def _entry(corpus_id: str) -> dict:
    return next(c for c in manifest.load().data["corpora"] if c["id"] == corpus_id)


def test_manifest_lists_exactly_the_committed_texts():
    assert [c["id"] for c in manifest.load().data["corpora"]] == IDS


@pytest.mark.parametrize(("corpus_id", "stem", "ranges", "section", "start"), TEXTS, ids=IDS)
def test_refs_are_skeats_group_a_numbers_in_order(corpus_id, stem, ranges, section, start):
    lines = corpus.parse_corpus(_path(stem, ".txt").read_bytes(), stem)
    numbered = [ln.ref for ln in lines if re.fullmatch(r"[A-Za-z]+\.\d+", ln.ref)]
    expected = [f"{p}.{n}" for p, first, last in ranges for n in range(first, last + 1)]
    assert numbered == expected
    assert lines[0].ref == start


@pytest.mark.parametrize(("corpus_id", "stem", "ranges", "section", "start"), TEXTS, ids=IDS)
def test_provenance_header_names_the_source(corpus_id, stem, ranges, section, start):
    text = _path(stem, ".txt").read_text("utf-8")
    header = "\n".join(ln for ln in text.splitlines() if ln.startswith("#"))
    assert "W. W. Skeat (ed.)" in header and "1900" in header
    assert "Public domain" in header
    assert "Project Gutenberg #22120" in header
    assert UPSTREAM_COMMIT in header
    assert "scripts/extract_skeat_gp.py" in header
    entry = _entry(corpus_id)
    assert entry["upstream_sha256"] == UPSTREAM_SHA256
    assert entry["upstream_commit"] == UPSTREAM_COMMIT
    assert entry["retrieved"] in header
    if section != "gp":
        assert UPSTREAM_SHA256 in header
        assert entry["extraction"] == f"scripts/extract_skeat_gp.py {section}"


@pytest.mark.parametrize(("corpus_id", "stem", "ranges", "section", "start"), TEXTS, ids=IDS)
def test_committed_report_is_current_and_carries_the_sha256(
    corpus_id, stem, ranges, section, start
):
    src = _path(stem, ".txt")
    report_path = _path(stem, ".report.json")
    assert report_path.read_text("utf-8") == corpus.dumps(corpus.ingest_file(src))
    report = json.loads(report_path.read_text("utf-8"))
    assert report["source"] == {
        "file": src.name,
        "sha256": hashlib.sha256(src.read_bytes()).hexdigest(),
    }


@pytest.mark.parametrize(("corpus_id", "stem", "ranges", "section", "start"), TEXTS, ids=IDS)
def test_manifest_totals_equal_the_committed_report(corpus_id, stem, ranges, section, start):
    entry = _entry(corpus_id)
    assert entry["file"] == f"corpus/{stem}.txt"
    assert entry["report"] == entry["result"]["report"] == f"corpus/{stem}.report.json"
    summary = json.loads(_path(stem, ".report.json").read_text("utf-8"))["summary"]
    for key in ("total", "passed", "failed", "pass_rate"):
        assert entry["result"][key] == summary[key]


@pytest.mark.parametrize(("corpus_id", "stem", "ranges", "section", "start"), TEXTS, ids=IDS)
def test_committed_triage_is_current(corpus_id, stem, ranges, section, start):
    src = _path(stem, ".txt")
    fresh = corpus.dumps(triage.triage(src.read_bytes(), src.name, src.stem))
    assert _path(stem, ".triage.json").read_text("utf-8") == fresh


@pytest.mark.parametrize(("corpus_id", "stem", "ranges", "section", "start"), TEXTS, ids=IDS)
def test_committed_report_page_is_current(corpus_id, stem, ranges, section, start):
    report = json.loads(_path(stem, ".report.json").read_text("utf-8"))
    assert _path(stem, ".report.html").read_text("utf-8") == render.render_report(report)


@pytest.mark.parametrize(("corpus_id", "stem", "ranges", "section", "start"), TEXTS, ids=IDS)
def test_committed_practice_sheet_is_current(corpus_id, stem, ranges, section, start):
    src = _path(stem, ".txt")
    chosen = practice.select_lines(corpus.parse_corpus(src.read_bytes(), src.stem), start, 12)
    fresh = practice.render_sheet(chosen, src.name, None, 3)
    assert _path(stem, ".practice.html").read_text("utf-8") == fresh


def test_pass_rates_per_text():
    rates = {
        c["id"]: (c["result"]["passed"], c["result"]["total"])
        for c in manifest.load().data["corpora"]
    }
    assert rates == {
        "chaucer-gp-skeat": (674, 860),
        "chaucer-knt-skeat": (1643, 2250),
        "chaucer-mil-skeat": (577, 746),
    }


def _script():
    spec = importlib.util.spec_from_file_location(
        "extract_skeat_gp", ROOT / "scripts" / "extract_skeat_gp.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    # dataclasses resolves string annotations through sys.modules
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


# A miniature of the upstream layout: headings between ornament rows, a rubric, an epigraph,
# apparatus paragraphs (with and without a stop after the number), a page marker, a margin note,
# a retitling heading, and a misprinted margin number the section records.
SAMPLE = """\
THE MILLER'S PROLOGUE.

       *       *       *       *       *

  HERE FOLWEN THE WORDES BITWENE THE HOST AND THE MILLERE.

  _Iamque domos patrias_
                          [Statius, _Theb._ xii.]

  Whan that the Knight had thus his tale y-told,
  In al the route nas ther yong ne old                        3110
  Ther been ful gode wyves many oon,             [T. _om._

    3110 E. Wheither.   COLOPHON. _From_ Cm.

[90: T. 3134-3166.]

       *       *       *       *       *

THE MILLERES TALE.

       *       *       *       *       *

      HERE BIGINNETH THE MILLERE HIS TALE.

  Whylom ther was dwellinge at Oxenford
  A riche gnof, that gestes heeld to bord,                    3353

    3112. E. _om._

THE REEVE'S PROLOGUE
"""


def test_extraction_handles_rubrics_apparatus_retitling_and_recorded_misprints():
    script = _script()
    sample = script.Section(
        "THE MILLER'S PROLOGUE.",
        "THE REEVE'S PROLOGUE",
        3109,
        "MilP",
        {"THE MILLERES TALE.": "MilT"},
        frozenset({(3353, 3113)}),
    )
    script.SECTIONS["sample"] = sample
    try:
        rows = script.extract(SAMPLE, "sample")
    finally:
        del script.SECTIONS["sample"]
    assert rows == [
        ("MilP.3109", "Whan that the Knight had thus his tale y-told,"),
        ("MilP.3110", "In al the route nas ther yong ne old"),
        ("MilP.3111", "Ther been ful gode wyves many oon,"),
        ("MilT.3112", "Whylom ther was dwellinge at Oxenford"),
        ("MilT.3113", "A riche gnof, that gestes heeld to bord,"),
    ]


def test_extraction_aborts_on_an_unrecorded_misprint():
    script = _script()
    text = SAMPLE.replace("3353", "3999")
    script.SECTIONS["sample"] = script.Section(
        "THE MILLER'S PROLOGUE.", "THE REEVE'S PROLOGUE", 3109, "MilP"
    )
    try:
        with pytest.raises(SystemExit, match="3999"):
            script.extract(text, "sample")
    finally:
        del script.SECTIONS["sample"]


def test_extraction_sections_cover_the_committed_texts():
    script = _script()
    assert set(script.SECTIONS) == {section for *_, section, _ in TEXTS}
    assert {s.first for s in script.SECTIONS.values()} == {1, 859, 3109}
