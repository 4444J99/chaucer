"""Check every quotation in ``src/chaucer/data/printed_checks.json`` against the pinned files.

Usage::

    python scripts/check_printed_sources.py DIR [--write]

``DIR`` holds the pinned files, each named after its URL's last path segment (``45027-8.txt``,
``22120-8.txt``, ``43016-8.txt``, ``temporarypreface00furnrich_djvu.txt``,
``englishworksjoh02macagoog_djvu.txt``, and the glossary volume of
``src/chaucer/data/glossary_sources.json``, ``completeworksofg06chauuoft_djvu.txt``), exactly as
downloaded from the URLs in the data files. Each file's SHA-256 must match the pinned value.
Every quotation must occur (whitespace squashed) on the lines of the pinned file its evidence
names, and every committed excerpt in ``corpus/printed/`` must equal the excerpt rebuilt from the
pinned file; ``--write`` rewrites the excerpts instead of comparing them. The data files must
agree with every outcome, and every recorded uncertainty must be checked. For the glossary
volume, every citation in the glossary seed's source column must name a headword printed on its
line, in its section, on the pages the running heads give, and the listed pages must be exactly
the known pages the citations need.
Exits 1 on any problem.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chaucer import glossary, printed  # noqa: E402
from chaucer import glossary_source as gsource  # noqa: E402


def main(argv: list[str]) -> int:
    args = [a for a in argv if a != "--write"]
    write = len(args) != len(argv)
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    folder = Path(args[0])
    checks = printed.load_checks()
    problems: list[str] = []
    texts: dict[str, dict[int, str]] = {}
    for vol in checks.volumes.values():
        path = folder / vol.url.rsplit("/", 1)[-1]
        try:
            texts[vol.id] = printed.decode_pinned(path.read_bytes(), vol)
        except (OSError, printed.PrintedCheckError) as exc:
            problems.append(f"{vol.id}: {exc}")
            continue
        excerpt = printed.format_excerpt(vol, printed.excerpt_lines(checks, vol.id, texts[vol.id]))
        target = ROOT / vol.excerpt
        if write:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(excerpt, "utf-8")
        elif not target.is_file() or target.read_text("utf-8") != excerpt:
            problems.append(f"{vol.id}: {vol.excerpt} differs from the excerpt of the pinned file")
    problems += printed.check_quotes(checks, texts)
    problems += printed.check_targets(
        checks,
        printed.load_data_file("tale_orders"),
        printed.load_data_file("sources_analogues"),
    )
    cited = _check_glossary_volume(folder, write, problems)
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        return 1
    s = printed.summary(checks)
    print(
        f"{s['quotations']} quotations from {s['volumes']} pinned volumes found on their lines; "
        f"{s['checks']} checks agree with the data; {cited} glossary citations found on their "
        "lines and pages"
    )
    return 0


def _check_glossary_volume(folder: Path, write: bool, problems: list[str]) -> int:
    """Check (or, with ``write``, rebuild the excerpt of) the pinned glossary volume."""
    source = gsource.load()
    vol = source.volume
    try:
        lines = printed.decode_pinned((folder / vol.url.rsplit("/", 1)[-1]).read_bytes(), vol)
    except (OSError, printed.PrintedCheckError) as exc:
        problems.append(f"{vol.id}: {exc}")
        return 0
    cites = gsource.seed_citations(glossary.load_seed())
    known = gsource.known_pages(lines, source.sections)
    if gsource.needed_pages(known, (c for _, c in cites)) != list(source.pages):
        problems.append(f"{vol.id}: the listed pages are not the known pages the citations need")
    problems += gsource.check_citations(source, cites, lines, known)
    excerpt = gsource.format_excerpt(vol, gsource.excerpt_lines(source, cites, lines))
    target = ROOT / vol.excerpt
    if write:
        target.write_text(excerpt, "utf-8")
    elif not target.is_file() or target.read_text("utf-8") != excerpt:
        problems.append(f"{vol.id}: {vol.excerpt} differs from the excerpt of the pinned file")
    return len(cites)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
