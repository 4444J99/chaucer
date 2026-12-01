# chaucer

**Scope.** Middle English scansion, transcription and reading of Chaucer's Canterbury Tales: a
phonological transcriber, a final -e scansion validator, corpus ingestion of Skeat's General
Prologue, Knight's Tale and Miller's Prologue and Tale, lexicon triage over failing lines, and HTML report and practice-sheet renderers. It is
not the owner's handwriting and script-learning project (that is `4444J99/hand-script`) and not
vers.forms, the owner's poetry studio (`4444J99/journal-handwritten-web`, `4444J99/versforms`).
Private.

History: this repository was `hand-script` until 2026-11-15, when the Chaucer work and the
handwriting project were separated; its commits and PRs 1-8 are the Chaucer work and keep their
history here. The Perplexity Space named in the manifest began as a handwriting and linguistics
curriculum and moved to Middle English on 2026-11-10; only the Middle English half lives here.

## What is here

| Component | Module | Status |
|-----------|--------|--------|
| Phonological transcriber (Chaucerian ME to syllabified IPA) | `chaucer.middle_english.phonology` | implemented |
| Final -e scansion validator | `chaucer.middle_english.scansion` | implemented |
| Source-thread manifest | `chaucer.manifest`, `src/chaucer/data/project_manifest.json` | implemented |
| Corpus ingestion (validator over a verse file, JSON report) | `chaucer.corpus` | implemented |
| Lexicon triage (rank syncope / no-final-e candidates) | `chaucer.triage` | implemented |
| Corpus report as HTML (verdicts and final -e marked per word) | `chaucer.render` | implemented |
| Printable handwriting-practice sheet (ruled rows, tracing model) | `chaucer.practice` | implemented |
| Scholarly tale-order catalogue and comparator | `chaucer.orders` | implemented |
| Edition-linked apparatus (witnesses and editorial decisions for a disputed reading) | `chaucer.apparatus`, `src/chaucer/data/apparatus.json` | implemented (one entry: GP.252b/c) |
| Variant readings per line (manuscript sigla, editions, quoted evidence, confidence) | `chaucer.variants`, `src/chaucer/data/variants.json` | implemented (32 General Prologue units) |
| Passage validation (five separate evidence criteria, no combined score) | `chaucer.validation` | implemented |
| Generation pipeline | | not started |

### Transcriber

Rule-based, driven by Riverside-style normalised spelling: digraphs (`ou` /uː/, `ee` /eː/),
`gh` as [x] or [ç] by the preceding vowel, `ng` as [ŋg], maximal-onset syllabification with
geminates split, vowel length from syllable shape, stress from lexicon, then prefix and
Romance-ending heuristics. Irregular words (syncope in `every`, French stress in `vertu`)
are explicit entries in `middle_english/lexicon.py`, flagged `from_lexicon` in the result.
It is a reconstruction aid, not a claim about any one manuscript.

### Final -e scansion validator

Rules, applied per line:

1. a final -e elides before a word beginning with a vowel (`droghte of`);
2. a final -e elides before `h` in weak function words (`he him his hir hem hath have hadde`...)
   and French silent-h words (`honour`, `honest`), not before other `h` (`hert`, `holt`);
3. a line-final -e is kept and gives the feminine ending;
4. the line must total 10 syllables, or 11 with a schwa-final last word.

It validates syllable count and final -e behaviour. It does not verify the stress pattern.
Only plain -e is elided; `-es -ed -en -eth` always count. Lines needing syncope or a homograph
choice take a lexicon entry (the General Prologue fixture does this for `ye`, "eye").

## Install

Requires Python 3.11+. From the repository root:

```sh
uv venv && uv pip install -e ".[dev]"
```

That installs the `chaucer` console script (see `pyproject.toml` `[project.scripts]`).

## Use

