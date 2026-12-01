"""Recorded uncertainties checked against pinned public-domain printed volumes.

``src/chaucer/data/printed_checks.json`` takes every recorded uncertainty in the tale-order
catalogue (its orders and their sources) and in the entries and notes of the sources-and-analogues
data, and records what a public-domain printed volume says about it. Each volume is fetched at a
pinned URL whose SHA-256 is recorded; each piece of evidence quotes the volume verbatim
(whitespace squashed) and gives the line range of the pinned file it is on.

Outcomes:

* ``confirmed``: the printed text confirms the claim, and the uncertainty is removed;
* ``corrected``: the entry now says what the printed text says; the uncertainty is removed, or
  narrowed to the check's ``replacement``;
* ``kept``: no pinned volume settles it; ``settle_with`` names the volume that would, and
  ``replacement`` (if any) is the uncertainty's new wording;
* ``added``: a pinned volume contradicts a claim that was not flagged; ``replacement`` is the
  uncertainty now recorded;
* ``new-entry``: an entry added from the printed text.

``corpus/printed/<volume>.txt`` holds the quoted lines of each pinned file (``<line>\\t<text>``)
under a header with the file's URL and SHA-256, so :func:`check_excerpts` can check every
quotation without the network; ``scripts/check_printed_sources.py`` checks the excerpts and the
quotations against the full pinned files. :func:`check_targets` verifies that the data files
agree with every outcome and that no recorded uncertainty is left unchecked.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

SCHEMA = "chaucer.printed-checks/1"
OUTCOMES = ("confirmed", "corrected", "kept", "added", "new-entry")
DATA_FILES = ("tale_orders", "sources_analogues")
EXCERPT_DIR = Path("corpus") / "printed"
_TARGET = re.compile(
    r"^(?:tale_orders:(?P<okind>sources|orders)\.(?P<oid>[a-z0-9-]+)"
    r"|sources_analogues:tales\.(?P<tale>[a-z0-9-]+)\."
    r"(?:notes\[(?P<note>\d+)\]|(?P<entry>[a-z0-9-]+)))$"
)


class PrintedCheckError(ValueError):
    """Malformed printed-checks data or excerpt."""


@dataclass(frozen=True)
class Volume:
    """A public-domain printed volume, pinned by URL and SHA-256."""

    id: str
    citation: str
    url: str
    encoding: str
    sha256: str
    excerpt: str


@dataclass(frozen=True)
class Evidence:
    """A verbatim quotation from a pinned volume, on lines ``first``-``last`` of its file."""

    volume: str
    locator: str
    first: int
    last: int
    quote: str


@dataclass(frozen=True)
class Check:
    """What the printed volumes say about one recorded uncertainty (or one unflagged claim)."""

    target: str
    uncertainty: str | None
    outcome: str
    evidence: tuple[Evidence, ...]
    finding: str
    replacement: str | None
    settle_with: str | None

    @property
    def remaining(self) -> str | None:
        """The uncertainty text the target must still carry after this check, if any."""
        if self.outcome in ("kept",):
            return self.replacement or self.uncertainty
        if self.outcome in ("corrected", "added"):
            return self.replacement
        return None


@dataclass(frozen=True)
class PrintedChecks:
    """Validated printed-checks data."""

    volumes: dict[str, Volume]
    checks: tuple[Check, ...]

    def evidence(self) -> Iterable[tuple[Check, Evidence]]:
        for c in self.checks:
            for e in c.evidence:
                yield c, e


def _obj(raw: Any, where: str, keys: set[str], required: set[str]) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise PrintedCheckError(f"{where} must be an object")
    extra = sorted(set(raw) - keys)
    missing = sorted(required - set(raw))
    if extra or missing:
        raise PrintedCheckError(f"{where}: unexpected keys {extra}, missing keys {missing}")
    return raw


def _str(raw: dict[str, Any], key: str, where: str, *, optional: bool = False) -> str | None:
    value = raw.get(key)
    if value is None and optional:
        return None
    if not isinstance(value, str) or not value.strip():
        raise PrintedCheckError(f"{where}.{key} must be a non-empty string")
    return value


def _evidence(raw: Any, where: str, volumes: dict[str, Volume]) -> Evidence:
    keys = {"volume", "locator", "lines", "quote"}
    raw = _obj(raw, where, keys, keys)
    vol = _str(raw, "volume", where)
    if vol not in volumes:
        raise PrintedCheckError(f"{where}.volume {vol!r} is not a listed volume")
    lines = raw["lines"]
    if (
        not isinstance(lines, list)
        or len(lines) != 2
        or not all(isinstance(n, int) and not isinstance(n, bool) for n in lines)
        or not 1 <= lines[0] <= lines[1]
    ):
        raise PrintedCheckError(f"{where}.lines must be [first, last] with 1 <= first <= last")
    return Evidence(vol, _str(raw, "locator", where), lines[0], lines[1], _str(raw, "quote", where))


def _check(raw: Any, where: str, volumes: dict[str, Volume]) -> Check:
    keys = {
        "target",
        "uncertainty",
        "outcome",
        "evidence",
        "finding",
        "replacement",
        "settle_with",
    }
    raw = _obj(raw, where, keys, {"target", "outcome", "evidence", "finding"})
    target = _str(raw, "target", where)
    if not _TARGET.match(target):
        raise PrintedCheckError(f"{where}.target {target!r} is not a recognised target")
    outcome = _str(raw, "outcome", where)
    if outcome not in OUTCOMES:
        raise PrintedCheckError(f"{where}.outcome {outcome!r} must be one of {list(OUTCOMES)}")
    if not isinstance(raw["evidence"], list):
        raise PrintedCheckError(f"{where}.evidence must be an array")
    evidence = tuple(
        _evidence(e, f"{where}.evidence[{i}]", volumes) for i, e in enumerate(raw["evidence"])
    )
    check = Check(
        target=target,
        uncertainty=_str(raw, "uncertainty", where, optional=True),
        outcome=outcome,
        evidence=evidence,
        finding=_str(raw, "finding", where),
        replacement=_str(raw, "replacement", where, optional=True),
        settle_with=_str(raw, "settle_with", where, optional=True),
    )
    _check_outcome_fields(check, where)
    return check


def _check_outcome_fields(c: Check, where: str) -> None:
    """Each outcome carries exactly the fields that make it checkable."""
    has_original = c.outcome in ("confirmed", "corrected", "kept")
    if has_original != (c.uncertainty is not None):
        need = "needs" if has_original else "must not have"
        raise PrintedCheckError(f"{where}: outcome {c.outcome!r} {need} 'uncertainty'")
    if c.outcome in ("confirmed", "corrected", "added", "new-entry") and not c.evidence:
        raise PrintedCheckError(f"{where}: outcome {c.outcome!r} needs quoted evidence")
    if c.outcome in ("confirmed", "new-entry") and c.replacement is not None:
        raise PrintedCheckError(f"{where}: outcome {c.outcome!r} must not have 'replacement'")
    if c.outcome == "added" and c.replacement is None:
        raise PrintedCheckError(f"{where}: outcome 'added' needs 'replacement'")
    if (c.remaining is not None) != (c.settle_with is not None):
        need = "needs" if c.remaining is not None else "must not have"
        raise PrintedCheckError(
            f"{where}: an uncertainty that remains {need} 'settle_with'"
            if c.remaining is not None
            else f"{where}: a cleared uncertainty must not have 'settle_with'"
        )
    if c.replacement is not None and c.replacement == c.uncertainty:
        raise PrintedCheckError(f"{where}: 'replacement' repeats 'uncertainty'")


def validate_checks(data: Any) -> PrintedChecks:
    """Validate raw printed-checks data."""
    keys = {"schema", "description", "volumes", "checks"}
    data = _obj(data, "printed checks", keys, keys)
    if data["schema"] != SCHEMA:
        raise PrintedCheckError(f"schema must be {SCHEMA!r}, got {data['schema']!r}")
    if not isinstance(data["volumes"], list) or not data["volumes"]:
        raise PrintedCheckError("volumes must be a non-empty array")
    volumes: dict[str, Volume] = {}
    vkeys = {"id", "citation", "url", "encoding", "sha256", "excerpt"}
    for i, raw in enumerate(data["volumes"]):
        w = f"volumes[{i}]"
        raw = _obj(raw, w, vkeys, vkeys)
        vid = _str(raw, "id", w)
        if vid in volumes:
            raise PrintedCheckError(f"{w}: duplicate volume id {vid!r}")
        sha = _str(raw, "sha256", w)
        if not re.fullmatch(r"[0-9a-f]{64}", sha):
            raise PrintedCheckError(f"{w}.sha256 must be 64 lowercase hex digits")
        url = _str(raw, "url", w)
        if not url.startswith("https://"):
            raise PrintedCheckError(f"{w}.url must be an https URL")
        enc = _str(raw, "encoding", w)
        if enc not in ("utf-8", "iso-8859-1"):
            raise PrintedCheckError(f"{w}.encoding must be 'utf-8' or 'iso-8859-1'")
        excerpt = _str(raw, "excerpt", w)
        if excerpt != f"{EXCERPT_DIR.as_posix()}/{vid}.txt":
            raise PrintedCheckError(f"{w}.excerpt must be {EXCERPT_DIR.as_posix()}/{vid}.txt")
        volumes[vid] = Volume(vid, _str(raw, "citation", w), url, enc, sha, excerpt)
    if not isinstance(data["checks"], list) or not data["checks"]:
        raise PrintedCheckError("checks must be a non-empty array")
    checks = tuple(_check(c, f"checks[{i}]", volumes) for i, c in enumerate(data["checks"]))
    seen: set[tuple[str, str | None]] = set()
    for c in checks:
        key = (c.target, c.uncertainty or c.replacement)
        if key in seen:
            raise PrintedCheckError(f"duplicate check of {c.target}: {key[1]!r}")
        seen.add(key)
    used = {e.volume for _, e in PrintedChecks(volumes, checks).evidence()}
    unused = sorted(set(volumes) - used)
    if unused:
        raise PrintedCheckError(f"volumes never quoted: {unused}")
    return PrintedChecks(volumes, checks)


def load_checks(path: Path | str | None = None) -> PrintedChecks:
    """Load and validate the printed checks (packaged by default)."""
    if path is None:
        raw = resources.files("chaucer").joinpath("data/printed_checks.json").read_text("utf-8")
    else:
        raw = Path(path).read_text("utf-8")
    return validate_checks(json.loads(raw))


def load_data_file(name: str) -> Any:
    """The raw packaged ``tale_orders`` or ``sources_analogues`` JSON."""
    if name not in DATA_FILES:
        raise PrintedCheckError(f"unknown data file {name!r}")
    return json.loads(resources.files("chaucer").joinpath(f"data/{name}.json").read_text("utf-8"))


# ---------------------------------------------------------------------------
# Quotations
# ---------------------------------------------------------------------------


def squash(text: str) -> str:
    """Whitespace runs (line breaks included) as single spaces."""
    return " ".join(text.split())


def decode_pinned(raw: bytes, volume: Volume) -> dict[int, str]:
    """The pinned file's lines, numbered from 1, after checking its SHA-256."""
    digest = hashlib.sha256(raw).hexdigest()
    if digest != volume.sha256:
        raise PrintedCheckError(
            f"{volume.id}: sha256 {digest} does not match the pinned {volume.sha256}"
        )
    rows = raw.decode(volume.encoding).replace("\r\n", "\n").split("\n")
    return {i: row for i, row in enumerate(rows, 1)}


