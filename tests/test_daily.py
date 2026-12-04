"""The daily reconstruction run: date-determined choice, dated folder, labels, validation, CI."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import pytest

from chaucer import compose, daily, orders, reconstruct
from chaucer.cli import main
from chaucer.corpus import parse_corpus

ROOT = Path(__file__).parent.parent
CORPUS = ROOT / "corpus" / "chaucer_gp_skeat.txt"
SAMPLE = ROOT / "corpus" / "reconstructions" / "daily" / "2026-12-01"
WORKFLOW = ROOT / ".github" / "workflows" / "daily-reconstruction.yml"
FILES = {"draft.txt", "evidence.json", "validation.json", "README.md"}


def _inputs():
    cat = orders.load_catalogue()
    data = reconstruct.load_data(cat)
    comp = compose.load_composition(cat, data)
    return cat, data, comp, reconstruct.build_ledger(cat, data)


def _run(date: dt.date) -> dict[str, str]:
    cat, data, comp, ledger = _inputs()
    raw = CORPUS.read_bytes()
    return daily.daily_run(
        cat,
        data,
        comp,
        ledger,
        parse_corpus(raw, CORPUS.stem),
        date,
        CORPUS.name,
        hashlib.sha256(raw).hexdigest(),
        texts=compose.load_texts(CORPUS.parent, compose.tale_texts(comp)),
    )


def test_the_cycle_is_the_full_schedule_of_101_missing_slots():
    _, _, comp, ledger = _inputs()
    cycle = daily.served_cycle(ledger, comp)
    assert len(cycle) == len(ledger.missing) == 101
    assert cycle == list(ledger.missing)
    assert {s.teller.key for s in cycle} == compose.served_keys(ledger, comp)


def test_a_teller_the_composer_cannot_serve_is_skipped_and_recorded():
    cat, data, comp, _ = _inputs()
    ledger = reconstruct.build_ledger(cat, data, rule_id="portraits-and-canons-yeoman")
    cycle = daily.served_cycle(ledger, comp)
    skipped = [s.id for s in ledger.missing if s not in cycle]
    assert skipped and all(s.startswith("canons-yeoman.") for s in skipped)
    n = next(i for i, s in enumerate(ledger.missing) if s.id in skipped)
    sel = daily.pick_slot(data, ledger, comp, data.start_date + dt.timedelta(days=n))["selection"]
    assert sel["full_schedule"]["slot_id"] == ledger.missing[n].id
    assert sel["full_schedule"]["served_by_composer"] is False
    assert sel["slot_id"] == cycle[n].id


def test_a_served_scheduled_teller_is_recorded_when_the_picked_slot_has_shifted():
    cat, data, comp, _ = _inputs()
    ledger = reconstruct.build_ledger(cat, data, rule_id="portraits-and-canons-yeoman")
    cycle = daily.served_cycle(ledger, comp)
    skipped = next(i for i, slot in enumerate(ledger.missing) if slot not in cycle)
    n = next(
        i
        for i, slot in enumerate(ledger.missing[skipped + 1 :], skipped + 1)
        if slot.teller.key in {served.teller.key for served in cycle} and slot.id != cycle[i].id
    )
    sel = daily.pick_slot(data, ledger, comp, data.start_date + dt.timedelta(days=n))["selection"]
    assert sel["full_schedule"]["slot_id"] == ledger.missing[n].id
    assert sel["full_schedule"]["served_by_composer"] is True
    assert sel["slot_id"] == cycle[n].id != sel["full_schedule"]["slot_id"]


def test_consecutive_days_walk_the_cycle_and_it_repeats():
    _, data, comp, ledger = _inputs()
    cycle = daily.served_cycle(ledger, comp)
    start = data.start_date
    picked = [
        daily.pick_slot(data, ledger, comp, start + dt.timedelta(days=n))["slot"]
        for n in range(len(cycle) + 2)
    ]
    assert picked[: len(cycle)] == cycle
    assert picked[len(cycle) :] == cycle[:2]
    again = daily.pick_slot(data, ledger, comp, start + dt.timedelta(days=102))["selection"]
    assert again["cycle"] == 2 and again["position_in_cycle"] == 2


def test_a_day_of_a_teller_with_a_surviving_tale_takes_that_slot():
    _, data, comp, ledger = _inputs()
    keys = compose._taleless_keys(ledger, comp)
    n = next(i for i, s in enumerate(ledger.missing) if s.teller.key not in keys)
    sel = daily.pick_slot(data, ledger, comp, data.start_date + dt.timedelta(days=n))["selection"]
    assert sel["slot_id"] == sel["full_schedule"]["slot_id"] == ledger.missing[n].id
    assert sel["full_schedule"]["served_by_composer"] is True
    assert sel["pilgrim"] not in keys


def test_a_daily_run_for_a_teller_with_a_tale_cites_it_and_says_which_form():
    files = _run(dt.date(2026, 12, 18))  # clerk.outbound-2, rhyme royal
    evidence = json.loads(files["evidence.json"])
    assert evidence["selection"]["slot_id"] == "clerk.outbound-2"
    assert evidence["tale_plan"]["verse_form"] == "rhyme_royal"
    assert "# form: rhyme_royal MR" in files["draft.txt"]
    assert (
        "- Surviving tale: The Clerk's Tale, `chaucer_cl_skeat:ClT.57-ClT.1176`"
        in (files["README.md"])
    )
    assert "- Verse form: the verse form of The Clerk's Tale" in files["README.md"]
    report = json.loads(files["validation.json"])
    assert report["check"]["summary"]["passed"] == report["check"]["summary"]["total"] == 77
    assert "chaucer_cl_skeat:ClT.57-ClT.1176" in report["check"]["sources"]


def test_a_date_before_the_schedule_is_refused():
    _, data, comp, ledger = _inputs()
    with pytest.raises(reconstruct.ReconstructionError, match="before the schedule"):
        daily.pick_slot(data, ledger, comp, data.start_date - dt.timedelta(days=1))


def test_the_run_is_deterministic_and_every_file_carries_the_label():
    date = dt.date(2026, 12, 9)
    first, second = _run(date), _run(date)
    assert first == second
    assert set(first) == FILES
    for name, content in first.items():
        assert "machine reconstruction" in content.lower(), name
    assert first["README.md"].startswith("# Daily reconstruction, 2026-12-09")
    assert "not by Geoffrey Chaucer" in first["README.md"]
    assert "not the project owner's writing" in first["draft.txt"]


def test_every_draft_line_is_labelled_sourced_and_validated_from_the_written_file():
    files = _run(dt.date(2026, 12, 3))
    evidence = json.loads(files["evidence.json"])
    report = json.loads(files["validation.json"])
    lines = evidence["lines"]
    assert lines and all(x["label"] == "machine reconstruction" and x["sources"] for x in lines)
    assert report["check"]["label"] == "machine reconstruction"
    assert report["check"]["slot"] == evidence["selection"]["slot_id"] == report["slot"]
    assert report["check"]["summary"]["passed"] == report["check"]["summary"]["total"]
    assert report["draft_sha256"] == hashlib.sha256(files["draft.txt"].encode()).hexdigest()
    ids = [c["id"] for c in report["passage"]["criteria"]]
    assert ids == ["metre", "final_e", "rhyme", "vocabulary", "line_length", "stress"]
    assert report["passage"]["combined_score"] is None
    assert report["passage"]["passage"]["lines"] == len(lines)
    assert report["passage"]["corpus"]["file"] == CORPUS.name
    assert report["passage"]["verbatim_corpus_lines"] == []
    # The draft rows are the lines the evidence file lists, in order.
    rows = [r for r in files["draft.txt"].splitlines() if r.startswith("MR.")]
    assert rows == [f"{x['ref']}\t{x['text']}" for x in lines]
    # Each couplet sits under a labelled beat row.
    beats = [r for r in files["draft.txt"].splitlines() if r.startswith("# beat ")]
    assert beats and all("[machine reconstruction]" in r for r in beats)


def test_nothing_is_attributed_to_chaucer_or_the_owner():
    files = _run(dt.date(2026, 12, 20))
    header = [r for r in files["draft.txt"].splitlines() if r.startswith("# generator:")]
    assert header == [
        r for r in header if r.startswith("# generator: template composer chaucer.compose/1")
    ]
    assert not any(r.lower().startswith("# author") for r in files["draft.txt"].splitlines())
    assert json.loads(files["evidence.json"])["generator"].startswith("template composer")


def test_committed_sample_folder_equals_a_fresh_run():
    files = _run(dt.date(2026, 12, 1))
    assert {p.name for p in SAMPLE.iterdir()} == FILES
    for name, content in files.items():
        assert (SAMPLE / name).read_text("utf-8") == content, name


def test_cli_writes_the_dated_folder(tmp_path, capsys):
    code = main(["reconstruct", "--daily", "--date", "2026-12-01", "--out-dir", str(tmp_path)])
    assert code == 0
    folder = tmp_path / "2026-12-01"
    assert {p.name for p in folder.iterdir()} == FILES
    for p in folder.iterdir():
        assert p.read_text("utf-8") == (SAMPLE / p.name).read_text("utf-8")
    err = capsys.readouterr().err
    assert "yeoman-knights-servant.outbound-1" in err and "machine reconstruction" in err


def test_cli_requires_daily_and_refuses_bad_dates(tmp_path, capsys):
    assert main(["reconstruct", "--out-dir", str(tmp_path)]) == 2
    assert "--daily" in capsys.readouterr().err
    assert main(["reconstruct", "--daily", "--date", "2026-11-30", "--out-dir", str(tmp_path)]) == 2
    assert "before the schedule" in capsys.readouterr().err
    assert main(["reconstruct", "--daily", "--date", "nope", "--out-dir", str(tmp_path)]) == 2
    assert not any(tmp_path.iterdir())


def test_workflow_runs_daily_opens_a_pull_request_and_never_merges():
    text = WORKFLOW.read_text("utf-8")
    assert "schedule:" in text and "cron:" in text
    assert 'chaucer reconstruct --daily --date "$DAY"' in text
    assert "gh pr create" in text
    assert "pull-requests: write" in text
    for forbidden in ("gh pr merge", "--auto", "auto-merge", "automerge"):
        assert forbidden not in text
    # every committed page a new daily folder changes is regenerated before the gate and staged
    rows = [r.strip() for r in text.splitlines()]
    gate = rows.index("pytest -q")
    # (`chaucer regenerate` rebuilds docs/STATUS.md and docs/RECONSTRUCTION_SCOREBOARD.md).
    assert rows.index("chaucer regenerate") < gate
    staged = [i for i, r in enumerate(rows) if r.startswith("git add --")]
    assert any(i < gate and '"corpus/reconstructions/daily/$DAY"' in rows[i] for i in staged)
    assert all(rows[i].split()[-1] == "docs" for i in staged)
    # The dispatch input reaches the shell only through an environment variable.
    uses = [r.strip() for r in text.splitlines() if "inputs.date" in r]
    assert uses == ["INPUT_DATE: ${{ inputs.date }}"]
