"""Single-order view, uncertainty fields, exact two-order diff, and the tale-order CLI."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from chaucer import orders
from chaucer.cli import main


def _raw_catalogue() -> dict:
    path = Path(orders.__file__).parent / "data" / "tale_orders.json"
    return json.loads(path.read_text("utf-8"))


def _moved(diff: orders.OrderDiff) -> list[tuple[str, ...]]:
    return [block.work_ids for block in diff.moved]


# --- loader -----------------------------------------------------------------


def test_requested_orders_are_present_with_citations():
    cat = orders.load_catalogue()
    for oid in ("ellesmere", "bradshaw-skeat", "bradshaw-shift", "hengwrt"):
        order = orders.get_order(cat, oid)
        cites = orders.order_citations(cat, oid)
        assert cites
        assert [c.id for c in cites] == list(order.source_ids)
        assert order.rationale and order.notes
    assert cat.orders["bradshaw-shift"].kind == "derived"


def test_uncertain_claims_are_recorded_not_asserted():
    cat = orders.load_catalogue()
    assert cat.orders["bradshaw-shift"].uncertain
    assert any("Pinkhurst" in note for note in cat.orders["hengwrt"].uncertain)
    assert cat.orders["harley-7334"].uncertain == (
        "The manuscript is dated only as early fifteenth century.",
    )
    assert cat.orders["hengwrt-reconstructed"].uncertain
    for sid in ("benson-1987", "furnivall-1869", "manly-rickert-1940"):
        assert any("Page references" in n for n in cat.sources[sid].uncertain)
    assert cat.sources["skeat-1900"].uncertain == ()
    # checked against the pinned printed volumes (printed_checks.json)
    assert cat.sources["furnivall-1868"].uncertain == ()
    assert cat.orders["bradshaw-skeat"].uncertain == ()
    assert "p. 25" in cat.orders["bradshaw-skeat"].notes
    assert not any("Tyrwhitt" in n for n in cat.orders["ellesmere"].uncertain)
    assert not any("Retraction" in n for n in cat.orders["hengwrt"].uncertain)


def test_uncertain_is_optional_and_validated():
    raw = copy.deepcopy(_raw_catalogue())
    for order in raw["orders"]:
        order.pop("uncertain", None)
    for src in raw["sources"]:
        src.pop("uncertain", None)
    cat = orders.validate_catalogue(raw)
    assert all(order.uncertain == () for order in cat.orders.values())

    raw["orders"][0]["uncertain"] = [""]
    with pytest.raises(orders.OrderError, match="uncertain"):
        orders.validate_catalogue(raw)
    raw["orders"][0]["uncertain"] = "not a list"
    with pytest.raises(orders.OrderError, match="uncertain"):
        orders.validate_catalogue(raw)


def test_bradshaw_shift_is_ellesmere_with_only_fragment_vii_moved():
    cat = orders.load_catalogue()
    el = cat.orders["ellesmere"].sequence
    vii = [w for w in el if orders.segment_label(cat.works[w]) == "VII"]
    rest = [w for w in el if w not in vii]
    split = rest.index("man-of-law") + 1
    assert cat.orders["bradshaw-shift"].sequence == tuple(rest[:split] + vii + rest[split:])
    assert orders.check_itinerary(cat, "bradshaw-shift").monotonic is True


def test_unknown_order_and_grouping_are_rejected():
    cat = orders.load_catalogue()
    with pytest.raises(orders.OrderError, match="unknown order"):
        orders.get_order(cat, "nope")
    with pytest.raises(orders.OrderError, match="unknown grouping"):
        orders.order_segments(cat, "ellesmere", "chapter")
    with pytest.raises(orders.OrderError, match="unknown grouping"):
        orders.diff_orders(cat, "ellesmere", "hengwrt", "chapter")


# --- segments ---------------------------------------------------------------


def test_ellesmere_segments_are_the_ten_fragments():
    cat = orders.load_catalogue()
    segs = orders.order_segments(cat, "ellesmere")
    assert [s.label for s in segs] == ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
    assert segs[6].work_ids[0] == "shipman" and segs[6].start_rank == 16
    assert segs[-1].end_rank == 26


def test_segments_are_consecutive_runs_so_split_fragments_appear_twice():
    cat = orders.load_catalogue()
    labels = [s.label for s in orders.order_segments(cat, "hengwrt")]
    assert labels == [
        "I", "III", "VII", "IX", "II", "V", "IV", "V", "VIII", "IV", "VI", "VII", "X",
    ]  # fmt: skip
    assert labels.count("VII") == 2
    groups = [s.label for s in orders.order_segments(cat, "hengwrt", "group")]
    assert groups.count("B2") == 2
    assert groups.count("E") == 2

    cs = [s.label for s in orders.order_segments(cat, "bradshaw-skeat", "group")]
    assert cs == ["A", "B1", "B2", "C", "D", "E", "F", "G", "H", "I"]


# --- diff -------------------------------------------------------------------


def test_ellesmere_vs_chaucer_society_moves_exactly_fragments_vi_and_vii():
    cat = orders.load_catalogue()
    diff = orders.diff_orders(cat, "ellesmere", "bradshaw-skeat")
    assert not diff.identical
    assert diff.only_in_first == () and diff.only_in_second == ()
    assert _moved(diff) == [
        ("physician", "pardoner"),
        ("shipman", "prioress", "sir-thopas", "melibee", "monk", "nuns-priest"),
    ]
    vi, vii = diff.moved
    assert vi.labels == ("VI",) and vii.labels == ("VII",)
    assert (vii.first_start, vii.first_end, vii.second_start, vii.second_end) == (16, 21, 7, 12)
    assert vii.first_after == "pardoner" and vii.second_after == "man-of-law"
    assert vi.second_after == "nuns-priest"
    assert sum(len(b.work_ids) for b in diff.blocks if not b.moved) == 18


def test_bradshaw_shift_alone_moves_only_fragment_vii():
    cat = orders.load_catalogue()
    diff = orders.diff_orders(cat, "ellesmere", "bradshaw-shift")
    assert [b.labels for b in diff.moved] == [("VII",)]
    between = orders.diff_orders(cat, "bradshaw-skeat", "bradshaw-shift")
    assert _moved(between) == [("physician", "pardoner")]


def test_diff_reports_works_missing_from_hengwrt_before_alignment():
    cat = orders.load_catalogue()
    diff = orders.diff_orders(cat, "ellesmere", "hengwrt")
    assert diff.only_in_first == ("canons-yeoman", "retraction")
    assert diff.only_in_second == ()
    covered = [w for b in diff.blocks for w in b.work_ids]
    assert covered == [
        w for w in cat.orders["ellesmere"].sequence if w in cat.orders["hengwrt"].sequence
    ]
    moved = _moved(diff)
    assert ("monk", "nuns-priest") in moved
    assert ("manciple",) in moved
    # kept blocks are in increasing position in the second order
    kept = [b.second_start for b in diff.blocks if not b.moved]
    assert kept == sorted(kept)


def test_diff_identity_symmetry_of_moved_work_count_and_harley():
    cat = orders.load_catalogue()
    same = orders.diff_orders(cat, "hengwrt", "hengwrt")
    assert same.identical and same.moved == ()
    assert len(same.blocks) == 1

    ha = orders.diff_orders(cat, "ellesmere", "harley-7334")
    assert _moved(ha) == [("second-nun", "canons-yeoman")]

    for a, b in (("ellesmere", "bradshaw-skeat"), ("ellesmere", "hengwrt")):
        fwd = sum(len(x.work_ids) for x in orders.diff_orders(cat, a, b).moved)
        rev = sum(len(x.work_ids) for x in orders.diff_orders(cat, b, a).moved)
        assert fwd == rev


def test_diff_json_is_deterministic():
    cat = orders.load_catalogue()
    one = orders.order_diff_to_dict(orders.diff_orders(cat, "ellesmere", "hengwrt"))
    two = orders.order_diff_to_dict(orders.diff_orders(cat, "ellesmere", "hengwrt"))
    assert one == two
    assert one["schema"] == orders.ORDER_DIFF_SCHEMA
    assert one["identical"] is False


# --- CLI --------------------------------------------------------------------


def test_cli_lists_orders(capsys):
    assert main(["tale-order"]) == 0
    out = capsys.readouterr().out.splitlines()
    assert [line.split()[0] for line in out] == list(orders.load_catalogue().orders)


def test_cli_prints_one_order_with_citations_and_uncertainty(capsys):
    assert main(["tale-order", "hengwrt"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("hengwrt: Hengwrt Manuscript (as bound)\n")
    assert "[manly-rickert-1940] John M. Manly and Edith Rickert" in out
    assert "Uncertain:\n" in out
    assert "Pinkhurst" in out
    assert out.count("  Fragment VII\n") == 2
    assert "    24. parson" in out

    assert main(["tale-order", "harley-7334"]) == 0
    out = capsys.readouterr().out
    assert "+ The Tale of Gamelyn (non-Chaucerian interpolation)" in out

    assert main(["tale-order", "bradshaw-skeat", "--group-by", "group", "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["schema"] == orders.ORDER_VIEW_SCHEMA
    assert [s["label"] for s in data["segments"]][:3] == ["A", "B1", "B2"]
    assert data["citations"][0]["id"] == "furnivall-1868"


def test_cli_diff_text_shows_exact_moves(capsys):
    assert main(["tale-order", "ellesmere", "bradshaw-skeat"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("ellesmere vs bradshaw-skeat\n")
    assert "Moved blocks (2):" in out
    assert "  shipman .. nuns-priest (Fragment VII; 6 works)\n" in out
    assert "    ellesmere       #16-21  after pardoner\n" in out
    assert "    bradshaw-skeat  #7-12   after man-of-law\n" in out
    assert "  physician .. pardoner (Fragment VI; 2 works)\n" in out

    assert main(["tale-order", "ellesmere", "hengwrt"]) == 0
    out = capsys.readouterr().out
    assert "Only in ellesmere: canons-yeoman, retraction\n" in out
    assert "  manciple (Fragment IX; 1 work)\n" in out

    assert main(["tale-order", "ellesmere", "ellesmere"]) == 0
    assert "The two orders are identical." in capsys.readouterr().out


def test_cli_diff_json_and_output_file(tmp_path, capsys):
    out_path = tmp_path / "diff.json"
    assert (
        main(["tale-order", "ellesmere", "bradshaw-shift", "--format", "json", "-o", str(out_path)])
        == 0
    )
    assert capsys.readouterr().out == ""
    data = json.loads(out_path.read_text("utf-8"))
    moved = [b for b in data["blocks"] if b["moved"]]
    assert [b["labels"] for b in moved] == [["VII"]]


def test_cli_errors_are_reported_without_traceback(tmp_path, capsys):
    assert main(["tale-order", "nope"]) == 2
    err = capsys.readouterr().err
    assert err.startswith("tale-order: OrderError: unknown order 'nope'")
    assert "Traceback" not in err

    assert main(["tale-order", "ellesmere", "hengwrt", "harley-7334"]) == 2
    assert "compare-orders" in capsys.readouterr().err

    assert main(["tale-order", "--catalogue", str(tmp_path / "missing.json")]) == 2
    assert "tale-order:" in capsys.readouterr().err
