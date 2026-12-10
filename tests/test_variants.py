"""Variant readings: schema validation, corpus cross-check, selection, output and CLI."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from chaucer import variants
from chaucer.cli import main
from chaucer.corpus import CorpusLine, parse_corpus

ROOT = Path(__file__).parent.parent
CORPUS = ROOT / "corpus" / "chaucer_gp_skeat.txt"


def _raw() -> dict:
    path = Path(variants.__file__).parent / "data" / "variants.json"
    return json.loads(path.read_text("utf-8"))


def _lines() -> list[CorpusLine]:
    return parse_corpus(CORPUS.read_bytes(), CORPUS.stem)


def test_packaged_set_loads_and_matches_the_corpus():
    data = variants.load_variants()
    assert data.corpus_id == "chaucer-gp-skeat"
    assert data.corpus_edition == "Skeat"
    assert len(data.entries) == 39
    variants.verify_against_corpus(data, _lines())


def test_every_entry_is_cited_and_graded():
    data = variants.load_variants()
    for entry in data.entries:
        assert entry.ref.startswith("GP.")
        assert entry.confidence in variants.CONFIDENCE_ORDER
        assert entry.evidence, entry.id
        for ev in entry.evidence:
            assert ev.source_id in data.sources and ev.locator and ev.quote
        if int(entry.ref[3:].rstrip("bc")) <= 803:
            assert entry.evidence[0].locator == f"textual footnote to A {entry.ref[3:]}"
            assert entry.edition("Riverside") is not None
    counts = {c: sum(e.confidence == c for e in data.entries) for c in variants.CONFIDENCE_ORDER}
    assert counts == {"low": 0, "medium": 4, "high": 35}


def test_second_set_quotes_both_pinned_witness_prints():
    raw = _raw()
    data = variants.load_variants()
    late = [entry for entry in data.entries if int(entry.ref[3:]) > 803]
    assert len(late) == 7
    assert {entry.ref for entry in late} == {
        "GP.822",
        "GP.824",
        "GP.828",
        "GP.850",
        "GP.854",
        "GP.858",
    }
    for entry in late:
        assert {e.source_id for e in entry.evidence} == {
            "furnivall-ellesmere-1868",
            "furnivall-hengwrt-1868",
        }
        assert all(e.locator.endswith(entry.ref.replace("GP.", "A ")) for e in entry.evidence)
    assert raw["uncertain"] == []


def test_high_confidence_lemmas_are_unambiguous_in_their_line():
    data = variants.load_variants()
    by_ref = {line.ref: line.text for line in _lines()}
    for entry in data.entries:
        hits = variants.contains_phrase(by_ref[entry.ref], entry.lemma)
        assert hits >= 1, entry.id
        if entry.confidence == "high":
            assert hits == 1, entry.id


def test_known_crux_gp60():
    (entry,) = variants.select(variants.load_variants(), ref="GP.60")
    assert entry.lemma == "aryve"
    readings = {r.text: r.witnesses for r in entry.readings}
    assert readings["armee"] == ("E", "Hn")
    assert readings["ariue"] == ("Hl",)
    assert entry.edition("Riverside").reading == "armee"
    assert any(ev.source_id == "skeat-1900-notes" for ev in entry.evidence)


def test_emendation_is_flagged():
    data = variants.load_variants()
    emended = [e.id for e in data.entries if any(ed.emendation for ed in e.editions)]
    assert emended == ["GP.148-weep"]


def test_select_filters():
    data = variants.load_variants()
    assert {e.ref for e in variants.select(data, witness="Hg")} == {
        e.ref for e in variants.select(data, witness="Hn")
    }
    medium = variants.select(data, min_confidence="medium")
    high = variants.select(data, min_confidence="high")
    assert len(medium) == 39 and len(high) == 35
    differ = variants.select(data, editions_differ=True)
    assert {e.ref for e in differ} >= {"GP.60", "GP.179", "GP.715", "GP.803"}
    assert "GP.1" not in {e.ref for e in differ}
    assert variants.select(data, ref="GP.2") == []
    with pytest.raises(variants.VariantsError, match="unknown witness"):
        variants.select(data, witness="Zz")
    with pytest.raises(variants.VariantsError, match="min confidence"):
        variants.select(data, min_confidence="certain")


def test_corpus_drift_is_detected():
    data = variants.load_variants()
    changed = [
        CorpusLine(x.ref, x.text.replace("aryve", "armee")) if x.ref == "GP.60" else x
        for x in _lines()
    ]
    with pytest.raises(variants.VariantsError, match=r"differs from corpus GP\.60"):
        variants.verify_against_corpus(data, changed)
    with pytest.raises(variants.VariantsError, match="not in corpus"):
        variants.verify_against_corpus(data, [x for x in _lines() if x.ref != "GP.1"])


def _break(mutate):
    raw = copy.deepcopy(_raw())
    mutate(raw)
    return raw


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda r: r.update(schema="x"), "schema"),
        (lambda r: r.update(corpus_edition="Riverside2"), "corpus_edition"),
        (lambda r: r["confidence_levels"].pop("low"), "confidence_levels"),
        (lambda r: r["sources"][0].update(sha256="nothex"), "sha256"),
        (lambda r: r["sources"].append(dict(r["sources"][0])), "duplicate source"),
        (lambda r: r["witnesses"][1].update(aliases=["El"]), "used twice"),
        (lambda r: r["witnesses"][0].update(kind="papyrus"), "unknown kind"),
        (lambda r: r["entries"].append(r["entries"][0]), "duplicate entry"),
        (lambda r: r["entries"][0].update(confidence="certain"), "confidence must"),
        (lambda r: r["entries"][0]["readings"].pop(), "at least two readings"),
        (lambda r: r["entries"][0]["readings"][0].update(witnesses=["Q"]), "unknown witness"),
        (lambda r: r["entries"][0]["readings"][0].update(witnesses=["Skeat"]), "editions"),
        (lambda r: r["entries"][0]["readings"][0].update(kind="guess"), "reading kind"),
        (lambda r: r["entries"][0]["editions"][0].update(witness="E"), "not an edition"),
        (lambda r: r["entries"][0]["editions"][0].update(emendation="no"), "boolean"),
        (lambda r: r["entries"][0]["editions"][1].update(reading="zzz"), "not in its line"),
        (lambda r: r["entries"][0]["editions"].pop(0), "corpus edition"),
        (lambda r: r["entries"][0].update(lemma="hise"), "lemma"),
        (lambda r: r["entries"][0]["evidence"][0].update(source_id="nope"), "unknown source"),
        (lambda r: r["entries"][0]["evidence"][0].update(quote=""), "quote"),
        (lambda r: r["entries"][0].update(evidence=[]), "evidence"),
    ],
)
def test_malformed_data_is_rejected(mutate, message):
    with pytest.raises(variants.VariantsError, match=message):
        variants.validate_variants(_break(mutate))


def test_json_output_is_deterministic_and_self_describing():
    data = variants.load_variants()
    chosen = variants.select(data, ref="GP.148")
    text = variants.dumps(data, chosen)
    assert text == variants.dumps(data, chosen)
    payload = json.loads(text)
    assert [e["id"] for e in payload["entries"]] == ["GP.148-weep", "GP.148-oon"]
    assert set(payload["sources"]) == {
        "skeat-1900-text",
        "skeat-1900-notes",
        "riverside-1987-via-harvard",
    }
    assert set(payload["confidence_levels"]) == {"low", "medium", "high"}


def test_text_output_shows_readings_and_evidence():
    data = variants.load_variants()
    text = variants.format_text(data, variants.select(data, ref="GP.188"))
    assert "GP.188  his swink]  his owene E; om. owene rest" in text
    assert "textual footnote to A 188" in text
    assert variants.format_text(data, []).startswith("no entries match")


def test_cli_variants(capsys, tmp_path):
    assert main(["variants", "--ref", "GP.179", "--corpus", str(CORPUS)]) == 0
    out = capsys.readouterr().out
    assert "cloysterles Hl" in out and "Riverside: recchelees" in out
    out_file = tmp_path / "v.json"
    assert main(["variants", "--format", "json", "--witness", "Pt", "-o", str(out_file)]) == 0
    assert [e["ref"] for e in json.loads(out_file.read_text("utf-8"))["entries"]] == [
        "GP.179",
        "GP.342",
    ]
    assert main(["variants", "--witness", "Zz"]) == 2
    assert "unknown witness" in capsys.readouterr().err
    bad = tmp_path / "bad.json"
    bad.write_text("{", "utf-8")
    assert main(["variants", "--data", str(bad)]) == 2
