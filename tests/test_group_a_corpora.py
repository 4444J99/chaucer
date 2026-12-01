"""Every committed Skeat corpus (Group A, and Group B's Man of Law): provenance, refs, forms,
per-part pass rates, and artefacts equal to fresh renders."""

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
    (
        "chaucer-rv-skeat",
        "chaucer_rv_skeat",
        [("RvP", 3855, 3920), ("RvT", 3921, 4324)],
        "rv",
        "RvP.3855",
    ),
    (
        "chaucer-ck-skeat",
        "chaucer_ck_skeat",
        [("CkP", 4325, 4364), ("CkT", 4365, 4422)],
        "ck",
        "CkP.4325",
    ),
    (
        "chaucer-ml-skeat",
        "chaucer_ml_skeat",
        [("MLI", 1, 98), ("MLP", 99, 133), ("MLT", 134, 1162), ("MLE", 1163, 1190)],
        "ml",
        "MLI.1",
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
def test_refs_are_skeats_line_numbers_in_order(corpus_id, stem, ranges, section, start):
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
        "chaucer-rv-skeat": (351, 470),
        "chaucer-ck-skeat": (71, 98),
        "chaucer-ml-skeat": (841, 1190),
    }


# part -> (form, passed, total) and, for a stanzaic part, (stanzas, stanzas passing in every line)
PARTS = {
    "chaucer_gp_skeat": {"GP": ("heroic_couplet", 674, 860)},
    "chaucer_knt_skeat": {"KnT": ("heroic_couplet", 1643, 2250)},
    "chaucer_mil_skeat": {
        "MilP": ("heroic_couplet", 60, 78),
        "MilT": ("heroic_couplet", 517, 668),
    },
    "chaucer_rv_skeat": {
        "RvP": ("heroic_couplet", 50, 66),
        "RvT": ("heroic_couplet", 301, 404),
    },
    "chaucer_ck_skeat": {
        "CkP": ("heroic_couplet", 26, 40),
        "CkT": ("heroic_couplet", 45, 58),
    },
    "chaucer_ml_skeat": {
        "MLI": ("heroic_couplet", 68, 98),
        "MLP": ("rhyme_royal", 22, 35, 5, 0),
        "MLT": ("rhyme_royal", 732, 1029, 147, 11),
        "MLE": ("heroic_couplet", 19, 28),
    },
}


@pytest.mark.parametrize(("corpus_id", "stem", "ranges", "section", "start"), TEXTS, ids=IDS)
def test_pass_rate_per_part(corpus_id, stem, ranges, section, start):
    report = json.loads(_path(stem, ".report.json").read_text("utf-8"))
    got = {}
    for part in report["parts"]:
        row = (part["form"], part["passed"], part["total"])
        if "stanzas" in part:
            row += (part["stanzas"], part["stanzas_all_pass"])
        got[part["part"]] = row
        assert part["pass_rate"] == round(part["passed"] / part["total"], 4)
    assert got == PARTS[stem]
    assert [(p["first"], p["last"]) for p in report["parts"]] == [
        (f"{prefix}.{first}", f"{prefix}.{last}") for prefix, first, last in ranges
    ] or stem == "chaucer_gp_skeat"
    assert sum(p["total"] for p in report["parts"]) == report["summary"]["total"]


def test_man_of_law_rhyme_royal_is_read_in_stanzas():
    lines = corpus.parse_corpus(_path("chaucer_ml_skeat", ".txt").read_bytes(), "ml")
    by_ref = {ln.ref: ln for ln in lines}
    assert by_ref["MLI.98"].form == "heroic_couplet" and by_ref["MLI.98"].stanza is None
    assert by_ref["MLE.1163"].form == "heroic_couplet" and by_ref["MLE.1163"].stanza is None
    assert (by_ref["MLP.99"].stanza, by_ref["MLP.99"].stanza_line) == (1, 1)
    assert (by_ref["MLP.133"].stanza, by_ref["MLP.133"].stanza_line) == (5, 7)
    assert (by_ref["MLT.134"].stanza, by_ref["MLT.134"].stanza_line) == (1, 1)
    assert (by_ref["MLT.1162"].stanza, by_ref["MLT.1162"].stanza_line) == (147, 7)
    # the first stanza of the Tale rhymes ababbcc: companye / trewe / spycerye / hewe / newe /
    # chaffare / ware; its rhyme pairs follow the scheme, not consecutive rows
    pairs = [
        (a.ref, b.ref)
        for a, b in corpus.rhyme_pairs(lines)
        if a.ref.startswith("MLT.") and int(a.ref[4:]) < 141
    ]
    assert pairs == [
        ("MLT.134", "MLT.136"),
        ("MLT.135", "MLT.137"),
        ("MLT.137", "MLT.138"),
        ("MLT.139", "MLT.140"),
    ]
    report = json.loads(_path("chaucer_ml_skeat", ".report.json").read_text("utf-8"))
    rows = {r["ref"]: r for r in report["lines"]}
    assert (rows["MLT.140"]["form"], rows["MLT.140"]["stanza"], rows["MLT.140"]["stanza_line"]) == (
        "rhyme_royal",
        1,
        7,
    )
    assert "stanza" not in rows["MLI.1"] and "form" not in rows["MLI.1"]


