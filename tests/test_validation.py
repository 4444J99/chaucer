"""Passage validation: each criterion separately, the corpus baseline, and the CLI."""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path

import pytest

from chaucer import validation
from chaucer.cli import main
from chaucer.corpus import CorpusLine, parse_corpus

ROOT = Path(__file__).parent.parent
CORPUS = ROOT / "corpus" / "chaucer_gp_skeat.txt"


@cache
def _profile() -> validation.CorpusProfile:
    return validation.profile_corpus(parse_corpus(CORPUS.read_bytes(), CORPUS.stem))


def _passage(*texts: str) -> list[CorpusLine]:
    return [CorpusLine(f"p:{i}", t) for i, t in enumerate(texts, start=1)]


def _criteria(report: dict) -> dict[str, dict]:
    return {c["id"]: c for c in report["criteria"]}


def test_corpus_baseline_matches_the_committed_report():
    profile = _profile()
    committed = json.loads((ROOT / "corpus" / "chaucer_gp_skeat.report.json").read_text("utf-8"))
    passed = committed["summary"]["passed"]
    assert profile.pass_rate == passed / committed["summary"]["total"]
    assert len(profile.lines) == 860
    assert sum(profile.syllables.values()) == 860
    # 430 couplets; the IPA rhyme test agrees on about nine in ten of Chaucer's own
    assert round(profile.ipa_rhyme_agreement, 4) == 0.9047
    assert frozenset({"sote", "rote"}) in profile.rhyme_pairs


def test_report_shape_and_no_combined_score():
    report = validation.validate_passage(
        _passage("Whan that Aprille with his shoures sote"), _profile()
    )
    assert report["schema"] == validation.SCHEMA
    assert report["combined_score"] is None
    ids = [c["id"] for c in report["criteria"]]
    assert ids == ["metre", "final_e", "rhyme", "vocabulary", "line_length", "stress"]
    for c in report["criteria"]:
        assert c["can_show"] and c["cannot_show"] and c["score_definition"]
        assert c["corpus_baseline"]


<<<<<<< HEAD
def test_line_final_e_counts_as_sounded_in_measurement():
    report = validation.validate_passage(_passage("sote", "rote"), _profile())
    final_e = _criteria(report)["final_e"]
    assert final_e["measured"]["sounded_e_per_line"] == 1.0


def test_line_final_e_uses_the_same_definition_in_corpus_and_passage():
    lines = _passage("sote", "rote")
    report = validation.validate_passage(lines, validation.profile_corpus(lines))
    final_e = _criteria(report)["final_e"]
    assert final_e["measured"]["sounded_e_per_line"] == 1.0
    assert final_e["corpus_baseline"]["sounded_e_per_line"] == 1.0


||||||| e89e69b
=======
def test_line_final_e_counts_as_sounded_in_measurement():
    report = validation.validate_passage(_passage("sote", "rote"), _profile())
    final_e = _criteria(report)["final_e"]
    assert final_e["measured"]["sounded_e_per_line"] == 1.0


def test_corpus_baseline_counts_line_final_e_the_same_way():
    """The measured rate and its corpus baseline must use one definition of a sounded -e."""
    corpus = _passage(
        "Whan that Aprille with his shoures sote", "The droghte of Marche hath perced to the rote"
    )
    profile = validation.profile_corpus(corpus)
    measured = validation.validate_passage(corpus, profile)
    final_e = _criteria(measured)["final_e"]
    assert final_e["measured"]["sounded_e_per_line"] == round(profile.sounded_e_per_line, 4)
    assert final_e["measured"]["status_counts"]["line_end"] == 2


def test_documented_baselines_match_the_general_prologue_profile():
    """The hand-written figures for the final -e baseline must be what the tool computes."""
    rate = f"{round(_profile().sounded_e_per_line, 4)}"
    methods = (ROOT / "docs" / "validation-methods.md").read_text("utf-8")
    assert f"(corpus: {rate})" in " ".join(methods.split())
    readme = (ROOT / "README.md").read_text("utf-8")
    assert f"| {rate} sounded or line-final -e per line |" in readme


>>>>>>> origin/main
def test_verbatim_corpus_lines_are_flagged():
    report = validation.validate_passage(
        _passage("Whan that Aprille with his shoures sote", "A line of my owene making here"),
        _profile(),
    )
    assert report["verbatim_corpus_lines"] == [{"ref": "p:1", "corpus_ref": "GP.1"}]


def test_metre_uses_the_existing_validator():
    report = validation.validate_passage(
        _passage("Whan that Aprille with his shoures sote", "And smale fowles"), _profile()
    )
    metre = _criteria(report)["metre"]
    assert metre["score"] == 0.5
    rows = metre["measured"]["per_line"]
    assert rows[0] == {"ref": "p:1", "ok": True, "kind": "feminine", "syllables": 11, "reasons": []}
    assert rows[1]["ok"] is False and rows[1]["syllables"] == 5


def test_final_e_flags_spelling_the_corpus_contradicts():
    # the corpus spells "sote" and "rote" with -e and never "sot" / "rot"
    final_e = _criteria(validation.validate_passage(_passage("the sot rote"), _profile()))[
        "final_e"
    ]
    measured = final_e["measured"]
    assert measured["contrary_tokens"] == [{"ref": "p:1", "passage": "sot", "corpus": "sote"}]
    assert final_e["score"] == pytest.approx(
        measured["consistent_tokens"] / (measured["consistent_tokens"] + 1), abs=1e-4
    )
    assert set(measured["status_counts"]) == {"pronounced", "elided_vowel", "elided_h", "line_end"}


