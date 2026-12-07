"""The Franklin's Tale lexicon pass (#105): each entry is cited, and none breaks a passing line.

Every check runs over every verse line of every committed text (the 25 Canterbury texts,
Troilus Book I and the short poems), with the entry removed from the default lexicon and
with it in place.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from chaucer.corpus import parse_corpus
from chaucer.middle_english import lexicon as lex
from chaucer.middle_english.phonology import WORD_RE, analyze, normalize
from chaucer.middle_english.scansion import validate_line

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "corpus"

# word -> (core, final_e): the readings the pass entered
ENTRIES = {
    "sovereyn": (2, False),
    "soverein": (2, False),
    "aurelie": (2, True),
    "everichoon": (3, False),
    "everichone": (3, True),
    "touchinge": (2, False),
    "warisshed": (2, False),
    "ianus": (2, False),
    "iuste": (1, True),
    "iusten": (2, False),
    "iustes": (2, False),
    "iusteth": (2, False),
    "iusting": (2, False),
}

# Lines Skeat's notes cite for an entry: each scans only with it.
CITED = {
    "sovereyn": ["GP.67"],  # note to A.67: "(suv·rein priis)"
    "aurelie": ["FranT.982"],  # note to F.982: "The -ie in Aurelie is slurred over"
    "warisshed": ["FranT.856", "FranT.1138", "FranT.1162"],  # note to B.2172: "F. 856, 1138, 1162"
    "ianus": ["FranT.1252"],  # note to F.1252: "'Janus biceps'"
    "iuste": ["GP.96"],  # note to A.96: "'Joust (in a tournament) and dance'"
}

# Spellings tried and left out because they break a line that passes without them.
LEFT_OUT = {"soverayn": (2, False)}


def test_sire_is_left_out_because_rhyme_sounds_its_final_e():
    # Skeat prints "sir" beside "sire" (A.840), but at line end "sire" rhymes with "shire"
    # (A.355-356), whose -e is sounded: one global clipped entry would contradict the rhyme.
    assert "sire" not in lex.DEFAULT_LEXICON
    refs = {ln.ref: ln.text for ln in LINES if ln.ref in ("GP.355", "GP.356")}
    assert refs["GP.355"].rstrip(";,.").endswith("sire")
    assert refs["GP.356"].rstrip(";,.").endswith("shire")


def _verse_lines():
    lines = []
    for path in sorted(CORPUS.glob("chaucer_*_skeat.txt")):
        lines += [ln for ln in parse_corpus(path.read_bytes(), path.stem) if ln.form != "prose"]
    return lines


LINES = _verse_lines()
BY_WORD: dict[str, list] = {}
for _ln in LINES:
    for _w in {normalize(raw) for raw in WORD_RE.findall(_ln.text)} - {""}:
        BY_WORD.setdefault(_w, []).append(_ln)


def _passing(lines) -> set[str]:
    return {ln.ref for ln in lines if validate_line(ln.text, None, ln.feet).ok}


def _touched(words) -> list:
    seen: dict[str, object] = {}
    for w in words:
        for ln in BY_WORD.get(w, []):
            seen[ln.ref] = ln
    return list(seen.values())


def test_every_entry_is_in_the_default_lexicon_with_its_reading():
    for word, (core, final_e) in ENTRIES.items():
        entry = lex.DEFAULT_LEXICON[word]
        assert (entry.core, entry.final_e) == (core, final_e), word


def test_every_entry_cites_its_authority_in_the_source():
    source = Path(lex.__file__).read_text("utf-8")
    for needle in (
        "Franklin's Tale pass (#105)",
        '"_sovereyn prys_ (suv·rein priis), exceeding great renown."',
        '"The _-ie_ in _Aurelie_ is slurred over; _know-e_ is\n    # dissyllabic."',
        '"_everichon_, for _ever-ich oon_"',
        '"as touching daun Catoun" (B.4161)',
        '"Cp. Ln. be\n    # warisshed; Hl. warischt be."',
        '"F. 856, 1138, 1162"',
        "\"In the margin of E. is written--'Janus biceps'\"",
        "\"'Joust (in a tournament) and dance'\"",
    ):
        assert needle in source, needle


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_ipa_has_as_many_syllables_as_the_count(word):
    entry = lex.DEFAULT_LEXICON[word]
    assert entry.ipa is not None
    assert len(entry.ipa.split(".")) == entry.core + (1 if entry.final_e else 0)
    syllables = len(entry.ipa.split("."))
    assert entry.ipa.count("ˈ") == (1 if syllables > 1 else 0)  # monosyllables unmarked, as "hope"
    analysis = analyze(word)
    assert analysis.from_lexicon and analysis.core == entry.core


@pytest.mark.parametrize("word", sorted(ENTRIES))
def test_entry_breaks_no_passing_line_in_any_text_and_mends_some(word, monkeypatch):
    lines = BY_WORD[word]
    with_entry = _passing(lines)
    monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entry, sorted(without - with_entry)
    assert with_entry - without


def test_all_entries_together_break_nothing(monkeypatch):
    lines = _touched(ENTRIES)
    with_entries = _passing(lines)
    for word in ENTRIES:
        monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entries
    fixed = with_entries - without
    assert len(fixed) == 49
    assert len({r for r in fixed if r.startswith("Fran")}) == 16


@pytest.mark.parametrize("word", sorted(CITED))
def test_the_lines_skeat_cites_scan_only_with_the_entry(word, monkeypatch):
    lines = [ln for ln in LINES if ln.ref in CITED[word]]
    assert sorted(ln.ref for ln in lines) == sorted(CITED[word])
    assert _passing(lines) == set(CITED[word])
    monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    assert _passing(lines) == set()


@pytest.mark.parametrize("word", sorted(LEFT_OUT))
def test_left_out_spellings_would_break_a_passing_line(word, monkeypatch):
    assert word not in lex.DEFAULT_LEXICON
    lines = BY_WORD[word]
    before = _passing(lines)
    core, final_e = LEFT_OUT[word]
    monkeypatch.setitem(lex.DEFAULT_LEXICON, word, lex.LexEntry(core=core, final_e=final_e))
    assert before - _passing(lines)


def test_franklins_tale_report_counts_the_pass():
    summary = json.loads((CORPUS / "chaucer_fkl_skeat.report.json").read_text("utf-8"))["summary"]
    assert (summary["passed"], summary["total"]) == (653, 952)
