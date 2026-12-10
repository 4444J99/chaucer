"""Hengwrt against Ellesmere: transcriptions, variant units, corpus reading, scansion and rhyme."""

import json
import re
from pathlib import Path

import pytest

from chaucer import collation as c
from chaucer import reader
from chaucer.cli import main
from chaucer.corpus import parse_corpus

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "corpus" / "chaucer_gp_skeat.txt"
COMMITTED = ROOT / "corpus" / "collation" / "gp_hengwrt_ellesmere.json"
COMMITTED_TEXT = ROOT / "corpus" / "collation" / "gp_hengwrt_ellesmere.txt"


@pytest.fixture(scope="module")
def lines():
    return parse_corpus(CORPUS.read_bytes(), CORPUS.stem)


@pytest.fixture(scope="module")
def report(lines):
    return c.build(lines)


def _units(report, ref):
    return [u for u in report["units"] if u["ref"] == ref]


def _row(report, ref):
    return next(r for r in report["lines"] if r["ref"] == ref)


# --- the transcriptions ---------------------------------------------------------------------


def test_each_witness_accounts_for_every_corpus_line(lines):
    refs = {line.ref for line in lines}
    for sig in c.SIGLA:
        w = c.load_witness(sig)
        assert len(w.lines) == 858
        assert set(w.lines) | set(w.omitted) == refs
    e, hg = c.load_witness(c.E), c.load_witness(c.HG)
    # the Friar's couplet is Hengwrt's alone; Hengwrt lacks the Summoner's Latin couplet
    assert set(e.omitted) == {"GP.252b", "GP.252c"}
    assert set(hg.omitted) == {"GP.637", "GP.638"}


def test_transcriptions_agree_with_every_reading_skeat_assigns_to_e_or_hengwrt():
    """Skeat's textual footnotes (variants.json) name E and Hn readings; the transcriptions,
    made independently from Furnivall's prints, must contain every one of them."""
    data = json.loads((ROOT / "src" / "chaucer" / "data" / "variants.json").read_text("utf-8"))
    witnesses = {"E": c.load_witness(c.E), "Hn": c.load_witness(c.HG)}
    checked = omissions = 0
    for entry in data["entries"]:
        for reading in entry["readings"]:
            for sig in reading["witnesses"]:
                if sig not in witnesses:
                    continue
                words = c.tokens(witnesses[sig].lines[entry["ref"]])
                phrase = reading["text"].split()
                n = len(phrase)
                found = any(
                    c.same_form(words[i : i + n], phrase) for i in range(len(words) - n + 1)
                )
                if reading["kind"] == "omission":
                    assert not found, (entry["ref"], sig, "om.", reading["text"])
                    omissions += 1
                else:
                    assert found, (entry["ref"], sig, reading["text"])
                    checked += 1
    assert checked == 42
    assert omissions == 2


def test_witness_files_record_source_licence_and_checksum():
    for sig, name in c.FILES.items():
        text = (ROOT / "src" / "chaucer" / "data" / "witnesses" / name).read_text("utf-8")
        head = "\n".join(row for row in text.splitlines() if row.startswith("#"))
        assert "Furnivall" in head and "1868" in head and "public domain" in head
        for scan in c.SOURCES[sig]["scans"]:
            assert scan["sha256"] in head
            assert re.fullmatch(r"[0-9a-f]{64}", scan["sha256"])


def test_parse_witness_rejects_malformed_files():
    with pytest.raises(c.CollationError, match=r"expected GP\.n"):
        c.parse_witness("A.1\tWhan that\n", "E")
    with pytest.raises(c.CollationError, match="twice"):
        c.parse_witness("GP.1\ta\nGP.1\tb\n", "E")
    with pytest.raises(c.CollationError, match="both present and omitted"):
        c.parse_witness("GP.1\ta\n@omitted\tGP.1\tgap\n", "E")
    with pytest.raises(c.CollationError, match="unknown lines"):
        c.parse_witness("GP.1\ta\n@note\tGP.2\tsomething\n", "E")
    with pytest.raises(c.CollationError, match="needs a ref"):
        c.parse_witness("@omitted\tGP.1\n", "E")
    with pytest.raises(c.CollationError, match="unknown witness"):
        c.load_witness("Cp")
    w = c.parse_witness("# comment\n\nGP.1\tWhan / that [x]\n@note\tGP.1\tok\n", "E")
    assert w.lines == {"GP.1": "Whan / that [x]"} and w.notes == {"GP.1": "ok"}


