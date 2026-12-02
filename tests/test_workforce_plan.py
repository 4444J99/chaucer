from pathlib import Path

ROOT = Path(__file__).parents[1]
PLAN = ROOT / ".github" / "workforce-plan-125.md"


def test_plan_has_eight_exact_workforce_issue_titles_and_filing_instructions():
    text = PLAN.read_text()
    titles = [
        line.removeprefix("## `").removesuffix("`")
        for line in text.splitlines()
        if line.startswith("## `[workforce] ")
    ]
    assert len(titles) == 8
    assert len(set(titles)) == 8
    assert all(title.startswith("[workforce] ") for title in titles)
    assert "all eight must be filed with the `workforce` label before #125 is closed" in text


def test_plan_records_the_reviewed_facts_and_supported_cli_ids():
    text = PLAN.read_text()
    assert "Franklin is\nlower at 640 of 952 (67.23%)" in text
    assert "follows the General Prologue in every recorded order" in text
    assert "current IPA already\nmarks an undecided final -e as `(ə)`" in text
    assert "Carpenter and Haberdasher are the two guildsmen with full runs" in text
    assert "--tale dyer.outbound-1.full" in text
    assert "weaver.outbound-1.full" in text
    assert "--tale dyer`" not in text
    assert "--tale weaver`" not in text
