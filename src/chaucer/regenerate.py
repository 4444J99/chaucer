"""Regenerate every committed generated artefact, in dependency order.

Every file under ``corpus/`` and ``docs/`` that a test compares to a fresh render is listed here,
with the ``chaucer`` command that rebuilds it and the test that compares it. ``run`` builds them
all in a scratch copy of the repository (``corpus/``, ``docs/`` and ``src/``) by running those
commands in order (each step in a fresh interpreter importing the copy's ``src/``, after the
outputs the steps own have been deleted from the copy, so the copy's code and data rebuild them
and a retired file is reported stale), then compares the copy with the repository: ``check``
reports the files that would change, appear or disappear, and ``apply`` writes them. The
repository is touched only by ``apply`` and only after every command has succeeded, so a failing
command leaves it as it was.

The order matters because later artefacts are built from earlier ones: the scansion reports feed
the report pages, the metrical profile, the course and the status page; the glossary feeds the
unglossed list; the reconstruction folders feed the scoreboard and the status page.
"""

from __future__ import annotations

import contextlib
import filecmp
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

from . import reader as reader_mod
from ._legacy_artifacts import DATES as HISTORICAL_DATES

TALES = list(reader_mod.STEMS)  # the 25 Canterbury Tales texts, in reader order
OTHERS = list(reader_mod.OTHER_STEMS)  # Troilus Book I and the short poems
DAILY_DIR = "corpus/reconstructions/daily"
FULL_TALES_DATA = "src/chaucer/data/full_tales.json"

# Committed files under corpus/ and docs/ that are inputs, not generated: the extracted texts,
# the printed-volume excerpts (scripts/check_printed_sources.py --write needs the network) and the
# hand-written notes. Every other committed file there must be an artefact below.
SOURCE_PATTERNS = (
    "corpus/chaucer_*_skeat.txt",
    "corpus/printed/*.txt",  # excerpts of pinned volumes, rebuilt from the network by a script
    "docs/metrical-profile-methods.md",
    "docs/validation-methods.md",
    "docs/RELEASING.md",
)

# What the scratch copy holds: everything a command reads relative to the repository root.
COPIED = ("corpus", "docs", "src")


class RegenerateError(Exception):
    """A regeneration command failed."""


@dataclass(frozen=True)
class Step:
    """One kind of artefact: the commands that rebuild it, what they write, and its test."""

    name: str
    shown: str  # the command as a person would type it (one text standing for all)
    commands: tuple[tuple[str, ...], ...]
    outputs: tuple[str, ...]  # files or directories (trailing /) the commands write
    tests: tuple[str, ...]  # the tests that compare the committed files to a fresh render
    written: str = ""  # how the table names the outputs, when listing them all would not fit


@dataclass
class Result:
    """What a run found: files that differ from the repository, by kind."""

    changed: list[str] = field(default_factory=list)
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not (self.changed or self.added or self.removed)

    def lines(self) -> list[str]:
        out = [f"changed {p}" for p in self.changed]
        out += [f"new     {p}" for p in self.added]
        out += [f"stale   {p}" for p in self.removed]
        return sorted(out, key=lambda s: s[8:])


def _daily_dates(root: Path) -> list[str]:
    base = root / DAILY_DIR
    if not base.is_dir():
        return []
    return sorted(p.name for p in base.iterdir() if p.is_dir())


def _full_tales(root: Path) -> list[str]:
    data = json.loads((root / FULL_TALES_DATA).read_text("utf-8"))
    return [t["id"] for t in data["tales"]]


