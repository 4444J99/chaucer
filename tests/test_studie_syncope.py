"""The finding of #239: *studie* as a syncope fixes five lines but breaks KnT.1530."""

from pathlib import Path

from chaucer.corpus import parse_corpus
from chaucer.middle_english.lexicon import LexEntry, merge
from chaucer.middle_english.phonology import analyze
from chaucer.middle_english.scansion import validate_line

CORPUS = Path(__file__).resolve().parent.parent / "corpus"


def test_studie_syncope_breaks_knt_1530_and_so_is_not_entered():
    base = merge(None)
    assert "studie" not in base
    analysis = analyze("studie", base)
    trial = dict(base)
    trial["studie"] = LexEntry(core=analysis.core - 1, final_e=analysis.final_e)
    fixed, broken = set(), set()
    for stem in ("gp", "knt", "fkl", "sum"):
        path = CORPUS / f"chaucer_{stem}_skeat.txt"
        for ln in parse_corpus(path.read_bytes(), path.stem):
            words = ln.text.lower().replace("studieth", "").replace("studien", "")
            if "studie" not in words:
                continue
            before = validate_line(ln.text, base, ln.feet).ok
            after = validate_line(ln.text, trial, ln.feet).ok
            if after and not before:
                fixed.add(ln.ref)
            if before and not after:
                broken.add(ln.ref)
    assert {"GP.184", "GP.303", "GP.438", "SumT.1819"} <= fixed
    assert broken == {"KnT.1530"}
