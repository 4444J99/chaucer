"""The graded General Prologue course: coverage of every line, answers from the data."""

from __future__ import annotations

import itertools
import json
from pathlib import Path

import pytest

from chaucer import course as course_mod
from chaucer import glossary as glossary_mod
from chaucer import pronunciation as pron_mod
from chaucer.cli import main
from chaucer.corpus import parse_corpus

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / course_mod.DEFAULT_CORPUS
REPORT = ROOT / course_mod.DEFAULT_REPORT
COMMITTED = ROOT / course_mod.DEFAULT_OUTPUT


@pytest.fixture(scope="module")
def course() -> dict:
    return course_mod.build(CORPUS, REPORT)


@pytest.fixture(scope="module")
def lines() -> list:
    return parse_corpus(CORPUS.read_bytes(), CORPUS.stem)


def test_every_line_is_in_exactly_one_lesson_in_order(course: dict, lines: list) -> None:
    refs = [r["ref"] for lesson in course["lessons"] for r in lesson["lines"]]
    assert refs == [line.ref for line in lines]
    assert len(refs) == len(set(refs)) == 860
    assert "GP.252b" in refs and "GP.252c" in refs
    for lesson in course["lessons"]:
        assert course_mod.MIN_LINES <= len(lesson["lines"]) <= course_mod.MAX_LINES
        assert lesson["start"] == lesson["lines"][0]["ref"]
        assert lesson["end"] == lesson["lines"][-1]["ref"]
    assert [lesson["number"] for lesson in course["lessons"]] == list(
        range(1, len(course["lessons"]) + 1)
    )


def test_passages_follow_the_portraits(course: dict) -> None:
    titles = [lesson["title"] for lesson in course["lessons"]]
    knight = [lesson for lesson in course["lessons"] if "KNIGHT" in lesson["title"]]
    assert knight[0]["start"] == "GP.43" and knight[-1]["end"] == "GP.78"
    assert titles[0].startswith("Narrative")
    assert any("PRIORESSE, NONNE, PREESTES" in t for t in titles)  # 2-line span joined


@pytest.mark.parametrize("max_lines", [6, 12, 30, 60])
def test_cutting_respects_the_limit_for_any_size(lines: list, max_lines: int) -> None:
    ps = course_mod.passages(lines, course_mod.load_portraits(), max_lines)
    assert ps[0].start == 0 and ps[-1].end == len(lines)
    for a, b in itertools.pairwise(ps):
        assert a.end == b.start
    assert all(0 < p.end - p.start <= max(max_lines, course_mod.MIN_LINES * 2) for p in ps)


def test_max_lines_below_minimum_is_refused(lines: list) -> None:
    with pytest.raises(course_mod.CourseError):
        course_mod.passages(lines, course_mod.load_portraits(), 3)


def test_new_words_are_introduced_once_with_the_glossary_gloss(course: dict) -> None:
    seed = glossary_mod.load_seed()
    seen: set[str] = set()
    for lesson in course["lessons"]:
        passage = {f for r in lesson["lines"] for f in glossary_mod.words(r["text"])}
        new = [w["form"] for w in lesson["words"]["new"]]
        assert set(new) == passage - seen
        for w in lesson["words"]["new"]:
            g = seed.get(w["form"])
            if g is None:
                assert w["status"] == glossary_mod.UNVERIFIED and w["gloss"] is None
            else:
                assert w["gloss"] == g.gloss
        counts = [w["count_in_text"] for w in lesson["words"]["new"]]
        assert counts == sorted(counts, reverse=True)  # most frequent first
        seen |= passage
    assert len(seen) == course["totals"]["forms"]
    assert course["lessons"][0]["words"]["known_share"] == 0.0


def test_ipa_is_the_committed_pronunciation(course: dict) -> None:
    rows = (ROOT / "corpus/ipa/gp.tsv").read_text("utf-8").splitlines()
    committed = {r.split("\t")[0]: r.split("\t")[3] for r in rows[2:]}
    for lesson in course["lessons"]:
        for r in lesson["lines"]:
            assert r["ipa"] == committed[r["ref"]], r["ref"]


