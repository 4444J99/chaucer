"""Failure causes: every failing corpus line classified from the evidence in the line.

Each category is pinned with lines cited from the committed Skeat corpora (ref and text exactly
as in ``corpus/``), so a change to the classifier that moves one of them is visible here.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from chaucer import failures
from chaucer.cli import main
from chaucer.corpus import parse_corpus
from chaucer.middle_english import scan_line, validate_line
from chaucer.middle_english.lexicon import DEFAULT_LEXICON
from chaucer.variants import load_variants

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "corpus"


def test_initial_i_glide_accounts_for_restored_neighboring_final_e():
    scan = failures.scan_line("alle Ilye")
    repairs = failures.candidate_repairs(scan)
    assert any(r.kind == failures.GLIDE and r.word == "Ilye" and r.delta == 0 for r in repairs)


@pytest.mark.parametrize("text, word", [("hadde envye", "envye"), ("double allye", "allye")])
def test_internal_glide_does_not_restore_neighboring_final_e(text, word):
    repairs = failures.candidate_repairs(failures.scan_line(text))
    assert any(r.kind == failures.GLIDE and r.word == word and r.delta == -1 for r in repairs)


def test_zero_syllable_token_does_not_crash_hiatus_diagnosis():
    diagnosis = failures.diagnose("St. Anne")
    assert diagnosis is not None


def test_initial_i_as_j_accounts_for_restored_neighboring_final_e():
    # MLT.409: reading Ioye as Joye saves a syllable but stops alle's -e from eliding.
    scan = scan_line("And welcometh hir with alle Ioye and blis.")
    repairs = failures.candidate_repairs(scan)
    assert scan.syllables == 11
    assert [(repair.kind, repair.delta) for repair in repairs if repair.word == "Ioye"] == [
        (failures.SPLIT, 0)
    ]
    # KnT.1060: the same with evene Ioynant.
    scan = scan_line("And evene Ioynant to the gardin-wal")
    repairs = failures.candidate_repairs(scan)
    assert scan.syllables == 11
    assert [(repair.kind, repair.delta) for repair in repairs if repair.word == "Ioynant"] == [
        (failures.SPLIT, 0)
    ]


@pytest.mark.parametrize(
    ("text", "word"),
    [
        ("I trowe ye studie aboute som sophyme,", "studie"),  # ClP.5
        ("Thy brother sone, that was thy double allye,", "allye"),  # MkT.3593
    ],
)
def test_internal_glide_after_an_elided_final_e_still_saves_a_syllable(text, word):
    repairs = failures.candidate_repairs(scan_line(text))
    assert [(repair.kind, repair.delta) for repair in repairs if repair.word == word] == [
        (failures.GLIDE, -1)
    ]


STEMS = (
    "gp",
    "knt",
    "mil",
    "rv",
    "ck",
    "ml",
    "wb",
    "fr",
    "sum",
    "cl",
    "mer",
    "sq",
    "fkl",
    "phy",
    "pard",
    "shp",
    "pri",
    "th",
    "mel",
    "mk",
    "npt",
    "sn",
    "cy",
    "mcp",
    "pars",
)
VARIANTS = load_variants()


def _corpus_line(ref: str) -> str:
    for stem in STEMS:
        path = CORPUS / f"chaucer_{stem}_skeat.txt"
        for line in parse_corpus(path.read_bytes(), path.stem):
            if line.ref == ref:
                return line.text
    raise AssertionError(f"{ref} not in the corpus")


def _diagnose(ref: str) -> failures.Diagnosis:
    text = _corpus_line(ref)
    d = failures.diagnose(text, ref, variants=VARIANTS)
    assert d is not None, f"{ref} passes the validator"
    return d


# (ref, text as committed, cause, repair kinds of the chosen repair set)
CITED = [
    # final -e decisions: a counted medial -e unsounded ...
    ("GP.35", "But natheles, whyl I have tyme and space,", "final_e", ["unsound_final_e"]),
    ("CkP.4350", "For of thy persly yet they fare the wors,", "final_e", ["unsound_final_e"]),
    # ... or, in a short line, an -e the rules elide before h sounded
    ("GP.386", "That on his shine a mormal hadde he;", "final_e", ["sound_final_e"]),
    ("KnT.1607", "And I wol love hir, maugre al thy might!", "final_e", ["sound_final_e"]),
    # elision of a vowel-final word before a vowel (th'usage, many a)
    ("GP.168", "Ful many a deyntee hors hadde he in stable:", "elision", ["hiatus"]),
    ("CkP.4346", "For many a pastee hastow laten blood,", "elision", ["hiatus"]),
    # an i/y gliding into an unsounded final -e (be-rye)
    ("CkT.4368", "Broun as a berie, a propre short felawe,", "elision", ["glide"]),
    # syncope of an inflectional syllable
    ("CkT.4365", "A prentis whylom dwelled in our citee,", "elision", ["syncope"]),
    ("GP.61", "At mortal batailles hadde he been fiftene,", "elision", ["syncope"]),
    # a word missing from the lexicon: a rule-split vowel sequence ...
    ("GP.77", "For he was late y-come from his viage,", "lexicon", ["split_vowels"]),
    ("CkT.4408", "So fareth it by a riotous servaunt;", "lexicon", ["split_vowels"]),
    # ... a diaeresis the rules fold away (seint as two syllables) ...
    ("GP.120", "Hir gretteste ooth was but by sëynt Loy;", "lexicon", ["diaeresis"]),
    ("MilT.3582", "Of al the world, as Noë and his wyf.", "lexicon", ["diaeresis"]),
    # ... a Greek name's vowel pair read as one syllable (The-se-us) ...
    ("KnT.860", "Ther was a duk that highte Theseus;", "lexicon", ["merged_vowels"]),
    # ... or a long proper name whose count varies
    ("GP.801", "Whan that we come agayn fro Caunterbury.", "lexicon", ["proper_name"]),
]


@pytest.mark.parametrize(("ref", "text", "cause", "kinds"), CITED)
def test_cited_lines_get_their_cause(ref, text, cause, kinds):
    assert _corpus_line(ref) == text
    d = _diagnose(ref)
    assert d.cause == cause
    assert [r.kind for r in d.repairs] == kinds
    assert not d.recognised
    assert d.evidence == tuple(r.describe() for r in d.repairs)


@pytest.mark.parametrize(
    ("ref", "text"),
    [
        # Twenty bokes: the textbook headless line, opening on a stressed syllable
        ("GP.294", "Twenty bokes, clad in blak or reed,"),
        # In a gowne: nine syllables whose stresses fit /x/x/x/x/
        ("GP.391", "In a gowne of falding to the knee."),
        ("KnT.1930", "And a cokkow sitting on hir hand;"),
    ],
)
def test_headless_lines_are_recognised_as_valid(ref, text):
    assert _corpus_line(ref) == text
    assert not validate_line(text).ok  # the strict validator still counts nine
    d = _diagnose(ref)
    assert d.cause == "headless"
    assert d.recognised
    assert d.to_dict()["note"].startswith("Valid: a headless line")


@pytest.mark.parametrize(
    ("ref", "text", "after"),
    [
        ("KnT.1322", "With-outen doute it may stonden so.", 6),
        ("KnT.2091", "The temples and the theatre every del,", 6),
    ],
)
def test_broken_backed_lines_are_recognised_as_valid(ref, text, after):
    assert _corpus_line(ref) == text
    d = _diagnose(ref)
    assert d.cause == "broken_backed"
    assert d.recognised
    assert f"after syllable {after}" in d.evidence[0]
    assert d.to_dict()["note"].startswith("Valid: a broken-backed line")


def test_variant_from_a_manuscript_reading(monkeypatch):
    # GP.84 scans since the fifth General Prologue pass entered "deliver"; test the
    # manuscript-variant classification with that entry removed, as it stood when failing
    monkeypatch.delitem(DEFAULT_LEXICON, "deliver")
    # Skeat reports E. Hn. "of greet" for "greet of"; that reading scans
    d = _diagnose("GP.84")
    assert _corpus_line("GP.84") == "And wonderly deliver, and greet of strengthe."
    assert d.cause == "variant"
    assert any("E, Hn read 'of greet'" in e and "which scans" in e for e in d.evidence)


def test_variant_from_another_edition(monkeypatch):
    # GP.340 scans since the fifth General Prologue pass entered "iulian"; test the
    # edition-variant classification with that entry removed, as it stood when failing
    monkeypatch.delitem(DEFAULT_LEXICON, "iulian")
    # Riverside prints "Julian" where Skeat prints "Iulian"
    d = _diagnose("GP.340")
    assert d.cause == "variant"
    assert any("Riverside prints 'Seint Julian he was in his contree.'" in e for e in d.evidence)


def test_variant_from_editorial_brackets():
    text = "And sheweth the king his seel and [eek] his lettre,"
    assert _corpus_line("MLT.882") == text
    d = _diagnose("MLT.882")
    assert d.cause == "variant"
    assert d.evidence == (
        "Skeat prints part of the line in square brackets (editorial)",
        "without the bracketed words it scans: 'And sheweth the king his seel and his lettre,'",
    )


def test_spurious_bracketed_line_is_a_variant(monkeypatch):
    # GP.252c scans since the third General Prologue pass entered "bretheren" (#253); the
    # classification is tested with that entry removed, as the line stood when it failed
    monkeypatch.delitem(DEFAULT_LEXICON, "bretheren")
    assert _diagnose("GP.252c").cause == "variant"


@pytest.mark.parametrize(
    ("ref", "text"),
    [
        ("GP.430", "And Deiscorides, and eek Rufus,"),
        ("KnT.1014", "And that other knight hight Palamon."),
    ],
)
def test_irregular_lines(ref, text):
    assert _corpus_line(ref) == text
    d = _diagnose(ref)
    assert d.cause == "irregular"
    assert d.repairs == ()
    assert "no set of up to 3" in d.evidence[0]


def test_passing_line_has_no_diagnosis():
    assert failures.diagnose("Whan that Aprille with his shoures soote") is None


def test_alternatives_show_the_tie_break():
    # twelve syllables need two repairs: the elision of 'many a' and the lexicon gap of 'Iakke'
    # (Skeat's I for J); elision ranks first, and lexicon, the other cause, is listed
    assert _corpus_line("CkP.4347") == "And many a Iakke of Dover hastow sold"
    d = _diagnose("CkP.4347")
    assert d.cause == "elision"
    assert [(r.kind, r.word) for r in d.repairs] == [("hiatus", "many"), ("split_vowels", "Iakke")]
    assert d.alternatives == ("lexicon",)


def test_without_variants_the_line_falls_back_to_its_own_evidence(monkeypatch):
    monkeypatch.delitem(DEFAULT_LEXICON, "iulian")
    text = _corpus_line("GP.340")
    assert failures.diagnose(text, "GP.340", variants=None).cause != "variant"


def _report(stem: str) -> dict:
    return json.loads((CORPUS / f"chaucer_{stem}_skeat.report.json").read_text("utf-8"))


@pytest.mark.parametrize("stem", STEMS)
def test_committed_reports_classify_every_failing_line(stem):
    report = _report(stem)
    summary, causes = report["summary"], report["causes"]
    assert set(causes) == set(failures.CAUSES)
    failing = [r for r in report["lines"] if not r["ok"]]
    assert all("cause" in r for r in failing)
    assert not any("cause" in r for r in report["lines"] if r["ok"])
    assert sum(entry["count"] for entry in causes.values()) == summary["failed"]
    for name, entry in causes.items():
        assert entry["count"] == len(entry["refs"])
        assert entry["refs"] == [r["ref"] for r in failing if r["cause"]["cause"] == name]
        assert entry["recognised"] == (name in failures.RECOGNISED)
    recognised = causes["headless"]["count"] + causes["broken_backed"]["count"]
    assert summary["recognised"] == recognised
    assert summary["valid"] == summary["passed"] + recognised
    assert summary["failed_excluding_recognised"] == summary["failed"] - recognised
    assert summary["valid_rate"] == round(summary["valid"] / summary["total"], 4)


# Counts per cause per text, as committed (the README table quotes them).
EXPECTED_COUNTS = {
    "gp": {
        "broken_backed": 0,
        "elision": 56,
        "final_e": 67,
        "headless": 2,
        "irregular": 3,
        "lexicon": 24,
        "variant": 0,
    },
    "knt": {
        "broken_backed": 2,
        "elision": 169,
        "final_e": 206,
        "headless": 3,
        "irregular": 26,
        "lexicon": 84,
        "variant": 0,
    },
    "mil": {
        "broken_backed": 0,
        "elision": 32,
        "final_e": 83,
        "headless": 0,
        "irregular": 4,
        "lexicon": 28,
        "variant": 0,
    },
    "rv": {
        "broken_backed": 0,
        "elision": 29,
        "final_e": 44,
        "headless": 0,
        "irregular": 5,
        "lexicon": 33,
        "variant": 0,
    },
    "ck": {
        "broken_backed": 0,
        "elision": 7,
        "final_e": 11,
        "headless": 0,
        "irregular": 1,
        "lexicon": 4,
        "variant": 0,
    },
    "ml": {
        "broken_backed": 0,
        "elision": 86,
        "final_e": 136,
        "headless": 0,
        "irregular": 5,
        "lexicon": 85,
        "variant": 1,
    },
    "wb": {
        "broken_backed": 1,
        "elision": 91,
        "final_e": 206,
        "headless": 1,
        "irregular": 17,
        "lexicon": 59,
        "variant": 0,
    },
    "fr": {
        "broken_backed": 0,
        "elision": 26,
        "final_e": 58,
        "headless": 0,
        "irregular": 6,
        "lexicon": 17,
        "variant": 1,
    },
    "sum": {
        "broken_backed": 0,
        "elision": 46,
        "final_e": 87,
        "headless": 1,
        "irregular": 6,
        "lexicon": 20,
        "variant": 0,
    },
    "cl": {
        "broken_backed": 1,
        "elision": 54,
        "final_e": 109,
        "headless": 0,
        "irregular": 3,
        "lexicon": 32,
        "variant": 0,
    },
    "mer": {
        "broken_backed": 1,
        "elision": 96,
        "final_e": 155,
        "headless": 2,
        "irregular": 9,
        "lexicon": 55,
        "variant": 0,
    },
    "sq": {
        "broken_backed": 0,
        "elision": 55,
        "final_e": 74,
        "headless": 0,
        "irregular": 7,
        "lexicon": 24,
        "variant": 0,
    },
    "fkl": {
        "broken_backed": 0,
        "elision": 80,
        "final_e": 144,
        "headless": 0,
        "irregular": 9,
        "lexicon": 59,
        "variant": 0,
    },
    "phy": {
        "broken_backed": 0,
        "elision": 18,
        "final_e": 19,
        "headless": 0,
        "irregular": 2,
        "lexicon": 12,
        "variant": 0,
    },
    "pard": {
        "broken_backed": 0,
        "elision": 65,
        "final_e": 67,
        "headless": 1,
        "irregular": 12,
        "lexicon": 31,
        "variant": 0,
    },
    "shp": {
        "broken_backed": 0,
        "elision": 23,
        "final_e": 39,
        "headless": 0,
        "irregular": 3,
        "lexicon": 27,
        "variant": 0,
    },
    "pri": {
        "broken_backed": 0,
        "elision": 14,
        "final_e": 14,
        "headless": 0,
        "irregular": 3,
        "lexicon": 10,
        "variant": 0,
    },
    "th": {
        "broken_backed": 0,
        "elision": 10,
        "final_e": 12,
        "headless": 0,
        "irregular": 6,
        "lexicon": 9,
        "variant": 0,
    },
    "mel": {
        "broken_backed": 0,
        "elision": 5,
        "final_e": 0,
        "headless": 0,
        "irregular": 0,
        "lexicon": 1,
        "variant": 0,
    },
    "mk": {
        "broken_backed": 0,
        "elision": 64,
        "final_e": 65,
        "headless": 0,
        "irregular": 8,
        "lexicon": 31,
        "variant": 0,
    },
    "npt": {
        "broken_backed": 0,
        "elision": 60,
        "final_e": 76,
        "headless": 0,
        "irregular": 12,
        "lexicon": 36,
        "variant": 0,
    },
    "sn": {
        "broken_backed": 0,
        "elision": 50,
        "final_e": 49,
        "headless": 0,
        "irregular": 5,
        "lexicon": 32,
        "variant": 0,
    },
    "cy": {
        "broken_backed": 0,
        "elision": 72,
        "final_e": 101,
        "headless": 0,
        "irregular": 14,
        "lexicon": 31,
        "variant": 0,
    },
    "mcp": {
        "broken_backed": 0,
        "elision": 27,
        "final_e": 50,
        "headless": 0,
        "irregular": 9,
        "lexicon": 5,
        "variant": 0,
    },
    "pars": {
        "broken_backed": 0,
        "elision": 3,
        "final_e": 6,
        "headless": 0,
        "irregular": 0,
        "lexicon": 3,
        "variant": 0,
    },
}


@pytest.mark.parametrize("stem", STEMS)
def test_counts_per_cause_per_text(stem):
    causes = _report(stem)["causes"]
    assert {name: entry["count"] for name, entry in causes.items()} == EXPECTED_COUNTS[stem]


def test_report_page_shows_causes_and_valid_badges():
    page = (CORPUS / "chaucer_gp_skeat.report.html").read_text("utf-8")
    assert "Why the 152 failing lines fail" in page
    assert "valid headless" in page
    assert "Valid: a headless line" in page
    assert "cause: <b>final e</b>" in page


def test_cli_failure_causes_lists_lines(capsys):
    path = CORPUS / "chaucer_gp_skeat.txt"
    assert main(["failure-causes", str(path), "--cause", "headless", "--list"]) == 0
    out = capsys.readouterr().out
    assert "chaucer_gp_skeat.txt: 708/860 pass; 152 fail, of which 2 headless" in out
    assert "GP.294" in out and "Twenty bokes, clad in blak or reed," in out
    assert "final_e" not in out


def test_cli_failure_causes_json(capsys):
    path = CORPUS / "chaucer_ck_skeat.txt"
    assert main(["failure-causes", str(path), "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)["chaucer_ck_skeat.txt"]
    assert data["causes"]["irregular"]["lines"][0]["ref"] == "CkT.4379"
    assert data["summary"]["failed"] == 23


def test_cli_failure_causes_rejects_unknown_cause(capsys):
    path = CORPUS / "chaucer_ck_skeat.txt"
    assert main(["failure-causes", str(path), "--cause", "bogus"]) == 2
    assert "unknown cause 'bogus'" in capsys.readouterr().err


def test_cli_scan_prints_cause_and_note(capsys):
    assert main(["scan", "Twenty bokes, clad in blak or reed,"]) == 1
    out = capsys.readouterr().out
    assert "cause  headless" in out
    assert "note   Valid: a headless line" in out
