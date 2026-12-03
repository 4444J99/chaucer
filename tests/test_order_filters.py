"""Cited genre, verse-form, estate, link and completeness filters over the tale orders."""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import pytest

from chaucer import order_filters as of
from chaucer import orders
from chaucer.cli import main

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "corpus" / "tale_order_filters.html"
DATA = Path(of.__file__).parent / "data" / "tale_filters.json"

# One row per recorded link passage.  The final field is either the corpus ref
# that carries the cited line or the reason the passage is intentionally absent.
# Keeping this as an independent fixture makes a changed data ref fail with the
# two tales and the passage named in the assertion.
LINK_PASSAGES = (
    ("general-prologue", "knight", "GP.845", "GP.845", None),
    ("knight", "miller", "A 3109", "MilP.3109", None),
    ("miller", "reeve", "A 3855", "RvP.3855", None),
    ("reeve", "cook", "A 4325", "CkP.4325", None),
    ("man-of-law", "shipman", "B 1179", "MLE.1179", None),
    ("man-of-law", "squire", "B 1163", "MLE.1163", None),
    ("man-of-law", "summoner", "B 1163", "MLE.1163", None),
    (
        "pardoner",
        "shipman",
        "B 1163",
        None,
        "Skeat marks this spurious link, so corpus extraction deliberately drops it",
    ),
    ("shipman", "prioress", "B 1625", "PriW.1625", None),
    ("prioress", "sir-thopas", "B 1881", "ThP.1881", None),
    ("sir-thopas", "melibee", "B 2109", "MelP.2109", None),
    ("melibee", "monk", "B 3079", "MkP.3079", None),
    ("monk", "nuns-priest", "B 3957", "NPP.3957", None),
    ("physician", "pardoner", "C 287", "PardW.287", None),
    ("wife-of-bath", "friar", "D 1265", "FrP.1265", None),
    ("friar", "summoner", "D 1665", "SumP.1665", None),
    ("clerk", "merchant", "E 1213", "MerP.1213", None),
    ("merchant", "squire", "E 2419", "MerE.2419", None),
    ("merchant", "franklin", "E 2419", "MerE.2419", None),
    ("squire", "franklin", "F 673", "FranW.673", None),
    ("squire", "merchant", "F 673", "FranW.673", None),
    ("second-nun", "canons-yeoman", "G 554", "CYP.554", None),
    ("manciple", "parson", "I 1", "ParsP.1", None),
    ("parson", "retraction", "I 1081", "Ret.1081", None),
)


@pytest.fixture(scope="module")
def cat() -> orders.TaleOrderCatalogue:
    return orders.load_catalogue()


@pytest.fixture(scope="module")
def data(cat) -> of.FilterData:
    return of.load_filter_data(cat)


def _raw() -> dict:
    return json.loads(DATA.read_text("utf-8"))


def _corpus(name: str) -> dict[str, str]:
    rows = {}
    for row in (ROOT / "corpus" / name).read_text("utf-8").splitlines():
        if not row.startswith("#") and "\t" in row:
            ref, text = row.split("\t", 1)
            rows[ref] = text
    return rows


def _ids(view: of.FilteredOrder) -> list[str]:
    return list(view.sequence)


def _filter(cat, data, order_id, **kw) -> list[str]:
    return _ids(of.filter_order(cat, data, order_id, of.FilterSet.from_lists(**kw)))


# --- data -------------------------------------------------------------------


def test_every_catalogue_work_is_classified_with_cited_evidence(cat, data):
    assert set(data.works) == set(cat.works)
    for wid, classes in data.works.items():
        for dim in of.DIMENSIONS:
            for value in classes.values(dim):
                assert value in data.vocabularies[dim], (wid, dim, value)
        assignments = (*classes.genres, classes.verse_form, classes.estate, classes.completeness)
        for a in assignments:
            assert a.evidence, (wid, a.value)
            for ev in a.evidence:
                assert ev.source_id in data.sources
                assert ev.quote or ev.note
        assert classes.estate.detail


