"""Scholarly tale-order catalogue, parallel comparator, filters, HTML rendering, and CLI."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from chaucer import orders
from chaucer.cli import main

ROOT = Path(__file__).parent.parent
ORDER_HTML = ROOT / "corpus" / "canterbury_tale_orders.html"


def _raw_catalogue() -> dict:
    path = Path(orders.__file__).parent / "data" / "tale_orders.json"
    return json.loads(path.read_text("utf-8"))


def test_packaged_catalogue_is_complete_and_sourced():
    cat = orders.load_catalogue()
    assert len(cat.works) == 26
    assert sum(1 for w in cat.works.values() if w.kind == "frame") == 2
    assert sum(1 for w in cat.works.values() if w.kind == "tale") == 24
    assert len(cat.orders) == 8
    assert cat.works["general-prologue"].corpus_id == "chaucer-gp-skeat"
    assert len(cat.unassigned_pilgrims) == 10
    for order in cat.orders.values():
        assert order.source_ids
        for sid in order.source_ids:
            assert sid in cat.sources


def test_ellesmere_vs_bradshaw_skeat_and_roadside_itinerary():
    cat = orders.load_catalogue()
    el_chk = orders.check_itinerary(cat, "ellesmere")
    bs_chk = orders.check_itinerary(cat, "bradshaw-skeat")
    assert el_chk.monotonic is False
    assert el_chk.inversions == (("Sittingbourne", "Rochester"),)
    assert bs_chk.monotonic is True
    assert bs_chk.inversions == ()

    cmp_res = orders.compare_orders(cat, ["ellesmere", "bradshaw-skeat"])
    diff = cmp_res.pairwise_diffs[0]
    assert diff.shared_count == 26
    assert diff.only_in_first == ()
    assert diff.only_in_second == ()
    assert diff.inversions > 0
    assert diff.kendall_tau is not None and diff.kendall_tau < 1.0

    # Bradshaw shift moves Group B2 (Shipman..Nun's Priest) ahead of Group D
    # (Wife of Bath..Summoner)
    el_ranks = {row.work.id: row.order_ranks["ellesmere"] for row in cmp_res.rows}
    bs_ranks = {row.work.id: row.order_ranks["bradshaw-skeat"] for row in cmp_res.rows}
    assert el_ranks["wife-of-bath"] < el_ranks["shipman"]
    assert bs_ranks["shipman"] < bs_ranks["wife-of-bath"]


def test_hengwrt_omissions_dislocation_and_reconstruction():
    cat = orders.load_catalogue()
    cmp_res = orders.compare_orders(cat, ["ellesmere", "hengwrt", "hengwrt-reconstructed"])
    by_pair = {(d.first_id, d.second_id): d for d in cmp_res.pairwise_diffs}

    el_hg = by_pair[("ellesmere", "hengwrt")]
    assert el_hg.only_in_first == ("canons-yeoman", "retraction")
    assert el_hg.only_in_second == ()

    hg_ranks = {row.work.id: row.order_ranks["hengwrt"] for row in cmp_res.rows}
    hgr_ranks = {row.work.id: row.order_ranks["hengwrt-reconstructed"] for row in cmp_res.rows}
    assert (hg_ranks["monk"], hg_ranks["nuns-priest"], hg_ranks["manciple"]) == (9, 10, 11)
    assert (hgr_ranks["monk"], hgr_ranks["nuns-priest"], hgr_ranks["manciple"]) == (21, 22, 23)

    el_hgr = by_pair[("ellesmere", "hengwrt-reconstructed")]
    assert el_hgr.inversions < el_hg.inversions


def test_harley_7334_swaps_fragments_and_records_gamelyn():
    cat = orders.load_catalogue()
    harley = cat.orders["harley-7334"]
    assert len(harley.additions) == 1
    assert harley.additions[0].after == "cook"
    assert "Gamelyn" in harley.additions[0].work

    cmp_res = orders.compare_orders(cat, ["ellesmere", "harley-7334"])
    ha_ranks = {row.work.id: row.order_ranks["harley-7334"] for row in cmp_res.rows}
    assert (ha_ranks["second-nun"], ha_ranks["canons-yeoman"]) == (14, 15)
    assert (ha_ranks["physician"], ha_ranks["pardoner"]) == (16, 17)
    assert cmp_res.pairwise_diffs[0].inversions == 16  # 2 VIII works leap over 8 VI+VII works


def test_caxton_and_sloane_differ_at_merchant_and_preserve_witness_gaps():
    cat = orders.load_catalogue()
    caxton = cat.orders["caxton-first"]
    sloane = cat.orders["sloane-1686"]
    comparison = orders.compare_orders(cat, [caxton.id, sloane.id])
    diff = comparison.pairwise_diffs[0]
    assert diff.shared_count == 23
    assert diff.only_in_first == ("canons-yeoman", "parson", "retraction")
    assert diff.only_in_second == ()
    assert diff.inversions == 4

    assert caxton.sequence[6:13] == (
        "squire",
        "merchant",
        "wife-of-bath",
        "friar",
        "summoner",
        "clerk",
        "franklin",
    )
    assert sloane.sequence[6:13] == (
        "squire",
        "wife-of-bath",
        "friar",
        "summoner",
        "clerk",
        "merchant",
        "franklin",
    )
    assert caxton.sequence[-3:] == ("manciple", "parson", "retraction")
    assert sloane.sequence[-1] == "manciple"
    assert [(entry.after, entry.work) for entry in sloane.additions] == [
        ("cook", "The Tale of Gamelyn"),
    ]


def test_linguistic_and_narrative_filters():
    cat = orders.load_catalogue()

    prose = orders.filter_order(cat, "ellesmere", orders.OrderFilter(form="prose"))
    assert [item.work.id for item in prose] == ["melibee", "parson", "retraction"]

    rhyme_royal = orders.filter_order(
        cat, "ellesmere", orders.OrderFilter(verse_form="rhyme_royal")
    )
    assert [item.work.id for item in rhyme_royal] == [
        "man-of-law",
        "clerk",
        "prioress",
        "second-nun",
    ]

    northern = orders.filter_order(
        cat, "ellesmere", orders.OrderFilter(linguistic_feature="northern-dialect")
    )
    assert [item.work.id for item in northern] == ["reeve"]

    unfinished = orders.filter_order(cat, "ellesmere", orders.OrderFilter(completion="unfinished"))
    assert [item.work.id for item in unfinished] == ["cook", "squire"]

    fabliaux = orders.filter_order(cat, "ellesmere", orders.OrderFilter(genre="fabliau"))
    assert len(fabliaux) == 6

    marriage_cmp = orders.compare_orders(
        cat,
        ["ellesmere", "hengwrt"],
        orders.OrderFilter(narrative_theme="marriage-group"),
    )
    assert [r.work.id for r in marriage_cmp.rows] == [
        "wife-of-bath",
        "clerk",
        "merchant",
        "franklin",
    ]
    assert marriage_cmp.pairwise_diffs[0].inversions == 2  # Clerk follows Franklin in Hg
    assert [item.work.id for item in marriage_cmp.filtered_orders["hengwrt"]] == [
        "wife-of-bath",
        "merchant",
        "franklin",
        "clerk",
    ]

    roadside = orders.filter_order(cat, "bradshaw-skeat", orders.OrderFilter(roadside_only=True))
    assert [item.work.roadside_marker for item in roadside] == list(cat.roadside_itinerary)

    combined = orders.filter_order(
        cat,
        "ellesmere",
        orders.OrderFilter(form="verse", genre="fabliau", linguistic_feature="northern-dialect"),
    )
    assert [item.work.id for item in combined] == ["reeve"]


def test_json_output_is_deterministic():
    cat = orders.load_catalogue()
    one = orders.dumps(orders.compare_orders(cat, ["ellesmere", "bradshaw-skeat"]))
    two = orders.dumps(orders.compare_orders(cat, ["ellesmere", "bradshaw-skeat"]))
    assert one == two
    parsed = json.loads(one)
    assert parsed["schema"] == orders.COMPARISON_SCHEMA
    assert len(parsed["rows"]) == 26


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda d: d.update(schema="bad"), "schema"),
        (lambda d: d.pop("orders"), "missing key"),
        (lambda d: d["works"].append(dict(d["works"][0])), "duplicate work id"),
        (lambda d: d["orders"][0]["source_ids"].append("missing-src"), "unknown source"),
        (lambda d: d["orders"][0]["sequence"].append("unknown-work"), "unknown work"),
        (lambda d: d["works"][0].update(roadside_marker="Canterbury"), "roadside_marker"),
        (lambda d: d["works"][0].update(form="prose", verse_form="heroic_couplet"), "prose"),
    ],
)
def test_invalid_catalogues_are_rejected(mutate, message):
    raw = copy.deepcopy(_raw_catalogue())
    mutate(raw)
    with pytest.raises(orders.OrderError, match=message):
        orders.validate_catalogue(raw)


def test_query_validation_rejects_bad_orders_and_filters():
    cat = orders.load_catalogue()
    with pytest.raises(orders.OrderError, match="unknown order"):
        orders.filter_order(cat, "nope")
    with pytest.raises(orders.OrderError, match="at least two"):
        orders.compare_orders(cat, ["ellesmere"])
    with pytest.raises(orders.OrderError, match="duplicate order"):
        orders.compare_orders(cat, ["ellesmere", "ellesmere"])
    with pytest.raises(orders.OrderError, match="unknown form"):
        orders.filter_order(cat, "ellesmere", orders.OrderFilter(form="haiku"))
    with pytest.raises(orders.OrderError, match="unknown linguistic_feature"):
        orders.filter_order(cat, "ellesmere", orders.OrderFilter(linguistic_feature="klingon"))
    with pytest.raises(orders.OrderError, match="unknown narrative_theme"):
        orders.filter_order(cat, "ellesmere", orders.OrderFilter(narrative_theme="space-opera"))


def test_html_is_self_contained_escaped_and_committed_page_matches():
    cat = orders.load_catalogue()
    fresh = orders.render_comparison_html(orders.compare_orders(cat))
    assert fresh == orders.render_comparison_html(orders.compare_orders(cat))
    assert "<script" not in fresh
    assert "http://" not in fresh
    assert "https://" not in fresh
    for radio in ("f-all", "f-verse", "f-prose", "f-marriage", "f-roadside", "f-frag"):
        assert f'id="{radio}"' in fresh
        assert f'for="{radio}"' in fresh
    assert ORDER_HTML.read_text("utf-8") == fresh

    # Verify HTML escaping on untrusted catalogue text
    raw = copy.deepcopy(_raw_catalogue())
    raw["works"][0]["title"] = "<script>alert(1)</script>"
    raw["orders"][0]["name"] = "<b>Bold</b> & Order"
    evil_cat = orders.validate_catalogue(raw)
    evil_html = orders.render_comparison_html(orders.compare_orders(evil_cat))
    assert "<script>" not in evil_html
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in evil_html
    assert "&lt;b&gt;Bold&lt;/b&gt; &amp; Order" in evil_html


def test_cli_compare_orders_formats_filters_and_errors(tmp_path, capsys):
    assert (
        main(["compare-orders", "--orders", "ellesmere", "bradshaw-skeat", "--roadside-only"]) == 0
    )
    out = capsys.readouterr().out
    assert "monotonic" in out
    assert "Sittingbourne" in out

    assert main(["compare-orders", "--theme", "marriage-group", "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert [r["id"] for r in data["rows"]] == ["wife-of-bath", "clerk", "merchant", "franklin"]

    html_out = tmp_path / "orders.html"
    assert main(["compare-orders", "--format", "html", "-o", str(html_out)]) == 0
    assert html_out.read_text("utf-8") == ORDER_HTML.read_text("utf-8")

    assert main(["compare-orders", "--orders", "ellesmere"]) == 2
    err = capsys.readouterr().err
    assert err.startswith("compare-orders:")
    assert "Traceback" not in err

    assert main(["compare-orders", "--catalogue", str(tmp_path / "missing.json")]) == 2
    assert "compare-orders:" in capsys.readouterr().err
