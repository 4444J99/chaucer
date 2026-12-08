"""The graded courses through the General Prologue and the Knight's Tale: coverage of every line,
new words across both courses, answers from the data."""

from __future__ import annotations

import copy
import html
import itertools
import json
import re
from pathlib import Path

import pytest

from chaucer import course as course_mod
from chaucer import glossary as glossary_mod
from chaucer import pronunciation as pron_mod
from chaucer import rhyme as rhyme_mod
from chaucer.cli import main
from chaucer.corpus import parse_corpus, rhyme_pairs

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
            if g is None or not g.source:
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
            moved = _rhyme_stress(CORPUS).get(row["ref"])
            li = pron_mod.transcribe_line(row["text"], ref=row["ref"], rhyme_stress=moved)
            assert any(w.word == ex["form"] and r["id"] in w.rules for w in li.words)


_MOVED: dict = {}


def _rhyme_stress(path: Path) -> dict:
    """``ref -> reading`` for the lines of ``path`` whose rhyme word takes rhyme_stress."""
    if path not in _MOVED:
        _MOVED[path] = pron_mod.rhyme_analysis(parse_corpus(path.read_bytes(), path.stem))[1]
    return _MOVED[path]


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
    assert sum(lesson["metre"]["passed"] for lesson in course["lessons"]) == 685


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
    on_disk = sorted(p.name for p in COMMITTED.iterdir() if p.is_file())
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


def test_report_scanned_with_another_lexicon_is_refused(tmp_path: Path) -> None:
    from chaucer.corpus import ingest
    from chaucer.middle_english.lexicon import LexEntry

    lexicon = {"aprille": LexEntry(core=1, final_e=False)}
    with pytest.raises(course_mod.CourseError, match=r"GP\.1: .* 11 syllables .* 9"):
        course_mod.build(CORPUS, REPORT, lexicon=lexicon, root=ROOT)
    # a report made with the same lexicon is accepted, and the lesson says what it says
    made = tmp_path / "r.json"
    data = CORPUS.read_bytes()
    made.write_text(json.dumps(ingest(data, CORPUS.name, CORPUS.stem, lexicon)), "utf-8")
    built = course_mod.build(CORPUS, made, lexicon=lexicon, root=ROOT)
    failing = {f["ref"]: f for f in built["lessons"][0]["metre"]["failing"]}
    assert failing["GP.1"]["syllables"] == 9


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


# ---------------------------------------------------------------------------
# The Knight's Tale course, continuing the General Prologue course
# ---------------------------------------------------------------------------

KNT = course_mod.TEXTS["knt"]
KNT_CORPUS = ROOT / KNT.corpus
KNT_REPORT = ROOT / KNT.report
KNT_COMMITTED = ROOT / KNT.output


@pytest.fixture(scope="module")
def knt() -> dict:
    return course_mod.build(text="knt", root=ROOT)


@pytest.fixture(scope="module")
def knt_lines() -> list:
    return parse_corpus(KNT_CORPUS.read_bytes(), KNT_CORPUS.stem)


def test_knt_every_line_is_in_exactly_one_lesson_in_order(knt: dict, knt_lines: list) -> None:
    refs = [r["ref"] for lesson in knt["lessons"] for r in lesson["lines"]]
    assert refs == [line.ref for line in knt_lines]
    assert len(refs) == len(set(refs)) == 2250
    assert refs[0] == "KnT.859" and refs[-1] == "KnT.3108"
    for lesson in knt["lessons"]:
        assert course_mod.MIN_LINES <= len(lesson["lines"]) <= course_mod.MAX_LINES
        assert lesson["start"] == lesson["lines"][0]["ref"]
        assert lesson["end"] == lesson["lines"][-1]["ref"]
    assert [lesson["number"] for lesson in knt["lessons"]] == list(
        range(1, len(knt["lessons"]) + 1)
    )
    assert knt["text"] == "knt" and knt["totals"]["lines"] == 2250


