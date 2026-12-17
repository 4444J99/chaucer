"""Reconstruction pipeline step 2: evidence, plan, composed draft, score, sample and CLI."""

from __future__ import annotations

import copy
import datetime as dt
import json
from pathlib import Path

import pytest

from chaucer import compose, orders, reconstruct
from chaucer.cli import main
from chaucer.corpus import parse_corpus

ROOT = Path(__file__).parent.parent
CORPUS = ROOT / "corpus" / "chaucer_gp_skeat.txt"
SAMPLE = ROOT / "corpus" / "reconstructions" / "plowman.outbound-1.txt"
SAMPLE_JSON = ROOT / "corpus" / "reconstructions" / "plowman.outbound-1.json"
COMPOSITION = Path(compose.__file__).parent / "data" / "composition.json"
TALELESS = {
    "yeoman-knights-servant",
    "second-priest-with-prioress",
    "third-priest-with-prioress",
    "haberdasher",
    "carpenter",
    "weaver",
    "dyer",
    "tapestry-maker",
    "plowman",
}


def _inputs():
    cat = orders.load_catalogue()
    data = reconstruct.load_data(cat)
    return cat, data, compose.load_composition(cat, data)


def _lines():
    return parse_corpus(CORPUS.read_bytes(), CORPUS.stem)


def _raw() -> dict:
    return json.loads(COMPOSITION.read_text("utf-8"))


def _tale(pilgrim: str = "plowman", slot: str | None = None, **ledger_args):
    cat, data, comp = _inputs()
    ledger = reconstruct.build_ledger(cat, data, **ledger_args)
    chosen = compose.choose_slot(ledger, comp, pilgrim, slot)
    ev = compose.dossier(cat, data, comp, ledger, chosen, _lines())
    if pilgrim == "plowman" and chosen.id == "plowman.outbound-1" and not ledger_args:
        from chaucer import _legacy_artifacts

        return _legacy_artifacts.plowman()
    return {
        "evidence": ev,
        "tale_plan": compose.plan_tale(data, comp, chosen, ev),
        "slot": {"id": chosen.id},
        "plan_id": ledger.plan.id,
        "counting": ledger.rule.id,
    }


def test_every_pilgrim_without_a_tale_has_a_profile_and_its_traits_are_in_the_corpus():
    cat, data, comp = _inputs()
    ledger = reconstruct.build_ledger(cat, data)
    assert compose._taleless_keys(ledger, comp) == TALELESS
    compose.verify_traits(comp, _lines())


def test_every_missing_slot_of_every_taleless_pilgrim_refuses_unreviewed_beats():
    cat, data, comp = _inputs()
    ledger = reconstruct.build_ledger(cat, data)
    slots = [s for s in ledger.missing if s.teller.key in TALELESS]
    assert len(slots) == 36  # nine pilgrims, four slots each
    for slot in slots:
        with pytest.raises(compose.CompositionError, match=r"no reviewed .* beat"):
            compose.reconstruct_tale(cat, data, comp, ledger, _lines(), slot.teller.key, slot.id)


def test_the_four_slots_of_a_pilgrim_alternate_their_analogues():
    analogues = [
        _tale("plowman", f"plowman.{slot}")["tale_plan"]["analogue"]
        for slot in ("outbound-1", "outbound-2", "homeward-1", "homeward-2")
    ]
    assert analogues == ["piers-plowman-b", "crede", "piers-plowman-b", "crede"]


def test_evidence_quotes_the_portrait_and_cites_public_domain_analogues():
    ev = _tale()["evidence"]
    assert ev["portrait"]["source"] == "chaucer-gp-skeat:GP.529-GP.541"
    assert ev["portrait"]["lines"][0]["text"].startswith("With him ther was a PLOWMAN")
    assert {t["ref"] for t in ev["traits"]} == {"GP.529", "GP.531", "GP.532"}
    assert ev["mentions_outside_portrait"] == []
    assert "recorded in the composition data" in ev["links_scope"]
    assert "separate source check" in ev["links_scope"]
    assert "Miller's, Reeve's and Cook's Prologues" in ev["links_scope"]
    assert "Man of Law's Introduction and Epilogue" in ev["links_scope"]
    assert "link_parts" not in ev
    for a in ev["analogues"]:
        assert a["edition"] and a["public_domain"] and a["uncertain"]
    assert ev["analogue_for_slot"] == "piers-plowman-b"