def steps(root: Path | str = ".") -> list[Step]:
    """Every regeneration step for the repository at ``root``, in the order to run them.

    The daily folders are those already committed (each is rebuilt for its own date) and the
    full-length tales are those in ``src/chaucer/data/full_tales.json``.
    """
    root = Path(root)
    has_historical_replay = (root / "src/chaucer/_legacy_artifacts.py").is_file()

    def c(stem: str, suffix: str = ".txt") -> str:
        return f"corpus/{stem}{suffix}"

    tales_paths = tuple(c(s) for s in TALES)
    other_paths = tuple(c(s) for s in OTHERS)
    out = [
        Step(
            "Scansion reports (27 texts)",
            "chaucer ingest-corpus corpus/<stem>.txt -o corpus/<stem>.report.json",
            tuple(("ingest-corpus", c(s), "-o", c(s, ".report.json")) for s in TALES + OTHERS),
            tuple(c(s, ".report.json") for s in TALES + OTHERS),
            (
                "tests/test_group_a_corpora.py::test_committed_report_is_current_and_carries_the_sha256",
                "tests/test_troilus_short.py::test_committed_reports_match_a_fresh_ingest",
            ),
            "`corpus/<stem>.report.json` for each of the 27 texts",
        ),
        Step(
            "Lexicon triage (25 Tales texts)",
            "chaucer triage-corpus corpus/<stem>.txt -o corpus/<stem>.triage.json",
            tuple(("triage-corpus", c(s), "-o", c(s, ".triage.json")) for s in TALES),
            tuple(c(s, ".triage.json") for s in TALES),
            ("tests/test_group_a_corpora.py::test_committed_triage_is_current",),
            "`corpus/<stem>.triage.json` for each of the 25 Tales texts",
        ),
        Step(
            "Report pages (25 Tales texts)",
            "chaucer render-report corpus/<stem>.report.json -o corpus/<stem>.report.html",
            tuple(
                ("render-report", c(s, ".report.json"), "-o", c(s, ".report.html")) for s in TALES
            ),
            tuple(c(s, ".report.html") for s in TALES),
            ("tests/test_group_a_corpora.py::test_committed_report_page_is_current",),
            "`corpus/<stem>.report.html` for each of the 25 Tales texts",
        ),
        Step(
            "Practice sheets (25 Tales texts, first 12 lines)",
            "chaucer practice-sheet corpus/<stem>.txt -o corpus/<stem>.practice.html",
            tuple(("practice-sheet", c(s), "-o", c(s, ".practice.html")) for s in TALES),
            tuple(c(s, ".practice.html") for s in TALES),
            ("tests/test_group_a_corpora.py::test_committed_practice_sheet_is_current",),
            "`corpus/<stem>.practice.html` for each of the 25 Tales texts",
        ),
        Step(
            "Hengwrt / Ellesmere collation",
            "chaucer collate --format json -o corpus/collation/gp_hengwrt_ellesmere.json; "
            "chaucer collate -o corpus/collation/gp_hengwrt_ellesmere.txt",
            (
                ("collate", "--format", "json", "-o", "corpus/collation/gp_hengwrt_ellesmere.json"),
                ("collate", "-o", "corpus/collation/gp_hengwrt_ellesmere.txt"),
            ),
            ("corpus/collation/",),
            ("tests/test_collation.py::test_output_is_deterministic_and_committed",),
        ),
        Step(
            "Rhyme index (Tales; Troilus and the short poems)",
            "chaucer rhyme-index -o corpus/rhyme; chaucer rhyme-index corpus/chaucer_tc1_skeat.txt "
            "corpus/chaucer_short_skeat.txt -o corpus/other/rhyme",
            (
                ("rhyme-index", *tales_paths, "-o", "corpus/rhyme"),
                ("rhyme-index", *other_paths, "-o", "corpus/other/rhyme"),
            ),
            ("corpus/rhyme/", "corpus/other/rhyme/"),
            (
                "tests/test_rhyme.py::test_committed_files_equal_a_fresh_build",
                "tests/test_troilus_short.py::test_committed_rhyme_index_and_glossary_match_a_fresh_build",
            ),
        ),
        Step(
            "Glossary (Tales; Troilus and the short poems)",
            "chaucer glossary -o corpus/glossary; chaucer glossary corpus/chaucer_tc1_skeat.txt "
            "corpus/chaucer_short_skeat.txt -o corpus/other/glossary",
            (
                ("glossary", *tales_paths, "-o", "corpus/glossary"),
                ("glossary", *other_paths, "-o", "corpus/other/glossary"),
            ),
            (
                "corpus/glossary/glossary.json",
                *(f"corpus/glossary/{reader_mod.STEMS[s]}.html" for s in TALES),
                "corpus/other/glossary/",
            ),
            (
                "tests/test_glossary.py::test_committed_glossary_files_match_a_fresh_build",
                "tests/test_troilus_short.py::test_committed_rhyme_index_and_glossary_match_a_fresh_build",
            ),
            "`corpus/glossary/glossary.json`, `corpus/glossary/<text>.html`<br>"
            "`corpus/other/glossary/`",
        ),
        Step(
            "Unglossed prose forms",
            "chaucer consistency --write-unglossed",
            (("consistency", "--write-unglossed"),),
            ("corpus/glossary/unglossed.json",),
            ("tests/test_consistency.py::test_unglossed_list_is_committed_current_and_only_prose",),
        ),
        Step(
            "Reader pages (with the General Prologue variants view)",
            "chaucer read-aloud corpus/chaucer_{gp,knt,...,pars}_skeat.txt -o corpus/reader",
            (("read-aloud", *tales_paths, "-o", "corpus/reader"),),
            ("corpus/reader/",),
            (
                "tests/test_reader.py::test_committed_pages_match_a_fresh_build",
                "tests/test_collation.py::test_committed_variants_page_matches_a_fresh_build",
            ),
        ),
        Step(
            "Pronunciation (IPA)",
            "chaucer pronounce",
            (("pronounce", *tales_paths, "-o", "corpus/ipa"),),
            ("corpus/ipa/",),
            ("tests/test_pronunciation.py::test_committed_files_match_a_fresh_build",),
        ),
        Step(
            "Pronunciation (IPA) for Troilus and the short poems",
            "chaucer pronounce corpus/chaucer_tc1_skeat.txt corpus/chaucer_short_skeat.txt "
            "-o corpus/other/ipa",
            (("pronounce", *other_paths, "-o", "corpus/other/ipa"),),
            ("corpus/other/ipa/",),
            ("tests/test_troilus_short.py::test_committed_ipa_files_match_a_fresh_build",),
        ),
        Step(
            "Vocabulary study lists",
            "chaucer vocabulary",
            (("vocabulary", *tales_paths, "-o", "corpus/vocabulary"),),
            ("corpus/vocabulary/",),
            ("tests/test_vocabulary.py::test_committed_files_match_a_fresh_build",),
        ),
        Step(
            "Vocabulary study lists for Troilus and the short poems (after the Tales)",
            "chaucer vocabulary corpus/chaucer_tc1_skeat.txt corpus/chaucer_short_skeat.txt "
            "-o corpus/other/vocabulary",
            (("vocabulary", *other_paths, "-o", "corpus/other/vocabulary"),),
            ("corpus/other/vocabulary/",),
            ("tests/test_troilus_short.py::test_committed_vocabulary_files_match_a_fresh_build",),
        ),
        Step(
            "Metrical profile",
            "chaucer metrical-profile",
            (("metrical-profile", *tales_paths, "-o", "corpus/metre"),),
            ("corpus/metre/",),
            ("tests/test_metrics.py::test_committed_files_equal_a_fresh_build",),
        ),
        Step(
            "Metrical profile by form",
            "chaucer compare-forms",
            (("compare-forms", *tales_paths, *other_paths, "-o", "corpus/forms"),),
            ("corpus/forms/",),
            ("tests/test_troilus_short.py::test_committed_forms_files_match_a_fresh_build",),
        ),
        Step(
            "Reading courses (General Prologue; Knight's Tale; Miller's, Reeve's and Cook's "
            "Prologues and Tales)",
            "chaucer course; chaucer course --text knt; chaucer course --text mil; "
            "chaucer course --text rv; chaucer course --text ck",
            (
                ("course",),
                ("course", "--text", "knt"),
                ("course", "--text", "mil"),
                ("course", "--text", "rv"),
                ("course", "--text", "ck"),
            ),
            ("corpus/course/",),
            (
                "tests/test_course.py::test_committed_course_matches_a_fresh_build",
                "tests/test_course.py::test_knt_committed_course_matches_a_fresh_build",
                "tests/test_course.py::test_mil_committed_course_matches_a_fresh_build",
                "tests/test_course.py::test_rv_committed_course_matches_a_fresh_build",
                "tests/test_course.py::test_ck_committed_course_matches_a_fresh_build",
            ),
        ),
        Step(
            "Tale-order comparison and filters pages",
            "chaucer compare-orders --format html -o corpus/canterbury_tale_orders.html; "
            "chaucer tale-order --format html -o corpus/tale_order_filters.html",
            (
                ("compare-orders", "--format", "html", "-o", "corpus/canterbury_tale_orders.html"),
                ("tale-order", "--format", "html", "-o", "corpus/tale_order_filters.html"),
            ),
            ("corpus/canterbury_tale_orders.html", "corpus/tale_order_filters.html"),
            (
                "tests/test_orders.py::test_html_is_self_contained_escaped_and_committed_page_matches",
                "tests/test_order_filters.py::test_html_is_self_contained_and_committed_page_matches",
            ),
        ),
        Step(
            "Apparatus pages (GP.49, GP.60, GP.179 and GP.252b/c)",
            "chaucer apparatus --entry gp-252b-c-friar-ferme --format html -o "
            "corpus/chaucer_apparatus_gp252.html; chaucer apparatus --entry "
            "gp-60-aryve-armee --format html -o "
            "corpus/chaucer_apparatus_gp-60-aryve-armee.html; chaucer apparatus --entry "
            "gp-49-as-in-hethenesse --format html -o "
            "corpus/chaucer_apparatus_gp-49-as-in-hethenesse.html; chaucer apparatus --entry "
            "gp-179-cloisterlees-recchelees --format html -o "
            "corpus/chaucer_apparatus_gp-179-cloisterlees-recchelees.html",
            (
                (
                    "apparatus",
                    "--entry",
                    "gp-252b-c-friar-ferme",
                    "--format",
                    "html",
                    "-o",
                    "corpus/chaucer_apparatus_gp252.html",
                ),
                (
                    "apparatus",
                    "--entry",
                    "gp-60-aryve-armee",
                    "--format",
                    "html",
                    "-o",
                    "corpus/chaucer_apparatus_gp-60-aryve-armee.html",
                ),
                (
                    "apparatus",
                    "--entry",
                    "gp-49-as-in-hethenesse",
                    "--format",
                    "html",
                    "-o",
                    "corpus/chaucer_apparatus_gp-49-as-in-hethenesse.html",
                ),
                (
                    "apparatus",
                    "--entry",
                    "gp-179-cloisterlees-recchelees",
                    "--format",
                    "html",
                    "-o",
                    "corpus/chaucer_apparatus_gp-179-cloisterlees-recchelees.html",
                ),
            ),
            (
                "corpus/chaucer_apparatus_gp252.html",
                "corpus/chaucer_apparatus_gp-60-aryve-armee.html",
                "corpus/chaucer_apparatus_gp-49-as-in-hethenesse.html",
                "corpus/chaucer_apparatus_gp-179-cloisterlees-recchelees.html",
            ),
            (
                "tests/test_apparatus.py::test_committed_page_matches_fresh_render",
                "tests/test_apparatus.py::test_gp179_entry_matches_the_corpus_the_variants_unit_and_the_transcriptions",
            ),
        ),
        Step(
            "Missing-tales ledger",
            "chaucer reconstruct-plan --format html -o corpus/missing_tales_ledger.html",
            (("reconstruct-plan", "--format", "html", "-o", "corpus/missing_tales_ledger.html"),),
            ("corpus/missing_tales_ledger.html",),
            ("tests/test_reconstruct.py::test_committed_page_matches_fresh_render",),
        ),
        Step(
            "Reconstruction sample (Plowman, outbound slot)",
            "historical replay of the committed Plowman sample",
            (("_historical-plowman",),)
            if has_historical_replay
            else (
                (
                    "reconstruct-tale",
                    "--pilgrim",
                    "plowman",
                    "-o",
                    "corpus/reconstructions/plowman.outbound-1.txt",
                ),
                (
                    "reconstruct-tale",
                    "--pilgrim",
                    "plowman",
                    "--format",
                    "json",
                    "-o",
                    "corpus/reconstructions/plowman.outbound-1.json",
                ),
            ),
            (
                "corpus/reconstructions/plowman.outbound-1.txt",
                "corpus/reconstructions/plowman.outbound-1.json",
            ),
            (
                "tests/test_compose.py::test_the_draft_is_deterministic_and_the_committed_sample_matches",
            ),
        ),
        Step(
            "Daily reconstruction folders (each committed date)",
            "historical replay of committed dates; "
            "chaucer reconstruct --daily --date <YYYY-MM-DD> for new dates",
            tuple(
                ("_historical-daily", d)
                if has_historical_replay and d in HISTORICAL_DATES
                else ("reconstruct", "--daily", "--date", d)
                for d in _daily_dates(root)
            ),
            (f"{DAILY_DIR}/",),
            ("tests/test_daily.py::test_committed_sample_folder_equals_a_fresh_run",),
        ),
        Step(
            "Full-length reconstructions (each tale in full_tales.json)",
            "chaucer reconstruct-full --tale <tale id>",
            tuple(("reconstruct-full", "--tale", t) for t in _full_tales(root)),
            ("corpus/reconstructions/full/",),
            (
                "tests/test_fulltale.py::test_committed_folder_equals_a_fresh_build",
                "tests/test_fulltale.py::test_new_tale_folder_equals_a_fresh_build",
            ),
        ),
        Step(
            "Reconstruction scoreboard",
            "chaucer scoreboard -o docs/RECONSTRUCTION_SCOREBOARD.md",
            (("scoreboard", "-o", "docs/RECONSTRUCTION_SCOREBOARD.md"),),
            ("docs/RECONSTRUCTION_SCOREBOARD.md",),
            ("tests/test_scoreboard.py::test_committed_page_equals_a_fresh_render",),
        ),
        Step(
            "Project status page",
            "chaucer status -o docs/STATUS.md",
            (("status", "-o", "docs/STATUS.md"),),
            ("docs/STATUS.md",),
            ("tests/test_status.py::test_committed_page_matches_a_fresh_render",),
        ),
    ]
    return out