# --- words and spelling ---------------------------------------------------------------------


def test_tokens_drop_virgules_and_editorial_supplies():
    assert c.tokens("Hath in the Ram / his half[e] cours yronne") == [
        "Hath", "in", "the", "Ram", "his", "half", "cours", "yronne",
    ]  # fmt: skip
    assert c.tokens("That he [ne] knew & y-falle") == ["That", "he", "knew", "and", "y-falle"]


@pytest.mark.parametrize(
    ("a", "b"),
    [
        ("hise", "his"),
        ("weere", "were"),
        ("toun", "town"),
        ("nought", "noght"),
        ("plesaunt", "plesant"),
        ("resoun", "reson"),
        ("tellen", "telle"),
        ("ycome", "come"),
        ("parfit", "perfit"),
        ("hand", "hond"),
        ("atte", "at the"),
        ("Aprille", "Auerylle"),
        ("fful", "ful"),
        ("þat", "that"),
    ],
)
def test_same_word_by_rule_or_listed_pair(a, b):
    assert c.same_word(a, b) and c.same_word(b, a)


@pytest.mark.parametrize(
    ("a", "b"), [("was", "were"), ("man", "men"), ("in", "is"), ("gowne", "coote"), ("of", "on")]
)
def test_different_words_stay_different(a, b):
    assert not c.same_word(a, b)


def test_word_division_is_an_accidental():
    assert c.same_form(["with", "outen"], ["withouten"])
    assert c.same_form(["Eek", "therto"], ["Eke", "ther", "to"])
    assert not c.collate_line("x", "In loue dayes / ther koude", "In louedayes / ther koude")


def test_every_listed_judgement_changes_the_collation():
    """No dead entries: each pair in SAME_WORD and GRAMMATICAL_PAIRS is needed by some line."""
    e, hg = c.load_witness(c.E), c.load_witness(c.HG)
    both = [r for r in e.lines if r in hg.lines]

    def signature():
        return [
            [(u.kind, u.e, u.hg) for u in c.collate_line(r, e.lines[r], hg.lines[r])] for r in both
        ]

    base = signature()
    for table in (c.SAME_WORD, c.GRAMMATICAL_PAIRS):
        for key in list(table):
            value = table.pop(key)
            try:
                assert signature() != base, key
            finally:
                table[key] = value


def test_respell_puts_manuscript_letters_into_the_transcribers():
    assert c.respell("euere") == "evere"
    assert c.respell("seruice") == "service"
    assert c.respell("vp") == "up"
    assert c.respell("Iuge") == "Juge"
    assert c.respell("I") == "I"
    assert c.respell("þat") == "that"
    assert c.respell("fful") == "ful"
    assert c.respell("y-clepyd") == "yclepyd"


# --- the collation --------------------------------------------------------------------------


def test_summary_counts(report):
    s = report["summary"]
    assert (s["lines"], s[c.E], s[c.HG]) == (860, 858, 858)
    assert s["lines_with_variants"] == 108
    assert s["units"] == 115
    assert s["by_kind"] == {
        "lexical": 39,
        "grammatical": 40,
        "addition": 24,
        "word_order": 8,
        "line": 4,
    }
    assert s["corpus_agrees"] == {"E": 70, "Hg": 40, "neither": 5}
    assert len(s["metre_differs"]) == 25
    assert s["rhyme_differs"] == ["GP.850", "GP.858"]
    assert sum(s["by_kind"].values()) == s["units"] == len(report["units"])


