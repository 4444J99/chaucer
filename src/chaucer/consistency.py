"""Consistency of the committed data: corpus, glossary, rhyme index and scansion must agree.

Each derived file is built from the corpus, and other tests check that each equals a fresh build.
This module checks the agreements between them directly from the committed files, so a fault in
any one of them (or in the corpus) shows up as a named problem at a cited line:

* ``numbering``: refs are ``PART.N`` (rows Skeat inserts after line N are lettered in order,
  ``GP.252b``, ``GP.252c``); numbers run without a gap or repeat within each part, each part
  continues the one before it in its file, and the texts of one of Skeat's Groups (named in each
  header) continue one another from line 1, as his edition numbers them; a text outside the
  Groups starts each part at 1.
* ``headers``: every ``refs A.n-A.m`` range a header cites is the part's actual range, every part
  of a text that cites ranges is cited, and the stated count of lines (``N lines``, or ``N verse
  lines`` and ``M prose lines``) is the count of numbered rows.
* ``duplicates``: no ref occurs twice in the corpus, and no line's words occur on another line
  except where ``data/repeated_lines.json`` lists the repetition as Chaucer's own (a ballade's
  refrain, a roundel's repeated lines, a line he uses twice), with its reason. Lines are compared
  letters only, so a doubled row with different punctuation or italics is still caught. A listed
  repetition that is no longer in the corpus is a problem too.
* ``scansion``: every corpus text has a committed report for its exact bytes (SHA-256), with one
  result per verse line in file order (same ref and text, a verdict, a syllable count, and a
  cause when it fails), and every prose line inside a prose part the report lists with its reason.
* ``glossary``: every word form of every verse line has a glossary entry, with the same count,
  counts per text and lines; no entry is for a form the corpus lacks; a seeded entry has a gloss
  and an unverified one has none. Every word form of a prose line (the glossary reads verse only)
  has an entry or is on the explicit unglossed list (:func:`unglossed`), and nothing else is.
  Every form of the current seed glossary occurs in some verse line, and each glossary's list of
  unused seed forms is the current seed less its own entries.
* ``rhyme``: every pair in a rhyme index is a pair of lines its form's scheme makes rhyme, at
  the cited refs, with the cited line texts and rhyme words; every such pair whose lines both end
  in a word is in the index; every ref the index's sounds, word evidence (including evidence
  that cannot decide a final -e) and lexicon check cite is a line ending in the word cited.

Every corpus text is read by exactly one glossary and one rhyme index (the Tales' in
``corpus/glossary`` and ``corpus/rhyme``, the other texts' in ``corpus/other``). Output is
deterministic: :func:`dumps` writes sorted keys and no timestamps.
"""

from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from importlib import resources
from itertools import pairwise
from pathlib import Path
from typing import Any

from . import corpus
from .corpus import CorpusLine
from .glossary import SEEDED, UNVERIFIED, load_seed, words

SCHEMA = "chaucer.consistency/1"
UNGLOSSED_SCHEMA = "chaucer.unglossed/1"
CHECKS = ("numbering", "headers", "duplicates", "scansion", "glossary", "rhyme")
# where each set of texts' glossary and rhyme index are committed (relative to the repo root)
GLOSSARIES = ("corpus/glossary/glossary.json", "corpus/other/glossary/glossary.json")
RHYME_INDEXES = ("corpus/rhyme/rhyme_index.json", "corpus/other/rhyme/rhyme_index.json")
UNGLOSSED = "corpus/glossary/unglossed.json"
UNGLOSSED_REASON = (
    "occurs only in prose (Melibee, the Parson's Tale, the Retraction); the glossary reads the "
    "verse lines only, as every tool that scans does, so these forms have no entry"
)
REPEAT_KINDS = frozenset({"refrain", "repetition"})
REF_RE = re.compile(r"(?P<part>[A-Za-z][A-Za-z0-9]*)\.(?P<n>\d+)(?P<sub>[a-z]?)")
GROUP_RE = re.compile(r"\bGroup (?P<group>[A-I])\b")
RANGE_RE = re.compile(r"\b(?P<part>[A-Za-z][A-Za-z0-9]*)\.(?P<first>\d+)-(?P=part)\.(?P<last>\d+)")
COUNT_RE = re.compile(r"(?P<n>\d[\d,]*) lines\b")
VERSE_PROSE_RE = re.compile(r"(?P<n>\d[\d,]*) (?P<kind>verse|prose) lines\b")