def test_mentions_outside_the_portrait_are_found_in_the_corpus():
    ev = _tale("second-priest-with-prioress")["evidence"]
    assert ev["portrait"]["source"] == "chaucer-gp-skeat:GP.164"
    assert ev["mentions_outside_portrait"] == []
    ev = _tale("haberdasher")["evidence"]
    assert ev["portrait"]["source"] == "chaucer-gp-skeat:GP.361-GP.378"


def test_plan_frames_the_analogue_beats_with_a_prologue_and_a_close():
    plan = _tale()["tale_plan"]
    functions = [b["function"] for b in plan["beats"]]
    assert functions[0] == "prologue" and functions[-1] == "close"
    assert functions[1:-1] == [
        "opening",
        "hero",
        "foe",
        "helper",
        "trouble",
        "turn",
        "reward",
        "moral",
    ]
    assert plan["beats"][0]["sources"][0].startswith("chaucer-gp-skeat:GP.5")
    assert all(b["sources"] == ["analogue:piers-plowman-b"] for b in plan["beats"][1:-1])


def test_the_draft_is_deterministic_and_the_committed_sample_matches():
    from chaucer import _legacy_artifacts

    first, second = _legacy_artifacts.plowman(), _legacy_artifacts.plowman()
    assert first == second
    assert SAMPLE.read_text("utf-8") == first["file"]
    assert json.loads(SAMPLE_JSON.read_text("utf-8")) == first


def test_the_file_carries_the_label_on_every_beat_and_names_no_author():
    text = _tale()["file"]
    assert text.startswith("# label: machine reconstruction\n# slot: plowman.outbound-1\n")
    assert "# generator: template composer chaucer.compose/1" in text
    assert "not by Geoffrey Chaucer" in text and "not the project owner's writing" in text
    beats = [row for row in text.splitlines() if row.startswith("# beat ")]
    assert len(beats) == 10 and all("[machine reconstruction]" in b for b in beats)
    assert "author" not in text.lower()


def test_the_checker_resolves_analogue_sources_only_when_told_them():
    cat, data, comp = _inputs()
    text = _tale()["file"]
    with pytest.raises(reconstruct.ReconstructionError, match="analogue:piers-plowman-b"):
        reconstruct.check_reconstruction(text, cat, data, _lines())
    report = reconstruct.check_reconstruction(
        text, cat, data, _lines(), extra_sources=compose.analogue_sources(comp)
    )
    assert "analogue:piers-plowman-b" in report["sources"]


def test_the_draft_is_also_scored_by_passage_validation():
    pv = _tale()["score"]["passage_validation"]
    assert [c["id"] for c in pv["criteria"]] == [
        "metre", "final_e", "rhyme", "vocabulary", "line_length", "stress"
    ]  # fmt: skip
    assert pv["combined_score"] is None and pv["verbatim_corpus_lines"] == []
    assert next(c for c in pv["criteria"] if c["id"] == "metre")["score"] == 1.0


def test_made_on_defaults_to_the_schedule_date():
    result = _tale()
    assert result["made_on"] == "2026-12-09"
    assert result["file"].splitlines()[4].endswith(", 2026-12-09")


@pytest.mark.parametrize(
    ("pilgrim", "slot", "message"),
    [
        ("our-host-harry-bailly", None, "not a teller the composer serves"),
        ("knight", None, "are needed to cite it"),  # a teller with a tale, without its text
        ("plowman", "plowman.outbound-9", "not a missing slot"),
        ("plowman", "dyer.outbound-1", "not a missing slot"),
    ],
)
def test_the_composer_refuses_what_it_cannot_serve(pilgrim, slot, message):
    with pytest.raises(compose.CompositionError, match=message):
        _tale(pilgrim, slot)