def test_each_rule_is_introduced_once_with_a_true_example(course: dict) -> None:
    introduced = [
        r["id"] for lesson in course["lessons"] for r in lesson["pronunciation"]["new_rules"]
    ]
    assert len(introduced) == len(set(introduced)) == course["totals"]["rules_used"]
    assert set(introduced) <= {r.id for r in pron_mod.RULES}
    for lesson in course["lessons"]:
        for r in lesson["pronunciation"]["new_rules"]:
            ex = r["example"]
            row = next(x for x in lesson["lines"] if x["ref"] == ex["ref"])
            li = pron_mod.transcribe_line(row["text"], ref=row["ref"])
            assert any(w.word == ex["form"] and r["id"] in w.rules for w in li.words)


def test_metre_matches_the_committed_report(course: dict) -> None:
    report = {r["ref"]: r for r in json.loads(REPORT.read_text("utf-8"))["lines"]}
    for lesson in course["lessons"]:
        m = lesson["metre"]
        rows = [report[r["ref"]] for r in lesson["lines"]]
        assert m["passed"] == sum(r["ok"] for r in rows)
        assert m["masculine"] + m["feminine"] == m["passed"]
        assert [f["ref"] for f in m["failing"]] == [r["ref"] for r in rows if not r["ok"]]
        for f in m["failing"]:
            assert f["cause"] == report[f["ref"]]["cause"]["cause"]
    assert sum(lesson["metre"]["passed"] for lesson in course["lessons"]) == 674


def test_answers_come_from_the_data(course: dict) -> None:
    report = {r["ref"]: r for r in json.loads(REPORT.read_text("utf-8"))["lines"]}
    seed = glossary_mod.load_seed()
    kinds = set()
    for lesson in course["lessons"]:
        assert 4 <= len(lesson["questions"]) <= 7
        refs = {r["ref"] for r in lesson["lines"]}
        for q in lesson["questions"]:
            assert q["ref"] in refs and q["answer"] and q["question"]
            kinds.add(q["source"])
            if q["source"] == "scansion report":
                row = report[q["ref"]]
                assert q["answer"] == f"{row['syllables']} syllables; a {row['kind']} ending."
            elif q["source"] == "glossary seed":
                form = q["question"].split("*")[1]
                assert seed[form].gloss in q["answer"]
            elif q["source"] == "scansion report (failure causes)":
                assert report[q["ref"]]["cause"]["cause"] in q["answer"]
    assert kinds == {
        "scansion report",
        "scansion",
        "glossary seed",
        "pronunciation rules",
        "rhyme index",
        "scansion report (failure causes)",
    }


def test_same_input_gives_the_same_bytes(course: dict) -> None:
    again = course_mod.build(CORPUS, REPORT)
    assert course_mod.render(course) == course_mod.render(again)


def test_committed_course_matches_a_fresh_build(course: dict) -> None:
    files = course_mod.render(course)
    on_disk = sorted(p.name for p in COMMITTED.iterdir())
    assert on_disk == sorted(files)
    for name, content in files.items():
        assert (COMMITTED / name).read_text("utf-8") == content, name


def test_pages_are_printable_and_link_each_lesson(course: dict) -> None:
    files = course_mod.render(course)
    index = files["index.html"]
    for lesson in course["lessons"]:
        assert f'href="{course_mod.lesson_file(lesson["number"])}"' in index
    page = files["lesson-01.html"]
    assert "@media print" in page and "break-before:page" in page
    assert "Check yourself" in page and "Answers" in page
    assert "http" not in page.replace("https://", "").split("<style>")[0]


def test_report_from_another_corpus_version_is_refused(tmp_path: Path) -> None:
    report = json.loads(REPORT.read_text("utf-8"))
    report["source"]["sha256"] = "0" * 64
    bad = tmp_path / "r.json"
    bad.write_text(json.dumps(report), "utf-8")
    with pytest.raises(course_mod.CourseError, match="another version"):
        course_mod.build(CORPUS, bad)


def test_cli_writes_the_course_and_removes_stale_lessons(tmp_path: Path) -> None:
    out = tmp_path / "course"
    out.mkdir()
    (out / "lesson-99.html").write_text("stale", "utf-8")
    assert main(["course", "--corpus", str(CORPUS), "--report", str(REPORT), "-o", str(out)]) == 0
    assert not (out / "lesson-99.html").exists()
    assert (out / "index.html").read_bytes() == (COMMITTED / "index.html").read_bytes()
    assert main(["course", "--corpus", str(tmp_path / "missing.txt"), "-o", str(out)]) == 2


def test_cli_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        main(["course", "--corpus", str(CORPUS), "--report", str(REPORT), "--format", "json"]) == 0
    )
    data = json.loads(capsys.readouterr().out)
    assert data["schema"] == course_mod.SCHEMA and data["totals"]["lines"] == 860