```sh
chaucer scan "Whan that Aprille with his shoures soote"
chaucer transcribe "nyght sweete"
chaucer manifest --check
chaucer ingest-corpus corpus/chaucer_gp_skeat.txt -o corpus/chaucer_gp_skeat.report.json
chaucer triage-corpus corpus/chaucer_gp_skeat.txt -o corpus/chaucer_gp_skeat.triage.json
chaucer render-report corpus/chaucer_gp_skeat.report.json -o corpus/chaucer_gp_skeat.report.html
chaucer practice-sheet corpus/chaucer_gp_skeat.txt --start GP.1 --count 12 -o corpus/chaucer_gp_skeat.practice.html
chaucer ingest-corpus corpus/chaucer_knt_skeat.txt -o corpus/chaucer_knt_skeat.report.json   # likewise for chaucer_mil_skeat
chaucer compare-orders --orders ellesmere bradshaw-skeat hengwrt
chaucer compare-orders --theme marriage-group --format json
chaucer compare-orders --format html -o corpus/canterbury_tale_orders.html
chaucer tale-order ellesmere bradshaw-skeat
chaucer variants --ref GP.60 --corpus corpus/chaucer_gp_skeat.txt
chaucer variants --witness Hl --editions-differ --format json
chaucer validate-passage passage.txt                      # or - for stdin
chaucer check-fixtures tests/fixtures/gp_opening.json   # add lines, get pass/fail
pytest && ruff check . && ruff format --check .
```

Tests in `tests/` scan General Prologue lines 1-11 (`tests/fixtures/gp_opening.json`),
whose expected counts and final -e statuses were derived by hand before the engine ran.

### Corpus ingestion

`ingest-corpus FILE` runs the validator, unchanged, over every verse line of `FILE`
(`ref<TAB>text` rows; `#` comments and blank rows skipped; a row without a tab is referenced
`<file stem>:<row>`). The JSON report holds, per line, `ref`, `text`, `ok`, `kind`, `syllables`
and `reasons`, plus `summary` (`total`, `passed`, `failed`, `pass_rate`) and the SHA-256 of the
input. Output is deterministic (no timestamps) and needs no network. Failures do not change the
exit code unless `--min-pass-rate` is given. `--lexicon` supplies extra lexicon entries.

Failing lines are data: the pass rate measures the validator's rules against Skeat's spelling,
not the quality of the verse, and the validator was not tuned to this corpus. A test checks that
the committed report equals a fresh run.

### Report page

`render-report REPORT.json` writes one self-contained HTML page (no scripts, no network, no
timestamps): the pass rate, a syllables-per-line histogram, and every verse line with its
verdict. In each line a final -e is marked by what the validator did with it: counted, elided
before a vowel or weak h (struck through), or kept at the line end. The report supplies the
verdicts; each line is re-scanned only for the per-word -e behaviour and must reproduce the
report's syllable count, so a report made with `--lexicon` needs the same `--lexicon` here.
Open `corpus/chaucer_gp_skeat.report.html` in a browser (the pass/fail filter is CSS only); a
test checks it equals a fresh render.

### Practice sheet

`practice-sheet FILE [--start REF] [--count N] [--per-page N]` writes one self-contained,
deterministic HTML page for handwriting practice. Each chosen line (consecutive rows from
`--start`, default the first) gets a block: reference, syllable count and scansion verdict, the
line in print with each final -e marked as in the report page, its syllabified IPA, then three
ruled rows (ascender, x-height, baseline, descender guides): the line as a faint tracing model,
then two empty rows to copy into. Three blocks to a page by default, laid out for A4 and forced
to white paper in print. The tracing script is a system-cursive stand-in, not a manuscript hand
(anglicana or secretary), and the sheet makes no claim to teach one; the exact face depends on
the machine that opens it. `corpus/chaucer_gp_skeat.practice.html` is the sheet for GP.1-GP.12;
a test checks it equals a fresh render. An unknown `--start`, a range running past the end, or
a non-positive count exits 2.

### Corpus pass rate and triage

Three texts from Skeat's Group A are committed, each with its report, triage, report page and
practice sheet. Pass rates, with the validator and lexicon unchanged across all three:

| Text | Corpus | Refs | Lines | Pass | Rate |
|------|--------|------|-------|------|------|
| General Prologue | `chaucer_gp_skeat.txt` | `GP.1`-`GP.858`, `GP.252b/c` | 860 | 652 | 75.81% |
| Knight's Tale | `chaucer_knt_skeat.txt` | `KnT.859`-`KnT.3108` | 2250 | 1626 | 72.27% |
| Miller's Prologue and Tale | `chaucer_mil_skeat.txt` | `MilP.3109`-`MilP.3186`, `MilT.3187`-`MilT.3854` | 746 | 571 | 76.54% |