class ConsistencyError(ValueError):
    """Raised for unusable input (a malformed repeated-lines list)."""


@dataclass
class Text:
    """One committed corpus text: its rows (verse and prose, in file order) and its header."""

    stem: str
    data: bytes
    lines: list[CorpusLine]
    header: str
    report: dict[str, Any] | None = None

    @property
    def verse(self) -> list[CorpusLine]:
        return [ln for ln in self.lines if ln.form != corpus.PROSE]

    @property
    def prose(self) -> list[CorpusLine]:
        return [ln for ln in self.lines if ln.form == corpus.PROSE]


@dataclass
class Data:
    """Everything the checks read: the texts and each derived file, keyed by its path."""

    texts: list[Text]
    glossaries: dict[str, dict[str, Any]] = field(default_factory=dict)
    rhyme_indexes: dict[str, dict[str, Any]] = field(default_factory=dict)
    repeated: list[dict[str, Any]] = field(default_factory=list)
    unglossed: dict[str, Any] | None = None
    # the current seed glossary's forms (None: rely on the glossaries' unused_seed_forms lists)
    seed: set[str] | None = None
    # short text id (as the glossary and rhyme index name texts) -> file stem
    ids: dict[str, str] = field(default_factory=dict)

    def text_id(self, stem: str) -> str:
        """The short id of the text in file ``stem``."""
        return next(text_id for text_id, s in self.ids.items() if s == stem)


def header_of(text: str) -> str:
    """The ``#`` comment rows of a corpus file, joined into one string (form and stanza rows out).

    A range broken across rows at its hyphen (``KnT.859-`` / ``KnT.3108``) is rejoined.
    """
    rows = [
        row.lstrip("#").strip()
        for row in text.splitlines()
        if row.startswith("#") and not re.match(r"#\s*(form|stanza):", row)
    ]
    return re.sub(r"-\s+(?=[A-Za-z][A-Za-z0-9]*\.\d)", "-", " ".join(rows))


def read_text(path: Path) -> Text:
    """Parse one corpus file, verse and prose, in file order."""
    data = path.read_bytes()
    lines = corpus._parse(data, path.stem)
    return Text(path.stem, data, lines, header_of(data.decode("utf-8")))


def load_repeated(path: Path | None = None) -> list[dict[str, Any]]:
    """The packaged list of lines Chaucer repeats, or ``path``; each has refs, kind and reason."""
    if path is None:
        raw = resources.files("chaucer").joinpath("data/repeated_lines.json").read_text("utf-8")
    else:
        raw = Path(path).read_text("utf-8")
    groups = json.loads(raw)["repeated"]
    for number, g in enumerate(groups, start=1):
        if set(g) != {"refs", "kind", "reason"}:
            raise ConsistencyError(f"repeated line {number}: keys must be refs, kind and reason")
        if g["kind"] not in REPEAT_KINDS:
            raise ConsistencyError(f"repeated line {number}: unknown kind {g['kind']!r}")
        if len(g["refs"]) < 2 or len(set(g["refs"])) != len(g["refs"]):
            raise ConsistencyError(f"repeated line {number}: needs two or more distinct refs")
        if not g["reason"].strip():
            raise ConsistencyError(f"repeated line {number}: no reason given")
    return groups


def load(root: Path, ids: dict[str, str]) -> Data:
    """Read the committed corpus (every stem in ``ids``) and the files derived from it."""
    texts = []
    for stem in ids:
        text = read_text(root / "corpus" / f"{stem}.txt")
        report = root / "corpus" / f"{stem}.report.json"
        if report.exists():
            text.report = json.loads(report.read_text("utf-8"))
        texts.append(text)
    data = Data(texts, repeated=load_repeated(), ids={v: k for k, v in ids.items()})
    for rel in GLOSSARIES:
        data.glossaries[rel] = json.loads((root / rel).read_text("utf-8"))
    for rel in RHYME_INDEXES:
        data.rhyme_indexes[rel] = json.loads((root / rel).read_text("utf-8"))
    data.seed = set(load_seed())
    unglossed_path = root / UNGLOSSED
    if unglossed_path.exists():
        data.unglossed = json.loads(unglossed_path.read_text("utf-8"))
    return data


