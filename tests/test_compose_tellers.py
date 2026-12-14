"""Reconstruction for tellers who have a surviving tale: their second and homeward slots."""

from __future__ import annotations

import copy
import dataclasses
import json
from pathlib import Path

import pytest

from chaucer import compose, orders, reconstruct, sources
from chaucer.cli import main
from chaucer.corpus import parse_corpus, part_of, rhyme_pairs
from chaucer.reader import SHORT_NAMES
from chaucer.validation import rhyme_key, words

ROOT = Path(__file__).parent.parent
CORPUS = ROOT / "corpus" / "chaucer_gp_skeat.txt"
COMPOSITION = Path(compose.__file__).parent / "data" / "composition.json"


@pytest.fixture(scope="module")
def inputs():
    cat = orders.load_catalogue()
    data = reconstruct.load_data(cat)
    comp = compose.load_composition(cat, data)
    ledger = reconstruct.build_ledger(cat, data)
    gp = parse_corpus(CORPUS.read_bytes(), CORPUS.stem)
    texts = compose.load_texts(ROOT / "corpus", compose.tale_texts(comp))
    return cat, data, comp, ledger, gp, texts


@pytest.fixture(scope="module")
def every_slot(inputs):
    """Every missing slot under the default plan, composed once."""
    cat, data, comp, ledger, gp, texts = inputs
    return {
        s.id: compose.reconstruct_tale(cat, data, comp, ledger, gp, s.teller.key, s.id, texts=texts)
        for s in ledger.missing
    }


def _tale(inputs, slot_id: str) -> dict:
    cat, data, comp, ledger, gp, texts = inputs
    slot = next(s for s in ledger.missing if s.id == slot_id)
    return compose.reconstruct_tale(
        cat, data, comp, ledger, gp, slot.teller.key, slot_id, texts=texts
    )


def _raw() -> dict:
    return json.loads(COMPOSITION.read_text("utf-8"))


def test_all_101_missing_slots_compose_scan_and_copy_no_corpus_line(inputs, every_slot):
    cat, data, comp, ledger, gp, _ = inputs
    assert len(every_slot) == len(ledger.missing) == 101
    known = {}
    for stem in SHORT_NAMES:  # every committed text, the Tales and the others
        for line in parse_corpus((ROOT / "corpus" / f"{stem}.txt").read_bytes(), stem):
            known[compose._normalise(line.text)] = f"{stem}:{line.ref}"
    for slot_id, result in every_slot.items():
        assert result["score"]["accepted"], slot_id
        assert len(result["lines"]) >= 14, slot_id
        for line in result["lines"]:
            assert line["label"] == "machine reconstruction", slot_id
            assert line["sources"], slot_id
            assert line["scansion"]["ok"], (slot_id, line["text"])
            assert compose._normalise(line["text"]) not in known, (slot_id, line["text"])
        # The file as written passes the gate, with the tale ranges resolved as sources.
        report = reconstruct.check_reconstruction(
            result["file"], cat, data, gp, extra_sources=compose.analogue_sources(comp)
        )
        if report["summary"] is not None:
            assert report["summary"]["passed"] == report["summary"]["total"], slot_id


def test_every_teller_with_a_surviving_tale_has_a_profile(inputs):
    _, _, comp, ledger, gp, texts = inputs
    told = {t.key for t in ledger.tellers if t.tales}
    assert told == {t.key for t in ledger.tellers if t.gp_order in comp.tellers}
    assert len(comp.tellers) == 22
    assert compose.served_keys(ledger, comp) == {t.key for t in ledger.tellers}
    compose.verify_traits(comp, gp)
    compose.verify_tale_ranges(comp, texts)
    for profile in comp.tellers.values():
        assert profile.choice and len(profile.analogues) == 2


def test_each_tale_range_is_the_tale_itself_in_its_committed_text(inputs):
    cat, _, comp, _, _, texts = inputs
    for profile in comp.tellers.values():
        for tale in profile.tales:
            rows = texts[tale.text]
            part = part_of(tale.start)
            assert part == part_of(tale.end)
            run = [r.ref for r in rows if part_of(r.ref) == part]
            assert (run[0], run[-1]) == (tale.start, tale.end), tale.work
            assert cat.works[tale.work].gp_order == profile.gp_order


