"""Every committed Skeat corpus (Groups A to I, the whole Canterbury Tales): provenance, refs,
forms (couplets, rhyme royal, sixain, the Monk's stanza, tail-rhyme and prose), per-part pass
rates, and artefacts equal to fresh renders."""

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
    (
        "chaucer-wb-skeat",
        "chaucer_wb_skeat",
        [("WBP", 1, 856), ("WBT", 857, 1264)],
        "wb",
        "WBP.1",
    ),
    (
        "chaucer-fr-skeat",
        "chaucer_fr_skeat",
        [("FrP", 1265, 1298), ("FrT", 1299, 1664)],
        "fr",
        "FrP.1265",
    ),
    (
        "chaucer-sum-skeat",
        "chaucer_sum_skeat",
        [("SumP", 1665, 1708), ("SumT", 1709, 2294)],
        "sum",
        "SumP.1665",
    ),
    (
        "chaucer-cl-skeat",
        "chaucer_cl_skeat",
        [("ClP", 1, 56), ("ClT", 57, 1176), ("ClEnv", 1177, 1212)],
        "cl",
        "ClP.1",
    ),
    (
        "chaucer-mer-skeat",
        "chaucer_mer_skeat",
        [("MerP", 1213, 1244), ("MerT", 1245, 2418), ("MerE", 2419, 2440)],
        "mer",
        "MerP.1213",
    ),
    (
        "chaucer-sq-skeat",
        "chaucer_sq_skeat",
        [("SqP", 1, 8), ("SqT", 9, 672)],
        "sq",
        "SqP.1",
    ),
    (
        "chaucer-fkl-skeat",
        "chaucer_fkl_skeat",
        [("FranW", 673, 708), ("FranP", 709, 728), ("FranT", 729, 1624)],
        "fkl",
        "FranW.673",
    ),
    ("chaucer-phy-skeat", "chaucer_phy_skeat", [("PhyT", 1, 286)], "phy", "PhyT.1"),
    (
        "chaucer-pard-skeat",
        "chaucer_pard_skeat",
        [("PardW", 287, 328), ("PardP", 329, 462), ("PardT", 463, 968)],
        "pard",
        "PardW.287",
    ),
    ("chaucer-shp-skeat", "chaucer_shp_skeat", [("ShipT", 1191, 1624)], "shp", "ShipT.1191"),
    (
        "chaucer-pri-skeat",
        "chaucer_pri_skeat",
        [("PriW", 1625, 1642), ("PrP", 1643, 1677), ("PrT", 1678, 1880)],
        "pri",
        "PriW.1625",
    ),
    (
        "chaucer-th-skeat",
        "chaucer_th_skeat",
        [("ThP", 1881, 1901), ("Thop", 1902, 2108)],
        "th",
        "ThP.1881",
    ),
    (
        "chaucer-mel-skeat",
        "chaucer_mel_skeat",
        [("MelP", 2109, 2156), ("Mel", 2157, 3078)],
        "mel",
        "MelP.2109",
    ),
    (
        "chaucer-mk-skeat",
        "chaucer_mk_skeat",
        [("MkP", 3079, 3180), ("MkT", 3181, 3956)],
        "mk",
        "MkP.3079",
    ),
    (
        "chaucer-npt-skeat",
        "chaucer_npt_skeat",
        [("NPP", 3957, 4010), ("NPT", 4011, 4636), ("NPE", 4637, 4652)],
        "npt",
        "NPP.3957",
    ),
    (
        "chaucer-sn-skeat",
        "chaucer_sn_skeat",
        [("SNP", 1, 119), ("SNT", 120, 553)],
        "sn",
        "SNP.1",
    ),
    (
        "chaucer-cy-skeat",
        "chaucer_cy_skeat",
        [("CYP", 554, 719), ("CYT", 720, 1481)],
        "cy",
        "CYP.554",
    ),
    (
        "chaucer-mcp-skeat",
        "chaucer_mcp_skeat",
        [("McP", 1, 104), ("McT", 105, 362)],
        "mcp",
        "McP.1",
    ),
    (
        "chaucer-pars-skeat",
        "chaucer_pars_skeat",
        [("ParsP", 1, 74), ("ParsT", 75, 1080), ("Ret", 1081, 1092)],
        "pars",
        "ParsP.1",
    ),
]
# parts in prose: in the corpus file and its refs, but not scanned
PROSE_PARTS = {"Mel", "ParsT", "Ret"}
IDS = [t[0] for t in TEXTS]


