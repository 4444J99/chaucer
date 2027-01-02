"""Pronunciation: every cited rule, line assembly, conflicts, coverage, committed files and CLI."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from chaucer import pronunciation as pron
from chaucer import reader
from chaucer.cli import main
from chaucer.corpus import parse_corpus, parse_prose
from chaucer.middle_english.lexicon import LexEntry

ROOT = Path(__file__).parent.parent
OUT = ROOT / "corpus" / "ipa"

# rule id -> (word, grapheme, IPA piece the rule writes for it)
GRAPHEME_RULES = {
    "kn": ("knyght", "kn", "kn"),
    "gn": ("gnawe", "gn", "gn"),
    "wr": ("wrothe", "wr", "wr"),
    "gh_palatal": ("knyght", "gh", "ç"),
    "gh_velar": ("droghte", "gh", "x"),
    "ng": ("thing", "ng", "ŋg"),
    "wh": ("whan", "wh", "hw"),
    "ch": ("chirche", "ch", "tʃ"),
    "sh": ("shal", "sh", "ʃ"),
    "th_voiced": ("bathed", "th", "ð"),
    "th_voiceless": ("with", "th", "θ"),
    "s_voiced": ("rose", "s", "z"),
    "s_voiceless": ("his", "s", "s"),
    "c_soft": ("perced", "c", "s"),
    "c_hard": ("caunterbury", "c", "k"),
    "g_soft": ("corages", "g", "dʒ"),
    "g_hard": ("gras", "g", "g"),
    "geminate": ("sonne", "n", "n"),
    "r": ("rote", "r", "r"),
    "h": ("hath", "h", "h"),
    "h_silent": ("honour", "h", "h"),  # the transcriber's [h]; the line drops it
    "other_digraph": ("queene", "qu", "kw"),
    "x": ("six", "x", "ks"),
    "j": ("jolif", "j", "dʒ"),
    "y_glide": ("yet", "y", "j"),
    "plain_consonant": ("bed", "b", "b"),
    "short_vowel": ("bed", "e", "ɛ"),
    "minim_o": ("love", "o", "ʊ"),
    "open_syllable_lengthening": ("name", "a", "aː"),
    "french_u": ("nature", "u", "yː"),
    "open_monosyllable": ("fro", "o", "oː"),
    "ee": ("sweete", "ee", "eː"),
    "oo": ("soote", "oo", "oː"),
    "ea": ("ease", "ea", "ɛː"),
    "ou": ("hous", "ou", "uː"),
    "diphthong": ("wey", "ey", "ɛi"),
    "unstressed_inflection": ("shoures", "e", "ə"),
}
STRESS_RULES = {
    "stress_initial": ("sweete", "ˈsweː.tə"),
    "stress_prefix": ("inspired", "ɪn.ˈspiː.rəd"),
    "stress_romance": ("nature", "na.ˈtyː.rə"),
    "monosyllable": ("hath", "haθ"),
}
# rule id -> (line, word, the word as spoken in the line); verse unless the form says prose
LINE_RULES = {
    "e_sounded": ("And smale fowles maken melodye,", "smale", "ˈsmaː.lə", "heroic_couplet"),
    "e_elided_vowel": ("The droghte of Marche hath perced to the rote,", "droghte", "ˈdrɔxt", None),
    "e_elided_h": ("The droghte of Marche hath perced to the rote,", "marche", "ˈmartʃ", None),
    "e_line_end": ("The droghte of Marche hath perced to the rote,", "rote", "ˈrɔː.tə", None),
    "e_prose": ("This is the tale of a wyse womman and hir sone", "wyse", "ˈwiː.zə", "prose"),
    "lexicon": ("And bathed every veyne in swich licour,", "every", "ˈɛv.rɪ", None),
    "lexicon_spelling_variant": ("Iohn and John", "iohn", "dʒɔːn", "prose"),
    "syncope": ("He buried him", "buried", "ˈbyː.rɪd", None),
    "line_reading": (
        "To Caunterbury with ful devout corage,",
        "caunterbury",
        "ˈkaun.tɛr.brɪ",
        None,
    ),
}


def _word(line: pron.LineIPA, word: str) -> pron.WordLine:
    return next(w for w in line.words if w.word == word)


def test_every_rule_is_tested_here():
    # rhyme_stress depends on the rhyme partner: it has its own tests below
    tested = set(GRAPHEME_RULES) | set(STRESS_RULES) | set(LINE_RULES) | {"rhyme_stress"}
    assert tested == set(pron.RULE_BY_ID)


def test_every_rule_cites_known_sources():
    keys = {s.key for s in pron.SOURCES}
    assert len(pron.RULE_BY_ID) == len(pron.RULES)
    for rule in pron.RULES:
        assert rule.cites, rule.id
        for key, locator in rule.cites:
            assert key in keys and locator.strip(), (rule.id, key)
    # every source is used by at least one rule
    assert keys == {k for r in pron.RULES for k, _ in r.cites}


@pytest.mark.parametrize("rid", sorted(GRAPHEME_RULES))
def test_grapheme_rule(rid):
    word, graph, ipa = GRAPHEME_RULES[rid]
    trace = pron.trace_word(word)
    assert any(s.rule == rid and s.graph == graph and s.ipa == ipa for s in trace.steps), (
        trace.steps
    )
    outputs = pron.RULE_BY_ID[rid].outputs
    assert outputs is None or ipa in outputs


@pytest.mark.parametrize("rid", sorted(STRESS_RULES))
def test_stress_rule(rid):
    word, ipa = STRESS_RULES[rid]
    trace = pron.trace_word(word)
    assert trace.stress == rid
    assert trace.ipa == ipa


@pytest.mark.parametrize("rid", sorted(LINE_RULES))
def test_line_rule(rid):
    text, word, spoken, form = LINE_RULES[rid]
    line = pron.transcribe_line(text, form=form or "heroic_couplet")
    w = _word(line, word)
    assert rid in w.rules
    assert w.ipa == spoken


def test_pre_shift_long_vowels():
    # before the Great Vowel Shift: hous [uː] not [au], ryde [iː] not [ai], sweete [eː] not [iː]
    assert pron.trace_word("hous").ipa == "huːs"
    assert pron.trace_word("ryde").ipa == "ˈriː.də"
    assert pron.trace_word("sweete").ipa == "ˈsweː.tə"
    assert pron.trace_word("name").ipa == "ˈnaː.mə"


def test_initial_clusters_keep_every_consonant():
    line = pron.transcribe_line("The knyght, the wrecche and the gnat", feet=4)
    assert _word(line, "knyght").ipa.startswith("kn")
    assert _word(line, "wrecche").ipa.startswith("ˈwr")
    assert _word(line, "gnat").ipa.startswith("gn")


def test_elision_joins_words_and_line_end_keeps_the_e():
    line = pron.transcribe_line("The droghte of Marche hath perced to the rote,")
    assert line.ipa == "ðə ˈdrɔxt‿ɔv ˈmartʃ‿haθ ˈpɛr.səd toː ðə ˈrɔː.tə"
    assert (line.metre, line.status) == (pron.PASS, pron.OK)


def test_silent_h_is_dropped_in_the_line():
    line = pron.transcribe_line("With his honour and his knyght so wrothe")
    w = _word(line, "honour")
    assert w.ipa == "ɔ.ˈnuːr"
    assert w.rules[0] == "h_silent"
    # a weak h keeps its [h]: it only lets a final -e elide
    assert _word(line, "his").ipa == "hɪs"


def test_final_e_against_metre_is_listed_and_left_open():
    line = pron.transcribe_line("He never yet no vileinye ne sayde")
    assert line.metre == pron.FAIL
    assert [k for k, _ in line.conflicts] == [pron.FINAL_E_VS_METRE]
    assert "vileinye" in line.conflicts[0][1]
    w = _word(line, "vileinye")
    assert w.open_e and w.ipa == "vɪ.lɛi.ˈniː.(ə)"
    # the open -e is not joined as if elided
    assert "vɪ.lɛi.ˈniː.(ə) " in line.ipa


def test_short_line_opens_its_elided_e():
    line = pron.transcribe_line("The droghte of Marche hath")
    assert line.metre == pron.FAIL
    assert line.conflicts and line.conflicts[0][0] == pron.FINAL_E_VS_METRE
    assert _word(line, "droghte").ipa == "ˈdrɔx.t(ə)"
    assert "‿" not in line.ipa


def test_metre_failure_without_final_e_is_not_a_conflict():
    line = pron.transcribe_line("Whan that we come agayn fro Caunterbury")
    assert line.metre == pron.FAIL
    assert line.conflicts == [] and line.status == pron.OK


def test_prose_has_no_metre_conflict():
    line = pron.transcribe_line("He never yet no vileinye ne sayde", form="prose")
    assert line.metre == "prose" and line.status == pron.OK
    assert "e_prose" in _word(line, "vileinye").rules


def test_token_with_no_vowel_is_listed():
    line = pron.transcribe_line("And xx bokes", form="prose")
    assert line.conflicts == [(pron.NO_RULE, "xx: no vowel letter, no rule reads it")]
    assert _word(line, "xx").ipa == "⟨xx⟩"


def test_rhyme_conflict_lists_both_lines():
    data = (ROOT / "corpus" / "chaucer_gp_skeat.txt").read_bytes()
    lines = [ln for ln in parse_corpus(data, "chaucer_gp_skeat") if ln.ref in ("GP.9", "GP.10")]
    found = pron.rhyme_conflicts(lines)
    assert set(found) == {"GP.9", "GP.10"}
    kind, detail = found["GP.9"][0]
    assert kind == pron.RHYME_VS_VOWEL_RULES and "melodye" in detail and "ye" in detail


def test_iohn_variant_is_global_and_removes_the_rhyme_conflict():
    assert pron.trace_word("Iohn").ipa == pron.trace_word("John").ipa == "dʒɔːn"
    assert "lexicon_spelling_variant" in pron.trace_word("Iohn").rules
    verse = [
        ln
        for ln in parse_corpus(
            (ROOT / "corpus" / "chaucer_rv_skeat.txt").read_bytes(), "chaucer_rv_skeat"
        )
        if ln.ref in ("RvT.4017", "RvT.4018")
    ]
    assert pron.rhyme_conflicts(verse) == {}


def test_spelling_variant_uncovers_no_line(monkeypatch):
    texts = _texts(list(reader.STEMS))
    with_variant = pron.build(texts)["lines"]
    monkeypatch.setattr(pron, "SPELLING_VARIANTS", {})
    baseline = pron.build(texts)["lines"]

    def covered(lines):
        return {li.ref for tid in lines for li in lines[tid] if li.status == pron.OK}

    before, after = covered(baseline), covered(with_variant)
    assert before <= after
    assert len(before) == 16096 and len(after) == 16141


def test_caller_entry_overrides_the_spelling_variant():
    own = {"john": LexEntry(ipa="dʒɔn", core=1, final_e=False)}
    trace = pron.trace_word("John", own)
    assert trace.ipa == "dʒɔn" and "lexicon_spelling_variant" not in trace.rules
    assert pron.trace_word("John").ipa == "dʒɔːn"
    assert pron.transcribe_line("John John", own, form="prose").ipa == "dʒɔn dʒɔn"


def test_spelling_variant_is_used_by_the_scansion():
    # Iohn is one syllable in the metre verdict as well as in the IPA
    assert pron.transcribe_line("Iohn Iohn", feet=1).metre == pron.PASS
    assert pron.transcribe_line("John John", feet=1).metre == pron.PASS
    line = pron.transcribe_line("He seyde, 'Iohn, myn hoste lief and dere,", ref="MilT.3501")
    assert "‿dʒ" not in line.ipa  # seyde does not elide before a consonant


def test_conflict_classes_use_minimal_sound_pairs_and_references_only():
    data = (ROOT / "corpus" / "chaucer_gp_skeat.txt").read_bytes()
    verse = parse_corpus(data, "chaucer_gp_skeat")
    built = pron.build([("gp", "General Prologue", verse, [], data)])
    classes = built["report"]["conflict_classes"]
    assert classes == pron.conflict_classes(built["lines"]["gp"])
    assert any(
        item["sound_a"] == "o"
        and item["sound_b"] == "ɔ"
        and item["example"] == "GP.63"
        and item["causes"] == ["open_close"]
        for item in classes
    )
    assert all(" " not in item["example"] and item["causes"] for item in classes)


def test_trace_refuses_a_rule_that_does_not_match_the_engine(monkeypatch):
    bad = replace(pron.RULE_BY_ID["kn"], outputs=frozenset({"n"}))
    monkeypatch.setitem(pron.RULE_BY_ID, "kn", bad)
    with pytest.raises(pron.PronunciationError, match="cannot write"):
        pron.trace_word("knyght")


def _texts(stems):
    out = []
    for stem in stems:
        path = ROOT / "corpus" / f"{stem}.txt"
        data = path.read_bytes()
        out.append(
            (
                reader.STEMS[stem],
                reader.TITLES[stem],
                parse_corpus(data, stem),
                parse_prose(data, stem),
                data,
            )
        )
    return out


def test_build_is_deterministic_and_counts_add_up():
    texts = _texts(["chaucer_ck_skeat", "chaucer_mel_skeat"])
    a, b = pron.build(texts), pron.build(texts)
    assert pron.dumps(a["report"]) == pron.dumps(b["report"])
    for tid in a["lines"]:
        assert pron.text_tsv(tid, a["lines"][tid]) == pron.text_tsv(tid, b["lines"][tid])
    assert pron.conflicts_tsv(a["lines"]) == pron.conflicts_tsv(b["lines"])
    rep = a["report"]
    for tid, t in rep["by_text"].items():
        lines = a["lines"][tid]
        assert t["lines"] == len(lines) == t["verse_lines"] + t["prose_lines"]
        assert t["covered"] + t["conflict_lines"] == t["lines"]
        assert t["covered"] == sum(1 for li in lines if li.status == pron.OK)
    mel = rep["by_text"]["mel"]
    assert mel["prose_lines"] > 0 and mel["verse_lines"] == 48
    assert rep["corpus"]["lines"] == sum(t["lines"] for t in rep["by_text"].values())


def test_build_rejects_bad_input():
    with pytest.raises(pron.PronunciationError):
        pron.build([])
    texts = _texts(["chaucer_ck_skeat"])
    with pytest.raises(pron.PronunciationError, match="same text id"):
        pron.build(texts + texts)


def test_committed_files_match_a_fresh_build():
    texts = _texts(list(reader.STEMS))
    built = pron.build(texts)
    report = built["report"]
    assert (OUT / "pronunciation_report.json").read_text("utf-8") == pron.dumps(report)
    assert (OUT / "report.md").read_text("utf-8") == pron.render_markdown(report)
    assert (OUT / "conflicts.tsv").read_text("utf-8") == pron.conflicts_tsv(built["lines"])
    for tid, lines in built["lines"].items():
        assert (OUT / f"{tid}.tsv").read_text("utf-8") == pron.text_tsv(tid, lines)
    # every line of every committed text has a transcription
    total = sum(
        len(parse_corpus(d, s)) + len(parse_prose(d, s))
        for s, d in ((s, (ROOT / "corpus" / f"{s}.txt").read_bytes()) for s in reader.STEMS)
    )
    assert report["corpus"]["lines"] == total
    assert all(li.ipa for lines in built["lines"].values() for li in lines)
    # the spelling-variant and rhyme_stress rules raise coverage and lower the rhyme conflicts
    # (1,425 rhyme lines and 15,407 covered before rhyme_stress)
    assert report["corpus"]["covered"] == 16141
    assert report["corpus"]["conflicts"][pron.RHYME_VS_VOWEL_RULES] == 708
    # each text's checksum is its committed file's
    assert set(report["by_text"]) == set(reader.STEMS.values())


def test_cli_line_and_files(tmp_path, capsys):
    assert main(["pronounce", "--line", "Whan that Aprille with his shoures sote"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("hwan ðat a.ˈprɪl.lə wɪθ hɪs ˈʃuː.rəs ˈsɔː.tə  [pass, ok]")
    assert "shoures\tˈʃuː.rəs\tsh, ou, r, unstressed_inflection" in out
    path = str(ROOT / "corpus" / "chaucer_ck_skeat.txt")
    assert main(["pronounce", path, "-o", str(tmp_path)]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "ck.tsv",
        "conflicts.tsv",
        "pronunciation_report.json",
        "report.md",
    ]
    report = json.loads((tmp_path / "pronunciation_report.json").read_text("utf-8"))
    assert report["schema"] == pron.SCHEMA and report["texts"] == ["ck"]
    assert main(["pronounce", path, "--format", "json"]) == 0
    assert json.loads(capsys.readouterr().out)["texts"] == ["ck"]
    assert main(["pronounce", str(tmp_path / "missing.txt")]) == 2


# --------------------------------------------------------------------------- rhyme_stress


def _pair(stem: str, *refs: str) -> list:
    data = (ROOT / "corpus" / f"{stem}.txt").read_bytes()
    return [ln for ln in parse_corpus(data, stem) if ln.ref in refs]


def test_rhyme_stress_readings():
    # stress moved to the last full syllable, whose open vowel is then long
    assert pron.rhyme_stress_readings("trewely") == ("trɛu.ɛ.ˈliː",)
    assert pron.rhyme_stress_readings("Arcite") == ("ar.ˈsiː.tə",)
    assert pron.rhyme_stress_readings("fortune") == ("fɔr.ˈtyː.nə",)
    # a Romance -ent / -ment read with a full, stressed e
    assert pron.rhyme_stress_readings("assent") == ("as.ˈsɛnt",)
    assert "kɔ.man.dɛ.ˈmɛnt" in pron.rhyme_stress_readings("comandement")
    # never an inflexion (-en, -ed, -eth, -es), never a monosyllable or a lexicon word
    assert pron.rhyme_stress_readings("espyen") == ("ɛ.ˈspiː.ən",)
    assert pron.rhyme_stress_readings("I") == ()
    assert pron.rhyme_stress_readings("ever") == ()
    assert pron.rhyme_stress_readings("Iugement") == ()


def test_rhyme_stress_settles_a_pair_only_with_the_partner():
    conflicts, moved = pron.rhyme_analysis(_pair("chaucer_knt_skeat", "KnT.1267", "KnT.1268"))
    assert conflicts == {} and moved == {"KnT.1267": "trɛu.ɛ.ˈliː"}
    # assent moves to meet lexicon-stressed Iugement; assent / parlement moves both -ent/-ment sides
    conflicts, moved = pron.rhyme_analysis(_pair("chaucer_gp_skeat", "GP.777", "GP.778"))
    assert conflicts == {} and set(moved) == {"GP.777"}
    conflicts, moved = pron.rhyme_analysis(_pair("chaucer_knt_skeat", "KnT.2969", "KnT.2970"))
    assert conflicts == {} and set(moved) == {"KnT.2969", "KnT.2970"}  # assent / parlement
    conflicts, moved = pron.rhyme_analysis(_pair("chaucer_gp_skeat", "GP.627", "GP.628"))
    assert conflicts == {} and moved == {"GP.628": "a.ˈfɛrd"}  # berd / aferd
    # two native -el words are not made to rhyme by giving both schwas full value
    conflicts, moved = pron.rhyme_analysis(_pair("chaucer_knt_skeat", "KnT.2505", "KnT.2506"))
    assert set(conflicts) == {"KnT.2505", "KnT.2506"} and moved == {}
    # a pair that rhymes as transcribed is left alone
    conflicts, moved = pron.rhyme_analysis(_pair("chaucer_gp_skeat", "GP.1", "GP.2"))
    assert conflicts == {} and moved == {}


def test_rhyme_stress_gives_each_stanza_line_one_reading():
    # MLT.968 royally / MLT.970 pitously / MLT.971 why: both -ly words move, so all three rhyme
    stanza = _pair("chaucer_ml_skeat", *(f"MLT.{n}" for n in range(967, 974)))
    conflicts, moved = pron.rhyme_analysis(stanza)
    assert set(moved) == {"MLT.968", "MLT.970"}
    assert not ({"MLT.968", "MLT.970", "MLT.971"} & set(conflicts))


def test_rhyme_stress_in_the_line():
    text = "But we goon wrong ful often, trewely."
    plain = pron.transcribe_line(text)
    assert "rhyme_stress" not in _word(plain, "trewely").rules
    line = pron.transcribe_line(text, rhyme_stress="trɛu.ɛ.ˈliː")
    word = _word(line, "trewely")
    assert word.ipa == "trɛu.ɛ.ˈliː" and word.rules[-1] == "rhyme_stress"
    assert line.ipa.endswith("trɛu.ɛ.ˈliː")
    with pytest.raises(pron.PronunciationError, match="rhyme_stress"):
        pron.transcribe_line(text, rhyme_stress="ˈtrɛu.ɛ.lɪ")


def test_rhyme_stress_in_the_committed_transcription():
    rows = {
        r.split("\t")[0]: r.split("\t")
        for r in (OUT / "knt.tsv").read_text("utf-8").splitlines()[2:]
    }
    assert rows["KnT.1267"][1] == pron.OK and rows["KnT.1267"][3].endswith("trɛu.ɛ.ˈliː")
    report = json.loads((OUT / "pronunciation_report.json").read_text("utf-8"))
    assert report["corpus"]["rule_uses"]["rhyme_stress"] > 0


# --------------------------------------------------------------------------- the audit


def test_every_committed_conflict_class_is_audited():
    report = json.loads((OUT / "pronunciation_report.json").read_text("utf-8"))
    assert report["causes"] == pron.CAUSES
    for item in report["conflict_classes"]:
        assert item["causes"], item  # no class is left unaudited
        assert set(item["causes"]) <= set(pron.CAUSES)
    # every cause is used by the audit, and every audit entry names known causes
    used = {c for causes in pron.CLASS_AUDIT.values() for c in causes}
    assert used == set(pron.CAUSES)
    report_md = (OUT / "report.md").read_text("utf-8")
    assert "| *not audited* |" not in report_md and "Heuristic label" not in report_md


def test_every_no_rule_token_is_explained():
    report = json.loads((OUT / "pronunciation_report.json").read_text("utf-8"))
    rows = report["no_rule"]
    assert len(rows) == report["corpus"]["conflicts"][pron.NO_RULE] == 6
    assert all(r["reason"] for r in rows)
    assert {r["token"] for r in rows} == {"c", "xx", "vs"}


def test_an_unaudited_class_is_marked_not_audited(monkeypatch):
    monkeypatch.setattr(pron, "CLASS_AUDIT", {})
    data = (ROOT / "corpus" / "chaucer_gp_skeat.txt").read_bytes()
    built = pron.build([("gp", "GP", parse_corpus(data, "chaucer_gp_skeat"), [], data)])
    assert all(item["causes"] == [] for item in built["report"]["conflict_classes"])
    assert "| *not audited* |" in pron.render_markdown(built["report"])


def test_rhyme_stress_leaves_a_lexicon_syllable_count_alone():
    # a count-only entry may cut a schwa from the spoken word, so the rule offers no reading
    # whose ending the line could not show
    own = {"espyen": LexEntry(ipa=None, core=2, final_e=False)}
    assert pron.rhyme_stress_readings("espyen") == ("ɛ.ˈspiː.ən",)
    assert pron.rhyme_stress_readings("espyen", own) == ()


def test_rhyme_stress_citations_carry_their_caveat():
    rule = pron.RULE_BY_ID["rhyme_stress"]
    assert all("not checked against the printed volume" in loc for _, loc in rule.cites)
    assert "schwa" in rule.reads and "-ent / -ment" in rule.writes


def test_uncovered_causes_account_for_every_uncovered_line():
    report = json.loads((OUT / "pronunciation_report.json").read_text("utf-8"))
    corpus = report["corpus"]
    u = report["uncovered"]
    assert u["causes"] == {
        "missing_rule": corpus["conflicts"]["rhyme_vs_vowel_rules"],
        "no_rule": corpus["conflicts"]["no_rule"],
        "prose": 5,
        "unglossed_forms": corpus["conflicts"]["final_e_vs_metre"],
    }
    assert sum(u["lines"].values()) == corpus["conflict_lines"]
    assert sum(u["final_e_direction"].values()) == corpus["conflicts"]["final_e_vs_metre"]
    assert sum(u["final_e_miss"].values()) == corpus["conflicts"]["final_e_vs_metre"]
    assert all(" 0" not in k for k in u["final_e_miss"])
    assert set(u["lines"]) <= {
        "final_e_vs_metre",
        "final_e_vs_metre + rhyme_vs_vowel_rules",
        "no_rule",
        "no_rule + rhyme_vs_vowel_rules",
        "rhyme_vs_vowel_rules",
    }
    assert u["lines"]["final_e_vs_metre"] > 0 and u["lines"]["rhyme_vs_vowel_rules"] > 0
    assert set(u["final_e_direction"]) == {"elided", "sounded"}
    assert u["final_e_direction"]["sounded"] == sum(
        n for k, n in u["final_e_miss"].items() if k.startswith("sounded")
    )
    assert len(u["final_e_words"]) == pron.TOP_WORDS
    md = (OUT / "report.md").read_text("utf-8")
    assert "## Why lines are not covered" in md


def test_uncovered_causes_on_small_input():
    short = pron.transcribe_line("He never yet no vileinye ne sayde", ref="X.1")
    prose = pron.transcribe_line("Hello xx world", ref="X.2", form="prose")
    out = pron.uncovered_causes([short, prose])
    assert out["causes"] == {
        "prose": 1,
        "unglossed_forms": 1,
        "missing_rule": 0,
        "no_rule": 1,
    }
    assert sum(out["lines"].values()) == sum(1 for li in (short, prose) if li.conflicts)
    # a hand-built line pins the labels: one sounded -e, two syllables over, one rhyme conflict
    line = pron.LineIPA(
        "X.3",
        "t",
        "heroic_couplet",
        "",
        [],
        "fail",
        [
            (pron.FINAL_E_VS_METRE, "12 syllables, 10 needed: sounded -e in have, alle"),
            (pron.RHYME_VS_VOWEL_RULES, "X.3 a /o/ against X.4 b /ɔ/"),
        ],
    )
    built = pron.uncovered_causes([line])
    assert built["lines"] == {"final_e_vs_metre + rhyme_vs_vowel_rules": 1}
    assert built["final_e_direction"] == {"sounded": 1}
    assert built["final_e_miss"] == {"sounded 2": 1}
    assert built["final_e_words"] == [{"word": "alle", "lines": 1}, {"word": "have", "lines": 1}]