def _files_under(root: Path, rel: str) -> set[str]:
    """The files ``rel`` names under ``root``: itself, or every file below a directory."""
    path = root / rel
    if rel.endswith("/"):
        if not path.is_dir():
            return set()
        return {p.relative_to(root).as_posix() for p in path.rglob("*") if p.is_file()}
    return {rel} if path.is_file() else set()


def artefacts(root: Path | str, step_list: list[Step]) -> set[str]:
    """Every file the steps own that exists under ``root``."""
    root = Path(root)
    return {f for s in step_list for rel in s.outputs for f in _files_under(root, rel)}


@contextlib.contextmanager
def _cwd(path: Path) -> Iterator[None]:
    before = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(before)


# Run in a fresh interpreter by _run_commands: each argv in turn through the command line of the
# package on its sys.path, stopping at the first that fails with a line naming it on stderr.
_RUNNER = """
import contextlib, io, json, sys
from chaucer.cli import main
for argv in json.loads(sys.argv[1]):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            if argv[0] == "_historical-plowman":
                from chaucer import _legacy_artifacts
                _legacy_artifacts.write_plowman()
                code = 0
            elif argv[0] == "_historical-daily":
                from chaucer import _legacy_artifacts
                _legacy_artifacts.write_daily(argv[1])
                code = 0
            else:
                code = main(list(argv))
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else 2
    if code != 0:
        detail = (err.getvalue() or out.getvalue()).strip().splitlines()[-5:]
        sys.stderr.write(f"chaucer {' '.join(argv)} exited {code}: " + " | ".join(detail) + "\\n")
        sys.exit(1)
"""


