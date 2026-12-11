"""Skeat's own examples of slurred light syllables (Works, vol. VI, pp. lxiii-lxiv)."""

import pytest

from chaucer.middle_english.scansion import validate_line


@pytest.mark.parametrize(
    "line",
    [
        "Of Algezir, and riden in Belmarye.",  # A.57
        "And over-al, ther as profit sholde aryse,",  # A.249
        "Ful thredbar was his overest courtepy;",  # A.290
        "For he had geten him yet no benefyce,",  # A.291
        "Than robes riche, or fithele, or gay sautrye.",  # A.296
        "The hote somer had maad his hewe al broun;",  # A.394
        "By water he sente hem hoom to every lond.",  # A.400
    ],
)
def test_skeat_examples_scan(line):
    assert validate_line(line).ok


def test_a_pause_prevents_slurring():
    assert validate_line("And over al ther he cam in his contree,").syllables == 10
    assert validate_line("And over, al ther he cam in his contree,").syllables == 11


def test_spaced_words_closing_a_line_are_not_slurred():
    assert validate_line("That wommen mighte wade it over al.").ok  # SumT.2084
    assert validate_line("Freely to goon, wher that him liste over-al,").ok  # KnT.1207


def test_no_slur_before_other_words():
    assert (
        validate_line("As blody dropes over see ther ronne,").syllables
        == validate_line("As blody dropes over lee ther ronne,").syllables
    )
    assert validate_line("To fecchen water at a welle is went,").ok
