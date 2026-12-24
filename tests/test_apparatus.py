"""Edition-linked apparatus: validation, corpus cross-check, rendering, and CLI."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from chaucer import apparatus
from chaucer.cli import main
from chaucer.corpus import parse_corpus

ROOT = Path(__file__).parent.parent
CORPUS = ROOT / "corpus" / "chaucer_gp_skeat.txt"
PAGE = ROOT / "corpus" / "chaucer_apparatus_gp252.html"
GP49_PAGE = ROOT / "corpus" / "chaucer_apparatus_gp-49-as-in-hethenesse.html"
GP60_PAGE = ROOT / "corpus" / "chaucer_apparatus_gp-60-aryve-armee.html"


def _raw() -> dict:
    path = Path(apparatus.__file__).parent / "data" / "apparatus.json"
    return json.loads(path.read_text("utf-8"))


def _lines():
    return parse_corpus(CORPUS.read_bytes(), CORPUS.stem)


def test_packaged_entry_is_sourced_and_matches_the_corpus():
    app = apparatus.load_apparatus()
    entry = app.entries["gp-252b-c-friar-ferme"]
    assert [d.ref for d in entry.disputed_lines] == ["GP.252b", "GP.252c"]
    for w in entry.witnesses:
        assert w.source_id in app.sources and w.locator and w.report
    apparatus.verify_against_corpus(entry, _lines())


def test_gp60_entry_is_sourced_and_matches_the_corpus():
    app = apparatus.load_apparatus()
    entry = app.entries["gp-60-aryve-armee"]
    assert [(d.ref, d.text) for d in entry.disputed_lines] == [
        ("GP.60", "At many a noble aryve hadde he be.")
    ]
    assert {w.id for w in entry.witnesses} >= {"skeat-text", "riverside"}
    assert all(w.source_id in app.sources and w.locator and w.report for w in entry.witnesses)
    assert {d.source_id for d in entry.decisions} == {
        "skeat-1900-notes-a60",
        "riverside-1987-via-harvard",
    }
    skeat_source = app.sources["skeat-1900-notes-a60"]
    assert "note to A. 60" in skeat_source
    assert "line 1316" in skeat_source
    assert "retrieved 2026-12-01" in skeat_source
    assert "A. 252" not in skeat_source
    apparatus.verify_against_corpus(entry, _lines())


def test_witness_tally_reflects_skeats_report():
    app = apparatus.load_apparatus()
    data = apparatus.entry_to_dict(app.entries["gp-252b-c-friar-ferme"], app.sources)
    assert data["tally"]["omitting"] == ["other-mss"]
    assert "hengwrt" in data["tally"]["attesting"]
    numbered = {w["id"]: w["counted_in_numbering"] for w in data["witnesses"]}
    assert numbered["tyrwhitt"] is True and numbered["six-text"] is False
    assert set(data["sources"]) == {"skeat-1900-notes"}


def test_gp60_tally_groups_witnesses_by_the_reading_they_give():
    app = apparatus.load_apparatus()
    data = apparatus.entry_to_dict(app.entries["gp-60-aryve-armee"], app.sources)
    assert data["tally"]["by_reading"] == {
        "aryve": ["skeat-text"],
        "armee": ["riverside", "ellesmere-hengwrt"],
        "ariue": ["harley"],
        "aryue": ["cambridge"],
        "arme": ["corpus-lansdowne"],
    }
    stances = {w.id: apparatus._stance(w) for w in app.entries["gp-60-aryve-armee"].witnesses}
    assert stances["riverside"] == "reads 'armee'" and stances["skeat-text"] == "reads 'aryve'"
    assert stances["harley"] == "reads 'ariue'" and stances["cambridge"] == "reads 'aryue'"
    friar = apparatus.entry_to_dict(app.entries["gp-252b-c-friar-ferme"], app.sources)
    assert friar["tally"]["by_reading"] == {}


def test_corpus_drift_is_detected():
    entry = apparatus.load_apparatus().entries["gp-252b-c-friar-ferme"]
    lines = [
        type(line)(line.ref, line.text + "!") if line.ref == "GP.252b" else line
        for line in _lines()
    ]
    with pytest.raises(apparatus.ApparatusError, match=r"GP\.252b reads"):
        apparatus.verify_against_corpus(entry, lines)
    with pytest.raises(apparatus.ApparatusError, match="not in corpus"):
        apparatus.verify_against_corpus(entry, [x for x in _lines() if x.ref != "GP.252c"])


@pytest.mark.parametrize(
    "mutate, message",
    [
        (lambda d: d.update(schema="x"), "schema"),
        (lambda d: d["entries"][0]["witnesses"][0].update(source_id="nope"), "unknown source_id"),
        (lambda d: d["entries"][0]["witnesses"][0].update(kind="rumour"), "unknown kind"),
        (lambda d: d["entries"][0]["witnesses"][1].update(counted_in_numbering=True), "omits"),
        (lambda d: d["entries"][0]["witnesses"][0].update(attests="yes"), "boolean"),
        (lambda d: d["entries"][1]["witnesses"][0].update(reading=""), "reading"),
        (lambda d: d["entries"][0]["witnesses"][1].update(reading="x"), "omits"),
        (lambda d: d["entries"][0]["witnesses"].append(d["entries"][0]["witnesses"][0]), "dup"),
        (lambda d: d["entries"][0]["meter"].update(ingest_refs=["GP.1"]), "disputed lines"),
        (lambda d: d["entries"][0].pop("verification"), "verification"),
    ],
)
def test_validation_rejects_bad_data(mutate, message):
    data = copy.deepcopy(_raw())
    mutate(data)
    with pytest.raises(apparatus.ApparatusError, match=message):
        apparatus.validate_apparatus(data)


def test_select_by_ref_and_unknown_entry():
    app = apparatus.load_apparatus()
    assert [e.id for e in apparatus.select(app, None, "GP.252")] == ["gp-252b-c-friar-ferme"]
    with pytest.raises(apparatus.ApparatusError, match="no apparatus entry covers"):
        apparatus.select(app, None, "GP.1")
    with pytest.raises(apparatus.ApparatusError, match="unknown entry"):
        apparatus.select(app, "zzz")


def test_committed_page_matches_fresh_render():
    app = apparatus.load_apparatus()
    fresh = apparatus.render_html(app, apparatus.select(app, "gp-252b-c-friar-ferme"))
    assert PAGE.read_text("utf-8") == fresh
    assert "nothing is inferred" in fresh and "Verification status" in fresh

    gp60_fresh = apparatus.render_html(app, apparatus.select(app, "gp-60-aryve-armee"))
    assert GP60_PAGE.read_text("utf-8") == gp60_fresh
    assert "aryve" in gp60_fresh and "armee" in gp60_fresh

    gp49_fresh = apparatus.render_html(app, apparatus.select(app, "gp-49-as-in-hethenesse"))
    assert GP49_PAGE.read_text("utf-8") == gp49_fresh
    assert "hethenesse" in gp49_fresh and "as in" in gp49_fresh


def test_cli_formats_and_errors(capsys, tmp_path):
    assert main(["apparatus", "--corpus", str(CORPUS)]) == 0
    assert "Hengwrt MS." in capsys.readouterr().out
    assert main(["apparatus", "--entry", "gp-252b-c-friar-ferme", "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["schema"] == apparatus.SCHEMA
    assert main(["apparatus", "--ref", "GP.1"]) == 2
    assert "apparatus:" in capsys.readouterr().err
    bad = tmp_path / "c.txt"
    bad.write_text("GP.252b\tsomething else\nGP.252\tx\nGP.253\ty\n", "utf-8")
    assert main(["apparatus", "--corpus", str(bad)]) == 2
    assert "reads" in capsys.readouterr().err


def test_gp49_entry_is_sourced_matches_the_corpus_and_agrees_with_the_variants_unit():
    app = apparatus.load_apparatus()
    entry = app.entries["gp-49-as-in-hethenesse"]
    assert [(d.ref, d.text) for d in entry.disputed_lines] == [
        ("GP.49", "As wel in Cristendom as hethenesse,")
    ]
    assert all(w.source_id in app.sources and w.locator and w.report for w in entry.witnesses)
    assert all(d.source_id in app.sources for d in entry.decisions)
    apparatus.verify_against_corpus(entry, _lines())
    data = apparatus.entry_to_dict(entry, app.sources)
    assert data["tally"]["by_reading"] == {
        "as": ["skeat-text", "hengwrt-harley"],
        "as in": ["riverside", "rest-mss"],
    }
    assert "not been consulted" in entry.verification
    assert [e.id for e in apparatus.select(app, None, "GP.49")] == ["gp-49-as-in-hethenesse"]
    # the apparatus must agree with the collated variants unit it elaborates
    variants = json.loads((Path(apparatus.__file__).parent / "data" / "variants.json").read_text())
    unit = next(u for u in variants["entries"] if u["id"] == "GP.49-as-hethenesse")
    assert {r["text"]: set(r["witnesses"]) for r in unit["readings"]} == {
        "as": {"Hn", "Hl"},
        "as in": {"rest"},
    }
    assert {e["witness"]: e["reading"] for e in unit["editions"]} == {
        "Skeat": "as hethenesse",
        "Riverside": "as in hethenesse",
    }


def test_gp179_entry_matches_the_corpus_the_variants_unit_and_the_transcriptions():
    app = apparatus.load_apparatus()
    entry = app.entries["gp-179-cloisterlees-recchelees"]
    assert all(w.source_id in app.sources and w.locator and w.report for w in entry.witnesses)
    assert all(d.source_id in app.sources for d in entry.decisions)
    assert "p. 22" in app.sources["skeat-1900-notes-a179"]
    apparatus.verify_against_corpus(entry, _lines())
    data_dir = Path(apparatus.__file__).parent / "data"
    variants = json.loads((data_dir / "variants.json").read_text("utf-8"))
    unit = next(u for u in variants["entries"] if u["id"] == "GP.179-cloisterlees")
    assert {w.id: w.reading for w in entry.witnesses} == {
        "skeat-text": "cloisterlees",
        "riverside": "recchelees",
        "harley": "cloysterles",
        "ellesmere-hengwrt": "recchelees",
        "corpus-petworth-lansdowne": "recheles",
        "cambridge": "rekeles",
    }
    # each manuscript reading is the one the collated variants unit gives those sigla
    assert {r["text"]: set(r["witnesses"]) for r in unit["readings"]} == {
        "cloysterles": {"Hl"},
        "recchelees": {"E", "Hn"},
        "recheles": {"Cp", "Pt", "Ln"},
        "rekeles": {"Cm"},
    }
    for name in ("gp_ellesmere.tsv", "gp_hengwrt.tsv"):
        rows = (data_dir / "witnesses" / name).read_text("utf-8").splitlines()
        row = next(r for r in rows if r.startswith("GP.179\t"))
        assert row.endswith("recchelees")
    page = ROOT / "corpus" / "chaucer_apparatus_gp-179-cloisterlees-recchelees.html"
    fresh = apparatus.render_html(app, apparatus.select(app, entry.id))
    assert page.read_text("utf-8") == fresh