def _run_commands(commands: tuple[tuple[str, ...], ...], tree: Path | None = None) -> None:
    """Run each ``chaucer`` command in order in one fresh interpreter whose package is
    ``tree``'s ``src/`` copy (default: the current directory's), from the current directory,
    so the code and packaged data used are those of the repository being regenerated, not the
    caller's."""
    if not commands:
        return
    src = (Path(tree) if tree is not None else Path.cwd()).resolve() / "src"
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(src), *filter(None, [env.get("PYTHONPATH")])])
    env["PYTHONDONTWRITEBYTECODE"] = "1"  # no __pycache__ in the scratch tree
    done = subprocess.run(
        [sys.executable, "-c", _RUNNER, json.dumps([list(a) for a in commands])],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        check=False,
    )
    if done.returncode != 0:
        lines = (done.stderr or done.stdout).strip().splitlines()
        named = [ln for ln in lines if ln.startswith("chaucer ")]
        raise RegenerateError(named[-1] if named else " | ".join(lines[-5:]))


def _run_command(argv: tuple[str, ...], tree: Path | None = None) -> None:
    """Run one ``chaucer`` command as :func:`_run_commands` does."""
    _run_commands((argv,), tree)


def _clear_outputs(scratch: Path, step_list: list[Step]) -> None:
    """Delete every output the steps own from ``scratch`` (so a retired file is not carried
    over and reported current) and create the directories they write into."""
    for step in step_list:
        for rel in step.outputs:
            path = scratch / rel
            if rel.endswith("/"):
                if path.is_dir():
                    shutil.rmtree(path)
                path.mkdir(parents=True, exist_ok=True)
            else:
                path.unlink(missing_ok=True)
                path.parent.mkdir(parents=True, exist_ok=True)