def test_the_dossier_quotes_the_portrait_cites_the_tale_its_links_and_its_sources(inputs):
    ev = _tale(inputs, "clerk.outbound-2")["evidence"]
    assert ev["portrait"]["source"] == "chaucer-gp-skeat:GP.285-GP.308"
    assert ev["portrait"]["lines"][0]["text"].startswith("A CLERK ther was of Oxenford")
    [tale] = ev["surviving_tales"]
    assert tale["source"] == "chaucer_cl_skeat:ClT.57-ClT.1176" and tale["lines"] == 1120
    assert ev["links_scope"].startswith("Computed from the committed corpus text")
    assert [x["source"] for x in ev["link_parts"]] == [
        "chaucer_cl_skeat:ClP.1-ClP.56",
        "chaucer_cl_skeat:ClEnv.1177-ClEnv.1212",
    ]
    [cited] = ev["sources_analogues"]
    data = sources.load_sources_data()
    assert [e["id"] for e in cited["entries"]] == [e.id for e in data.tales["clerk"].entries]
    assert all(e["citations"] for e in cited["entries"])
    assert ev["analogue_choice"].startswith("The catalogue's genre for The Clerk's Tale")
    for a in ev["analogues"]:
        assert a["edition"] and a["public_domain"] and a["uncertain"]


def test_the_knight_has_no_link_parts_and_chaucer_cites_both_his_tales(inputs):
    ev = _tale(inputs, "knight.outbound-2")["evidence"]
    assert ev["link_parts"] == []  # the Knight's Tale is the whole committed text
    ev = _tale(inputs, "chaucer-pilgrim.homeward-1")["evidence"]
    assert [t["source"] for t in ev["surviving_tales"]] == [
        "chaucer_th_skeat:Thop.1902-Thop.2108",
        "chaucer_mel_skeat:Mel.2157-Mel.3078",
    ]
    assert [t["work"] for t in ev["sources_analogues"]] == ["sir-thopas", "melibee"]


def test_the_prologue_cites_the_portrait_and_the_surviving_tale(inputs):
    plan = _tale(inputs, "knight.outbound-2")["tale_plan"]
    first = plan["beats"][0]
    assert first["function"] == "prologue"
    assert first["sources"][0].startswith("chaucer-gp-skeat:GP.")
    assert first["sources"][1:] == ["chaucer_knt_skeat:KnT.859-KnT.3108"]
    assert "already told The Knight's Tale" in first["gloss"]


@pytest.mark.parametrize(
    ("slot", "composed", "recorded", "reason"),
    [
        ("knight.outbound-2", "heroic_couplet", "heroic_couplet", "which the composer follows"),
        ("clerk.outbound-2", "rhyme_royal", "rhyme_royal", "which the composer follows"),
        ("prioress.homeward-1", "rhyme_royal", "rhyme_royal", "which the composer follows"),
        ("monk.outbound-2", "monk_stanza", "monk_stanza", "which the composer follows"),
        ("monk.homeward-2", "monk_stanza", "monk_stanza", "which the composer follows"),
        ("parson.outbound-2", "heroic_couplet", "prose", "the prose of the surviving tale"),
        ("chaucer-pilgrim.homeward-2", "tail_rhyme", "tail_rhyme", "which the composer follows"),
    ],
)
def test_the_verse_form_follows_the_surviving_tale_and_the_plan_says_which(
    inputs, slot, composed, recorded, reason
):
    result = _tale(inputs, slot)
    plan = result["tale_plan"]
    assert plan["verse_form"] == composed
    assert plan["model_verse_form"] == recorded
    assert reason in plan["verse_form_reason"]
    header = next(r for r in result["file"].splitlines() if r.startswith("# model:"))
    assert header.endswith(f"verse form {composed}") or f"surviving tale is in {recorded}" in header
    if composed != "heroic_couplet":
        size = compose.COMPOSED_FORMS[composed]
        assert f"# form: {composed} MR" in result["file"]
        assert len(result["lines"]) % size == 0
        for beat in plan["beats"]:
            assert sum(1 for x in result["lines"] if x["beat"] == beat["n"]) == size
    else:
        assert "# form:" not in result["file"]
        assert len(result["lines"]) % 2 == 0


def test_rhyme_royal_drafts_are_read_by_their_stanzas(inputs):
    result = _tale(inputs, "second-nun.outbound-2")
    lines = parse_corpus(result["file"].encode(), "draft")
    assert {x.form for x in lines} == {"rhyme_royal"}
    rhyme = next(c for c in result["score"]["passage_validation"]["criteria"] if c["id"] == "rhyme")
    # ababbcc: four rhyme pairs per stanza (1-3, 2-4, 4-5, 6-7), not three couplets and a line
    assert rhyme["measured"]["couplets"] == len(lines) // 7 * 4
    assert rhyme["measured"]["unpaired_line"] is None


