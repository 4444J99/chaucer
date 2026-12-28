"""Sourced six-line tail-rhyme composition for Chaucer's teller slot."""

import copy
import itertools
import json
from pathlib import Path

import pytest

from chaucer import compose, orders, reconstruct, validation
from chaucer.corpus import parse_corpus, rhyme_pairs

ROOT = Path(__file__).parent.parent
CHAUCER_SLOTS = ("chaucer-pilgrim.homeward-1", "chaucer-pilgrim.homeward-2")


@pytest.mark.parametrize("slot_id", CHAUCER_SLOTS)
def test_chaucer_slot_composes_sourced_aabccb_stanzas_with_443443_feet(slot_id):
    _, _, _, _, result = _draft_inputs(slot_id)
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
        any(src.startswith("chaucer_th_skeat:Thop.") for src in line["sources"])
        for line in result["lines"]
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
    for t in templates:  # each source is exactly the span of the lines the template cites
        numbers = [int(ref.split(".")[1]) for cite in t.rhymes for ref in cite.refs]
        assert t.source == f"chaucer_th_skeat:Thop.{min(numbers)}-Thop.{max(numbers)}"
    assert all(len(t.rhymes) == 3 for t in templates)


def test_tail_rhyme_templates_are_distinct_and_carry_the_beat_fillers():
    catalogue = orders.load_catalogue()
    composition = compose.load_composition(catalogue, reconstruct.load_data(catalogue))
    templates = [t for t in composition.templates if t.form == "tail_rhyme"]
    assert len({t.lines for t in templates}) == len(templates)
    assert all(compose.template_fields(t) for t in templates)


@pytest.mark.parametrize("slot_id", CHAUCER_SLOTS)
def test_a_tail_rhyme_draft_does_not_repeat_one_stanza_for_every_beat(slot_id):
    _, _, _, _, result = _draft_inputs(slot_id)
    lines = [line["text"] for line in result["lines"]]
    stanzas = {tuple(lines[i : i + 6]) for i in range(0, len(lines), 6)}
    assert len(stanzas) == len(lines) // 6
    assert len(set(lines)) > len(lines) // 2


def test_chaucer_slots_list_covers_every_missing_chaucer_pilgrim_slot():
    catalogue = orders.load_catalogue()
    ledger = reconstruct.build_ledger(catalogue, reconstruct.load_data(catalogue))
    missing = tuple(s.id for s in ledger.missing if s.teller.key == "chaucer-pilgrim")
    assert missing == CHAUCER_SLOTS


def test_every_tail_rhyme_template_composes_for_every_filler():
    catalogue = orders.load_catalogue()
    data = reconstruct.load_data(catalogue)
    composition = compose.load_composition(catalogue, data)
    gp = parse_corpus((ROOT / "corpus/chaucer_gp_skeat.txt").read_bytes(), "chaucer_gp_skeat")
    texts = compose.load_texts(ROOT / "corpus", ["chaucer_th_skeat", "chaucer_mel_skeat"])
    profile = next(p for p in composition.tellers.values() if p.teller == "pilgrim")
    known = {compose._normalise(line.text) for line in gp}
    for tale in profile.tales:
        known |= {compose._normalise(line.text) for line in texts[tale.text]}
    gp_profile = validation.profile_corpus(gp)

    for template in (t for t in composition.templates if t.form == "tail_rhyme"):
        if template.function == "prologue":
            for trait in profile.traits:
                made = compose._couplet(
                    template, {"teller": (profile.teller,), "trait": trait.fill}, 0, None, known
                )
                assert made is not None, (template.id, trait.ref)
                for fill in trait.fill:
                    if compose.scan_line(fill).syllables > 7:
                        continue  # longer than a 4-foot tetrameter line can hold with a rhyme word
                    one = compose._couplet(
                        template, {"teller": (profile.teller,), "trait": (fill,)}, 0, None, known
                    )
                    assert one is not None, (template.id, trait.ref, fill)
                    _assert_valid_stanza(one[0], gp_profile, known, (template.id, fill))
                    assert f"bad {profile.teller}" not in one[0][0]
            continue

        field_names = sorted(compose.template_fields(template))
        for analogue_id in profile.analogues:
            adaptation = composition.adaptations[analogue_id]
            for combo in itertools.product(*(adaptation.fillers[name] for name in field_names)):
                fields = {name: (val,) for name, val in zip(field_names, combo, strict=True)}
                made = compose._couplet(template, fields, 0, None, known)
                assert made is not None, (template.id, analogue_id, fields)
                _assert_valid_stanza(made[0], gp_profile, known, (template.id, analogue_id, combo))
                if template.function == "opening":
                    assert "in that place" in made[0][2]


def _assert_valid_stanza(
    stanza_lines: tuple[str, ...],
    gp_profile: dict,
    known: set[str],
    context: tuple,
) -> None:
    assert len(stanza_lines) == 6, context
    for line, feet in zip(stanza_lines, (4, 4, 3, 4, 4, 3), strict=True):
        assert compose._normalise(line) not in known, (context, line)
        assert compose.validate(compose.scan_line(line), feet).ok, (context, line)
    raw = "# form: tail_rhyme MR\n# stanza: MR.1 aabccb 443443\n" + "\n".join(
        f"MR.{i}\t{line}" for i, line in enumerate(stanza_lines, 1)
    )
    parsed = parse_corpus(raw.encode(), "draft")
    report = validation.validate_passage(parsed, gp_profile, None, "gp")
    rhyme = next(c for c in report["criteria"] if c["id"] == "rhyme")
    assert rhyme["measured"]["ipa_rhymes"] == rhyme["measured"]["couplets"] == 3, (
        context,
        stanza_lines,
    )