# --- numbering and headers ---------------------------------------------------------------------


def _numbered(text: Text) -> list[tuple[str, int, int]]:
    """``(part, first, last)`` of every part of a text, from its refs without a letter."""
    out = []
    for part, run in corpus.runs(text.lines):
        numbers = [int(m["n"]) for ln in run if (m := REF_RE.fullmatch(ln.ref)) and not m["sub"]]
        if numbers:
            out.append((part, numbers[0], numbers[-1]))
    return out


def group_of(text: Text) -> str | None:
    """The Skeat Group a text's header names (``None`` outside the Canterbury Tales)."""
    groups = {m["group"] for m in GROUP_RE.finditer(text.header)}
    return groups.pop() if len(groups) == 1 else None


def check_numbering(texts: list[Text]) -> tuple[int, list[str]]:
    """Gaps, repeats and bad refs in each part; parts and Group texts that do not continue."""
    problems: list[str] = []
    checked = 0
    for text in texts:
        for part, run in corpus.runs(text.lines):
            expected: int | None = None
            last_sub = ""
            for line in run:
                checked += 1
                m = REF_RE.fullmatch(line.ref)
                if not m or m["part"] != part:
                    problems.append(f"{line.ref}: not a ref of the form {part}.N")
                    continue
                n, sub = int(m["n"]), m["sub"]
                if sub:
                    # Skeat letters the rows he inserts after a line (GP.252b, GP.252c)
                    follows = not last_sub or sub == chr(ord(last_sub) + 1)
                    if expected is None or n != expected - 1 or not follows:
                        problems.append(f"{line.ref}: inserted line out of place")
                    last_sub = sub
                    continue
                if expected is not None and n != expected:
                    problems.append(f"{line.ref}: expected {part}.{expected} (numbering breaks)")
                expected, last_sub = n + 1, ""
        numbered = _numbered(text)
        grouped = group_of(text) is not None
        for (prev, _, prev_last), (part, first, _) in pairwise(numbered):
            if grouped and first != prev_last + 1:
                problems.append(
                    f"{part}.{first}: {text.stem} part {part} does not continue {prev} "
                    f"(ends {prev_last})"
                )
        if not grouped:
            problems.extend(
                f"{part}.{first}: {text.stem} part {part} outside Skeat's Groups starts at {first}"
                for part, first, _ in numbered
                if first != 1
            )
    by_group: dict[str, list[tuple[int, int, str]]] = {}
    for text in texts:
        group, numbered = group_of(text), _numbered(text)
        if group and numbered:
            by_group.setdefault(group, []).append((numbered[0][1], numbered[-1][2], text.stem))
    for group, spans in sorted(by_group.items()):
        spans.sort()
        if spans[0][0] != 1:
            problems.append(f"Group {group}: {spans[0][2]} starts at {spans[0][0]}, not 1")
        for (_, prev_last, prev), (first, _, stem) in pairwise(spans):
            if first != prev_last + 1:
                problems.append(
                    f"Group {group}: {stem} starts at {first}, but {prev} ends at {prev_last}"
                )
    return checked, problems


def _count(raw: str) -> int:
    return int(raw.replace(",", ""))