Refs carry Skeat's continuous Group A line numbers. The Miller's Prologue passes 58 of 78 lines
and the Tale 513 of 668. The lexicon was built against the General Prologue only; the two tales
were added without tuning it, and their triage files rank the next candidates for them.

`corpus/chaucer_gp_skeat.txt` is Skeat's General Prologue (860 lines). The committed report
records the validator's verdict per line (652/860 pass, 75.81%) and the manifest carries the
same totals; tests fail if either drifts. Source threads record `ingest` with 0 lines and a
reason because their bodies are not locally recoverable, so there is no per-thread pass rate.

`triage-corpus` asks, for each word in a failing line, how many corpus lines would flip if the
lexicon dropped its final -e or one syllable (net of lines it would break). It ranks evidence for
the next lexicon entries; the validator is the oracle, so a candidate still needs checking
against the edition before it is added. `were` with no final -e was the first
candidate and is now a lexicon entry (631 -> 643 lines). Counting `ever` as one syllable adds
five more passing lines (GP.50, 335, 588, 622 and 732). GP.832 passes with either reading.
Skeat describes this contraction in his [note on B.277](https://www.gutenberg.org/files/43016/43016-h/43016-h.htm).
`loved` as one syllable (Skeat prints the disyllabic preterite as `lovede`, so the spelling
marks the difference) adds four more (GP.206, 334, 533, 634). The first candidate in the
refreshed triage is `many` (8 fixed, 2 broken). The first that breaks nothing is now `lordinges`
(syncope, 3 fixed).

### Edition-linked apparatus

`chaucer apparatus` shows, for a disputed reading, which witnesses attest or omit it, what each
editor did, and where each statement comes from. The first entry covers the Friar's two lines
`GP.252b` / `GP.252c` (Hengwrt has them; Skeat reports the other manuscripts omit them; the
black-letter editions and Tyrwhitt carry them; the Six-Text edition prints them uncounted). Every
report is Skeat's wording from the *Notes* volume, with a locator (the one inference is marked); no manuscript image or later
edition has been collated, and the entry says so. `--corpus corpus/chaucer_gp_skeat.txt` fails if a
disputed line is missing or reads differently. `corpus/chaucer_apparatus_gp252.html` is the page; a
test verifies it matches a fresh render. Add witnesses only with a source and locator.

### Variant readings and passage validation

Methods, references, and what is and is not implemented: [`docs/validation-methods.md`](docs/validation-methods.md).

`chaucer variants` prints the variant readings recorded in `src/chaucer/data/variants.json`
(schema `chaucer.variants/1`): for 32 variation units in 30 General Prologue lines, the reading of
each manuscript as Skeat's textual footnote reports it (sigla `E`, `Hn` (alias `Hg`), `Cm`, `Cp`,
`Pt`, `Ln`, `Hl`, and Skeat's group `rest`), what Skeat and the Riverside print, whether Skeat
emends, a verbatim quote and locator for every claim, and a confidence level (28 `high`, 4
`medium`; each level is defined in the file). Filters: `--ref`, `--witness` (siglum or alias),
`--min-confidence`, `--editions-differ`. `--corpus FILE` fails (exit 2) if any entry's Skeat line
no longer equals the corpus line. `scripts/build_gp_variants.py` rebuilds the file from the pinned,
checksummed sources and aborts if any quote is not found verbatim. Manuscript readings are
Skeat's reports; no manuscript was consulted directly.

`chaucer validate-passage FILE` scores a Middle English verse passage (plain lines, or
`ref<TAB>text` rows; `-` reads stdin) against a reference corpus (default
`corpus/chaucer_gp_skeat.txt`, `--corpus` to change) on five criteria, each reported separately
with its score, counts, the same measurement on the corpus, and what it can and cannot show:

| Criterion | Score | Corpus baseline |
|-----------|-------|-----------------|
| `metre` | share of lines the existing scansion validator accepts | 0.7581 |
| `final_e` | share of -e-relevant tokens spelt as the corpus spells them (with sounded -e per line) | 0.3628 sounded -e per line |
| `rhyme` | share of couplet rhyme pairs attested as couplets in the corpus (with an IPA rhyme check) | IPA check agrees on 0.9047 of the corpus couplets |
| `vocabulary` | share of word tokens attested in the corpus | 1,798 forms |
| `line_length` | 1 minus the total variation distance of syllables-per-line distributions | 10: 35%, 11: 49%, 12: 14% |

There is no combined score, and lines identical to corpus lines are flagged first. None of the
criteria measures authorship or quality; `--format json` gives the full report.

### Scholarly tale orders and filters

`src/chaucer/data/tale_orders.json` catalogues all 26 surviving *Canterbury Tales* works (General
Prologue, 24 tales, and Retraction), 10 unassigned General Prologue pilgrims, and 6 orders:
Ellesmere / Tyrwhitt / Riverside (`ellesmere`), Bradshaw / Chaucer Society / Skeat
(`bradshaw-skeat`), the Bradshaw shift applied alone to Ellesmere (`bradshaw-shift`, kind `derived`),
Hengwrt as bound (`hengwrt`), Manly & Rickert's reconstructed Hengwrt (`hengwrt-reconstructed`),
and Harley MS 7334 (`harley-7334`). Orders and sources carry an optional `uncertain` list: claims
that were not verified (page numbers, datings, attributions) are recorded there instead of
being stated as fact.

`chaucer compare-orders` runs those orders in parallel, checks Kent roadside references
(`Southwark` → `Deptford / Greenwich` → `Rochester` → `Sittingbourne` → `Boughton-under-Blee` →
`Bobbe-up-and-doun`) for geographic monotonicity, computes Kendall tau and rank shifts between
every pair, and supports both linguistic filter-sets (`--form`, `--verse-form`, `--linguistic`) and
narrative filter-sets (`--kind`, `--genre`, `--completion`, `--theme`, `--roadside-only`).
`corpus/canterbury_tale_orders.html` is the self-contained comparison page for all six orders; a
test verifies it matches a fresh render.

#### Print one order, or diff two

```sh
chaucer tale-order                                   # list order ids, kinds and names
chaucer tale-order hengwrt                           # citations, notes, uncertainty, fragment runs
chaucer tale-order ellesmere bradshaw-skeat          # exactly where the two differ
chaucer tale-order ellesmere hengwrt --group-by group --format json
```

With one id, `tale-order` prints the order's citations (each with any `uncertain` note), what
distinguishes it, and its works as consecutive runs of Ellesmere fragments (`--group-by fragment`,
the default) or Chaucer Society groups (`--group-by group`). A witness that splits a fragment shows
it more than once: Hengwrt has Fragment VII twice.

With two ids, it lists works present in only one order, cuts the shared works into blocks that are
adjacent and in the same sequence in both, keeps the largest number of works in their relative order,
and reports every other block as moved, with its positions and the work before it in each order.
`ellesmere` vs `bradshaw-skeat` moves exactly two blocks: Fragment VI (Physician, Pardoner) and
Fragment VII (Shipman to Nun's Priest). `ellesmere` vs `bradshaw-shift` moves only Fragment VII.

## corpus/

Committed Group A artefacts (Skeat 1900 / Project Gutenberg #22120 via GITenberg).
Source URL, commit, checksum and retrieval date are in the packaged manifest under `corpora`, one
entry per text, with the pass totals of its report.

| File | Role |
|------|------|
| `chaucer_gp_skeat.txt` | Verse corpus: comment header, then `ref<TAB>text` rows (858 numbered lines plus Skeat's bracketed `GP.252b` / `GP.252c`) |
| `chaucer_gp_skeat.report.json` | Deterministic `ingest-corpus` report for that file |
| `chaucer_gp_skeat.report.html` | `render-report` page for the committed report |
| `chaucer_gp_skeat.triage.json` | Deterministic `triage-corpus` ranking for that file |
| `chaucer_gp_skeat.practice.html` | `practice-sheet` for GP.1–GP.12 |
| `chaucer_knt_skeat.txt` | Knight's Tale verse corpus (2250 lines, KnT.859–KnT.3108), same header and format |
| `chaucer_knt_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_knt_skeat.practice.html` | `practice-sheet` for KnT.859–KnT.870 |
| `chaucer_mil_skeat.txt` | Miller's Prologue and Tale verse corpus (746 lines, MilP.3109–MilT.3854) |
| `chaucer_mil_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_mil_skeat.practice.html` | `practice-sheet` for MilP.3109–MilP.3120 |
| `chaucer_apparatus_gp252.html` | Apparatus page for the disputed Friar lines GP.252b/c |
| `canterbury_tale_orders.html` | Self-contained parallel comparison of six scholarly tale orders |

## scripts/

Two maintenance scripts live here.

### `scripts/extract_skeat_gp.py`

Rebuilds the verse rows of a Group A section from Skeat's Project Gutenberg plain text
(`22120-8.txt`, ISO-8859-1): `gp` (General Prologue, the default), `knt` (Knight's Tale) or
`mil` (Miller's Prologue and Tale). It copies verse unchanged apart from stripping leading indent
and the right-margin line number; apparatus, rubrics, colophons and the Knight's Tale's Statius
epigraph are dropped. Printed numbers are checked against a sequential count (disagreement
aborts). Four margin numbers in the transcription disagree with the count and are recorded in the
script as (printed, actual) pairs, each accepted only on its own line: bare `690` and `700` in the
Knight's Tale (Tyrwhitt's numbers without brackets, lines 1548 and 1558) and `3353` and `3835` in
the Miller's Tale (for 3355 and 3825). Bracketed spurious lines keep refs like `GP.252b` and
sit outside the count. Output is `ref<TAB>text` lines on stdout (no comment header).

Obtain the upstream file at the commit recorded in the manifest, then extract:

```sh
curl -fsSL -o 22120-8.txt \
  "https://raw.githubusercontent.com/GITenberg/Chaucer-s-Works-Volume-4--of-7----The-Canterbury-Tales_22120/1e7f4c2ef672531d0676159202f2f9e2520e174c/22120-8.txt"
python scripts/extract_skeat_gp.py 22120-8.txt > /tmp/chaucer_gp_skeat.verse.txt
python scripts/extract_skeat_gp.py 22120-8.txt knt > /tmp/chaucer_knt_skeat.verse.txt
python scripts/extract_skeat_gp.py 22120-8.txt mil > /tmp/chaucer_mil_skeat.verse.txt
```

Each committed corpus file is those verse rows with a provenance comment
header above them. Replacing the committed file with the script output alone would drop that
header and change the corpus SHA-256 recorded in the ingest report; keep the header when
refreshing. `tests/test_group_a_corpora.py` checks every text's refs, header, manifest totals and
committed artefacts against fresh runs.

### `scripts/build_gp_variants.py`

Rebuilds `src/chaucer/data/variants.json` from the hand-chosen variation units it lists. It takes
Skeat's volumes 4 and 5 (Project Gutenberg #22120 and #43016, converted to UTF-8), a plain-text
rendering of the archived Harvard Riverside page (`<line number>  <text>` rows), the corpus and an
output path; the pinned URLs and checksums are in its `sources` block. Every quoted footnote and
note must be found verbatim (whitespace squashed) or the script aborts.

## Verification status

On 2026-12-01 the Knight's Tale and Miller's Prologue and Tale corpora passed `ruff check .`,
`ruff format --check .` and all 294 tests locally on Python 3.11 with
`PYTHONPATH=src python3 -m pytest -q`. Both extractions reproduce the committed verse rows from
`22120-8.txt` (SHA-256 `2506000b…0db`), and re-running the General Prologue extraction gives the
committed rows unchanged.

On 2026-11-30 the `ever` entry passed lint, formatting and tests on Python 3.11, 3.12
and 3.13 in [CI run 46446020793](https://github.com/4444J99/chaucer/actions/runs/46446020793).
Both Ruff checks and all 251 tests also passed locally on Python 3.15.2 with
`PYTHONPATH=src python3 -m pytest -q`.

On 2026-12-01 the variants apparatus and passage validation passed both Ruff checks and all 312
tests locally on Python 3.11.18. The rebuild script reproduced `variants.json` byte for byte from
Skeat's volumes 4 and 5 (SHA-256 matching the recorded checksums); the Riverside page could not be
re-fetched that day, so the Riverside lines were checked only for internal consistency.

## Owner decisions open

- **LICENSE**: not chosen. No license file is shipped and `pyproject.toml` declares
  "Proprietary - owner decision pending"; until the owner picks one, all rights are reserved.
- Whether the repository stays private.