def test_tellers_with_a_tale_open_with_a_told_prologue_and_taleless_pilgrims_never_do(
    inputs, every_slot
):
    _, _, comp, _, _, _ = inputs
    scope = {t.id: t.scope for t in comp.templates}
    for slot_id, result in every_slot.items():
        told = result["evidence"]["teller"]["gp_order"] in comp.tellers
        first = result["lines"][0]
        assert (scope[first["template"]] == "told") is told, slot_id
        if not told:
            assert {scope[x["template"]] for x in result["lines"]} == {"any"}, slot_id


def test_the_two_analogues_alternate_over_a_tellers_slots(inputs):
    analogues = [
        _tale(inputs, f"miller.{s}")["tale_plan"]["analogue"]
        for s in ("outbound-2", "homeward-1", "homeward-2")
    ]
    assert analogues == ["dame-sirith", "beryn", "dame-sirith"]


def test_the_composer_needs_the_tale_texts_for_a_teller_with_a_tale(inputs):
    cat, data, comp, ledger, gp, texts = inputs
    with pytest.raises(compose.CompositionError, match="are needed to cite it"):
        compose.reconstruct_tale(cat, data, comp, ledger, gp, "clerk", "clerk.outbound-2")
    broken = dict(texts)
    broken["chaucer_cl_skeat"] = [x for x in texts["chaucer_cl_skeat"] if x.ref != "ClT.57"]
    with pytest.raises(compose.CompositionError, match="not a range"):
        compose.reconstruct_tale(
            cat, data, comp, ledger, gp, "clerk", "clerk.outbound-2", texts=broken
        )


def test_the_one_tale_plan_leaves_no_slot_for_a_teller_with_a_tale(inputs):
    cat, data, comp, _, gp, texts = inputs
    ledger = reconstruct.build_ledger(cat, data, "one-tale")
    with pytest.raises(compose.CompositionError, match="no missing slot"):
        compose.reconstruct_tale(cat, data, comp, ledger, gp, "clerk", texts=texts)


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda d: d["tellers"][0].update(gp_order=3), "with a surviving tale"),
        (lambda d: d["tellers"][0].update(gp_order=32), "with a surviving tale"),
        (lambda d: d["tellers"].append(copy.deepcopy(d["tellers"][0])), "duplicate gp_order"),
        (lambda d: d["tellers"].pop(), "no teller profile"),
        (lambda d: d["tellers"][0]["tales"][0].update(work="miller"), "exactly the surviving"),
        (lambda d: d["tellers"][-1]["tales"].pop(), "exactly the surviving"),
        (lambda d: d["tellers"][0].update(choice=""), "choice"),
        (lambda d: d["tellers"][0].update(analogues=["nowhere"]), "unknown analogue"),
        (lambda d: d["forms"].pop("prose"), "no choice for"),
        (lambda d: d["forms"]["prose"].update(compose="prose"), "compose must be one of"),
        (lambda d: d["forms"]["rhyme_royal"].update(compose="heroic_couplet"), "follows it"),
        (lambda d: d["forms"]["prose"].update(reason=""), "reason"),
        (lambda d: d.pop("forms"), "data.forms"),
        (lambda d: _template(d, "hero-rr-1").update(form="sonnet"), "form must be one of"),
        (lambda d: _template(d, "hero-rr-1")["lines"].pop(), "one stanza"),
        (lambda d: _template(d, "hero-rr-1").update(scope="all"), "scope must be one of"),
        (lambda d: _template(d, "hero-rr-1").update(scope="any"), "scope 'told'"),
        (lambda d: _template(d, "hero-mk-1")["lines"].pop(), r"one stanza \(8 lines\)"),
        (lambda d: _template(d, "hero-mk-1").pop("rhymes"), "must cite every rhyme pair"),
        (lambda d: _template(d, "hero-mk-1")["rhymes"].pop(), "must cite the 5 pairs"),
        (lambda d: _template(d, "hero-mk-1")["rhymes"][0].update(lines=[1, 2]), r"\[1, 3\]"),
        (lambda d: _template(d, "hero-mk-1")["rhymes"][1].update(words=["x", "y"]), "not the"),
        (lambda d: _template(d, "hero-mk-1")["rhymes"][1].update(refs=["GP.1"]), "pair"),
        (
            lambda d: _template(d, "hero-mk-1")["lines"].__setitem__(7, "Ne noon [so|ne] {hero}"),
            "fixed rhyme word",
        ),
        (lambda d: _template(d, "hero-rr-1").update(rhymes=[]), "rhymes is given only for"),
        (
            lambda d: d.update(
                templates=[t for t in d["templates"] if not t["id"].startswith("moral-mk")]
            ),
            "has no monk_stanza template",
        ),
        (
            lambda d: d.update(
                templates=[t for t in d["templates"] if not t["id"].startswith("prologue-told")]
            ),
            "prologue template with scope 'told'",
        ),
        (
            lambda d: d.update(templates=[t for t in d["templates"] if t["id"] != "test-rr-1"]),
            None,  # one stanza per function is enough
        ),
        (
            lambda d: d.update(
                templates=[t for t in d["templates"] if not t["id"].startswith("test-rr")]
            ),
            "has no rhyme_royal template",
        ),
    ],
)
def test_invalid_teller_and_form_data_is_rejected(mutate, message):
    raw = copy.deepcopy(_raw())
    mutate(raw)
    cat = orders.load_catalogue()
    data = reconstruct.load_data(cat)
    if message is None:
        compose.validate_composition(raw, cat, data)
        return
    with pytest.raises(compose.CompositionError, match=message):
        compose.validate_composition(raw, cat, data)