def _path(stem: str, suffix: str) -> Path:
    return ROOT / "corpus" / f"{stem}{suffix}"


def _entry(corpus_id: str) -> dict:
    return next(c for c in manifest.load().data["corpora"] if c["id"] == corpus_id)


def test_manifest_lists_exactly_the_committed_texts():
    assert [c["id"] for c in manifest.load().data["corpora"]] == IDS


@pytest.mark.parametrize(("corpus_id", "stem", "ranges", "section", "start"), TEXTS, ids=IDS)
def test_refs_are_skeats_line_numbers_in_order(corpus_id, stem, ranges, section, start):
    data = _path(stem, ".txt").read_bytes()
    # every prose part follows the verse in its file, so verse refs then prose refs is file order
    lines = corpus.parse_corpus(data, stem) + corpus.parse_prose(data, stem)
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
        "chaucer-gp-skeat": (684, 860),
        "chaucer-knt-skeat": (1744, 2250),
        "chaucer-mil-skeat": (596, 746),
        "chaucer-rv-skeat": (356, 470),
        "chaucer-ck-skeat": (74, 98),
        "chaucer-ml-skeat": (868, 1190),
        "chaucer-wb-skeat": (879, 1264),
        "chaucer-fr-skeat": (289, 400),
        "chaucer-sum-skeat": (469, 630),
        "chaucer-cl-skeat": (1011, 1212),
        "chaucer-mer-skeat": (904, 1228),
        "chaucer-sq-skeat": (499, 672),
        "chaucer-fkl-skeat": (644, 952),
        "chaucer-phy-skeat": (234, 286),
        "chaucer-pard-skeat": (503, 682),
        "chaucer-shp-skeat": (335, 434),
        "chaucer-pri-skeat": (213, 256),
        "chaucer-th-skeat": (191, 228),
        "chaucer-mel-skeat": (42, 48),
        "chaucer-mk-skeat": (707, 878),
        "chaucer-npt-skeat": (511, 696),
        "chaucer-sn-skeat": (409, 553),
        "chaucer-cy-skeat": (709, 928),
        "chaucer-mcp-skeat": (267, 362),
        "chaucer-pars-skeat": (62, 74),
    }


