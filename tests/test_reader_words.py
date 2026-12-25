"""Reader word panel: gloss, part of speech, senses, other lines, rhyme and scansion per word."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from chaucer import glossary, reader, rhyme
from chaucer.corpus import parse_corpus
from chaucer.middle_english import scan_line
from chaucer.middle_english.phonology import WORD_RE

ROOT = Path(__file__).parent.parent
PAGES = ROOT / "corpus" / "reader"
TEXTS = [ROOT / "corpus" / f"{stem}.txt" for stem in reader.STEMS]


@pytest.fixture(scope="module")
def corpus():
    texts = [(reader.STEMS[p.stem], parse_corpus(p.read_bytes(), p.stem)) for p in TEXTS]
    built = glossary.build(texts, glossary.load_seed())
    return texts, built, rhyme.build(texts)


def _words(page: str) -> dict:
    return json.loads(re.search(r"const WORDS = (\{.*?\});\n", page).group(1))


def test_each_word_carries_its_scansion_in_this_line():
    scan = scan_line("The droghte of March hath perced to the rote,")
    assert reader.line_scan_data(scan).split("|") == [
        "ðə~·~A",
        "ˈdrɔxt{ə}~·~V",  # -e elided before "of": silent, one syllable counted
        "ɔv~·~A",
        "martʃ~·~A",
        "haθ~·~A",
        "ˈpɛr.səd~/x~A",  # stress on the first of two syllables
        "toː~·~A",
        "ðə~·~A",
        "ˈrɔː.tə~/x~L",  # -e kept at the line end
    ]
    assert reader.word_scan_field(scan_line("The droghte made").words[1]) == "ˈdrɔx.tə~/x~P"
    assert reader.word_scan_field(scan_line("The droghte hath").words[1]).endswith("~H")
    assert reader.word_scan_field(scan_line("And loved him").words[1]) == "ˈlʊvd~·~A"
    assert reader.word_scan_field(scan_line("He buried him").words[1]) == "ˈbyː.rɪ{ə}d~/x~A"
    # the word marks are exactly the line's syllable pattern
    for line in parse_corpus(TEXTS[0].read_bytes(), TEXTS[0].stem)[:200]:
        s = scan_line(line.text)
        marks = [f.split("~")[1] for f in reader.line_scan_data(s).split("|")]
        assert " ".join(m for m in marks if m) == reader.syllable_pattern(s)


def test_every_line_of_every_page_carries_one_field_per_word():
    for path in TEXTS[:3]:
        page = (PAGES / f"{reader.STEMS[path.stem]}.html").read_text("utf-8")
        lines = parse_corpus(path.read_bytes(), path.stem)
        fields = re.findall(r'<span class="text" data-s="([^"]*)">', page)
        assert len(fields) == len(lines)
        for line, field in zip(lines, fields, strict=True):
            assert len(field.split("|")) == len(WORD_RE.findall(line.text)), line.ref


def test_a_word_with_several_senses_lists_them_all_with_no_part_of_speech(corpus):
    texts, built, index = corpus
    data = reader.page_word_data("gp", texts[0][1], built, index, {"knt": "The Knight's Tale"})
    assert data["gloss"]["dede"] == ["", "", ["deed", "dead"]]
    assert data["gloss"]["heer"] == ["", "", ["hair", "here"]]
    assert data["gloss"]["rote"] == ["", "", ["root", "rote (a stringed instrument)"]]
    assert data["gloss"]["whan"] == ["whan", "conj", ["when"]]
    assert data["gloss"]["and"] == ["and", "conj", ["and", "if"]]
    here, refs, others = data["occ"]["dede"]
    assert (here, refs) == (2, ["GP.659", "GP.742"])
    assert others[0] == ["knt", 6, "KnT.942"]
    assert [o[0] for o in others] == [t for t, _ in texts if t in {o[0] for o in others}]
    assert data["titles"]["knt"] == "The Knight's Tale" and data["titles"]["mil"] == "mil"


def test_a_word_missing_from_the_glossary_has_lines_but_no_gloss(corpus):
    texts, built, index = corpus
    data = reader.page_word_data("gp", texts[0][1], built, index)
    assert "droghte" not in data["gloss"]
    others = [["mil", 1, "MilT.3196"], ["sq", 1, "SqT.118"]]
    assert data["occ"]["droghte"] == [2, ["GP.2", "GP.595"], others]
    forms = {f for line in texts[0][1] for f in glossary.words(line.text)}
    assert set(data["occ"]) == forms
    seeded = {e["form"] for e in built["entries"] if e["status"] == glossary.SEEDED}
    assert set(data["gloss"]) == forms & seeded


def test_other_lines_are_capped_and_rhymes_name_their_partners(corpus):
    texts, built, index = corpus
    data = reader.page_word_data("gp", texts[0][1], built, index)
    count, refs, _ = data["occ"]["and"]
    assert count > reader.HERE_LIMIT + 1 and len(refs) == reader.HERE_LIMIT + 1
    assert data["rhyme"]["GP.1"] == ["sote", [["GP.2", "rote", "ɔtə", "feminine", ""]]]
    assert data["rhyme"]["GP.2"] == ["rote", [["GP.1", "sote", "ɔtə", "feminine", ""]]]
    assert data["evid"]["rote"] == ["rhymes with -e words", 11, 0]
    # every rhyme line of the text is there, and nothing from another text
    pairs = [p for p in index["pairs"] if p["text"] == "gp"]
    assert set(data["rhyme"]) == {p[s]["ref"] for p in pairs for s in "ab"}
    assert reader.page_word_data("gp", texts[0][1], built)["rhyme"] == {}


def test_unglossed_report_lists_every_missing_word_once(corpus):
    _, built, _ = corpus
    report = reader.unglossed_report(built)
    assert (PAGES / "unglossed.tsv").read_text("utf-8") == report
    rows = [r.split("\t") for r in report.splitlines()]
    assert rows[0] == ["form", "tokens", "lines", "texts", "first"]
    forms = [r[0] for r in rows[1:]]
    missing = {e["form"]: e for e in built["entries"] if e["status"] != glossary.SEEDED}
    assert sorted(forms) == sorted(missing) and len(forms) == len(set(forms))
    assert "whan" not in forms and "dede" not in forms
    assert [(-int(r[1]), r[0]) for r in rows[1:]] == sorted((-int(r[1]), r[0]) for r in rows[1:])
    droghte = next(r for r in rows if r[0] == "droghte")
    assert droghte == ["droghte", "4", "4", "gp:2 mil:1 sq:1", "gp:GP.2"]
    for r in rows[1:]:
        assert sum(int(x.split(":")[1]) for x in r[3].split()) == int(r[1])
    index = (PAGES / "index.html").read_text("utf-8")
    cov = built["coverage"]["all"]
    assert f"{cov['forms'] - cov['glossed_forms']} of {cov['forms']} word forms" in index
    assert len(missing) == cov["forms"] - cov["glossed_forms"]
    assert 'href="unglossed.tsv"' in index


def test_pages_embed_the_word_data_and_make_no_network_calls(corpus):
    texts, built, index = corpus
    titles = {reader.STEMS[p.stem]: reader.TITLES[p.stem] for p in TEXTS}
    gp = (PAGES / "gp.html").read_text("utf-8")
    assert _words(gp) == reader.page_word_data("gp", texts[0][1], built, index, titles)
    script = gp.split("<script>", 1)[1]
    for call in ("fetch(", "XMLHttpRequest", "WebSocket", "import(", "sendBeacon", "EventSource"):
        assert call not in script
    assert not re.search(r"https?:", script)
    assert 'id="gloss" role="region" aria-label="Word details" aria-live="polite" hidden' in gp
    assert 'href="unglossed.tsv"' in gp and "arrow keys" in gp
    assert 'const GLOSSARY_HREF = "../glossary/gp.html";' in gp


def test_panel_close_button_keeps_arrow_navigation_on_the_current_word():
    assert 'e.target.closest("#gloss") ? current : null' in reader._SCRIPT


def test_a_page_without_a_glossary_still_shows_scansion(tmp_path):
    lines = parse_corpus(b"X.1\tWhan that Aprille\n", "x")
    page = reader.render_text(lines, "X", "x.txt")
    data = _words(page)
    assert data["gloss"] == {} and data["rhyme"] == {}
    assert data["occ"]["whan"] == [1, ["X.1"], []]
    assert 'data-s="ʍan~·~A|' in page or 'data-s="hwan~·~A|' in page


_NODE = shutil.which("node")


@pytest.mark.skipif(_NODE is None, reason="needs node to run the page's script")
def test_the_page_script_describes_words_from_the_embedded_data(tmp_path):
    gp = (PAGES / "gp.html").read_text("utf-8")
    data = re.search(r"const WORDS = (\{.*?\});\n", gp).group(1)
    body = reader._SCRIPT
    pure = (
        re.search(r"function norm\(s\) \{.*?\n\}", body, re.S).group(0)
        + body[body.index("const FINAL_E") : body.index("function add(")]
    )
    fields = {
        "GP.2": re.search(r'id="GP\.2" lang="enm">.*?data-s="([^"]*)"', gp).group(1).split("|"),
        "GP.659": re.search(r'id="GP\.659" lang="enm">.*?data-s="([^"]*)"', gp).group(1).split("|"),
        "GP.1": re.search(r'id="GP\.1" lang="enm">.*?data-s="([^"]*)"', gp).group(1).split("|"),
    }
    calls = [
        ("droghte", fields["GP.2"][1], "GP.2", False),
        ("dede", fields["GP.659"][-1], "GP.659", True),
        ("Whan", fields["GP.1"][0], "GP.1", False),
        ("sote", fields["GP.1"][-1], "GP.1", True),
    ]
    js = tmp_path / "d.js"
    js.write_text(
        f"const WORDS = {data};\nconst HERE_LIMIT = {reader.HERE_LIMIT};\n{pure}\n"
        f"process.stdout.write(JSON.stringify({json.dumps(calls)}.map("
        "(c) => details(...c))));\n"
        "process.stderr.write(glossLine('dede') + '|' + glossLine('droghte'));",
        "utf-8",
    )
    run = subprocess.run([_NODE, str(js)], capture_output=True, text=True, check=True)
    droghte, dede, whan, sote = json.loads(run.stdout)
    assert not droghte["glossed"] and droghte["senses"] == [] and droghte["pos"] == ""
    assert droghte["ipa"] == "ˈdrɔxt{ə}" and droghte["finalE"].startswith("elided before the vowel")
    assert droghte["here"] == ["GP.595"] and droghte["more"] == 0 and droghte["rhymes"] == []
    assert [e[0] for e in droghte["elsewhere"]] == ["mil", "sq"]
    assert dede["glossed"] and dede["senses"] == ["deed", "dead"] and dede["pos"] == ""
    assert dede["here"] == ["GP.742"] and dede["finalE"].startswith("kept at the line end")
    assert dede["rhymes"][0][1] == "drede" and dede["evidence"][0] == "rhymes with -e words"
    assert dede["stress"] == "2 syllables, lexical stress on the second syllable"
    assert whan["pos"] == "conj" and whan["senses"] == ["when"] and whan["finalE"] == "no final -e"
    assert len(whan["here"]) == 19 and whan["more"] == 0  # 20 lines, this one left out
    assert whan["stress"].startswith("one syllable")
    assert sote["rhymes"] == [["GP.2", "rote", "ɔtə", "feminine", ""]]
    assert sote["evidence"] == ["rhymes with -e words", 2, 0]
    assert run.stderr == "dede: deed; dead|droghte: not yet glossed (needs verification)"
