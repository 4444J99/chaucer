"""Metrical profile: definitions, per-text counts, corpus figures, committed files and CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from chaucer import metrics, reader
from chaucer.cli import main
from chaucer.corpus import ingest, parse_corpus

ROOT = Path(__file__).parent.parent
OUT = ROOT / "corpus" / "metre"
METHODS = ROOT / "docs" / "metrical-profile-methods.md"


def _inputs():
    out = []
    for stem, short in reader.STEMS.items():
        path = ROOT / "corpus" / f"{stem}.txt"
        data = path.read_bytes()
        report = json.loads((ROOT / "corpus" / f"{stem}.report.json").read_text("utf-8"))
        out.append((short, parse_corpus(data, stem), report, data))
    return out


@pytest.fixture(scope="module")
def built():
    return metrics.build(_inputs())


def _titles():
    return {short: reader.TITLES[stem] for stem, short in reader.STEMS.items()}


def test_end_stopped_reads_skeat_punctuation():
    assert metrics.end_stopped("The droghte of Marche hath perced to the rote,")
    assert not metrics.end_stopped("Whan that Aprille with his shoures sote")
    # closing quotes, parentheses, italics and brackets are stepped over
    assert metrics.end_stopped("(So priketh hem nature in hir corages):")
    assert metrics.end_stopped("'Now telle on, sir.'")
    assert metrics.end_stopped("he seyde, _benedicite_!_")
    assert metrics.end_stopped("Til on a day----")
    assert not metrics.end_stopped("(And palmers for to seken straunge strondes)")


def test_window_repetition_is_one_minus_moving_type_token_ratio():
    assert metrics.window_repetition(["a"] * 39) is None
    assert metrics.window_repetition([str(i) for i in range(50)]) == 0.0
    words = ["a", "b", "a", "b"]
    # windows of 2: (a,b) (b,a) (a,b): every window has 2 distinct words
    assert metrics.window_repetition(words, 2) == 0.0
    # windows of 3: (a,b,a) (b,a,b): 2 of 3 distinct
    assert metrics.window_repetition(words, 3) == round(1 - 2 / 3, 4)


def test_wilson_interval():
    assert metrics.wilson(0, 0) is None
    lo, hi = metrics.wilson(50, 100)
    assert lo < 0.5 < hi and round(lo, 3) == 0.404 and round(hi, 3) == 0.596
    assert metrics.wilson(0, 10)[0] == 0.0


def test_counts_match_their_sources(built):
    for short, lines, report, _ in _inputs():
        t = built["by_text"][short]
        m = t["metrics"]
        assert t["verse_lines"] == len(lines) == report["summary"]["total"]
        assert m["regular"]["count"] == report["summary"]["passed"]
        causes = report["causes"]
        for key in ("headless", "broken_backed"):
            assert m[key]["count"] == causes.get(key, {}).get("count", 0)
        assert m["elision"]["before_vowel"] + m["elision"]["before_h"] == m["elision"]["count"]
        assert m["rhyme_repetition"]["of"] == t["rhyme_positions"]
        assert m["identical_rhyme"]["of"] == t["rhyme_pairs"]
        # every proportion's interval contains its value
        for key in metrics.PROPORTIONS:
            lo, hi = m[key]["ci95"]
            assert lo <= m[key]["value"] <= hi
        assert len(t["largest_deviations"]) == metrics.TOP_DEVIATIONS


def test_the_general_prologue_by_hand(built):
    m = built["by_text"]["gp"]["metrics"]
    assert (m["regular"]["count"], m["regular"]["of"]) == (676, 860)
    assert m["headless"]["count"] == 2
    # GP.1 runs on; GP.858 is the last line of its part and is not counted
    assert m["enjambment"]["of"] == 859
    assert (m["enjambment"]["count"], m["feminine"]["count"]) == (91, 503)


def test_corpus_figures(built):
    c = built["corpus"]
    assert (c["verse_lines"], c["rhyme_pairs"]) == (17397, 9031)
    values = {k: c["metrics"][k]["value"] for k in metrics.KEYS}
    assert values == {
        "regular": 0.7374,
        "headless": 0.0006,
        "broken_backed": 0.0003,
        "feminine": 0.5581,
        "enjambment": 0.1549,
        "elision": 0.5338,
        "final_e": 0.0838,
        "rhyme_repetition": 0.3661,
        "rhyme_repetition_window": 0.0457,
        "identical_rhyme": 0.006,
    }
    s = c["spread"]
    assert (s["regular"]["min"], s["regular"]["max"]) == (0.6555, 0.8542)
    assert (s["feminine"]["min"], s["feminine"]["max"]) == (0.4082, 0.6856)
    assert (s["enjambment"]["min"], s["enjambment"]["max"]) == (0.0855, 0.2473)
    by = built["by_text"]
    assert by["fkl"]["metrics"]["regular"]["value"] == 0.6555
    assert by["ck"]["metrics"]["feminine"]["value"] == 0.4082
    assert by["cl"]["metrics"]["feminine"]["value"] == 0.6856
    assert by["rv"]["metrics"]["enjambment"]["value"] == 0.0855
    assert by["cl"]["metrics"]["enjambment"]["value"] == 0.2473
    assert by["mel"]["metrics"]["regular"]["value"] == 0.8542
    assert by["cl"]["largest_deviations"] == ["enjambment", "final_e", "broken_backed"]


def test_differences_are_against_the_corpus_and_the_texts(built):
    c = built["corpus"]
    for t in built["by_text"].values():
        for key in metrics.KEYS:
            v = t["metrics"][key]["value"]
            assert t["differs"][key]["minus_corpus"] == round(v - c["metrics"][key]["value"], 4)
    # z-scores sum to about zero across the texts
    for key in metrics.KEYS:
        assert abs(sum(t["differs"][key]["z"] for t in built["by_text"].values())) < 0.1


def test_every_metric_is_defined_in_the_methods_note(built):
    note = METHODS.read_text("utf-8")
    for key in metrics.KEYS:
        assert f"`{key}`" in note
        assert key in built["method"]["metrics"]
    assert built["method"]["limits"]


def test_build_refuses_stale_reports_and_mismatched_scans():
    short, lines, report, data = _inputs()[4]
    with pytest.raises(metrics.MetricsError, match="stale"):
        metrics.build([(short, lines, report, data + b"\n")])
    with pytest.raises(metrics.MetricsError, match="same text id"):
        metrics.build([(short, lines, report, data)] * 2)
    text = (
        b"X.1\tWhan that Aprille with his shoures sote\n"
        b"X.2\tThe droghte of Marche hath perced to the rote,\n"
    )
    rep = ingest(text, "x.txt", "x")
    rep["lines"][0]["syllables"] += 1
    with pytest.raises(metrics.MetricsError, match="another lexicon"):
        metrics.build([("x", parse_corpus(text, "x"), rep, text)])


def test_a_small_text_by_hand():
    text = (
        b"X.1\tWhan that Aprille with his shoures sote\n"
        b"X.2\tThe droghte of Marche hath perced to the rote,\n"
        b"X.3\tAnd bathed every veyne in swich licour,\n"
        b"X.4\tOf which vertu engendred is the rote;\n"
    )
    rep = ingest(text, "x.txt", "x")
    p = metrics.build([("x", parse_corpus(text, "x"), rep, text)])
    m = p["by_text"]["x"]["metrics"]
    assert (m["enjambment"]["count"], m["enjambment"]["of"]) == (1, 3)
    assert (m["rhyme_repetition"]["count"], m["rhyme_repetition"]["of"]) == (1, 4)
    assert (m["identical_rhyme"]["count"], m["identical_rhyme"]["of"]) == (0, 2)
    assert m["rhyme_repetition_window"]["value"] is None
    # droghte, Marche and veyne elide or not: droghte before "of" elides
    assert m["elision"]["before_vowel"] >= 1
    assert p["by_text"]["x"]["top_rhyme_words"] == [["rote", 2]]


def test_committed_files_equal_a_fresh_build(built):
    assert (OUT / "metrical_profile.json").read_text("utf-8") == metrics.dumps(built), (
        "corpus/metre is out of date: run `chaucer metrical-profile`"
    )
    assert (OUT / "index.html").read_text("utf-8") == metrics.render_html(built, _titles())


def test_page_is_self_contained(built):
    page = metrics.render_html(built, _titles())
    assert "<script" not in page and "http" not in page
    assert page.count('<section><h3 id="t-') == 25
    assert "prefers-color-scheme:dark" in page


def test_cli_writes_and_prints(tmp_path, capsys):
    paths = [str(ROOT / "corpus" / f"{s}.txt") for s in ("chaucer_gp_skeat", "chaucer_ck_skeat")]
    assert main(["metrical-profile", *paths, "-o", str(tmp_path)]) == 0
    data = json.loads((tmp_path / "metrical_profile.json").read_text("utf-8"))
    assert data["texts"] == ["gp", "ck"]
    assert (tmp_path / "index.html").read_text("utf-8").startswith("<!doctype html>")
    capsys.readouterr()
    assert main(["metrical-profile", *paths, "--format", "text"]) == 0
    out = capsys.readouterr().out
    assert "The General Prologue:" in out and out.splitlines()[0].split()[0] == "text"
    assert main(["metrical-profile", str(tmp_path / "missing.txt")]) == 2