def check_quotes(checks: PrintedChecks, texts: Mapping[str, Mapping[int, str]]) -> list[str]:
    """Problems with the quotations: a line missing, or a quote not on its stated lines."""
    problems = []
    for c, e in checks.evidence():
        lines = texts.get(e.volume)
        if lines is None:
            problems.append(f"{c.target}: no text for volume {e.volume}")
            continue
        rows = [lines.get(n) for n in range(e.first, e.last + 1)]
        if any(r is None for r in rows):
            problems.append(f"{c.target}: {e.volume} lines {e.first}-{e.last} are not available")
            continue
        if squash(e.quote) not in squash(" ".join(rows)):  # type: ignore[arg-type]
            problems.append(
                f"{c.target}: quote not on {e.volume} lines {e.first}-{e.last}: {e.quote!r}"
            )
    return problems


def excerpt_lines(
    checks: PrintedChecks, volume_id: str, lines: Mapping[int, str]
) -> dict[int, str]:
    """The lines of one pinned file that the evidence quotes."""
    wanted = sorted(
        {
            n
            for _, e in checks.evidence()
            if e.volume == volume_id
            for n in range(e.first, e.last + 1)
        }
    )
    return {n: lines[n] for n in wanted if n in lines}


def format_excerpt(volume: Volume, lines: Mapping[int, str]) -> str:
    """The committed excerpt file: header, then ``<line>\\t<text>`` rows."""
    out = [
        f"# volume: {volume.id}",
        f"# url: {volume.url}",
        f"# sha256: {volume.sha256}",
        f"# encoding: {volume.encoding}",
        "# The lines of the pinned file that chaucer/data/printed_checks.json quotes, numbered as",
        "# in that file. Rebuild with scripts/check_printed_sources.py --write.",
    ]
    out += [f"{n}\t{text}" for n, text in sorted(lines.items())]
    return "\n".join(out) + "\n"


