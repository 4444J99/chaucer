from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_integration_audit_records_unmerged_worker_pull_requests() -> None:
    readme = (ROOT / "README.md").read_text("utf-8")
    audit = readme.split("On 2026-12-03 the integration audit for #41", 1)[1].split("\n\n", 1)[0]
    audit = " ".join(audit.split())

    assert "pull requests #130 and #132 were still open" in audit
    assert "Issue #41 therefore remains open" in audit
    assert "pull requests through #150 are present" not in audit
    assert "chaucer regenerate --check` reported 0 differing committed artefacts" in audit