# part -> (form, passed, total) and, for a stanzaic part, (stanzas, stanzas passing in every line)
PARTS = {
    "chaucer_gp_skeat": {"GP": ("heroic_couplet", 684, 860)},
    "chaucer_knt_skeat": {"KnT": ("heroic_couplet", 1744, 2250)},
    "chaucer_mil_skeat": {
        "MilP": ("heroic_couplet", 63, 78),
        "MilT": ("heroic_couplet", 533, 668),
    },
    "chaucer_rv_skeat": {
        "RvP": ("heroic_couplet", 50, 66),
        "RvT": ("heroic_couplet", 306, 404),
    },
    "chaucer_ck_skeat": {
        "CkP": ("heroic_couplet", 27, 40),
        "CkT": ("heroic_couplet", 47, 58),
    },
    "chaucer_ml_skeat": {
        "MLI": ("heroic_couplet", 69, 98),
        "MLP": ("rhyme_royal", 22, 35, 5, 0),
        "MLT": ("rhyme_royal", 756, 1029, 147, 16),
        "MLE": ("heroic_couplet", 21, 28),
    },
    "chaucer_wb_skeat": {
        "WBP": ("heroic_couplet", 588, 856),
        "WBT": ("heroic_couplet", 291, 408),
    },
    "chaucer_fr_skeat": {
        "FrP": ("heroic_couplet", 27, 34),
        "FrT": ("heroic_couplet", 262, 366),
    },
    "chaucer_sum_skeat": {
        "SumP": ("heroic_couplet", 32, 44),
        "SumT": ("heroic_couplet", 437, 586),
    },
    "chaucer_cl_skeat": {
        "ClP": ("heroic_couplet", 50, 56),
        "ClT": ("rhyme_royal", 930, 1120, 160, 41),
        "ClEnv": ("sixain", 31, 36, 6, 3),
    },
    "chaucer_mer_skeat": {
        "MerP": ("heroic_couplet", 27, 32),
        "MerT": ("heroic_couplet", 862, 1174),
        "MerE": ("heroic_couplet", 15, 22),
    },
    "chaucer_sq_skeat": {
        "SqP": ("heroic_couplet", 4, 8),
        "SqT": ("heroic_couplet", 495, 664),
    },
    "chaucer_fkl_skeat": {
        "FranW": ("heroic_couplet", 27, 36),
        "FranP": ("heroic_couplet", 14, 20),
        "FranT": ("heroic_couplet", 603, 896),
    },
    "chaucer_phy_skeat": {"PhyT": ("heroic_couplet", 234, 286)},
    "chaucer_pard_skeat": {
        "PardW": ("heroic_couplet", 30, 42),
        "PardP": ("heroic_couplet", 108, 134),
        "PardT": ("heroic_couplet", 365, 506),
    },
    "chaucer_shp_skeat": {"ShipT": ("heroic_couplet", 335, 434)},
    "chaucer_pri_skeat": {
        "PriW": ("heroic_couplet", 15, 18),
        "PrP": ("rhyme_royal", 29, 35, 5, 1),
        "PrT": ("rhyme_royal", 169, 203, 29, 6),
    },
    "chaucer_th_skeat": {
        "ThP": ("rhyme_royal", 18, 21, 3, 1),
        "Thop": ("tail_rhyme", 173, 207, 32, 9),
    },
    "chaucer_mel_skeat": {"MelP": ("heroic_couplet", 42, 48)},
    "chaucer_mk_skeat": {
        "MkP": ("heroic_couplet", 81, 102),
        "MkT": ("monk_stanza", 626, 776, 97, 20),
    },
    "chaucer_npt_skeat": {
        "NPP": ("heroic_couplet", 35, 54),
        "NPT": ("heroic_couplet", 463, 626),
        "NPE": ("heroic_couplet", 13, 16),
    },
    "chaucer_sn_skeat": {
        "SNP": ("rhyme_royal", 83, 119, 17, 3),
        "SNT": ("rhyme_royal", 326, 434, 62, 10),
    },
    "chaucer_cy_skeat": {
        "CYP": ("heroic_couplet", 132, 166),
        "CYT": ("heroic_couplet", 577, 762),
    },
    "chaucer_mcp_skeat": {
        "McP": ("heroic_couplet", 77, 104),
        "McT": ("heroic_couplet", 190, 258),
    },
    "chaucer_pars_skeat": {"ParsP": ("heroic_couplet", 62, 74)},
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
        (f"{prefix}.{first}", f"{prefix}.{last}")
        for prefix, first, last in ranges
        if prefix not in PROSE_PARTS
    ] or stem == "chaucer_gp_skeat"
    assert [(p["part"], p["first"], p["last"], p["lines"]) for p in report.get("prose", [])] == [
        (prefix, f"{prefix}.{first}", f"{prefix}.{last}", last - first + 1)
        for prefix, first, last in ranges
        if prefix in PROSE_PARTS
    ]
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