def test_units_of_each_kind(report):
    (u,) = _units(report, "GP.612")[1:]
    assert (u["kind"], u["E"], u["Hg"], u["corpus_agrees"]) == ("lexical", "gowne", "coote", "Hg")
    (u,) = _units(report, "GP.82")
    assert (u["kind"], u["E"], u["Hg"]) == ("word_order", "of Age he was", "he was of age")
    (u,) = _units(report, "GP.49")
    assert (u["kind"], u["E"], u["Hg"], u["corpus_agrees"]) == ("addition", "in", "", "Hg")
    # a swap of two words in place (He ... ne / Ne ... he) is word order too
    (u,) = _units(report, "GP.70")
    assert (u["kind"], u["E"], u["Hg"]) == (
        "word_order",
        "He neuere yet no vileynye ne",
        "Ne neuere yet no vileynye he",
    )
    (u,) = _units(report, "GP.23")
    assert (u["kind"], u["E"], u["Hg"]) == ("grammatical", "were", "was")
    (u,) = _units(report, "GP.252b")
    assert (u["kind"], u["E"], u["corpus_agrees"]) == ("line", "", "Hg")
    (u,) = _units(report, "GP.637")
    assert (u["kind"], u["Hg"], u["corpus_agrees"]) == ("line", "", "E")
    # spelling alone (Aprille / Auerylle, hise / his) is not a variant
    assert not _units(report, "GP.1")
    assert not _row(report, "GP.1")["units"]


def test_corpus_agreement_with_neither_witness(report):
    # Skeat prints "been nat": E has "beth nat", Hg "been none"
    (u,) = _units(report, "GP.178")
    assert u["corpus_agrees"] == "neither"


def test_scansion_effect_substitutes_only_the_variant(report):
    fx = _row(report, "GP.49")["effects"]
    assert fx["corpus"]["line"] == "As wel in Cristendom as hethenesse"
    assert fx["E"]["line"] == "As wel in Cristendom as in hethenesse"
    assert (fx["E"]["syllables"], fx["E"]["ok"]) == (12, False)
    assert (fx["Hg"]["syllables"], fx["Hg"]["ok"]) == (11, True)
    # where both manuscripts agree against Skeat (sawgh þat), his words stay in both lines
    fx = _row(report, "GP.850")["effects"]
    assert fx["E"]["line"] == "And whan this gode man saugh it was so"
    assert fx["Hg"]["line"] == "And whan this gode man saugh it was"
    # moved words are not read twice
    fx = _row(report, "GP.82")["effects"]
    assert fx["Hg"]["line"] == "Of twenty yeer he was of age I gesse"
    assert fx["Hg"]["syllables"] == fx["corpus"]["syllables"] == 11


def test_rhyme_effect_of_a_variant_at_the_line_end(report):
    rhyme = _row(report, "GP.850")["effects"]["rhyme"]
    assert rhyme["partner"] == "GP.849" and rhyme["partner_word"] == "mo"
    assert rhyme["E"] == {"word": "so", "kind": "masculine"}
    assert rhyme["Hg"] == {"word": "was", "kind": "no_ipa_rhyme"}
    (u,) = _units(report, "GP.850")
    assert u["touches_rhyme"]
    rhyme = _row(report, "GP.858")["effects"]["rhyme"]
    assert rhyme["E"]["word"] == "manere" and rhyme["Hg"]["word"] == "heere"


def test_build_refuses_witnesses_that_do_not_match_the_corpus(lines):
    e = c.load_witness(c.E)
    stray = c.Witness(c.E, {**e.lines, "GP.900": "Extra line"}, e.omitted)
    with pytest.raises(c.CollationError, match="Hg neither has nor omits"):
        c.build(lines, stray)
    hg_stray = c.Witness(c.HG, {**c.load_witness(c.HG).lines, "GP.900": "Extra line"})
    hg_stray = c.Witness(c.HG, hg_stray.lines, c.load_witness(c.HG).omitted)
    with pytest.raises(c.CollationError, match="not in the corpus"):
        c.build(lines, stray, hg_stray)
    short = c.Witness(c.E, {k: v for k, v in e.lines.items() if k != "GP.5"}, e.omitted)
    hg = c.load_witness(c.HG)
    partial = c.Witness(c.HG, {k: v for k, v in hg.lines.items() if k != "GP.5"}, hg.omitted)
    with pytest.raises(c.CollationError, match="neither witness"):
        c.build(lines, short, partial)
    with pytest.raises(c.CollationError, match="Hg neither has nor omits"):
        c.build(lines, e, partial)
    both = c.Witness(c.HG, partial.lines, {**hg.omitted, "GP.5": "gap"})
    gone = c.Witness(c.E, short.lines, {**e.omitted, "GP.5": "gap"})
    with pytest.raises(c.CollationError, match="both witnesses omit"):
        c.build(lines, gone, both)