def test_knt_lessons_follow_skeats_parts(knt: dict, knt_lines: list) -> None:
    # Skeat's rubrics EXPLICIT PRIMA / SECUNDA / TERCIA PARS stand before A 1355, 1881, 2483.
    assert [p for p, _t in course_mod.KNT_PARTS] == ["KnT.859", "KnT.1355", "KnT.1881", "KnT.2483"]
    assert knt["parts"] == [
        {"title": "Part One", "start": "KnT.859", "end": "KnT.1354"},
        {"title": "Part Two", "start": "KnT.1355", "end": "KnT.1880"},
        {"title": "Part Three", "start": "KnT.1881", "end": "KnT.2482"},
        {"title": "Part Four", "start": "KnT.2483", "end": "KnT.3108"},
    ]
    assert "EXPLICIT PRIMA PARS" in knt["parts_source"]
    starts = {lesson["start"] for lesson in knt["lessons"]}
    ends = {lesson["end"] for lesson in knt["lessons"]}
    for part in knt["parts"]:
        assert part["start"] in starts and part["end"] in ends
        inside = [x for x in knt["lessons"] if part["start"] <= x["start"] <= part["end"]]
        assert all(x["title"].startswith(part["title"] + " (") for x in inside)


def test_knt_cuts_close_a_rhyme_pair_at_a_sentence_end(knt: dict, knt_lines: list) -> None:
    seconds = {b.ref for _a, b in rhyme_pairs(knt_lines)}
    text = {line.ref: line.text for line in knt_lines}
    mid = []
    for lesson in knt["lessons"]:
        assert lesson["end"] in seconds, lesson["end"]
        if not course_mod.SENTENCE_END.search(text[lesson["end"]]):
            mid.append(lesson["end"])
    # Only where no sentence ends at a couplet close within MAX_LINES lines.
    assert mid == ["KnT.1484", "KnT.1932", "KnT.2692", "KnT.2932"]
    assert knt["mid_sentence_cuts"] == mid
    assert (
        "all but 4: KnT.1484, KnT.1932, KnT.2692, KnT.2932" in course_mod.render(knt)["index.html"]
    )
    for ref in mid:
        lesson = next(x for x in knt["lessons"] if x["end"] == ref)
        assert len(lesson["lines"]) >= course_mod.MIN_LINES


@pytest.mark.parametrize("max_lines", [6, 12, 30, 60])
def test_knt_cutting_respects_the_limit_for_any_size(knt_lines: list, max_lines: int) -> None:
    ps = course_mod.passages(knt_lines, [], max_lines, course_mod.KNT_PARTS)
    assert ps[0].start == 0 and ps[-1].end == len(knt_lines)
    for a, b in itertools.pairwise(ps):
        assert a.end == b.start
    # min = max = 6 leaves no way at couplet closes, so the even-split cutting is used, as in GP
    assert all(0 < p.end - p.start <= max(max_lines, course_mod.MIN_LINES * 2) for p in ps)
    if max_lines >= 2 * course_mod.MIN_LINES:
        assert all(course_mod.MIN_LINES <= p.end - p.start <= max_lines for p in ps)
    starts = {p.start for p in ps}
    assert {i for i, x in enumerate(knt_lines) if x.ref in dict(course_mod.KNT_PARTS)} <= starts


def test_parts_must_be_in_the_text_and_in_order(knt_lines: list) -> None:
    with pytest.raises(course_mod.CourseError, match="not in the text"):
        course_mod.part_spans(knt_lines, (("KnT.859", "One"), ("KnT.9999", "Two")))
    with pytest.raises(course_mod.CourseError, match="in order"):
        course_mod.part_spans(knt_lines, (("KnT.1355", "Two"), ("KnT.859", "One")))
    with pytest.raises(course_mod.CourseError, match="in order"):
        course_mod.part_spans(knt_lines, (("KnT.1355", "Two"),))


def test_sentence_cutting_without_a_way_returns_none(knt_lines: list) -> None:
    passage = course_mod.Passage("P", 0, 40)
    assert course_mod._cut_at_sentences(passage, set(), set(), 30) is None
    assert course_mod._cut_at_sentences(passage, set(), set(), 40) == [passage]


