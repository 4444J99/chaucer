"""The stress criterion: templates on hand-picked corpus lines, the baseline, and the reports.

Line refs are Skeat's (``corpus/chaucer_*_skeat.txt``). The scansions given in the comments are
the standard ones (Davis, "Language and Versification", Riverside Chaucer; ten Brink, Language and
Metre of Chaucer), with the transcriber's stress where the two differ said so.
"""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path

import pytest

from chaucer import reader, stress, validation
from chaucer.cli import main
from chaucer.corpus import CorpusLine, parse_corpus

ROOT = Path(__file__).parent.parent
CORPUS = ROOT / "corpus"


@cache
def _lines(stem: str) -> dict[str, str]:
    path = CORPUS / f"{stem}.txt"
    return {x.ref: x.text for x in parse_corpus(path.read_bytes(), stem)}


def _check(stem: str, ref: str) -> stress.StressCheck:
    return stress.check_line(_lines(stem)[ref])


@pytest.mark.parametrize(
    ("stem", "ref", "allowance", "feminine"),
    [
        # whan THAT a-PRIL-le WITH his SHOU-res SO-te: iambic, feminine ending
        ("chaucer_gp_skeat", "GP.1", stress.IAMBIC, True),
        # and BA-thed EV-ery VEYNE in SWICH li-COUR: iambic, masculine
        ("chaucer_gp_skeat", "GP.3", stress.IAMBIC, False),
        # UN-der his BELT he BAR ful THRIF-ti-LY: the reversed first foot
        ("chaucer_gp_skeat", "GP.105", stress.INITIAL_INVERSION, False),
        # HAR-dy he WAS, and WYS to UN-der-TA-ke: reversed first foot, feminine ending
        ("chaucer_gp_skeat", "GP.405", stress.INITIAL_INVERSION, True),
        # LIV-inge in PEES and PAR-fit CHA-ri-TEE: reversed first foot
        ("chaucer_gp_skeat", "GP.532", stress.INITIAL_INVERSION, False),
        # TWEN-ty BO-kes, CLAD in BLAK or REED: the headless line usually cited
        ("chaucer_gp_skeat", "GP.294", stress.HEADLESS, False),
        # with-OU-ten DOU-te | IT may STON-den SO: broken-backed after the second foot
        ("chaucer_knt_skeat", "KnT.1322", stress.BROKEN_BACKED, False),
        # the TEM-ples AND | the THEA-tre EVE-ry DEL: broken-backed (as chaucer.failures has it)
        ("chaucer_knt_skeat", "KnT.2091", stress.BROKEN_BACKED, False),
    ],
)
def test_known_lines_fit_the_expected_template(stem, ref, allowance, feminine):
    check = _check(stem, ref)
    assert check.aligned and check.ok, stress.describe(check)
    assert check.allowance == allowance
    assert check.feminine is feminine
    assert check.conflicts == ()


def test_marks_follow_the_transcribers_word_stress_and_free_monosyllables():
    # GP.1: Whan that (free) A-pril-le (U S U) with his (free) shou-res (S U) so-te (S U)
    assert _check("chaucer_gp_skeat", "GP.1").pattern() == "..x/x../x/x"
    # GP.294: Twen-ty bo-kes (S U S U), the rest monosyllables
    assert _check("chaucer_gp_skeat", "GP.294").pattern() == "/x/x....."


def test_a_line_of_monosyllables_fits_whatever_its_length_within_nine_to_eleven():
    # KnT.1078 and KnT.1103: nine monosyllables after elision, read as headless
    for ref in ("KnT.1078", "KnT.1103"):
        check = _check("chaucer_knt_skeat", ref)
        assert set(check.marks) == {stress.FREE} and check.allowance == stress.HEADLESS


def test_a_syllable_two_away_from_the_stress_is_free():
    marks = stress.word_marks(stress.scan_line("Caunterbury"))[0]
    # Caun-ter-bu-ry: stressed first, the next unstressed, the third may carry a metrical beat
    assert marks[:3] == [stress.STRESSED, stress.UNSTRESSED, stress.FREE]


def test_the_transcribers_stress_can_misplace_a_beat():
    # GP.582 scans In HON-our DET-te-LEES; the transcriber stresses honour on its first syllable
    # only (Chaucer also uses the French final stress, honOUR), so the line is a misfit.
    # (GP.44 bigan misfit until #238 made bi- an unstressed prefix.)
    check = _check("chaucer_gp_skeat", "GP.582")
    assert check.aligned and not check.ok
    assert check.conflicts == (
        "unstressed syllable of 'honour' at beat position 2",
        "stressed syllable of 'honour' at off-beat position 3",
    )