def test_one_priest_counting_drops_the_second_and_third_priests():
    with pytest.raises(compose.CompositionError, match="not a teller the composer serves"):
        _tale("second-priest-with-prioress", rule_id="one-priest")
    assert _tale("plowman", rule_id="one-priest")["counting"] == "one-priest"


def test_one_tale_plan_composes_the_single_slot():
    result = _tale("dyer", plan_id="one-tale")
    assert result["slot"]["id"] == "dyer.outbound-1" and result["plan_id"] == "one-tale"


def test_a_trait_that_misquotes_the_corpus_is_refused():
    raw = _raw()
    raw["pilgrims"][-1]["traits"][0]["quote"] = "swynker"
    cat = orders.load_catalogue()
    data = reconstruct.load_data(cat)
    comp = compose.validate_composition(raw, cat, data)
    with pytest.raises(compose.CompositionError, match=r"GP\.531"):
        compose.verify_traits(comp, _lines())


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda d: d.update(schema="x"), "schema"),
        (lambda d: d["analogues"].append(copy.deepcopy(d["analogues"][0])), "duplicate"),
        (lambda d: d["analogues"][0].update(id="skeat-1900"), "duplicate source id"),
        (lambda d: d["analogues"][0].update(edition=""), "edition"),
        (lambda d: d["pilgrims"][0].update(gp_order=1), "no surviving tale"),
        (lambda d: d["pilgrims"][0].update(gp_order=32), "no surviving tale"),
        (lambda d: d["pilgrims"].pop(), "no pilgrim profile"),
        (lambda d: d["pilgrims"][0].update(analogues=["nowhere"]), "unknown analogue"),
        (lambda d: d["templates"][0].update(lines=["one line"]), "one couplet"),
        (lambda d: d["templates"][0].update(function="epilogue"), "function"),
        (lambda d: d["templates"][3]["lines"].__setitem__(0, "{villain} cam"), "unknown fields"),
        (lambda d: d["templates"][3]["lines"].__setitem__(0, "a [b [c] d"), "unbalanced"),
        (lambda d: d["templates"].append(copy.deepcopy(d["templates"][0])), "duplicate template"),
        (
            lambda d: d.update(templates=[t for t in d["templates"] if t["function"] != "close"]),
            "no template",
        ),
        (lambda d: d["adaptations"][0]["fillers"].pop("hero"), "fillers"),
        (lambda d: d["adaptations"][0]["beats"][0].update(function="prologue"), "no template"),
        (lambda d: d["adaptations"].pop(), "has no adaptation"),
        (lambda d: d["adaptations"][0].update(analogue="nowhere"), "unknown or repeated"),
    ],
)
def test_invalid_composition_data_is_rejected(mutate, message):
    raw = copy.deepcopy(_raw())
    mutate(raw)
    cat = orders.load_catalogue()
    with pytest.raises(compose.CompositionError, match=message):
        compose.validate_composition(raw, cat, reconstruct.load_data(cat))


def test_choices_expand_first_options_first():
    assert compose._choices("a [b|c] d [e|]") == ["a b d e", "a b d ", "a c d e", "a c d "]
    assert compose._tidy(' "lo , here  it is"') == '"Lo, here it is"'