def test_vocabularies_cover_what_the_issue_names(data):
    for genre in ("romance", "fabliau", "saints-life", "sermon", "beast-fable"):
        assert genre in data.vocabularies["genre"]
    assert set(data.vocabularies["verse_form"]) == {
        "rhyming-couplets",
        "rhyme-royal",
        "prose",
        "tail-rhyme",
        "eight-line-stanza",
    }
    assert set(data.vocabularies["completeness"]) == {"finished", "unfinished", "interrupted"}
    assert {"nobility", "clergy", "commons"} <= set(data.vocabularies["estate"])


def test_unchecked_scholarly_sources_record_their_uncertainty(data):
    assert not data.sources["skeat-1900"].uncertain
    for sid in ("benson-1987", "cooper-1996", "mann-1973"):
        assert data.sources[sid].uncertain, sid
    assert data.text["upstream_sha256"] == (
        "2506000b31a78ae72dd9d1dd755fb3f305c42516b293960c222ad78509fc00db"
    )


def test_general_prologue_quotations_are_in_the_committed_corpus(data):
    gp = _corpus("chaucer_gp_skeat.txt")
    gp_quotes = [ev for _, ev in of.iter_quotations(data) if ev.ref.startswith("GP.")]
    assert len(gp_quotes) >= 20
    assert of.check_quotations(data, gp_corpus=gp) == []


def test_link_quotation_inside_the_committed_miller_corpus(data):
    mil = _corpus("chaucer_mil_skeat.txt")
    link = data.links[("knight", "miller")]
    assert link.evidence[0].ref == "A 3109"
    assert mil["MilP.3109"] == link.evidence[0].quote


def test_all_24_link_passage_refs_resolve_to_committed_corpus_lines(data):
    corpus_lines = {}
    for path in sorted((ROOT / "corpus").glob("chaucer_*_skeat.txt")):
        corpus_lines.update(_corpus(path.name))

    assert len(LINK_PASSAGES) == 24
    assert {(source, target) for source, target, *_ in LINK_PASSAGES} == set(data.links)
    for source, target, passage_ref, corpus_ref, absent_reason in LINK_PASSAGES:
        label = f"{source}->{target} ({passage_ref})"
        link = data.links[(source, target)]
        assert link.evidence[0].ref == passage_ref, label
        assert re.fullmatch(r"(?:GP\.\d+|[A-I] \d+)", passage_ref), label
        if corpus_ref is None:
            assert absent_reason, label
            assert link.status == "spurious", label
            continue
        assert absent_reason is None, label
        assert corpus_ref in corpus_lines, label
        assert of.squash(corpus_lines[corpus_ref]).startswith(of.squash(link.evidence[0].quote)), (
            label
        )


def _fake_skeat(groups: dict[str, str]) -> str:
    parts = ["CONTENTS\n  GROUP A.  THE PROLOGUE\n"]
    for g in "ABCDEFGHI":
        parts.append(f"GROUP {g}.\n\n{groups.get(g, '')}\n")
    parts.append("\nAPPENDIX TO GROUP A.\nWhan that the Knight had thus his tale y-told,\n")
    return "".join(parts)


def test_quotation_check_finds_and_misses(cat):
    data = of.validate_filter_data(_raw(), cat)
    franklin = next(
        ev for where, ev in of.iter_quotations(data) if where == "works.franklin.genre=breton-lay"
    )
    assert " / " in franklin.quote
    text = _fake_skeat(
        {
            "F": "  Thise olde gentil Britons in hir dayes\n"
            "  Of diverse aventures maden layes,          710\n",
        }
    )
    problems = of.check_quotations(data, text)
    assert not any("franklin.genre" in p for p in problems)
    # The Knight-Miller link quote sits only in the appendix, outside Group A: reported.
    assert any("links.knight->miller" in p and "Group A" in p for p in problems)
    # Italic underscores in Skeat are ignored when matching.
    assert (
        of.squash("'Wel seyd, by _corpus dominus_,'  quod") == "'Wel seyd, by corpus dominus,' quod"
    )


