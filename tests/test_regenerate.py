"""`chaucer regenerate`: every committed artefact is rebuilt, in order, and the list is complete."""

from __future__ import annotations

import ast
import fnmatch
import subprocess
from pathlib import Path

import pytest

from chaucer import regenerate
from chaucer.cli import main

ROOT = Path(__file__).resolve().parents[1]
TESTS = Path(__file__).resolve().parent


def _tracked(*dirs: str) -> set[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z", *dirs], cwd=ROOT, capture_output=True, check=True
    ).stdout
    return {p for p in out.decode("utf-8").split("\0") if p}


def _is_source(rel: str) -> bool:
    return any(fnmatch.fnmatch(rel, pat) for pat in regenerate.SOURCE_PATTERNS)


@pytest.fixture(scope="module")
def steps():
    return regenerate.steps(ROOT)


@pytest.fixture(scope="module")
def rebuilt(tmp_path_factory, steps):
    scratch = tmp_path_factory.mktemp("regenerate")
    return scratch, regenerate.build(ROOT, scratch)


# ------------------------------------------------------------------ the committed tree is current


def test_check_passes_on_the_committed_tree(rebuilt):
    scratch, step_list = rebuilt
    result = regenerate.compare(ROOT, scratch, step_list)
    assert result.ok, "run `chaucer regenerate`:\n" + "\n".join(result.lines())


def test_the_rebuild_writes_nothing_outside_its_outputs(rebuilt):
    scratch, step_list = rebuilt
    owned = regenerate.artefacts(scratch, step_list)
    for name in regenerate.COPIED:
        for path in (scratch / name).rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            rel = path.relative_to(scratch).as_posix()
            if rel in owned:
                continue
            assert (ROOT / rel).is_file(), f"{rel} was written but no step owns it"
            assert (ROOT / rel).read_bytes() == path.read_bytes(), f"{rel} was changed"


# ------------------------------------------------------------------ the list is complete


def test_every_committed_file_is_a_source_or_a_regenerated_artefact(steps):
    tracked = _tracked("corpus", "docs")
    artefacts = regenerate.artefacts(ROOT, steps)
    unclassified = sorted(f for f in tracked - artefacts if not _is_source(f))
    assert not unclassified, (
        "committed but neither a source nor regenerated; add a step to "
        "chaucer.regenerate.steps or a pattern to SOURCE_PATTERNS: " + ", ".join(unclassified)
    )
    assert not {f for f in artefacts if _is_source(f)}, "a source file is also an artefact"
    assert artefacts <= tracked, "a regenerated artefact is not committed"


def _string_constants(tree: ast.AST) -> set[str]:
    return {
        n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
    }


def _paths_named_in(path: Path) -> set[str]:
    """Repository paths a test file names, read from its string literals.

    A path is a literal like "corpus/x.html", or consecutive literals joined with ``/`` after
    ``ROOT`` (``ROOT / "corpus" / "reader" / "gp.html"``).
    """
    tree = ast.parse(path.read_text("utf-8"))
    found = {s for s in _string_constants(tree) if s.startswith(("corpus/", "docs/"))}
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            parts: list[str] = []
            cur: ast.AST = node
            while isinstance(cur, ast.BinOp) and isinstance(cur.op, ast.Div):
                if isinstance(cur.right, ast.Constant) and isinstance(cur.right.value, str):
                    parts.append(cur.right.value)
                else:
                    parts = []
                cur = cur.left
            parts.reverse()
            if parts and parts[0] in ("corpus", "docs"):
                found.add("/".join(parts))
    return found


def test_every_artefact_a_test_reads_is_regenerated(steps):
    """Each committed file under corpus/ or docs/ that a test names is a source or an artefact."""
    tracked = _tracked("corpus", "docs")
    artefacts = regenerate.artefacts(ROOT, steps)
    named: dict[str, str] = {}
    for test_file in sorted(TESTS.glob("test_*.py")):
        for rel in _paths_named_in(test_file):
            if rel in tracked:
                named.setdefault(rel, test_file.name)
    assert named, "no committed path found in the tests: the scan is broken"
    missing = sorted(
        f"{rel} ({t})" for rel, t in named.items() if not _is_source(rel) and rel not in artefacts
    )
    assert not missing, "read by a test but not regenerated: " + ", ".join(missing)


