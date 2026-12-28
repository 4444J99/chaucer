"""The seventh General Prologue lexicon pass (Skeat §22 ie/aa and GP.560 with full IPA)."""

from __future__ import annotations

from pathlib import Path

import pytest

from chaucer.corpus import parse_corpus
from chaucer.middle_english import lexicon as lex
from chaucer.middle_english.phonology import WORD_RE, analyze, normalize
from chaucer.middle_english.scansion import validate_line
from chaucer.rhyme import MASCULINE, classify, ending

ROOT = Path(__file__).resolve().parents[1]

SOLO_ENTRIES: dict[str, tuple[int, bool, list[str]]] = {
    "meschief": (
        2,
        False,
        ["CYT.1072", "GP.493", "KnT.2551", "MerT.1454", "MkT.3513", "MkT.3811"],
    ),
    "grief": (1, False, ["ShipT.1346", "SumT.2198", "WBP.191"]),
    "laas": (1, False, ["CYP.574"]),
    "paas": (1, False, ["MilT.3760", "PardT.866"]),
    "ianglere": (2, True, []),
    "goliardeys": (3, False, []),
}

COMBINED_EXPECTED = sorted(
    [*(ref for _, _, refs in SOLO_ENTRIES.values() for ref in refs), "GP.560"]
)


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
    if word in {"ianglere", "goliardeys"}:
        # GP.560 carries both Ianglere and goliardeys; remove the pair to test solo impact.
        other = "goliardeys" if word == "ianglere" else "ianglere"
        monkeypatch.delitem(lex.DEFAULT_LEXICON, other)
    with_entry = _passing(lines)
    monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entry, sorted(without - with_entry)
    assert sorted(with_entry - without) == expected


def test_all_six_entries_together_mend_13_lines_and_break_none(monkeypatch):
    lines = _lines_with(set(SOLO_ENTRIES))
    with_entries = _passing(lines)
    for word in SOLO_ENTRIES:
        monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entries, sorted(without - with_entries)
    assert sorted(with_entries - without) == COMBINED_EXPECTED


def test_line_end_rhymes_agree():
    # meschief / grief (4x) and meschief / preef (WBP.247-248) -> masculine ef
    for partner in ("grief", "preef"):
        r = classify(ending("meschief"), ending(partner))
        assert r["kind"] == MASCULINE and r["sound"] == "ef"
    # laas / paas (CYP.574-575) -> masculine as
    lp = classify(ending("laas"), ending("paas"))
    assert lp["kind"] == MASCULINE and lp["sound"] == "as"
    # goliardeys / forneys (GP.559-560) -> masculine ɛis
    gf = classify(ending("goliardeys"), ending("forneys"))
    assert gf["kind"] == MASCULINE and gf["sound"] == "ɛis"


def test_entries_cite_skeat_volumes():
    source = Path(lex.__file__).read_text("utf-8")
    assert "General Prologue seventh pass (Skeat §22 ie/aa digraphs and GP.560" in source
    assert "skeat-1894-vol6" in source and "1275-1276" in source
    assert "1146-1147" in source and "27359-27369" in source
    assert "skeat-1900-vol5" in source and "A.493" in source and "A.560" in source