def test_rhyme_attestation_and_ipa():
    report = validation.validate_passage(
        _passage(
            "Whan that Aprille with his shoures sote",
            "The droghte of Marche hath perced to the rote,",
            "I sey this thing upon a sonne bright",
            "And al the world was grene in the sonne light",
            "An extra line",
        ),
        _profile(),
    )
    rhyme = _criteria(report)["rhyme"]
    first, second = rhyme["measured"]["per_couplet"]
    assert first["pair_attested"] and first["ipa_rhymes"]
    assert not second["pair_attested"] and second["ipa_rhymes"]
    assert rhyme["measured"]["unpaired_line"] == "p:5"
    assert rhyme["score"] == 0.5


def test_rhyme_needs_two_lines():
    rhyme = _criteria(validation.validate_passage(_passage("oon line"), _profile()))["rhyme"]
    assert rhyme["score"] is None and rhyme["measured"]["couplets"] == 0


def test_rhyme_key_handles_romance_final_stress():
    assert validation.rhyme_key("everichon") == validation.rhyme_key("anon")
    assert validation.rhyme_key("hethenesse") == validation.rhyme_key("worthinesse")
    assert validation.rhyme_key("sote") != validation.rhyme_key("night")


def test_vocabulary_attestation():
    vocab = _criteria(validation.validate_passage(_passage("the knight zzyzx"), _profile()))[
        "vocabulary"
    ]
    assert vocab["measured"]["tokens"] == 3
    assert vocab["measured"]["attested_tokens"] == 2
    assert vocab["measured"]["unattested_types"] == [{"form": "zzyzx", "count": 1}]


def test_line_length_distribution():
    profile = _profile()
    whole = [CorpusLine(line.ref, line.text) for line in profile.lines]
    same = _criteria(validation.validate_passage(whole, profile))["line_length"]
    assert same["score"] == 1.0
    short = _criteria(validation.validate_passage(_passage("a a a"), profile))["line_length"]
    assert short["score"] == 0.0  # no corpus line has three syllables
    assert short["measured"]["syllables"] == {"3": 1.0}


def test_errors():
    with pytest.raises(validation.ValidationError):
        validation.validate_passage([], _profile())
    with pytest.raises(validation.ValidationError):
        validation.profile_corpus([])


def test_json_is_deterministic():
    p = _passage("Whan that Aprille with his shoures sote", "The droghte of Marche hath perced")
    a = validation.dumps(validation.validate_passage(p, _profile()))
    assert a == validation.dumps(validation.validate_passage(p, _profile()))


def test_cli_validate_passage(tmp_path, capsys, monkeypatch):
    passage = tmp_path / "passage.txt"
    passage.write_text(
        "Whan that Aprille with his shoures sote\nThe droghte of Marche hath perced to the rote,\n",
        "utf-8",
    )
    assert main(["validate-passage", str(passage), "--corpus", str(CORPUS)]) == 0
    out = capsys.readouterr().out
    assert "WARNING: 2 line(s) identical to corpus lines" in out
    assert "No combined score" in out and "cannot show:" in out
    out_file = tmp_path / "r.json"
    args = ["validate-passage", str(passage), "--corpus", str(CORPUS), "--format", "json"]
    assert main([*args, "-o", str(out_file)]) == 0
    report = json.loads(out_file.read_text("utf-8"))
    assert report["corpus"]["file"] == "chaucer_gp_skeat.txt" and report["passage"]["lines"] == 2
    assert main(["validate-passage", str(tmp_path / "missing.txt"), "--corpus", str(CORPUS)]) == 2
    empty = tmp_path / "empty.txt"
    empty.write_text("# only a comment\n", "utf-8")
    assert main(["validate-passage", str(empty), "--corpus", str(CORPUS)]) == 2
    assert "validate-passage:" in capsys.readouterr().err


def test_stanzaic_corpus_profile_pairs_lines_by_rhyme_scheme():
    ml = ROOT / "corpus" / "chaucer_ml_skeat.txt"
    profile = validation.profile_corpus(parse_corpus(ml.read_bytes(), ml.stem))
    # MLT.134-140: companye / trewe / spycerye / hewe / newe / chaffare / ware
    assert frozenset(("companye", "spycerye")) in profile.rhyme_pairs
    assert frozenset(("trewe", "hewe")) in profile.rhyme_pairs
    assert frozenset(("hewe", "newe")) in profile.rhyme_pairs
    assert frozenset(("chaffare", "ware")) in profile.rhyme_pairs
    # consecutive rows of a stanza are not a couplet
    assert frozenset(("companye", "trewe")) not in profile.rhyme_pairs
    assert frozenset(("spycerye", "hewe")) not in profile.rhyme_pairs


def test_stanzaic_passage_is_read_by_its_scheme_with_no_unpaired_line():
    stanzaic = Path(__file__).parent / "fixtures" / "stanzaic.txt"
    passage = [ln for ln in parse_corpus(stanzaic.read_bytes()) if ln.ref.startswith("T.")]
    rhyme = _criteria(validation.validate_passage(passage, _profile()))["rhyme"]
    assert [r["refs"] for r in rhyme["measured"]["per_couplet"]] == [
        ["T.1", "T.3"],
        ["T.2", "T.4"],
        ["T.4", "T.5"],
        ["T.6", "T.7"],
    ]
    assert rhyme["measured"]["unpaired_line"] is None