def parse_excerpt(text: str) -> tuple[dict[str, str], dict[int, str]]:
    """The header fields and numbered lines of an excerpt file."""
    header: dict[str, str] = {}
    lines: dict[int, str] = {}
    for i, row in enumerate(text.split("\n"), 1):
        if not row:
            continue
        if row.startswith("# "):
            key, sep, value = row[2:].partition(": ")
            if sep and key in ("volume", "url", "sha256", "encoding"):
                header[key] = value
            continue
        num, sep, body = row.partition("\t")
        if not sep or not num.isdigit():
            raise PrintedCheckError(f"excerpt row {i} is not '<line>\\t<text>'")
        lines[int(num)] = body
    return header, lines


def check_excerpts(checks: PrintedChecks, root: Path | str) -> list[str]:
    """Problems with the committed excerpts: a header that disagrees with the volume, or a quote
    not on its lines."""
    problems = []
    texts: dict[str, dict[int, str]] = {}
    for vol in checks.volumes.values():
        path = Path(root) / vol.excerpt
        if not path.is_file():
            problems.append(f"{vol.id}: excerpt {vol.excerpt} is missing")
            continue
        header, lines = parse_excerpt(path.read_text("utf-8"))
        for key, want in (("volume", vol.id), ("url", vol.url), ("sha256", vol.sha256)):
            if header.get(key) != want:
                problems.append(f"{vol.id}: excerpt header {key} is {header.get(key)!r}")
        needed = {
            n
            for _, e in checks.evidence()
            if e.volume == vol.id
            for n in range(e.first, e.last + 1)
        }
        if set(lines) != needed:
            problems.append(f"{vol.id}: excerpt lines differ from the lines the evidence quotes")
        texts[vol.id] = lines
    return problems + check_quotes(checks, texts)