def test_an_excerpt_collates_only_its_own_lines(lines):
    part = [line for line in lines if line.ref in {"GP.610", "GP.611", "GP.612"}]
    report = c.build(part, excerpt=True)
    assert [row["ref"] for row in report["lines"]] == ["GP.610", "GP.611", "GP.612"]
    assert c.variant_refs(report) == ["GP.612"]
    with pytest.raises(c.CollationError, match="not in the corpus"):
        c.build(part)


def test_reader_builds_an_excerpt_of_the_prologue(tmp_path, lines):
    text = "".join(f"{line.ref}\t{line.text}\n" for line in lines[600:620])
    path = tmp_path / "chaucer_gp_skeat.txt"
    path.write_text(text, "utf-8")
    pages = reader.build([path], tmp_path / "out")
    assert "gp-variants.html" in pages
    assert 'id="GP.612"' in pages["gp-variants.html"]


def test_diaeresis_is_folded_in_comparison():
    assert c.same_word("yë", "ye")


def test_output_is_deterministic_and_committed(lines, report):
    assert c.dumps(report) == c.dumps(c.build(lines))
    assert COMMITTED.read_text("utf-8") == c.dumps(report)
    assert json.loads(COMMITTED.read_text("utf-8"))["schema"] == c.SCHEMA
    assert COMMITTED_TEXT.read_text("utf-8") == c.format_text(report)


def test_select_filters_and_rejects_unknowns(report):
    assert c.select(report, "GP.612") == ["GP.612-1", "GP.612-2"]
    assert len(c.select(report, kind="line")) == 4
    with pytest.raises(c.CollationError, match="unknown kind"):
        c.select(report, kind="spelling")
    with pytest.raises(c.CollationError, match="no line"):
        c.select(report, "GP.9999")


def test_filtered_report_recalculates_corpus_agreement(report):
    selected = c.filtered(report, c.select(report, kind="line"))
    assert selected["summary"]["corpus_agrees"] == {"E": 2, "Hg": 2, "neither": 0}
    assert selected["summary"]["E"] == sum(bool(line["E"]) for line in selected["lines"])
    assert selected["summary"]["Hg"] == sum(bool(line["Hg"]) for line in selected["lines"])
    empty = c.filtered(report, [])
    assert empty["summary"]["corpus_agrees"] == {"E": 0, "Hg": 0, "neither": 0}
    assert empty["summary"]["E"] == empty["summary"]["Hg"] == 0


# --- the reader's variants view -------------------------------------------------------------


def test_variants_page_lists_every_varied_line(report):
    page = c.render_html(report, reader.CSS)
    refs = c.variant_refs(report)
    assert len(refs) == 108
    for ref in refs:
        assert f'id="{ref}"' in page
        assert f'href="gp.html#{ref}"' in page
    assert "<script" not in page and "http" not in page.split("Sources:")[0]
    assert "lacks the line" in page
    assert "this page shows 7 of its units on 6 of its lines" in page
    assert page.count("cited set</span>") == 6


def test_filtered_variants_view_counts_only_the_cited_units_it_shows(report):
    def page(ref):
        return c.render_html(c.filtered(report, c.select(report, ref)), "", "gp.html")

    early = page("GP.612")
    assert "cited set" not in early
    late = page("GP.824")
    assert "this page shows 2 of its units on 1 of its lines" in late
    assert late.count("cited set</span>") == 1