def test_every_rhyme_royal_stanza_ends_in_a_rhyming_couplet():
    """Lines 6 and 7 of each stanza share their final letters far more often than lines 5 and 6
    do, which they would not if the stanza count had slipped by a line anywhere."""
    lines = corpus.parse_corpus(_path("chaucer_ml_skeat", ".txt").read_bytes(), "ml")
    ends: dict[tuple[str, int], dict[int, str]] = {}
    for ln in lines:
        if ln.stanza is not None:
            word = re.findall(r"[A-Za-zë]+", ln.text)[-1].lower()
            ends.setdefault((ln.ref.split(".")[0], ln.stanza), {})[ln.stanza_line] = word[-2:]
    couplet = sum(e[6] == e[7] for e in ends.values())
    cross = sum(e[5] == e[6] for e in ends.values())
    assert len(ends) == 152
    assert couplet >= 140 and cross <= 15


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
    assert {s.first for s in script.SECTIONS.values()} == {1, 859, 3109, 3855, 4325}
    assert script.form_rows("ml") == ["# form: rhyme_royal MLP MLT"]
    assert script.form_rows("rv") == []
    ml = _path("chaucer_ml_skeat", ".txt").read_text("utf-8")
    assert "# form: rhyme_royal MLP MLT" in ml.splitlines()


# Group B's layout: a heading switching to a stanzaic part, stanza paragraphs, a margin gloss
# that pushes a line number onto its own row, and a spurious link quoted in the apparatus.
STANZA_SAMPLE = """GROUP B.

  Our Hoste sey wel that the brighte sonne
  The ark of his artificial day had ronne

       *       *       *       *       *

THE TALE OF THE MAN OF LAWE.

  In Surrie whylom dwelte a companye
  Of chapmen riche, and therto sadde and trewe,                  4
  That wyde-wher senten her spycerye,
  Clothes of gold, and satins riche of hewe;
  Her chaffar was so thrifty and so newe,                     (40)
  That every wight hath deyntee to chaffare
  With hem, and eek to sellen hem hir ware.

    4. E. note.

  O foule lust of luxurie! lo, thyn ende!                AUCTOR.
  10
  Nat only that thou feyntest mannes minde,
  And one,
  And two,
  And three,
  And four,
  And five.

      'Now freendes,' seide our Hoost so dere,
      'How lyketh you by Iohn the Pardonere?

THE SHIPMANNES TALE.
"""


def _stanza_section(script, **kw):
    return script.Section(
        "GROUP B.",
        "THE SHIPMANNES TALE.",
        1,
        "MLI",
        {"THE TALE OF THE MAN OF LAWE.": "MLT"},
        drop=frozenset({"'Now freendes,' seide our Hoost so dere,"}),
        stanzas={"MLT": ("rhyme_royal", 7)},
        **kw,
    )


def test_extraction_reads_stanzas_wrapped_margin_numbers_and_drops_quoted_links():
    script = _script()
    script.SECTIONS["sample"] = _stanza_section(script)
    try:
        rows = script.extract(STANZA_SAMPLE, "sample")
    finally:
        del script.SECTIONS["sample"]
    refs = [r for r, _ in rows]
    assert refs == ["MLI.1", "MLI.2"] + [f"MLT.{n}" for n in range(3, 17)]
    assert rows[9] == ("MLT.10", "O foule lust of luxurie! lo, thyn ende!")
    assert all("Freendes" not in t and "freendes" not in t for _, t in rows)


def test_extraction_aborts_when_a_paragraph_opens_inside_a_stanza():
    script = _script()
    # a paragraph break after the second stanza's second line puts one inside the stanza
    text = STANZA_SAMPLE.replace("minde,\n  And one,\n", "minde,\n\n  And one,\n")
    script.SECTIONS["sample"] = _stanza_section(script)
    try:
        with pytest.raises(SystemExit, match="inside a stanza at offset 9"):
            script.extract(text, "sample")
    finally:
        del script.SECTIONS["sample"]


def test_extraction_aborts_on_a_broken_stanza_count_or_a_missing_dropped_paragraph():
    script = _script()
    short = STANZA_SAMPLE.replace("  And five.\n", "")
    script.SECTIONS["sample"] = _stanza_section(script)
    try:
        with pytest.raises(SystemExit, match="whole number of rhyme_royal stanzas"):
            script.extract(short, "sample")
        no_link = STANZA_SAMPLE.split("      'Now freendes,'")[0] + "THE SHIPMANNES TALE.\n"
        with pytest.raises(SystemExit, match="not found"):
            script.extract(no_link, "sample")
    finally:
        del script.SECTIONS["sample"]
