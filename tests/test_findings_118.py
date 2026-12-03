"""Regression tests for the #118 fixes (Codex findings on merged PRs #26-#75) that had none."""

from __future__ import annotations

import datetime as dt
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

from chaucer import collation, compose, daily, orders, reconstruct, site
from chaucer.cli import main
from chaucer.corpus import parse_corpus
from chaucer.middle_english.lexicon import LexEntry
from chaucer.pronunciation import trace_word, transcribe_line

ROOT = Path(__file__).resolve().parents[1]
GP = ROOT / "corpus" / "chaucer_gp_skeat.txt"


def _gp_rows(*refs: str) -> str:
    rows = [r for r in GP.read_text("utf-8").splitlines() if r.split("\t", 1)[0] in refs]
    assert len(rows) == len(refs)
    return "\n".join(rows) + "\n"


# --- #63: a lexicon pronunciation is honoured for a vowelless token -------------------------


def test_lexicon_ipa_wins_for_a_vowelless_token():
    lex = {"xx": LexEntry(ipa="twɛn.tɪ", core=2, final_e=False)}
    line = transcribe_line("xx", lex)
    assert line.ipa == "twɛn.tɪ"
    assert line.words[0].rules == ("lexicon",)
    assert not line.conflicts
    # without the entry the rules still cannot read it
    assert trace_word("xx").no_rule


# --- #63: prose-only input and the reserved conflicts id in `chaucer pronounce` -------------


def test_pronounce_accepts_a_prose_only_file(tmp_path, capsys):
    src = tmp_path / "prose.txt"
    src.write_text("# form: prose P\nP.1\tA yong man.\n", "utf-8")
    assert main(["pronounce", str(src), "-o", str(tmp_path / "ipa")]) == 0
    assert (tmp_path / "ipa" / "prose.tsv").read_text("utf-8").count("P.1") == 1


def test_pronounce_refuses_a_text_named_conflicts(tmp_path, capsys):
    src = tmp_path / "conflicts.txt"
    src.write_text(_gp_rows("GP.1", "GP.2"), "utf-8")
    assert main(["pronounce", str(src), "-o", str(tmp_path / "ipa")]) == 2
    assert "reserved" in capsys.readouterr().err


# --- #45: failure-causes keeps two inputs that share a basename apart -----------------------


def test_failure_causes_keys_duplicate_basenames_by_path(tmp_path, capsys):
    for d in ("a", "b"):
        (tmp_path / d).mkdir()
        (tmp_path / d / "gp.txt").write_text(_gp_rows("GP.1", "GP.2", "GP.3", "GP.4"), "utf-8")
    paths = [str(tmp_path / "a" / "gp.txt"), str(tmp_path / "b" / "gp.txt")]
    assert main(["failure-causes", *paths, "--format", "json"]) == 0
    texts = json.loads(capsys.readouterr().out)
    assert sorted(texts) == sorted(paths)


# --- #75: --date and a contradicting --slot are refused ----------------------------------


def test_reconstruct_tale_refuses_a_slot_the_date_does_not_name(capsys):
    assert main(["reconstruct-tale", "--date", "2026-12-09", "--slot", "nobody.outbound-1"]) == 2
    assert "not nobody.outbound-1" in capsys.readouterr().err


# --- #75: served_by_composer says whether the scheduled slot's teller is served ------------


def test_served_by_composer_follows_the_scheduled_teller_not_the_cycle_position():
    cat = orders.load_catalogue()
    data = reconstruct.load_data(cat)
    comp = compose.load_composition(cat, data)
    ledger = reconstruct.build_ledger(cat, data, rule_id="portraits-and-canons-yeoman")
    cycle = daily.served_cycle(ledger, comp)
    served = {s.teller.key for s in cycle}
    n = next(
        i
        for i, s in enumerate(ledger.missing)
        if s.teller.key in served and cycle[i % len(cycle)].id != s.id
    )
    sel = daily.pick_slot(data, ledger, comp, data.start_date + dt.timedelta(days=n))
    full = sel["selection"]["full_schedule"]
    assert full["slot_id"] != sel["selection"]["slot_id"]
    assert full["served_by_composer"] is True


# --- #58: metrical-profile prints n/a for a metric a short text cannot measure ---------------


