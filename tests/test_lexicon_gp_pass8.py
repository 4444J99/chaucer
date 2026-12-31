"""Skeat's note to A.148: "she" is very light before "if" (GP.148 is the only such line)."""

from __future__ import annotations

from pathlib import Path

from chaucer.corpus import parse_corpus
from chaucer.middle_english import lexicon as lex
from chaucer.middle_english.lexicon import LexEntry
from chaucer.middle_english.scansion import scan_line, validate_line

ROOT = Path(__file__).resolve().parents[1]
GP148 = "But sore weep she if oon of hem were deed,"


def _verse_lines():
    out = []
    for path in sorted((ROOT / "corpus").glob("chaucer_*_skeat.txt")):
        out += [ln for ln in parse_corpus(path.read_bytes(), path.stem) if ln.form != "prose"]
    return out


def test_she_is_slurred_only_before_if():
    assert lex.DEFAULT_LEXICON["she"].slurred_before == ("if",)
    assert next(w for w in scan_line(GP148).words if w.word == "she").syllables == 0
    other = "And she if oon of hem were deed,"
    assert next(w for w in scan_line(other).words if w.word == "she").syllables == 0
    plain = "And she was ful of love and of pitee,"
    assert next(w for w in scan_line(plain).words if w.word == "she").syllables == 1


def test_gp_148_passes_with_the_entry_and_fails_without_it_and_nothing_else_changes(monkeypatch):
    lines = [ln for ln in _verse_lines() if " she " in f" {ln.text.lower()} "]
    with_entry = {ln.ref for ln in lines if validate_line(ln.text, None, ln.feet).ok}
    monkeypatch.setitem(lex.DEFAULT_LEXICON, "she", LexEntry(ipa="ʃeː"))
    without = {ln.ref for ln in lines if validate_line(ln.text, None, ln.feet).ok}
    assert without <= with_entry
    assert with_entry - without == {"GP.148"}
