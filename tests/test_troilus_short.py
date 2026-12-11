"""Troilus Book I and the short poems: extraction, corpus files, lyric form, reports, rhyme index,
glossary and the metrical profile by form."""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest

from chaucer import forms, metrics, reader
from chaucer.cli import main
from chaucer.corpus import LYRIC, CorpusError, dumps, ingest, parse_corpus, rhyme_pairs

ROOT = Path(__file__).parent.parent
TC1 = ROOT / "corpus" / "chaucer_tc1_skeat.txt"
SHORT = ROOT / "corpus" / "chaucer_short_skeat.txt"
OTHER = ROOT / "corpus" / "other"
FORMS = ROOT / "corpus" / "forms"

POEM_LINES = {
    "ABC": 184,
    "Pity": 119,
    "Adam": 7,
    "FormAge": 64,
    "Fort": 79,
    "MercB": 39,
    "Ros": 24,
    "Truth": 28,
    "Gent": 21,
    "Sted": 28,
    "Scog": 49,
    "Buk": 32,
    "Ven": 82,
    "Purse": 26,
    "Prov": 8,
}


def _script():
    spec = importlib.util.spec_from_file_location(
        "extract_skeat_minor", ROOT / "scripts" / "extract_skeat_minor.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


# ------------------------------------------------------------------ the extraction script

TC1_SAMPLE = """TROILUS AND CRISEYDE.

BOOK I.


  1. The double sorwe of Troilus to tellen,
  That was the king Priamus sone of Troye,
  In lovinge, how his aventures fellen
  Fro wo to wele, and after out of Ioye,
  My purpos is, er that I parte fro ye.                                   5
  Thesiphone, thou help me for tendyte
  Thise woful vers, that wepen as I wryte!

                      CANTUS TROILI.

  2. To thee clepe I, thou goddesse of torment,
 'Thou cruel Furie, sorwing ever in peyne;
  Help me, that am the sorwful instrument                                10
  That helpeth lovers, as I can, to pleyne!
  For wel sit it, the sothe for to seyne,
  A woful wight to han a drery fere,
  And, to a sorwful tale, a sory chere.

1. Cl. Cp. tellen; _apparatus at the margin is dropped_.

BOOK II.
"""


def test_extract_tc1_strips_stanza_and_line_numbers(monkeypatch):
    mod = _script()
    monkeypatch.setattr(mod, "TC1_LINES", 14)
    heads, body = mod.extract_tc1(TC1_SAMPLE)
    assert heads == ["# form: rhyme_royal TC1"]
    assert body[0] == ("TC1.1", "The double sorwe of Troilus to tellen,")
    assert body[4] == ("TC1.5", "My purpos is, er that I parte fro ye.")
    assert body[7] == ("TC1.8", "To thee clepe I, thou goddesse of torment,")
    assert body[8] == ("TC1.9", "'Thou cruel Furie, sorwing ever in peyne;")
    assert len(body) == 14


def test_extract_tc1_refuses_a_wrong_count_or_stanza_number(monkeypatch):
    mod = _script()
    monkeypatch.setattr(mod, "TC1_LINES", 14)
    with pytest.raises(mod.ExtractError, match="printed line number"):
        mod.extract_tc1(TC1_SAMPLE.replace("instrument                                10", "x  11"))
    with pytest.raises(mod.ExtractError, match="should open stanza 2"):
        mod.extract_tc1(TC1_SAMPLE.replace("  2. To thee", "  3. To thee"))
    monkeypatch.setattr(mod, "TC1_LINES", 15)
    with pytest.raises(mod.ExtractError, match="has 14 lines"):
        mod.extract_tc1(TC1_SAMPLE)


def test_extract_short_skips_french_headings_and_apparatus(monkeypatch):
    mod = _script()
    sample = "\n" * 5 + (
        "XX. Proverbs.\n\n        PROVERBE OF CHAUCER.\n\n                  I.\n\n"
        "  <<\n  What shul thise clothes many-fold,\n    Lo! this hote somers day?--\n"
        "      >>\n      Il n'est confort que tant de biens me face,\n"
        "  After greet heet cometh cold;\n    No man caste his pilche away.\n\n"
        "  Of al this world the wyde compas                      5\n"
        "    Hit wol not in myn armes tweyne.--\n  Who-so mochel wol embrace\n"
        "    Litel therof he shal distreyne.\n\n1. Ad. thees; F. Ha. these.\n\n"
        "       *       *       *       *       *\n"
    )
    monkeypatch.setattr(mod, "MINOR_START", 0)
    monkeypatch.setattr(mod, "POEMS", (mod.POEMS[-1],))
    heads, body = mod.extract_short(sample)
    assert heads == [
        "# form: lyric Prov",
        "# stanza: Prov.1 abab 4444",
        "# stanza: Prov.5 abab 4444",
    ]
    assert [t for _, t in body][:2] == [
        "What shul thise clothes many-fold,",
        "Lo! this hote somers day?--",
    ]
    assert body[-1] == ("Prov.8", "Litel therof he shal distreyne.")


# ------------------------------------------------------------------ corpus files


def test_tc1_corpus_is_book_one_in_rhyme_royal():
    data = TC1.read_bytes()
    lines = parse_corpus(data, TC1.stem)
    assert len(lines) == 1092
    assert lines[0].ref == "TC1.1" and lines[-1].ref == "TC1.1092"
    assert {ln.form for ln in lines} == {"rhyme_royal"}
    assert lines[-1].stanza == 156 and lines[-1].stanza_line == 7
    head = data.decode("utf-8")
    assert "Project Gutenberg #44833" in head
    assert "3051e00cdc29e65b86d74acd5df8377dc95386b6" in head
    assert "ea60074b88d020d275ed29476af36c0b9b9a0eebba6d2abde95f7c41208d6620" in head
    # Skeat's stanza numbers and line numbers are gone; the CANTUS TROILI heading too
    assert not any(ln.text[:1].isdigit() for ln in lines)
    assert "CANTUS" not in head.split("# Format", 1)[1]


def test_short_poems_corpus_parts_and_forms():
    data = SHORT.read_bytes()
    lines = parse_corpus(data, SHORT.stem)
    counts: dict[str, int] = {}
    for ln in lines:
        counts[ln.ref.split(".")[0]] = counts.get(ln.ref.split(".")[0], 0) + 1
    assert counts == POEM_LINES and len(lines) == 790
    form = {ln.ref.split(".")[0]: ln.form for ln in lines}
    assert {p for p, f in form.items() if f == "rhyme_royal"} == {
        "Pity",
        "Adam",
        "Truth",
        "Gent",
        "Sted",
        "Scog",
    }
    assert {p for p, f in form.items() if f == "monk_stanza"} == {"ABC", "FormAge", "Ros", "Buk"}
    assert {p for p, f in form.items() if f == LYRIC} == {"Fort", "MercB", "Ven", "Purse", "Prov"}
    by_ref = {ln.ref: ln for ln in lines}
    # Fortune's envoy, Venus's envoy and Purse's envoy are their own stanzas
    assert by_ref["Fort.73"].scheme == "ababbab" and by_ref["Fort.79"].stanza_line == 7
    assert by_ref["Ven.82"].scheme == "aabaabbaab" and by_ref["Ven.82"].stanza == 10
    assert by_ref["Purse.26"].scheme == "aabba"
    assert by_ref["MercB.13"].scheme == "abbabababbabb"
    # the Proverbs are tetrameter
    assert {by_ref[f"Prov.{n}"].feet for n in range(1, 9)} == {4}
    assert by_ref["ABC.1"].text == "Almighty and al merciable quene,"
    assert "Il n'est confort" not in data.decode("utf-8")  # the French originals are left out
    head = data.decode("utf-8")
    assert "Project Gutenberg #43089" in head
    assert "e53a707b645977b90d1cb95da3c11a8cfda1f98d" in head


def test_lyric_form_declares_mixed_stanzas_and_checks_them():
    text = "# form: lyric P\n# stanza: P.1 abab 5555\n# stanza: P.5 aab 554\n" + "".join(
        f"P.{n}\tline {n}\n" for n in range(1, 8)
    )
    lines = parse_corpus(text.encode(), "t")
    assert [(ln.stanza, ln.stanza_line, ln.feet) for ln in lines][-3:] == [
        (2, 1, 5),
        (2, 2, 5),
        (2, 3, 4),
    ]
    pairs = {(a.ref, b.ref) for a, b in rhyme_pairs(lines)}
    assert ("P.1", "P.3") in pairs and ("P.5", "P.6") in pairs
    report = ingest(text.encode(), "t.txt", "t")
    assert report["lines"][-1]["feet"] == 4 and report["lines"][-1]["form"] == LYRIC
    with pytest.raises(CorpusError, match="last stanza"):
        parse_corpus(text.replace("P.7\tline 7\n", "").encode(), "t")
    with pytest.raises(CorpusError, match=r"opens at 'P\.1' with no stanza"):
        parse_corpus(text.replace("# stanza: P.1 abab 5555\n", "").encode(), "t")


@pytest.mark.parametrize("path", [TC1, SHORT])
def test_committed_reports_match_a_fresh_ingest(path):
    report_path = path.with_name(f"{path.stem}.report.json")
    assert report_path.read_text("utf-8") == dumps(ingest(path.read_bytes(), path.name, path.stem))


def test_the_tales_defaults_do_not_read_the_other_texts():
    assert set(reader.OTHER_STEMS).isdisjoint(reader.STEMS)
    assert reader.SHORT_NAMES["chaucer_tc1_skeat"] == "tc1"
    assert len(reader.STEMS) == 25


# ------------------------------------------------------------------ rhyme index and glossary


def test_committed_rhyme_index_and_glossary_match_a_fresh_build(tmp_path):
    paths = [str(TC1), str(SHORT)]
    assert main(["rhyme-index", *paths, "-o", str(tmp_path / "rhyme")]) == 0
    for name in ("rhyme_index.json", "index.html"):
        fresh = (tmp_path / "rhyme" / name).read_text("utf-8")
        assert (OTHER / "rhyme" / name).read_text("utf-8") == fresh
    assert "texts of Skeat's Chaucer," in fresh
    assert main(["glossary", *paths, "-o", str(tmp_path / "glossary")]) == 0
    for name in ("glossary.json", "tc1.html", "short.html"):
        fresh = (tmp_path / "glossary" / name).read_text("utf-8")
        assert (OTHER / "glossary" / name).read_text("utf-8") == fresh
    index = json.loads((OTHER / "rhyme" / "rhyme_index.json").read_text("utf-8"))
    assert index["texts"] == ["tc1", "short"]


# ------------------------------------------------------------------ the profile by form


def _texts():
    out = []
    for stem in [*reader.STEMS, *reader.OTHER_STEMS]:
        path = ROOT / "corpus" / f"{stem}.txt"
        data = path.read_bytes()
        report = json.loads(path.with_name(f"{stem}.report.json").read_text("utf-8"))
        out.append((reader.SHORT_NAMES[stem], parse_corpus(data, stem), report, data))
    return out


@pytest.fixture(scope="module")
def profile():
    return forms.build(_texts())


def test_groups_partition_every_verse_line(profile):
    texts = _texts()
    assert profile["corpus"]["verse_lines"] == sum(len(lines) for _, lines, _, _ in texts)
    by = profile["by_group"]
    assert by["troilus:rhyme_royal"]["verse_lines"] == 1092
    short = sum(v for k, v in POEM_LINES.items())
    assert sum(by[g]["verse_lines"] for g in profile["groups"] if g.startswith("short:")) == short
    tales = sum(len(lines) for tid, lines, _, _ in texts if tid not in ("tc1", "short"))
    assert sum(by[g]["verse_lines"] for g in profile["groups"] if g.startswith("tales:")) == tales
    assert profile["groups"][0] == forms.BASELINE == profile["baseline"]


def test_difference_from_the_couplets(profile):
    base = profile["by_group"][forms.BASELINE]["metrics"]
    for gid in profile["groups"]:
        g = profile["by_group"][gid]
        for key in metrics.KEYS:
            v, b = g["metrics"][key]["value"], base[key]["value"]
            want = None if v is None or b is None else round(v - b, 4)
            assert g["vs_couplets"][key]["minus_couplets"] == want
        assert g["vs_couplets"]["regular"]["intervals_overlap"] is not None
    # the couplets overlap themselves
    base_vs = profile["by_group"][forms.BASELINE]["vs_couplets"]
    assert all(base_vs[k].get("intervals_overlap") in (True, None) for k in metrics.KEYS)
    tc = profile["by_group"]["troilus:rhyme_royal"]["metrics"]
    assert tc["regular"]["count"] == 910  # the committed report's passing lines


def test_group_counts_equal_the_texts_counts(profile):
    # the Troilus group is exactly the text's own profile
    tid, lines, report, data = next(t for t in _texts() if t[0] == "tc1")
    alone = metrics.build([(tid, lines, report, data)])
    group = profile["by_group"]["troilus:rhyme_royal"]["metrics"]
    assert group == alone["by_text"]["tc1"]["metrics"]


def test_build_groups_refuses_bad_input():
    texts = [t for t in _texts() if t[0] in ("gp", "tc1")]
    with pytest.raises(metrics.MetricsError, match="not in the order"):
        metrics.build_groups(texts, forms.group_of, ["tales:heroic_couplet"], [])
    with pytest.raises(metrics.MetricsError, match="no lines"):
        metrics.build_groups(texts, forms.group_of, [*forms.ORDER], [])
    with pytest.raises(metrics.MetricsError, match="falls in groups"):
        metrics.build_groups(
            texts,
            lambda tid, ln: f"x:{ln.ref.endswith('1')}",
            ["x:True", "x:False"],
            [],
        )
    tid, lines, report, data = texts[1]
    with pytest.raises(metrics.MetricsError, match="stale"):
        metrics.build_groups(
            [(tid, lines, report, data + b"\n")], forms.group_of, ["troilus:rhyme_royal"], []
        )
    with pytest.raises(forms.FormsError, match="baseline"):
        forms.build([texts[1]])


def test_committed_forms_files_match_a_fresh_build(profile):
    assert (FORMS / "forms_profile.json").read_text("utf-8") == forms.dumps(profile)
    assert (FORMS / "report.md").read_text("utf-8") == forms.render_markdown(profile)
    page = forms.render(profile)
    assert (FORMS / "index.html").read_text("utf-8") == page
    assert "<script" not in page and "Difference from the Tales' couplets" in page
    assert forms.dumps(forms.build(_texts())) == forms.dumps(profile)  # deterministic


def test_cli_compare_forms(tmp_path, capsys):
    assert main(["compare-forms", "-o", str(tmp_path)]) == 0
    assert "9 groups" in capsys.readouterr().err
    for name in ("forms_profile.json", "report.md", "index.html"):
        assert (tmp_path / name).read_text("utf-8") == (FORMS / name).read_text("utf-8")
    assert main(["compare-forms", "--format", "text"]) == 0
    assert capsys.readouterr().out == (FORMS / "report.md").read_text("utf-8")
    assert main(["compare-forms", str(TC1)]) == 2
    assert "baseline" in capsys.readouterr().err


# ------------------------------------------------------------------ pronunciation and vocabulary


def test_committed_ipa_files_match_a_fresh_build(tmp_path):
    from chaucer import pronunciation as pron
    from chaucer.corpus import parse_prose

    assert main(["pronounce", str(TC1), str(SHORT), "-o", str(tmp_path)]) == 0
    names = {p.name for p in tmp_path.iterdir()}
    assert names == {
        "tc1.tsv",
        "short.tsv",
        "conflicts.tsv",
        "pronunciation_report.json",
        "report.md",
    }
    assert {p.name for p in (OTHER / "ipa").iterdir()} == names
    for name in names:
        assert (OTHER / "ipa" / name).read_text("utf-8") == (tmp_path / name).read_text("utf-8")
    report = json.loads((OTHER / "ipa" / "pronunciation_report.json").read_text("utf-8"))
    assert report["schema"] == pron.SCHEMA and report["texts"] == ["tc1", "short"]
    for path, tid in ((TC1, "tc1"), (SHORT, "short")):
        data = path.read_bytes()
        t = report["by_text"][tid]
        assert t["lines"] == len(parse_corpus(data, path.stem)) + len(parse_prose(data, path.stem))
        assert t["prose_lines"] == 0
        # the metre column is the scansion report's verdict
        summary = json.loads(path.with_name(f"{path.stem}.report.json").read_text("utf-8"))
        assert t["metre_fail"] == summary["summary"]["failed"]


def test_rhyme_conflicts_are_the_other_rhyme_index_unmatched_pairs():
    # rhyme_vs_vowel_rules is read from the same rhyme royal and lyric stanza pairs as the
    # Troilus / short-poem rhyme index: its pairs are the index's no_ipa_rhyme pairs, less those
    # the rhyme_stress rule settles (each with a moved stress on one of its lines)
    from chaucer import pronunciation as pron

    index = json.loads((OTHER / "rhyme" / "rhyme_index.json").read_text("utf-8"))
    unmatched = {
        (p["a"]["ref"], p["b"]["ref"]) for p in index["pairs"] if p["kind"] == "no_ipa_rhyme"
    }
    conflicts: dict = {}
    moved: dict = {}
    for path in (TC1, SHORT):
        found, rule = pron.rhyme_analysis(parse_corpus(path.read_bytes(), path.stem))
        conflicts.update(found)
        moved.update(rule)
    listed = {
        tuple(re.findall(r"(\S+) \S+ /[^/]+/", detail))
        for details in conflicts.values()
        for _, detail in details
    }
    assert unmatched and listed <= unmatched
    assert all(a in moved or b in moved for a, b in unmatched - listed)
    rows = (OTHER / "ipa" / "conflicts.tsv").read_text("utf-8").splitlines()[1:]
    flagged = {r.split("\t")[1] for r in rows if r.split("\t")[2] == "rhyme_vs_vowel_rules"}
    assert flagged == {ref for pair in listed for ref in pair}


def test_committed_vocabulary_files_match_a_fresh_build(tmp_path):
    assert main(["vocabulary", str(TC1), str(SHORT), "-o", str(tmp_path)]) == 0
    names = {p.name for p in tmp_path.iterdir()}
    assert names == {
        "vocabulary.json",
        "index.html",
        "tc1.html",
        "tc1.tsv",
        "short.html",
        "short.tsv",
    }
    assert {p.name for p in (OTHER / "vocabulary").iterdir()} == names
    for name in names:
        fresh = (tmp_path / name).read_text("utf-8")
        assert (OTHER / "vocabulary" / name).read_text("utf-8") == fresh


def test_other_vocabulary_is_counted_after_the_tales_in_ellesmere_order():
    vocab = json.loads((OTHER / "vocabulary" / "vocabulary.json").read_text("utf-8"))
    tales = json.loads((ROOT / "corpus" / "vocabulary" / "vocabulary.json").read_text("utf-8"))
    assert vocab["order"]["id"] == tales["order"]["id"] == "ellesmere"
    assert vocab["read_before"] == [t["text"] for t in tales["texts"]]
    assert vocab["read_after_tales"] == ["tc1", "short"]
    tc1, short = vocab["texts"]
    assert (tc1["text"], tc1["position"], short["text"], short["position"]) == (
        "tc1",
        26,
        "short",
        27,
    )
    seen = {w["form"] for t in tales["texts"] for w in t["words"]}
    tc1_forms = {w["form"] for w in tc1["words"]}
    short_forms = {w["form"] for w in short["words"]}
    assert tc1_forms and short_forms
    assert not tc1_forms & seen and not short_forms & (seen | tc1_forms)
    # every form of the texts is either known from earlier texts or listed as new
    gloss = json.loads((OTHER / "glossary" / "glossary.json").read_text("utf-8"))
    for t, forms_new, known in ((tc1, tc1_forms, seen), (short, short_forms, seen | tc1_forms)):
        used = {e["form"] for e in gloss["entries"] if e["by_text"].get(t["text"])}
        assert used == forms_new | (used & known)
        assert t["tokens"] == sum(e["by_text"].get(t["text"], 0) for e in gloss["entries"])
    page = (OTHER / "vocabulary" / "index.html").read_text("utf-8")
    assert "read after the Tales, in this sequence: Troilus and Criseyde, Book I, then" in page
    assert "the 25 Canterbury Tales texts in this order" in page
    tc1_page = (OTHER / "vocabulary" / "tc1.html").read_text("utf-8")
    assert "after the Canterbury Tales in the Ellesmere" in tc1_page
    assert 'href="../glossary/tc1.html"' in tc1_page
    assert "and Troilus and Criseyde, Book I" in (OTHER / "vocabulary" / "short.html").read_text(
        "utf-8"
    )


def test_other_reader_pages_link_their_study_list_and_ipa_table():
    pages = reader.build_pages([TC1, SHORT])
    for name in ("tc1", "short"):
        assert f'href="../vocabulary/{name}.html">Vocabulary study list' in pages[f"{name}.html"]
        assert f'href="../ipa/{name}.tsv">IPA table' in pages[f"{name}.html"]


def test_vocabulary_reads_an_explicitly_given_tales_file_from_where_it_was_given(tmp_path):
    from chaucer.cli import _vocabulary

    gp = (ROOT / "corpus" / "chaucer_gp_skeat.txt").read_text("utf-8")
    edited = tmp_path / "chaucer_gp_skeat.txt"
    edited.write_text(gp.replace("Whan that Aprille", "Whan that Zqxvle", 1), "utf-8")
    vocab = _vocabulary([str(edited), str(TC1)], None, "ellesmere")
    by_text = {t["text"]: t for t in vocab["texts"]}
    assert set(by_text) == {"gp", "tc1"}
    assert "zqxvle" in {w["form"] for w in by_text["gp"]["words"]}
    with pytest.raises(OSError):
        _vocabulary([str(tmp_path / "x" / "chaucer_gp_skeat.txt"), str(TC1)], None, "ellesmere")
