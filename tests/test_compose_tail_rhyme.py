"""Sourced six-line tail-rhyme composition for Chaucer's teller slot."""

from pathlib import Path

from chaucer import compose, orders, reconstruct
from chaucer.corpus import parse_corpus, rhyme_pairs

ROOT = Path(__file__).parent.parent


def test_chaucer_slot_composes_sourced_aabccb_stanzas_with_443443_feet():
    catalogue = orders.load_catalogue()
    data = reconstruct.load_data(catalogue)
    composition = compose.load_composition(catalogue, data)
    ledger = reconstruct.build_ledger(catalogue, data)
    gp = parse_corpus((ROOT / "corpus/chaucer_gp_skeat.txt").read_bytes(), "chaucer_gp_skeat")
    texts = compose.load_texts(ROOT / "corpus", ["chaucer_th_skeat", "chaucer_mel_skeat"])

    result = compose.reconstruct_tale(
        catalogue, data, composition, ledger, gp, "chaucer-pilgrim", texts=texts
    )
    drafted = parse_corpus(result["file"].encode(), "draft")

    assert result["tale_plan"]["verse_form"] == "tail_rhyme"
    assert len(drafted) % 6 == 0
    for offset in range(0, len(drafted), 6):
        stanza = drafted[offset : offset + 6]
        assert [line.feet for line in stanza] == [4, 4, 3, 4, 4, 3]
        assert {line.scheme for line in stanza} == {"aabccb"}
        assert [(a.stanza_line, b.stanza_line) for a, b in rhyme_pairs(stanza)] == [
            (1, 2),
            (4, 5),
            (3, 6),
        ]
    assert all(line["label"] == "machine reconstruction" for line in result["lines"])
    assert all(line["scansion"]["ok"] for line in result["lines"])
    assert all(
        "chaucer_th_skeat:Thop.2017-Thop.2022" in line["sources"] for line in result["lines"]
    )
    rhyme = next(
        criterion
        for criterion in result["score"]["passage_validation"]["criteria"]
        if criterion["id"] == "rhyme"
    )
    assert rhyme["measured"]["ipa_rhymes"] == rhyme["measured"]["couplets"]
    assert "not by Geoffrey Chaucer" in result["file"]
    assert "not the project owner's writing" in result["file"]


def test_every_tail_rhyme_template_cites_skeat_and_attested_rhyme_pairs():
    catalogue = orders.load_catalogue()
    composition = compose.load_composition(catalogue, reconstruct.load_data(catalogue))
    templates = [t for t in composition.templates if t.form == "tail_rhyme"]
    assert {t.function for t in templates} == set(compose.FUNCTIONS)
    assert all(t.source == "chaucer_th_skeat:Thop.2017-Thop.2022" for t in templates)
    assert all(len(t.rhymes) == 3 for t in templates)


def test_tail_rhyme_templates_are_distinct_and_carry_the_beat_fillers():
    catalogue = orders.load_catalogue()
    composition = compose.load_composition(catalogue, reconstruct.load_data(catalogue))
    templates = [t for t in composition.templates if t.form == "tail_rhyme"]
    assert len({t.lines for t in templates}) == len(templates)
    assert all(compose.template_fields(t) for t in templates)


def test_a_tail_rhyme_draft_does_not_repeat_one_stanza_for_every_beat():
    catalogue = orders.load_catalogue()
    data = reconstruct.load_data(catalogue)
    composition = compose.load_composition(catalogue, data)
    ledger = reconstruct.build_ledger(catalogue, data)
    gp = parse_corpus((ROOT / "corpus/chaucer_gp_skeat.txt").read_bytes(), "chaucer_gp_skeat")
    texts = compose.load_texts(ROOT / "corpus", ["chaucer_th_skeat", "chaucer_mel_skeat"])
    result = compose.reconstruct_tale(
        catalogue, data, composition, ledger, gp, "chaucer-pilgrim", texts=texts
    )
    lines = [line["text"] for line in result["lines"]]
    stanzas = {tuple(lines[i : i + 6]) for i in range(0, len(lines), 6)}
    assert len(stanzas) == len(lines) // 6
    assert len(set(lines)) > len(lines) // 2
