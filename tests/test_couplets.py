"""The batch couplet checker: file format, per-variant failures, choice, partners, CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from chaucer import corpus, couplets, reader, validation
from chaucer.cli import main

ROOT = Path(__file__).parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "couplet_candidates.txt"


@pytest.fixture(scope="module")
def profile():
    lines = [
        line
        for stem in reader.STEMS
        for line in corpus.parse_corpus((ROOT / "corpus" / f"{stem}.txt").read_bytes(), stem)
    ]
    return validation.profile_corpus(lines)


def test_parse_fixture():
    slots = couplets.parse_candidates(FIXTURE.read_text("utf-8"))
    assert [s.id for s in slots] == ["ride", "nothing", "copied"]
    assert len(slots[0].variants) == 2


@pytest.mark.parametrize(
    "text",
    [
        "",
        "a | b\n",
        "@ s\n",
        "@ s\nonly one line\n",
        "@ s\n a | b\n@ s\na | b\n",
        "@ two words\na | b\n",
    ],
)
def test_parse_rejects(text):
    with pytest.raises(couplets.CoupletFileError):
        couplets.parse_candidates(text)


def test_variants_fail_with_reasons_and_first_passing_is_chosen(profile):
    slots = couplets.parse_candidates(FIXTURE.read_text("utf-8"))
    ride, nothing, copied = couplets.check_slots(slots, profile)["slots"]
    first = ride["variants"][0]
    assert first["passes"] is False
    crits = {r["criterion"] for f in first["failures"] for r in f["fails"]}
    assert {"vocabulary", "metre"} <= crits
    assert ride["variants"][1]["passes"] is True and ride["variants"][1]["failures"] == []
    assert ride["chosen"] == 2
    assert nothing["chosen"] is None
    # a corpus couplet copied whole is refused
    assert copied["chosen"] is None
    crits = {r["criterion"] for f in copied["variants"][0]["failures"] for r in f["fails"]}
    assert crits == {"verbatim"}


def test_summary_lists_unresolved_slots(profile):
    slots = couplets.parse_candidates(FIXTURE.read_text("utf-8"))
    result = couplets.check_slots(slots, profile)
    assert result["summary"] == {"slots": 3, "resolved": 1, "unresolved": ["nothing", "copied"]}
    assert couplets.format_chosen(result).startswith("ride | With lokkes crulle")
    assert "1/3 slots have a passing variant" in couplets.format_text(result)


def test_choice_skips_failures(profile):
    bad = ("Xqzzy blorvt wunk", "Xqzzy blorvt wunk")
    result = couplets.check_slots([couplets.Slot("only", (bad, bad))], profile)
    assert result["slots"][0]["chosen"] is None
    assert result["summary"]["unresolved"] == ["only"]


def test_partners_are_attested_sorted_and_symmetric(profile):
    found = couplets.rhyme_partners(profile, "Day")
    assert found == sorted(found) and found
    assert all(frozenset(("day", w)) in profile.rhyme_pairs for w in found)
    assert "day" in couplets.rhyme_partners(profile, found[0])
    assert couplets.rhyme_partners(profile, "xqzzy") == []
    with pytest.raises(couplets.CoupletFileError):
        couplets.rhyme_partners(profile, "two words")


def test_output_is_deterministic(profile):
    slots = couplets.parse_candidates(FIXTURE.read_text("utf-8"))
    a = couplets.dumps(couplets.check_slots(slots, profile))
    b = couplets.dumps(couplets.check_slots(slots, profile))
    assert a == b and json.loads(a)["schema"] == couplets.SCHEMA


def test_cli_text_json_and_exit_codes(tmp_path, capsys):
    assert main(["check-couplets", str(FIXTURE), "--corpus-dir", str(ROOT / "corpus")]) == 1
    out = capsys.readouterr().out
    assert "== ride" in out and "unresolved: nothing, copied" in out
    target = tmp_path / "r.json"
    code = main(
        [
            "check-couplets",
            str(FIXTURE),
            "--partners",
            "day",
            "--format",
            "json",
            "-o",
            str(target),
            "--corpus-dir",
            str(ROOT / "corpus"),
        ]
    )
    data = json.loads(target.read_text("utf-8"))
    assert code == 1 and data["partners"]["day"] and len(data["slots"]) == 3


def test_cli_partners_only_and_errors(tmp_path, capsys):
    assert main(["check-couplets", "--partners", "day", "--corpus-dir", str(ROOT / "corpus")]) == 0
    assert capsys.readouterr().out.startswith("day: ")
    assert main(["check-couplets"]) == 2
    bad = tmp_path / "bad.txt"
    bad.write_text("a | b\n", "utf-8")
    assert main(["check-couplets", str(bad)]) == 2
    assert main(["check-couplets", str(tmp_path / "missing.txt")]) == 2