def check_headers(texts: list[Text]) -> tuple[int, list[str]]:
    """Every header's cited ranges and line counts against the rows that follow it."""
    problems: list[str] = []
    checked = 0
    for text in texts:
        actual = {part: (first, last) for part, first, last in _numbered(text)}
        cited = {
            m["part"]: (int(m["first"]), int(m["last"])) for m in RANGE_RE.finditer(text.header)
        }
        for part, span in sorted(cited.items()):
            checked += 1
            if part not in actual:
                problems.append(f"{text.stem}: header cites {part}, which has no lines")
            elif actual[part] != span:
                problems.append(
                    f"{text.stem}: header cites {part}.{span[0]}-{part}.{span[1]}, the rows run "
                    f"{part}.{actual[part][0]}-{part}.{actual[part][1]}"
                )
        if cited and (uncited := sorted(set(actual) - set(cited))):
            problems.append(f"{text.stem}: header cites ranges but not for {', '.join(uncited)}")
        plain = [
            ln for ln in text.lines if (m := REF_RE.fullmatch(ln.ref)) is not None and not m["sub"]
        ]
        split = {m["kind"]: _count(m["n"]) for m in VERSE_PROSE_RE.finditer(text.header)}
        if split:
            checked += 1
            have = {
                "verse": sum(ln.form != corpus.PROSE for ln in plain),
                "prose": sum(ln.form == corpus.PROSE for ln in plain),
            }
            for kind, n in sorted(split.items()):
                if have[kind] != n:
                    problems.append(
                        f"{text.stem}: header says {n} {kind} lines, rows: {have[kind]}"
                    )
        elif m := COUNT_RE.search(text.header):
            checked += 1
            if _count(m["n"]) != len(plain):
                problems.append(f"{text.stem}: header says {m['n']} lines, rows: {len(plain)}")
        else:
            problems.append(f"{text.stem}: header states no count of lines")
    return checked, problems


# --- duplicates --------------------------------------------------------------------------------


def letters(text: str) -> str:
    """A line's letters only, lower case, accents and punctuation dropped, words single-spaced."""
    bare = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z]+", " ", bare.lower()).split())


def repeated_groups(texts: list[Text]) -> list[list[str]]:
    """Refs of the lines whose letters occur on more than one line, in corpus order."""
    by_letters: dict[str, list[str]] = {}
    for text in texts:
        for line in text.lines:
            by_letters.setdefault(letters(line.text), []).append(line.ref)
    return [refs for refs in by_letters.values() if len(refs) > 1]


def check_duplicates(texts: list[Text], repeated: list[dict[str, Any]]) -> tuple[int, list[str]]:
    """Repeated refs, and repeated lines not listed (or listed and no longer there)."""
    problems: list[str] = []
    counts = Counter(line.ref for text in texts for line in text.lines)
    problems.extend(f"{ref}: ref occurs {n} times" for ref, n in sorted(counts.items()) if n > 1)
    part = {line.ref: corpus.part_of(line.ref) for text in texts for line in text.lines}
    stanzaic = {line.ref for text in texts for line in text.lines if line.form in corpus.STANZAIC}
    listed = {frozenset(g["refs"]): g for g in repeated}
    found = {frozenset(refs): refs for refs in repeated_groups(texts)}
    for key, group in found.items():
        if key not in listed:
            problems.append(
                f"{group[0]}: same line as {', '.join(group[1:])}, not listed as repeated"
            )
    for key, g in listed.items():
        if key not in found:
            problems.append(f"{g['refs'][0]}: listed as repeated with {g['refs'][1:]}, not found")
        elif g["kind"] == "refrain" and (len({part[r] for r in key}) != 1 or not key <= stanzaic):
            problems.append(f"{g['refs'][0]}: a refrain must repeat within one stanzaic part")
    return sum(counts.values()), problems


# --- scansion ----------------------------------------------------------------------------------


