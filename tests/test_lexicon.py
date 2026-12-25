import pytest

from chaucer.middle_english import LexEntry, entries_from_json
from chaucer.middle_english.lexicon import DEFAULT_LEXICON
from chaucer.middle_english.phonology import transcribe_text
from chaucer.middle_english.scansion import scan_line


def test_loved_has_one_syllable_pronunciation():
    entry = DEFAULT_LEXICON["loved"]
    assert entry.ipa == "ˈlʊvd"
    assert entry.core == 1
    assert entry.final_e is False
    assert transcribe_text("loved") == [("loved", "ˈlʊvd")]
    word = scan_line("And loved him").words[1]
    assert word.syllables == 1
    assert word.ipa == "ˈlʊvd"


def test_entries_from_json_preserves_partial_overrides():
    entries = entries_from_json({"Ye": {"ipa": "ˈiː.ə"}, "Were": {"core": 1, "final_e": False}})

    assert entries == {
        "ye": LexEntry(ipa="ˈiː.ə"),
        "were": LexEntry(core=1, final_e=False),
    }


def test_entries_from_json_rejects_misspelled_field():
    with pytest.raises(ValueError, match=r"lexicon entry 'were'.*unknown keys.*finale"):
        entries_from_json({"were": {"core": 1, "finale": False}})
