"""Release readiness: the version is the same everywhere and the changelog names it."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

import chaucer
from chaucer.cli import main

ROOT = Path(__file__).resolve().parents[1]


def _pyproject_version() -> str:
    with (ROOT / "pyproject.toml").open("rb") as fh:
        return tomllib.load(fh)["project"]["version"]


def _changelog_versions() -> list[str]:
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    return re.findall(r"^## (\d+\.\d+\.\d+)\s*$", text, flags=re.MULTILINE)


def test_version_flag_prints_package_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert capsys.readouterr().out == f"chaucer {chaucer.__version__}\n"


def test_package_version_matches_pyproject():
    assert chaucer.__version__ == _pyproject_version()


def test_release_venv_is_excluded_from_distributions():
    ignores = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert ".venv-rel/" in ignores


def test_changelog_top_version_matches_pyproject():
    versions = _changelog_versions()
    assert versions, "CHANGELOG.md has no '## X.Y.Z' entry"
    assert versions[0] == _pyproject_version()


def test_changelog_versions_are_unique_and_newest_first():
    versions = _changelog_versions()
    keys = [tuple(int(p) for p in v.split(".")) for v in versions]
    assert len(set(keys)) == len(keys)
    assert keys == sorted(keys, reverse=True)


def test_release_bundle_workflow_publishes_nothing():
    text = (ROOT / ".github" / "workflows" / "release-bundle.yml").read_text(encoding="utf-8")
    assert re.search(r"^permissions:\n  contents: read\n(?!  )", text, flags=re.MULTILINE)
    assert "write" not in re.sub(r"#.*", "", text)
    for forbidden in (
        "pypa/gh-action-pypi-publish",
        "twine",
        "deploy-pages",
        "gh release",
        "git push",
    ):
        assert forbidden not in text
    assert "chaucer build-site" in text
    assert "--no-check" not in text
    assert "python -m build" in text
    assert text.count("actions/upload-artifact@") == 2


def test_releasing_doc_keeps_owner_steps_separate():
    text = (ROOT / "docs" / "RELEASING.md").read_text(encoding="utf-8")
    checklist, _, owner = text.partition("## Steps only the owner can take")
    assert owner, "docs/RELEASING.md has no owner section"
    for step in ("ruff check", "chaucer build-site", "python3 -m build", "git tag"):
        assert step in checklist
    for decision in ("License", "visibility", "publish"):
        assert decision in owner