def check_scansion(texts: list[Text]) -> tuple[int, list[str]]:
    """One committed result per verse line, for the exact corpus bytes; prose listed with reason."""
    problems: list[str] = []
    checked = 0
    for text in texts:
        report = text.report
        if report is None:
            problems.append(f"{text.stem}: no committed scansion report")
            continue
        if report.get("source", {}).get("sha256") != hashlib.sha256(text.data).hexdigest():
            problems.append(f"{text.stem}: report is for other bytes than the committed corpus")
        rows = report.get("lines", [])
        verse = text.verse
        if [r.get("ref") for r in rows] != [ln.ref for ln in verse]:
            got = {r.get("ref") for r in rows}
            missing = [ln.ref for ln in verse if ln.ref not in got]
            extra = sorted(got - {ln.ref for ln in verse}, key=str)
            problems.append(
                f"{text.stem}: report lines differ from the verse lines "
                f"(missing {missing[:5]}, extra {extra[:5]})"
            )
        for line, row in zip(verse, rows, strict=False):
            checked += 1
            if row.get("ref") != line.ref:
                continue
            if row.get("text") != line.text:
                problems.append(f"{line.ref}: report has another text for the line")
            if not isinstance(row.get("ok"), bool):
                problems.append(f"{line.ref}: no scansion verdict")
            syllables = row.get("syllables")
            if not isinstance(syllables, int) or isinstance(syllables, bool) or syllables < 1:
                problems.append(f"{line.ref}: no syllable count")
            if row.get("ok") is False and "cause" not in row:
                problems.append(f"{line.ref}: fails with no cause")
        listed = {}
        for entry in report.get("prose", []):
            listed[entry.get("part")] = entry
            if not entry.get("reason"):
                problems.append(f"{text.stem}: prose part {entry.get('part')} has no reason")
        for part, run in corpus.runs(text.prose):
            checked += len(run)
            entry = listed.pop(part, None)
            if entry is None:
                problems.append(f"{run[0].ref}: prose part {part} not listed in the report")
            elif (entry.get("first"), entry.get("last"), entry.get("lines")) != (
                run[0].ref,
                run[-1].ref,
                len(run),
            ):
                problems.append(f"{run[0].ref}: report's prose part {part} has other bounds")
        problems.extend(
            f"{text.stem}: report lists prose part {p}, which the corpus lacks" for p in listed
        )
    return checked, problems


# --- glossary ----------------------------------------------------------------------------------


def _forms(texts: list[tuple[str, list[CorpusLine]]]) -> dict[str, dict[str, Any]]:
    """Every form of the lines with its count, count per text and distinct (text, ref) in order."""
    out: dict[str, dict[str, Any]] = {}
    for text_id, lines in texts:
        for line in lines:
            for form in words(line.text):
                row = out.setdefault(form, {"count": 0, "by_text": {}, "occurrences": []})
                row["count"] += 1
                row["by_text"][text_id] = row["by_text"].get(text_id, 0) + 1
                occ = {"text": text_id, "ref": line.ref}
                if not row["occurrences"] or row["occurrences"][-1] != occ:
                    row["occurrences"].append(occ)
    return out


def _by_id(data: Data, ids: list[str], where: str, problems: list[str]) -> list[Text]:
    stems = {t.stem: t for t in data.texts}
    out = []
    for text_id in ids:
        stem = data.ids.get(text_id)
        if stem is None or stem not in stems:
            problems.append(f"{where}: text {text_id!r} is not a committed corpus text")
        else:
            out.append(stems[stem])
    return out


def _covered_once(data: Data, files: dict[str, dict[str, Any]], what: str) -> list[str]:
    seen = Counter(text_id for f in files.values() for text_id in f.get("texts", []))
    problems = [
        f"{what}: text {t!r} is read by {n} files" for t, n in sorted(seen.items()) if n > 1
    ]
    problems.extend(
        f"{what}: {stem} is read by none"
        for text_id, stem in data.ids.items()
        if text_id not in seen
    )
    return problems


def unglossed(data: Data) -> dict[str, Any]:
    """The explicit unglossed list: prose word forms no glossary has an entry for.

    Each form has its count, its count per text and its first ref; sorted by form.
    """
    entries = {e["form"] for g in data.glossaries.values() for e in g["entries"]}
    prose = [
        (text_id, text.prose)
        for text_id, stem in data.ids.items()
        for text in data.texts
        if text.stem == stem and text.prose
    ]
    rows = [
        {
            "form": form,
            "count": row["count"],
            "by_text": row["by_text"],
            "first": row["occurrences"][0]["ref"],
        }
        for form, row in sorted(_forms(prose).items())
        if form not in entries
    ]
    return {
        "schema": UNGLOSSED_SCHEMA,
        "reason": UNGLOSSED_REASON,
        "texts": [text_id for text_id, _ in prose],
        "forms": len(rows),
        "tokens": sum(r["count"] for r in rows),
        "entries": rows,
    }


