"""Full-length reconstruction: data, the committed folder, labels, scansion, scores, failures."""

from __future__ import annotations

import copy
import html
import json
import re
from pathlib import Path

import pytest

from chaucer import compose, fulltale, orders, reconstruct
from chaucer.cli import DEFAULT_FULL_DIR, full_tale_result, main
from chaucer.middle_english import scan_line, validate

ROOT = Path(__file__).parent.parent
FOLDER = ROOT / DEFAULT_FULL_DIR
DATA = ROOT / "src" / "chaucer" / "data" / "full_tales.json"


@pytest.fixture(scope="module")
def result():
    return full_tale_result(corpus_dir=ROOT / "corpus")


@pytest.fixture(scope="module")
def comp():
    catalogue = orders.load_catalogue()
    data = reconstruct.load_data(catalogue)
    return compose.load_composition(catalogue, data)


def test_committed_folder_equals_a_fresh_build(result):
    files = fulltale.folder_files(result)
    assert sorted(p.name for p in FOLDER.iterdir()) == sorted(files)
    for name, content in files.items():
        assert (FOLDER / name).read_text("utf-8") == content, name


def test_the_tale_is_at_least_200_lines_of_couplets_every_line_scanned(result):
    lines = result["lines"]
    assert len(lines) >= fulltale.MIN_LINES and len(lines) % 2 == 0
    assert [x["ref"] for x in lines] == [f"MR.{n}" for n in range(1, len(lines) + 1)]
    assert result["plan"]["verse_form"] == "heroic_couplet"
    for x in lines:
        verdict = validate(scan_line(x["text"]))
        assert x["scansion"]["ok"] == verdict.ok
        assert x["scansion"]["syllables"] == verdict.syllables
    meter = result["check"]["summary"]
    assert meter["total"] == len(lines)
    assert meter["passed"] == sum(x["scansion"]["ok"] for x in lines)


def test_every_line_is_labelled_with_its_sources_and_nothing_is_attributed(result):
    assert result["label"] == "machine reconstruction"
    for x in result["lines"]:
        assert x["label"] == "machine reconstruction"
        assert x["sources"]
        assert all(s.startswith(("analogue:", "chaucer-gp-skeat:")) for s in x["sources"])
    text = result["file"]
    assert text.startswith("# label: machine reconstruction\n")
    rows = [ln for ln in text.splitlines() if ln.startswith("# beat ")]
    assert len(rows) == len(result["plan"]["beats"])
    assert all("[machine reconstruction] after " in r for r in rows)
    assert not re.search(r"^#\s*(author|by|poet)\s*:", text, re.MULTILINE)
    assert "Chaucer" not in result["generator"]
    for name, content in fulltale.folder_files(result).items():
        assert "machine reconstruction" in content.lower(), name
    readme = fulltale.render_readme(result)
    assert "It is not by Geoffrey Chaucer and it is not the project owner's writing" in readme


def test_no_line_copies_any_committed_corpus_text(result):
    assert result["verbatim_in_any_corpus_text"] == []
    assert result["validation"]["verbatim_corpus_lines"] == []
    assert len(result["validation"]["corpus"]["texts"]) == 13


def test_the_check_resolves_every_source(result):
    resolved = set(result["check"]["sources"])
    assert {"analogue:gest-robyn-hode", "analogue:gamelyn"} <= resolved
    assert "chaucer-gp-skeat:GP.101-GP.117" in resolved


def test_failures_list_every_failing_line_with_reasons(result):
    report = {c["id"]: c for c in result["validation"]["criteria"]}
    failing = {f["ref"]: f for f in result["failures"]}
    for row in report["metre"]["measured"]["per_line"]:
        assert (not row["ok"]) == any(
            r["criterion"] == "metre" for r in failing.get(row["ref"], {"fails": []})["fails"]
        )
    for row in report["rhyme"]["measured"]["per_couplet"]:
        listed = [
            any(r["criterion"] == "rhyme" for r in failing.get(ref, {"fails": []})["fails"])
            for ref in row["refs"]
        ]
        expected = not (row["pair_attested"] and row["ipa_rhymes"])
        assert listed == [expected, expected]
    for row in report["final_e"]["measured"]["contrary_tokens"]:
        assert any(r["criterion"] == "final_e" for r in failing[row["ref"]]["fails"])
    unattested = {u["form"] for u in report["vocabulary"]["measured"]["unattested_types"]}
    for x in result["lines"]:
        has = any(w in unattested for w in fulltale.validation.words(x["text"]))
        listed = any(
            r["criterion"] == "vocabulary" for r in failing.get(x["ref"], {"fails": []})["fails"]
        )
        assert has == listed
    for f in result["failures"]:
        assert f["fails"] and all(r["reason"] for r in f["fails"])
    assert result["failure_counts"] == fulltale.failure_counts(result["failures"])
    # the numbers the README and the PR quote
    assert result["failure_counts"] == {
        "metre": 0,
        "final_e": 10,
        "rhyme": 110,
        "vocabulary": 73,
        "line_length": 0,
    }
    assert len(result["failures"]) == 137