def test_bigan_upon_and_namore_take_their_stress_on_the_right_syllable():
    # #238: bi- is an unstressed prefix (GP.44 bigan), upon and namore are stressed on the last
    # syllable; the lines that the first-syllable stress rejected now fit
    assert _check("chaucer_gp_skeat", "GP.44").ok
    marks = {w: stress.word_marks(stress.scan_line(w))[0] for w in ("bigan", "upon", "namore")}
    assert marks["bigan"] == [stress.UNSTRESSED, stress.STRESSED]
    assert marks["upon"] == [stress.UNSTRESSED, stress.STRESSED]
    assert marks["namore"][0] == stress.UNSTRESSED and stress.STRESSED in marks["namore"]
    assert stress.check_line("He maketh a ship upon drye lond,").ok is False


def test_a_stressed_eleventh_syllable_is_not_a_feminine_ending():
    # GP.40 counts eleven only because the validator sounds the -e of whiche; degree ends stressed
    check = _check("chaucer_gp_skeat", "GP.40")
    assert check.syllables == 11 and not check.ok
    assert check.conflicts == ("stressed syllable of 'degree' at the eleventh position",)


def test_lines_outside_nine_to_eleven_syllables_are_unaligned_not_failed():
    # GP.16: twelve syllables as the validator counts them (the -e of Engelond sounded)
    check = _check("chaucer_gp_skeat", "GP.16")
    assert check.syllables == 12 and not check.aligned and not check.ok
    assert stress.describe(check).startswith("12 syllables: no nine- to eleven-position")
    short = stress.check_line("And smale fowles")
    assert not short.aligned


def test_tally_counts_aligned_fit_and_allowances():
    checks = [_check("chaucer_gp_skeat", r) for r in ("GP.1", "GP.105", "GP.16", "GP.582")]
    counts = stress.tally(checks)
    assert counts == {
        "lines": 4,
        "aligned": 3,
        "unaligned": 1,
        "fit": 2,
        "fit_rate": 0.6667,
        "feminine": 1,
        "allowances": {
            stress.IAMBIC: 1,
            stress.INITIAL_INVERSION: 1,
            stress.HEADLESS: 0,
            stress.BROKEN_BACKED: 0,
        },
    }
    assert stress.tally([])["fit_rate"] is None


def test_every_allowance_is_cited_and_its_uncertainty_recorded():
    for name in (*stress.ALLOWANCES, "feminine", "free_syllables"):
        assert stress.CITATIONS[name]
    assert all("not checked against the printed volume" in u for u in stress.UNCERTAIN)


def test_corpus_baseline_over_the_25_canterbury_texts():
    checks = []
    for stem in sorted(reader.STEMS):
        path = CORPUS / f"{stem}.txt"
        checks += [
            stress.check_line(x.text) for x in parse_corpus(path.read_bytes(), stem) if x.feet == 5
        ]
    counts = stress.tally(checks)
    # the figures README and docs/STATUS.md quote
    assert len(reader.STEMS) == 25
    assert (counts["lines"], counts["aligned"], counts["fit"]) == (17190, 14899, 9909)
    assert counts["fit_rate"] == 0.6651
    assert counts["allowances"] == {
        stress.IAMBIC: 9174,
        stress.INITIAL_INVERSION: 636,
        stress.HEADLESS: 71,
        stress.BROKEN_BACKED: 28,
    }