def check_glossary(data: Data) -> tuple[int, list[str]]:
    """Every corpus word has an entry agreeing with the corpus, or is on the unglossed list."""
    problems: list[str] = _covered_once(data, data.glossaries, "glossary")
    checked = 0
    for where, gloss in sorted(data.glossaries.items()):
        texts = _by_id(data, gloss.get("texts", []), where, problems)
        actual = _forms([(data.text_id(t.stem), t.verse) for t in texts]) if texts else {}
        entries = {e["form"]: e for e in gloss.get("entries", [])}
        if len(entries) != len(gloss.get("entries", [])):
            problems.append(f"{where}: a form has two entries")
        for form, row in actual.items():
            checked += row["count"]
            entry = entries.get(form)
            if entry is None:
                first = row["occurrences"][0]["ref"]
                problems.append(f"{first}: {form!r} has no entry in {where}")
                continue
            for key in ("count", "by_text", "occurrences"):
                if entry.get(key) != row[key]:
                    problems.append(f"{form!r}: {where} entry's {key} disagrees with the corpus")
        problems.extend(
            f"{form!r}: {where} has an entry for a form the corpus lacks"
            for form in sorted(set(entries) - set(actual))
        )
        for form, entry in sorted(entries.items()):
            status, text = entry.get("status"), entry.get("gloss")
            if status == SEEDED and not text:
                problems.append(f"{form!r}: {where} entry is seeded but has no gloss")
            elif status == UNVERIFIED and text is not None:
                problems.append(f"{form!r}: {where} entry needs verification but has a gloss")
            elif status not in (SEEDED, UNVERIFIED):
                problems.append(f"{form!r}: {where} entry has unknown status {status!r}")
    # the seed is shared: a seed form must occur in the texts of one glossary or another
    if data.seed is not None:
        present = {form for t in data.texts for ln in t.verse for form in words(ln.text)}
        unused = data.seed - present
        for where, gloss in sorted(data.glossaries.items()):
            listed = set(gloss.get("unused_seed_forms", []))
            have = {e["form"] for e in gloss.get("entries", [])}
            if listed != data.seed - have:
                problems.append(f"{where}: unused_seed_forms differs from the current seed")
    else:
        unused_sets = [set(g.get("unused_seed_forms", [])) for g in data.glossaries.values()]
        unused = set.intersection(*unused_sets) if unused_sets else set()
    if unused:
        problems.append(f"seed forms in no corpus text: {sorted(unused)}")
    want = unglossed(data)
    if data.unglossed is None:
        problems.append(f"{UNGLOSSED}: missing")
    else:
        listed = {e["form"] for e in data.unglossed.get("entries", [])}
        need = {e["form"] for e in want["entries"]}
        for form in sorted(need - listed):
            problems.append(f"{form!r}: a prose form with no glossary entry, not listed unglossed")
        for form in sorted(listed - need):
            problems.append(f"{form!r}: listed unglossed, but it has an entry or is not in prose")
        if data.unglossed != want:
            problems.append(f"{UNGLOSSED}: differs from a fresh build")
    checked += want["tokens"]
    return checked, problems


# --- rhyme -------------------------------------------------------------------------------------


def _last_word(line: CorpusLine) -> str | None:
    found = words(line.text)
    return found[-1] if found else None