def _template(raw: dict, tid: str) -> dict:
    return next(t for t in raw["templates"] if t["id"] == tid)


def test_every_analogue_is_cited_and_used(inputs):
    _, _, comp, _, _, _ = inputs
    used = {a for p in [*comp.pilgrims.values(), *comp.tellers.values()] for a in p.analogues}
    assert used == set(comp.analogues) == set(comp.adaptations)
    for analogue in comp.analogues.values():
        assert analogue.edition and analogue.public_domain and analogue.summary
        assert analogue.uncertain, analogue.id  # nothing here was checked against the volume


def test_the_checker_resolves_a_tale_range_only_when_told_it(inputs):
    cat, data, comp, _, gp, _ = inputs
    text = _tale(inputs, "knight.outbound-2")["file"]
    extra = {k: v for k, v in compose.analogue_sources(comp).items() if k.startswith("analogue:")}
    with pytest.raises(reconstruct.ReconstructionError, match="chaucer_knt_skeat"):
        reconstruct.check_reconstruction(text, cat, data, gp, extra_sources=extra)
    report = reconstruct.check_reconstruction(
        text, cat, data, gp, extra_sources=compose.analogue_sources(comp)
    )
    assert "chaucer_knt_skeat:KnT.859-KnT.3108" in report["sources"]