def test_knt_new_words_are_new_across_both_courses(course: dict, knt: dict) -> None:
    seed = glossary_mod.load_seed()
    gp_forms = {w["form"] for x in course["lessons"] for w in x["words"]["new"]}
    seen = set(gp_forms)
    introduced: list[str] = []
    for lesson in knt["lessons"]:
        passage = {f for r in lesson["lines"] for f in glossary_mod.words(r["text"])}
        new = [w["form"] for w in lesson["words"]["new"]]
        assert set(new) == passage - seen
        assert not set(new) & gp_forms
        known = sum(1 for r in lesson["lines"] for f in glossary_mod.words(r["text"]) if f in seen)
        assert lesson["words"]["known_tokens"] == known
        for w in lesson["words"]["new"]:
            g = seed.get(w["form"])
            if g is None or not g.source:
                assert w["status"] == glossary_mod.UNVERIFIED and w["gloss"] is None
            else:
                assert w["gloss"] == g.gloss
        counts = [w["count_in_text"] for w in lesson["words"]["new"]]
        assert counts == sorted(counts, reverse=True)
        introduced += new
        seen |= passage
    assert len(introduced) == len(set(introduced))
    knt_forms = {
        f
        for line in parse_corpus(KNT_CORPUS.read_bytes(), "k")
        for f in glossary_mod.words(line.text)
    }
    assert set(introduced) == knt_forms - gp_forms
    assert knt["lessons"][0]["words"]["known_share"] > 0.5  # the GP course's words are known
    assert knt["continues"] == [
        {
            "text": "gp",
            "forms": len(gp_forms),
            "rules": course["totals"]["rules_used"],
            "features": len(
                {f["feature"] for x in course["lessons"] for f in x["metre"]["new_features"]}
            ),
        }
    ]


def test_knt_rules_and_features_are_new_across_both_courses(
    course: dict, knt: dict, knt_lines: list
) -> None:
    _gp_forms, gp_rules, gp_features = course_mod.met_in(course)
    _forms, rules, features = course_mod.met_in(knt)
    assert not rules & gp_rules and not features & gp_features
    assert rules <= {r.id for r in pron_mod.RULES}
    used = {
        rid for li in pron_mod.transcribe_text(knt_lines, []) for w in li.words for rid in w.rules
    }
    assert knt["totals"]["rules_used"] == len(used)
    assert rules == used - gp_rules
    for lesson in knt["lessons"]:
        for r in lesson["pronunciation"]["new_rules"]:
            row = next(x for x in lesson["lines"] if x["ref"] == r["example"]["ref"])
            li = pron_mod.transcribe_line(row["text"], ref=row["ref"])
            assert any(w.word == r["example"]["form"] and r["id"] in w.rules for w in li.words)
        assert set(lesson["pronunciation"]["rules_again"]) <= gp_rules | rules


def test_knt_ipa_is_the_committed_pronunciation(knt: dict) -> None:
    rows = (ROOT / "corpus/ipa/knt.tsv").read_text("utf-8").splitlines()
    committed = {r.split("\t")[0]: r.split("\t")[3] for r in rows[2:]}
    assert len(committed) == 2250
    for lesson in knt["lessons"]:
        for r in lesson["lines"]:
            assert r["ipa"] == committed[r["ref"]], r["ref"]


def test_knt_metre_matches_the_committed_report(knt: dict) -> None:
    report = {r["ref"]: r for r in json.loads(KNT_REPORT.read_text("utf-8"))["lines"]}
    for lesson in knt["lessons"]:
        m = lesson["metre"]
        rows = [report[r["ref"]] for r in lesson["lines"]]
        assert m["passed"] == sum(r["ok"] for r in rows)
        assert m["masculine"] + m["feminine"] == m["passed"]
        assert [f["ref"] for f in m["failing"]] == [r["ref"] for r in rows if not r["ok"]]
        for f in m["failing"]:
            assert f["cause"] == report[f["ref"]]["cause"]["cause"]
    assert sum(x["metre"]["passed"] for x in knt["lessons"]) == sum(
        r["ok"] for r in report.values()
    )