def check_rhyme(data: Data) -> tuple[int, list[str]]:
    """Every indexed pair is a scheme pair at the cited lines, and every scheme pair is indexed."""
    problems: list[str] = _covered_once(data, data.rhyme_indexes, "rhyme index")
    checked = 0
    for where, index in sorted(data.rhyme_indexes.items()):
        texts = _by_id(data, index.get("texts", []), where, problems)
        lines: dict[str, CorpusLine] = {}
        scheme: dict[tuple[str, str], str] = {}
        for text in texts:
            text_id = data.text_id(text.stem)
            verse = text.verse
            lines.update((ln.ref, ln) for ln in verse)
            for a, b in corpus.rhyme_pairs(verse):
                if _last_word(a) and _last_word(b):
                    scheme[(a.ref, b.ref)] = text_id
        seen: set[tuple[str, str]] = set()
        sound_refs: dict[str, set[str]] = {}
        for pair in index.get("pairs", []):
            checked += 1
            a, b = pair["a"], pair["b"]
            key = (a["ref"], b["ref"])
            if key in seen:
                problems.append(f"{a['ref']}: pair with {b['ref']} indexed twice in {where}")
            seen.add(key)
            if scheme.get(key) != pair["text"]:
                problems.append(
                    f"{a['ref']}: {where} pairs it with {b['ref']} in {pair['text']!r}, which "
                    "its form's rhyme scheme does not"
                )
            for side in (a, b):
                line = lines.get(side["ref"])
                if line is None:
                    problems.append(f"{side['ref']}: cited by {where}, not a verse line")
                    continue
                if side["line"] != line.text:
                    problems.append(f"{side['ref']}: {where} cites another text for the line")
                if side["word"] != _last_word(line):
                    problems.append(
                        f"{side['ref']}: {where} cites rhyme word {side['word']!r}, the line "
                        f"ends in {_last_word(line)!r}"
                    )
                if line.form != pair["form"]:
                    problems.append(f"{side['ref']}: {where} gives form {pair['form']!r}")
            if pair.get("sound") is not None:
                sound_refs.setdefault(pair["sound"], set()).update(key)
        problems.extend(
            f"{a}: rhymes with {b} by its scheme, missing from {where}"
            for a, b in sorted(set(scheme) - seen)
        )
        for sound in index.get("sounds", []):
            stray = sorted(set(sound["refs"]) - sound_refs.get(sound["sound"], set()))
            problems.extend(
                f"{ref}: {where} cites it for sound {sound['sound']!r}, no pair has it"
                for ref in stray
            )
        pairs = {frozenset(k) for k in seen}
        cited = [*index.get("words", []), *index.get("lexicon_check", {}).get("checked", [])]
        for entry in cited:
            evidence = [*entry.get("with_e", []), *entry.get("without_e", [])]
            # unusable evidence decides nothing about final -e, but its citations must be right
            for ev in [*evidence, *entry.get("unusable", [])]:
                checked += 1
                for ref, word in ((ev["ref"], entry["word"]), (ev["partner_ref"], ev["partner"])):
                    line = lines.get(ref)
                    if line is None or _last_word(line) != word:
                        problems.append(f"{ref}: {where} cites it as ending in {word!r}")
                if frozenset((ev["ref"], ev["partner_ref"])) not in pairs:
                    problems.append(
                        f"{ev['ref']}: {where} cites it as rhyming with {ev['partner_ref']}, "
                        "not an indexed pair"
                    )
            for ref in [*entry.get("breaks", []), *entry.get("fixes", [])]:
                if ref not in lines:
                    problems.append(f"{ref}: cited by {where}'s lexicon check, not a verse line")
    return checked, problems


# --- the whole run -----------------------------------------------------------------------------


def run(data: Data) -> dict[str, Any]:
    """Every check over ``data``: how much each checked and the problems it found, in order."""
    results = {
        "numbering": check_numbering(data.texts),
        "headers": check_headers(data.texts),
        "duplicates": check_duplicates(data.texts, data.repeated),
        "scansion": check_scansion(data.texts),
        "glossary": check_glossary(data),
        "rhyme": check_rhyme(data),
    }
    return {
        "schema": SCHEMA,
        "texts": [t.stem for t in data.texts],
        "checks": {
            name: {"checked": checked, "problems": problems}
            for name, (checked, problems) in results.items()
        },
        "problems": sum(len(p) for _, p in results.values()),
    }


def dumps(obj: dict[str, Any]) -> str:
    """Deterministic JSON."""
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def format_summary(result: dict[str, Any], limit: int = 20) -> str:
    """One line per check, then up to ``limit`` problems of each."""
    out = []
    for name, check in result["checks"].items():
        problems = check["problems"]
        verdict = "ok" if not problems else f"{len(problems)} problems"
        out.append(f"{name}: {check['checked']} checked, {verdict}\n")
        out.extend(f"  {p}\n" for p in problems[:limit])
        if len(problems) > limit:
            out.append(f"  ... and {len(problems) - limit} more\n")
    return "".join(out)
