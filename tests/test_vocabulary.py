"""Vocabulary study lists: consistent with the glossary, ordered by a catalogued tale order."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from chaucer import glossary, orders, reader, status, vocabulary
from chaucer.cli import main
from chaucer.corpus import parse_corpus

ROOT = Path(__file__).parent.parent
TEXTS = {short: ROOT / "corpus" / f"{stem}.txt" for stem, short in reader.STEMS.items()}
WORKS = {short: status.CORPUS_WORKS[stem] for stem, short in reader.STEMS.items()}
TITLES = {short: reader.TITLES[stem] for stem, short in reader.STEMS.items()}
OUT = ROOT / "corpus" / "vocabulary"
TC1 = ROOT / "corpus" / "chaucer_tc1_skeat.txt"


@pytest.fixture(scope="module")
def gloss():
    texts = [(k, parse_corpus(p.read_bytes(), p.stem)) for k, p in TEXTS.items()]
    return glossary.build(texts, glossary.load_seed())


@pytest.fixture(scope="module")
def catalogue():
    return orders.load_catalogue()


@pytest.fixture(scope="module")
def built(gloss, catalogue):
    return vocabulary.build(gloss, catalogue, "ellesmere", WORKS, TITLES)


def test_every_listed_word_agrees_with_its_glossary_entry(gloss, built):
    entries = {e["form"]: e for e in gloss["entries"]}
    for t in built["texts"]:
        for w in t["words"]:
            e = entries[w["form"]]
            assert w["count"] == e["by_text"][t["text"]]
            for key in ("lemma", "pos", "gloss", "status"):
                assert w[key] == e[key], (t["text"], w["form"], key)
            first = next(o["ref"] for o in e["occurrences"] if o["text"] == t["text"])
            assert w["first_ref"] == first
            if w["status"] == glossary.SEEDED:
                assert w["gloss"]
            else:
                assert w["status"] == glossary.UNVERIFIED and w["gloss"] is None


def test_each_form_is_listed_once_in_the_first_text_of_the_order_that_uses_it(gloss, built):
    position = {t["text"]: t["position"] for t in built["texts"]}
    listed: dict[str, str] = {}
    for t in built["texts"]:
        for w in t["words"]:
            assert w["form"] not in listed, w["form"]
            listed[w["form"]] = t["text"]
    assert set(listed) == {e["form"] for e in gloss["entries"]}
    for e in gloss["entries"]:
        first_text = min(e["by_text"], key=position.__getitem__)
        assert listed[e["form"]] == first_text


def test_lists_are_frequency_ranked_and_counts_add_up(gloss, built):
    for t in built["texts"]:
        words = t["words"]
        assert [w["rank"] for w in words] == list(range(1, len(words) + 1))
        assert [(-w["count"], w["form"]) for w in words] == sorted(
            (-w["count"], w["form"]) for w in words
        )
        assert t["tokens"] == gloss["coverage"][t["text"]]["tokens"]
        assert t["new_forms"] == len(words)
        assert t["new_tokens"] == sum(w["count"] for w in words)
        assert t["known_tokens"] + t["new_tokens"] == t["tokens"]
        seeded = [w for w in words if w["status"] == glossary.SEEDED]
        assert t["glossed_new_forms"] == len(seeded)
        assert t["glossed_new_tokens"] == sum(w["count"] for w in seeded)
        shares = [w["cumulative_share"] for w in words]
        assert shares == sorted(shares)
        if words:
            assert shares[-1] == 1.0


def test_ellesmere_reads_every_text_in_catalogue_order(gloss, built):
    assert [t["text"] for t in built["texts"]] == list(reader.STEMS.values())
    assert built["unplaced_texts"] == []
    gp = built["texts"][0]
    assert gp["known_tokens"] == 0 and gp["new_forms"] == gloss["coverage"]["gp"]["forms"]
    top = gp["words"][0]
    assert (top["form"], top["first_ref"], top["gloss"]) == ("and", "GP.3", "and; if")
    knt = {w["form"]: w for w in built["texts"][1]["words"]}
    assert knt["arcite"]["first_ref"] == "KnT.1031"
    assert "and" not in knt


def test_an_order_missing_a_text_places_it_after_the_rest(gloss, catalogue):
    hg = vocabulary.build(gloss, catalogue, "hengwrt", WORKS, TITLES)
    texts = [t["text"] for t in hg["texts"]]
    assert hg["unplaced_texts"] == ["cy"] and texts[-1] == "cy"
    assert texts[:6] == ["gp", "knt", "mil", "rv", "ck", "wb"]
    assert not hg["texts"][-1]["placed_by_order"]
    assert all(t["placed_by_order"] for t in hg["texts"][:-1])
    # A different order gives different lists over the same forms.
    ell = vocabulary.build(gloss, catalogue, "ellesmere", WORKS, TITLES)
    assert sum(t["new_forms"] for t in hg["texts"]) == sum(t["new_forms"] for t in ell["texts"])
    assert hg["texts"][5]["new_forms"] != ell["texts"][6]["new_forms"]


def test_parson_and_retraction_share_one_text(catalogue):
    seq = vocabulary.text_sequence(catalogue, "ellesmere", {"pars": ("parson", "retraction")})
    assert seq == [{"text": "pars", "works": ["parson", "retraction"], "placed_by_order": True}]


def test_bad_inputs_are_refused(gloss, catalogue):
    with pytest.raises(orders.OrderError, match="unknown order"):
        vocabulary.build(gloss, catalogue, "nonesuch", WORKS, TITLES)
    with pytest.raises(vocabulary.VocabularyError, match="no catalogue works"):
        vocabulary.build(gloss, catalogue, "ellesmere", {"gp": ("general-prologue",)})
    with pytest.raises(vocabulary.VocabularyError, match="unknown work"):
        vocabulary.text_sequence(catalogue, "ellesmere", {"gp": ("nonesuch",)})
    with pytest.raises(vocabulary.VocabularyError, match="in two texts"):
        vocabulary.text_sequence(catalogue, "ellesmere", {"a": ("knight",), "b": ("knight",)})
    with pytest.raises(vocabulary.VocabularyError, match="not in the vocabulary"):
        vocabulary.render_text_page({"order": {"name": "x"}, "texts": []}, "gp")


def test_output_is_deterministic(gloss, catalogue, built):
    again = vocabulary.build(gloss, catalogue, "ellesmere", WORKS, TITLES)
    assert vocabulary.dumps(again) == vocabulary.dumps(built)
    assert json.loads(vocabulary.dumps(built)) == built


def test_tsv_rows_match_the_json(built):
    for t in built["texts"]:
        rows = vocabulary.render_tsv(t).splitlines()
        assert rows[0].split("\t") == list(vocabulary.TSV_COLUMNS)
        assert len(rows) == len(t["words"]) + 1
        for row, w in zip(rows[1:], t["words"], strict=True):
            cells = row.split("\t")
            assert len(cells) == len(vocabulary.TSV_COLUMNS)
            assert cells[1] == w["form"] and int(cells[2]) == w["count"]
            assert cells[5] == (w["gloss"] or "") and cells[7] == w["first_ref"]
            assert float(cells[8]) == w["cumulative_share"]


def test_committed_files_match_a_fresh_build(built):
    assert (OUT / "vocabulary.json").read_text("utf-8") == vocabulary.dumps(built)
    assert (OUT / "index.html").read_text("utf-8") == vocabulary.render_index(built)
    expected = {"vocabulary.json", "index.html"}
    for t in built["texts"]:
        page = vocabulary.render_text_page(built, t["text"])
        assert (OUT / f"{t['text']}.html").read_text("utf-8") == page
        assert (OUT / f"{t['text']}.tsv").read_text("utf-8") == vocabulary.render_tsv(t)
        assert "<script" not in page and "@media print" in page
        expected |= {f"{t['text']}.html", f"{t['text']}.tsv"}
    assert {p.name for p in OUT.iterdir()} == expected


def test_pages_mark_unglossed_forms_and_link_out(built):
    page = vocabulary.render_text_page(built, "rv")
    assert '<td class="f">aleyn</td>' in page and glossary.UNVERIFIED in page
    assert 'href="../glossary/rv.html"' in page and 'href="rv.tsv"' in page
    index = vocabulary.render_index(built)
    assert "Ellesmere" in index and 'href="knt.html"' in index


def test_cli_vocabulary(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(ROOT)
    paths = [str(TEXTS["gp"]), str(TEXTS["mil"])]
    assert main(["vocabulary", *paths, "-o", str(tmp_path)]) == 0
    assert "2 study lists in the ellesmere order" in capsys.readouterr().err
    assert {p.name for p in tmp_path.iterdir()} == {
        "vocabulary.json",
        "index.html",
        "gp.html",
        "gp.tsv",
        "mil.html",
        "mil.tsv",
    }
    assert main(["vocabulary", *paths, "--format", "text", "--top", "1"]) == 0
    out = capsys.readouterr().out
    assert "and x349 GP.3: and; if" in out
    assert main(["vocabulary", *paths, "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["order"]["id"] == "ellesmere"
    assert main(["vocabulary", *paths, "--order", "nonesuch"]) == 2
    assert "unknown order" in capsys.readouterr().err
    stray = tmp_path / "stray.txt"
    stray.write_text("GP.1\tWhan that Aprille\n", "utf-8")
    assert main(["vocabulary", str(stray), "--format", "json"]) == 2
    assert "no catalogue works" in capsys.readouterr().err


def test_readme_figures(built):
    by = {t["text"]: t for t in built["texts"]}
    assert (by["knt"]["tokens"], by["knt"]["known_share"], by["knt"]["new_forms"]) == (
        17437,
        0.7659,
        1994,
    )
    glossed = [t["glossed_new_forms"] for t in built["texts"]]
    assert glossed[:7] == [796, 361, 64, 20, 0, 38, 12]  # gp, knt, mil, rv, ck, ml, wb
    assert sum(glossed) == len(glossary.load_seed())  # every seed form is met somewhere
    assert all(n <= 4 for n in glossed[7:])
    assert all(t["known_share"] > 0.86 for t in built["texts"][2:])
    assert (by["pars"]["new_forms"], by["pars"]["known_share"]) == (17, 0.968)


def test_texts_read_after_the_tales_follow_every_placed_text(catalogue):
    texts = [
        ("mil", parse_corpus(TEXTS["mil"].read_bytes(), TEXTS["mil"].stem)),
        ("gp", parse_corpus(TEXTS["gp"].read_bytes(), TEXTS["gp"].stem)),
        ("tc1", parse_corpus(TC1.read_bytes(), TC1.stem)),
    ]
    g = glossary.build(texts, glossary.load_seed())
    works = {k: WORKS[k] for k in ("mil", "gp")}
    built = vocabulary.build(g, catalogue, "ellesmere", works, after=("tc1",))
    assert [t["text"] for t in built["texts"]] == ["gp", "mil", "tc1"]
    tc1 = built["texts"][2]
    assert tc1["read_after_tales"] and not tc1["placed_by_order"] and tc1["works"] == []
    assert built["read_after_tales"] == ["tc1"] and built["unplaced_texts"] == []
    earlier = {w["form"] for t in built["texts"][:2] for w in t["words"]}
    assert not earlier & {w["form"] for w in tc1["words"]}
    assert "[read after the Tales]" in vocabulary.format_text(built, 1)
    chosen = vocabulary.select(built, ["tc1"])
    assert chosen["read_before"] == ["gp", "mil"] and chosen["texts"] == [tc1]
    assert "(after the Tales)" in vocabulary.render_index(chosen)
    # without after, a list has no after keys at all (the Tales' committed files keep their shape)
    plain = vocabulary.build(g, catalogue, "ellesmere", {**works, "tc1": WORKS["knt"]})
    assert "read_after_tales" not in plain and "read_before" not in plain


def test_after_and_select_refuse_bad_input(catalogue):
    texts = [("gp", parse_corpus(TEXTS["gp"].read_bytes(), TEXTS["gp"].stem))]
    g = glossary.build(texts, glossary.load_seed())
    works = {"gp": WORKS["gp"]}
    with pytest.raises(vocabulary.VocabularyError, match="named twice"):
        vocabulary.build(g, catalogue, "ellesmere", {}, after=("gp", "gp"))
    with pytest.raises(vocabulary.VocabularyError, match="cannot be read after"):
        vocabulary.build(g, catalogue, "ellesmere", works, after=("gp",))
    with pytest.raises(vocabulary.VocabularyError, match="not in the glossary"):
        vocabulary.build(g, catalogue, "ellesmere", works, after=("tc1",))
    built = vocabulary.build(g, catalogue, "ellesmere", works)
    with pytest.raises(vocabulary.VocabularyError, match="not in the vocabulary lists"):
        vocabulary.select(built, ["knt"])