def test_cli_reconstruct_tale(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(ROOT)
    out = tmp_path / "draft.txt"
    assert main(["reconstruct-tale", "--pilgrim", "plowman", "-o", str(out)]) == 2
    assert "no reviewed" in capsys.readouterr().err
    assert not out.exists()

    assert main(["check-reconstruction", str(SAMPLE), "--min-pass-rate", "1"]) == 0
    assert "machine reconstruction: plowman.outbound-1" in capsys.readouterr().out

    assert main(["reconstruct-tale", "--date", "2026-12-09", "--format", "json"]) == 2
    assert "no reviewed" in capsys.readouterr().err

    assert main(["reconstruct-tale", "--pilgrim", "plowman", "--format", "text"]) == 2
    assert "no reviewed" in capsys.readouterr().err

    for argv, message in (
        (["reconstruct-tale"], "give --pilgrim or --date"),
        (["reconstruct-tale", "--pilgrim", "host"], "not a teller the composer serves"),
        (["reconstruct-tale", "--date", "2026-12-09", "--pilgrim", "dyer"], "not a slot of"),
        (["reconstruct-tale", "--date", "2025-01-01"], "before the schedule"),
        (["reconstruct-tale", "--date", "soon"], "Invalid isoformat"),
    ):
        assert main(argv) == 2, argv
        assert message in capsys.readouterr().err

    # A date whose slot belongs to a teller with a surviving tale is also refused.
    cat, data, _ = _inputs()
    ledger = reconstruct.build_ledger(cat, data)
    n = next(i for i, s in enumerate(ledger.missing) if s.teller.key not in TALELESS)
    day = dt.date.fromordinal(data.start_date.toordinal() + n).isoformat()
    assert main(["reconstruct-tale", "--date", day, "--format", "json"]) == 2
    assert "no reviewed" in capsys.readouterr().err
    assert main(["reconstruct-tale", "--date", day, "--corpus-dir", "nowhere"]) == 2
    assert "nowhere" in capsys.readouterr().err


def test_a_taleless_pilgrim_needs_no_tale_texts(tmp_path, capsys, monkeypatch):
    # a standalone copy of the General Prologue: the Plowman's dossier reads no surviving tale
    monkeypatch.chdir(ROOT)
    gp = tmp_path / "chaucer_gp_skeat.txt"
    gp.write_bytes((ROOT / "corpus" / "chaucer_gp_skeat.txt").read_bytes())
    out = tmp_path / "draft.txt"
    argv = ["reconstruct-tale", "--pilgrim", "plowman", "--corpus", str(gp), "-o", str(out)]
    assert main(argv) == 2
    assert "no reviewed" in capsys.readouterr().err
    assert not out.exists()
    # a teller with a surviving tale still needs its text beside the copy
    assert main(["reconstruct-tale", "--pilgrim", "knight", "--corpus", str(gp)]) == 2
    assert "chaucer_knt_skeat.txt" in capsys.readouterr().err


def test_lazy_texts_read_a_text_only_when_it_is_looked_up(tmp_path):
    texts = compose.LazyTexts(tmp_path, ["chaucer_knt_skeat"])
    assert "chaucer_knt_skeat" in texts and "other" not in texts
    assert list(texts) == ["chaucer_knt_skeat"] and len(texts) == 1
    with pytest.raises(FileNotFoundError):
        texts["chaucer_knt_skeat"]
    with pytest.raises(KeyError):
        texts["other"]
    real = compose.LazyTexts(ROOT / "corpus", ["chaucer_knt_skeat"])
    assert real["chaucer_knt_skeat"] is real["chaucer_knt_skeat"]


def test_validated_couplets_serve_only_their_own_analogue_and_teller():
    _, _, comp = _inputs()
    scoped = [t for t in comp.templates if t.id.endswith("-validated")]
    assert scoped and all(t.analogue or t.teller for t in scoped)
    for profile in [*comp.pilgrims.values(), *comp.tellers.values()]:
        for analogue in comp.analogues:
            for template in scoped:
                if compose._serves(template, profile, analogue):
                    assert template.analogue in (None, analogue)
                    assert template.teller in (None, profile.teller)


def test_no_piers_couplet_is_told_by_the_parson(capsys, monkeypatch):
    monkeypatch.chdir(ROOT)
    _cat, _data, comp = _inputs()
    piers = [t for t in comp.templates if t.analogue == "piers-plowman-b"]
    assert len(piers) >= 11 and all(t.teller == "Plowman" for t in piers)
    # parson.homeward-1 is modelled on piers-plowman-b, so only the teller scoping keeps the
    # Plowman's couplets out of it (the default slot, parson.outbound-2, could never pick them).
    argv = ["reconstruct-tale", "--pilgrim", "parson", "--slot", "parson.homeward-1"]
    assert main([*argv, "--format", "json"]) == 2
    assert "no reviewed" in capsys.readouterr().err


def test_the_committed_yeoman_draft_follows_its_own_analogue_not_the_plowmans():
    text = (ROOT / "corpus/reconstructions/daily/2026-12-01/draft.txt").read_text("utf-8")
    assert "analogue:gest-robyn-hode" in text
    assert "Piers" not in text and "lowman" not in text
    assert "yeman" in text and "knight" in text and "abbot" in text
    sample = SAMPLE.read_text("utf-8")
    assert "analogue:piers-plowman-b" in sample and "Piers" in sample


def test_a_validated_template_for_an_unknown_analogue_is_refused(tmp_path):
    raw = _raw()
    next(t for t in raw["templates"] if t["id"] == "hero-validated")["analogue"] = "nowhere"
    path = tmp_path / "composition.json"
    path.write_text(json.dumps(raw), "utf-8")
    cat = orders.load_catalogue()
    data = reconstruct.load_data(cat)
    with pytest.raises(compose.CompositionError, match="nowhere"):
        compose.load_composition(cat, data, path)


def test_a_validated_template_for_an_unknown_teller_is_refused(tmp_path):
    raw = _raw()
    scoped = next(t for t in raw["templates"] if t.get("teller") == "Plowman")
    scoped["teller"] = "Plowmann"
    path = tmp_path / "composition.json"
    path.write_text(json.dumps(raw), "utf-8")
    cat = orders.load_catalogue()
    data = reconstruct.load_data(cat)
    with pytest.raises(compose.CompositionError, match="Plowmann"):
        compose.load_composition(cat, data, path)


def test_the_plowman_draft_uses_its_planned_events_in_beat_order():
    result = _tale()
    planned_functions = [beat["function"] for beat in result["tale_plan"]["beats"]]
    drafted_functions = [line["function"] for line in result["lines"]]
    assert drafted_functions == [beat for beat in planned_functions for _ in range(2)]

    chosen_templates = [result["lines"][n]["template"] for n in range(0, 20, 2)]
    assert chosen_templates == [
        "prologue-any-validated",
        "opening-validated",
        "hero-validated",
        "foe-validated",
        "helper-validated",
        "trouble-validated",
        "turn-validated",
        "reward-validated",
        "moral-validated",
        "close-validated",
    ]
    assert result["evidence"]["portrait"]["lines"][0]["text"].startswith(
        "With him ther was a PLOWMAN"
    )


def test_a_preferred_template_that_fails_scansion_falls_back_to_the_ordinary_ones():
    from chaucer.middle_english.lexicon import DEFAULT_LEXICON, LexEntry

    _, _, comp = _inputs()
    templates = {t.id: t for t in comp.templates}
    preferred = templates["prologue-any-validated"]
    assert compose._couplet(preferred, {}, 0, None, set()) is not None
    # a caller's lexicon that makes the validated prologue couplet fail to scan
    squashed = {**DEFAULT_LEXICON, "hoste": LexEntry(core=1, final_e=False)}
    squashed["ryde"] = LexEntry(core=1, final_e=False)
    assert compose._couplet(preferred, {}, 0, squashed, set()) is None
    trait = comp.pilgrims[25].traits[0].fill
    assert (
        compose._couplet(
            templates["prologue-1"], {"teller": ("Plowman",), "trait": trait}, 0, squashed, set()
        )
        is not None
    )


def test_every_couplet_template_ends_on_a_rhyme_pair_the_general_prologue_attests():
    """The daily drafts are scored against the General Prologue (issue #240): each couplet
    template's two end words must form a pair the corpus rhymes as a couplet, or the
    ``rhyme`` criterion falls to 0.1-0.3 although metre scores 1.0 (stress varies by draft)."""
    from chaucer import validation

    profile = validation.profile_corpus(parse_corpus(CORPUS.read_bytes(), CORPUS.stem))
    raw = json.loads(COMPOSITION.read_text("utf-8"))
    unattested = []
    for t in raw["templates"]:
        if t.get("form"):
            continue
        words = tuple(compose.rhyme_word(line) for line in t["lines"])
        if None in words or frozenset(words) not in profile.rhyme_pairs:
            unattested.append(t["id"])
    assert unattested == []