def test_cli_composes_and_checks_a_teller_with_a_tale(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(ROOT)
    out = tmp_path / "monk.txt"
    assert main(["reconstruct-tale", "--pilgrim", "monk", "-o", str(out)]) == 0
    err = capsys.readouterr().err
    assert "monk.outbound-2: 72/72 lines scan" in err and "check-reconstruction: 72/72" in err
    assert main(["check-reconstruction", str(out), "--min-pass-rate", "1"]) == 0
    assert "form: monk_stanza" in capsys.readouterr().out

    assert main(["reconstruct-tale", "--pilgrim", "parson", "--slot", "parson.homeward-2"]) == 0
    err = capsys.readouterr().err
    assert "parson.homeward-2" in err and "no meter gate for prose" in err

    assert main(["reconstruct-tale", "--pilgrim", "clerk", "--format", "text"]) == 0
    text = capsys.readouterr().out
    assert "Surviving tale: The Clerk's Tale, chaucer_cl_skeat:ClT.57-ClT.1176" in text
    assert "Sources and analogues of The Clerk's Tale (data/sources_analogues.json):" in text
    assert "Verse form: the verse form of The Clerk's Tale, which the composer follows" in text

    assert main(["reconstruct-tale", "--pilgrim", "parson", "--format", "text"]) == 0
    assert "no meter gate for the slot's recorded form (prose)" in capsys.readouterr().out


# --------------------------------------------------------------------------- the Monk's stanza

MONK_SLOTS = ("monk.outbound-2", "monk.homeward-1", "monk.homeward-2")


def _rhyme_index() -> dict:
    return json.loads((ROOT / "corpus" / "rhyme" / "rhyme_index.json").read_text("utf-8"))


def test_every_monk_slot_is_drafted_in_the_monks_stanza(inputs):
    ledger = inputs[3]
    assert sorted(s.id for s in ledger.missing if s.teller.key == "monk") == sorted(MONK_SLOTS)
    for slot_id in MONK_SLOTS:
        result = _tale(inputs, slot_id)
        assert result["tale_plan"]["verse_form"] == "monk_stanza", slot_id
        assert "# form: monk_stanza MR" in result["file"]
        assert result["score"]["form"] == "monk_stanza"
        assert result["score"]["meter"]["passed"] == result["score"]["meter"]["total"]
        # every beat is one stanza from its own template: none is used twice in one draft
        by_beat = {}
        for x in result["lines"]:
            by_beat.setdefault(x["beat"], []).append(x)
        assert all(len(rows) == 8 for rows in by_beat.values()), slot_id
        templates = [rows[0]["template"] for rows in by_beat.values()]
        assert len(templates) == len(set(templates)), slot_id
        assert all(t.endswith(tuple(f"-mk-{n}" for n in range(1, 10))) for t in templates)
        # the validator reads the draft by the Monk's eight-line stanzas
        parsed = parse_corpus(result["file"].encode(), "draft")
        assert {x.form for x in parsed} == {"monk_stanza"}
        assert len(rhyme_pairs(parsed)) == 5 * len(by_beat)
        # deterministic byte for byte
        assert _tale(inputs, slot_id)["file"] == result["file"]


@pytest.mark.parametrize("slot_id", MONK_SLOTS)
def test_each_monk_stanza_rhymes_ababbcbc_line_by_line(inputs, slot_id):
    result = _tale(inputs, slot_id)
    lines = [x["text"] for x in result["lines"]]
    for start in range(0, len(lines), 8):
        stanza = lines[start : start + 8]
        ends = [words(line)[-1].lower() for line in stanza]
        keys = [rhyme_key(word) for word in ends]
        for letter in "abc":
            rows = [n for n, x in enumerate("ababbcbc") if x == letter]
            assert len({keys[n] for n in rows}) == 1, (slot_id, start, letter, ends)
            assert len({ends[n] for n in rows}) == len(rows), (slot_id, start, letter, ends)
        assert keys[0] != keys[1] and keys[1] != keys[5] and keys[0] != keys[5], (slot_id, ends)


def test_monk_stanza_rhyme_pairs_are_cited_from_the_committed_rhyme_index(inputs):
    _, _, comp, _, _, _ = inputs
    stanzas = [t for t in comp.templates if t.form == "monk_stanza"]
    assert {t.function for t in stanzas} == set(compose.FUNCTIONS)
    assert all(t.scope == "told" for t in stanzas)
    assert compose.verify_template_rhymes(comp, _rhyme_index()) == sum(
        len(template.rhymes) for template in comp.templates
    )
    for template in stanzas:
        assert [(c.a, c.b) for c in template.rhymes] == [(1, 3), (2, 4), (4, 5), (5, 7), (6, 8)]
        for cite in template.rhymes:
            assert cite.words == (
                compose.rhyme_word(template.lines[cite.a - 1]),
                compose.rhyme_word(template.lines[cite.b - 1]),
            )


@pytest.mark.parametrize(
    ("refs", "message"),
    [(("GP.1", "GP.3"), "not an indexed pair"), (("GP.1", "GP.2"), "rhymes")],
)
def test_a_rhyme_citation_the_index_does_not_attest_is_refused(inputs, refs, message):
    _, _, comp, _, _, _ = inputs
    template = next(t for t in comp.templates if t.id == "hero-mk-1")
    bad = compose.RhymeCitation(1, 3, template.rhymes[0].words, refs)
    broken = dataclasses.replace(template, rhymes=(bad, *template.rhymes[1:]))
    other = tuple(broken if t.id == template.id else t for t in comp.templates)
    with pytest.raises(compose.CompositionError, match=message):
        compose.verify_template_rhymes(dataclasses.replace(comp, templates=other), _rhyme_index())


def test_only_prose_tellers_still_get_the_substitute_form(inputs):
    _, _, comp, _, _, _ = inputs
    assert {f.recorded: f.composed for f in comp.forms.values() if f.composed != f.recorded} == {
        "prose": "heroic_couplet"
    }
    assert comp.forms["monk_stanza"].composed == "monk_stanza"
    prose = _tale(inputs, "parson.homeward-1")["tale_plan"]
    assert prose["verse_form"] == "heroic_couplet"
    assert prose["model_verse_form"] == "prose"
    tail = _tale(inputs, "chaucer-pilgrim.homeward-1")["tale_plan"]
    assert tail["verse_form"] == "tail_rhyme"
    assert tail["model_verse_form"] == "tail_rhyme"
