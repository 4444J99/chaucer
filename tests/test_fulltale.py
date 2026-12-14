"""Full-length reconstruction: data, the committed folder, labels, scansion, scores, failures."""

from __future__ import annotations

import copy
import html
import json
import re
from pathlib import Path

import pytest

from chaucer import compose, fulltale, orders, reconstruct
from chaucer.cli import DEFAULT_FULL_DIR, FULL_ROOT, full_tale_result, main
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
    assert len(result["validation"]["corpus"]["texts"]) == 25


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
    for row in report["stress"]["measured"]["per_line"]:
        listed = any(
            r["criterion"] == "stress" for r in failing.get(row["ref"], {"fails": []})["fails"]
        )
        assert listed == (row["aligned"] and not row["ok"])
    for f in result["failures"]:
        assert f["fails"] and all(r["reason"] for r in f["fails"])
    assert result["failure_counts"] == fulltale.failure_counts(result["failures"])
    # the numbers the README and the PR quote: after the revisions (#84, then #102 for the stress
    # criterion added in #86) no line fails any criterion
    assert result["failure_counts"] == dict.fromkeys(fulltale.CRITERIA_ORDER, 0)
    assert result["failures"] == []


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
        (
            # a filled-in template: three lines that differ only in the rhyme word
            lambda d: d["tales"][0]["episodes"][0]["couplets"].extend(
                [f"Ther was a man of {word}", f"And {word} was his name"]
                for word in ("oon", "two", "three")
            ),
            "differ only in their last word",
        ),
        (lambda d: d["tales"][0].update(locator="no. 1"), "uncertain"),
        (lambda d: d["tales"][0].update(uncertain=["not checked"]), "locator"),
        (lambda d: d["tales"][0].update(locator="no. 1", uncertain=[""]), "non-empty strings"),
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


# --------------------------------------------------------------------------- more pilgrims

NEW_TALES = {
    "plowman.outbound-1.full": {
        "pilgrim": "plowman",
        "folder": "2026-12-01-plowman",
        "lines": 202,
        "analogues": {"analogue:piers-plowman-b", "analogue:crede"},
        "portrait": "chaucer-gp-skeat:GP.529-GP.541",
        # every line passes every criterion, stress included (#102)
        "failure_counts": dict.fromkeys(fulltale.CRITERIA_ORDER, 0),
    },
    "carpenter.outbound-1.full": {
        "pilgrim": "carpenter",
        "folder": "2026-12-01-carpenter",
        "lines": 204,
        "analogues": {"analogue:york-ark"},
        "portrait": "chaucer-gp-skeat:GP.361-GP.378",
        "failure_counts": dict.fromkeys(fulltale.CRITERIA_ORDER, 0),
    },
    # written against every criterion, stress included (#103): no line fails any of them
    "second-priest-with-prioress.outbound-1.full": {
        "pilgrim": "second-priest-with-prioress",
        "folder": "2026-12-02-second-priest",
        "lines": 200,
        "analogues": {"analogue:handlyng-synne", "analogue:gesta-romanorum"},
        "portrait": "chaucer-gp-skeat:GP.164",
        "failure_counts": dict.fromkeys(fulltale.CRITERIA_ORDER, 0),
    },
    "haberdasher.outbound-1.full": {
        "pilgrim": "haberdasher",
        "folder": "2026-12-02-haberdasher",
        "lines": 204,
        "analogues": {"analogue:beryn"},
        "portrait": "chaucer-gp-skeat:GP.361",
        "failure_counts": dict.fromkeys(fulltale.CRITERIA_ORDER, 0),
    },
    "third-priest-with-prioress.outbound-1.full": {
        "pilgrim": "third-priest-with-prioress",
        "folder": "2026-12-14-third-priest",
        "lines": 266,
        "analogues": {"analogue:gesta-romanorum"},
        "portrait": "chaucer-gp-skeat:GP.164",
        "failure_counts": dict.fromkeys(fulltale.CRITERIA_ORDER, 0),
    },
}

