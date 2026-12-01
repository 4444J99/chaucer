"""Rhyme index: endings, pair classes, final -e evidence, lexicon check, pages and CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from chaucer import reader, rhyme
from chaucer.cli import main
from chaucer.corpus import CorpusLine, parse_corpus, rhyme_pairs
from chaucer.middle_english.lexicon import DEFAULT_LEXICON, LexEntry

ROOT = Path(__file__).parent.parent
TEXTS = {short: ROOT / "corpus" / f"{stem}.txt" for stem, short in reader.STEMS.items()}
OUT = ROOT / "corpus" / "rhyme"


def _texts():
    return [(k, parse_corpus(p.read_bytes(), p.stem)) for k, p in TEXTS.items()]


@pytest.fixture(scope="module")
def built():
    return rhyme.build(_texts())


def test_endings_carry_both_readings_of_a_final_e():
    sote = rhyme.ending("sote")
    assert (sote.transcribed, sote.final_e) == ("ɔtə", rhyme.SOUNDED)
    assert (sote.sounded, sote.silent) == ("ɔtə", "ɔt")
    were = rhyme.ending("were")  # lexicon: one syllable, -e silent
    assert (were.transcribed, were.final_e, were.sounded) == ("ɛr", rhyme.SILENT, "ɛrə")
    licour = rhyme.ending("licour")
    assert (licour.final_e, licour.sounded, licour.silent) == (rhyme.NONE, None, None)
    assert licour.options() == {rhyme.NONE: "ur"}


def test_pair_classes():
    e = rhyme.ending
    assert rhyme.classify(e("sote"), e("rote"))["kind"] == rhyme.FEMININE
    assert rhyme.classify(e("licour"), e("flour"))["kind"] == rhyme.MASCULINE
    were = rhyme.classify(e("were"), e("gere"))
    assert were["kind"] == rhyme.E_DEPENDENT and were["sound"] == "ɛrə"
    assert were["flags"] == [rhyme.E_SILENT, rhyme.E_SOUNDED]
    assert were["repairs"] == ["were with its -e sounded", "gere with its -e silent"]
    # an -e word against a word with none rhymes only if the -e is silent
    name = rhyme.classify(e("name"), e("nam"))
    assert name["kind"] == rhyme.E_DEPENDENT and name["flags"] == [rhyme.E_SILENT]
    assert name["repairs"] == ["name with its -e silent"]
    assert rhyme.classify(e("rome"), e("me"))["kind"] == rhyme.NO_IPA_RHYME


def test_every_rhyme_pair_of_every_text_is_indexed_with_its_lines(built):
    expected = []
    for text_id, lines in _texts():
        for a, b in rhyme_pairs(lines):
            expected.append((text_id, a.ref, a.text, b.ref, b.text))
    got = [
        (p["text"], p["a"]["ref"], p["a"]["line"], p["b"]["ref"], p["b"]["line"])
        for p in built["pairs"]
    ]
    assert got == expected
    # each grouped pair is in exactly one sound group; unmatched pairs are in none
    grouped = sum(g["pairs"] for g in built["sounds"])
    assert grouped == len(built["pairs"]) - built["summary"]["all"][rhyme.NO_IPA_RHYME]
    for p in built["pairs"]:
        if p["kind"] in (rhyme.FEMININE, rhyme.MASCULINE):
            assert p["endings"][0] == p["endings"][1] == p["sound"]


def test_summary_numbers(built):
    s = built["summary"]["all"]
    assert (s["pairs"], s["sounds"]) == (6142, 420)
    assert [s[k] for k in rhyme.KINDS] == [2880, 2748, 23, 491]
    assert s[rhyme.E_SOUNDED] == s[rhyme.E_SILENT] == 23
    # Chaucer's two classes do not meet in rhyme: no -e word rhymes with a word without one
    assert s["rhyming_pairs_by_final_e"] == {
        "e_with_e": 2903,
        "e_with_none": 0,
        "none_with_none": 2748,
    }
    assert sum(built["summary"][t]["pairs"] for t in built["texts"]) == s["pairs"]
    assert built["summary"]["ml"]["pairs"] == 49 + 4 * 152 + 14  # MLI, 152 stanzas, MLE
    # ClP, 160 rhyme-royal stanzas, and the Envoy's six sixains (ababcb: 1-3, 2-4, 4-6)
    assert built["summary"]["cl"]["pairs"] == 28 + 4 * 160 + 3 * 6


def test_flagged_pairs_are_were_and_nose(built):
    flagged = [
        (p["a"]["ref"], p["a"]["word"], p["b"]["word"])
        for p in built["pairs"]
        if p["kind"] == rhyme.E_DEPENDENT
    ]
    assert flagged == [
        ("GP.351", "were", "gere"),
        ("GP.407", "were", "finistere"),
        ("KnT.1015", "were", "gere"),
        ("KnT.2549", "spere", "were"),
        ("KnT.2899", "were", "bere"),
        ("KnT.2947", "spere", "were"),
        ("RvT.3933", "hose", "nose"),
        ("RvT.4151", "nose", "pose"),
        ("WBP.183", "there", "were"),
        ("WBP.785", "nose", "suppose"),
        ("FrT.1357", "were", "ere"),
        ("FrT.1549", "were", "ere"),
        ("SumP.1679", "were", "frere"),
        ("ClT.167", "everywhere", "were"),
        ("ClT.727", "ere", "were"),
        ("ClT.769", "enquere", "were"),
        ("ClT.881", "dere", "were"),
        ("ClT.884", "bere", "were"),
        ("ClT.886", "were", "here"),
        ("MerP.1219", "were", "swere"),
        ("SqT.147", "were", "bere"),
        ("SqT.195", "were", "ere"),
        ("FranT.1181", "were", "tere"),
    ]


def test_word_evidence(built):
    words = {w["word"]: w for w in built["words"]}
    assert all(w["verdict"] in (rhyme.WITH_E, rhyme.NO_EVIDENCE) for w in built["words"])
    melodye = words["melodye"]
    assert melodye["verdict"] == rhyme.WITH_E and melodye["partners"] == 7
    # GP.9-10 melodye / ye ("eye"): the spelling hides the -e of ye, so the pair is unusable
    assert {"ref": "GP.9", "partner": "ye", "partner_ref": "GP.10"} in melodye["unusable"]
    # a word rhyming with itself proves nothing (GP.17-18 seke / seke)
    seke = {"ref": "GP.17", "partner": "seke", "partner_ref": "GP.18"}
    assert seke in words["seke"]["unusable"] and seke not in words["seke"]["with_e"]


def test_lexicon_check_reports_agreements_and_conflicts(built):
    check = built["lexicon_check"]
    items = {i["word"]: i for i in check["checked"]}
    assert check["counts"] == {"agrees": 1, "conflicts": 2, "no rhyme evidence": 8}
    assert items["melodye"]["result"] == rhyme.AGREES
    were, nose = items["were"], items["nose"]
    assert were["result"] == nose["result"] == rhyme.CONFLICTS
    assert [o["ref"] for o in were["with_e"]] == [
        "GP.351",
        "GP.407",
        "KnT.1015",
        "KnT.2550",
        "KnT.2899",
        "KnT.2948",
        "WBP.184",
        "FrT.1357",
        "FrT.1549",
        "SumP.1679",
        "ClT.168",
        "ClT.728",
        "ClT.770",
        "ClT.882",
        "ClT.886",
        "ClT.886",
        "MerP.1219",
        "SqT.147",
        "SqT.195",
        "FranT.1181",
    ]
    assert [o["ref"] for o in nose["with_e"]] == ["RvT.3934", "RvT.4151", "WBP.785"]
    # The rhymes are not unambiguous for the lexicon: reversing either entry breaks lines Skeat
    # cites for the clipped -e (Notes, Introduction § 21: were 59, 68, 74, 81; nose 152).
    assert not were["unambiguous"] and not nose["unambiguous"]
    assert {"GP.59", "GP.68", "GP.74", "GP.81"} <= set(were["breaks"])
    assert len(were["breaks"]) == 108 and were["fixes"] == ["KnT.1703", "MLI.91", "MerT.2294"]
    assert nose["breaks"] == ["GP.123", "GP.152", "KnT.2167"] and nose["fixes"] == []
    assert "every" in check["not_applicable"] and "lordinges" in check["not_applicable"]
    decided = {w for w, e in DEFAULT_LEXICON.items() if e.final_e is not None}
    assert set(items) | set(check["not_applicable"]) == decided


def test_committed_lexicon_was_not_changed_by_the_rhyme_check():
    assert DEFAULT_LEXICON["were"].final_e is False
    assert DEFAULT_LEXICON["nose"].final_e is False


def _synthetic(lexicon_rote_silent: bool):
    lines = [
        CorpusLine("T.1", "x sote"),
        CorpusLine("T.2", "y rote"),
        CorpusLine("T.3", "z bote"),
        CorpusLine("T.4", "w rote"),
    ]
    lex = {"rote": LexEntry(final_e=False)} if lexicon_rote_silent else None
    return rhyme.build([("t", lines)], lex)


def test_unambiguous_conflict_is_called_for():
    item = next(i for i in _synthetic(True)["lexicon_check"]["checked"] if i["word"] == "rote")
    assert item["result"] == rhyme.CONFLICTS and item["verdict"] == rhyme.WITH_E
    assert item["unambiguous"] and item["breaks"] == []
    assert "rote" not in {i["word"] for i in _synthetic(False)["lexicon_check"]["checked"]}


def test_bad_input_is_refused():
    lines = [CorpusLine("T.1", "x sote"), CorpusLine("T.2", "y rote")]
    with pytest.raises(rhyme.RhymeError):
        rhyme.build([("t", lines), ("t", lines)])
    with pytest.raises(rhyme.RhymeError):
        rhyme.build([("all", lines)])
    with pytest.raises(rhyme.RhymeError):
        rhyme.build([("t", [CorpusLine("T.1", "x sote")])])


def test_lookup(built):
    found = rhyme.lookup(built, "Nose")
    assert found["word"] == "nose" and found["sounds"] == ["ɔzə"]
    assert [p["a"]["ref"] for p in found["pairs"]] == ["RvT.3933", "RvT.4151", "WBP.785"]
    assert rhyme.lookup(built, "zzz") is None
    assert "RvT.3933 hose / RvT.3934 nose" in rhyme.format_lookup(found)


def test_page_is_self_contained(built):
    page = rhyme.render_html(built)
    assert "<script" not in page and "http" not in page
    for heading in (
        "The lexicon's final -e decisions",
        "Pairs that rhyme only with a final -e read the other way",
        "Final -e words in rhyme",
        "Index by rhyme sound",
        "Pairs the transcription does not rhyme",
    ):
        assert heading in page
    assert page.count('<div class="pair">') == len(built["pairs"]) + 23  # flagged pairs twice


def test_committed_files_equal_a_fresh_build(built):
    assert (OUT / "rhyme_index.json").read_text("utf-8") == rhyme.dumps(built)
    titles = {short: reader.TITLES[stem] for stem, short in reader.STEMS.items()}
    assert (OUT / "index.html").read_text("utf-8") == rhyme.render_html(built, titles)
    assert json.loads(rhyme.dumps(built)) == json.loads(json.dumps(built, ensure_ascii=False))


def test_cli(tmp_path, capsys):
    paths = [str(p) for p in TEXTS.values()]
    assert main(["rhyme-index", *paths, "-o", str(tmp_path)]) == 0
    assert (tmp_path / "rhyme_index.json").read_text("utf-8") == (
        OUT / "rhyme_index.json"
    ).read_text("utf-8")
    assert (tmp_path / "index.html").read_text("utf-8") == (OUT / "index.html").read_text("utf-8")
    assert "6142 rhyme pairs" in capsys.readouterr().err

    assert main(["rhymes", "were", "nothere", "--corpus", *paths]) == 1
    captured = capsys.readouterr()
    assert "GP.351 were / GP.352 gere: e_dependent" in captured.out
    assert "nothere: not a rhyme word" in captured.err
    assert main(["rhymes", "sote", "--corpus", *paths, "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["pairs"][0]["kind"] == rhyme.FEMININE

    assert main(["rhyme-evidence", "--corpus", *paths]) == 0
    out = capsys.readouterr().out
    assert "were: lexicon -e silent; rhymes: rhymes with -e words -> conflicts" in out
    assert "entry kept" in out
    assert main(["rhyme-evidence", "--corpus", *paths, "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["counts"]["conflicts"] == 2
    assert main(["rhyme-index", str(tmp_path / "missing.txt"), "-o", str(tmp_path)]) == 2