def _stanza_ends(stem: str, form: str) -> dict[tuple[str, int], dict[int, str]]:
    lines = corpus.parse_corpus(_path(stem, ".txt").read_bytes(), stem)
    ends: dict[tuple[str, int], dict[int, str]] = {}
    for ln in lines:
        if ln.form == form:
            word = re.findall(r"[A-Za-zë]+", ln.text)[-1].lower()
            ends.setdefault((ln.ref.split(".")[0], ln.stanza), {})[ln.stanza_line] = word[-2:]
    return ends


@pytest.mark.parametrize(
    ("stem", "stanzas", "min_couplet", "max_cross"),
    [("chaucer_ml_skeat", 152, 140, 15), ("chaucer_cl_skeat", 160, 145, 16)],
)
def test_every_rhyme_royal_stanza_ends_in_a_rhyming_couplet(stem, stanzas, min_couplet, max_cross):
    """Lines 6 and 7 of each stanza share their final letters far more often than lines 5 and 6
    do, which they would not if the stanza count had slipped by a line anywhere."""
    ends = _stanza_ends(stem, "rhyme_royal")
    couplet = sum(e[6] == e[7] for e in ends.values())
    cross = sum(e[5] == e[6] for e in ends.values())
    assert len(ends) == stanzas
    assert couplet >= min_couplet and cross <= max_cross


def test_clerks_envoy_is_six_sixains_on_three_rhymes():
    """Lenvoy de Chaucer rhymes ababcb in every stanza, and Chaucer keeps the same three rhymes
    (-ence, -aille, -inde) through all six; a slipped count would break both."""
    ends = _stanza_ends("chaucer_cl_skeat", "sixain")
    assert sorted(ends) == [("ClEnv", n) for n in range(1, 7)]
    for e in ends.values():
        assert (e[1], e[2], e[3], e[4], e[5], e[6]) == ("ce", "le", "ce", "le", "de", "le")
    lines = corpus.parse_corpus(_path("chaucer_cl_skeat", ".txt").read_bytes(), "cl")
    pairs = [(a.ref, b.ref) for a, b in corpus.rhyme_pairs(lines) if a.ref.startswith("ClEnv.")]
    assert pairs[:3] == [
        ("ClEnv.1177", "ClEnv.1179"),
        ("ClEnv.1178", "ClEnv.1180"),
        ("ClEnv.1180", "ClEnv.1182"),
    ]
    assert len(pairs) == 18
    by_ref = {ln.ref: ln for ln in lines}
    assert (by_ref["ClT.1176"].stanza, by_ref["ClT.1176"].stanza_line) == (160, 7)
    assert (by_ref["ClEnv.1212"].stanza, by_ref["ClEnv.1212"].stanza_line) == (6, 6)
    assert by_ref["ClP.56"].form == "heroic_couplet"


def test_new_groups_keep_skeats_text_and_drop_his_apparatus():
    def text(stem: str, ref: str) -> str:
        lines = corpus.parse_corpus(_path(stem, ".txt").read_bytes(), stem)
        return next(ln.text for ln in lines if ln.ref == ref)

    # the margin gloss _Auctor_ is not part of E.995
    assert text("chaucer_cl_skeat", "ClT.995") == "'O stormy peple! unsad and ever untrewe!"
    # the rejected stanza of the Host's words, quoted in the apparatus, is not in the text
    assert "This worthy Clerk, whan ended was his tale," not in _path(
        "chaucer_cl_skeat", ".txt"
    ).read_text("utf-8")
    # the Squire's Tale stops where the manuscripts fail; the row of points is not a line
    assert text("chaucer_sq_skeat", "SqT.672") == "Til that the god Mercurius hous the slye--"
    # the Franklin's words to the Squire open the Franklin's text
    assert text("chaucer_fkl_skeat", "FranW.673") == "'In feith, Squier, thou hast thee wel y-quit,"
    # Skeat's bracketed editorial insertions are kept
    assert text("chaucer_fr_skeat", "FrT.1647") == "After the text of Crist [and] Poul and Iohn"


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
    assert {s.first for s in script.SECTIONS.values()} == {
        1,
        287,
        554,
        673,
        859,
        1191,
        1213,
        1265,
        1625,
        1665,
        1881,
        2109,
        3079,
        3109,
        3855,
        3957,
        4325,
    }
    assert script.form_rows("mk") == ["# form: monk_stanza MkT"]
    assert script.form_rows("th") == ["# form: rhyme_royal ThP", "# form: tail_rhyme Thop"]
    assert script.form_rows("pars") == ["# form: prose ParsT Ret"]
    assert script.form_rows("mel") == ["# form: prose Mel"]
    assert script.form_rows("ml") == ["# form: rhyme_royal MLP MLT"]
    assert script.form_rows("cl") == ["# form: rhyme_royal ClT", "# form: sixain ClEnv"]
    cl = _path("chaucer_cl_skeat", ".txt").read_text("utf-8").splitlines()
    assert "# form: rhyme_royal ClT" in cl and "# form: sixain ClEnv" in cl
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