def test_every_step_names_an_existing_test(steps):
    for step in steps:
        assert step.commands and step.outputs and step.tests, step.name
        for ref in step.tests:
            file, _, name = ref.partition("::")
            tree = ast.parse((ROOT / file).read_text("utf-8"))
            names = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
            assert name in names, ref


def test_the_order_puts_inputs_before_what_reads_them(steps):
    names = [s.name for s in steps]

    def at(prefix: str) -> int:
        return next(i for i, n in enumerate(names) if n.startswith(prefix))

    assert (
        at("Scansion reports") < at("Report pages") < at("Metrical profile") < at("Reading courses")
    )
    assert at("Glossary") < at("Unglossed") and at("Pronunciation") < at("Reading courses")
    assert at("Daily") < at("Reconstruction scoreboard") and at("Full") < at("Reconstruction sc")
    assert names[-1] == "Project status page"


def test_daily_and_full_steps_follow_the_committed_folders(steps):
    daily = next(s for s in steps if s.name.startswith("Daily"))
    dates = sorted(p.name for p in (ROOT / regenerate.DAILY_DIR).iterdir() if p.is_dir())
    assert [argv[-1] for argv in daily.commands] == dates
    full = next(s for s in steps if s.name.startswith("Full"))
    assert len(full.commands) == len(list((ROOT / "corpus/reconstructions/full").iterdir()))


def test_older_target_without_historical_replay_uses_its_own_commands(tmp_path):
    daily = tmp_path / "corpus/reconstructions/daily/2026-12-01"
    daily.mkdir(parents=True)
    data = tmp_path / "src/chaucer/data"
    data.mkdir(parents=True)
    (data / "full_tales.json").write_text('{"tales": []}', "utf-8")
    steps = regenerate.steps(tmp_path)
    sample = next(step for step in steps if step.name.startswith("Reconstruction sample"))
    daily_step = next(step for step in steps if step.name.startswith("Daily"))
    assert [command[0] for command in sample.commands] == ["reconstruct-tale"] * 2
    assert daily_step.commands == (("reconstruct", "--daily", "--date", "2026-12-01"),)

    package = data.parent
    (package / "__init__.py").write_text("", "utf-8")
    (package / "cli.py").write_text("def main(argv):\n    return 0\n", "utf-8")
    regenerate._run_command(("some-old-command",), tmp_path)


# ------------------------------------------------------------------ compare and apply


def _fake_step(*outputs: str) -> regenerate.Step:
    return regenerate.Step("fake", "chaucer fake", (("fake",),), outputs, ("tests/x.py::t",))


def test_compare_and_apply_report_and_fix_changed_new_and_stale_files(tmp_path):
    repo, fresh = tmp_path / "repo", tmp_path / "fresh"
    for base in (repo, fresh):
        (base / "corpus" / "d").mkdir(parents=True)
    (repo / "corpus" / "a.html").write_text("old", "utf-8")
    (fresh / "corpus" / "a.html").write_text("new", "utf-8")
    (repo / "corpus" / "d" / "same.txt").write_text("x", "utf-8")
    (fresh / "corpus" / "d" / "same.txt").write_text("x", "utf-8")
    (repo / "corpus" / "d" / "stale.txt").write_text("gone", "utf-8")
    (fresh / "corpus" / "d" / "added.txt").write_text("here", "utf-8")
    (repo / "corpus" / "untouched.txt").write_text("keep", "utf-8")
    step_list = [_fake_step("corpus/a.html", "corpus/d/")]
    result = regenerate.compare(repo, fresh, step_list)
    assert (result.changed, result.added, result.removed) == (
        ["corpus/a.html"],
        ["corpus/d/added.txt"],
        ["corpus/d/stale.txt"],
    )
    assert not result.ok
    assert result.lines() == [
        "changed corpus/a.html",
        "new     corpus/d/added.txt",
        "stale   corpus/d/stale.txt",
    ]
    regenerate.apply(repo, fresh, result)
    assert regenerate.compare(repo, fresh, step_list).ok
    assert (repo / "corpus" / "untouched.txt").read_text("utf-8") == "keep"
    assert not (repo / "corpus" / "d" / "stale.txt").exists()


