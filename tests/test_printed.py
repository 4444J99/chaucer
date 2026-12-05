"""Recorded uncertainties checked against pinned public-domain printed volumes."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

from chaucer import orders, printed
from chaucer import sources as src
from chaucer.cli import main

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(printed.__file__).parent / "data" / "printed_checks.json"
SCRIPT = ROOT / "scripts" / "check_printed_sources.py"
CORPORA = [str(p) for p in sorted((ROOT / "corpus").glob("chaucer_*_skeat.txt"))]


@pytest.fixture(scope="module")
def checks() -> printed.PrintedChecks:
    return printed.load_checks()


def _raw() -> dict:
    return json.loads(DATA.read_text("utf-8"))


def _data() -> tuple[dict, dict]:
    return printed.load_data_file("tale_orders"), printed.load_data_file("sources_analogues")


def _check(checks: printed.PrintedChecks, target: str, outcome: str) -> printed.Check:
    return next(c for c in checks.checks if c.target == target and c.outcome == outcome)


# --- the committed data -----------------------------------------------------------------------


def test_every_check_passes_on_the_committed_data(checks):
    loaded, problems = printed.check_packaged(ROOT)
    assert problems == []
    assert loaded == checks


def test_every_recorded_uncertainty_has_been_checked(checks):
    orders_raw, sources_raw = _data()
    recorded = set(printed.recorded_uncertainties(orders_raw, sources_raw))
    remaining = {(c.target, c.remaining) for c in checks.checks if c.remaining is not None}
    assert recorded == remaining
    # the issue's scope: the 14 uncertainties of the orders and their sources, and the 46
    # uncertain entries, each checked once
    originals = [c for c in checks.checks if c.uncertainty is not None]
    assert sum(c.target.startswith("tale_orders:") for c in originals) == 14
    entries = {
        c.target
        for c in originals
        if c.target.startswith("sources_analogues:") and "notes[" not in c.target
    }
    assert len(entries) == 46


def test_summary_counts(checks):
    s = printed.summary(checks)
    assert s["checks"] == len(checks.checks) == sum(s["outcomes"].values())
    assert s["by_file"]["tale_orders"] == 14
    assert s["quotations"] == sum(len(c.evidence) for c in checks.checks)
    assert s["volumes"] == 9
    assert s["outcomes"]["confirmed"] >= 10 and s["outcomes"]["new-entry"] == 8


def test_second_pass_volumes_and_entries(checks):
    """Skeat vol. 1 dates the Roman de la Rose later than the modern range; Clouston's essays
    supply seven entries, each quoted from the pinned OCR and none given a guessed date."""
    assert {"skeat-1900-vol1", "furnivall-1887-oa"} <= set(checks.volumes)
    by_target = {c.target: c for c in checks.checks}
    for tale, eid in [
        ("wife-of-bath", "rose-vieille"),
        ("physician", "rose-virginia"),
        ("pardoner", "rose-faus-semblant"),
        ("monk", "rose-monk"),
    ]:
        c = by_target[f"sources_analogues:tales.{tale}.{eid}"]
        assert c.outcome == "kept"
        assert {e.volume for e in c.evidence} >= {"skeat-1900-vol1"}
        before, _, after = c.replacement.partition("Skeat (1900, vol. 1)")
        assert "usually dated c. 1269-1278" in before and "1269" not in after.split(";")[0]
        assert "finished about 1305" in after and "range here is the cited modern notes'" in after
    added = [
        "franklin.vetala-panchavinsati",
        "pardoner.vedabbha-jataka",
        "man-of-law.contes-devots",
        "man-of-law.vincent-speculum",
        "man-of-law.gesta-romanorum-constance",
        "manciple.romans-des-sept-sages",
        "clerk.le-grand-griselda-fabliau",
    ]
    for name in added:
        c = by_target[f"sources_analogues:tales.{name}"]
        assert c.outcome == "new-entry" and c.evidence
        assert all(e.quote for e in c.evidence)
        assert any(e.volume == "furnivall-1887-oa" for e in c.evidence)
    sa = printed.load_data_file("sources_analogues")
    griselda = next(
        e for e in sa["tales"]["clerk"]["entries"] if e["id"] == "le-grand-griselda-fabliau"
    )
    assert griselda["date"].startswith("undated")


def test_volumes_are_pinned_and_excerpts_carry_their_checksums(checks):
    for vol in checks.volumes.values():
        assert vol.url.startswith("https://") and len(vol.sha256) == 64
        header, lines = printed.parse_excerpt((ROOT / vol.excerpt).read_text("utf-8"))
        assert header == {
            "volume": vol.id,
            "url": vol.url,
            "sha256": vol.sha256,
            "encoding": vol.encoding,
        }
        assert lines
    # the GITenberg files are the ones the corpus and the variants script already pin
    assert checks.volumes["skeat-1900-vol4"].sha256.startswith("2506000b31a7")
    assert checks.volumes["skeat-1900-vol5"].sha256.startswith("2469b5084c30")


def test_every_quote_is_on_its_lines_in_the_excerpt(checks):
    texts = {
        v.id: printed.parse_excerpt((ROOT / v.excerpt).read_text("utf-8"))[1]
        for v in checks.volumes.values()
    }
    assert printed.check_quotes(checks, texts) == []
    for _, e in checks.evidence():
        joined = printed.squash(" ".join(texts[e.volume][n] for n in range(e.first, e.last + 1)))
        assert printed.squash(e.quote) in joined


def test_outcomes_say_what_happened(checks):
    for c in checks.checks:
        assert c.finding
        if c.outcome in ("confirmed", "corrected", "added", "new-entry"):
            assert c.evidence, c.target
        if c.remaining is not None:
            assert c.settle_with, c.target
        else:
            assert c.settle_with is None, c.target


def test_the_cleared_and_corrected_claims(checks):
    cat = orders.load_catalogue()
    data = src.load_sources_data(cat)
    tyrwhitt = _check(checks, "tale_orders:orders.ellesmere", "confirmed")
    assert "Tyrwhitt" in tyrwhitt.uncertainty
    assert any(e.locator.endswith("p. xxiii") for e in tyrwhitt.evidence)
    furnivall = _check(checks, "tale_orders:orders.bradshaw-skeat", "corrected")
    assert [e.locator for e in furnivall.evidence if e.volume == "furnivall-1868"] == [
        "§ 3, p. 22",
        "§ 3, p. 25",
    ]
    entry = {e.id: e for t in data.tales.values() for e in t.entries}
    assert entry["trevet-cronicles"].certain
    assert "B 421-7, 771-7, 925-31 and 1135-41" in entry["de-miseria-ml"].locator
    assert "Nov. lxxxiii" in entry["novellino-treasure"].work
    assert "Nov. lxxxii " in entry["novellino-treasure"].work
    for gower in ("gower-constance", "gower-florent", "gower-virginia", "gower-phebus"):
        assert entry[gower].certain
        assert "macaulay-1900" in {c.source_id for c in entry[gower].citations}
    # contradictions with the printed text are recorded, not silently resolved
    assert "no. 49" in entry["masuccio-29"].uncertain[0]
    assert "Jean de Boves" in entry["gombert"].uncertain[0]
    assert "1275 and 1283" in entry["cleomades"].uncertain[0]
    assert "Matthew of Vendôme" in entry["comoedia-lydiae"].uncertain[0]


def test_the_checks_against_the_newly_pinned_volumes(checks):
    data = src.load_sources_data(orders.load_catalogue())
    entry = {e.id: e for t in data.tales.values() for e in t.entries}
    # Kaluza (1890) gives Chestre a revision, not the whole poem
    libeaus = _check(checks, "sources_analogues:tales.sir-thopas.libeaus-desconus", "corrected")
    assert {e.volume for e in libeaus.evidence} == {"kaluza-1890"}
    assert "revised" in entry["libeaus-desconus"].uncertain[0]
    assert entry["libeaus-desconus"].author.startswith("anonymous (the surviving version")
    assert "reviser" in entry["libeaus-desconus"].author
    assert "kaluza-1890" in {c.source_id for c in entry["libeaus-desconus"].citations}
    # Paris (1875) dates the Voir-Dit: the uncertainty is cleared and the entry cites him
    voir = _check(checks, "sources_analogues:tales.manciple.voir-dit", "confirmed")
    assert [e.volume for e in voir.evidence] == ["paris-1875"]
    assert entry["voir-dit"].certain and entry["voir-dit"].date == "1363-1364"
    assert "paris-1875" in {c.source_id for c in entry["voir-dit"].citations}
    # Skeat's vol. 5 notes narrow the Claudian and Dante questions and date the Ménagier text
    for target in ("merchant.de-raptu-proserpinae", "prioress.paradiso-33-prioress"):
        c = _check(checks, f"sources_analogues:tales.{target}", "kept")
        volumes = {e.volume for e in c.evidence}
        assert "skeat-1900-vol5" in volumes and volumes <= {"skeat-1900-vol5", "skeat-1900-vol3"}
        assert c.remaining and "Skeat (1900, vol. 5" in c.remaining and c.replacement
    melibee = _check(checks, "sources_analogues:tales.melibee.livre-de-mellibee", "kept")
    assert any("1393" in e.quote for e in melibee.evidence)


def test_kept_uncertainties_name_a_volume_that_would_settle_them(checks):
    kept = [c for c in checks.checks if c.outcome == "kept"]
    assert kept
    for c in kept:
        assert len(c.settle_with) > 20


# --- the checks catch disagreement ------------------------------------------------------------


def test_a_misquote_or_a_wrong_line_range_is_a_problem(checks):
    texts = {
        v.id: printed.parse_excerpt((ROOT / v.excerpt).read_text("utf-8"))[1]
        for v in checks.volumes.values()
    }
    raw = _raw()
    raw["checks"][0]["evidence"] = []
    first = next(c for c in raw["checks"] if c["evidence"])
    first["evidence"][0]["quote"] = "Words Skeat never wrote."
    bad = printed.validate_checks(raw)
    assert any("quote not on" in p for p in printed.check_quotes(bad, texts))
    raw = _raw()
    first = next(c for c in raw["checks"] if c["evidence"])
    first["evidence"][0]["lines"] = [1, 1]
    bad = printed.validate_checks(raw)
    assert any("not available" in p for p in printed.check_quotes(bad, texts))


def test_an_excerpt_that_disagrees_is_a_problem(checks, tmp_path):
    for vol in checks.volumes.values():
        target = tmp_path / vol.excerpt
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text((ROOT / vol.excerpt).read_text("utf-8"), "utf-8")
    assert printed.check_excerpts(checks, tmp_path) == []
    vol = checks.volumes["skeat-1900-vol3"]
    path = tmp_path / vol.excerpt
    text = path.read_text("utf-8")
    path.write_text(text.replace("about A.D. 1334", "about A.D. 1343"), "utf-8")
    problems = printed.check_excerpts(checks, tmp_path)
    assert any("trevet-cronicles" in p and "quote not on" in p for p in problems)
    path.write_text(text.replace(vol.sha256, "0" * 64), "utf-8")
    assert any("header sha256" in p for p in printed.check_excerpts(checks, tmp_path))
    path.unlink()
    assert any("is missing" in p for p in printed.check_excerpts(checks, tmp_path))


def test_data_that_disagrees_with_an_outcome_is_a_problem(checks):
    orders_raw, sources_raw = _data()
    assert printed.check_targets(checks, orders_raw, sources_raw) == []
    # a confirmed uncertainty put back
    o = copy.deepcopy(orders_raw)
    ellesmere = next(x for x in o["orders"] if x["id"] == "ellesmere")
    tyrwhitt = _check(checks, "tale_orders:orders.ellesmere", "confirmed").uncertainty
    ellesmere["uncertain"].append(tyrwhitt)
    assert any(
        "confirmed uncertainty is still recorded" in p
        for p in printed.check_targets(checks, o, sources_raw)
    )
    # a kept uncertainty dropped without a check saying why
    s = copy.deepcopy(sources_raw)
    s["tales"]["miller"]["entries"][0]["uncertain"] = []
    assert any(
        "kept uncertainty is not recorded" in p
        for p in printed.check_targets(checks, orders_raw, s)
    )
    # a new uncertainty nobody checked
    s = copy.deepcopy(sources_raw)
    s["tales"]["knight"]["entries"][0]["uncertain"] = ["A new doubt."]
    assert any(
        "not checked against a printed volume" in p
        for p in printed.check_targets(checks, orders_raw, s)
    )
    # a target that no longer exists
    s = copy.deepcopy(sources_raw)
    s["tales"]["cook"]["entries"] = []
    assert any("no such order" in p for p in printed.check_targets(checks, orders_raw, s))


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda r: r.__setitem__("schema", "x/1"), "schema must be"),
        (lambda r: r["checks"][0].__setitem__("outcome", "maybe"), "outcome 'maybe'"),
        (lambda r: r["checks"][0].__setitem__("target", "elsewhere"), "not a recognised target"),
        (lambda r: r["checks"][0].pop("settle_with"), "needs 'settle_with'"),
        (
            lambda r: next(c for c in r["checks"] if c["outcome"] == "confirmed").__setitem__(
                "settle_with", "A volume."
            ),
            "must not have 'settle_with'",
        ),
        (
            lambda r: next(c for c in r["checks"] if c["outcome"] == "confirmed").__setitem__(
                "replacement", "Something else."
            ),
            "must not have 'replacement'",
        ),
        (
            lambda r: next(c for c in r["checks"] if c["outcome"] == "added").pop("replacement"),
            "needs 'replacement'",
        ),
        (
            lambda r: next(c for c in r["checks"] if c["outcome"] == "confirmed").__setitem__(
                "evidence", []
            ),
            "needs quoted evidence",
        ),
        (
            lambda r: next(c for c in r["checks"] if c["outcome"] == "added").__setitem__(
                "uncertainty", "Old."
            ),
            "must not have 'uncertainty'",
        ),
        (lambda r: r["checks"].append(copy.deepcopy(r["checks"][0])), "duplicate check"),
        (lambda r: r["volumes"][0].__setitem__("sha256", "abc"), "64 lowercase hex"),
        (lambda r: r["volumes"][0].__setitem__("url", "http://x"), "https URL"),
        (lambda r: r["volumes"][0].__setitem__("encoding", "cp1252"), "encoding must be"),
        (lambda r: r["volumes"][0].__setitem__("excerpt", "elsewhere.txt"), "excerpt must be"),
        (
            lambda r: r["volumes"].append(
                dict(r["volumes"][0], id="unused-vol", excerpt=("corpus/printed/unused-vol.txt"))
            ),
            "volumes never quoted",
        ),
        (
            lambda r: next(c for c in r["checks"] if c["evidence"])["evidence"][0].__setitem__(
                "volume", "nowhere"
            ),
            "not a listed volume",
        ),
        (
            lambda r: next(c for c in r["checks"] if c["evidence"])["evidence"][0].__setitem__(
                "lines", [5, 4]
            ),
            "first <= last",
        ),
        (lambda r: r["checks"][0].__setitem__("extra", 1), "unexpected keys"),
    ],
)
def test_validation_rejects(mutate, message):
    raw = _raw()
    mutate(raw)
    with pytest.raises(printed.PrintedCheckError, match=message):
        printed.validate_checks(raw)


# --- pinned files and excerpts ----------------------------------------------------------------


def _volume(raw: bytes, vid: str = "test-vol", encoding: str = "iso-8859-1") -> printed.Volume:
    return printed.Volume(
        vid,
        "A test volume.",
        f"https://example.org/{vid}.txt",
        encoding,
        hashlib.sha256(raw).hexdigest(),
        f"corpus/printed/{vid}.txt",
    )


def test_decode_pinned_checks_the_checksum_and_numbers_lines():
    raw = "first line\r\nsecond, Vendôme\r\nthird\r\n".encode("iso-8859-1")
    vol = _volume(raw)
    lines = printed.decode_pinned(raw, vol)
    assert lines[1] == "first line" and lines[2] == "second, Vendôme" and lines[3] == "third"
    with pytest.raises(printed.PrintedCheckError, match="does not match the pinned"):
        printed.decode_pinned(raw + b"x", vol)


def test_excerpt_round_trip():
    vol = _volume(b"x")
    text = printed.format_excerpt(vol, {12: "a  line ", 3: "§ 3. heading"})
    header, lines = printed.parse_excerpt(text)
    assert header["sha256"] == vol.sha256 and header["volume"] == "test-vol"
    assert lines == {3: "§ 3. heading", 12: "a  line "}
    assert text.index("3\t") < text.index("12\t")
    with pytest.raises(printed.PrintedCheckError, match="is not"):
        printed.parse_excerpt("# volume: x\nnot a numbered row\n")


def _script():
    spec = importlib.util.spec_from_file_location("check_printed_sources", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_script_checks_pinned_files_and_writes_excerpts(tmp_path, monkeypatch, capsys):
    """The script against a synthetic pinned volume: checksum, excerpt, quotes."""
    pinned = tmp_path / "pinned"
    pinned.mkdir()
    raw = "zero\nThe Tale breaks off\nafter 58 lines.\nend\n".encode("iso-8859-1")
    (pinned / "test-vol.txt").write_bytes(raw)
    vol = _volume(raw)
    check = printed.Check(
        "sources_analogues:tales.cook.notes[0]",
        None,
        "new-entry",
        (printed.Evidence("test-vol", "p. 1", 2, 3, "breaks off after 58 lines."),),
        "A test.",
        None,
        None,
    )
    fake = printed.PrintedChecks({"test-vol": vol}, (check,))
    module = _script()
    monkeypatch.setattr(module, "ROOT", tmp_path)
    monkeypatch.setattr(printed, "load_checks", lambda: fake)
    # the data files' agreement with the real checks is tested above, and the glossary volume
    # below (test_script_checks_the_glossary_volume)
    monkeypatch.setattr(printed, "check_targets", lambda *_: [])
    monkeypatch.setattr(module, "_check_glossary_volume", lambda *_: 0)
    assert module.main([str(pinned)]) == 1  # no excerpt committed yet
    assert "differs from the excerpt" in capsys.readouterr().err
    assert module.main([str(pinned), "--write"]) == 0
    written = (tmp_path / vol.excerpt).read_text("utf-8")
    assert written.endswith("2\tThe Tale breaks off\n3\tafter 58 lines.\n")
    assert module.main([str(pinned)]) == 0
    assert "1 quotations from 1 pinned volumes" in capsys.readouterr().out
    (pinned / "test-vol.txt").write_bytes(raw + b"tampered")
    assert module.main([str(pinned)]) == 1
    assert "does not match the pinned" in capsys.readouterr().err
    assert module.main([]) == 2


def test_script_reports_missing_pinned_files(tmp_path, capsys):
    assert _script().main([str(tmp_path)]) == 1
    err = capsys.readouterr().err
    assert "skeat-1900-vol3" in err and "macaulay-1900" in err


# --- command line -----------------------------------------------------------------------------


def test_cli_sources_check_runs_the_printed_checks(tmp_path, capsys):
    args = ["sources", "--check", "--corpus", *CORPORA]
    assert main([*args, "--printed-root", str(ROOT)]) == 0
    assert "108 printed-volume quotations in 75 checks, 0 problem(s)" in capsys.readouterr().err
    # without the excerpts every volume is a problem
    assert main([*args, "--printed-root", str(tmp_path)]) == 1
    assert "excerpt corpus/printed/skeat-1900-vol3.txt is missing" in capsys.readouterr().err


def test_status_reports_the_printed_checks():
    from chaucer import status

    s = status.build_status(ROOT)
    pc = s["sources"]["printed_checks"]
    assert pc == printed.summary(printed.load_checks())
    assert s["sources"]["tales_without_entries"] == []