def test_knt_answers_come_from_the_data(knt: dict) -> None:
    report = {r["ref"]: r for r in json.loads(KNT_REPORT.read_text("utf-8"))["lines"]}
    seed = glossary_mod.load_seed()
    rhymes = {
        p["a"]["ref"]: p
        for p in rhyme_mod.build([("knt", parse_corpus(KNT_CORPUS.read_bytes(), "k"))])["pairs"]
    }
    kinds = set()
    for lesson in knt["lessons"]:
        assert 4 <= len(lesson["questions"]) <= 7
        refs = {r["ref"] for r in lesson["lines"]}
        text = {r["ref"]: r["text"] for r in lesson["lines"]}
        new = {w["form"] for w in lesson["words"]["new"]}
        for q in lesson["questions"]:
            assert q["ref"] in refs and q["answer"] and q["question"]
            assert "None" not in q["answer"]
            kinds.add(q["source"])
            if q["source"] == "scansion report":
                row = report[q["ref"]]
                assert q["answer"] == f"{row['syllables']} syllables; a {row['kind']} ending."
            elif q["source"] == "glossary seed":
                form = q["question"].split("*")[1]
                assert seed[form].gloss in q["answer"]
            elif q["source"] == "scansion report (failure causes)":
                assert report[q["ref"]]["cause"]["cause"] in q["answer"]
            elif q["source"] == "pronunciation rules":
                token = q["question"].split("*")[1]
                li = pron_mod.transcribe_line(text[q["ref"]], ref=q["ref"])
                w = next(w for w in li.words if w.word == token.lower())
                assert q["answer"].startswith(f"[{w.ipa}]. ")
                if not lesson["pronunciation"]["new_rules"]:
                    assert w.word in new
                    assert all(f"`{r}`" in q["answer"] for r in w.rules)
            elif q["source"] == "rhyme index":
                pr = rhymes[q["ref"]]
                assert f"*{pr['b']['word']}* ({pr['b']['ref']})" in q["answer"]
                if pr["sound"] is not None:
                    assert f"on [{pr['sound']}]" in q["answer"]
    assert kinds == {
        "scansion report",
        "scansion",
        "glossary seed",
        "pronunciation rules",
        "rhyme index",
        "scansion report (failure causes)",
    }


def test_knt_same_input_gives_the_same_bytes(knt: dict) -> None:
    again = course_mod.build(text="knt", root=ROOT)
    assert course_mod.render(knt) == course_mod.render(again)


def test_knt_committed_course_matches_a_fresh_build(knt: dict) -> None:
    files = course_mod.render(knt)
    on_disk = sorted(p.name for p in KNT_COMMITTED.iterdir())
    assert on_disk == sorted(files)
    for name, content in files.items():
        assert (KNT_COMMITTED / name).read_text("utf-8") == content, name


def test_gp_course_is_unchanged_by_the_continuation(course: dict) -> None:
    assert "continues" not in course and "parts" not in course
    files = course_mod.render(course)
    assert "Knight" not in files["index.html"] and "knt/" not in files["index.html"]
    assert all("Knight's Tale" not in files[f] for f in files if f.startswith("lesson-"))


def test_knt_pages_link_both_courses_the_reader_and_each_lesson(knt: dict) -> None:
    files = course_mod.render(knt)
    index = files["index.html"]
    assert 'href="../index.html">Reading the General Prologue</a>' in index
    assert "Reading the Knight&#x27;s Tale</b> (this course)" in index
    for lesson in knt["lessons"]:
        assert f'href="{course_mod.lesson_file(lesson["number"])}"' in index
    first = files["lesson-01.html"]
    assert '<a href="../index.html">&larr; The General Prologue</a>' in first
    assert 'href="../../reader/knt.html#KnT.859"' in first
    assert "In the KnT" in first and "The Knight&#x27;s Tale, KnT.859" in first
    assert "@media print" in first and "break-before:page" in first
    assert (ROOT / "corpus/reader/knt.html").is_file()
    assert 'id="KnT.859"' in (ROOT / "corpus/reader/knt.html").read_text("utf-8")
    last = files[course_mod.lesson_file(len(knt["lessons"]))]
    assert "Lesson " + str(len(knt["lessons"]) - 1) in last


