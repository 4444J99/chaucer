"""The consistency suite: the committed corpus, glossary, rhyme index and scansion reports agree,
and each check catches the fault it is for when one is planted in a small corpus."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from chaucer import consistency, corpus, glossary, rhyme
from chaucer.cli import main
from chaucer.reader import SHORT_NAMES

ROOT = Path(__file__).parent.parent


@pytest.fixture(scope="module")
def committed() -> consistency.Data:
    return consistency.load(ROOT, SHORT_NAMES)


@pytest.fixture(scope="module")
def result(committed) -> dict:
    return consistency.run(committed)


# --- the committed data ------------------------------------------------------------------------


@pytest.mark.parametrize("check", consistency.CHECKS)
def test_committed_data_passes_every_check(result, check):
    assert result["checks"][check]["problems"] == []
    assert result["checks"][check]["checked"] > 0


def test_every_committed_text_is_checked(result, committed):
    assert result["texts"] == list(SHORT_NAMES)
    assert sorted(p.stem for p in (ROOT / "corpus").glob("chaucer_*_skeat.txt")) == sorted(
        SHORT_NAMES
    )
    assert all(t.report is not None for t in committed.texts)


def test_what_the_suite_checks_is_pinned(result):
    checked = {name: c["checked"] for name, c in result["checks"].items()}
    # 21,219 corpus rows (18,201 verse, 3,018 prose), 9,031 + 1,065 rhyme pairs and the evidence
    assert checked["numbering"] == checked["duplicates"] == checked["scansion"] == 21219
    assert checked["glossary"] == 154453  # verse tokens of every glossary, plus unglossed tokens
    assert checked["rhyme"] == 20850  # adds pass 9 iustyse and iugement rhyme citations
    assert result["problems"] == 0


def test_the_run_is_deterministic(committed, result):
    assert consistency.dumps(consistency.run(committed)) == consistency.dumps(result)


def test_unglossed_list_is_committed_current_and_only_prose(committed):
    path = ROOT / consistency.UNGLOSSED
    want = consistency.unglossed(committed)
    assert path.read_text("utf-8") == consistency.dumps(want)
    assert want["texts"] == ["mel", "pars"]
    assert (want["forms"], want["tokens"]) == (1641, 3002)
    assert want["forms"] == len(want["entries"])
    forms = [e["form"] for e in want["entries"]]
    assert forms == sorted(forms)
    glossed = {e["form"] for g in committed.glossaries.values() for e in g["entries"]}
    assert not glossed & set(forms)
    prose_refs = {ln.ref for t in committed.texts for ln in t.prose}
    assert all(e["first"] in prose_refs for e in want["entries"])


def test_repeated_lines_are_refrains_and_repetitions_with_reasons():
    groups = consistency.load_repeated()
    assert len(groups) == 29
    kinds = {g["kind"] for g in groups}
    assert kinds == {"refrain", "repetition"}
    assert sum(g["kind"] == "repetition" for g in groups) == 9
    refs = [r for g in groups for r in g["refs"]]
    assert len(refs) == len(set(refs))


def test_skeats_inserted_lines_and_groups_are_read_from_the_headers(committed):
    gp = next(t for t in committed.texts if t.stem == "chaucer_gp_skeat")
    refs = [ln.ref for ln in gp.lines]
    assert refs[251:254] == ["GP.252", "GP.252b", "GP.252c"]
    groups = {t.stem: consistency.group_of(t) for t in committed.texts}
    assert groups["chaucer_mel_skeat"] == "B"
    assert groups["chaucer_pars_skeat"] == "I"
    assert groups["chaucer_tc1_skeat"] is None and groups["chaucer_short_skeat"] is None
    assert sorted({g for g in groups.values() if g}) == list("ABCDEFGHI")


def test_cli_reports_every_check_and_exits_zero(capsys):
    assert main(["consistency", "--root", str(ROOT)]) == 0
    out = capsys.readouterr().out
    for check in consistency.CHECKS:
        assert f"{check}: " in out and "problems" not in out
    assert main(["consistency", "--root", str(ROOT), "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["problems"] == 0


def test_cli_fails_cleanly_without_a_corpus(tmp_path, capsys):
    assert main(["consistency", "--root", str(tmp_path)]) == 2
    assert "consistency: FileNotFoundError" in capsys.readouterr().err


# --- planted faults ----------------------------------------------------------------------------

HEADER = "# A test text, 6 lines (Skeat's Group A numbering: refs Tp.1-Tp.2, Tt.3-Tt.6).\n"
ROWS = [
    ("Tp.1", "Whan that the day was come, as I yow say,"),
    ("Tp.2", "We riden forth upon our wey that day."),
    ("Tt.3", "This knight him hadde a swete wyf at hoom,"),
    ("Tt.4", "And she was fair and yong, and ful of doom."),
    ("Tt.5", "He loved hir, and she him eek also,"),
    ("Tt.6", "Til that the tyme cam that he moste go."),
]


def _text(rows=ROWS, header=HEADER, stem="test_a", prose_part: str | None = None) -> str:
    form = f"# form: prose {prose_part}\n" if prose_part else ""
    return header + form + "".join(f"{ref}\t{body}\n" for ref, body in rows)


def _corpus_text(raw: str, stem: str = "test_a") -> consistency.Text:
    data = raw.encode("utf-8")
    text = consistency.Text(stem, data, corpus._parse(data, stem), consistency.header_of(raw))
    text.report = corpus.ingest(data, f"{stem}.txt", stem)
    return text


def _data(*raws: str) -> consistency.Data:
    texts = [_corpus_text(raw, f"test_{chr(97 + i)}") for i, raw in enumerate(raws)]
    ids = {t.stem.removeprefix("test_"): t.stem for t in texts}
    pairs = [(i, t.verse) for i, t in zip(ids, texts, strict=True)]
    data = consistency.Data(texts, repeated=[], ids=ids)
    data.glossaries["g.json"] = glossary.build(pairs, glossary.load_seed())
    data.glossaries["g.json"]["unused_seed_forms"] = []
    data.rhyme_indexes["r.json"] = rhyme.build(pairs)
    data.unglossed = consistency.unglossed(data)
    return data


def test_a_clean_small_corpus_has_no_problems():
    data = _data(_text())
    assert consistency.run(data)["problems"] == 0


def test_numbering_catches_a_gap_a_misplaced_insertion_and_a_break_between_parts():
    gap = [*ROWS[:4], ("Tt.6", ROWS[5][1])]
    _, problems = consistency.check_numbering([_corpus_text(_text(gap))])
    assert problems == ["Tt.6: expected Tt.5 (numbering breaks)"]
    inserted = [*ROWS[:3], ("Tt.3c", "And eek a doghter, fair as is the may,"), *ROWS[3:]]
    _, problems = consistency.check_numbering([_corpus_text(_text(inserted))])
    assert problems == []  # a lettered row may follow its line
    late = [*ROWS[:4], ("Tt.3b", "And eek a doghter, fair as is the may,"), *ROWS[4:]]
    _, problems = consistency.check_numbering([_corpus_text(_text(late))])
    assert problems == ["Tt.3b: inserted line out of place"]
    split = [*ROWS[:2], *((f"Tt.{int(r[3:]) + 1}", b) for r, b in ROWS[2:])]
    _, problems = consistency.check_numbering([_corpus_text(_text(split))])
    assert problems == ["Tt.4: test_a part Tt does not continue Tp (ends 2)"]


def test_numbering_catches_texts_of_a_group_that_do_not_continue_one_another():
    second = [(f"Ts.{n}", body) for n, (_, body) in enumerate(ROWS, start=8)]
    header = "# Another, 6 lines (Skeat's Group A numbering: refs Ts.8-Ts.13).\n"
    texts = [_corpus_text(_text()), _corpus_text(_text(second, header), "test_b")]
    _, problems = consistency.check_numbering(texts)
    assert problems == ["Group A: test_b starts at 8, but test_a ends at 6"]
    outside = _corpus_text(_text(second, "# Not in a Group, 6 lines.\n"), "test_b")
    _, problems = consistency.check_numbering([outside])
    assert problems == ["Ts.8: test_b part Ts outside Skeat's Groups starts at 8"]


def test_headers_catch_a_wrong_range_an_uncited_part_and_a_wrong_count():
    wrong = HEADER.replace("Tt.3-Tt.6", "Tt.3-Tt.7").replace("6 lines", "7 lines")
    _, problems = consistency.check_headers([_corpus_text(_text(header=wrong))])
    assert problems == [
        "test_a: header cites Tt.3-Tt.7, the rows run Tt.3-Tt.6",
        "test_a: header says 7 lines, rows: 6",
    ]
    _, problems = consistency.check_headers(
        [_corpus_text(_text(header="# 6 lines: refs Tp.1-Tp.2.\n"))]
    )
    assert problems == ["test_a: header cites ranges but not for Tt"]
    split = "# 2 verse lines and 3 prose lines (refs Tp.1-Tp.2, Tt.3-Tt.6).\n"
    _, problems = consistency.check_headers([_corpus_text(_text(header=split, prose_part="Tt"))])
    assert problems == ["test_a: header says 3 prose lines, rows: 4"]
    _, problems = consistency.check_headers([_corpus_text(_text(header="# A text.\n"))])
    assert problems == ["test_a: header states no count of lines"]


def test_duplicates_catch_a_doubled_row_a_repeated_ref_and_a_stale_listing():
    doubled = [*ROWS[:3], ("Tt.4", "THIS knight him hadde a swete wyf at hoom!"), *ROWS[4:]]
    text = _corpus_text(_text(doubled))
    _, problems = consistency.check_duplicates([text], [])
    assert problems == ["Tt.3: same line as Tt.4, not listed as repeated"]
    listed = [{"refs": ["Tt.3", "Tt.4"], "kind": "repetition", "reason": "test"}]
    assert consistency.check_duplicates([text], listed)[1] == []
    refrain = [{"refs": ["Tt.3", "Tt.4"], "kind": "refrain", "reason": "test"}]
    assert consistency.check_duplicates([text], refrain)[1] == [
        "Tt.3: a refrain must repeat within one stanzaic part"
    ]
    clean = _corpus_text(_text())
    assert consistency.check_duplicates([clean], listed)[1] == [
        "Tt.3: listed as repeated with ['Tt.4'], not found"
    ]
    other = _corpus_text(_text(header="# Copy, 6 lines.\n"), "test_b")
    _, problems = consistency.check_duplicates([clean, other], [])
    assert problems[0] == "Tp.1: ref occurs 2 times"
    assert len(problems) == 6 + 6  # six refs twice, six lines twice


def test_letters_ignore_case_punctuation_accents_and_italics():
    assert consistency.letters("_Your yën two wol slee me sodenly,_") == consistency.letters(
        "Your yen two wol slee me sodenly"
    )
    assert consistency.letters("'This is y-nogh!'") == "this is y nogh"


def test_scansion_catches_a_stale_report_a_missing_result_and_an_unlisted_prose_part():
    text = _corpus_text(_text())
    stale = copy.deepcopy(text)
    stale.data += b"Tt.7\tAnd so bifel it, as ye shul heren here.\n"
    stale.lines = corpus._parse(stale.data, "test_a")
    _, problems = consistency.check_scansion([stale])
    assert problems[0] == "test_a: report is for other bytes than the committed corpus"
    assert problems[1].startswith("test_a: report lines differ from the verse lines")
    assert "missing ['Tt.7']" in problems[1]
    broken = copy.deepcopy(text)
    row = broken.report["lines"][1]
    row["text"], row["syllables"] = "We riden forth", 0
    del row["ok"]
    assert consistency.check_scansion([broken])[1] == [
        "Tp.2: report has another text for the line",
        "Tp.2: no scansion verdict",
        "Tp.2: no syllable count",
    ]
    prose = _corpus_text(_text(prose_part="Tt"))
    assert consistency.check_scansion([prose])[1] == []
    del prose.report["prose"]
    assert consistency.check_scansion([prose])[1] == [
        "Tt.3: prose part Tt not listed in the report"
    ]
    text.report = None
    assert consistency.check_scansion([text])[1] == ["test_a: no committed scansion report"]


def test_glossary_catches_a_missing_entry_a_stray_entry_and_wrong_counts():
    data = _data(_text())
    entries = data.glossaries["g.json"]["entries"]
    knight = next(e for e in entries if e["form"] == "knight")
    knight["count"] += 1
    entries.remove(next(e for e in entries if e["form"] == "wyf"))
    entries.append({**knight, "form": "zzz", "count": 1})
    problems = consistency.check_glossary(data)[1]
    assert "'knight': g.json entry's count disagrees with the corpus" in problems
    assert "Tt.3: 'wyf' has no entry in g.json" in problems
    assert "'zzz': g.json has an entry for a form the corpus lacks" in problems
    knight["count"] -= 1
    knight["gloss"] = None
    problems = consistency.check_glossary(data)[1]
    assert "'knight': g.json entry is seeded but has no gloss" in problems


def test_glossary_catches_prose_forms_missing_from_the_unglossed_list_and_stale_ones():
    data = _data(_text(prose_part="Tt"))
    assert data.unglossed["forms"] > 0
    assert consistency.check_glossary(data)[1] == []
    form = data.unglossed["entries"].pop()["form"]
    data.unglossed["entries"].append({"form": "day", "count": 1, "by_text": {}, "first": "x"})
    problems = consistency.check_glossary(data)[1]
    assert f"{form!r}: a prose form with no glossary entry, not listed unglossed" in problems
    assert "'day': listed unglossed, but it has an entry or is not in prose" in problems
    assert problems[-1] == f"{consistency.UNGLOSSED}: differs from a fresh build"
    data.unglossed = None
    assert consistency.check_glossary(data)[1] == [f"{consistency.UNGLOSSED}: missing"]


def test_glossary_and_rhyme_index_must_read_every_text_once():
    data = _data(_text(), _text(header="# Second, 6 lines.\n").replace("T", "U"))
    data.glossaries["g.json"]["texts"] = ["a"]
    data.rhyme_indexes["r2.json"] = copy.deepcopy(data.rhyme_indexes["r.json"])
    assert "glossary: test_b is read by none" in consistency.check_glossary(data)[1]
    assert "rhyme index: text 'a' is read by 2 files" in consistency.check_rhyme(data)[1]


def test_rhyme_catches_a_pair_off_its_scheme_a_wrong_word_and_a_missing_pair():
    data = _data(_text())
    index = data.rhyme_indexes["r.json"]
    assert [(p["a"]["ref"], p["b"]["ref"]) for p in index["pairs"]] == [
        ("Tp.1", "Tp.2"),
        ("Tt.3", "Tt.4"),
        ("Tt.5", "Tt.6"),
    ]
    assert consistency.check_rhyme(data)[1] == []
    index["pairs"][0]["b"]["ref"] = "Tt.3"
    index["pairs"][1]["a"]["word"] = "home"
    del index["pairs"][2]
    problems = consistency.check_rhyme(data)[1]
    assert "Tp.1: r.json pairs it with Tt.3 in 'a', which its form's rhyme scheme does not" in (
        problems
    )
    assert "Tt.3: r.json cites another text for the line" in problems
    assert "Tt.3: r.json cites rhyme word 'home', the line ends in 'hoom'" in problems
    assert "Tt.5: rhymes with Tt.6 by its scheme, missing from r.json" in problems
    assert "Tp.1: rhymes with Tp.2 by its scheme, missing from r.json" in problems


def test_rhyme_catches_evidence_cited_at_the_wrong_line():
    data = _data(_text())
    index = data.rhyme_indexes["r.json"]
    index["words"].append(
        {"word": "day", "with_e": [{"ref": "Tt.3", "partner": "may", "partner_ref": "Tp.1"}]}
    )
    index["lexicon_check"]["checked"].append({"word": "day", "breaks": ["Zz.1"]})
    problems = consistency.check_rhyme(data)[1]
    assert problems == [
        "Tt.3: r.json cites it as ending in 'day'",
        "Tp.1: r.json cites it as ending in 'may'",
        "Tt.3: r.json cites it as rhyming with Tp.1, not an indexed pair",
        "Zz.1: cited by r.json's lexicon check, not a verse line",
    ]


def test_rhyme_checks_the_references_of_unusable_evidence_too():
    data = _data(_text())
    index = data.rhyme_indexes["r.json"]
    index["words"].append(
        {"word": "day", "unusable": [{"ref": "Missing.1", "partner": "may", "partner_ref": "Tp.1"}]}
    )
    problems = consistency.check_rhyme(data)[1]
    assert problems == [
        "Missing.1: r.json cites it as ending in 'day'",
        "Tp.1: r.json cites it as ending in 'may'",
        "Missing.1: r.json cites it as rhyming with Tp.1, not an indexed pair",
    ]


def test_glossary_checks_seed_forms_against_the_current_seed_and_corpus():
    data = _data(_text())
    gloss = data.glossaries["g.json"]
    have = {e["form"] for e in gloss["entries"]}
    data.seed = set(have)
    assert consistency.check_glossary(data)[1] == []
    # a new seed form in no text, with the glossary's list not regenerated
    data.seed = have | {"zzzz"}
    problems = consistency.check_glossary(data)[1]
    assert "g.json: unused_seed_forms differs from the current seed" in problems
    assert "seed forms in no corpus text: ['zzzz']" in problems
    # regenerated: the list is current, and the form is still in no text
    gloss["unused_seed_forms"] = ["zzzz"]
    assert consistency.check_glossary(data)[1] == ["seed forms in no corpus text: ['zzzz']"]


@pytest.mark.parametrize(
    ("group", "message"),
    [
        ({"refs": ["A.1"], "kind": "refrain", "reason": "x"}, "two or more distinct refs"),
        ({"refs": ["A.1", "A.2"], "kind": "echo", "reason": "x"}, "unknown kind"),
        ({"refs": ["A.1", "A.2"], "kind": "refrain", "reason": " "}, "no reason"),
        ({"refs": ["A.1", "A.2"], "kind": "refrain"}, "keys must be"),
    ],
)
def test_a_malformed_repeated_list_is_refused(tmp_path, group, message):
    path = tmp_path / "repeated.json"
    path.write_text(json.dumps({"repeated": [group]}), "utf-8")
    with pytest.raises(consistency.ConsistencyError, match=message):
        consistency.load_repeated(path)
