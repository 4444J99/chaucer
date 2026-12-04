import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"


def test_verification_status_does_not_reference_removed_repository_files() -> None:
    verification = README.read_text("utf-8").split("## Verification status", 1)[1]
    referenced_paths = {
        path
        for path in re.findall(r"`([^`]+)`", verification)
        if path.startswith((".github/", "tests/"))
    }

    missing = sorted(path for path in referenced_paths if not (ROOT / path).is_file())
    assert missing == []


def test_integration_audit_records_unmerged_worker_pull_requests() -> None:
    readme = README.read_text("utf-8")
    audit = readme.split("On 2026-12-03 the integration audit for #41", 1)[1].split("\n\n", 1)[0]
    audit = " ".join(audit.split())

    assert "pull requests #130 and #132 have since merged" in audit
    assert "Issue #41 therefore remains open" in audit
    assert "pull requests through #150 are present" not in audit
    assert "chaucer regenerate --check` reported 0 differing committed artefacts" in audit