def test_a_failing_command_names_itself():
    with pytest.raises(regenerate.RegenerateError, match="chaucer ingest-corpus /nonexistent"):
        regenerate._run_command(("ingest-corpus", "/nonexistent/x.txt"))


# ------------------------------------------------------------------ CLAUDE.md and the CLI


def test_claude_md_carries_the_current_table(steps):
    text = (ROOT / "CLAUDE.md").read_text("utf-8")
    assert regenerate.render_table(steps) in text, (
        "CLAUDE.md's artefact table is out of date: paste `chaucer regenerate --list`"
    )


def test_cli_list_prints_the_table(capsys):
    assert main(["regenerate", "--root", str(ROOT), "--list"]) == 0
    assert capsys.readouterr().out == regenerate.render_table(regenerate.steps(ROOT))


def test_cli_check_reports_a_stale_artefact_and_writing_fixes_it(tmp_path, capsys, monkeypatch):
    """On a copy whose status page is stale, --check exits 1 and names it; a run fixes it.

    Only the status step runs here (the whole list runs in the module fixture above).
    """
    full = regenerate.steps

    def status_only(root):
        return [s for s in full(root) if s.name == "Project status page"]

    monkeypatch.setattr(regenerate, "steps", status_only)
    for name in regenerate.COPIED:
        subprocess.run(["cp", "-r", str(ROOT / name), str(tmp_path / name)], check=True)
    status = tmp_path / "docs" / "STATUS.md"
    status.write_text(status.read_text("utf-8") + "stale\n", "utf-8")
    assert main(["regenerate", "--root", str(tmp_path), "--check"]) == 1
    out = capsys.readouterr().out
    assert "changed docs/STATUS.md" in out and "1 file(s) differ" in out
    assert status.read_text("utf-8").endswith("stale\n")
    assert main(["regenerate", "--root", str(tmp_path)]) == 0
    assert "1 file(s) written or removed" in capsys.readouterr().out
    assert status.read_bytes() == (ROOT / "docs" / "STATUS.md").read_bytes()
    assert main(["regenerate", "--root", str(tmp_path), "--check"]) == 0


def test_a_run_uses_the_roots_source_clears_retired_outputs_and_makes_missing_folders(
    tmp_path, monkeypatch
):
    """On a copy with a retired rhyme page, no collation folder and an edited seed glossary, a
    check reports the page stale, the collation new and the glossary changed (the copy's own
    ``src/`` builds it, not the package running the test)."""
    full = regenerate.steps
    names = {"Hengwrt / Ellesmere collation", "Rhyme index (Tales; Troilus and the short poems)"}
    names.add("Glossary (Tales; Troilus and the short poems)")

    def some(root):
        return [s for s in full(root) if s.name in names]

    monkeypatch.setattr(regenerate, "steps", some)
    for name in regenerate.COPIED:
        subprocess.run(["cp", "-r", str(ROOT / name), str(tmp_path / name)], check=True)
    (tmp_path / "corpus" / "rhyme" / "obsolete.html").write_text("retired", "utf-8")
    subprocess.run(["rm", "-r", str(tmp_path / "corpus" / "collation")], check=True)
    seed = tmp_path / "src" / "chaucer" / "data" / "glossary_seed.tsv"
    text = seed.read_text("utf-8")
    assert "\tJohn, the carpenter in the Miller's Tale;" in text
    seed.write_text(text.replace("\tJohn, the carpenter in the Miller's Tale;", "\tJohn;"), "utf-8")

    result = regenerate.run(tmp_path, write=False)
    assert result.removed == ["corpus/rhyme/obsolete.html"]
    assert result.added == [
        "corpus/collation/gp_hengwrt_ellesmere.json",
        "corpus/collation/gp_hengwrt_ellesmere.txt",
    ]
    assert "corpus/glossary/glossary.json" in result.changed
    regenerate.run(tmp_path)
    assert not (tmp_path / "corpus" / "rhyme" / "obsolete.html").exists()
    for rel in result.added:
        assert (tmp_path / rel).read_bytes() == (ROOT / rel).read_bytes()
    assert '"gloss":"John; John, a clerk' in (tmp_path / "corpus/glossary/glossary.json").read_text(
        "utf-8"
    )