def test_skeat_groups_need_all_nine_headings():
    with pytest.raises(orders.OrderError, match="Group headings"):
        of.skeat_groups("GROUP A.\ntext\nGROUP C.\n")


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda d: d["works"].pop("cook"), "works not classified"),
        (lambda d: d["works"].__setitem__("gamelyn", {}), "not in the tale-order catalogue"),
        (lambda d: d.__setitem__("schema", "x"), "schema must be"),
        (
            lambda d: d["works"]["knight"]["genres"][0].__setitem__("value", "epic"),
            "must be one of",
        ),
        (
            lambda d: d["works"]["knight"]["genres"][0]["evidence"][0].__setitem__(
                "source_id", "nobody"
            ),
            "unknown source",
        ),
        (
            lambda d: d["works"]["cook"]["completeness"].__setitem__(
                "evidence", [{"source_id": "benson-1987", "note": "x"}]
            ),
            "needs a quotation",
        ),
        (
            lambda d: d["works"]["parson"]["verse_form"].__setitem__("value", "rhyme-royal"),
            "disagrees with the catalogue form",
        ),
        (lambda d: d["links"][0].__setitem__("to", "gamelyn"), "unknown work"),
        (
            lambda d: d["links"][4].__setitem__("absent_in", ["Seld"]),
            "both present and absent",
        ),
        (lambda d: d["links"][0].__setitem__("present_in", ["E"]), "only a variant link"),
        (lambda d: d["links"].append(copy.deepcopy(d["links"][0])), "duplicate link"),
        (lambda d: d["order_witnesses"].__setitem__("bradshaw-skeat", "X"), "not a manuscript"),
        (
            lambda d: d["works"]["knight"]["genres"][0]["evidence"][0].__setitem__("ref", "Z 9"),
            "neither a corpus ref nor a Skeat ref",
        ),
    ],
)
def test_invalid_filter_data_is_rejected(cat, mutate, message):
    raw = _raw()
    mutate(raw)
    with pytest.raises(orders.OrderError, match=message):
        of.validate_filter_data(raw, cat)


# --- filters ----------------------------------------------------------------


def test_genre_values_are_alternatives_and_dimensions_combine(cat, data):
    fabliaux = _filter(cat, data, "ellesmere", genre=["fabliau"])
    assert fabliaux == ["miller", "reeve", "cook", "friar", "summoner", "merchant", "shipman"]
    both = _filter(cat, data, "ellesmere", genre=["fabliau", "beast-fable"])
    assert both == [*fabliaux, "nuns-priest", "manciple"]
    clerical = _filter(cat, data, "ellesmere", genre=["fabliau"], estate=["clergy"])
    assert clerical == ["friar", "summoner"]
    assert _filter(cat, data, "ellesmere", genre=["saints-life"]) == ["second-nun"]
    assert _filter(cat, data, "ellesmere", genre=["sermon"]) == ["pardoner", "parson"]


def test_verse_form_estate_and_completeness(cat, data):
    assert _filter(cat, data, "ellesmere", verse_form=["rhyme-royal"]) == [
        "man-of-law",
        "clerk",
        "prioress",
        "second-nun",
    ]
    assert _filter(cat, data, "ellesmere", verse_form=["eight-line-stanza"]) == ["monk"]
    assert _filter(cat, data, "ellesmere", verse_form=["tail-rhyme"]) == ["sir-thopas"]
    assert _filter(cat, data, "ellesmere", verse_form=["prose"]) == [
        "melibee",
        "parson",
        "retraction",
    ]
    assert _filter(cat, data, "ellesmere", estate=["nobility"]) == ["knight", "squire"]
    assert _filter(cat, data, "ellesmere", completeness=["interrupted"]) == ["sir-thopas", "monk"]
    assert _filter(cat, data, "ellesmere", completeness=["unfinished"]) == ["cook", "squire"]
    # Hengwrt lacks the Canon's Yeoman and the Retraction, so it has fewer prose works.
    assert _filter(cat, data, "hengwrt", verse_form=["prose"]) == ["melibee", "parson"]


def test_link_state_depends_on_each_orders_neighbours(cat, data):
    assert _filter(cat, data, "ellesmere", link=["floating"]) == ["man-of-law"]
    assert _filter(cat, data, "hengwrt", link=["floating"]) == [
        "manciple",
        "man-of-law",
        "second-nun",
        "clerk",
        "parson",
    ]
    # The Parson's Prologue names the Manciple: joined only where the Manciple precedes.
    ell = {i.work.id: i for i in of.filter_order(cat, data, "ellesmere").works}
    assert ell["parson"].joined_before and ell["parson"].joined_after
    assert ell["general-prologue"].link_tags() == ("joined", "joined-after")
    # The spurious Pardoner-Shipman link does not join them.
    assert ell["shipman"].link_before.status == "spurious"
    assert ell["shipman"].link_tags() == ("joined", "joined-after")


