"""A source citation is not evidence that the draft tells its claimed events."""

import json
from pathlib import Path

import pytest

from chaucer import fidelity
from chaucer.cli import main
from chaucer.compose import _normalise
from chaucer.corpus import parse_corpus
from chaucer.middle_english import scan_line, validate
from chaucer.reader import SHORT_NAMES
from chaucer.validation import rhyme_key

FIXTURES = Path(__file__).parent / "fixtures" / "fidelity_regressions.json"
CASES = json.loads(FIXTURES.read_text("utf-8"))


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["case"])
def test_actual_daily_draft_passages_are_not_accepted_as_their_cited_events(case):
    with pytest.raises(ValueError, match="draft does not tell beat"):
        fidelity.check_draft(case["plan"], case["lines"])


def test_reviewed_eustace_opening_is_literal_and_scans():
    reviewed = fidelity.REVIEWED[0]
    assert len(fidelity.REVIEWED) >= 2
    assert all(validate(scan_line(line), 5).ok for item in fidelity.REVIEWED for line in item.lines)
    plan = {
        "analogue": reviewed.analogue,
        "verse_form": reviewed.form,
        "beats": [{"n": 2, "function": "opening", "gloss": reviewed.gloss}],
    }
    lines = [{"beat": 2, "text": line} for line in reviewed.lines]
    fidelity.check_draft(plan, lines)
    lines[0]["text"] += " changed"
    with pytest.raises(ValueError, match="draft does not tell beat 2"):
        fidelity.check_draft(plan, lines)


def test_reviewed_passages_copy_no_surviving_corpus_line():
    corpus = Path(__file__).parent.parent / "corpus"
    known = set()
    for stem in SHORT_NAMES:
        path = corpus / f"{stem}.txt"
        known.update(_normalise(row.text) for row in parse_corpus(path.read_bytes(), stem))
    for reviewed in fidelity.REVIEWED:
        assert all(_normalise(line) not in known for line in reviewed.lines)


def test_reviewed_rhyme_royal_passages_follow_ababbcc():
    for reviewed in fidelity.REVIEWED:
        assert reviewed.form == "rhyme_royal"
        ends = [line.split()[-1].lower() for line in reviewed.lines]
        keys = [rhyme_key(end) for end in ends]
        for letter in "abc":
            positions = [n for n, value in enumerate("ababbcc") if value == letter]
            assert len({keys[n] for n in positions}) == 1
            assert len({ends[n] for n in positions}) == len(positions)
        assert len({keys[0], keys[1], keys[5]}) == 3


def test_binding_cannot_be_transferred_to_a_changed_beat_or_story():
    r = fidelity.REVIEWED[0]
    assert not fidelity.tells_beat(r.analogue, r.beat + 1, r.gloss, r.form, r.lines)
    assert not fidelity.tells_beat(r.analogue, r.beat, r.gloss + " changed", r.form, r.lines)
    assert not fidelity.tells_beat("other", r.beat, r.gloss, r.form, r.lines)


def test_eustace_opening_does_not_anticipate_the_hunting_vision():
    opening = fidelity.reviewed_passage(
        "golden-legend-eustace", 1, "A Roman captain lives in honour.", "rhyme_royal"
    )
    assert opening is not None
    assert not any("hert" in line.lower().split() for line in opening.lines)
    assert not any("folwed" in line.lower().split() for line in opening.lines)


def test_daily_eustace_refuses_before_writing_any_files(tmp_path, capsys):
    code = main(["reconstruct", "--daily", "--date", "2026-12-14", "--out-dir", str(tmp_path)])
    error = capsys.readouterr().err
    assert code == 2
    assert "golden-legend-eustace beat 4 (helper)" in error
    assert "crucified Christ" in error
    assert not any(tmp_path.iterdir())


def test_eustace_custom_adaptation_without_moral_refuses_cleanly(tmp_path, capsys):
    raw = json.loads(
        (Path(__file__).parent.parent / "src/chaucer/data/composition.json").read_text("utf-8")
    )
    eustace = next(a for a in raw["adaptations"] if a["analogue"] == "golden-legend-eustace")
    eustace["beats"] = [b for b in eustace["beats"] if b["function"] != "moral"]
    composition = tmp_path / "composition.json"
    composition.write_text(json.dumps(raw), "utf-8")
    output = tmp_path / "out"
    code = main(
        [
            "reconstruct",
            "--daily",
            "--date",
            "2026-12-14",
            "--composition",
            str(composition),
            "--out-dir",
            str(output),
        ]
    )
    error = capsys.readouterr().err
    assert code == 2
    assert "golden-legend-eustace beat 4 (helper)" in error
    assert "Traceback" not in error
    assert not output.exists()
