"""Glossary: seed parsing, every corpus form covered, no guessed glosses, pages, reader, CLI."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from chaucer import glossary, reader
from chaucer.cli import main
from chaucer.corpus import parse_corpus
from chaucer.middle_english.phonology import WORD_RE, normalize

ROOT = Path(__file__).parent.parent
TEXTS = {short: ROOT / "corpus" / f"{stem}.txt" for stem, short in reader.STEMS.items()}
OUT = ROOT / "corpus" / "glossary"


def _texts():
    return [(k, parse_corpus(p.read_bytes(), p.stem)) for k, p in TEXTS.items()]


@pytest.fixture(scope="module")
def built():
    return glossary.build(_texts(), glossary.load_seed())


def test_every_corpus_form_has_an_entry_with_its_lines(built):
    forms = {e["form"]: e for e in built["entries"]}
    for text_id, lines in _texts():
        for line in lines:
            for w in WORD_RE.findall(line.text):
                occ = {"text": text_id, "ref": line.ref}
                assert occ in forms[normalize(w)]["occurrences"]
    assert sum(e["count"] for e in built["entries"]) == built["coverage"]["all"]["tokens"]


def test_only_seeded_forms_carry_a_gloss(built):
    seed = glossary.load_seed()
    for e in built["entries"]:
        if e["form"] in seed:
            assert e["status"] == glossary.SEEDED and e["gloss"] == seed[e["form"]].gloss
        else:
            assert e["status"] == glossary.UNVERIFIED
            assert e["gloss"] is None and e["lemma"] is None and e["pos"] is None
    assert built["unused_seed_forms"] == []  # every seeded form occurs in the corpus


def test_coverage_is_reported_by_form_and_token(built):
    cov = built["coverage"]
    assert cov["all"]["glossed_forms"] == len(glossary.load_seed())
    for c in cov.values():
        assert 0 < c["glossed_tokens"] <= c["tokens"] and 0 < c["glossed_forms"] <= c["forms"]
        assert c["token_share"] == round(c["glossed_tokens"] / c["tokens"], 4)
    assert cov["all"]["token_share"] > 0.7  # function words and common vocabulary


@pytest.mark.parametrize(
    ("form", "senses"),
    [
        ("dede", ["deed", "dead"]),  # KnT.942 "dede bodyes"
        ("heer", ["hair", "here"]),  # KnT.1643 "heer cometh my mortel enemy"
        ("hole", ["whole", "hole"]),  # MilT.3440 "An hole he fond"
        ("rote", ["root", "instrument"]),  # GP.236 "pleyen on a rote"
    ],
)
def test_homographs_list_every_attested_sense_without_a_single_lemma(built, form, senses):
    entry = glossary.lookup(built, form)
    assert all(s in entry["gloss"] for s in senses)
    assert entry["lemma"] is None and entry["pos"] is None


def test_duplicate_text_ids_are_refused():
    lines = _texts()[0][1]
    with pytest.raises(glossary.GlossaryError, match="same text id"):
        glossary.build([("gp", lines), ("gp", lines)], glossary.load_seed())
    with pytest.raises(glossary.GlossaryError, match="reserved"):
        glossary.build([("all", lines), ("gp", lines)], glossary.load_seed())


def test_glossary_page_links_to_its_reader_page_url_encoded(built):
    page = glossary.render_text_glossary(built, "gp", "x")
    assert 'href="../reader/gp.html"' in page
    odd = {**built, "coverage": {**built["coverage"], "a#b": built["coverage"]["gp"]}}
    assert 'href="../reader/a%23b.html"' in glossary.render_text_glossary(odd, "a#b", "x")


def test_lookup_normalises_spelling(built):
    assert glossary.lookup(built, "WHAN")["gloss"] == "when"
    assert glossary.lookup(built, "droghte")["status"] == glossary.UNVERIFIED
    assert glossary.lookup(built, "telephone") is None
    assert glossary.describe(glossary.lookup(built, "eek")) == "eek (adv): also"


@pytest.mark.parametrize(
    ("row", "message"),
    [
        ("a\ta\tdet", "4 or 5 tab-separated"),
        ("a\ta\tdet\ta, an\t\tx", "4 or 5 tab-separated"),
        ("Whan\twhan\tconj\twhen", "normalised"),
        ("whan\twhan\tverbish\twhen", "part of speech"),
        ("whan\twhan\tconj\t", "no gloss"),
        ("whan\twhan\tconj\twhen\nwhan\twhan\tconj\twhen", "twice"),
    ],
)
def test_malformed_seed_rows_are_refused(row, message):
    with pytest.raises(glossary.GlossaryError, match=message):
        glossary.parse_seed(row)


def test_committed_glossary_files_match_a_fresh_build(built):
    assert (OUT / "glossary.json").read_text("utf-8") == glossary.dumps(built)
    assert json.loads((OUT / "glossary.json").read_text("utf-8")) == built
    for text_id, path in TEXTS.items():
        page = glossary.render_text_glossary(built, text_id, reader.TITLES[path.stem])
        assert (OUT / f"{text_id}.html").read_text("utf-8") == page
        assert "<script" not in page and "@media print" in page


def test_printable_page_lists_unglossed_forms_as_needing_verification(built):
    page = (OUT / "gp.html").read_text("utf-8")
    assert re.search(r'<td class="f">droghte</td>.*?needs verification.*?GP\.2', page)
    assert '<td class="f">whan</td><td>whan</td><td>conj</td><td>when</td>' in page


def test_reader_pages_carry_the_glosses_and_wrap_every_word(built):
    page = (ROOT / "corpus" / "reader" / "gp.html").read_text("utf-8")
    data = re.search(r"const WORDS = (\{.*?\});\n", page).group(1)
    shown = json.loads(data)["gloss"]
    assert shown["whan"] == ["whan", "conj", ["when"]] and "droghte" not in shown
    words = sum(len(WORD_RE.findall(line.text)) for line in _texts()[0][1])
    assert page.count('<span class="w">') == words
    assert 'href="../glossary/gp.html"' in page


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node to run the page's script")
def test_page_normalisation_matches_python(tmp_path):
    raw = sorted({w for _, lines in _texts() for line in lines for w in WORD_RE.findall(line.text)})
    raw += ["Ȝeer", "þat", "Æther", "Noë"]
    script = re.search(r"function norm\(s\) \{.*?\n\}", reader._SCRIPT, re.S).group(0)
    js = tmp_path / "n.js"
    js.write_text(
        script + f"\nprocess.stdout.write(JSON.stringify({json.dumps(raw)}.map(norm)));", "utf-8"
    )
    out = subprocess.run(["node", str(js)], capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == [normalize(w) for w in raw]


def test_cli_glossary_and_gloss(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(ROOT)
    assert main(["glossary", str(TEXTS["mil"]), "-o", str(tmp_path)]) == 0
    assert "tokens" in capsys.readouterr().err
    assert (tmp_path / "mil.html").exists() and (tmp_path / "glossary.json").exists()
    assert main(["gloss", "Whan", "droghte"]) == 0
    out = capsys.readouterr().out
    assert "whan (conj): when" in out and "droghte: not yet glossed (needs verification)" in out
    assert main(["gloss", "whan", "--format", "json"]) == 0
    assert [e["form"] for e in json.loads(capsys.readouterr().out)] == ["whan"]
    assert main(["gloss", "whan", "droghte", "--format", "json"]) == 0
    assert [e["form"] for e in json.loads(capsys.readouterr().out)] == ["whan", "droghte"]
    assert main(["gloss", "telephone"]) == 1
    bad = tmp_path / "seed.tsv"
    bad.write_text("Whan\twhan\tconj\twhen\n", "utf-8")
    assert main(["glossary", "--seed", str(bad), "-o", str(tmp_path)]) == 2


def test_literal_gloss_preserves_senses_and_strips_prose_notes(built):
    assert glossary.literal_gloss(glossary.lookup(built, "droghte")) is None
    assert glossary.literal_gloss(glossary.lookup(built, "arcite")) == "Arcite"
    assert glossary.literal_gloss(glossary.lookup(built, "emelye")) == "Emily"
    assert glossary.literal_gloss(glossary.lookup(built, "caunterbury")) == "Canterbury"
    assert glossary.literal_gloss(glossary.lookup(built, "dede")) == "deed/dead"
    assert glossary.literal_gloss(glossary.lookup(built, "reed")) == "red/counsel"
    assert glossary.literal_gloss(glossary.lookup(built, "bere")) == "bear/bear (the animal)/bier"
    assert glossary.literal_gloss(glossary.lookup(built, "thou")) == "thou (you, singular)"
    assert glossary.literal_gloss(glossary.lookup(built, "art")) == "art (are, with thou)/art"
    assert glossary.literal_gloss(glossary.lookup(built, "nones")) == "(for the) nonce"
    lit = glossary.literal_gloss_map(built)
    assert "droghte" not in lit
    assert len(lit) == len(glossary.load_seed())
    assert all(v and ";" not in v and v.count("(") == v.count(")") for v in lit.values())