# ---------------------------------------------------------------------------
# Agreement with the data files
# ---------------------------------------------------------------------------


def _resolve(target: str, orders_raw: Any, sources_raw: Any) -> dict[str, Any] | None:
    """The object a target names in the raw data, or None."""
    m = _TARGET.match(target)
    if not m:
        return None
    if m["okind"]:
        items = orders_raw.get(m["okind"], [])
        return next((o for o in items if o.get("id") == m["oid"]), None)
    tale = sources_raw.get("tales", {}).get(m["tale"])
    if tale is None:
        return None
    if m["note"] is not None:
        notes = tale.get("notes", [])
        i = int(m["note"])
        return notes[i] if i < len(notes) else None
    return next((e for e in tale.get("entries", []) if e.get("id") == m["entry"]), None)


def recorded_uncertainties(orders_raw: Any, sources_raw: Any) -> list[tuple[str, str]]:
    """Every (target, uncertainty) recorded in the orders, their sources, and the entries and
    notes of the sources-and-analogues data."""
    out = []
    for kind in ("sources", "orders"):
        for o in orders_raw.get(kind, []):
            out += [(f"tale_orders:{kind}.{o['id']}", u) for u in o.get("uncertain", [])]
    for tid, tale in sources_raw.get("tales", {}).items():
        for i, n in enumerate(tale.get("notes", [])):
            out += [
                (f"sources_analogues:tales.{tid}.notes[{i}]", u) for u in n.get("uncertain", [])
            ]
        for e in tale.get("entries", []):
            out += [(f"sources_analogues:tales.{tid}.{e['id']}", u) for u in e.get("uncertain", [])]
    return out


def check_targets(checks: PrintedChecks, orders_raw: Any, sources_raw: Any) -> list[str]:
    """Problems where the data files disagree with an outcome, or an uncertainty is unchecked."""
    problems = []
    for c in checks.checks:
        obj = _resolve(c.target, orders_raw, sources_raw)
        if obj is None:
            problems.append(f"{c.target}: no such order, source, entry or note")
            continue
        recorded = obj.get("uncertain", [])
        if c.uncertainty is not None and c.uncertainty != c.remaining and c.uncertainty in recorded:
            problems.append(f"{c.target}: {c.outcome} uncertainty is still recorded")
        if c.remaining is not None and c.remaining not in recorded:
            problems.append(f"{c.target}: {c.outcome} uncertainty is not recorded")
    covered = {(c.target, c.remaining) for c in checks.checks if c.remaining is not None}
    for target, u in recorded_uncertainties(orders_raw, sources_raw):
        if (target, u) not in covered:
            problems.append(f"{target}: uncertainty not checked against a printed volume: {u!r}")
    return problems


def check_packaged(root: Path | str) -> tuple[PrintedChecks, list[str]]:
    """Run every offline check on the packaged data and the committed excerpts."""
    checks = load_checks()
    problems = check_excerpts(checks, root) + check_targets(
        checks, load_data_file("tale_orders"), load_data_file("sources_analogues")
    )
    return checks, problems


def summary(checks: PrintedChecks) -> dict[str, Any]:
    """Counts of checks by outcome and by data file, and of quotations."""
    by_outcome = Counter(c.outcome for c in checks.checks)
    by_file = Counter(c.target.split(":", 1)[0] for c in checks.checks)
    return {
        "checks": len(checks.checks),
        "outcomes": {o: by_outcome.get(o, 0) for o in OUTCOMES},
        "by_file": {f: by_file.get(f, 0) for f in DATA_FILES},
        "quotations": sum(1 for _ in checks.evidence()),
        "volumes": len(checks.volumes),
    }