def test_variant_links_resolve_by_the_manuscript_an_order_follows(cat, data):
    def item(order_id, wid):
        return next(i for i in of.annotate_order(cat, data, order_id) if i.work.id == wid)

    # Ellesmere heads the Merchant's end-link as the Squire's Prologue.
    sq = item("ellesmere", "squire")
    assert sq.link_before.status == "explicit" and sq.link_before.witness == "E"
    assert sq.link_state == "joined"
    # Bradshaw's editorial order follows no single manuscript: the link stays variant.
    assert item("bradshaw-skeat", "squire").link_state == "variant"
    # Hengwrt heads the Franklin's words as the Merchant's Prologue (Squire -> Merchant).
    hn = item("hengwrt", "merchant")
    assert hn.link_before.witness == "Hn" and hn.link_after.to_id == "franklin"
    # Hengwrt omits the Man of Law's end-link, so the following Squire is not joined by it.
    assert item("hengwrt", "man-of-law").link_after is None
    # Harley 7334 names the Summoner, but there the Wife of Bath follows: no link.
    assert item("harley-7334", "man-of-law").link_state == "floating"
    assert data.links[("man-of-law", "summoner")].present_in == ("Hl",)


def test_unknown_filter_values_are_rejected_with_the_allowed_list(cat, data):
    with pytest.raises(orders.OrderError, match=r"unknown genre 'epic'; expected one of \["):
        of.filter_order(cat, data, "ellesmere", of.FilterSet.from_lists(genre=["epic"]))
    with pytest.raises(orders.OrderError, match="unknown link 'loose'"):
        of.filter_order(cat, data, "ellesmere", of.FilterSet.from_lists(link=["loose"]))
    with pytest.raises(orders.OrderError, match="unknown order"):
        of.filter_order(cat, data, "nope")


def test_unfiltered_comparison_matches_the_whole_order_diff(cat, data):
    for first, second in (("ellesmere", "bradshaw-skeat"), ("ellesmere", "hengwrt")):
        fdiff = of.diff_filtered(cat, data, first, second)
        assert fdiff.diff == orders.diff_orders(cat, first, second)


def test_two_orders_compared_under_the_same_filter(cat, data):
    filters = of.FilterSet.from_lists(genre=["fabliau", "romance"])
    fdiff = of.diff_filtered(cat, data, "ellesmere", "hengwrt", filters)
    assert len(fdiff.first.works) == len(fdiff.second.works) == 12
    assert [b.work_ids for b in fdiff.diff.moved] == [("man-of-law",), ("squire",)]
    moved = fdiff.diff.moved[0]
    assert (moved.first_start, moved.second_start) == (5, 8)
    assert (moved.first_after, moved.second_after) == ("cook", "summoner")

    floating = of.diff_filtered(
        cat, data, "ellesmere", "hengwrt", of.FilterSet.from_lists(link=["floating"])
    )
    assert floating.diff.only_in_second == ("manciple", "second-nun", "clerk", "parson")
    states = {
        wid: (a, b)
        for wid, a, b in of.diff_filtered(cat, data, "ellesmere", "hengwrt").link_changes
    }
    assert states["parson"] == ("joined", "floating")
    assert "retraction" not in states  # absent from Hengwrt


def test_value_counts(cat, data):
    counts = of.value_counts(cat, data)
    assert counts["genre"]["fabliau"] == 7
    assert counts["completeness"] == {"finished": 22, "unfinished": 2, "interrupted": 2}
    assert counts["link"]["floating"] == 1
    assert sum(counts["verse_form"].values()) == len(cat.works)


# --- output -----------------------------------------------------------------


