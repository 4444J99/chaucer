"""Reproduce only the artifacts committed before the source-fidelity gate.

These files are historical records, not evidence of faithful composition. New daily runs
always use the live composer. This private replay has an explicit date and slot allowlist.
"""

from __future__ import annotations

import datetime as dt
import hashlib
from pathlib import Path

from . import _legacy_compose as compose
from . import _legacy_daily as daily
from . import orders, reconstruct
from .corpus import parse_corpus

DATES = frozenset(f"2026-12-{day:02d}" for day in range(1, 12))


def _inputs():
    catalogue = orders.load_catalogue()
    data = reconstruct.load_data(catalogue)
    comp = compose.load_composition(catalogue, data)
    ledger = reconstruct.build_ledger(catalogue, data)
    corpus = Path("corpus/chaucer_gp_skeat.txt")
    raw = corpus.read_bytes()
    lines = parse_corpus(raw, corpus.stem)
    return catalogue, data, comp, ledger, corpus, raw, lines


def daily_files(date: str) -> dict[str, str]:
    """Rebuild one of the eleven previously committed daily folders."""
    if date not in DATES:
        raise ValueError(f"not a recorded historical daily artifact: {date}")
    catalogue, data, comp, ledger, corpus, raw, lines = _inputs()
    return daily.daily_run(
        catalogue,
        data,
        comp,
        ledger,
        lines,
        dt.date.fromisoformat(date),
        corpus.name,
        hashlib.sha256(raw).hexdigest(),
        texts=compose.load_texts(corpus.parent, compose.tale_texts(comp)),
    )


def plowman() -> dict:
    """Rebuild the previously committed Plowman sample."""
    catalogue, data, comp, ledger, _, _, lines = _inputs()
    return compose.reconstruct_tale(catalogue, data, comp, ledger, lines, "plowman")


def write_daily(date: str) -> None:
    files = daily_files(date)
    folder = Path("corpus/reconstructions/daily") / date
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (folder / name).write_text(content, "utf-8")


def write_plowman() -> None:
    result = plowman()
    root = Path("corpus/reconstructions")
    (root / "plowman.outbound-1.txt").write_text(result["file"], "utf-8")
    (root / "plowman.outbound-1.json").write_text(reconstruct.dumps(result), "utf-8")