def build(
    root: Path | str,
    scratch: Path,
    progress: Callable[[str], None] | None = None,
) -> list[Step]:
    """Copy the repository's inputs to ``scratch`` and run every step there, in order."""
    root = Path(root).resolve()
    for name in COPIED:
        shutil.copytree(root / name, scratch / name, ignore=shutil.ignore_patterns("__pycache__"))
    step_list = steps(scratch)  # first: the daily dates are read from the copied folders
    _clear_outputs(scratch, step_list)
    with _cwd(scratch):
        for step in step_list:
            if progress:
                progress(step.name)
            _run_commands(step.commands, scratch)
    return step_list


def compare(root: Path | str, scratch: Path, step_list: list[Step]) -> Result:
    """The artefacts that differ between the repository and the rebuilt copy."""
    root = Path(root)
    # filecmp caches results by size and mtime; a file rewritten within the same mtime tick
    # (as apply() does) would otherwise keep its stale "differs" answer.
    filecmp.clear_cache()
    have, fresh = artefacts(root, step_list), artefacts(scratch, step_list)
    result = Result()
    for rel in sorted(have & fresh):
        if not filecmp.cmp(root / rel, scratch / rel, shallow=False):
            result.changed.append(rel)
    result.added = sorted(fresh - have)
    result.removed = sorted(have - fresh)
    return result