def test_the_choice_of_pilgrim_is_the_longest_portrait_of_his_own(result):
    rows = result["evidence"]["choice"]["pilgrims"]
    assert len(rows) == 9
    own = [r for r in rows if r["portrait_shared_with"] == 0]
    best = max(own, key=lambda r: (r["portrait_lines"], r["general_prologue_quotations"]))
    assert best["key"] == result["evidence"]["teller"]["key"] == "yeoman-knights-servant"
    assert best["portrait_lines"] == 17 and best["general_prologue_quotations"] == 10
    shared = [r for r in rows if r["portrait_shared_with"]]
    assert {r["portrait_lines"] for r in shared} <= {1, 18}
    assert all(r["link_quotations"] == 0 for r in rows)
    sa = result["evidence"]["sources_analogues"]
    assert sa["general_prologue"] and sa["links"] == []


def test_page_is_readable_self_contained_and_labelled(result):
    page = (FOLDER / fulltale.PAGE_FILE).read_text("utf-8")
    assert "<script" not in page and "http" not in page
    assert '<meta name="viewport"' in page
    assert "Machine reconstruction." in page and html.escape(result["notice"]) in page
    for x in result["lines"]:
        assert f'id="{x["ref"]}"' in page
    assert page.count('<div class="ep">') == len(result["plan"]["beats"])
    assert f"Every line that fails a criterion ({len(result['failures'])})" in page


def _raw():
    return json.loads(DATA.read_text("utf-8"))


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda d: d.update(schema="x"), "schema"),
        (lambda d: d["tales"][0]["episodes"].__setitem__(slice(3, None), []), "at least 200"),
        (lambda d: d["tales"][0].update(analogue="nope"), "unknown analogue"),
        (lambda d: d["tales"][0]["episodes"][0]["sources"].append("KnT.900"), "not an analogue"),
        (lambda d: d["tales"][0]["episodes"][0]["sources"].append("analogue:x"), "unknown"),
        (lambda d: d["tales"][0]["episodes"][0]["couplets"].append(["one"]), "two non-empty"),
        (lambda d: d["tales"][0]["episodes"][1].update(id="prologue"), "repeat"),
    ],
)
def test_bad_data_is_refused(comp, mutate, message):
    raw = copy.deepcopy(_raw())
    mutate(raw)
    with pytest.raises(fulltale.FullTaleError, match=message):
        fulltale.validate_full_tales(raw, comp)


def test_a_line_with_no_scanning_reading_is_kept_and_reported():
    text, ok = fulltale._resolve("He was a forster [trewe|good]", None, set())
    assert (text, ok) == ("He was a forster trewe", False)
    text, ok = fulltale._resolve(
        "[He was a forster|He was a forster, trewe as any steel]", None, set()
    )
    assert ok and text == "He was a forster, trewe as any steel"
    with pytest.raises(fulltale.FullTaleError, match="copies a corpus line"):
        fulltale._resolve("Whan that Aprille", None, {"whan that aprille"})


def test_unknown_tale_is_refused(capsys):
    assert main(["reconstruct-full", "--tale", "nobody", "--format", "json"]) == 2
    assert "unknown tale" in capsys.readouterr().err


def test_cli_writes_the_folder(tmp_path, capsys):
    out = tmp_path / "full"
    assert main(["reconstruct-full", "--out-dir", str(out)]) == 0
    err = capsys.readouterr().err
    assert "220 lines, 220 scan (100.00%)" in err
    for path in FOLDER.iterdir():
        assert (out / path.name).read_text("utf-8") == path.read_text("utf-8")
    assert main(["reconstruct-full", "--format", "json", "-o", str(tmp_path / "r.json")]) == 0
    data = json.loads((tmp_path / "r.json").read_text("utf-8"))
    assert data["tale"] == "yeoman-knights-servant.outbound-1.full"
