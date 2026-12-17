"""Historical replay is limited to the artifacts it was recorded to reproduce."""

import json
from pathlib import Path

import pytest

from chaucer import _legacy_artifacts as historical

ROOT = Path(__file__).parent.parent / "corpus" / "reconstructions"


@pytest.mark.parametrize("date", sorted(historical.DATES))
def test_each_committed_daily_folder_matches_its_historical_replay(date):
    files = historical.daily_files(date)
    folder = ROOT / "daily" / date
    assert {p.name for p in folder.iterdir()} == set(files)
    for name, content in files.items():
        assert (folder / name).read_text("utf-8") == content


def test_plowman_sample_matches_its_historical_replay():
    result = historical.plowman()
    assert (ROOT / "plowman.outbound-1.txt").read_text("utf-8") == result["file"]
    assert json.loads((ROOT / "plowman.outbound-1.json").read_text("utf-8")) == result


def test_new_dates_cannot_use_historical_replay():
    with pytest.raises(ValueError, match="not a recorded historical"):
        historical.daily_files("2026-12-12")