def test_reader_build_writes_variants_view_and_links_it(tmp_path):
    pages = reader.build([CORPUS], tmp_path)
    assert set(pages) == {"gp.html", "gp-variants.html", "index.html", "unglossed.tsv"}
    gp = pages["gp.html"]
    assert '<a href="gp-variants.html">Manuscript variants</a>' in gp
    assert gp.count('class="var" href="gp-variants.html#') == 108
    assert 'href="gp-variants.html#GP.612"' in gp
    assert 'href="gp-variants.html#GP.1"' not in gp
    assert 'href="gp-variants.html"' in pages["index.html"]
    assert (tmp_path / "gp-variants.html").read_text("utf-8") == pages["gp-variants.html"]


def test_committed_variants_page_matches_a_fresh_build(report):
    committed = (ROOT / "corpus" / "reader" / "gp-variants.html").read_text("utf-8")
    assert committed == c.render_html(report, reader.CSS, "gp.html")


# --- the command line -----------------------------------------------------------------------


def test_cli_collate(tmp_path, capsys):
    assert main(["collate", "--ref", "GP.612"]) == 0
    out = capsys.readouterr().out
    assert "GP.612" in out and "gowne" in out and "coote" in out and "GP.613" not in out
    target = tmp_path / "c.json"
    assert main(["collate", "--format", "json", "-o", str(target)]) == 0
    assert json.loads(target.read_text("utf-8"))["summary"]["units"] == 115
    page = tmp_path / "v.html"
    assert main(["collate", "--format", "html", "-o", str(page)]) == 0
    assert page.read_text("utf-8").startswith("<!doctype html>")
    assert main(["collate", "--ref", "GP.9999"]) == 2
    assert "no line" in capsys.readouterr().err
    assert main(["collate", "--kind", "line", "--format", "json"]) == 0
    filtered = json.loads(capsys.readouterr().out)
    assert filtered["summary"]["units"] == 4
    assert {unit["kind"] for unit in filtered["units"]} == {"line"}
    agrees = filtered["summary"]["corpus_agrees"]
    assert sum(agrees.values()) == filtered["summary"]["units"]
    for witness, count in agrees.items():
        assert count == sum(u["corpus_agrees"] == witness for u in filtered["units"])


def test_filtered_report_recounts_agreement_for_partial_and_empty_selections(report):
    partial = c.filtered(report, c.select(report, kind="line"))
    assert partial["summary"]["units"] == len(partial["units"]) > 0
    assert partial["summary"]["corpus_agrees"] == {
        w: sum(u["corpus_agrees"] == w for u in partial["units"]) for w in (c.E, c.HG, c.NEITHER)
    }
    empty = c.filtered(report, [])
    assert empty["units"] == [] and empty["lines"] == []
    assert empty["summary"]["corpus_agrees"] == {c.E: 0, c.HG: 0, c.NEITHER: 0}
    assert empty["summary"]["by_kind"] == dict.fromkeys(c.KIND_LABELS, 0)
    assert (empty["summary"][c.E], empty["summary"][c.HG]) == (0, 0)


def test_filtered_report_counts_each_witness_over_the_retained_lines_only(report):
    full = report["summary"]
    assert c.filtered(report, [u["id"] for u in report["units"]]) is report
    partial = c.filtered(report, c.select(report, kind="line"))
    for witness in (c.E, c.HG):
        assert partial["summary"][witness] == sum(
            x.get(witness) is not None for x in partial["lines"]
        )
        assert partial["summary"][witness] < full[witness]
    # GP.252b/c are in Hg only and GP.637-638 in E only: a selection of those lines counts so.
    ids = [
        u
        for line in report["lines"]
        if line["ref"] in ("GP.252b", "GP.252c")
        for u in line["units"]
    ]
    only_hg = c.filtered(report, ids)
    assert only_hg["summary"][c.E] == 0
    assert only_hg["summary"][c.HG] == only_hg["summary"]["lines"] > 0
