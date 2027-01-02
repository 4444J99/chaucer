"""The ninth General Prologue lexicon pass (Skeat I-for-J and §113 i-glide with full IPA)."""

from __future__ import annotations

from pathlib import Path

import pytest

from chaucer.corpus import parse_corpus
from chaucer.middle_english import lexicon as lex
from chaucer.middle_english.phonology import WORD_RE, analyze, normalize
from chaucer.middle_english.scansion import validate_line
from chaucer.rhyme import FEMININE, MASCULINE, classify, ending

ROOT = Path(__file__).resolve().parents[1]

SOLO_ENTRIES: dict[str, tuple[int, bool, list[str]]] = {
    "iugement": (3, False, ["GP.805", "MLT.688", "PhyT.198"]),
    "iugements": (3, False, ["ClT.439"]),
    "iustyse": (2, True, ["PardT.587", "PardW.289", "WBT.1028"]),
    "apothecaries": (5, False, ["GP.425"]),
    "letuaries": (4, False, ["GP.426"]),
    "damascien": (3, False, ["GP.433"]),
}

COMBINED_EXPECTED = sorted(ref for _, _, refs in SOLO_ENTRIES.values() for ref in refs)


def _all_verse_lines():
    out = []
    for path in sorted((ROOT / "corpus").glob("chaucer_*_skeat.txt")):
        out += [ln for ln in parse_corpus(path.read_bytes(), path.stem) if ln.form != "prose"]
    return out


ALL_LINES = _all_verse_lines()


def _lines_with(words: set[str]):
    return [ln for ln in ALL_LINES if words & {normalize(raw) for raw in WORD_RE.findall(ln.text)}]


def _passing(lines) -> set[str]:
    return {ln.ref for ln in lines if validate_line(ln.text, None, ln.feet).ok}


@pytest.mark.parametrize(("word", "spec"), sorted(SOLO_ENTRIES.items()))
def test_entry_reading_and_ipa(word, spec):
    core, final_e, _ = spec
    entry = lex.DEFAULT_LEXICON[word]
    assert (entry.core, entry.final_e) == (core, final_e)
    assert entry.ipa is not None
    assert len(entry.ipa.split(".")) == core + int(final_e)
    assert analyze(word).from_lexicon


@pytest.mark.parametrize(("word", "spec"), sorted(SOLO_ENTRIES.items()))
def test_each_entry_mends_its_lines_and_breaks_none(monkeypatch, word, spec):
    _, _, expected = spec
    lines = _lines_with({word})
    with_entry = _passing(lines)
    monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entry, sorted(without - with_entry)
    assert sorted(with_entry - without) == expected


def test_all_six_entries_together_mend_10_lines_and_break_none(monkeypatch):
    lines = _lines_with(set(SOLO_ENTRIES))
    with_entries = _passing(lines)
    for word in SOLO_ENTRIES:
        monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entries, sorted(without - with_entries)
    assert sorted(with_entries - without) == COMBINED_EXPECTED


def test_line_end_rhymes_agree():
    # iugement / spent (GP.833-834) -> masculine ɛnt
    js = classify(ending("iugement"), ending("spent"))
    assert js["kind"] == MASCULINE and js["sound"] == "ɛnt"
    # iustyse / devyse (PardW.289-290) and iustyse / wyse (SNT.496-497, WBT.1027-1028, ABC.142-144)
    for partner in ("devyse", "wyse"):
        r = classify(ending("iustyse"), ending(partner))
        assert r["kind"] == FEMININE and r["sound"] == "izə"
    # apothecaries / letuaries (GP.425-426) -> masculine arjəs
    al = classify(ending("apothecaries"), ending("letuaries"))
    assert al["kind"] == MASCULINE and al["sound"] == "arjəs"


def test_entries_cite_skeat_volumes():
    source = Path(lex.__file__).read_text("utf-8")
    assert "General Prologue ninth pass (Skeat I-for-J and §113" in source
    assert "skeat-1894-vol6" in source and "27594-27604" in source
    assert "27652-27662" in source and "4735-4743" in source
    assert "7032-7034" in source and "29297-29302" in source and "64485-64487" in source