def test_metrical_profile_summary_survives_an_unmeasurable_metric(tmp_path, capsys):
    src = tmp_path / "short.txt"
    src.write_text(_gp_rows("GP.1", "GP.2"), "utf-8")
    assert main(["ingest-corpus", str(src), "-o", str(tmp_path / "short.report.json")]) == 0
    capsys.readouterr()
    assert main(["metrical-profile", str(src), "-o", str(tmp_path / "metre")]) == 0
    err = capsys.readouterr().err
    assert " n/a" in err


# --- #71: an excerpt keeps the General Prologue's couplets ----------------------------------


def test_excerpt_starting_mid_couplet_keeps_the_original_partners():
    lines = parse_corpus(GP.read_bytes(), GP.stem)
    excerpt = [x for x in lines if x.ref in {"GP.848", "GP.849", "GP.850", "GP.851"}]
    report = collation.build(excerpt[1:], excerpt=True)
    row = next(r for r in report["lines"] if r["ref"] == "GP.850")
    assert row["effects"]["rhyme"]["partner"] == "GP.849"
    lone = next(r for r in report["lines"] if r["ref"] == "GP.851")
    assert "rhyme" not in lone.get("effects", {})


# --- #71: GP.603 applies only Hengwrt's own omission ---------------------------------------


def test_gp603_rebuilds_hengwrt_with_only_its_omission():
    lines = parse_corpus(GP.read_bytes(), GP.stem)
    report = collation.build(lines)
    row = next(r for r in report["lines"] if r["ref"] == "GP.603")
    assert row["effects"]["Hg"]["line"] == "Ther nas baillif herde ne other hyne"
    assert row["effects"]["Hg"]["ok"] is True
    assert "GP.603" in report["summary"]["metre_differs"]


# --- #32: the site reads sources and variants from the repository it builds ---------------


def test_site_build_loads_data_from_the_given_root(monkeypatch):
    seen = {}

    class Stop(Exception):
        pass

    def sources(*args, path=None, **kwargs):
        seen["sources"] = path
        raise Stop

    monkeypatch.setattr(site.sources_mod, "load_sources_data", sources)
    with pytest.raises(Stop):
        site.build(ROOT)
    assert seen["sources"] == ROOT / "src/chaucer/data/sources_analogues.json"


# --- #26: scripts/build_gp_variants.py checks each pin and reads the pinned page ------------


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location(
        "build_gp_variants", ROOT / "scripts" / "build_gp_variants.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_verified_text_accepts_the_original_or_its_utf8_conversion(script, tmp_path):
    original = "þe text".encode("iso-8859-1")
    digest = hashlib.sha256(original).hexdigest()
    pinned = tmp_path / "orig.txt"
    pinned.write_bytes(original)
    assert script.verified_text("Skeat vol. 4", pinned, digest, "iso-8859-1") == "þe text"
    converted = tmp_path / "utf8.txt"
    converted.write_text("þe text", "utf-8")
    assert script.verified_text("Skeat vol. 4", converted, digest, "iso-8859-1") == "þe text"
    with pytest.raises(SystemExit, match=r"Skeat vol\. 4"):
        script.verified_text("Skeat vol. 4", converted, "0" * 64, "iso-8859-1")
    # a UTF-8 pin has no conversion fallback
    with pytest.raises(SystemExit, match="Riverside"):
        script.verified_text("Riverside", converted, digest, "utf-8")


def test_each_role_is_checked_against_its_own_pin(script, tmp_path):
    shared = tmp_path / "same.txt"
    shared.write_text("not a pinned source", "utf-8")
    with pytest.raises(SystemExit, match=r"Skeat vol\. 4"):
        script.main([str(shared), str(shared), str(shared), str(GP), str(tmp_path / "o.json")])
    assert [role for role, _, _ in script.PINS] == ["Skeat vol. 4", "Skeat vol. 5", "Riverside"]


def test_riverside_rows_render_the_archived_page(script):
    page = (
        "<table><tr><td>1</td><td>Whan that Aprill with his shoures soote</td></tr>"
        "<tr><td>2</td><td>The droghte of March hath perced to the roote,</td></tr></table>"
        "<p>3&nbsp;&nbsp;And bathed every veyne in swich licour<br/>"
        "4  Of which vertu engendred is the flour;</p><p>1  later duplicate</p>"
    )
    rows = script.riverside_rows(page)
    assert rows == {
        1: "Whan that Aprill with his shoures soote",
        2: "The droghte of March hath perced to the roote,",
        3: "And bathed every veyne in swich licour",
        4: "Of which vertu engendred is the flour;",
    }