# Group E and F layout: a margin gloss at the head of a line, a row of points where a tale breaks
# off, and a section that opens at an indented rubric rather than a flush heading.
GLOSS_SAMPLE = """\
THE SQUIERES TALE.

  Appollo whirleth up his char so hye,                   [T. _om._
  Til that the god Mercurius hous the slye--             [T. _om._
      .    .    .    .    .                                      .

  HERE FOLWEN THE WORDES OF THE FRANKELIN TO THE SQUIER,
  AND THE WORDES OF THE HOST TO THE FRANKELIN.

  _Auctor_. 'In feith, Squier, thou hast thee wel y-quit,
  And gentilly I preise wel thy wit,'
  Quod the Frankeleyn, 'considering thy youthe,                675

GROUP G.
"""


def test_extraction_drops_lead_glosses_and_rows_of_points_and_opens_at_a_rubric():
    script = _script()
    script.SECTIONS["sq_sample"] = script.Section(
        "THE SQUIERES TALE.",
        "HERE FOLWEN THE WORDES OF THE FRANKELIN TO THE SQUIER,",
        671,
        "SqT",
    )
    script.SECTIONS["fkl_sample"] = script.Section(
        "HERE FOLWEN THE WORDES OF THE FRANKELIN TO THE SQUIER,", "GROUP G.", 673, "FranW"
    )
    try:
        sq = script.extract(GLOSS_SAMPLE, "sq_sample")
        fkl = script.extract(GLOSS_SAMPLE, "fkl_sample")
    finally:
        del script.SECTIONS["sq_sample"], script.SECTIONS["fkl_sample"]
    assert [r for r, _ in sq] == ["SqT.671", "SqT.672"]
    assert fkl == [
        ("FranW.673", "'In feith, Squier, thou hast thee wel y-quit,"),
        ("FranW.674", "And gentilly I preise wel thy wit,'"),
        ("FranW.675", "Quod the Frankeleyn, 'considering thy youthe,"),
    ]


def _lines(stem: str) -> list[corpus.CorpusLine]:
    return corpus.parse_corpus(_path(stem, ".txt").read_bytes(), stem)


