"""Corpus ingestion: parsing, report shape, determinism, CLI, and the committed report."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from chaucer import corpus, manifest, render
from chaucer.cli import main

ROOT = Path(__file__).parent.parent
FIXTURE = Path(__file__).parent / "fixtures" / "gp_opening.json"
CORPUS = ROOT / "corpus" / "chaucer_gp_skeat.txt"
REPORT = ROOT / "corpus" / "chaucer_gp_skeat.report.json"


def _fixture_corpus() -> bytes:
    cases = json.loads(FIXTURE.read_text("utf-8"))["lines"]
    return "\n".join(f"GP.{c['n']}\t{c['text']}" for c in cases).encode("utf-8")


def test_parse_skips_comments_and_blanks_and_numbers_bare_rows():
    lines = corpus.parse_corpus(b"# note\n\nA.1\tfirst line\nbare line\n", stem="demo")
    assert [(ln.ref, ln.text) for ln in lines] == [("A.1", "first line"), ("demo:4", "bare line")]


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"# only a comment\n", "no verse lines"),
        (b"x\tone\nx\ttwo\n", "duplicate reference"),
        (b"\tno ref\n", "empty reference"),
        (b"ref\t\n", "empty reference"),
        ("caf\xe9".encode("latin-1"), "UTF-8"),
    ],
)
def test_parse_rejects_bad_input(data, message):
    with pytest.raises(corpus.CorpusError, match=message):
        corpus.parse_corpus(data)


def test_report_matches_validator_on_the_shipped_fixture():
    report = corpus.ingest(_fixture_corpus(), "gp.txt", "gp")
    # fixture line 10 needs a lexicon entry for "ye"; without it the validator sees 10 syllables
    by_ref = {r["ref"]: r for r in report["lines"]}
    assert by_ref["GP.1"] == {
        "ref": "GP.1",
        "text": "Whan that Aprille with his shoures soote",
        "ok": True,
        "kind": "feminine",
        "syllables": 11,
        "reasons": [],
    }
    assert by_ref["GP.10"]["syllables"] == 10
    assert all(r["ok"] for r in report["lines"])
    assert report["summary"] == {
        "total": 11,
        "passed": 11,
        "failed": 0,
        "pass_rate": 1.0,
        "recognised": 0,
        "failed_excluding_recognised": 0,
        "valid": 11,
        "valid_rate": 1.0,
    }
    assert all(entry["count"] == 0 for entry in report["causes"].values())
    assert report["schema"] == corpus.SCHEMA
    assert report["source"]["sha256"] == hashlib.sha256(_fixture_corpus()).hexdigest()


def test_failures_are_recorded_with_the_validator_reason():
    data = b"A.1\tWhan that Aprille\nA.2\tAnd bathed every veyne in swich licour\n"
    report = corpus.ingest(data, "x.txt", "x")
    first, second = report["lines"]
    assert first["ok"] is False
    assert first["kind"] is None
    assert first["reasons"] == ["5 syllables; pentameter needs 10 or feminine 11"]
    assert second["ok"] is True
    assert report["summary"] == {
        "total": 2,
        "passed": 1,
        "failed": 1,
        "pass_rate": 0.5,
        "recognised": 0,
        "failed_excluding_recognised": 1,
        "valid": 1,
        "valid_rate": 0.5,
    }
    assert first["cause"]["cause"] == "irregular"
    assert "cause" not in second
    assert report["causes"]["irregular"]["refs"] == ["A.1"]


def test_lexicon_changes_the_result():
    data = b"G.10\tThat slepen al the nyght with open ye\n"
    plain = corpus.ingest(data, "x.txt", "x")
    assert plain["lines"][0]["syllables"] == 10
    from chaucer.middle_english import entries_from_json

    lex = entries_from_json({"ye": {"core": 1, "final_e": True, "ipa": "ˈiː.ə"}})
    with_lex = corpus.ingest(data, "x.txt", "x", lex)
    assert with_lex["lines"][0]["syllables"] == 11
    assert with_lex["lines"][0]["kind"] == "feminine"


def test_output_is_deterministic_and_has_no_timestamp():
    one = corpus.dumps(corpus.ingest(_fixture_corpus(), "gp.txt", "gp"))
    two = corpus.dumps(corpus.ingest(_fixture_corpus(), "gp.txt", "gp"))
    assert one == two
    assert json.loads(one)["source"].keys() == {"file", "sha256"}


def test_cli_writes_report_file_and_prints_rate(tmp_path, capsys):
    src = tmp_path / "v.txt"
    src.write_bytes(_fixture_corpus())
    out = tmp_path / "report.json"
    assert main(["ingest-corpus", str(src), "-o", str(out)]) == 0
    assert capsys.readouterr().err.strip() == (
        "11/11 lines pass (100.00%); 0 more are headless or broken-backed (valid)"
    )
    assert json.loads(out.read_text("utf-8"))["summary"]["total"] == 11


def test_cli_stdout_report_is_json(tmp_path, capsys):
    src = tmp_path / "v.txt"
    src.write_text("Whan that Aprille\n", "utf-8")
    assert main(["ingest-corpus", str(src)]) == 0
    captured = capsys.readouterr()
    assert json.loads(captured.out)["lines"][0]["ref"] == "v:1"
    assert "0/1 lines pass (0.00%)" in captured.err


def test_cli_failures_do_not_change_exit_code_unless_threshold_set(tmp_path, capsys):
    src = tmp_path / "v.txt"
    src.write_text("Whan that Aprille\n", "utf-8")
    assert main(["ingest-corpus", str(src)]) == 0
    assert main(["ingest-corpus", str(src), "--min-pass-rate", "0.5"]) == 1
    assert "below --min-pass-rate" in capsys.readouterr().err


def test_cli_reports_unreadable_and_empty_input(tmp_path, capsys):
    assert main(["ingest-corpus", str(tmp_path / "missing.txt")]) == 2
    empty = tmp_path / "empty.txt"
    empty.write_text("# nothing\n", "utf-8")
    assert main(["ingest-corpus", str(empty)]) == 2
    assert capsys.readouterr().err.count("ingest-corpus:") == 2


def test_shipped_corpus_reproduces_the_committed_report():
    """The committed report is exactly what the current validator produces."""
    expected = corpus.dumps(corpus.ingest_file(CORPUS))
    assert REPORT.read_text("utf-8") == expected


def test_shipped_corpus_properties():
    report = json.loads(REPORT.read_text("utf-8"))
    summary = report["summary"]
    assert summary["total"] == 860  # 858 lines plus Skeat's bracketed 252 b, 252 c
    assert summary["passed"] + summary["failed"] == summary["total"]
    assert summary["pass_rate"] == round(summary["passed"] / summary["total"], 4)
    refs = [r["ref"] for r in report["lines"]]
    assert refs[0] == "GP.1" and "GP.858" in refs and "GP.252b" in refs
    assert report["lines"][0]["text"] == "Whan that Aprille with his shoures sote"


def test_manifest_records_the_corpus_source():
    entry = manifest.load().data["corpora"][0]
    assert entry["file"] == "corpus/chaucer_gp_skeat.txt"
    assert entry["retrieved"] == "2026-11-14"
    assert (
        entry["upstream_sha256"]
        == "2506000b31a78ae72dd9d1dd755fb3f305c42516b293960c222ad78509fc00db"
    )
    assert (ROOT / entry["file"]).exists() and (ROOT / entry["report"]).exists()


def test_manifest_rejects_corpus_entry_missing_fields():
    data = manifest.load().data
    data["corpora"] = [{"id": "x"}]
    with pytest.raises(manifest.ManifestError, match="corpora"):
        manifest.validate(data)


@pytest.mark.parametrize("bad", [{}, "", None, 5])
def test_manifest_rejects_non_array_corpora(bad):
    data = manifest.load().data
    data["corpora"] = bad
    with pytest.raises(manifest.ManifestError, match="corpora must be an array"):
        manifest.validate(data)


def test_manifest_rejects_non_object_corpus_entry():
    data = manifest.load().data
    data["corpora"] = ["x"]
    with pytest.raises(manifest.ManifestError, match=r"corpora\[0\] must be an object"):
        manifest.validate(data)


def test_min_pass_rate_compares_unrounded_rate(tmp_path):
    # Two passing fixture lines and one fragment give 2/3, reported as 0.6667.
    src = tmp_path / "verse.txt"
    lines = _fixture_corpus().splitlines()[:2]
    lines.append(b"GP.3\tAnd bathed")
    src.write_bytes(b"\n".join(lines))
    args = ["ingest-corpus", str(src), "-o", str(tmp_path / "r.json"), "--min-pass-rate"]
    assert main([*args, "0.66666"]) == 0
    assert main([*args, "0.66668"]) == 1


def test_manifest_corpus_result_equals_the_committed_report():
    summary = json.loads(REPORT.read_text("utf-8"))["summary"]
    result = manifest.load().data["corpora"][0]["result"]
    for key in ("total", "passed", "failed", "pass_rate"):
        assert result[key] == summary[key]


def test_every_source_thread_has_an_ingest_record():
    loaded = manifest.load()
    threads = loaded.data["threads"]
    assert len(threads) == 7
    for thread in threads:
        assert thread["ingest"]["lines"] == 0
        assert thread["ingest"]["pass_rate"] is None
        assert thread["ingest"]["reason"]


def test_thread_without_ingest_record_is_rejected():
    data = json.loads(json.dumps(manifest.load().data))
    del data["threads"][0]["ingest"]
    with pytest.raises(manifest.ManifestError, match="ingest"):
        manifest.validate(data)


def _fresh() -> dict:
    return json.loads(json.dumps(manifest.load().data))


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda d: d["corpora"][0].pop("result"), "result is required"),
        (lambda d: d["corpora"][0]["result"].update(passed=1), "passed \\+ failed"),
        (lambda d: d["corpora"][0]["result"].pop("pass_rate"), "pass_rate"),
        (lambda d: d["corpora"][0]["result"].update(pass_rate=0.5), "disagrees"),
        (lambda d: d["corpora"][0]["result"].update(total=True), "non-negative integer"),
        (lambda d: d["threads"].__setitem__(0, "x"), "must be an object"),
        (lambda d: d["threads"][0]["ingest"].update(lines=False), "non-negative integer"),
        (lambda d: d["threads"][0]["ingest"].update(lines=-3), "non-negative integer"),
        (lambda d: d["threads"][0]["ingest"].pop("lines"), "non-negative integer"),
        (lambda d: d["threads"][0]["ingest"].update(corpus_id="x"), "cannot name a corpus_id"),
        (lambda d: d["threads"][0]["ingest"].update(reason=""), "reason"),
        (
            lambda d: d["threads"][0]["ingest"].update(lines=5, corpus_id=[1], pass_rate=0.5),
            "names no corpus",
        ),
        (
            lambda d: d["threads"][0]["ingest"].update(
                lines=5, corpus_id=d["corpora"][0]["id"], pass_rate=7
            ),
            "pass_rate must be",
        ),
        (
            lambda d: d["threads"][0]["ingest"].update(
                lines=5, corpus_id=d["corpora"][0]["id"], pass_rate=None
            ),
            "pass_rate must be",
        ),
        (
            lambda d: d["threads"][0]["ingest"].update(
                lines=9999, corpus_id=d["corpora"][0]["id"], pass_rate=0.5
            ),
            "exceeds the corpus total",
        ),
    ],
)
def test_manifest_rejects_malformed_result_and_ingest(mutate, message):
    data = _fresh()
    mutate(data)
    with pytest.raises(manifest.ManifestError, match=message):
        manifest.validate(data)


def test_manifest_accepts_a_real_corpus_attribution():
    data = _fresh()
    data["threads"][0]["ingest"] = {
        "lines": 10,
        "corpus_id": data["corpora"][0]["id"],
        "pass_rate": 0.7,
    }
    manifest.validate(data)


def test_manifest_rejects_duplicate_and_non_string_corpus_ids():
    data = _fresh()
    data["corpora"].append(json.loads(json.dumps(data["corpora"][0])))
    with pytest.raises(manifest.ManifestError, match="duplicate corpus ids"):
        manifest.validate(data)
    data = _fresh()
    data["corpora"][0]["id"] = 5
    with pytest.raises(manifest.ManifestError, match="id must be a string"):
        manifest.validate(data)


# One rhyme-royal stanza between two couplets: the form row names its part.
STANZAIC = (Path(__file__).parent / "fixtures" / "stanzaic.txt").read_bytes()


def test_form_row_numbers_stanzas_and_leaves_other_parts_couplets():
    lines = corpus.parse_corpus(STANZAIC)
    by_ref = {ln.ref: ln for ln in lines}
    assert by_ref["A.1"] == corpus.CorpusLine("A.1", by_ref["A.1"].text)
    assert by_ref["A.1"].form == "heroic_couplet" and by_ref["B.2"].stanza is None
    assert [(ln.stanza, ln.stanza_line) for ln in lines if ln.ref.startswith("T.")] == [
        (1, n) for n in range(1, 8)
    ]
    assert {ln.form for ln in lines if ln.ref.startswith("T.")} == {"rhyme_royal"}


def test_rhyme_units_and_pairs_follow_each_parts_form():
    lines = corpus.parse_corpus(STANZAIC)
    units = [[ln.ref for ln in unit] for unit in corpus.rhyme_units(lines)]
    assert units == [["A.1", "A.2"], [f"T.{n}" for n in range(1, 8)], ["B.1", "B.2"]]
    pairs = [(a.ref, b.ref) for a, b in corpus.rhyme_pairs(lines)]
    assert pairs == [
        ("A.1", "A.2"),
        ("T.1", "T.3"),
        ("T.2", "T.4"),
        ("T.4", "T.5"),
        ("T.6", "T.7"),
        ("B.1", "B.2"),
    ]


def test_sixain_reads_six_line_stanzas_rhyming_ababcb():
    rows = "".join(f"E.{n}\tline {n}\n" for n in range(1, 13))
    lines = corpus.parse_corpus(("# form: sixain E\n" + rows).encode("utf-8"))
    assert [(ln.form, ln.stanza, ln.stanza_line) for ln in lines][5:7] == [
        ("sixain", 1, 6),
        ("sixain", 2, 1),
    ]
    pairs = [(a.ref, b.ref) for a, b in corpus.rhyme_pairs(lines)]
    assert pairs[:3] == [("E.1", "E.3"), ("E.2", "E.4"), ("E.4", "E.6")]
    assert len(pairs) == 6
    with pytest.raises(corpus.CorpusError, match="not a whole number of 6-line sixain"):
        corpus.parse_corpus(b"# form: sixain E\nE.1\tx\n")


def test_odd_couplet_part_leaves_its_last_line_unpaired():
    lines = corpus.parse_corpus(b"A.1\tone\nA.2\ttwo\nA.3\tthree\n")
    assert [[ln.ref for ln in u] for u in corpus.rhyme_units(lines)] == [["A.1", "A.2"], ["A.3"]]
    assert [(a.ref, b.ref) for a, b in corpus.rhyme_pairs(lines)] == [("A.1", "A.2")]


def test_report_records_stanzas_and_pass_rate_per_part():
    report = corpus.ingest(STANZAIC, "s.txt", "s")
    rows = {r["ref"]: r for r in report["lines"]}
    assert (rows["T.3"]["form"], rows["T.3"]["stanza"], rows["T.3"]["stanza_line"]) == (
        "rhyme_royal",
        1,
        3,
    )
    assert "form" not in rows["A.1"] and "stanza" not in rows["B.1"]
    parts = {p["part"]: p for p in report["parts"]}
    assert list(parts) == ["A", "T", "B"]
    t = parts["T"]
    assert (t["first"], t["last"], t["form"], t["total"]) == ("T.1", "T.7", "rhyme_royal", 7)
    assert t["passed"] == sum(rows[f"T.{n}"]["ok"] for n in range(1, 8))
    assert t["stanzas"] == 1
    assert t["stanzas_all_pass"] == (1 if t["passed"] == 7 else 0)
    assert "stanzas" not in parts["A"]
    assert sum(p["total"] for p in parts.values()) == report["summary"]["total"] == 11
    # scansion is per line whatever the form: a stanza line gets the same verdict as alone
    alone = corpus.ingest(b"X.1\tIn Surrie whylom dwelte a companye\n", "x.txt", "x")
    assert {k: alone["lines"][0][k] for k in ("ok", "kind", "syllables", "reasons")} == {
        k: rows["T.1"][k] for k in ("ok", "kind", "syllables", "reasons")
    }


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ("# form: sonnet T\nT.1\tx\n", "unknown stanzaic form"),
        ("# form: heroic_couplet T\nT.1\tx\n", "unknown stanzaic form"),
        ("# form: rhyme_royal\nT.1\tx\n", "names no part"),
        ("# form:\nT.1\tx\n", "malformed form row"),
        ("# form: rhyme_royal T\n# form: rhyme_royal T\nT.1\tx\n", "already has a form"),
        ("# form: rhyme_royal Q\nT.1\tx\n", "'Q', which has no lines"),
        ("# form: rhyme_royal T\nT.1\tx\nT.2\ty\n", "not a whole number of 7-line"),
    ],
)
def test_bad_form_rows_are_rejected(data, message):
    with pytest.raises(corpus.CorpusError, match=message):
        corpus.parse_corpus(data.encode("utf-8"))


def test_comments_that_only_mention_forms_are_not_form_rows():
    lines = corpus.parse_corpus(b"# Format: ref<TAB>text\n# the form row below\nA.1\tx\n")
    assert [ln.form for ln in lines] == ["heroic_couplet"]


TAIL = (
    "# form: tail_rhyme T\n"
    "# stanza: T.1 aab 443\n"
    "# stanza: T.4 aabcbbc 4431443\n"
    "T.1\tListeth, lordes, in good entent,\n"
    "T.2\tAnd I wol telle verrayment\n"
    "T.3\tOf mirthe and of solas;\n"
    "T.4\tAn elf-queen wol I love, y-wis,\n"
    "T.5\tFor in this world no womman is\n"
    "T.6\tWorthy to be my make\n"
    "T.7\tIn toune;\n"
    "T.8\tAlle othere wommen I forsake,\n"
    "T.9\tAnd to an elf-queen I me take\n"
    "T.10\tBy dale and eek by doune!'\n"
)


def test_tail_rhyme_stanzas_carry_scheme_feet_and_pairs():
    lines = corpus.parse_corpus(TAIL.encode())
    assert [ln.feet for ln in lines] == [4, 4, 3, 4, 4, 3, 1, 4, 4, 3]
    assert [(ln.stanza, ln.stanza_line) for ln in lines][2:4] == [(1, 3), (2, 1)]
    assert lines[6].scheme == "aabcbbc"
    pairs = [(a.ref, b.ref) for a, b in corpus.rhyme_pairs(lines)]
    assert pairs == [
        ("T.1", "T.2"),
        ("T.4", "T.5"),
        ("T.6", "T.8"),
        ("T.8", "T.9"),
        ("T.7", "T.10"),
    ]
    report = corpus.ingest(TAIL.encode(), "t.txt", "t")
    rows = {r["ref"]: r for r in report["lines"]}
    assert rows["T.1"]["feet"] == 4 and rows["T.1"]["syllables"] == 8 and rows["T.1"]["ok"]
    assert rows["T.7"]["feet"] == 1
    assert report["parts"][0]["form"] == "tail_rhyme" and report["parts"][0]["stanzas"] == 2


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (TAIL.replace("# stanza: T.1 aab 443\n", ""), "opens at 'T.1' with no stanza"),
        (TAIL.replace("aab 443", "aabb 4434"), "has 3 lines, its scheme 'aabb' 4"),
        (TAIL.replace("aabcbbc 4431443", "aabcbbca 44314434"), "last stanza"),
        (TAIL.replace("aab 443", "aab 44"), "malformed stanza row"),
        (TAIL + "# stanza: T.99 aa 44\n", "not a line of the corpus"),
        (TAIL.replace("# form: tail_rhyme T\n", ""), "not in a tail-rhyme or lyric part"),
        (TAIL.replace("T.4 aabcbbc 4431443", "T.3 aabcbbc 4431443"), "has 2 lines"),
    ],
)
def test_tail_rhyme_stanza_rows_must_cover_the_part_exactly(text, message):
    with pytest.raises(corpus.CorpusError, match=message):
        corpus.parse_corpus(text.encode())


PROSE = (
    "# form: prose P\n"
    "V.1\tWhan that Aprille with his shoures sote\n"
    "V.2\tThe droghte of Marche hath perced to the rote,\n"
    "P.3\tA yong man called Melibeus, mighty and riche, bigat a doghter.\n"
    "P.4\tUpon a day bifel, that he is went in-to the feeldes him to pleye.\n"
)


def test_prose_parts_are_kept_apart_and_not_scanned():
    data = PROSE.encode()
    assert [ln.ref for ln in corpus.parse_corpus(data)] == ["V.1", "V.2"]
    assert [(ln.ref, ln.form) for ln in corpus.parse_prose(data)] == [
        ("P.3", "prose"),
        ("P.4", "prose"),
    ]
    report = corpus.ingest(data, "p.txt", "p")
    assert report["summary"]["total"] == 2
    assert [r["ref"] for r in report["lines"]] == ["V.1", "V.2"]
    assert report["prose"] == [
        {
            "part": "P",
            "first": "P.3",
            "last": "P.4",
            "lines": 2,
            "words": 25,
            "reason": corpus.PROSE_REASON,
        }
    ]
    page = render.render_report(report)
    assert "Prose, not scanned" in page and "Melibeus" not in page
    # a corpus that is all prose has no verse to scan
    with pytest.raises(corpus.CorpusError, match="no verse lines"):
        corpus.parse_corpus(b"# form: prose P\nP.1\tA yong man.\n")
    # a verse-only report carries no prose block, so earlier reports are unchanged
    assert "prose" not in corpus.ingest(b"V.1\tx\n", "v.txt", "v")


def test_monk_stanza_pairs_follow_ababbcbc():
    rows = "".join(f"M.{n}\tline {n}\n" for n in range(1, 9))
    lines = corpus.parse_corpus(("# form: monk_stanza M\n" + rows).encode())
    pairs = [(a.ref, b.ref) for a, b in corpus.rhyme_pairs(lines)]
    assert pairs == [("M.1", "M.3"), ("M.2", "M.4"), ("M.4", "M.5"), ("M.5", "M.7"), ("M.6", "M.8")]
    with pytest.raises(corpus.CorpusError, match="8-line monk_stanza"):
        corpus.parse_corpus(("# form: monk_stanza M\n" + rows + "M.9\tline 9\n").encode())


def test_validate_takes_the_metre_in_feet():
    from chaucer.middle_english import scan_line, validate

    scan = scan_line("Listeth, lordes, in good entent,")
    assert scan.syllables == 8
    assert validate(scan, 4).ok and not validate(scan).ok
    assert validate(scan).reasons == ("8 syllables; pentameter needs 10 or feminine 11",)
    assert validate(scan, 3).reasons == ("8 syllables; trimeter needs 6 or feminine 7",)
    assert validate(scan_line("In toune;"), 1).ok
