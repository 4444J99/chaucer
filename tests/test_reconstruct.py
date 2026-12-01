"""Reconstruction pipeline step 1: ledger, schedule, daily brief, checker, page and CLI."""

from __future__ import annotations

import copy
import datetime as dt
import json
from pathlib import Path

import pytest

from chaucer import orders, reconstruct
from chaucer.cli import main
from chaucer.corpus import parse_corpus

ROOT = Path(__file__).parent.parent
CORPUS = ROOT / "corpus" / "chaucer_gp_skeat.txt"
PAGE = ROOT / "corpus" / "missing_tales_ledger.html"
DATA = Path(reconstruct.__file__).parent / "data" / "reconstruction.json"

# Test fixture lines for the checker. They are invented for the test, are not Chaucer's and
# are not offered as a reconstruction of anything.
FIXTURE_BODY = (
    "FX.1\tThis fixture line is here to test the gate\n"
    "FX.2\tAnd nothing more is claimed for it than that\n"
)


def _cat():
    return orders.load_catalogue()


def _data(raw: dict | None = None):
    cat = _cat()
    return reconstruct.validate_data(raw, cat) if raw else reconstruct.load_data(cat)


def _raw() -> dict:
    return json.loads(DATA.read_text("utf-8"))


def _lines():
    return parse_corpus(CORPUS.read_bytes(), CORPUS.stem)


def _header(**overrides: str) -> str:
    fields = {
        "label": "machine reconstruction",
        "slot": "yeoman-knights-servant.outbound-1",
        "plan": "four-tales",
        "counting": "portraits",
        "generator": "test fixture, 2026-11-30",
        "sources": "chaucer-gp-skeat:GP.101-GP.117, skeat-1900",
    }
    fields.update(overrides)
    return "".join(f"# {k}: {v}\n" for k, v in fields.items() if v is not None)


def _check(text: str):
    cat = _cat()
    return reconstruct.check_reconstruction(text, cat, reconstruct.load_data(cat), _lines())


def test_evidence_and_portraits_match_the_corpus():
    data = _data()
    reconstruct.verify_against_corpus(data, _lines())
    in_corpus = [e for e in data.evidence.values() if e.in_corpus]
    assert {r for e in in_corpus for r in e.refs} >= {"GP.24", "GP.164", "GP.791", "GP.814"}
    for ev in data.evidence.values():
        if not ev.in_corpus:  # G.556 and I.16 are cited by group and line in Skeat 1900
            assert ev.source_id == "skeat-1900" and "22120-8.txt" in ev.locator


def test_a_misquoted_evidence_line_is_refused():
    raw = _raw()
    raw["evidence"][0]["text"][0] = "Wel thritty in a companye,"
    with pytest.raises(reconstruct.ReconstructionError, match=r"GP\.24 reads"):
        reconstruct.verify_against_corpus(_data(raw), _lines())


def test_a_portrait_without_its_pilgrim_is_refused():
    raw = _raw()
    raw["portraits"][0].update(start="GP.79", end="GP.100")  # the Squire's, not the Knight's
    with pytest.raises(reconstruct.ReconstructionError, match="KNIGHT"):
        reconstruct.verify_against_corpus(_data(raw), _lines())


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda d: d.update(schema="x"), "schema"),
        (lambda d: d.update(default_order="nope"), "default_order"),
        (lambda d: d.update(start_date="soon"), "start_date"),
        (lambda d: d["evidence"][0].update(source_id="nobody"), "unknown source_id"),
        (lambda d: d["evidence"][0]["refs"].append("GP.25"), "equal-length"),
        (lambda d: d["plans"][0].update(evidence=["missing"]), "unknown evidence id"),
        (lambda d: d["plans"][0]["slots"].reverse(), "outbound before homeward"),
        (lambda d: d["plans"][0]["slots"][0].update(leg="sideways"), "leg"),
        (lambda d: d["counting_rules"][0].update(exclude_gp_orders=[99]), "gp_orders"),
        (lambda d: d["portraits"].pop(), "no portrait"),
        (lambda d: d["plans"].append(copy.deepcopy(d["plans"][0])), "duplicate plan id"),
        (
            lambda d: d["counting_rules"].append(copy.deepcopy(d["counting_rules"][0])),
            "duplicate counting rule id",
        ),
        (lambda d: d["counting_rules"][0].update(exclude_gp_orders=[True]), "gp_orders"),
        (lambda d: d["portraits"].append(None), "must be an object"),
        (lambda d: d["plans"][0].update(evidence=[[]]), "unknown evidence id"),
    ],
)
def test_invalid_data_is_rejected(mutate, message):
    raw = copy.deepcopy(_raw())
    mutate(raw)
    with pytest.raises(reconstruct.ReconstructionError, match=message):
        _data(raw)


