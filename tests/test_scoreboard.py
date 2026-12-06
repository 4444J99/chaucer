"""The reconstruction scoreboard: every reconstructed line re-scored, one page of pass rates."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from chaucer import scoreboard
from chaucer.cli import main

ROOT = Path(__file__).parent.parent
PAGE = ROOT / scoreboard.DEFAULT_OUTPUT
FULL = ROOT / "corpus" / "reconstructions" / "full"


@pytest.fixture(scope="module")
def ctx():
    return scoreboard.load_context(ROOT / "corpus")


@pytest.fixture(scope="module")
def board(ctx):
    return scoreboard.build(ROOT, ctx)


def test_committed_page_equals_a_fresh_render(board):
    assert PAGE.read_text("utf-8") == scoreboard.render_markdown(board), (
        "docs/RECONSTRUCTION_SCOREBOARD.md is out of date: run "
        "`chaucer scoreboard -o docs/RECONSTRUCTION_SCOREBOARD.md`"
    )


def test_same_input_gives_the_same_bytes(ctx, board):
    again = scoreboard.build(ROOT, ctx)
    assert scoreboard.dumps(again) == scoreboard.dumps(board)
    assert scoreboard.render_markdown(again) == scoreboard.render_markdown(board)


def test_committed_daily_and_sample_pass_every_criterion(board):
    targets = {
        "corpus/reconstructions/daily/2026-12-01/draft.txt": 22,
        "corpus/reconstructions/plowman.outbound-1.txt": 20,
    }
    scored = {row["path"]: row for row in board["lines"]}
    for path, total in targets.items():
        lines = scored[path]["lines"]
        assert len(lines) == total
        assert all(not line["fails"] for line in lines)


def test_every_reconstruction_file_is_scored(board):
    found = sorted(
        p.relative_to(ROOT).as_posix() for p in (ROOT / "corpus" / "reconstructions").rglob("*.txt")
    )
    assert [f["path"] for f in board["files"]] == found
    assert len(found) >= 5
    assert all(f["refused"] is None for f in board["files"])


def test_counts_add_up_per_pilgrim_and_in_all(board):
    files_by_path = {f["path"]: f for f in board["lines"]}
    for p in board["pilgrims"]:
        rows = [x for path in p["files"] for x in files_by_path[path]["lines"]]
        assert p["lines"] == len(rows) == p["passing"] + p["failing"]
        assert p["passing"] == sum(1 for x in rows if not x["fails"])
        for reason in scoreboard.REASONS:
            hit = sum(1 for x in rows if any(r["criterion"] == reason for r in x["fails"]))
            assert p["failing_by_reason"][reason] == hit, (p["pilgrim"], reason)
        assert max(p["failing_by_reason"].values(), default=0) <= p["failing"]
    t = board["totals"]
    assert t["lines"] == sum(p["lines"] for p in board["pilgrims"])
    assert t["passing"] == sum(p["passing"] for p in board["pilgrims"])
    assert t["files"] == len(board["files"])


def test_full_tales_agree_with_their_committed_failures(board):
    """Re-scoring a full tale as written gives the failures its folder recorded."""
    scored = {f["path"]: f for f in board["lines"]}
    folders = sorted(p for p in FULL.iterdir() if p.is_dir())
    assert folders
    for folder in folders:
        committed = json.loads((folder / "failures.json").read_text("utf-8"))
        f = scored[(folder / "draft.txt").relative_to(ROOT).as_posix()]
        failing = {x["ref"]: x["fails"] for x in f["lines"] if x["fails"]}
        assert failing == {x["ref"]: x["fails"] for x in committed["lines"]}, folder.name


def test_meter_agrees_with_check_reconstruction(board):
    for f in board["lines"]:
        meter = f["check_meter"]
        metre_fail = sum(
            1 for x in f["lines"] if any(r["criterion"] == "metre" for r in x["fails"])
        )
        assert meter["total"] == len(f["lines"])
        assert meter["failed"] == metre_fail


def test_weakest_lines_are_ranked_and_carry_reasons(board):
    weak = board["weakest"]
    assert len(weak) == min(scoreboard.WEAKEST, board["totals"]["failing"])
    ranks = [len({r["criterion"] for r in w["fails"]}) for w in weak]
    assert ranks == sorted(ranks, reverse=True)
    failing = [
        len({r["criterion"] for r in x["fails"]})
        for f in board["lines"]
        for x in f["lines"]
        if x["fails"]
    ]
    if failing:
        assert ranks[0] == max(failing)
        assert all(r >= sorted(failing, reverse=True)[len(weak) - 1] for r in ranks)
    else:
        assert weak == []
    for w in weak:
        assert w["fails"] and all(r["reason"] for r in w["fails"])


def test_weakest_ranking_on_a_board_with_failing_lines(ctx, tmp_path):
    base = tmp_path / "corpus" / "reconstructions"
    base.mkdir(parents=True)
    sample = ROOT / "corpus" / "reconstructions" / "plowman.outbound-1.txt"
    rows = sample.read_text("utf-8").splitlines()
    first = next(i for i, row in enumerate(rows) if row.startswith("MR.1\t"))
    rows[first] = "MR.1\tWhan that Aprille with his shoures sote"
    (base / "copied.txt").write_text("\n".join(rows) + "\n", "utf-8")
    (base / "good.txt").write_text(sample.read_text("utf-8"), "utf-8")
    b = scoreboard.build(tmp_path, ctx)
    weak = b["weakest"]
    assert b["totals"]["failing"] > 0 and weak
    ranks = [len({r["criterion"] for r in w["fails"]}) for w in weak]
    assert ranks == sorted(ranks, reverse=True)
    most = max(len({r["criterion"] for r in x["fails"]}) for f in b["lines"] for x in f["lines"])
    assert ranks[0] == most
    assert weak[0]["fails"][0]["criterion"] in {"refused", "verbatim"}


def test_reconstruction_is_labelled_modern_wherever_it_appears(board):
    page = scoreboard.render_markdown(board)
    assert "modern machine reconstruction" in page.splitlines()[2]
    assert "It is not by Geoffrey Chaucer" in page
    for w in board["weakest"]:
        assert w["label"] == scoreboard.MODERN
        assert f"[{scoreboard.MODERN}] {w['text']}" in page
    for f in board["lines"]:
        assert all(x["label"] == scoreboard.MODERN for x in f["lines"])
    assert scoreboard.format_text(board).startswith(scoreboard.MODERN)


def test_refused_and_copied_files_are_scored_with_named_reasons(ctx, tmp_path):
    base = tmp_path / "corpus" / "reconstructions"
    base.mkdir(parents=True)
    sample = ROOT / "corpus" / "reconstructions" / "plowman.outbound-1.txt"
    shutil.copy(sample, base / "a_good.txt")
    unlabelled = sample.read_text("utf-8").replace(
        "# label: machine reconstruction", "# label: poem"
    )
    (base / "b_unlabelled.txt").write_text(unlabelled, "utf-8")
    copied_rows = sample.read_text("utf-8").splitlines()
    first = next(i for i, row in enumerate(copied_rows) if row.startswith("MR.1\t"))
    copied_rows[first] = "MR.1\tWhan that Aprille with his shoures sote"
    copied = "\n".join(copied_rows) + "\n"
    (base / "c_copied.txt").write_text(copied, "utf-8")
    b = scoreboard.build(tmp_path, ctx)
    by = {Path(f["path"]).name: f for f in b["lines"]}
    assert by["a_good.txt"]["refused"] is None
    assert "label must be" in by["b_unlabelled.txt"]["refused"]
    assert all(x["fails"][0]["criterion"] == "refused" for x in by["b_unlabelled.txt"]["lines"])
    c = by["c_copied.txt"]
    assert "copies" in c["refused"]
    first = {r["criterion"] for r in c["lines"][0]["fails"]}
    assert {"refused", "verbatim"} <= first
    plowman = next(p for p in b["pilgrims"] if p["pilgrim"] == "plowman")
    assert plowman["failing_by_reason"]["refused"] == 2 * len(by["a_good.txt"]["lines"])
    assert plowman["failing_by_reason"]["verbatim"] == 1


@pytest.mark.parametrize(
    ("row", "message"),
    [("# author: Someone", "names no author"), ("# plan: four-tales", "given twice")],
)
def test_a_refused_header_is_scored_not_fatal(ctx, tmp_path, row, message):
    base = tmp_path / "corpus" / "reconstructions"
    base.mkdir(parents=True)
    sample = (ROOT / "corpus" / "reconstructions" / "plowman.outbound-1.txt").read_text("utf-8")
    bad = sample.replace("# plan: four-tales\n", f"# plan: four-tales\n{row}\n")
    (base / "bad.txt").write_text(bad, "utf-8")
    b = scoreboard.build(tmp_path, ctx)
    (scored,) = b["lines"]
    assert message in scored["refused"]
    assert scored["slot"] == "plowman.outbound-1" and scored["pilgrim"] == "plowman"
    assert len(scored["lines"]) == 20
    assert all(x["fails"][0]["criterion"] == "refused" for x in scored["lines"])


def test_the_passage_is_validated_in_its_declared_form(ctx, monkeypatch):
    sample = (ROOT / "corpus" / "reconstructions" / "plowman.outbound-1.txt").read_text("utf-8")
    # the first two 7-line stanzas, declared rhyme royal
    kept = [
        r for r in sample.splitlines() if not r.startswith("MR.") or int(r[3:].split("\t")[0]) <= 14
    ]
    text = "\n".join(kept).replace("\nMR.1\t", "\n# form: rhyme_royal MR\nMR.1\t", 1)
    seen = []
    real = scoreboard.validation.validate_passage

    def spy(passage, *args, **kwargs):
        seen.append(list(passage))
        return real(passage, *args, **kwargs)

    monkeypatch.setattr(scoreboard.validation, "validate_passage", spy)
    scoreboard.score_file(text, "x.txt", ctx)
    (passage,) = seen
    assert {ln.form for ln in passage} == {"rhyme_royal"}
    assert len(passage) == 14 and passage[0].scheme == "ababbcc"


def test_cli_writes_the_page(tmp_path, capsys):
    out = tmp_path / "board.md"
    assert main(["scoreboard", "--root", str(ROOT), "-o", str(out)]) == 0
    assert out.read_text("utf-8") == PAGE.read_text("utf-8")
    assert main(["scoreboard", "--root", str(ROOT)]) == 0
    assert capsys.readouterr().out.startswith(scoreboard.MODERN)
