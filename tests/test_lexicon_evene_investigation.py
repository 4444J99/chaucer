"""Investigation after #256 (bisy): Skeat evidence for *evene*.

The pinned Skeat glossarial index defines *even* / *evene* as sense only (even, equal,
exact). No footnote in volumes 4–5 ties the spelling to a syllable count. A count-only
``LexEntry`` that mends five failing lines would also set the line-final reading at
KnT.1523 (rhyme with *stevene*), which the repository excludes without Skeat metre
evidence (README, Knight's Tale pass candidates left out).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from chaucer.corpus import parse_corpus
from chaucer.middle_english import lexicon as lex
from chaucer.middle_english.lexicon import LexEntry
from chaucer.middle_english.phonology import WORD_RE, normalize
from chaucer.middle_english.scansion import validate_line

ROOT = Path(__file__).resolve().parents[1]
GLOSSARY = ROOT / "src" / "chaucer" / "data" / "glossary_seed.tsv"

EVENE_LINES = (
    "ClT.811",
    "FranT.1069",
    "GP.83",
    "KnT.1060",
    "KnT.1523",
)
LINE_END = "KnT.1523"


def _corpus_lines():
    out = []
    for path in sorted((ROOT / "corpus").glob("chaucer_*_skeat.txt")):
        out += [ln for ln in parse_corpus(path.read_bytes(), path.stem) if ln.form != "prose"]
    return out


def _refs_for_evene():
    lines = _corpus_lines()
    refs = []
    for ln in lines:
        if "evene" in {normalize(raw) for raw in WORD_RE.findall(ln.text)}:
            refs.append(ln.ref)
    return refs


def _trial(core: int, final_e: bool | None, *, slurred_before=()):
    entry_kw = {"core": core}
    if final_e is not None:
        entry_kw["final_e"] = final_e
    if slurred_before:
        entry_kw["slurred_before"] = slurred_before
    entry = LexEntry(**entry_kw)
    lexicon = {**lex.DEFAULT_LEXICON, "evene": entry}
    mended, broken = [], []
    for ln in _corpus_lines():
        if "evene" not in {normalize(raw) for raw in WORD_RE.findall(ln.text)}:
            continue
        ok0 = validate_line(ln.text, None, ln.feet).ok
        ok1 = validate_line(ln.text, lexicon, ln.feet).ok
        if ok1 and not ok0:
            mended.append(ln.ref)
        if ok0 and not ok1:
            broken.append(ln.ref)
    return mended, broken


def test_evene_occurs_only_on_these_five_committed_lines():
    assert sorted(_refs_for_evene()) == sorted(EVENE_LINES)


def test_evene_once_ends_a_verse_line():
    lines = {ln.ref: ln for ln in _corpus_lines()}
    ln = lines[LINE_END]
    assert normalize(WORD_RE.findall(ln.text)[-1]) == "evene"


def test_two_syllables_without_final_e_mends_two_lines_not_four():
    mended, broken = _trial(2, False)
    assert broken == []
    assert sorted(mended) == ["ClT.811", "GP.83"]


def test_one_syllable_mends_all_five_but_sets_line_final_reading():
    mended, broken = _trial(1, True)
    assert broken == []
    assert sorted(mended) == sorted(EVENE_LINES)


def test_skeat_glossary_gives_sense_not_metre_for_even():
    rows = [line for line in GLOSSARY.read_text("utf-8").splitlines() if line.startswith("even\t")]
    assert rows, "expected glossarial index row for even"
    joined = " ".join(rows)
    assert "equal" in joined or "exact" in joined
    assert "syllable" not in joined.lower()
    assert "pp." not in joined  # no Works vol. VI intro cross-reference like bisy


@pytest.mark.parametrize(
    "core, final_e",
    [(1, True), (1, False), (2, True)],
)
def test_count_only_readings_with_three_or_more_mends_include_line_end(core, final_e):
    mended, broken = _trial(core, final_e)
    assert broken == []
    if len(mended) >= 3:
        assert LINE_END in mended
