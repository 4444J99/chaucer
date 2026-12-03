import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
README = ROOT / "README.md"


def test_verification_status_does_not_reference_removed_repository_files():
    verification = README.read_text().split("## Verification status", 1)[1]
    referenced_paths = {
        path
        for path in re.findall(r"`([^`]+)`", verification)
        if path.startswith((".github/", "tests/"))
    }

    missing = sorted(path for path in referenced_paths if not (ROOT / path).is_file())
    assert missing == []