def test_json_is_deterministic_and_carries_evidence(cat, data):
    view = of.filter_order(
        cat, data, "ellesmere", of.FilterSet.from_lists(completeness=["interrupted"])
    )
    a = of.dumps(of.filtered_order_to_dict(data, view))
    assert a == of.dumps(of.filtered_order_to_dict(data, view))
    obj = json.loads(a)
    assert obj["schema"] == of.FILTERED_VIEW_SCHEMA
    assert [w["id"] for w in obj["works"]] == ["sir-thopas", "monk"]
    monk = obj["works"][1]
    assert monk["completeness"]["evidence"][0]["ref"] == "B 3957"
    assert monk["link_before"]["from"] == "melibee"
    assert {s["id"] for s in obj["sources"]} >= {"skeat-1900"}


def test_html_is_self_contained_and_committed_page_matches(cat, data):
    page = of.render_filters_html(cat, data)
    assert PAGE.read_text("utf-8") == page
    assert "<script" not in page
    assert not re.search(r"""(src|href)=["']?(https?:)?//""", page)
    assert page.count('<section class="col">') == len(cat.orders)
    assert "Ellesmere / Tyrwhitt / Riverside" in page
    assert "<q>Whan that the Knight had thus his tale y-told,</q>" in page
    filtered = of.render_filters_html(
        cat, data, ["ellesmere", "hengwrt"], of.FilterSet.from_lists(genre=["fabliau"])
    )
    assert "Filters: genre=fabliau." in filtered
    assert filtered.count('<section class="col">') == 2
    assert "Knight&#x27;s Tale" not in filtered


def test_cli_prints_a_filtered_order(capsys):
    assert main(["tale-order", "ellesmere", "--completeness", "interrupted"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("ellesmere: Ellesmere / Tyrwhitt / Riverside\n")
    assert "Filters: completeness=interrupted\n" in out
    assert "Matching works: 2 of 26\n" in out
    assert "     1. #18 sir-thopas  The Tale of Sir Thopas\n" in out
    assert "before (melibee): explicit link, B 3079: Whan ended was my tale of Melibee," in out
    assert "[skeat-1900]" in out


def test_cli_compares_two_orders_under_one_filter(capsys):
    assert (
        main(["tale-order", "ellesmere", "hengwrt", "--genre", "fabliau", "--genre", "romance"])
        == 0
    )
    out = capsys.readouterr().out
    assert out.startswith("ellesmere vs hengwrt\nFilters: genre=fabliau|romance\n")
    assert "Moved blocks (2, positions in the filtered sequences):" in out
    assert "  man-of-law (1 work)\n" in out

    assert main(["tale-order", "ellesmere", "ellesmere", "--estate", "nobility"]) == 0
    assert "Under these filters the two orders are identical." in capsys.readouterr().out

    assert (
        main(["tale-order", "ellesmere", "hengwrt", "--link", "floating", "--format", "json"]) == 0
    )
    obj = json.loads(capsys.readouterr().out)
    assert obj["schema"] == of.FILTERED_DIFF_SCHEMA
    assert obj["first_sequence"] == ["man-of-law"]


def test_cli_annotate_list_html_and_errors(tmp_path, capsys):
    assert main(["tale-order", "hengwrt", "--annotate"]) == 0
    out = capsys.readouterr().out
    assert "Filters: none\nMatching works: 24 of 24\n" in out
    assert "explicit link (in Hn), F 673" in out

    assert main(["tale-order", "--list-filters"]) == 0
    out = capsys.readouterr().out
    assert "  saints-life " in out and "--link (works in the ellesmere order" in out

    page = tmp_path / "f.html"
    assert (
        main(["tale-order", "ellesmere", "--format", "html", "--genre", "romance", "-o", str(page)])
        == 0
    )
    assert "Filters: genre=romance." in page.read_text("utf-8")

    assert main(["tale-order", "--genre", "fabliau"]) == 2
    assert "give one order id" in capsys.readouterr().err
    assert main(["tale-order", "ellesmere", "--genre", "epic"]) == 2
    err = capsys.readouterr().err
    assert err.startswith("tale-order: OrderError: unknown genre 'epic'") and "Traceback" not in err
    assert (
        main(
            ["tale-order", "ellesmere", "--genre", "x", "--filter-data", str(tmp_path / "no.json")]
        )
        == 2
    )