def test_unknown_text_is_refused() -> None:
    with pytest.raises(course_mod.CourseError, match="no course"):
        course_mod.build(text="nope", root=ROOT)


def test_cli_writes_the_knt_course(tmp_path: Path) -> None:
    out = tmp_path / "knt"
    assert main(["course", "--text", "knt", "-o", str(out)]) == 0
    assert (out / "index.html").read_bytes() == (KNT_COMMITTED / "index.html").read_bytes()
    assert (out / "lesson-01.html").read_bytes() == (KNT_COMMITTED / "lesson-01.html").read_bytes()
    with pytest.raises(SystemExit):
        main(["course", "--text", "nope"])


def test_cli_knt_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["course", "--text", "knt", "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["text"] == "knt" and data["totals"]["lines"] == 2250
    assert data["continues"][0]["text"] == "gp"


# ---------------------------------------------------------------------------
# The Miller's Prologue and Tale, continuing both earlier courses
# ---------------------------------------------------------------------------

MIL = course_mod.TEXTS["mil"]
MIL_CORPUS = ROOT / MIL.corpus
MIL_COMMITTED = ROOT / MIL.output


@pytest.fixture(scope="module")
def mil() -> dict:
    return course_mod.build(text="mil", root=ROOT)


def test_mil_covers_every_line_and_follows_skeats_divisions(mil: dict) -> None:
    lines = parse_corpus(MIL_CORPUS.read_bytes(), MIL_CORPUS.stem)
    refs = [row["ref"] for lesson in mil["lessons"] for row in lesson["lines"]]
    assert refs == [line.ref for line in lines]
    assert len(refs) == len(set(refs)) == 746
    assert mil["parts"] == [
        {"title": "The Miller's Prologue", "start": "MilP.3109", "end": "MilP.3186"},
        {"title": "The Miller's Tale", "start": "MilT.3187", "end": "MilT.3854"},
    ]
    assert "Skeat" in mil["parts_source"] and "vol. 4" in mil["parts_source"]
    starts = {lesson["start"] for lesson in mil["lessons"]}
    assert {"MilP.3109", "MilT.3187"} <= starts


def test_mil_continues_gp_and_knt_without_reintroducing_material(
    course: dict, knt: dict, mil: dict
) -> None:
    prior_forms, prior_rules, prior_features = (
        left | right
        for left, right in zip(course_mod.met_in(course), course_mod.met_in(knt), strict=True)
    )
    mil_forms, mil_rules, mil_features = course_mod.met_in(mil)
    assert not mil_forms & prior_forms
    assert not mil_rules & prior_rules
    assert not mil_features & prior_features
    assert [row["text"] for row in mil["continues"]] == ["gp", "knt"]


def test_mil_course_is_deterministic_and_matches_committed_files(mil: dict) -> None:
    assert course_mod.render(mil) == course_mod.render(course_mod.build(text="mil", root=ROOT))
    files = course_mod.render(mil)
    assert sorted(path.name for path in MIL_COMMITTED.iterdir()) == sorted(files)
    for name, content in files.items():
        assert (MIL_COMMITTED / name).read_text("utf-8") == content, name


def test_mil_committed_course_matches_a_fresh_build(mil: dict) -> None:
    files = course_mod.render(mil)
    assert {path.name for path in MIL_COMMITTED.iterdir()} == set(files)
    assert all((MIL_COMMITTED / name).read_text("utf-8") == data for name, data in files.items())


def test_cli_writes_mil_course(tmp_path: Path) -> None:
    out = tmp_path / "mil"
    assert main(["course", "--text", "mil", "-o", str(out)]) == 0
    assert (out / "course.json").read_bytes() == (MIL_COMMITTED / "course.json").read_bytes()


def test_a_gloss_needs_a_printed_citation(mil: dict) -> None:
    seed = glossary_mod.load_seed()
    for lesson in mil["lessons"]:
        for w in lesson["words"]["new"]:
            g = seed.get(w["form"])
            if g is None or not g.source:
                assert w["gloss"] is None and w["status"] == glossary_mod.UNVERIFIED, w["form"]
    unsourced = {"nicholas", "absolon"}
    shown = {w["form"]: w for x in mil["lessons"] for w in x["words"]["new"]}
    assert all(shown[f]["gloss"] is None for f in unsourced & shown.keys())
    assert mil["totals"]["glossed_forms"] <= sum(1 for g in seed.values() if g.source)


def test_cited_only_strips_an_unsourced_gloss() -> None:
    row = {"status": glossary_mod.SEEDED, "lemma": "x", "pos": "n", "gloss": "y", "source": None}
    assert course_mod._cited_only(row)["gloss"] is None
    cited = {**row, "source": "Skeat, p. 1"}
    assert course_mod._cited_only(cited) is cited


def test_feminine_ending_is_defined_by_the_validator_not_a_written_e() -> None:
    text = course_mod.FEATURES["feminine"]
    assert "-er" in text and "brother" in text and "kept at the line end" in text


def test_a_feminine_line_names_the_count_its_ending_accepts(mil: dict) -> None:
    lesson = mil["lessons"][3]
    detail = next(
        c["detail"] for c in lesson["pronunciation"]["conflicts"] if c["ref"] == "MilT.3196"
    )
    assert "10 needed (or 11 with its feminine ending)" in detail


def test_a_failing_line_lists_all_its_evidence_and_the_spelling_variant(mil: dict) -> None:
    by_ref = {f["ref"]: f for x in mil["lessons"] for f in x["metre"]["failing"]}
    assert len(by_ref["MilP.3173"]["evidence"]) == 2
    f = by_ref["MilP.3173"]
    li = re.search(r"<li>MilP\.3173, .*?</li>", course_mod.render_lesson(mil, 3))
    assert li is not None
    assert f": {html.escape('; '.join(f['evidence']), quote=True)}" in li.group(0)
    assert all(html.escape(item, quote=True) in li.group(0) for item in f["evidence"])
    assert "; " in li.group(0)
    taught = re.search(r"<li>MilT\.3369, .*?</li>", course_mod.render_lesson(mil, 10))
    assert taught is not None
    assert "with them the line counts 10 syllables and scans" in taught.group(0)
    assert by_ref["MilT.3369"]["with_spelling_variants"]["syllables"] == 10
    assert [w["word"] for w in by_ref["MilT.3369"]["with_spelling_variants"]["words"]] == ["Iohn"]
    assert "such as Iohn [dʒɔːn]; with them" in taught.group(0)


def test_the_spelling_variant_note_names_the_word_that_changed_the_count(mil: dict) -> None:
    for x in mil["lessons"]:
        for f in x["metre"]["failing"]:
            v = f.get("with_spelling_variants")
            if v:
                assert v["words"], f["ref"]
    changed = copy.deepcopy(mil)
    f = next(
        f for x in changed["lessons"] for f in x["metre"]["failing"] if f["ref"] == "MilT.3369"
    )
    f["with_spelling_variants"]["words"] = [
        {"word": "Iohn", "ipa": "dʒɔːn"},
        {"word": "X", "ipa": "ks"},
    ]
    assert course_mod._variant_examples(f["with_spelling_variants"]["words"]) == (
        "such as Iohn [dʒɔːn], X [ks]"
    )
    assert course_mod._variant_examples([]) == "in this line"


def test_rhyme_notes_show_the_keys_the_index_compared(mil: dict) -> None:
    for x in mil["lessons"]:
        for note in x["metre"]["rhymes_to_note"]:
            assert len(note["keys"]) == 2
    page = course_mod.render_lesson(mil, 17)
    assert "the rhyme index compared the keys" in page


def test_a_repeated_word_names_the_occurrence_asked_about(mil: dict) -> None:
    ask = [q for x in mil["lessons"] for q in x["questions"] if "MilT.3271" in q["question"]]
    assert any("*sire*, the one before *so*" in q["question"] for q in ask)
    answers = [q["answer"] for x in mil["lessons"] for q in x["questions"]]
    assert all(not a.startswith("Sounded:") for a in answers)


def test_the_miller_index_names_both_earlier_courses(mil: dict) -> None:
    page = course_mod.render_index(mil)
    assert "the earlier courses" in page
    assert "1 pronunciation rule and 1 metrical feature first met" in page
    assert " 1 pronunciation rules" not in page and " 1 metrical features" not in page


# ---------------------------------------------------------------------------
# The Reeve's Prologue and Tale, continuing the General Prologue, Knight's and Miller's courses
# ---------------------------------------------------------------------------

RV = course_mod.TEXTS["rv"]
RV_CORPUS = ROOT / RV.corpus
RV_COMMITTED = ROOT / RV.output


@pytest.fixture(scope="module")
def rv() -> dict:
    return course_mod.build(text="rv", root=ROOT)


def test_rv_covers_every_line_and_follows_skeats_divisions(rv: dict) -> None:
    lines = parse_corpus(RV_CORPUS.read_bytes(), RV_CORPUS.stem)
    refs = [row["ref"] for lesson in rv["lessons"] for row in lesson["lines"]]
    assert refs == [line.ref for line in lines]
    assert len(refs) == len(set(refs)) == 470
    assert rv["parts"] == [
        {"title": "The Reeve's Prologue", "start": "RvP.3855", "end": "RvP.3920"},
        {"title": "The Reeve's Tale", "start": "RvT.3921", "end": "RvT.4324"},
    ]
    assert "Skeat" in rv["parts_source"] and "vol. 4" in rv["parts_source"]
    starts = {lesson["start"] for lesson in rv["lessons"]}
    assert {"RvP.3855", "RvT.3921"} <= starts


def test_rv_continues_gp_knt_and_mil_without_reintroducing_material(
    course: dict, knt: dict, mil: dict, rv: dict
) -> None:
    prior_forms, prior_rules, prior_features = (
        a | b | c
        for a, b, c in zip(
            course_mod.met_in(course),
            course_mod.met_in(knt),
            course_mod.met_in(mil),
            strict=True,
        )
    )
    rv_forms, rv_rules, rv_features = course_mod.met_in(rv)
    assert not rv_forms & prior_forms
    assert not rv_rules & prior_rules
    assert not rv_features & prior_features
    assert [row["text"] for row in rv["continues"]] == ["gp", "knt", "mil"]
    assert "the Miller&#x27;s Prologue and Tale" in course_mod.render_index(rv)


def test_rv_course_is_deterministic_and_matches_committed_files(rv: dict) -> None:
    assert course_mod.render(rv) == course_mod.render(course_mod.build(text="rv", root=ROOT))
    files = course_mod.render(rv)
    assert sorted(path.name for path in RV_COMMITTED.iterdir()) == sorted(files)
    for name, content in files.items():
        assert (RV_COMMITTED / name).read_text("utf-8") == content, name


def test_rv_committed_course_matches_a_fresh_build(rv: dict) -> None:
    files = course_mod.render(rv)
    assert {path.name for path in RV_COMMITTED.iterdir()} == set(files)
    assert all((RV_COMMITTED / name).read_text("utf-8") == data for name, data in files.items())


def test_cli_writes_rv_course(tmp_path: Path) -> None:
    out = tmp_path / "rv"
    assert main(["course", "--text", "rv", "-o", str(out)]) == 0
    assert (out / "course.json").read_bytes() == (RV_COMMITTED / "course.json").read_bytes()


def test_rv_glosses_need_a_printed_citation(rv: dict) -> None:
    seed = glossary_mod.load_seed()
    for lesson in rv["lessons"]:
        for w in lesson["words"]["new"]:
            g = seed.get(w["form"])
            if g is None or not g.source:
                assert w["gloss"] is None and w["status"] == glossary_mod.UNVERIFIED, w["form"]
    assert rv["totals"]["glossed_forms"] <= sum(1 for g in seed.values() if g.source)


# ---------------------------------------------------------------------------
# The Cook's Prologue and Tale, completing Fragment I (A 4325-4422)
# ---------------------------------------------------------------------------

CK = course_mod.TEXTS["ck"]
CK_CORPUS = ROOT / CK.corpus
CK_COMMITTED = ROOT / CK.output


@pytest.fixture(scope="module")
def ck() -> dict:
    return course_mod.build(text="ck", root=ROOT)


def test_ck_covers_every_line_and_follows_skeats_divisions(ck: dict) -> None:
    lines = parse_corpus(CK_CORPUS.read_bytes(), CK_CORPUS.stem)
    refs = [row["ref"] for lesson in ck["lessons"] for row in lesson["lines"]]
    assert refs == [line.ref for line in lines]
    assert len(refs) == len(set(refs)) == 98
    assert ck["parts"] == [
        {"title": "The Cook's Prologue", "start": "CkP.4325", "end": "CkP.4364"},
        {"title": "The Cook's Tale", "start": "CkT.4365", "end": "CkT.4422"},
    ]
    assert "Skeat" in ck["parts_source"] and "vol. 4" in ck["parts_source"]
    starts = {lesson["start"] for lesson in ck["lessons"]}
    assert {"CkP.4325", "CkT.4365"} <= starts


def test_ck_continues_all_four_earlier_courses_without_reintroducing_material(
    course: dict, knt: dict, mil: dict, rv: dict, ck: dict
) -> None:
    prior_forms, prior_rules, prior_features = (
        a | b | c | d
        for a, b, c, d in zip(
            course_mod.met_in(course),
            course_mod.met_in(knt),
            course_mod.met_in(mil),
            course_mod.met_in(rv),
            strict=True,
        )
    )
    ck_forms, ck_rules, ck_features = course_mod.met_in(ck)
    assert not ck_forms & prior_forms
    assert not ck_rules & prior_rules
    assert not ck_features & prior_features
    assert [row["text"] for row in ck["continues"]] == ["gp", "knt", "mil", "rv"]
    assert "the Reeve&#x27;s Prologue and Tale" in course_mod.render_index(ck)


def test_ck_course_is_deterministic_and_matches_committed_files(ck: dict) -> None:
    assert course_mod.render(ck) == course_mod.render(course_mod.build(text="ck", root=ROOT))
    files = course_mod.render(ck)
    assert sorted(path.name for path in CK_COMMITTED.iterdir()) == sorted(files)
    for name, content in files.items():
        assert (CK_COMMITTED / name).read_text("utf-8") == content, name


def test_ck_committed_course_matches_a_fresh_build(ck: dict) -> None:
    files = course_mod.render(ck)
    assert {path.name for path in CK_COMMITTED.iterdir()} == set(files)
    assert all((CK_COMMITTED / name).read_text("utf-8") == data for name, data in files.items())


def test_cli_writes_ck_course(tmp_path: Path) -> None:
    out = tmp_path / "ck"
    assert main(["course", "--text", "ck", "-o", str(out)]) == 0
    assert (out / "course.json").read_bytes() == (CK_COMMITTED / "course.json").read_bytes()


def test_ck_glosses_need_a_printed_citation(ck: dict) -> None:
    seed = glossary_mod.load_seed()
    for lesson in ck["lessons"]:
        for w in lesson["words"]["new"]:
            g = seed.get(w["form"])
            if g is None or not g.source:
                assert w["gloss"] is None and w["status"] == glossary_mod.UNVERIFIED, w["form"]
    assert ck["totals"]["glossed_forms"] <= sum(1 for g in seed.values() if g.source)


def test_ck_failing_lines_match_the_committed_report_and_name_their_evidence(ck: dict) -> None:
    report = json.loads((ROOT / CK.report).read_text("utf-8"))
    failing = {f["ref"]: f for x in ck["lessons"] for f in x["metre"]["failing"]}
    reported = {r["ref"] for r in report["lines"] if not r["ok"]}
    assert set(failing) == reported
    assert failing["CkT.4379"]["syllables"] == 9
    assert failing["CkT.4379"]["cause"] == "irregular"
    assert all(f["evidence"] for f in failing.values())
    page = course_mod.render_lesson(ck, 3)
    li = re.search(r"<li>CkT\.4379, .*?</li>", page)
    assert li is not None
    assert "9 syllables" in li.group(0)