# the tales of #103: every line passes check-reconstruction and fails no validate-passage criterion
# every full tale fails no criterion: the second priest's and the Haberdasher's as written (#103),
# the other three after their stress revision (#102)
CLEAN_TALES = (
    "yeoman-knights-servant.outbound-1.full",
    "plowman.outbound-1.full",
    "carpenter.outbound-1.full",
    "second-priest-with-prioress.outbound-1.full",
    "haberdasher.outbound-1.full",
    "third-priest-with-prioress.outbound-1.full",
)


@pytest.fixture(scope="module")
def results(result):
    out = {result["tale"]: result}
    for tale in NEW_TALES:
        out[tale] = full_tale_result(tale, corpus_dir=ROOT / "corpus")
    return out


def test_every_tale_in_the_data_has_a_committed_folder(results, comp):
    full = fulltale.load_full_tales(comp)
    assert set(full.tales) == set(results)
    folders = {r["folder"] for r in results.values()}
    assert len(folders) == len(results)
    on_disk = {p.name for p in (ROOT / FULL_ROOT).iterdir() if p.is_dir()}
    assert folders == on_disk


@pytest.mark.parametrize("tale", sorted(NEW_TALES))
def test_new_tale_folder_equals_a_fresh_build(results, tale):
    res = results[tale]
    assert res["folder"] == NEW_TALES[tale]["folder"]
    folder = ROOT / FULL_ROOT / res["folder"]
    files = fulltale.folder_files(res)
    assert sorted(p.name for p in folder.iterdir()) == sorted(files)
    for name, content in files.items():
        assert (folder / name).read_text("utf-8") == content, name


@pytest.mark.parametrize("tale", sorted(NEW_TALES))
def test_new_tale_is_deterministic(results, tale):
    again = full_tale_result(tale, corpus_dir=ROOT / "corpus")
    assert fulltale.folder_files(again) == fulltale.folder_files(results[tale])


@pytest.mark.parametrize("tale", sorted(NEW_TALES))
def test_new_tale_scans_is_labelled_and_copies_nothing(results, tale):
    res, want = results[tale], NEW_TALES[tale]
    assert res["evidence"]["teller"]["key"] == want["pilgrim"]
    lines = res["lines"]
    assert len(lines) == want["lines"] >= fulltale.MIN_LINES
    assert [x["ref"] for x in lines] == [f"MR.{n}" for n in range(1, len(lines) + 1)]
    for x in lines:
        assert x["label"] == "machine reconstruction" and x["sources"]
        verdict = validate(scan_line(x["text"]))
        assert verdict.ok and x["scansion"]["ok"], x["text"]
    meter = res["check"]["summary"]
    assert meter == {"failed": 0, "pass_rate": 1.0, "passed": len(lines), "total": len(lines)}
    assert res["verbatim_in_any_corpus_text"] == []
    assert res["validation"]["verbatim_corpus_lines"] == []
    assert res["file"].startswith("# label: machine reconstruction\n")
    assert "Chaucer" not in res["generator"]
    for name, content in fulltale.folder_files(res).items():
        assert "machine reconstruction" in content.lower(), name
    resolved = set(res["check"]["sources"])
    assert want["analogues"] <= resolved and want["portrait"] in resolved


