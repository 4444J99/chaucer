import pytest

from chaucer.middle_english import LexEntry, entries_from_json


def test_entries_from_json_preserves_partial_overrides():
    entries = entries_from_json({"Ye": {"ipa": "ˈiː.ə"}, "Were": {"core": 1, "final_e": False}})

    assert entries == {
        "ye": LexEntry(ipa="ˈiː.ə"),
        "were": LexEntry(core=1, final_e=False),
    }


def test_entries_from_json_rejects_misspelled_field():
    with pytest.raises(ValueError, match=r"lexicon entry 'were'.*unknown keys.*finale"):
        entries_from_json({"were": {"core": 1, "finale": False}})
