"""The Wife of Bath lexicon pass (#135): each entry is cited, and none breaks a passing line.

Every check runs over every verse line of every committed text (the 25 Canterbury texts,
Troilus Book I and the short poems), with the entry removed from the default lexicon and
with it in place.
"""

from __future__ import annotations

import json
import re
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
    "owene": (1, True),
    "iankin": (2, False),
    "ioly": (2, False),
    "came": (1, False),
    "estaat": (2, False),
    "hateful": (2, False),
}

# Lines Skeat's notes cite for an entry: each scans only with it.
CITED = {
    "iankin": ["MLE.1172"],  # note to B.1172: "'O Johnny, you are there, are you?'"
    "ioly": ["MerT.1516"],  # note to E.1516: "'Your heart hangs on a jolly pin'"
    "hateful": ["WBT.1195"],  # note to D.1195: "the reading _hatel_ from MSS. Cp. Pt. Ln."
}

# Lines mended by all the entries together: in every committed text, and in the Wife of Bath.
# GP pass 9 enters iugement (dʒyː.dʒə.ˈmɛnt, consonantal initial and masculine ending), so
# WBP.68 ("He putte it in our owene Iugement.") no longer falsely passes as an 11-syllable
# feminine line without owene: FIXED_ALL 111 -> 112, FIXED_WB 15 -> 16.
FIXED_ALL = 112
FIXED_WB = 16
WB_PASSED = 892

# Wife of Bath lines each entry mends (it scans only with the entry).
MENDS = {
    "owene": ["WBP.233", "WBP.449", "WBP.487", "WBT.1091"],
    "iankin": ["WBP.595", "WBP.713"],
    "ioly": ["WBP.456", "WBT.860"],
    "came": ["WBT.971", "WBT.995"],
    "estaat": ["WBP.147", "WBP.821"],
    "hateful": ["WBP.366", "WBT.1195"],
}

# Readings tried and left out because they break a line that passes without them.
LEFT_OUT = {
    "housbondes": (2, False),  # breaks NPT.4104
    "have": (1, False),  # Skeat's rule 1 clips it, but clipped everywhere it breaks nine lines
}

# Readings that would mend Wife of Bath lines and break none, left out because a rhyme sounds
# what they drop: word -> (the entry tried, the lines it would mend, its rhyme pairs).
RHYME_LEFT_OUT = {
    "housbonde": (
        lex.LexEntry(ipa="ˈhuːs.bɔnd", core=2, final_e=False),
        ["WBP.453", "WBP.534", "WBP.745"],
        {("WBP.29", "WBP.30"), ("WBP.377", "WBP.378"), ("WBP.451", "WBP.452")}
        | {("WBP.479", "WBP.480"), ("ShipT.1357", "ShipT.1358")},
    ),
    "mercurie": (  # slurred -ie, as "glorie"
        lex.LexEntry(ipa="mɛr.ˈkyː.rjə", core=2, final_e=True),
        ["WBP.697", "WBP.699", "WBP.703", "WBP.705"],
        {("KnT.1385", "KnT.1386"), ("MerT.1733", "MerT.1734"), ("CYT.774", "CYT.775")},
    ),
}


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
    # the comments of the lexicon source, with their line breaks and "#" marks joined up
    source = re.sub(r"\n\s*# ?", " ", Path(lex.__file__).read_text("utf-8"))
    for needle in (
        "Wife of Bath pass (#135)",
        '"housbonde" read "hous-bond" (Skeat prints "housbond", E.698)',
        'it rhymes with "murye", "murie" and "porphurie"',
        '"Both _twyes_ and _owne_ are dissyllabic."',
        "\"'O Johnny, you are there, are you?'\"",
        "\"'Your heart hangs on a jolly pin,' i. e. is in a merry state.\"",
        '"The day of wedding cam", E.246',
        '"his hors in greet estat", A.203',
        '"to adopt the reading _hatel_ from MSS. Cp. Pt. Ln. instead of _hateful_"',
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
    assert set(MENDS[word]) <= with_entry - without


def test_all_entries_together_break_nothing(monkeypatch):
    lines = _touched(ENTRIES)
    with_entries = _passing(lines)
    for word in ENTRIES:
        monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    without = _passing(lines)
    assert without <= with_entries
    fixed = with_entries - without
    assert len(fixed) == FIXED_ALL
    assert len({r for r in fixed if r.startswith("WB")}) == FIXED_WB


@pytest.mark.parametrize("word", sorted(CITED))
def test_the_lines_skeat_cites_scan_only_with_the_entry(word, monkeypatch):
    lines = [ln for ln in LINES if ln.ref in CITED[word]]
    assert sorted(ln.ref for ln in lines) == sorted(CITED[word])
    assert _passing(lines) == set(CITED[word])
    monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    assert _passing(lines) == set()


@pytest.mark.parametrize("word", sorted(LEFT_OUT))
def test_left_out_readings_would_break_a_passing_line(word, monkeypatch):
    assert word not in lex.DEFAULT_LEXICON
    lines = BY_WORD[word]
    before = _passing(lines)
    core, final_e = LEFT_OUT[word]
    monkeypatch.setitem(lex.DEFAULT_LEXICON, word, lex.LexEntry(core=core, final_e=final_e))
    assert before - _passing(lines)


def test_wife_of_bath_report_counts_the_pass():
    summary = json.loads((CORPUS / "chaucer_wb_skeat.report.json").read_text("utf-8"))["summary"]
    assert (summary["passed"], summary["total"]) == (WB_PASSED, 1264)


@pytest.mark.parametrize("word", sorted(RHYME_LEFT_OUT))
def test_rhyme_left_out_readings_mend_lines_but_the_rhyme_sounds_what_they_drop(word, monkeypatch):
    from chaucer import rhyme

    assert word not in lex.DEFAULT_LEXICON
    entry, mends, pairs = RHYME_LEFT_OUT[word]
    lines = BY_WORD[word]
    before = _passing(lines)
    texts = {ln.ref: ln.text for ln in LINES}
    for a, b in pairs:  # each pair is a couplet whose last words rhyme on what the entry drops
        assert {normalize(WORD_RE.findall(texts[r])[-1]) for r in (a, b)} & {word}
        assert rhyme.ending(normalize(WORD_RE.findall(texts[a])[-1])).final_e == rhyme.SOUNDED
    monkeypatch.setitem(lex.DEFAULT_LEXICON, word, entry)
    after = _passing(lines)
    assert before <= after
    assert set(mends) <= after - before
    for a, b in pairs:
        ends = [rhyme.ending(normalize(WORD_RE.findall(texts[r])[-1])) for r in (a, b)]
        assert ends[0].transcribed != ends[1].transcribed, (a, b)