@pytest.mark.parametrize("tale", sorted(NEW_TALES))
def test_new_tale_scores_and_failures_are_recorded(results, tale):
    res, want = results[tale], NEW_TALES[tale]
    scores = {c["id"]: c["score"] for c in res["validation"]["criteria"]}
    # metre, rhyme attestation, vocabulary attestation and final -e all pass on every line
    assert scores["metre"] == scores["rhyme"] == scores["vocabulary"] == scores["final_e"] == 1.0
    assert res["failure_counts"] == want["failure_counts"]
    assert len(res["failures"]) == sum(want["failure_counts"].values())
    folder = ROOT / FULL_ROOT / res["folder"]
    recorded = json.loads((folder / fulltale.FAILURES_FILE).read_text("utf-8"))
    assert recorded["counts"] == res["failure_counts"]
    assert recorded["lines"] == res["failures"]
    readme = (folder / fulltale.README_FILE).read_text("utf-8")
    assert readme.startswith(f"# {res['title']}\n\n**Machine reconstruction.**")
    assert f"{len(res['lines'])}/{len(res['lines'])} lines scan (100.00%)" in readme


def test_every_committed_full_tale_fails_no_criterion(results):
    # #102: every line of every full tale passes metre, final -e, rhyme, vocabulary, line length
    # and stress, both in a fresh build and in the failures file committed in its folder
    for tale, res in results.items():
        assert res["failures"] == [], tale
        assert res["failure_counts"] == dict.fromkeys(fulltale.CRITERIA_ORDER, 0), tale
        stress = next(c for c in res["validation"]["criteria"] if c["id"] == "stress")
        rows = stress["measured"]["per_line"]
        assert all(r["ok"] for r in rows if r["aligned"]), tale
        recorded = json.loads(
            (ROOT / FULL_ROOT / res["folder"] / fulltale.FAILURES_FILE).read_text("utf-8")
        )
        assert recorded["lines"] == [] and set(recorded["counts"].values()) == {0}, tale


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda d: d["tales"][1].update(folder="2026-12-01"), "used by another tale"),
        (lambda d: d["tales"][1].update(folder="2025-01-01-plowman"), "begin with made_on"),
        (lambda d: d["tales"][1].update(folder="plowman"), "optionally with a -suffix"),
    ],
)
def test_bad_folders_are_refused(comp, mutate, message):
    raw = copy.deepcopy(_raw())
    mutate(raw)
    with pytest.raises(fulltale.FullTaleError, match=message):
        fulltale.validate_full_tales(raw, comp)