def test_monks_tale_is_read_in_eight_line_stanzas():
    """The Monk's stanza rhymes ababbcbc: lines 1 and 3, and 6 and 8, end alike in nearly every
    stanza and lines 1 and 2 almost never, which a slipped count would not keep up for 97
    stanzas (the four b-lines share their last two letters in 72, spelling aside)."""
    ends = _stanza_ends("chaucer_mk_skeat", "monk_stanza")
    assert len(ends) == 97
    a_rhyme = sum(e[1] == e[3] for e in ends.values())
    b_rhyme = sum(e[2] == e[4] == e[5] == e[7] for e in ends.values())
    c_rhyme = sum(e[6] == e[8] for e in ends.values())
    cross = sum(e[1] == e[2] for e in ends.values()) + sum(e[3] == e[4] for e in ends.values())
    assert (a_rhyme, b_rhyme, c_rhyme, cross) == (90, 72, 94, 4)
    lines = _lines("chaucer_mk_skeat")
    by_ref = {ln.ref: ln for ln in lines}
    assert by_ref["MkP.3180"].form == "heroic_couplet"
    assert (by_ref["MkT.3181"].stanza, by_ref["MkT.3181"].stanza_line) == (1, 1)
    assert (by_ref["MkT.3956"].stanza, by_ref["MkT.3956"].stanza_line) == (97, 8)
    pairs = [(a.ref, b.ref) for a, b in corpus.rhyme_pairs(lines) if a.ref.startswith("MkT.")]
    assert pairs[:5] == [
        ("MkT.3181", "MkT.3183"),
        ("MkT.3182", "MkT.3184"),
        ("MkT.3184", "MkT.3185"),
        ("MkT.3185", "MkT.3187"),
        ("MkT.3186", "MkT.3188"),
    ]
    assert len(pairs) == 5 * 97


def test_sir_thopas_is_tail_rhyme_scanned_by_its_own_metre():
    lines = _lines("chaucer_th_skeat")
    by_ref = {ln.ref: ln for ln in lines}
    thop = [ln for ln in lines if ln.ref.startswith("Thop.")]
    assert len(thop) == 207 and {ln.form for ln in thop} == {"tail_rhyme"}
    assert max(ln.stanza for ln in thop) == 32
    # the opening stanza: tetrameter couplets capped by trimeter tails, aabaab
    first = [by_ref[f"Thop.{n}"] for n in range(1902, 1908)]
    assert [ln.feet for ln in first] == [4, 4, 3, 4, 4, 3]
    assert {ln.scheme for ln in first} == {"aabaab"}
    # B.1980-1986: a bob ("In toune;", one foot) rhymes with the last tail ("doune")
    assert by_ref["Thop.1983"].text == "In toune;" and by_ref["Thop.1983"].feet == 1
    pairs = {(a.ref, b.ref) for a, b in corpus.rhyme_pairs(lines)}
    assert ("Thop.1983", "Thop.1986") in pairs and ("Thop.1982", "Thop.1984") in pairs
    # the Host stops the tale at "Til on a day----": a broken stanza, its last line unrhymed
    last = by_ref["Thop.2108"]
    assert last.text == "Til on a day----" and (last.stanza, last.stanza_line) == (32, 4)
    assert not any("Thop.2108" in p for p in pairs)
    # each line is tested against its own metre, not pentameter
    report = json.loads(_path("chaucer_th_skeat", ".report.json").read_text("utf-8"))
    rows = {r["ref"]: r for r in report["lines"]}
    assert rows["Thop.1902"]["feet"] == 4 and rows["Thop.1902"]["ok"]
    assert rows["Thop.1902"]["syllables"] == 8
    assert rows["Thop.1983"]["feet"] == 1 and rows["Thop.1983"]["syllables"] in (2, 3)
    assert rows["Thop.2108"]["reasons"] == ["4 syllables; tetrameter needs 8 or feminine 9"]
    assert "feet" not in rows["ThP.1881"]
    page = _path("chaucer_th_skeat", ".report.html").read_text("utf-8")
    assert "· tetrameter</span>" in page and "masculine (10, 8, 6, 2)" in page