def test_the_hosts_plan_leaves_101_slots_under_the_portrait_count():
    ledger = reconstruct.build_ledger(_cat(), _data())
    assert len(ledger.tellers) == 31  # thirty portraits and the narrator; not the Host
    assert "Our Host (Harry Bailly)" not in {t.name for t in ledger.tellers}
    assert len(ledger.slots) == 124
    assert len(ledger.missing) == 101
    filled = {s.id: s.work.id for s in ledger.slots if s.work}
    assert filled["chaucer-pilgrim.outbound-1"] == "sir-thopas"
    assert filled["chaucer-pilgrim.outbound-2"] == "melibee"
    assert "canons-yeoman" not in filled.values()  # he was not at the Tabard


def test_the_total_depends_on_plan_and_counting_rule():
    matrix = {(r["plan"], r["counting"]): r for r in reconstruct.count_matrix(_cat(), _data())}
    assert {k: r["missing"] for k, r in matrix.items()} == {
        ("four-tales", "portraits"): 101,
        ("four-tales", "one-priest"): 93,
        ("four-tales", "portraits-and-canons-yeoman"): 104,
        ("one-tale", "portraits"): 9,
        ("one-tale", "one-priest"): 7,
        ("one-tale", "portraits-and-canons-yeoman"): 9,
    }
    assert matrix[("one-tale", "portraits")]["surviving_tales_outside_plan"] == ["melibee"]


def test_schedule_runs_by_leg_and_round_then_manuscript_order():
    ledger = reconstruct.build_ledger(_cat(), _data())
    ids = [s.id for s in ledger.missing]
    assert ids[0] == "yeoman-knights-servant.outbound-1"
    assert ids[8] == "plowman.outbound-1"
    assert ids[9] == "knight.outbound-2"  # Ellesmere places the Knight first
    assert ids[10] == "miller.outbound-2"
    assert ids.index("chaucer-pilgrim.homeward-1") < ids.index("chaucer-pilgrim.homeward-2")
    legs = [(s.leg, s.round) for s in ledger.missing]
    assert legs == sorted(legs, key=lambda x: (reconstruct.LEGS.index(x[0]), x[1]))
    hengwrt = reconstruct.build_ledger(_cat(), _data(), order_id="hengwrt")
    assert sorted(s.id for s in hengwrt.missing) == sorted(ids)


def test_one_slot_a_day_and_the_cycle_restarts():
    data = _data()
    ledger = reconstruct.build_ledger(_cat(), data)
    assert reconstruct.day_index(data, ledger, dt.date(2026, 12, 1)) == (1, 1, 1)
    assert reconstruct.day_index(data, ledger, dt.date(2026, 12, 2)) == (2, 1, 2)
    last = data.start_date + dt.timedelta(days=100)
    assert reconstruct.day_index(data, ledger, last) == (101, 1, 101)
    assert reconstruct.day_index(data, ledger, last + dt.timedelta(days=1)) == (102, 2, 1)
    with pytest.raises(reconstruct.ReconstructionError, match="before the schedule"):
        reconstruct.day_index(data, ledger, dt.date(2026, 11, 30))


def test_brief_quotes_the_portrait_and_the_required_label():
    cat, data = _cat(), _data()
    ledger = reconstruct.build_ledger(cat, data)
    b = reconstruct.brief(cat, data, ledger, _lines(), dt.date(2026, 12, 1))
    assert b["slot"]["id"] == "yeoman-knights-servant.outbound-1"
    assert b["portrait"]["lines"][0] == {
        "ref": "GP.101",
        "text": "A YEMAN hadde he, and servaunts namo",
    }
    assert len(b["portrait"]["lines"]) == 17
    assert b["surviving_tales"] == []
    assert b["constraints"]["verse_form"] == "heroic_couplet"
    assert "# label: machine reconstruction" in b["required_header"]
    assert "not by Geoffrey Chaucer" in b["label_notice"]
    knight = reconstruct.brief(cat, data, ledger, _lines(), dt.date(2026, 12, 10))
    assert knight["slot"]["id"] == "knight.outbound-2"
    assert knight["constraints"]["verse_form_reason"] == "the verse form of The Knight's Tale"


def test_checker_accepts_a_labelled_sourced_file_and_scans_it():
    report = _check(_header() + FIXTURE_BODY)
    assert report["slot"] == "yeoman-knights-servant.outbound-1"
    assert report["sources"] == ["chaucer-gp-skeat:GP.101-GP.117", "skeat-1900"]
    assert report["summary"]["total"] == 2
    assert [line["ref"] for line in report["lines"]] == ["FX.1", "FX.2"]