def test_the_criterion_in_validate_passage_against_the_general_prologue():
    path = CORPUS / "chaucer_gp_skeat.txt"
    profile = validation.profile_corpus(parse_corpus(path.read_bytes(), path.stem))
    assert profile.stress["aligned"] == 752 and profile.stress["fit"] == 533
    assert profile.stress["fit_rate"] == 0.7088
    passage = [
        CorpusLine("p:1", _lines("chaucer_gp_skeat")["GP.105"]),
        CorpusLine("p:2", _lines("chaucer_gp_skeat")["GP.582"]),
        CorpusLine("p:3", "And smale fowles"),
    ]
    report = validation.validate_passage(passage, profile)
    crit = next(c for c in report["criteria"] if c["id"] == "stress")
    assert crit["score"] == 0.5
    assert crit["corpus_baseline"]["fit_rate"] == 0.7088
    m = crit["measured"]
    assert (m["aligned"], m["fit"], m["unaligned"]) == (2, 1, 1)
    rows = {r["ref"]: r for r in m["per_line"]}
    assert rows["p:1"]["allowance"] == stress.INITIAL_INVERSION
    assert rows["p:2"]["ok"] is False and "honour" in rows["p:2"]["detail"]
    assert rows["p:3"]["aligned"] is False
    assert report["combined_score"] is None
    text = validation.format_text(report)
    assert "== Stress (alternating pattern against word stress): 0.5000" in text
    assert "1/2 aligned lines fit (1 unaligned); corpus 533/752 (0.7088)" in text


def test_tail_rhyme_lines_are_not_stress_checked():
    path = CORPUS / "chaucer_gp_skeat.txt"
    profile = validation.profile_corpus(parse_corpus(path.read_bytes(), path.stem))
    tetrameter = CorpusLine("p:1", "Listeth, lordes, in good entent", feet=4)
    report = validation.validate_passage([tetrameter], profile)
    crit = next(c for c in report["criteria"] if c["id"] == "stress")
    assert crit["score"] is None and crit["measured"]["lines"] == 0


def test_validate_passage_cli_prints_the_stress_criterion(tmp_path, capsys):
    passage = tmp_path / "p.txt"
    passage.write_text(_lines("chaucer_gp_skeat")["GP.105"] + "\n", "utf-8")
    assert main(["validate-passage", str(passage)]) == 0
    out = capsys.readouterr().out
    assert "== Stress (alternating pattern against word stress): 1.0000" in out
    assert "initial inversion" in out


def test_check_reconstruction_reports_stress_per_line_and_in_all(capsys):
    sample = ROOT / "corpus" / "reconstructions" / "plowman.outbound-1.txt"
    assert main(["check-reconstruction", str(sample), "--format", "json"]) == 0
    report = json.loads(capsys.readouterr().out)
    rows = report["lines"]
    keys = {"pattern", "aligned", "ok", "allowance", "detail"}
    assert all(set(r["stress"]) >= keys for r in rows)
    counts = stress.tally([stress.check_line(r["text"]) for r in rows])
    assert report["stress"] == counts
    # the stress check is reported, not gated: the metre summary is unchanged
    assert report["summary"]["passed"] == report["summary"]["total"] == 20
    assert main(["check-reconstruction", str(sample)]) == 0
    out = capsys.readouterr().out
    assert f"stress: {counts['fit']}/{counts['aligned']} aligned lines fit" in out


def test_bi_words_that_are_not_prefixed_keep_initial_stress():
    # Codex review of #243: bisy, bisinesse and Bible are not be-/bi- plus a stem
    for word in ("bisy", "bisily", "bisinesse", "bisynesse", "Bible", "bishop", "biden", "biten"):
        marks = stress.word_marks(stress.scan_line(word))[0]
        assert marks[0] == stress.STRESSED, word
    # while prefixed forms still stress the stem, including bisyde (by-side)
    for word in ("bigan", "biforn", "bisyde", "biseke"):
        marks = stress.word_marks(stress.scan_line(word))[0]
        assert marks[0] == stress.UNSTRESSED and marks[1] == stress.STRESSED, word


def test_a_prefixed_stem_keeps_its_full_vowel():
    # Codex review of #243: the stressed stem of bi-fel and bi-hest is not the schwa the
    # word-final test had marked
    from chaucer.middle_english.phonology import transcribe

    assert transcribe("bifel") == "bɪ.ˈfɛl"
    assert transcribe("bihest") == "bɪ.ˈhɛst"
    assert transcribe("bishop") == "ˈbiː.ʃɔp"


def test_a_sounded_final_e_stays_a_schwa_ending():
    # Codex review of #243: stressing a final -e syllable by the prefix rule (beste) must not
    # clear its schwa, or feminine endings such as GP.29's are refused
    from chaucer.middle_english.phonology import analyze

    word = analyze("beste")
    assert word.final_e and word.ends_in_schwa


def test_inflectional_endings_after_a_be_prefix_stay_reduced():
    # Codex review of #243: beres (KnT.2018) keeps its reduced -es and its schwa ending
    from chaucer.middle_english.phonology import analyze

    assert analyze("beres").ends_in_schwa