def test_prose_is_kept_with_skeats_numbers_and_not_scanned():
    data = _path("chaucer_pars_skeat", ".txt").read_bytes()
    prose = corpus.parse_prose(data, "chaucer_pars_skeat")
    assert len(prose) == 1018 and {ln.form for ln in prose} == {"prose"}
    by_ref = {ln.ref: ln.text for ln in prose}
    assert by_ref["ParsT.75"].startswith("Our swete lord god of hevene, that no man wole perisse")
    # Skeat's page numbers set inside the text are gone; his editorial brackets stay
    assert not any(re.search(r"\[\d+\]", t) or "/" in t or "§" in t for t in by_ref.values())
    # the three restored line-ends: each line ends where the printed numbers require
    assert by_ref["ParsT.339"].endswith("and moeved in his flesh to sinne.")
    assert by_ref["ParsT.951"].endswith("the beste remedie is to withdrawe the fyr.")
    assert by_ref["ParsT.1066"].endswith("him semeth thanne tymely y-nough to come to shrifte.")
    assert by_ref["Ret.1092"].endswith("_Qui cum patre, &c._")
    verse = corpus.parse_corpus(data, "chaucer_pars_skeat")
    assert [ln.ref for ln in verse] == [f"ParsP.{n}" for n in range(1, 75)]
    report = json.loads(_path("chaucer_pars_skeat", ".report.json").read_text("utf-8"))
    assert report["summary"]["total"] == 74
    assert not any(r["ref"].startswith(("ParsT.", "Ret.")) for r in report["lines"])
    assert [(p["part"], p["lines"]) for p in report["prose"]] == [("ParsT", 1006), ("Ret", 12)]
    assert all(p["reason"] == corpus.PROSE_REASON for p in report["prose"])
    assert "excluded from verse scansion" in corpus.PROSE_REASON
    mel = json.loads(_path("chaucer_mel_skeat", ".report.json").read_text("utf-8"))
    assert mel["prose"][0]["first"] == "Mel.2157" and mel["prose"][0]["words"] > 16000
    page = _path("chaucer_mel_skeat", ".report.html").read_text("utf-8")
    assert "Prose, not scanned" in page and "excluded from verse scansion" in page
    # prose has no rhymes and no reader lines: only the verse Prologue is read
    reader_page = (ROOT / "corpus" / "reader" / "mel.html").read_text("utf-8")
    assert "MelP.2109" in reader_page and "Mel.2157" not in reader_page


def test_fragments_vi_to_x_keep_skeats_text_and_drop_his_apparatus():
    def text(stem: str, ref: str) -> str:
        return next(ln.text for ln in _lines(stem) if ln.ref == ref)

    whole = {stem: _path(stem, ".txt").read_text("utf-8") for _, stem, *_ in TEXTS}
    # the spurious Doctor's Prologue that Skeat's note quotes after the NPT Epilogue
    assert "'Ye, let that passen,' quod our Hoste" not in whole["chaucer_npt_skeat"]
    assert text("chaucer_npt_skeat", "NPE.4652") == "Seide to another, as ye shullen here."
    # Skeat's notes on numbering and on Tyrwhitt's order are not lines
    assert "Numbered in continuation" not in whole["chaucer_pard_skeat"]
    assert "NERO _follows in_" not in whole["chaucer_mk_skeat"]
    # C.365 is printed "565" and is numbered by its place
    assert text("chaucer_pard_skeat", "PardP.365") == "His bestes and his stoor shal multiplye."
    # the Prioress's Latin rubric is not a line; her Prologue opens the rhyme royal
    assert text("chaucer_pri_skeat", "PrP.1643") == "O Lord our lord, thy name how merveillous"
    # a heading "HEADING:" with a colon (the Manciple's) is apparatus like "HEADING."
    assert text("chaucer_mcp_skeat", "McP.20") == "This cook, that was ful pale and no-thing reed,"


PROSE_SAMPLE = """\
PROLOGUE TO MELIBEUS.

  'No more of this, for goddes dignitee,'
  Quod oure hoste, 'for thou makest me                        2

HERE BIGINNETH CHAUCERS TALE OF MELIBEE.

§ 1. A yong man called Melibeus. / Upon a day [200] bifel. /

    2. Cp. Ln. Foure.

[221] § 2. Thre of his olde foos han it espyed. / And betten his wyf
Prudence and his doghter. /6 And wenten awey. Whan Melibeus came /8

THE MONK'S PROLOGUE.
"""


