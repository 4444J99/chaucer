"""The Knight's Tale lexicon pass (#87): each entry is cited, and none breaks a passing line.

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
    "statue": (1, True),
    "glorie": (1, True),
    "victorie": (2, True),
    "victories": (3, False),
    "storie": (1, True),
    "stories": (2, False),
    "memorie": (2, True),
    "oratorie": (3, True),
    "oratories": (4, False),
    "offertorie": (3, True),
    "consistorie": (3, True),
    "purgatorie": (3, True),
    "paritorie": (3, True),
    "stillatorie": (3, True),
    "descensories": (4, False),
    "sublymatories": (5, False),
    "nere": (1, False),
    "gonne": (1, False),
    "beautee": (2, False),
    "ielousye": (3, True),
    "iupiter": (3, False),
}

# Lines Skeat's notes and footnotes cite for an entry: each scans only with it.
CITED = {
    "statue": ["KnT.975", "MkT.3349"],  # note to B.3349: A.975, B.3349
    "glorie": ["MkT.3340"],  # note to B.3349: "like that in glorie in l. 3340"
    "victorie": ["MLT.967"],  # note to B.967: "Accent victorie on the o"
    "beautee": ["ClT.211"],  # footnote to E.211: "rest beautee, beute"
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
    source = Path(lex.__file__).read_text("utf-8")
    for needle in (
        "note to B.3349",
        "In the word\n    # _statue_ the second syllable is rapidly slurred over",
        "Accent _victorie_ on the _o_",
        '§ 19, rule 1, names "_nere_ (were not)"',
        "_Gonne_ is a mere auxiliary\n    # verb",
        '"E. bountee; _rest_ beautee, beute"',
        "Cf. the phrase 'paurosa gelosia'; Tes. v. 2",
        "Jupiter eum aqua perfunderet",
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
    assert len(fixed) == 138
    assert len({r for r in fixed if r.startswith("KnT.")}) == 43


@pytest.mark.parametrize("word", sorted(CITED))
def test_the_lines_skeat_cites_scan_only_with_the_entry(word, monkeypatch):
    lines = [ln for ln in LINES if ln.ref in CITED[word]]
    assert sorted(ln.ref for ln in lines) == sorted(CITED[word])
    assert _passing(lines) == set(CITED[word])
    monkeypatch.delitem(lex.DEFAULT_LEXICON, word)
    assert _passing(lines) == set()


def test_every_orie_word_in_the_corpus_has_an_entry():
    # the family is entered whole so that rhymes such as storie : offertorie (GP.709-710)
    # keep one transcription
    family = {w for w in BY_WORD if w.endswith(("orie", "ories"))}
    assert family and family <= set(lex.DEFAULT_LEXICON)


def test_knights_tale_report_counts_the_pass():
    summary = json.loads((CORPUS / "chaucer_knt_skeat.report.json").read_text("utf-8"))["summary"]
    assert (summary["passed"], summary["total"]) == (1758, 2250)
