"""Check every quotation in ``src/chaucer/data/tale_filters.json`` against its source.

Usage::

    python scripts/check_tale_filters.py SKEAT_VOL4_UTF8 [CORPUS]

* ``SKEAT_VOL4_UTF8``: Skeat vol. 4 (Project Gutenberg #22120, ``22120-8.txt``) converted to
  UTF-8. Its raw bytes (before conversion) must match the ``upstream_sha256`` recorded in the
  data file; pass the original ISO-8859-1 file and it is converted here.
* ``CORPUS``: ``corpus/chaucer_gp_skeat.txt`` (the default).

A quotation with a ``GP.n`` ref must occur in that corpus line and in Skeat's Group A; any
other ref names a Skeat Group (``B 1625``), and the quotation must occur in that Group, with
Skeat's italic underscores removed and whitespace squashed. Line numbers were read from
Skeat's margin numbers and are not checked by this script. Exits 1 on any miss.
"""

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from chaucer import order_filters, orders  # noqa: E402


def main(argv: list[str]) -> int:
    if not 1 <= len(argv) <= 2:
        print(__doc__, file=sys.stderr)
        return 2
    raw = Path(argv[0]).read_bytes()
    corpus_path = Path(argv[1]) if len(argv) > 1 else ROOT / "corpus" / "chaucer_gp_skeat.txt"
    catalogue = orders.load_catalogue()
    data = order_filters.load_filter_data(catalogue)
    expected = data.text["upstream_sha256"]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("iso-8859-1")
    digest = hashlib.sha256(raw).hexdigest()
    if digest != expected:
        # Accept a UTF-8 conversion of the pinned file.
        latin1 = text.encode("iso-8859-1", errors="strict")
        digest = hashlib.sha256(latin1).hexdigest()
    if digest != expected:
        print(f"sha256 {digest} does not match the pinned {expected}", file=sys.stderr)
        return 1
    corpus = {}
    for row in corpus_path.read_text("utf-8").splitlines():
        if row.startswith("#") or "\t" not in row:
            continue
        ref, line = row.split("\t", 1)
        corpus[ref] = line
    problems = order_filters.check_quotations(data, text, corpus)
    count = sum(1 for _ in order_filters.iter_quotations(data))
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        return 1
    print(f"{count} quotations found in Skeat (sha256 {expected[:12]}...) and the corpus")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
