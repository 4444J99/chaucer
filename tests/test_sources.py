"""Sources and analogues of each tale, and corpus evidence for the pilgrims who tell no tale."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from chaucer import orders, printed
from chaucer import sources as src
from chaucer.cli import main
from chaucer.corpus import part_of
from chaucer.orders import OrderError

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(src.__file__).parent / "data" / "sources_analogues.json"
CORPORA = sorted((ROOT / "corpus").glob("chaucer_*_skeat.txt"))
CORPUS_ARGS = [str(p) for p in CORPORA]


@pytest.fixture(scope="module")
def cat() -> orders.TaleOrderCatalogue:
    return orders.load_catalogue()


@pytest.fixture(scope="module")
def data(cat) -> src.SourcesData:
    return src.load_sources_data(cat)


@pytest.fixture(scope="module")
def lines() -> dict[str, str]:
    return src.corpus_lines(CORPORA)


def _raw() -> dict:
    return json.loads(DATA.read_text("utf-8"))


def _entry(data: src.SourcesData, tale: str, entry_id: str) -> src.SourceEntry:
    return next(e for e in data.tales[tale].entries if e.id == entry_id)


# --- coverage and citation discipline ---------------------------------------------------------


def test_every_tale_in_the_catalogue_is_covered_in_catalogue_order(cat, data):
    tales = [w.id for w in cat.works.values() if w.kind == "tale"]
    assert len(tales) == 24
    assert list(data.tales) == tales
    for tid, tale in data.tales.items():
        assert tale.title == cat.works[tid].title
        assert tale.entries or tale.notes, tid


def test_every_entry_names_author_work_language_date_and_relationship(data):
    count = 0
    for tale in data.tales.values():
        for e in tale.entries:
            count += 1
            assert e.author and e.work and e.language and e.date, e.id
            assert e.relationship in src.RELATIONSHIPS
            assert e.part in src.PARTS
    assert count >= 60
    used = {e.relationship for t in data.tales.values() for e in t.entries}
    assert used == set(src.RELATIONSHIPS)


def test_every_claim_cites_a_scholarly_source(data):
    scholarly = set(data.sources) - {src.CORPUS_SOURCE}
    for tale in data.tales.values():
        for e in tale.entries:
            assert e.citations, e.id
            assert all(c.source_id in scholarly and c.locator for c in e.citations), e.id
        for n in tale.notes:
            assert n.citations and all(c.source_id in scholarly for c in n.citations)


def test_unverified_scholarly_sources_say_so(data):
    # the printed volumes were read at a pinned URL and checksum; every other source was not
    pinned = set(printed.load_checks().volumes)
    for sid, s in data.sources.items():
        if sid in pinned:
            assert not s.uncertain, sid
        elif sid != src.CORPUS_SOURCE:
            assert s.uncertain, sid
    assert {"skeat-1900-vol3", "skeat-1900-vol5", "macaulay-1900"} <= set(data.sources)


def test_uncertain_entries_are_marked_and_certain_only_drops_them(data):
    uncertain = [e for t in data.tales.values() for e in t.entries if e.uncertain]
    assert uncertain and all(not e.certain for e in uncertain)
    kept = [e for _, es in src.select(data, certain_only=True) for e in es]
    assert kept and all(e.certain for e in kept)
    assert not {e.id for e in uncertain} & {e.id for e in kept}


def test_every_decameron_entry_is_an_analogue_with_the_knowledge_caveat(data):
    decs = [e for t in data.tales.values() for e in t.entries if e.work.startswith("Decameron")]
    assert len(decs) >= 5
    for e in decs:
        assert e.relationship == "analogue"
        assert any("Decameron" in u for u in e.uncertain)


def test_well_established_sources(data):
    assert _entry(data, "knight", "teseida").relationship == "direct-source"
    assert _entry(data, "knight", "teseida").author == "Giovanni Boccaccio"
    assert _entry(data, "clerk", "petrarch-griselda").relationship == "direct-source"
    assert _entry(data, "man-of-law", "trevet-cronicles").language == "Anglo-Norman"
    assert _entry(data, "melibee", "livre-de-mellibee").relationship == "direct-source"
    assert _entry(data, "manciple", "metamorphoses-2").author == "Ovid"
    assert _entry(data, "man-of-law", "gower-constance").relationship == "disputed"
    (proverb,) = data.tales["cook"].entries
    assert proverb.id == "ayenbite-rotten-apple" and proverb.relationship == "analogue"
    assert proverb.certain and proverb.date == "1340"
    assert {c.source_id for c in proverb.citations} == {"skeat-1900-vol5", "skeat-1900-vol3"}


# --- corpus quotations ---------------------------------------------------------------------------


def test_every_corpus_quotation_is_verbatim_on_its_line(data, lines):
    assert sum(1 for _ in data.quotations()) >= 100
    assert src.check_quotations(data, lines) == []


def test_tales_in_the_corpus_quote_their_named_sources(data, lines):
    statius = _entry(data, "knight", "thebaid").corpus_evidence
    assert [q.ref for q in statius] == ["KnT.2294"]
    assert "Stace" in lines["KnT.2294"]
    assert _entry(data, "man-of-law", "de-miseria-ml").corpus_evidence[0].ref == "MLP.99"


def test_quotation_check_catches_a_misquote_and_a_missing_line(cat, lines):
    raw = _raw()
    raw["tales"]["knight"]["entries"][1]["corpus_evidence"][0]["quote"] = "In Homer of Troye"
    raw["pilgrims"][0]["general_prologue"][0]["ref"] = "GP.9999"
    problems = src.check_quotations(src.validate_sources_data(raw, cat), lines)
    assert len(problems) == 2
    assert any("does not contain 'In Homer of Troye'" in p for p in problems)
    assert any("GP.9999 is not a line" in p for p in problems)


# --- pilgrims who tell no tale ---------------------------------------------------------------


def test_pilgrims_are_exactly_the_catalogues_unassigned_pilgrims(cat, data):
    want = [(p.pilgrim, p.gp_order) for p in cat.unassigned_pilgrims]
    assert sorted((p.pilgrim, p.gp_order) for p in data.pilgrims) == sorted(want)
    assert len(data.pilgrims) == 10


def test_portrait_spans_match_the_reconstruction_portraits(data, lines):
    raw = json.loads((Path(src.__file__).parent / "data" / "reconstruction.json").read_text())
    spans = {p["gp_order"]: (p["start"], p["end"]) for p in raw["portraits"]}
    spans[32] = ("GP.747", "GP.757")  # the Host has no portrait row there; checked below
    for p in data.pilgrims:
        assert (p.portrait_start, p.portrait_end) == spans[p.gp_order], p.pilgrim
    assert "our hoste" in lines["GP.751"]
    assert src.check_portraits(data, lines) == []


def test_general_prologue_quotes_fall_in_the_portrait_or_the_frame(data):
    def num(ref: str) -> int:
        return int(ref.split(".")[1])

    for p in data.pilgrims:
        lo, hi = num(p.portrait_start), num(p.portrait_end)
        for q in p.general_prologue:
            n = num(q.ref)
            # the guildsmen's cook (GP.379) and the Host's plan (GP.758-858) follow the portrait
            assert lo <= n <= hi + 101, (p.pilgrim, q.ref)


def test_only_the_host_speaks_in_the_committed_links(data):
    speaking = [p.pilgrim for p in data.pilgrims if p.links]
    assert speaking == ["Our Host (Harry Bailly)"]
    host = data.pilgrims[-1]
    assert {part_of(q.ref) for q in host.links} == set(src.LINK_PARTS)
    assert any(q.quote == "Herry Bailly" and q.ref == "CkP.4358" for q in host.links)


def test_silent_pilgrims_are_not_named_in_the_links(data, lines):
    assert src.check_link_silence(data, lines) == []


def test_link_silence_check_needs_the_carpenter_explanations(cat, lines):
    raw = _raw()
    carpenter = next(p for p in raw["pilgrims"] if p["pilgrim"] == "Carpenter")
    del carpenter["not_this_pilgrim"]
    problems = src.check_link_silence(src.validate_sources_data(raw, cat), lines)
    assert {p.split(":")[1].strip().split()[0] for p in problems} == {
        "MilP.3142",
        "RvP.3861",
        "RvP.3914",
    }


def test_find_pilgrims(data):
    assert [p.pilgrim for p in src.find_pilgrims(data, ["priest"])] == [
        "Second Priest (with Prioress)",
        "Third Priest (with Prioress)",
    ]
    with pytest.raises(OrderError, match="no pilgrim matches"):
        src.find_pilgrims(data, ["Wife"])


# --- validation ----------------------------------------------------------------------------


def _broken(mutate) -> dict:
    raw = copy.deepcopy(_raw())
    mutate(raw)
    return raw


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda r: r["tales"].pop("parson"), "missing \\['parson'\\]"),
        (lambda r: r["tales"].__setitem__("gamelyn", {"entries": []}), "extra \\['gamelyn'\\]"),
        (
            lambda r: r["tales"]["knight"]["entries"][0].__setitem__("relationship", "source"),
            "relationship 'source' must be one of",
        ),
        (
            lambda r: r["tales"]["knight"]["entries"][0].__setitem__("citations", []),
            "citations must be a non-empty array",
        ),
        (
            lambda r: r["tales"]["knight"]["entries"][0]["citations"][0].__setitem__(
                "source_id", "nobody-2000"
            ),
            "unknown source 'nobody-2000'",
        ),
        (
            lambda r: r["tales"]["knight"]["entries"][0].pop("language"),
            "missing \\['language'\\]",
        ),
        (
            lambda r: (r["tales"]["cook"].pop("notes"), r["tales"]["cook"].update(entries=[])),
            "needs entries or a cited note",
        ),
        (lambda r: r["tales"]["cook"].__setitem__("notes", None), "notes must be an array"),
        (lambda r: r["pilgrims"].pop(), "unassigned pilgrims"),
        (
            lambda r: r["pilgrims"][0]["general_prologue"][0].__setitem__("ref", "KnT.900"),
            "is not a GP line",
        ),
        (
            lambda r: r["pilgrims"][-1]["links"][0].__setitem__("ref", "KnT.900"),
            "is not in a link",
        ),
        (
            lambda r: r["sources"].append({"id": "unused-1999", "citation": "Unused."}),
            "sources never cited: \\['unused-1999'\\]",
        ),
        (lambda r: r.__setitem__("schema", "x/1"), "schema must be"),
    ],
)
def test_validation_rejects(cat, mutate, message):
    with pytest.raises(OrderError, match=message):
        src.validate_sources_data(_broken(mutate), cat)


def test_select_filters(data):
    view = src.select(data, relationships=["disputed"], languages=["french"])
    assert view and all(es for _, es in view)
    for _, es in view:
        assert all(e.relationship == "disputed" and "French" in e.language for e in es)
    # a tale named explicitly is kept even with nothing left
    assert src.select(data, ["cook"], relationships=["disputed"])[0][1] == ()
    with pytest.raises(OrderError, match="unknown tale"):
        src.select(data, ["gamelyn"])
    with pytest.raises(OrderError, match="unknown relationship"):
        src.select(data, relationships=["source"])


# --- command line ----------------------------------------------------------------------------


def test_cli_check_passes_on_the_committed_corpus(capsys):
    assert main(["sources", "--check", "--printed-root", str(ROOT), "--corpus", *CORPUS_ARGS]) == 0
    err = capsys.readouterr().err
    assert "0 problem(s)" in err and "printed-volume quotations" in err


def test_cli_check_fails_on_a_misquote(tmp_path, capsys):
    raw = _raw()
    raw["pilgrims"][0]["general_prologue"][0]["quote"] = "A KNYGHT ther was"
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(raw), "utf-8")
    args = ["sources", "--check", "--data", str(bad), "--printed-root", str(ROOT)]
    assert main([*args, "--corpus", *CORPUS_ARGS]) == 1
    assert "1 problem(s)" in capsys.readouterr().err


def test_cli_text_listing(capsys):
    assert main(["sources", "knight", "cook"]) == 0
    out = capsys.readouterr().out
    assert "direct-source: Giovanni Boccaccio, Teseida delle nozze d'Emilia" in out
    assert 'KnT.2294: "In Stace of Thebes, and thise bokes olde."' in out
    assert "The Cook's Tale (cook; told by Cook)" in out
    assert "[benson-1987] Larry D. Benson" in out


def test_cli_json_listing(tmp_path):
    out = tmp_path / "v.json"
    assert main(["sources", "--certain-only", "--format", "json", "-o", str(out)]) == 0
    view = json.loads(out.read_text("utf-8"))
    assert view["schema"] == src.VIEW_SCHEMA
    entries = [e for t in view["tales"] for e in t["entries"]]
    assert entries and all(e["certain"] and not e["uncertain"] for e in entries)
    ids = {s["id"] for s in view["sources"]}
    assert {"benson-1987", "cooper-1996"} <= ids


def test_cli_unknown_tale_is_an_error(capsys):
    assert main(["sources", "gamelyn"]) == 2
    assert "unknown tale" in capsys.readouterr().err


def test_cli_pilgrim_evidence(capsys):
    assert main(["pilgrim-evidence", "plowman"]) == 0
    out = capsys.readouterr().out
    assert 'GP.529: "With him ther was a PLOWMAN, was his brother,"' in out
    assert "Not named or addressed in any link" in out
    assert main(["pilgrim-evidence", "--format", "json"]) == 0
    view = json.loads(capsys.readouterr().out)
    assert view["schema"] == src.PILGRIM_VIEW_SCHEMA
    assert len(view["pilgrims"]) == 10
    assert main(["pilgrim-evidence", "Wife"]) == 2


def test_cli_output_to_a_missing_directory_is_a_clean_error(tmp_path, capsys):
    missing = tmp_path / "no-such-dir" / "out.txt"
    assert main(["sources", "knight", "-o", str(missing)]) == 2
    assert "sources: FileNotFoundError" in capsys.readouterr().err
    assert main(["pilgrim-evidence", "host", "-o", str(missing)]) == 2
    assert "pilgrim-evidence: FileNotFoundError" in capsys.readouterr().err