def _prose_section(script, **kw):
    return script.Section(
        "PROLOGUE TO MELIBEUS.",
        "THE MONK'S PROLOGUE.",
        1,
        "MelP",
        {"HERE BIGINNETH CHAUCERS TALE OF MELIBEE.": "Mel"},
        prose=frozenset({"Mel"}),
        **kw,
    )


def test_extraction_reads_prose_lines_and_restores_a_recorded_lost_line_end():
    script = _script()
    script.SECTIONS["sample"] = _prose_section(
        script, slashes=frozenset({"And wenten awey.|Whan Melibeus came"})
    )
    try:
        rows = script.extract(PROSE_SAMPLE, "sample")
    finally:
        del script.SECTIONS["sample"]
    assert rows == [
        ("MelP.1", "'No more of this, for goddes dignitee,'"),
        ("MelP.2", "Quod oure hoste, 'for thou makest me"),
        ("Mel.3", "A yong man called Melibeus."),
        ("Mel.4", "Upon a day bifel."),
        ("Mel.5", "Thre of his olde foos han it espyed."),
        ("Mel.6", "And betten his wyf Prudence and his doghter."),
        ("Mel.7", "And wenten awey."),
        ("Mel.8", "Whan Melibeus came"),
    ]


def test_extraction_aborts_on_a_prose_count_that_misses_a_printed_number():
    script = _script()
    lost = "And wenten awey.|Whan Melibeus came"
    try:
        # without the recorded lost line-end the printed /8 closes only the seventh line
        script.SECTIONS["sample"] = _prose_section(script)
        with pytest.raises(SystemExit, match="prose line count 7 != printed number 8"):
            script.extract(PROSE_SAMPLE, "sample")
        # a recorded lost line-end that the text does not contain aborts too
        script.SECTIONS["sample"] = _prose_section(
            script, slashes=frozenset({lost, "no such|words"})
        )
        with pytest.raises(SystemExit, match="lost line-ends not found"):
            script.extract(PROSE_SAMPLE, "sample")
    finally:
        del script.SECTIONS["sample"]


TAIL_SAMPLE = """\
SIR THOPAS.

  Listeth, lordes, in good entent,
  And I wol telle verrayment
    Of mirthe and of solas;
  Al of a knyght was fair and gent
  In bataille and in tourneyment,
    His name was sir Thopas.

  An elf-queen wol I love, y-wis,
  For in this world no womman is
    Worthy to be my make                                 [T. 13722
                  In toune;                              [T. 13722
  Alle othere wommen I forsake,                          [T. 13723
  And to an elf-queen I me take
    By dale and eek by doune!'

PROLOGUE TO MELIBEUS.
"""


def test_extraction_reads_tail_rhyme_feet_from_the_indent():
    script = _script()
    section = script.Section(
        "SIR THOPAS.",
        "PROLOGUE TO MELIBEUS.",
        1,
        "Thop",
        tail_rhyme={"Thop": ("aabaab", "aabcbbc")},
    )
    script.SECTIONS["sample"] = section
    try:
        rows = script.extract(TAIL_SAMPLE, "sample")
        stanzas = script.stanza_rows(TAIL_SAMPLE, "sample")
        assert script.form_rows("sample") == ["# form: tail_rhyme Thop"]
        script.SECTIONS["sample"] = script.Section(
            "SIR THOPAS.", "PROLOGUE TO MELIBEUS.", 1, "Thop", tail_rhyme={"Thop": ("aabaab",)}
        )
        with pytest.raises(SystemExit, match="more stanzas than"):
            script.extract(TAIL_SAMPLE, "sample")
    finally:
        del script.SECTIONS["sample"]
    assert rows[9] == ("Thop.10", "In toune;")
    assert stanzas == ["# stanza: Thop.1 aabaab 443443", "# stanza: Thop.7 aabcbbc 4431443"]