def _draft_inputs(slot_id: str | None = None):
    """Build an in-memory synthetic template fixture, never a live narrative draft."""
    catalogue = orders.load_catalogue()
    data = reconstruct.load_data(catalogue)
    composition = compose.load_composition(catalogue, data)
    ledger = reconstruct.build_ledger(catalogue, data)
    gp = parse_corpus((ROOT / "corpus/chaucer_gp_skeat.txt").read_bytes(), "chaucer_gp_skeat")
    texts = compose.load_texts(ROOT / "corpus", ["chaucer_th_skeat", "chaucer_mel_skeat"])
    slot = compose.choose_slot(ledger, composition, "chaucer-pilgrim", slot_id)
    evidence = compose.dossier(catalogue, data, composition, ledger, slot, gp, texts)
    plan = compose.plan_tale(data, composition, slot, evidence)
    profile = composition.profile(slot.teller.gp_order)
    adaptation = composition.adaptations[plan["analogue"]]
    lines = []
    for beat in plan["beats"]:
        fields = dict(adaptation.fillers)
        if beat["function"] == "prologue":
            trait = next(t for t in profile.traits if t.ref == beat["trait"])
            fields = {"teller": (profile.teller,), "trait": trait.fill}
        template = next(
            t
            for t in composition.templates
            if t.form == "tail_rhyme" and t.function == beat["function"]
        )
        made, _ = compose._couplet(
            template, fields, compose._seed(slot.id) + beat["n"], None, set()
        )
        for text, feet in zip(made, (4, 4, 3, 4, 4, 3), strict=True):
            lines.append(
                {
                    "ref": f"MR.{len(lines) + 1}",
                    "text": text,
                    "label": "machine reconstruction",
                    "beat": beat["n"],
                    "sources": [*beat["sources"], template.source],
                    "scansion": compose._scan(text, None, feet),
                }
            )
    text = compose.render_file(data, composition, ledger, slot, plan, lines, data.start_date)
    parsed = parse_corpus(text.encode(), "draft")
    passage = validation.validate_passage(parsed, validation.profile_corpus(gp), None, "gp")
    result = {
        "file": text,
        "lines": lines,
        "tale_plan": plan,
        "score": {"passage_validation": passage},
    }
    return catalogue, data, composition, gp, result


def test_the_header_cites_each_stanzas_own_thopas_lines_not_one_fixed_range():
    _, _, composition, _, _ = _draft_inputs()
    sources = compose.analogue_sources(composition)
    spans = {t.source for t in composition.templates if t.form == "tail_rhyme"}
    assert len(spans) > 1
    for span in spans:
        first, last = span.split(":")[1].split("-")
        assert sources[span].endswith(f"lines {first}-{last}")
        assert "Thop.2017-Thop.2022" not in sources[span] or span.endswith("2017-Thop.2022")


def test_a_template_source_that_does_not_cover_its_cited_lines_is_refused():
    catalogue = orders.load_catalogue()
    data = reconstruct.load_data(catalogue)
    raw = json.loads((ROOT / "src/chaucer/data/composition.json").read_text("utf-8"))
    bad = copy.deepcopy(raw)
    template = next(t for t in bad["templates"] if t.get("form") == "tail_rhyme")
    template["source"] = "chaucer_th_skeat:Thop.2017-Thop.2022"
    template["rhymes"][1]["refs"] = ["Thop.2084", "Thop.2085"]
    with pytest.raises(compose.CompositionError, match="outside the source range"):
        compose.validate_composition(bad, catalogue, data, json.dumps(bad))
    worse = copy.deepcopy(raw)
    next(t for t in worse["templates"] if t.get("form") == "tail_rhyme")["source"] = "Thop.1-2"
    with pytest.raises(compose.CompositionError, match="source must be"):
        compose.validate_composition(worse, catalogue, data, json.dumps(worse))


@pytest.mark.parametrize(
    ("slot_id", "expected_lines"),
    [("chaucer-pilgrim.homeward-1", 60), ("chaucer-pilgrim.homeward-2", 54)],
)
def test_check_reconstruction_scans_a_tail_rhyme_draft_at_4_4_3_4_4_3(slot_id, expected_lines):
    catalogue, data, composition, gp, result = _draft_inputs(slot_id)
    extra = compose.analogue_sources(composition)
    report = reconstruct.check_reconstruction(
        result["file"], catalogue, data, gp, extra_sources=extra
    )
    assert report["form"] == "tail_rhyme"
    assert report["summary"]["total"] == report["lines_checked"] == expected_lines
    assert report["summary"]["failed"] == 0


def test_check_reconstruction_fails_a_tail_rhyme_line_of_the_wrong_length():
    catalogue, data, composition, gp, result = _draft_inputs()
    extra = compose.analogue_sources(composition)
    rows = result["file"].split("\n")
    index = next(i for i, row in enumerate(rows) if row.startswith("MR.3\t"))
    rows[index] = "MR.3\tAnd bad hem herkne to his wonderful long tale of armes and ladyes"
    report = reconstruct.check_reconstruction(
        "\n".join(rows), catalogue, data, gp, extra_sources=extra
    )
    assert report["summary"]["failed"] >= 1
    assert next(r for r in report["lines"] if r["ref"] == "MR.3")["ok"] is False