@pytest.mark.parametrize(
    ("header", "message"),
    [
        (_header(label=None), "missing '# label"),
        (_header(label="Chaucer"), "label must be"),
        (_header(generator=None), "missing '# generator"),
        (_header(generator="<name the model>"), "generator must"),
        (_header(generator="Geoffrey Chaucer"), "generator must"),
        (_header(sources=None), "missing '# sources"),
        (_header(sources="wikipedia"), "neither a source id"),
        (_header(sources="chaucer-gp-skeat:GP.9999"), "not in the corpus"),
        (_header(slot="knight.outbound-1"), "filled by The Knight's Tale"),
        (_header(slot="host.outbound-1"), "not in plan"),
        (_header(plan="seven-tales"), "unknown plan"),
        (_header(plan=None), "missing '# plan"),
        (_header(counting=None), "missing '# counting"),
        (_header(generator="TBD"), "generator must"),
        (_header(generator="TBD, 2026-11-30"), "generator must"),
        (_header(generator="2026-11-30"), "generator must"),
        (_header(generator="Chaucer, 2026-11-30"), "generator must"),
        (_header(generator="a language model"), "the date"),
        (_header(sources="chaucer-gp-skeat:GP.117-GP.101"), "ends before it starts"),
        (_header() + "# author: Geoffrey Chaucer\n", "names no author"),
    ],
)
def test_checker_refuses_unlabelled_or_unsourced_files(header, message):
    with pytest.raises(reconstruct.ReconstructionError, match=message):
        _check(header + FIXTURE_BODY)


def test_checker_refuses_an_author_line_anywhere_in_the_file():
    with pytest.raises(reconstruct.ReconstructionError, match="names no author"):
        _check(_header() + FIXTURE_BODY + "# author: Geoffrey Chaucer\n")


def test_generator_may_say_what_it_imitates():
    report = _check(
        _header(generator="a language model imitating Chaucer, 2026-11-30") + FIXTURE_BODY
    )
    assert report["generator"].startswith("a language model")


def test_prose_slots_are_not_scanned_as_pentameter():
    header = _header(slot="parson.outbound-2", sources="chaucer-gp-skeat:GP.477-GP.528, skeat-1900")
    report = _check(header + "P.1\tA fixture paragraph of prose for the test.\n")
    assert report["form"] == "prose"
    assert report["summary"] is None and report["lines"] == [] and report["lines_checked"] == 1


def test_unreferenced_lines_keep_their_file_row_numbers():
    report = _check(_header() + "\nThis fixture line is here to test the gate\n")
    assert report["lines"][0]["ref"] == "reconstruction:8"  # six header rows, a blank, then it


def test_checker_refuses_a_corpus_that_is_not_the_quoted_one():
    cat = _cat()
    fake = parse_corpus(b"GP.101\tA line that is not Skeat's\n", "fake")
    with pytest.raises(reconstruct.ReconstructionError, match="reads"):
        reconstruct.check_reconstruction(
            _header() + FIXTURE_BODY, cat, reconstruct.load_data(cat), fake
        )


def test_checker_refuses_chaucers_own_lines_passed_off_as_reconstruction():
    copied = "R.1\tWhan that Aprille with his shoures sote\n"
    with pytest.raises(reconstruct.ReconstructionError, match=r"copies GP\.1 verbatim"):
        _check(_header() + copied)


def test_checker_refuses_an_empty_body():
    with pytest.raises(reconstruct.ReconstructionError, match="no verse lines"):
        _check(_header())


def test_committed_page_matches_fresh_render():
    cat, data = _cat(), _data()
    as_dict = reconstruct.ledger_to_dict(cat, data, reconstruct.build_ledger(cat, data))
    fresh = reconstruct.render_ledger_html(as_dict)
    assert PAGE.read_text("utf-8") == fresh
    assert "<script" not in fresh and "not by Geoffrey Chaucer" in fresh


def test_cli_plan_brief_and_check(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(ROOT)
    assert main(["reconstruct-plan", "--format", "json"]) == 0
    plan = json.loads(capsys.readouterr().out)
    assert plan["totals"]["missing"] == 101 and len(plan["schedule"]) == 101

    assert main(["reconstruct-brief", "--date", "2026-12-01", "--format", "json"]) == 0
    b = json.loads(capsys.readouterr().out)
    assert b["teller"]["name"] == "Yeoman (Knight's servant)"

    assert main(["reconstruct-brief", "--date", "2026-01-01"]) == 2
    assert "before the schedule" in capsys.readouterr().err

    good = tmp_path / "ok.txt"
    good.write_text(_header() + FIXTURE_BODY, "utf-8")
    assert main(["check-reconstruction", str(good)]) == 0
    assert "machine reconstruction: yeoman-knights-servant.outbound-1" in capsys.readouterr().out
    assert main(["check-reconstruction", str(good), "--min-pass-rate", "0.5"]) == 1
    assert "below --min-pass-rate" in capsys.readouterr().err
    for floor in ("1.01", "nan"):
        assert main(["check-reconstruction", str(good), "--min-pass-rate", floor]) == 2
        assert "between 0 and 1" in capsys.readouterr().err
    assert main(["check-reconstruction", str(good), "-o", str(tmp_path)]) == 2
    assert "cannot write output" in capsys.readouterr().err

    bad = tmp_path / "bad.txt"
    bad.write_text(_header(label=None) + FIXTURE_BODY, "utf-8")
    assert main(["check-reconstruction", str(bad)]) == 2
    assert "refused" in capsys.readouterr().err