def apply(root: Path | str, scratch: Path, result: Result) -> None:
    """Write the rebuilt artefacts into the repository and delete the stale ones."""
    root = Path(root)
    for rel in result.changed + result.added:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(scratch / rel, root / rel)
    for rel in result.removed:
        (root / rel).unlink()


def run(
    root: Path | str = ".",
    write: bool = True,
    progress: Callable[[str], None] | None = None,
) -> Result:
    """Rebuild every artefact; with ``write``, bring the repository up to date."""
    with tempfile.TemporaryDirectory(prefix="chaucer-regenerate-") as tmp:
        scratch = Path(tmp)
        step_list = build(root, scratch, progress)
        result = compare(root, scratch, step_list)
        if write:
            apply(root, scratch, result)
    return result


def render_table(step_list: list[Step]) -> str:
    """The Markdown table of every artefact, its command and its test (as in CLAUDE.md)."""
    rows = [
        "| # | Artefact | Written to | Rebuilt by | Compared by |",
        "|---|----------|------------|------------|-------------|",
    ]
    for n, s in enumerate(step_list, 1):
        written = s.written or "<br>".join(f"`{o}`" for o in s.outputs)
        tests = "<br>".join(f"`{t}`" for t in s.tests)
        rows.append(f"| {n} | {s.name} | {written} | `{s.shown}` | {tests} |")
    return "\n".join(rows) + "\n"