def test_cli_default_out_dir_is_the_tale_folder(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    args = ["reconstruct-full", "--tale", "carpenter.outbound-1.full"]
    assert main([*args, "--corpus-dir", str(ROOT / "corpus")]) == 0
    assert "204 lines, 204 scan (100.00%); 0 fail" in capsys.readouterr().err
    written = tmp_path / FULL_ROOT / "2026-12-01-carpenter"
    committed = ROOT / FULL_ROOT / "2026-12-01-carpenter"
    for path in committed.iterdir():
        assert (written / path.name).read_text("utf-8") == path.read_text("utf-8")


@pytest.mark.parametrize("tale", CLEAN_TALES)
def test_clean_tale_fails_no_criterion_and_is_accepted(results, tale):
    res = results[tale]
    assert res["failures"] == [] and set(res["failure_counts"].values()) == {0}
    scores = {c["id"]: c["score"] for c in res["validation"]["criteria"]}
    for cid in ("metre", "final_e", "rhyme", "vocabulary", "stress"):
        assert scores[cid] == 1.0, cid
    folder = ROOT / FULL_ROOT / res["folder"]
    assert json.loads((folder / fulltale.FAILURES_FILE).read_text("utf-8"))["lines"] == []
    readme = (folder / fulltale.README_FILE).read_text("utf-8")
    assert f"0 of {len(res['lines'])} lines fail at least one criterion" in readme
    draft = (folder / fulltale.DRAFT_FILE).read_text("utf-8")
    assert draft.startswith("# label: machine reconstruction\n")
    assert "not by Geoffrey Chaucer" in readme and "not the project owner's writing" in readme
    assert (
        main(["check-reconstruction", str(folder / fulltale.DRAFT_FILE), "--min-pass-rate", "1"])
        == 0
    )


def test_the_second_priests_tale_cites_its_portrait_and_its_unchecked_details():
    tale = next(
        t
        for t in json.loads(DATA.read_text("utf-8"))["tales"]
        if t["pilgrim"] == "second-priest-with-prioress"
    )
    assert (
        "GP.163-164" in tale["choice"]
        and "not checked against Furnivall's edition" in tale["choice"]
    )
    assert {s for e in tale["episodes"] for s in e["sources"]} >= {
        "analogue:handlyng-synne",
        "analogue:gesta-romanorum",
        "GP.164",
    }


def test_the_third_priests_tale_cites_its_exemplum_and_what_was_not_checked():
    tale = next(
        t
        for t in json.loads(DATA.read_text("utf-8"))["tales"]
        if t["pilgrim"] == "third-priest-with-prioress"
    )
    choice = tale["choice"]
    assert "GP.163-164" in choice and "default count of three priests" in choice
    assert "number XXIII" in choice and "pages 75-87" in choice
    assert "Extra Series 33, London, 1879" in choice
    assert "were not checked against page images" in choice
    assert tale["analogue"] == "gesta-romanorum"
    assert {s for e in tale["episodes"] for s in e["sources"]} == {
        "analogue:gesta-romanorum",
        "GP.163",
        "GP.164",
    }
    # every episode is glossed for itself, and the exemplum ends in its moralisation
    glosses = [e["gloss"] for e in tale["episodes"]]
    assert len(set(glosses)) == len(glosses)
    assert [e["function"] for e in tale["episodes"]][-4:] == ["moral", "moral", "moral", "close"]


def test_the_third_priests_evidence_cites_the_one_exemplum_not_only_the_collection(results, comp):
    evidence = results["third-priest-with-prioress.outbound-1.full"]["evidence"]
    record = next(a for a in evidence["analogues"] if a["id"] == "gesta-romanorum")
    assert "XXIII" in record["locator"] and "pp. 75-87" in record["locator"]
    assert any("not checked against page images" in u for u in record["uncertain"])
    # the collection's own record, which other uses read, is unchanged
    assert comp.analogues["gesta-romanorum"].locator.endswith("not one tale")
    second = results["second-priest-with-prioress.outbound-1.full"]["evidence"]
    other = next(a for a in second["analogues"] if a["id"] == "gesta-romanorum")
    assert other["locator"].endswith("not one tale") and "cited_here" not in other


def test_the_haberdasher_is_chosen_from_outside_the_shared_portrait():
    tales = {t["pilgrim"]: t for t in json.loads(DATA.read_text("utf-8"))["tales"]}
    hab = tales["haberdasher"]
    assert "GP.361-378" in hab["choice"] and "individuates none of them" in hab["choice"]
    assert "first of the five named (GP.361)" in hab["choice"]
    assert "not checked against Furnivall and Stone's edition" in hab["choice"]
    # the guildsmen's two analogues are split between the two guildsmen's tales
    assert hab["analogue"] == "beryn" and tales["carpenter"]["analogue"] == "york-ark"
    sources = {s for e in hab["episodes"] for s in e["sources"]}
    assert {"analogue:beryn", "GP.361", "GP.366", "GP.370", "GP.376"} <= sources


@pytest.mark.parametrize("recase", [False, True])
def test_a_tale_copied_under_another_teller_is_rejected(comp, recase):
    """Every line of a copied tale scans, so only a comparison between tales catches it."""
    raw = json.loads(DATA.read_text("utf-8"))
    clone = copy.deepcopy(raw["tales"][0])
    clone["id"] += ".clone"
    clone["folder"] = clone["made_on"] + "-clone"
    if recase:
        for episode in clone["episodes"]:
            episode["couplets"] = [
                [f"{a.upper()}!", f"{b.upper()};"] for a, b in episode["couplets"]
            ]
    raw["tales"].append(clone)
    with pytest.raises(fulltale.FullTaleError, match="a couplet repeats one in tales\\[0\\]"):
        fulltale.validate_full_tales(raw, comp)
