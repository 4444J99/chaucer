"""`chaucer status` and docs/STATUS.md: the project's state, counted from code and data."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from chaucer import orders, reader
from chaucer import status as status_mod
from chaucer.cli import main
from chaucer.corpus import parse_corpus

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "docs" / "STATUS.md"


@pytest.fixture(scope="module")
def status() -> dict:
    return status_mod.build_status(ROOT)


def test_committed_page_matches_a_fresh_render(status):
    assert PAGE.read_text("utf-8") == status_mod.render_markdown(status), (
        "docs/STATUS.md is out of date: run `chaucer status -o docs/STATUS.md`"
    )


def test_every_corpus_text_is_reported_with_counts_from_its_files(status):
    stems = [t["stem"] for t in status["texts"]]
    assert stems == list(reader.STEMS)
    for t in status["texts"]:
        path = ROOT / t["file"]
        assert t["lines"] == len(parse_corpus(path.read_bytes(), path.stem))
        report = json.loads((ROOT / t["report"]).read_text("utf-8"))
        assert t["passed"] == report["summary"]["passed"]
        assert t["total"] == t["lines"]
        assert t["report_current"], t["file"]
        if t["causes"] is not None:
            assert set(t["causes"]) == set(report["causes"])
    assert status["corpus"]["lines"] == sum(t["lines"] for t in status["texts"])


def test_corpus_works_map_onto_the_catalogue(status):
    cat = orders.load_catalogue()
    assert set(status_mod.CORPUS_WORKS) == set(reader.STEMS)
    for works in status_mod.CORPUS_WORKS.values():
        assert all(w in cat.works for w in works)
    c = status["corpus"]
    assert len(c["works_covered"]) + len(c["works_missing"]) == len(cat.works)


def test_other_sections_count_their_data(status):
    from chaucer import apparatus, sources, variants
    from chaucer.middle_english import DEFAULT_LEXICON

    cat = orders.load_catalogue()
    assert status["lexicon"]["entries"] == len(DEFAULT_LEXICON)
    assert status["apparatus"]["entries"] == len(apparatus.load_apparatus().entries)
    assert status["apparatus"]["variant_units"] == len(variants.load_variants().entries)
    assert [o["id"] for o in status["orders"]["orders"]] == list(cat.orders)
    assert status["sources"]["entries"] == sum(
        len(t.entries) for t in sources.load_sources_data(cat).tales.values()
    )
    assert status["validation"]["combined_score"] is None


def test_composer_forms_and_templates_are_counted_from_the_composition_data(status):
    from chaucer import compose, reconstruct

    cat = orders.load_catalogue()
    comp = compose.load_composition(cat, reconstruct.load_data(cat))
    rec = status["reconstruction"]
    assert rec["forms_not_followed"] == ["prose", "tail_rhyme"]  # the Monk's stanza is written
    assert sum(rec["templates_by_form"].values()) == rec["templates"] == len(comp.templates)
    assert rec["templates_by_form"]["monk_stanza"] == sum(
        1 for t in comp.templates if t.form == "monk_stanza"
    )
    page = PAGE.read_text("utf-8")
    assert "and uses another for their tellers: prose, tail_rhyme." in page
    assert "Monk's-stanza templates" in page


def test_runs_include_the_sample_and_every_daily_folder(status):
    runs = status["reconstruction"]["runs"]
    daily = sorted(p.name for p in (ROOT / "corpus/reconstructions/daily").iterdir() if p.is_dir())
    assert [r["path"].rsplit("/", 1)[1] for r in runs if r["kind"] == "daily"] == daily
    assert any(r["slot"] == "plowman.outbound-1" for r in runs)
    assert all(0 <= r["metre_pass_rate"] <= 1 for r in runs)


def test_four_asks_each_have_and_lack(status):
    asks = status["asks"]
    assert [a["ask"].split()[0] for a in asks] == ["Read", "Tale", "Reconstruction", "Validation"]
    for a in asks:
        assert a["has"] and a["lacks"]
    read_aloud = asks[0]
    # every catalogue work has a corpus text, so the read-aloud ask no longer lacks any
    assert status["corpus"]["works_missing"] == []
    assert len(status["corpus"]["works_covered"]) == status["corpus"]["works_total"] == 26
    assert not any("Corpus texts for" in x for x in read_aloud["lacks"])


def test_prose_is_counted_apart_from_the_verse(status):
    texts = {t["stem"]: t for t in status["texts"]}
    assert [(p["part"], p["lines"]) for p in texts["chaucer_mel_skeat"]["prose"]] == [("Mel", 922)]
    assert [(p["part"], p["lines"]) for p in texts["chaucer_pars_skeat"]["prose"]] == [
        ("ParsT", 1006),
        ("Ret", 12),
    ]
    assert texts["chaucer_mel_skeat"]["lines"] == 48 and texts["chaucer_pars_skeat"]["lines"] == 74
    assert status["corpus"]["prose_lines"] == 1940
    page = status_mod.render_markdown(status)
    assert "1,940 prose lines are in the corpus but not scanned" in page


def test_status_follows_the_data(tmp_path):
    """A new daily run and a stale report change the status; the page must be regenerated."""
    root = tmp_path / "repo"
    shutil.copytree(ROOT / "corpus", root / "corpus")
    day = root / "corpus/reconstructions/daily"
    src = sorted(p for p in day.iterdir() if p.is_dir())[0]
    shutil.copytree(src, day / "2099-01-01")
    report = root / "corpus/chaucer_ck_skeat.report.json"
    data = json.loads(report.read_text("utf-8"))
    data["source"]["sha256"] = "0" * 64
    report.write_text(json.dumps(data), "utf-8")
    s = status_mod.build_status(root)
    assert (
        len(s["reconstruction"]["runs"])
        == len(status_mod.build_status(ROOT)["reconstruction"]["runs"]) + 1
    )
    assert not s["corpus"]["reports_current"]
    page = status_mod.render_markdown(s)
    assert "| NO |" in page
    assert "Some committed reports do not match their corpus text." in page
    assert page != PAGE.read_text("utf-8")


def test_cli_text_json_and_markdown(tmp_path, capsys):
    assert main(["status", "--root", str(ROOT)]) == 0
    out = capsys.readouterr().out
    assert out.startswith("Corpus: ")
    assert "Read aloud in the original" in out
    assert main(["status", "--root", str(ROOT), "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["schema"] == status_mod.SCHEMA
    md = tmp_path / "STATUS.md"
    assert main(["status", "--root", str(ROOT), "-o", str(md)]) == 0
    assert md.read_text("utf-8") == PAGE.read_text("utf-8")


def test_cli_missing_root_is_an_error(tmp_path, capsys):
    assert main(["status", "--root", str(tmp_path)]) == 2
    assert "status: " in capsys.readouterr().err


def test_data_is_read_from_the_requested_checkout(tmp_path):
    root = tmp_path / "repo"
    shutil.copytree(ROOT / "corpus", root / "corpus")
    shutil.copytree(ROOT / "src" / "chaucer" / "data", root / "src" / "chaucer" / "data")
    seed = root / "src/chaucer/data/glossary_seed.tsv"
    rows = seed.read_text("utf-8").splitlines(keepends=True)
    last = max(i for i, r in enumerate(rows) if r.strip() and not r.startswith("#"))
    seed.write_text("".join(rows[:last] + rows[last + 1 :]), "utf-8")
    s = status_mod.build_status(root)
    assert (
        s["glossary"]["seed_entries"]
        == status_mod.build_status(ROOT)["glossary"]["seed_entries"] - 1
    )


def test_pronunciation_and_vocabulary_of_every_text_are_counted():
    s = status_mod.build_status(ROOT)
    p, v = s["pronunciation"], s["vocabulary"]
    assert p["tales"]["texts"] == list(reader.STEMS.values())
    assert p["other"]["texts"] == v["other"]["texts"] == ["tc1", "short"]
    assert v["tales"]["texts"] == [
        t["text"]
        for t in json.loads((ROOT / "corpus/vocabulary/vocabulary.json").read_text("utf-8"))[
            "texts"
        ]
    ]
    other = json.loads((ROOT / "corpus/other/ipa/pronunciation_report.json").read_text("utf-8"))
    assert p["other"]["lines"] == other["corpus"]["lines"]
    assert p["other"]["covered"] == other["corpus"]["covered"]
    md = status_mod.render_markdown(s)
    assert "Pronunciation (IPA) tables for 27 texts" in md
    assert "then Troilus Book I and the short poems after them" in md


def test_unglossed_forms_count_only_unsettled_forms_outside_the_seed(status):
    """Unsourced seed rows are listed as unsettled but keep their gloss, so the "no gloss yet"
    line counts only the unsettled forms the seed does not gloss."""
    from chaucer import glossary as glossary_mod
    from chaucer import glossary_source as gs

    seed = glossary_mod.load_seed()
    unsettled = gs.load_unsettled()
    g = status["glossary"]
    assert g["unsettled"] == len(unsettled)
    assert g["unsettled_unglossed"] == len(set(unsettled) - set(seed))
    assert g["unsettled_unglossed"] < g["unsettled"]
    text = status_mod.render_markdown(status)
    assert f"({g['unsettled_unglossed']} of them checked against the printed glossary" in text
    assert f"({g['unsettled'] - g['unsettled_unglossed']} seed glosses without a printed" in text
