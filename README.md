# chaucer

**Scope.** Middle English scansion, transcription and reading of Chaucer's Canterbury Tales: a
phonological transcriber, a final -e scansion validator, corpus ingestion of Skeat's General
Prologue, Knight's, Miller's, Reeve's and Cook's Prologues and Tales (all of Fragment I) and the
Man of Law's Introduction, Prologue, Tale and Epilogue (Fragment II, in rhyme royal), Fragments
III-V (Skeat's Groups D, E and F: the Wife of Bath, Friar, Summoner, Clerk, Merchant, Squire and
Franklin) and Fragments VI-X (Skeat's Groups C, B from the Shipman on, G, H and I: the Physician,
Pardoner, Shipman, Prioress, Sir Thopas, Melibee, Monk, Nun's Priest, Second Nun, Canon's Yeoman,
Manciple and Parson, and the Retraction), so the whole of the Canterbury Tales, with rhyme royal,
the Monk's eight-line stanza and Sir Thopas's tail-rhyme read in their own forms and the prose of
Melibee, the Parson's Tale and the Retraction kept but not scanned; beside the Tales, Troilus and
Criseyde Book I and fifteen short poems from Skeat's other volumes, scanned, indexed for rhyme,
glossed and compared form by form with the couplets; lexicon triage over failing
lines, HTML
report and practice-sheet renderers, sourced tale orders, an edition-linked apparatus, variant
readings and passage validation, and a pipeline that plans, drafts and scores labelled machine
reconstructions of the tales Chaucer planned and did not write (no generated text is presented as
his or as the owner's). It is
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
| Corpus ingestion (validator over a verse file, JSON report, per-part rates; rhyme royal, sixain, Monk's stanza and tail-rhyme stanzas, each line scanned against its own metre; prose kept apart and not scanned) | `chaucer.corpus` | implemented |
| Failure causes (every failing line classified: final -e, elision, lexicon, headless, broken-backed, variant, irregular) | `chaucer.failures` | implemented |
| Lexicon triage (rank syncope / no-final-e candidates) | `chaucer.triage` | implemented |
| Corpus report as HTML (verdicts and final -e marked per word) | `chaucer.render` | implemented |
| Printable handwriting-practice sheet (ruled rows, tracing model) | `chaucer.practice` | implemented |
| Scholarly tale-order catalogue and comparator | `chaucer.orders` | implemented |
| Cited language and narrative filters over a tale order (genre, verse form, teller's estate, link evidence, completeness) | `chaucer.order_filters`, `src/chaucer/data/tale_filters.json` | implemented |
| Edition-linked apparatus (witnesses and editorial decisions for a disputed reading) | `chaucer.apparatus`, `src/chaucer/data/apparatus.json` | implemented (four entries: GP.49, GP.60, GP.179 and GP.252b/c) |
| Variant readings per line (manuscript sigla, editions, quoted evidence, confidence) | `chaucer.variants`, `src/chaucer/data/variants.json` | implemented (39 General Prologue units) |
| Passage validation (six separate evidence criteria, no combined score) | `chaucer.validation` | implemented |
| Stress check (word stress against the iambic line and its cited variations; corpus baseline) | `chaucer.stress` | implemented (transcriber's heuristic stress) |
| Reconstruction pipeline, step 1 (missing-tale ledger, daily brief, labelled-reconstruction check) | `chaucer.reconstruct`, `src/chaucer/data/reconstruction.json` | implemented |
| Reconstruction pipeline, step 2 (evidence dossier, tale plan and source-bound composition) | `chaucer.compose`, `chaucer.fidelity`, `src/chaucer/data/composition.json` | plans 101 slots; drafts refused until every narrative beat has a reviewed passage |
| Daily reconstruction run (date picks the pilgrim; draft, evidence and validation in a dated folder; manually dispatched workflow opens a PR; daily schedule paused) | `chaucer.daily`, `.github/workflows/daily-reconstruction.yml` | implemented |
| Reconstruction scoreboard (every reconstructed line in the repository re-scored by the validation instrument; per pilgrim: lines, passing, failing by named reason; the ten weakest lines with their reasons; every line labelled a modern machine reconstruction) | `chaucer.scoreboard`, `docs/RECONSTRUCTION_SCOREBOARD.md` | implemented (page generated; a test keeps it current) |
| Read-aloud reader (per-line IPA, final -e, syllable pattern, verdict, optional literal gloss line, synthesised playback, phoneme key; a word panel with gloss, part of speech, senses, other lines, rhyme and scansion in the line, by mouse, touch or keyboard; report of unglossed words) | `chaucer.reader`, `chaucer.speech`, `corpus/reader/unglossed.tsv` | implemented (mechanical approximation) |
| Glossary (every corpus form with its lines; gloss only where sure; lookup, printable pages, reader hover/tap) | `chaucer.glossary`, `src/chaucer/data/glossary_seed.tsv` | implemented (seed covers 85.92% of tokens; 661 glosses cited to Skeat's Glossarial Index) |
| Sources and analogues of every tale (author, work, language, date, relationship, citations, uncertainty), and quoted corpus evidence for the ten pilgrims who tell no tale | `chaucer.sources`, `src/chaucer/data/sources_analogues.json` | implemented (78 entries over 24 tales; 10 pilgrims; every recorded uncertainty checked against pinned printed volumes) |
| Project status (every text's lines, pass rate and failure causes; lexicon, glossary, apparatus, orders, reconstruction runs; what each of the four asks has and lacks) | `chaucer.status`, `docs/STATUS.md` | implemented (page generated from the data; a test keeps it current) |
| Vocabulary study lists (per tale, the forms no earlier tale in a chosen order used, by frequency, with gloss and first line; printable pages, JSON and TSV; Troilus Book I and the short poems read after the Tales) | `chaucer.vocabulary`, `corpus/vocabulary/`, `corpus/other/vocabulary/` | implemented (Ellesmere order committed; 27 texts) |
| Rhyme index (every rhyme pair by rhyme sound; rhyme evidence for final -e checked against the lexicon) | `chaucer.rhyme` | implemented |
| Consistency suite (corpus, glossary, rhyme index and scansion reports agree; numbering continuous and as the headers cite it; no duplicate lines except Chaucer's listed refrains and repetitions) | `chaucer.consistency`, `src/chaucer/data/repeated_lines.json`, `corpus/glossary/unglossed.json` | implemented (no problems found in the committed data) |
| Pronunciation (an IPA line for every corpus line by cited rules: pre-Great-Vowel-Shift vowels, consonant clusters, final -e as the scansion decides; conflicting lines listed, not guessed; coverage per text) | `chaucer.pronunciation`, `corpus/ipa/`, `corpus/other/ipa/` | implemented (Tales 19,337 lines, 83.46% covered; Troilus I and the short poems 1,882 lines, 84.01%) |
| Troilus and Criseyde Book I and the short poems (Skeat's vols. 2 and 1, in the corpus format; reports, rhyme index, glossary; the `lyric` form for stanzas declared one by one; a reader with each stanza's form and rhyme scheme marked from the rhyme index) | `scripts/extract_skeat_minor.py`, `corpus/chaucer_tc1_skeat.txt`, `corpus/chaucer_short_skeat.txt`, `corpus/other/` | implemented (1,092 + 790 lines) |
| Metrical profile by form (the Tales by form, Troilus I and the short poems against the couplets) | `chaucer.forms`, `corpus/forms/` | implemented (measurements only) |
| Metrical profile (per text: regular, headless and broken-backed lines, feminine endings, enjambment, elision and final -e rates, rhyme-word repetition; how each text differs) | `chaucer.metrics`, `docs/metrical-profile-methods.md` | implemented (measurements only) |
| Manuscript collation (Hengwrt against Ellesmere, General Prologue: both transcribed from Furnivall's 1868 prints and proofed against the scans; every substantive variant, the reading the corpus prints, and each variant's effect on scansion and rhyme; a variants view in the reader) | `chaucer.collation`, `src/chaucer/data/witnesses/`, `corpus/collation/` | implemented (General Prologue: 115 units on 108 lines) |
| Graded reading course through the General Prologue (40 printable lessons: passage with final -e and IPA, new words with glosses, pronunciation and metrical points, self-check questions answered from the data), continued through the Knight's Tale (90 lessons) the Miller's Prologue and Tale (29 lessons; earlier material counts as met) and the Reeve's Prologue and Tale (20 lessons, answering the Miller's; all three earlier courses count as met) and the Cook's Prologue and Tale (5 lessons, completing Fragment I; all four earlier courses count as met) | `chaucer.course`, `corpus/course/`, `corpus/course/knt/`, `corpus/course/mil/`, `corpus/course/rv/`, `corpus/course/ck/` | implemented |
| One static site (reader, reading courses, glossary, vocabulary, rhyme index, metrical profiles, pronunciation, sources and analogues, variants, tale orders, reconstructions, status page; cross-linked, offline) and its link checker | `chaucer.site` | implemented (built to `site/`, not committed) |
| Regenerate every committed artefact in dependency order (reports, triage, report pages, practice sheets, collation, rhyme index, glossary, reader, IPA, vocabulary, metre, forms, course, orders, apparatus, ledger, reconstructions, scoreboard, status), with `--check`; worker instructions | `chaucer.regenerate`, `CLAUDE.md` | implemented (22 steps, 421 files) |
| Release readiness (`chaucer --version`, changelog, release checklist; a read-only workflow that builds the wheel, sdist and site with its link check and uploads them as workflow artifacts, publishing nothing) | `CHANGELOG.md`, `docs/RELEASING.md`, `.github/workflows/release-bundle.yml` | implemented (0.1.0 not tagged; publishing is an owner decision) |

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

It validates syllable count and final -e behaviour. It does not verify the stress pattern; the
separate `stress` criterion of `validate-passage` does (see "Validation: stress" below).
Only plain -e is elided; `-es -ed -en -eth` always count. Lines needing syncope or a homograph
choice take a lexicon entry (the General Prologue fixture does this for `ye`, "eye").

## Install

Requires Python 3.11+. From the repository root:

```sh
uv venv && uv pip install -e ".[dev]"
```

That installs the `chaucer` console script (see `pyproject.toml` `[project.scripts]`).

## Use

Working on the repository (person or agent): read [`CLAUDE.md`](CLAUDE.md) first. After any
change to the corpus, the lexicon, the data or a renderer, `chaucer regenerate` rebuilds every
committed generated artefact in dependency order (`--check` lists what differs without writing
and exits 1; `--list` prints every artefact with its command and the test that compares it).

The state of the whole project is in [`docs/STATUS.md`](docs/STATUS.md), generated by
`chaucer status -o docs/STATUS.md` (plain `chaucer status` prints a summary, `--format json` the
full counts). Every figure on that page is counted from the committed code and data: each corpus
text's lines, metrical pass rate and failure causes (from its committed report, which must match
the text's checksum), the lexicon, the glossary coverage, the apparatus and variant readings, the
tale orders and filters, the sources and analogues, and the reconstruction ledger and every run so
far. It ends with what each of the owner's four asks (read aloud in the original, tale orders,
reconstruction, validation) has and lacks, each statement derived from those counts. A test fails
when the committed page differs from a fresh render, so regenerate it in any change that alters
the data; the daily reconstruction workflow does so in its pull request.

```sh
chaucer status                                   # summary in the terminal
chaucer status -o docs/STATUS.md                 # regenerate the page
chaucer scan "Whan that Aprille with his shoures soote"
chaucer transcribe "nyght sweete"
chaucer manifest --check
chaucer ingest-corpus corpus/chaucer_gp_skeat.txt -o corpus/chaucer_gp_skeat.report.json
chaucer failure-causes corpus/chaucer_*_skeat.txt          # counts per cause per text
chaucer failure-causes corpus/chaucer_gp_skeat.txt --cause headless --list
chaucer triage-corpus corpus/chaucer_gp_skeat.txt -o corpus/chaucer_gp_skeat.triage.json
chaucer render-report corpus/chaucer_gp_skeat.report.json -o corpus/chaucer_gp_skeat.report.html
chaucer practice-sheet corpus/chaucer_gp_skeat.txt --start GP.1 --count 12 -o corpus/chaucer_gp_skeat.practice.html
chaucer ingest-corpus corpus/chaucer_knt_skeat.txt -o corpus/chaucer_knt_skeat.report.json   # likewise for every committed text
chaucer compare-orders --orders ellesmere bradshaw-skeat hengwrt
chaucer compare-orders --theme marriage-group --format json
chaucer compare-orders --format html -o corpus/canterbury_tale_orders.html
chaucer tale-order ellesmere bradshaw-skeat
chaucer tale-order ellesmere --genre fabliau --estate clergy
chaucer tale-order ellesmere hengwrt --link floating
chaucer tale-order --format html -o corpus/tale_order_filters.html
chaucer reconstruct-plan --format html -o corpus/missing_tales_ledger.html
chaucer reconstruct-brief --date 2026-12-01
chaucer check-reconstruction my_reconstruction.txt --min-pass-rate 0.8
chaucer reconstruct-tale --pilgrim plowman -o corpus/reconstructions/plowman.outbound-1.txt
chaucer reconstruct-tale --date 2026-12-09 --format text
chaucer reconstruct-tale --pilgrim clerk --format text   # a teller with a tale: rhyme royal, tale cited
chaucer reconstruct-tale --pilgrim knight --slot knight.homeward-2
chaucer reconstruct --daily --date 2026-12-01   # refuses: narrative beats are not reviewed
chaucer reconstruct-full                         # writes corpus/reconstructions/full/2026-12-01/
chaucer reconstruct-full --tale plowman.outbound-1.full     # writes .../full/2026-12-01-plowman/
chaucer reconstruct-full --tale carpenter.outbound-1.full   # writes .../full/2026-12-01-carpenter/
```

`chaucer check-couplets` (`chaucer.couplets`) is the drafting aid for the full tales: it reads a
file of candidate couplets (`@ slot-id` blocks of `line | line` variants), checks each variant
against the same gates `reconstruct-full` applies (`validation.validate_passage` and
`fulltale.line_failures`, the profile built once from the committed Tales texts, plus a refusal of
a copied corpus couplet), reports every failing criterion, and picks the first passing variant per
slot. `--partners WORD` lists the attested rhyme partners of a word from
`profile_corpus(...).rhyme_pairs`; `--chosen` prints only the picked couplets; `--format json`
gives the full result. It checks verse and writes none, reads corpus data only, and exits 1 when a
slot has no passing variant. Any verse it is given stays a modern machine reconstruction.

```sh
chaucer check-couplets drafts.txt --chosen
chaucer check-couplets --partners day --partners knight
chaucer scoreboard -o docs/RECONSTRUCTION_SCOREBOARD.md   # every reconstructed line re-scored, one page
chaucer variants --ref GP.60 --corpus corpus/chaucer_gp_skeat.txt
chaucer variants --witness Hl --editions-differ --format json
chaucer collate                              # Hengwrt against Ellesmere: every substantive variant
chaucer collate --ref GP.850                 # one line's units, corpus reading, syllables, rhyme
chaucer collate --format json -o corpus/collation/gp_hengwrt_ellesmere.json
chaucer validate-passage passage.txt                      # or - for stdin
chaucer read-aloud corpus/chaucer_{gp,knt,mil,rv,ck,ml,wb,fr,sum,cl,mer,sq,fkl,phy,pard,shp,pri,th,mel,mk,npt,sn,cy,mcp,pars}_skeat.txt -o corpus/reader
chaucer speak "Whan that Aprille with his shoures soote" -o gp1.wav
chaucer pronounce                           # writes corpus/ipa/: cited IPA for every corpus line
chaucer pronounce --line "Whan that Aprille with his shoures sote"   # one line, with each word's rules
chaucer glossary -o corpus/glossary          # printable glossary per text, plus glossary.json
chaucer gloss Whan droghte                   # gloss (if sure) and every line a form occurs on
chaucer vocabulary                           # writes corpus/vocabulary/: a study list per tale
chaucer vocabulary --order hengwrt --format text --top 5   # another order, in the terminal
chaucer rhyme-index -o corpus/rhyme         # every rhyme pair by sound, with final -e evidence
chaucer rhymes were nose                     # a word's rhyme sound, pairs and -e evidence
chaucer rhyme-evidence                       # the lexicon's final -e decisions against the rhymes
chaucer metrical-profile                     # writes corpus/metre/: the same measurements per text
chaucer metrical-profile --format text       # the comparison table in the terminal
chaucer ingest-corpus corpus/chaucer_tc1_skeat.txt -o corpus/chaucer_tc1_skeat.report.json   # and chaucer_short_skeat
chaucer rhyme-index corpus/chaucer_tc1_skeat.txt corpus/chaucer_short_skeat.txt -o corpus/other/rhyme
chaucer glossary corpus/chaucer_tc1_skeat.txt corpus/chaucer_short_skeat.txt -o corpus/other/glossary
chaucer pronounce corpus/chaucer_tc1_skeat.txt corpus/chaucer_short_skeat.txt -o corpus/other/ipa
chaucer vocabulary corpus/chaucer_tc1_skeat.txt corpus/chaucer_short_skeat.txt -o corpus/other/vocabulary   # after the Tales
chaucer compare-forms                         # writes corpus/forms/: the profile by work and form
chaucer check-fixtures tests/fixtures/gp_opening.json   # add lines, get pass/fail
chaucer consistency                          # corpus, glossary, rhyme index and scansion agree
chaucer consistency --write-unglossed        # rewrite corpus/glossary/unglossed.json first
chaucer course                               # writes corpus/course/: graded General Prologue lessons
chaucer course --text knt                    # writes corpus/course/knt/: the Knight's Tale, continuing it
chaucer course --text mil                    # writes corpus/course/mil/: the Miller's, continuing both
chaucer course --text rv                     # writes corpus/course/rv/: the Reeve's, continuing all three
chaucer course --text ck                     # writes corpus/course/ck/: the Cook's, continuing all four
chaucer regenerate                           # every committed artefact rebuilt in order (--check: list what differs)
chaucer build-site                           # writes site/: every page in one offline site, links checked
chaucer check-site site                      # the link check alone, over a built site
pytest && ruff check . && ruff format --check .
```

Tests in `tests/` scan General Prologue lines 1-11 (`tests/fixtures/gp_opening.json`),
whose expected counts and final -e statuses were derived by hand before the engine ran.

### A graded reading course through the General Prologue

`chaucer course` writes `corpus/course/`: `index.html`, one printable page per lesson
(`lesson-01.html` ... `lesson-40.html`) and `course.json`, the same data. The
860 lines of the General Prologue are split into 40 passages, in order, each
line in exactly one: the pilgrim portraits recorded in `src/chaucer/data/reconstruction.json`
and the narrative between them, a span under 6 lines joined to its neighbour (the Nun and the
three priests go with the Prioress) and a span over 30 lines (`--max-lines`) cut at a sentence
end that closes a rhyme pair, nearest an even split. Each lesson gives:

- **the passage**, every line with its final -e marked as the validator reads it, its IPA by the
  cited rules (the same as `corpus/ipa/gp.tsv`), its syllable count and verdict, and a link to the
  read-aloud reader;
- **new words**: every form of the passage that no earlier lesson used, most frequent in the
  General Prologue first, with the seed glossary's lemma, part of speech and gloss or *needs
  verification* (nothing guessed), and the share of the passage's words already met (0% in lesson
  1, rising past 80% by the end);
- **pronunciation points**: each rule of `chaucer.pronunciation` the passage uses for the first time
  in the course (45 of the 48 rules over the course), with what it reads and
  writes, its citations and its first word here; the rules met again; every line whose
  transcription the rules leave open;
- **metrical points**: lines that scan, masculine and feminine endings, final -e's sounded, elided
  before a vowel or h and kept at the line end, each failing line with its diagnosed cause from the
  committed report, rhyme pairs by kind, and the metrical features met for the first time;
- **check yourself**: four to seven questions (245 in all): the syllables and ending of
  a line, whether a final -e is sounded, a gloss, a transcription and its rule, a rhyme and its
  kind, a failing line's cause. The answers follow on a new printed sheet, each naming the data it
  is read from (scansion report, scansion, glossary seed, pronunciation rules, rhyme index).

`tests/test_course.py` checks that every line is in exactly one lesson, in order; that each new
word is new and carries the seed's gloss, each rule is introduced once with an example that uses
it, the IPA equals `corpus/ipa/gp.tsv` and the verdicts and causes equal the committed report;
that the answers match the data; and that the committed pages equal a fresh build (same input,
same bytes). Rerun `chaucer course` after changing the glossary seed, the lexicon or the report.

### The course continued: the Knight's Tale

`chaucer course --text knt` writes `corpus/course/knt/` in the same form (`index.html`,
`lesson-01.html` ... `lesson-90.html`, `course.json`). The Knight's Tale is the next text in every
recorded order (`ellesmere`, `hengwrt`, `bradshaw-skeat`), so the course continues the General
Prologue one: every word form (1,798), pronunciation rule (45) and metrical feature (11) the GP
course introduces counts as met, and a Knight's lesson introduces only what is new after it
(1,994 new forms over the 90 lessons; 77.9% of the words of lesson 1 are already known; one rule, `gn`,
word-initial gn sounded [gn] in *Gnawinge*, KnT.2507, and one metrical feature, the broken-backed
line, first at KnT.1322, are new). The 2,250 lines (KnT.859-3108) follow
Skeat's four parts, which his rubrics close before A 1355, A 1881 and A 2483 ("EXPLICIT PRIMA PARS.
SEQUITUR PARS SECUNDA." and so on; read in Project Gutenberg #22120, the file the corpus header
pins). Each part is cut at closes of rhyme pairs into passages of 6 to 30 lines (`--max-lines`):
as few cuts outside a sentence end as can be, then as few lessons as that allows, then as even as
they can be. Four cuts fall mid-sentence (KnT.1484, 1932, 2692, 2932), where no sentence ends on a
couplet within 30 lines; the index names them. Where a lesson brings no new rule, its
pronunciation question asks for the transcription of its first new word and the rules that give
it. The index lists both courses and the parts; lesson 1 links back to the General Prologue
course. The General Prologue course is unchanged, byte for byte.

`tests/test_course.py` checks the Knight's course as it checks the first: every line in exactly
one lesson, in order, no lesson across a part boundary, every cut at a rhyme pair's close; new
words new across both courses (none met in the GP course, none twice) with the seed's gloss; rules
and features new across both; the IPA equal to `corpus/ipa/knt.tsv`; verdicts and causes equal to
the committed report; the answers equal to the data; and the committed pages equal to a fresh
build.

### The course continued: the Reeve's Prologue and Tale

`chaucer course --text rv` writes `corpus/course/rv/` in the same form (`index.html`,
`lesson-01.html` ... `lesson-20.html`, `course.json`). The Reeve's Tale answers the Miller's and
follows it in every recorded tale order, so the course continues all three earlier ones: every
word form, pronunciation rule and metrical feature the General Prologue, Knight's and Miller's
courses introduce counts as met, and a Reeve's lesson introduces only what is new after them
(364 new forms over the 20 lessons; 86.1% of the words of lesson 1 are already known; no
pronunciation rule and no metrical feature is new). The 470 lines (RvP.3855-RvT.4324) follow
Skeat's two divisions, the Prologue (RvP.3855-3920) and the Tale (RvT.3921-4324), cut at closes of
rhyme pairs into passages of at most 30 lines, with no cut inside a sentence. Glosses are the seed
glossary's, shown only where it cites a printed source; other forms are marked *needs
verification*. The earlier courses' contents pages now list the Reeve's course; their lessons are
unchanged. `tests/test_course.py` checks the Reeve's course as it checks the Miller's: every
line in exactly one lesson, in order; nothing re-introduced from the three earlier courses;
citation-only glosses; and the committed pages equal to a fresh build.

### The course continued: the Cook's Prologue and Tale

`chaucer course --text ck` writes `corpus/course/ck/` in the same form (`index.html`,
`lesson-01.html` ... `lesson-05.html`, `course.json`). The Cook's Tale follows the Reeve's in every
recorded tale order and ends Fragment I, so the course continues all four earlier ones: whatever
the General Prologue, Knight's, Miller's and Reeve's courses introduce counts as met, and a Cook's
lesson introduces only what is new after them. The 98 lines (CkP.4325-CkT.4422) follow Skeat's two
divisions, the Prologue (CkP.4325-4364) and the Tale (CkT.4365-4422; Skeat leaves it unfinished
and the Tale of Gamelyn is not included), cut at closes of rhyme pairs into passages of at most 30
lines. Glosses are the seed glossary's, shown only where it cites a printed source; other forms
are marked *needs verification*. The earlier courses' contents pages now list the Cook's course;
their lessons are unchanged. `tests/test_course.py` checks it as it checks the Reeve's: every line
in exactly one lesson, in order; nothing re-introduced from the four earlier courses;
citation-only glosses; each failing line's verdict and evidence equal to the committed report; and
the committed pages equal to a fresh build.

### One static site

```sh
chaucer build-site            # writes site/ and checks its links; open site/index.html
```

`chaucer build-site` (`--root` the repository, default `.`; `-o` the output directory, default
`site/`) gathers every page the project has into one tree that opens from the file system and
fetches nothing: no page, script, style or font is loaded from the network. Each page carries a
navigation bar to every section, and the home page links each text to its reader page, glossary,
vocabulary list, scansion report, practice sheet and IPA table:

| Site path | What | From |
|-----------|------|------|
| `index.html`, `files.html` | Home (sections, and each text in every view); every file in the site | rendered here |
| `reader/` | The read-aloud reader for the 25 Tales texts, `unglossed.tsv` | `corpus/reader/` |
| `other/reader/` | The reader for Troilus Book I and the short poems, each stanza named by its form with its rhyme scheme marked from the rhyme index (the printable glossaries in `corpus/other/glossary/` link to it) | rendered here from `corpus/chaucer_tc1_skeat.txt`, `chaucer_short_skeat.txt` |
| `course/`, `course/knt/`, `course/mil/` | The graded reading courses through the General Prologue, Knight's Tale and Miller's Prologue and Tale (the home page and navigation link them) | `corpus/course/` |
| `glossary/`, `other/glossary/` | The printable glossaries and `glossary.json`, with an index page | `corpus/glossary/`, `corpus/other/glossary/` |
| `vocabulary/`, `other/vocabulary/` | The study lists per tale; those of Troilus Book I and the short poems, read after the Tales | `corpus/vocabulary/`, `corpus/other/vocabulary/` |
| `rhyme/`, `other/rhyme/` | The rhyme indexes | `corpus/rhyme/`, `corpus/other/rhyme/` |
| `metre/`, `forms/` | The metrical profile by text and by form | `corpus/metre/`, `corpus/forms/` |
| `ipa/`, `other/ipa/` | The IPA tables per text and the pronunciation reports as pages | `corpus/ipa/`, `corpus/other/ipa/` (each `report.md` rendered) |
| `reports/`, `practice/` | The scansion report page and practice sheet of each text (Troilus and the short poems get report pages rendered from their committed reports) | `corpus/*.report.html`, `*.report.json`, `*.practice.html` |
| `sources/` | Sources and analogues of every tale, and the pilgrims who tell no tale, every corpus quotation linked to its line in the reader | rendered here from `src/chaucer/data/sources_analogues.json` |
| `variants/` | Every variant reading with its witnesses, editions and quoted evidence, lines linked to the reader; the GP.252b/c and GP.60 apparatus pages (`corpus/chaucer_apparatus_gp252.html`, `corpus/chaucer_apparatus_gp-60-aryve-armee.html`) | rendered here from `src/chaucer/data/variants.json`; `corpus/chaucer_apparatus_gp252.html`, `corpus/chaucer_apparatus_gp-60-aryve-armee.html` |
| `orders/` | The tale-order comparison and the filters page | `corpus/canterbury_tale_orders.html`, `corpus/tale_order_filters.html` |
| `reconstructions/` | The missing-tales ledger and every reconstruction run (labelled machine reconstruction) | `corpus/missing_tales_ledger.html`, `corpus/reconstructions/` |
| `status/` | The project status page | `docs/STATUS.md` rendered |

Committed pages are copied byte for byte apart from the navigation bar inserted after `<body>`
(each is kept equal to a fresh build by its own test, so a copy is a rebuild); the pages with no
committed HTML form are rendered from the data. The output is deterministic: the same input gives
the same bytes. The directory is replaced on every build; a non-empty directory that the command
did not write is refused. `site/` is in `.gitignore`: build it, do not commit it (about 66 MB, 244
files).

The build ends with the link checker (`--no-check` skips it; `chaucer check-site DIR` runs it
alone), which exits 1 on any problem: every `href`, `src` and similar attribute must resolve to a
file inside the site, and a `#fragment` to an `id` in that file; no URL may have a scheme
(`http:`, `https:`, `mailto:`...) or start with `//`, leave the site with `..`, or be absolute;
no script or style may use `fetch`, `XMLHttpRequest`, `WebSocket`, `import()`, `@import` or a
`url()` with a scheme; and every file must be reachable by links from `index.html`. Links that
the reader pages build in JavaScript at run time are not checked statically. `tests/test_site.py`
builds the site with the command, runs the checker on it, checks that a second build gives the
same bytes and that copied pages equal their committed sources, and runs the checker on small
sites with one fault each.

The build also ends with an accessibility check: every page must carry a non-empty `<html lang>`
(Middle English passages are marked `lang="enm"` on the page language), a non-empty `<title>`, no
duplicate `id`, an `alt` on every `img`, an accessible name on every form control and button, no
skipped heading level, text on every link, and no event handler on an element that is not
naturally focusable. Each rule counts one named problem toward the `0 problems` total, so
`chaucer build-site` exits 1 until every page passes. It is not a full WCAG audit: contrast is not
measured. `tests/test_site.py` covers each rule with a page that breaks it and a page that passes.

### Version, changelog and releases

```sh
chaucer --version             # chaucer 0.1.0
```

The version lives in `pyproject.toml` and `src/chaucer/__init__.py`; `tests/test_release.py`
fails if they differ. The release checklist, and the steps only the owner can take (license,
visibility, where to publish), are in [`docs/RELEASING.md`](docs/RELEASING.md). The
`release-bundle` workflow (`.github/workflows/release-bundle.yml`, `permissions: contents: read`)
runs on every pull request, every push to `main`, every `v*` tag and by hand: it builds the wheel
and the sdist, installs the wheel and runs `chaucer --version`, builds the site with
`chaucer build-site` (which fails on any link-check problem) and uploads `dist` and `site` as
workflow artifacts. On a tag it first checks that the tag is `v` plus the package version. It
publishes nothing: not to PyPI, not to Pages, not as a GitHub release.

#### Changelog

[`CHANGELOG.md`](CHANGELOG.md) has one `## X.Y.Z` section per version, newest first, and its top
section names the version in `pyproject.toml` (a test checks both). The rule: a pull request
that adds, changes or removes something a user of the package or the site can see adds a line
to the top section while that version is untagged; once it is tagged (`git tag -l 'v*'`), the
next such pull request raises the version in `pyproject.toml` and `src/chaucer/__init__.py` and
starts a new top section above it.

### Reading aloud

`chaucer read-aloud FILE... -o corpus/reader` writes one self-contained page per corpus text plus
`index.html`. Open `corpus/reader/index.html` in a browser: it works offline and loads nothing.
Each verse line shows:

- the text, with each final -e marked as in the report page (counted, elided, kept at the line end);
- an optional literal word-by-word modern English gloss assembled from the glossary when every
  word in the line has a certain gloss (lines with any uncertain word show no gloss line and are
  counted; toggled on and off offline without network or script). It is a mechanical word gloss,
  not a free translation and not presented as a published translation. Across the 25 committed
  texts, 4,847 of 17,397 lines (27.86%) carry a literal gloss line and 12,550 are omitted for an
  uncertain word (for example: GP 184/860, KnT 660/2,250, Miller 223/746, Reeve 92/470, Cook
  14/98, Man of Law 321/1,190, Wife of Bath 392/1,264, Clerk 411/1,212, Merchant 412/1,228,
  Franklin 315/952, Pardoner 143/682, Canon's Yeoman 226/928; full counts per text on
  `corpus/reader/index.html`);
- the syllabified IPA from the transcriber, as spoken in the line, with an elided -e struck out;
- a syllable pattern with one mark per counted syllable: `/` for the lexically stressed syllable
  of a longer word, `x` for its other syllables, and `·` for a monosyllable. Lexical stress comes
  from the transcriber. A monosyllable's stress depends on its place in the line, and the
  validator does not check stress;
- the metrical verdict (10, or 11 with a feminine ending), with the reason when a line fails;
- a play button.

Selecting a word opens a panel at the foot of the page, built from the glossary, the rhyme index
and the scansion of that line:

- **gloss**: the lemma, part of speech and every sense the glossary gives (a form with homographs,
  such as *dede* "deed; dead" or *rote* "root; rote", lists each sense and says that lemma and part
  of speech are not given); a form the glossary does not gloss says so and links the report of
  unglossed words (below), with no guess;
- **in this line**: the word's IPA as spoken here, with a silent schwa struck out, its marks in
  the syllable pattern, which syllable bears the lexical stress (or that it is a monosyllable,
  whose stress is not checked), and what happened to its final -e (sounded, elided before a vowel
  or an h, kept at the line end, or none);
- **rhymes with**: for the last word of a rhyming line, each partner line (linked), the rhyme
  sound and the pair's kind from `chaucer rhyme-index`, and the word's rhyme evidence for its final
  -e across the texts read;
- **other lines here**: links to the other lines of the text with the same form (the first 50, then
  a count and the printable glossary), and **elsewhere**: each other text that uses the form, with
  its number of lines and a link to its first line there.

It works by mouse, touch and keyboard: click or tap a word; or Tab to the text, move from word to
word with the arrow keys (Up and Down change line, Home and End go to the ends of the line), open
the panel with Enter or Space and close it with Escape or its Close button. Only one word is a Tab
stop at a time, so Tab still moves through the page. Everything the panel shows is embedded in the
page (about 0.5-1 MB of data per long text): nothing is fetched.

`corpus/reader/unglossed.tsv` lists every word form the pages show that the glossary does not
gloss, most frequent first (form, tokens, lines, tokens per text, first line): 8,337 of the 9,657
forms, 19,228 of 136,519 tokens. It is the worklist for the glossary seed. The index page gives
the count per text and the totals.

A phoneme key at the foot of each page lists every sound the page uses, with an articulatory
description, the first word in the text that uses it, and a button that plays that word. The page
can be read without sound.

The sound comes from `chaucer.speech`, a fixed-rule additive formant synthesiser written with the
standard library only (`math`, `wave`). Every phone has a textbook formant target or a noise band.
Vowel length, stress, punctuation pauses and a falling pitch set durations and pitch. Noise is a
fixed xorshift sequence, so the same line always gives the same samples. The page carries the same
renderer in JavaScript and generates each line on click from a small plan of integers, so no audio
files are stored. A test runs both renderers on one plan and checks that they agree. `chaucer speak
LINE -o FILE.wav` writes the Python rendering as 16-bit mono WAV at 11,025 Hz. **It is a mechanical
approximation**: not a recording or a reconstruction of any speaker, and it makes no claim about
intonation. It lets you hear syllable count, vowel length and what happens to final -e. A test
checks that the committed pages equal a fresh build.

### Pronunciation: a cited IPA line for every corpus line

`chaucer pronounce` (by default over the 25 committed texts, verse and prose) writes a Middle
English IPA transcription of every corpus line, London English of about 1400, by explicit rules,
each citing its scholarly source. It writes to `corpus/ipa/`: one `<text>.tsv` per text (`ref`,
`status`, `metre`, `ipa`, `text`), `conflicts.tsv` (every listed conflict with its reason),
`pronunciation_report.json` (the rules, the sources, and the coverage and rule counts per text)
and `report.md` (the coverage per tale, a sound-pair classification of every rhyme conflict,
and the rule table, readable on GitHub).
`chaucer pronounce --line TEXT` prints one line with the rules behind each word.

The rules (`chaucer.pronunciation.RULES`) cover every decision the transcriber makes:

- **long and short vowels before the Great Vowel Shift**: `ou` [uː] (`hous` [huːs], not [haʊs]),
  `ee` [eː], `oo` [oː], long `i`/`y` [iː]; a stressed `a e i o` in an open syllable lengthened
  to [aː ɛː iː ɔː], stressed French `u` [yː], the short vowels [a ɛ ɪ ɔ ʊ], the `o` written for
  [ʊ] beside minims (`love`, `sonne`), the diphthongs, and the counted schwa of `-es -ed -en -eth`;
- **consonants and clusters**: `kn-` [kn], `gn-` [gn], `wr-` [wr] with every letter sounded,
  `gh` [ç] after a front vowel and [x] after a back one, `ng` [ŋg], `wh` [hw], `r` in every
  position, `th`/`s` voiced between vowels, soft and hard `c` and `g`, geminates; the silent `h`
  of the French loans the scansion treats as vowel-initial (`honour`);
- **word stress**: initial in native words, after an unstressed prefix, final in Romance words;
- **final -e as the scansion decides**: sounded, elided before a vowel or a weak or silent h
  (the word joined to the next with `‿`), kept at the line end; in prose by the same elision
  rules, with no metre to test them;
- **the lexicon** (syncope, French stress, homographs, clipped -e), whose entries name their own
  authority; Skeat's `Iohn`/`John` spelling variant is read identically everywhere, not repaired
  only where the name occurs in rhyme.

Each rule cites one or more of Kökeritz's *Guide to Chaucer's Pronunciation*, Davis's "Language
and Versification" in the *Riverside Chaucer*, Skeat's *Notes* (Introduction §§ 19-21), ten
Brink's *Language and Metre of Chaucer*, Jordan's *Handbook of Middle English Grammar*, Dobson's
*English Pronunciation 1500-1700*, Minkova's *Historical Phonology of English* and *History of
Final Vowels in English*, and Burnley's *Guide to Chaucer's Language*, each with a locator naming
the topic (no page numbers). Every word's graphemes are traced to a rule, and the rule's stated
output is checked against what the transcriber produced, so the catalogue and the engine cannot
drift apart. Lines where the rules conflict are listed, not guessed:

- `final_e_vs_metre`: the verse line fails its metre and a medial final -e read the other way
  would move the count toward the target; those -e's are written `(ə)`;
- `rhyme_vs_vowel_rules`: a rhyme pair ends in two different sounds under every reading of its
  final -e (`foo` [oː] / `also` [ɔ]), so the rhyme and the spelling rules disagree; the
  generated report groups these lines by their smallest differing IPA spans, gives a reference-only
  example and a heuristic label for the shape of each class (not a checked finding);
- `no_rule`: a token with no vowel letter (`xx`, `c` as numerals), left as `⟨xx⟩`.

Over the whole corpus (19,337 lines: 17,397 verse, 1,940 prose), 15,354 lines (79.40%) are
covered, with no conflict; 2,761 lines have a final -e left open by the metre, 1,425 a rhyme the
vowel rules do not make, and 6 a token no rule reads. A verse line that fails its metre for
another reason (headless, a lexicon gap) keeps its transcription and is marked `fail`. The
per-text table is in [`corpus/ipa/report.md`](corpus/ipa/report.md). Limits: the spelling cannot
tell the close and open long e and o apart (`ee`, `oo`, a lengthened `e` or `o`) or `ow` [ou]
from [uː], and a long `i` in a closed syllable (`lyf`) is read short; the rule notes say which
value is written. A test checks the committed files against a fresh build.

### Glossary

`chaucer glossary` builds a glossary over every committed corpus text (by default the 25 in
`corpus/`, the whole of the Canterbury Tales; for Melibee and the Parson's Tale only the verse
links, since prose rows are not corpus lines to the tools that read verse). It lists every distinct word form, normalised the way
the transcriber normalises it, with every line the form occurs on. A form gets a lemma, a part of
speech (left empty where the form serves more than one) and a modern English gloss **only** when
`src/chaucer/data/glossary_seed.tsv` lists it. The seed holds function words and well-known
Middle English vocabulary that the compiler was sure of. Every other form is marked
`needs verification` and has no gloss: nothing is guessed. A form with homographs in the corpus
(*dede* "deed; dead", *heer* "hair; here", *rote* "root; rote (a stringed instrument)") lists
every attested sense and leaves lemma and part of speech empty. The seed has 1,320 forms. They are
13.67% of the 9,657 distinct forms but cover 85.92% of the 136,519 word tokens (GP 83.08%, KnT
85.82%, Miller 85.78%, Reeve 83.44%, Cook 81.19%, Man of Law 85.10%, Wife of Bath 87.66%, Friar
87.37%, Summoner 85.70%, Clerk 87.79%, Merchant 87.95%, Squire 85.94%, Franklin 87.82%, Physician
87.14%, Pardoner 84.05%, Shipman 89.17%, Prioress 85.62%, Thopas 80.29%, Melibee link 85.44%, Monk
84.12%, Nun's Priest 84.20%, Second Nun 85.44%, Canon's Yeoman 85.24%, Manciple 86.69%, Parson's
Prologue 85.61%). The JSON and every page report these shares.

The first 659 rows were compiled before a printed glossary was pinned and carry no source. The
other 661, the unglossed forms worked down by token frequency, carry a fifth column, `source`,
citing the entry of Skeat's Glossarial Index or Index of Proper Names (*The Complete Works of
Geoffrey Chaucer*, vol. 6, 1894) each gloss was checked against: page, headword as the scan
prints it, and the line of the pinned file, e.g. `Skeat 1894 vol. 6, Glossarial Index, p. 92,
s.v. Fader (line 19816)`; a form whose senses come from several entries cites each, joined by
` | `. `src/chaucer/data/glossary_sources.json` (module `chaucer.glossary_source`) pins the
Internet Archive OCR text of the volume by URL and SHA-256, the line range of each index, and the
running heads that fix each cited page. A page is given only where the scan settles it: a legible
page number in the rising run of numbers, or an illegible one counted between legible heads with no
head lost in between; where the scan lost a running head the citation gives the pages the line
must lie on (`pp. 36-37`, 70 of the 801 citations). `corpus/printed/skeat-1894-vol6.txt` keeps the
cited lines and those heads, so the tests check every citation without the network;
`scripts/check_printed_sources.py` checks them against the full pinned file. Name glosses say who
is named as the tale's text shows; the index confirms the name. 39 forms checked against the index
and not settled by it (an entry the scan does not print legibly, or one that does not cover every
sense the Tales use) stay unglossed and are listed with the reason in
`src/chaucer/data/glossary_unsettled.tsv`. The glossary JSON gives each entry's `source` and the
cited totals (`cited`), the printable pages a Source column, and `chaucer gloss` a `source:` line.

- `corpus/glossary/glossary.json`: all entries, one per line, with occurrences and coverage.
- `corpus/glossary/{gp,knt,mil,rv,ck,ml,wb,fr,sum,cl,mer,sq,fkl,phy,pard,shp,pri,th,mel,mk,npt,sn,cy,mcp,pars}.html`: a printable glossary per text (print stylesheet included),
  with every form, its gloss or the verification mark, and the refs of every line it occurs on.
- `chaucer gloss WORD...`: a lookup for any spelling that normalises to a corpus form. It gives
  the gloss (or says the form needs verification) and the lines; `--format json` gives the entry.
- In the read-aloud pages, hovering over a word shows its gloss, and selecting it (click, tap or
  keyboard) opens the word panel with its senses, part of speech, other lines, rhyme and scansion
  in that line (see *Reading aloud*). Each page embeds only the data for its own forms;
  `corpus/reader/unglossed.tsv` lists every form without a gloss.

- `corpus/glossary/unglossed.json`: the explicit list of word forms that occur only in prose
  (Melibee, the Parson's Tale, the Retraction) and so have no glossary entry: 1,641 forms, 3,002
  tokens, each with its count per text and first line (see *Consistency* below).

To add a gloss, add a row to the seed once you are sure of it, then rerun `chaucer glossary` and
`chaucer read-aloud`. Tests check the committed files against a fresh build.

Troilus Book I and the short poems are transcribed by the same command and rules into
`corpus/other/ipa/` (`chaucer pronounce corpus/chaucer_tc1_skeat.txt
corpus/chaucer_short_skeat.txt -o corpus/other/ipa`: `tc1.tsv`, `short.tsv`, `conflicts.tsv`,
`pronunciation_report.json`, `report.md`). Their rhyme-royal, ballade, roundel and other lyric
stanzas are read as their scansion reports scan them, each line against its own metre, and the
`rhyme_vs_vowel_rules` check uses the stanza rhyme pairs, so its lines are exactly those of the 75
unmatched pairs of the Troilus and short-poem rhyme index (a test checks this). Of their 1,882
verse lines, 1,512 (80.34%) are covered: Troilus I 905 of 1,092 (82.88%), the short poems 607 of
790 (76.84%); 249 lines have a final -e left open by the metre, 143 a rhyme the vowel rules do not
make. The site renders the report as `other/ipa/index.html`, and the Troilus and short-poem reader
pages link their IPA tables.

### Vocabulary by frequency: a study list per tale

`chaucer vocabulary` (by default over the 25 committed texts, read in the Ellesmere order) gives
each text the words a reader most needs on reaching it: every word form the text uses that no
earlier text in the chosen order used, ranked by its frequency in the text (ties alphabetical).
Each row carries the form's gloss from the glossary (lemma, part of speech and modern English
sense where the seed is sure of them, otherwise *needs verification* and no gloss), its count in
the text, the ref of its first line in the text (its first attestation in that reading order) and
*known*: the share of the text's tokens a reader knows after learning the list down to that row.
`--order` takes any order in the tale-order catalogue (`ellesmere`, `bradshaw-skeat`,
`bradshaw-shift`, `hengwrt`, `hengwrt-reconstructed`, `harley-7334`). A text takes the place of
the first of its catalogue works the order lists (prologues and links go with their tale, the
Retraction with the Parson); a text the order does not list (the Hengwrt orders have no Canon's
Yeoman) follows the placed texts and is marked as not placed. It writes to `corpus/vocabulary/`:

- `vocabulary.json`: the order and its citations, and per text the counts and every listed form;
- `<text>.tsv`: one text's list (`rank`, `form`, `count`, `lemma`, `pos`, `gloss`, `status`,
  `first_ref`, `cumulative_share`);
- `<text>.html`: the printable list (print stylesheet, no scripts), linked to the text's glossary
  page, and `index.html`: every text in reading order with the size of its list.

Troilus Book I and the short poems are in no tale order. Given either of them, `chaucer
vocabulary` reads every committed Tales text first, in the chosen order, then Troilus I, then the
short poems (`vocabulary.OTHER_SEQUENCE`), and writes only the texts asked for:
`chaucer vocabulary corpus/chaucer_tc1_skeat.txt corpus/chaucer_short_skeat.txt -o
corpus/other/vocabulary` writes the same files for those two. Their `vocabulary.json` records
the sequence (`read_before`: the 25 Tales texts in the Ellesmere order; `read_after_tales`: `tc1`,
`short`), and the pages say so. In it Troilus I (text 26) has 8,837 tokens, 94.83% of them forms
met in the Tales, and 351 new forms; the short poems (text 27) have 6,095 tokens, 93.85% known
from the Tales and Troilus, and 322 new forms. None of the new forms has a seed gloss yet: they are
marked *needs verification*. The Troilus and short-poem reader pages link each text's list.

`--format text` (with `--top N`) or `--format json` prints instead. Everything is read from the
glossary, so the lists cannot disagree with it: forms are the glossary's normalised forms (not
lemmas, so *knyght* and *knyghtes* are separate rows), and each form is listed exactly once, under
the first text in the order that uses it. In the Ellesmere order:

| # | Text | Tokens | Known from earlier texts | New forms | Glossed |
|---|------|--------|--------------------------|-----------|---------|
| 1 | General Prologue | 6,768 | 0.00% | 1,798 | 796 |
| 2 | Knight's Tale | 17,437 | 76.59% | 1,994 | 361 |
| 3 | Miller | 5,887 | 86.43% | 526 | 64 |
| 4 | Reeve | 3,896 | 87.76% | 364 | 20 |
| 6 | Man of Law | 9,162 | 88.65% | 705 | 38 |
| 7 | Wife of Bath | 10,131 | 92.68% | 602 | 12 |
| 10 | Clerk | 9,496 | 93.84% | 420 | 4 |
| 25 | Parson and Retraction | 563 | 96.80% | 17 | 0 |

(every text is in `index.html`). From the Miller on, more than 86% of each text's tokens are forms
met earlier, and its list is mostly names (*Nicholas*, *Absolon*, *Custance*, *Grisilde*) and
words the seed does not gloss: it was extended by token frequency over the whole corpus, so its
forms are mostly met early and few of a late text's new forms have a gloss. Adding seed rows and
rerunning `chaucer glossary` and `chaucer vocabulary` fills them in. Tests check that every row
agrees with its glossary entry (count, lemma, part of speech, gloss, status, first line), that
each corpus form is listed once under the first text that uses it, the ranking and totals, and the
committed files against a fresh build.

### Rhyme index and the rhyme evidence for final -e

`chaucer rhyme-index` (by default over the 25 committed texts) lists every rhyme pair with its
two lines: couplet lines 1-2, 3-4, ... of each part, in rhyme royal (the Man of Law, Clerk,
Prioress, Second Nun and the Prologue to Sir Thopas) each stanza's ababbcc pairs 1-3, 2-4, 4-5 and
6-7, in the Clerk's Envoy each sixain's ababcb pairs 1-3, 2-4 and 4-6, in the Monk's Tale each
ababbcbc stanza's pairs 1-3, 2-4, 4-5, 5-7 and 6-8, and in Sir Thopas the pairs of each stanza's
declared tail-rhyme scheme. Prose has none. Pairs are grouped by rhyme sound, the transcriber's rhyme
used by `validate-passage` (last full vowel onward, IPA without stress or length marks), so the
grouping is only as good as the transcription. It writes `corpus/rhyme/rhyme_index.json` (one pair
per line) and `corpus/rhyme/index.html` (self-contained, no scripts, printable).

A rhyme word has a final -e question when its spelling ends in -e after another vowel or the
lexicon gives it one; it is then read both ways, -e sounded (a closing schwa) and -e silent. Each
pair is `feminine` (rhymes as transcribed on a closing schwa: GP.1-2 *sote / rote*), `masculine`
(as transcribed, no schwa: GP.3-4 *licour / flour*), `e_dependent` (rhymes only with a final -e
read the other way from the transcription, flagged `rhymes_if_e_sounded` and/or
`rhymes_if_e_silent`, with each repair named), or `no_ipa_rhyme` (no reading matches; listed
apart, never forced into a group).

| Text | Pairs | Feminine | Masculine | -e dependent | No IPA rhyme |
|------|-------|----------|-----------|--------------|--------------|
| All 25 texts | 9031 | 4286 | 3993 | 38 | 714 |

Pairs follow each part's form: couplets, the rhyme-royal, sixain and Monk's stanza schemes, and
for Sir Thopas the scheme declared for each tail-rhyme stanza. Prose (Melibee, the Parson's Tale
and the Retraction) has no rhyme pairs.

Chaucer's rhymes are the standard evidence for his final -e: words that had one rhyme with each
other, not with words that never did. The index bears that out. Of the 8317 pairs that rhyme (as
transcribed or with an -e read the other way), 4324 join two words with a final -e, 3993 join two
words without one, and **none** joins a word with a final -e to a word without. The 714 unmatched
pairs are mostly vowel length or quality the transcriber guesses differently on the two sides
(*aryse / servyse*), and a few words whose spelling hides an -e (GP.9-10 *melodye / ye*, "eye").

`chaucer rhyme-evidence` sets this evidence against every lexicon entry that decides a final -e
for a word spelt with one. Partners that have an -e and rhyme with both sounded count for the
-e; partners with none that rhyme only if it is silent count against; self-rhymes (GP.17-18 *seke
/ seke*) and unmatched pairs are not counted. Result: `melodye` (-e sounded) **agrees**: it rhymes
with *Emelye*, *companye*, *sautrye*, *lye*, *bachelrye*, *fayerye*, *hye*, *gye* and
*minstralcye* (KnT.871-872, KnT.2565-2566, KnT.3097-3098, MilT.3213-3214, MilT.3305-3306,
MilT.3651-3652, RvT.4167-4168, ClT.270-271, MerT.2039-2040, SqT.291-292, SNT.134-136,
McT.113-114). So do the eleven entries of the Knight's Tale pass that keep a sounded -e and stand
in rhyme: `ielousye` (with *Emelye*, *flaterye*, *gye*: KnT.1833-1834, KnT.1927-1928,
KnT.2785-2786) and the -orie words, which rhyme only with each other (`storie` with
*offertorie*, *glorie*, *memorie*, *victorie*, *consistorie*: GP.709-710, KnT.2049-2050,
MilP.3111-3112, MLT.967-969, PhyT.161-162; and `glorie`, `victorie`, `memorie`, `oratorie`,
`offertorie`, `consistorie`, `purgatorie`, `paritorie`, `stillatorie`). So does `everichone`
from the Franklin's Tale pass (three syllables, -e sounded), in the Man of Law's rhyme royal:
MLT.429, MLT.653, MLT.678. Three entries **conflict**:

- `were` (-e silent) rhymes only with -e words, 31 times: *gere* (GP.351-352, KnT.1015-1016),
  *finistere* (GP.407-408), *spere* (KnT.2549-2550, KnT.2947-2948), *bere* (KnT.2899-2900,
  ClT.884-886, SqT.147-148), *there* (WBP.183-184, PardT.689-690, SNT.533-535, ParsP.7-8), *ere*
  (FrT.1357-1358, FrT.1549-1550, ClT.727-728, SqT.195-196, CYT.894-895), *frere*
  (SumP.1679-1680), *everywhere* (ClT.167-168, SNT.209-210), *enquere* (ClT.769-770), *dere*
  (ClT.881-882, MkT.3189-3191), *here* (ClT.886-887), *swere* (MerP.1219-1220), *yere*
  (PrT.1686-1688, MkT.3248-3249), *shere* (MkT.3246-3248) and *tere* (FranT.1181-1182,
  MkT.3366-3368, MkT.3850-3852).
- `nose` (-e silent) rhymes only with -e words: *hose* (RvT.3933-3934), *pose* (RvT.4151-4152,
  McP.61-62), *suppose* (WBP.785-786) and *rose* (Thop.1916-1919).
- `hope` (-e silent) rhymes only with *grope* (CYP.678-679, CYT.1236-1237).

No entry was changed. The lexicon is changed only when the rhyme evidence is unambiguous:
every usable rhyme points one way, from at least two different partners, and reversing the entry
breaks no line that scans now. All three conflicts fail the last test. Reversing `were` breaks
159 lines, among them GP.59, 68, 74 and 81, which Skeat cites for the clipped -e (*Notes*,
Introduction § 21); reversing `nose` breaks GP.123, GP.152 (Skeat's § 21 example), KnT.2167 and
PardT.553; reversing `hope` breaks 11, among them GP.88 (Skeat's § 21 example), and mends only
Thop.2010. The rhymes speak for the line end, where Chaucer sounds these -e's; the entries record
the clipping Skeat describes in medial position, before a consonant. A single global entry cannot
carry both, as with the context-dependent readings listed under triage. The other ten
entries (`aprille`, `aurelie`, `gonne`, `iuste`, `lovede`, `nere`, `othere`, `statue`, `thise`,
`touchinge`, `welcome`, `yeve`, `yonge`) never stand in rhyme in these texts, and twenty-eight
entries (`every`, `loved`, `lordinges`, `beautee`, `iupiter`, `stories`, `sovereyn`, `warisshed`,
`ianus`...) concern words with no final -e in the spelling, which rhyme cannot test. Tests pin every number here and check the
committed JSON and page against a fresh build. `chaucer rhymes WORD...` looks up a word's rhyme
sound, its pairs and its -e evidence (`--format json`).

### Metrical profile

`chaucer metrical-profile` (by default over the 25 committed texts, each read with its committed
report) takes the same measurements of every text and sets each against the others. It writes
`corpus/metre/metrical_profile.json` and `corpus/metre/index.html` (self-contained, no scripts,
printable); `--format text` prints the table. Each metric is a count over a stated count, with a
95% Wilson interval, and is defined with its limits in
[`docs/metrical-profile-methods.md`](docs/metrical-profile-methods.md): the share of regular
lines (the validator's pass), headless and broken-backed lines (the failure diagnosis), feminine
endings (as transcribed), enjambment (no mark at the line end in Skeat's punctuation), elision of
medial final -e, sounded final -e as a share of syllables, rhyme-word repetition (plain, and over
windows of 40 rhyme positions so that length does not drive it) and identical rhymes. For each
text and metric it gives the difference from the pooled corpus value and a z-score among the 25
texts, and names each text's three largest deviations. Measurements only: the page does not say
why a text differs. Over the whole corpus (17,397 verse lines):

| Regular | Headless | Broken-backed | Feminine | Enjambment | Elision | Final -e | Rhyme repetition | Per 40 | Identical rhymes |
|---------|----------|---------------|----------|------------|---------|----------|------------------|--------|------------------|
| 74.00% | 0.06% | 0.03% | 55.81% | 15.49% | 53.39% | 8.38% | 36.61% | 4.57% | 0.60% |

The texts range from 67.23% regular (Franklin) to 85.42% (the Prologue to Melibee, 48 lines),
from 40.82% feminine endings (Cook) to 68.56% (Clerk), and from 8.55% enjambment (Reeve) to
24.73% (Clerk). A test checks the committed files against a fresh build and pins these figures.

### Troilus and the short poems

Two texts outside the Canterbury Tales are committed in the same corpus format, each with its
source edition, mirror commit and file checksum in its header:

- `corpus/chaucer_tc1_skeat.txt`: *Troilus and Criseyde* Book I, 1,092 lines in 156 rhyme-royal
  stanzas (`TC1.1`-`TC1.1092`), from Skeat's vol. 2 (*Boethius and Troilus*, 2nd ed., 1900;
  Project Gutenberg #44833).
- `corpus/chaucer_short_skeat.txt`: the short poems, 790 lines, from Skeat's vol. 1 (*Romaunt of
  the Rose; Minor Poems*, 2nd ed., 1899; Project Gutenberg #43089): his Minor Poems I, II and
  VIII-XX, from the ABC and the Complaint unto Pity to Truth, Gentilesse, the envoys to Scogan and
  Bukton, the Complaint of Venus, Purse and the Proverbs. Each poem is a part numbered from 1 as
  Skeat numbers it (`ABC.1`, `Truth.1`, ...). The long poems (Book of the Duchess, Mars, Parliament
  of Fowls, Anelida), the terza-rima Complaint to his Lady and Skeat's appendix of doubtful poems
  are left out; the header says why.

`scripts/extract_skeat_minor.py` extracts both from the Gutenberg files, checking every printed
line and stanza number. Rhyme royal and the eight-line ballade stanza (ababbcbc, read with the
Monk's `monk_stanza` form) are declared per poem. The other short-poem stanzas use a new form,
`lyric`, whose stanzas are each declared by a `# stanza: REF SCHEME FEET` row, as Sir Thopas's
are. These are Fortune's ballades and their envoy (ababbab), the three roundels of Merciles
Beaute (abbabababbabb), Venus's ballades (ababbccb) and envoy (aabaabbaab), Purse's envoy (aabba)
and the Proverbs' tetrameter quatrains.

**In the reader.** `chaucer read-aloud corpus/chaucer_tc1_skeat.txt corpus/chaucer_short_skeat.txt
-o DIR` (and `chaucer build-site`, which writes the same pages to `site/other/reader/`) gives
these two texts the Tales' reader, line for line: IPA, final -e, syllable pattern, verdict against
the line's own metre (the Proverbs' tetrameter is scanned against 8 syllables), playback and the
word panel with the same seed glossary, rhymes and scansion. Each stanza also opens with a heading
that names its form (rhyme royal, the eight-line ballade stanza, roundel, tetrameter quatrain, or
envoy: a lyric poem's last stanza when its scheme differs from the stanza before it), its metre
and its rhyme scheme letter by letter. Each letter is marked by the rhyme index's verdict on that
rhyme's pairs in the stanza (the worst of them: rhymes as transcribed, rhymes only with a final -e
read otherwise, or no IPA rhyme), and every line carries its own letter, marked by its own pairs
and naming its partners. A table at the top lists each poem with its forms in order (Fortune:
nine ballade stanzas and an envoy ababbab; Merciles Beaute: three roundels; Purse: three
rhyme-royal stanzas and an envoy aabba) and its rhyme pairs by verdict, linking each poem's first
stanza; the reader index gives each text's stanzas by form (Troilus I: 156 rhyme royal; the short
poems: 56 ballade stanzas, 39 rhyme royal, 3 envoys, 3 roundels, 2 quatrains). The marks are
computed from the same rhyme index as `corpus/other/rhyme/` and a test checks them against the
committed one. The Tales' pages are unchanged: the stanza view is for these two texts
(`chaucer.reader.STANZA_VIEW_TEXTS`). The stanza links are covered by the site's link check.

These texts are read by name. The tools that default to "every committed text" (reader, glossary,
rhyme index, metrical profile, pronunciation, vocabulary, status) still read the 25 Tales files;
the pronunciation and vocabulary of these two texts are described under those sections. The scansion
reports are `corpus/chaucer_tc1_skeat.report.json` and `corpus/chaucer_short_skeat.report.json`:
Troilus I passes 892 of 1,092 lines (81.68%) and the short poems 594 of 790 (75.19%). The rhyme
index (`corpus/other/rhyme/`) has 1,113 pairs: 694 feminine, 339 masculine, 5 that rhyme only
with a final -e read the other way, and 75 that the transcription does not match. The glossary
(`corpus/other/glossary/`) glosses 73.07% of the tokens from the existing seed and marks the
rest "needs verification".

`chaucer compare-forms` writes `corpus/forms/`: `forms_profile.json`, `index.html` and
`report.md`. It takes the metrical profile's measurements with one work's lines in one form as
the unit, and gives each group's difference from the Tales' couplets in percentage points. A
difference is flagged when the two 95% Wilson intervals do not overlap; the flag is descriptive,
not a test corrected for the many comparisons. A selection of the figures (the full table is in
[`corpus/forms/report.md`](corpus/forms/report.md)):

| Group | Lines | Regular | Feminine | Enjambment | Final -e | Rhyme repetition |
|-------|------:|--------:|---------:|-----------:|---------:|-----------------:|
| Tales, couplets | 13,382 | 73.17% | 53.28% | 13.77% | 8.19% | 35.70% |
| Tales, rhyme royal | 2,996 | 76.37% | 66.42% | 22.05% | 9.12% | 39.65% |
| Troilus I, rhyme royal | 1,092 | 81.68% | 73.08% | 19.89% | 9.26% | 40.38% |
| Short poems, rhyme royal | 252 | 72.62% | 70.24% | 15.45% | 10.34% | 18.65% |
| Short poems, ballade stanza | 304 | 78.29% | 77.96% | 19.33% | 9.70% | 17.11% |
| Short poems, other lyric stanzas | 234 | 73.93% | 69.23% | 16.59% | 9.32% | 25.64% |

Against the couplets, rhyme royal in all three works and every short-poem group have more
feminine endings (13 to 25 points; the intervals do not overlap). Rhyme royal, in the Tales and
in Troilus, has more enjambment (6 to 8 points). The short poems repeat fewer rhyme words (10 to
19 points lower), which follows partly from their length. Troilus I has the highest share of regular lines of any large group
(81.68%). These are measurements of the rule set over Skeat's spelling and punctuation, and do
not say why a form differs. The limits are listed in the JSON and the page.

### Corpus ingestion

`ingest-corpus FILE` runs the validator, unchanged, over every verse line of `FILE`
(`ref<TAB>text` rows; `#` comments and blank rows skipped; a row without a tab is referenced
`<file stem>:<row>`). The JSON report holds, per line, `ref`, `text`, `ok`, `kind`, `syllables`
and `reasons` (and, for a failing line, its `cause`; see [Why lines fail](#why-lines-fail)), plus
`summary` (`total`, `passed`, `failed`, `pass_rate`, and `recognised`, `valid`, `valid_rate`,
`failed_excluding_recognised` for headless and broken-backed lines), `causes` and the SHA-256 of
the input. Output is deterministic (no timestamps) and needs no network. Failures do not change the
exit code unless `--min-pass-rate` is given. `--lexicon` supplies extra lexicon entries.

A row `# form: rhyme_royal PART...` declares that the parts named (a part is the ref before its
first `.`, so `MLT` for `MLT.134`) are rhyme royal: seven-line stanzas rhyming ababbcc, counted
from each part's first line. `sixain` (six lines, ababcb) and `monk_stanza` (eight lines,
ababbcbc) work the same way. A declared part that is not a whole number of stanzas, an unknown
form, or a part named twice or with no lines is refused. Undeclared parts are heroic couplets.
Each line is still scanned on its own (these stanzas are pentameter, so the same rules and the
same 10/11 test apply); a stanzaic line also records `form`, `stanza` and `stanza_line` in the
report.

`# form: tail_rhyme PART` (Sir Thopas) declares stanzas of varying length, each opened by a row
`# stanza: REF SCHEME FEET`: `# stanza: Thop.1980 aabcbbc 4431443` opens a stanza at Thop.1980
whose seven lines rhyme aabcbbc and have 4, 4, 3, 1, 4, 4 and 3 feet (tetrameter couplets,
trimeter tails, and a one-foot bob). The stanza rows must cover the part exactly. Each tail-rhyme
line is tested against its own metre, `2 x feet` syllables or one more with a feminine ending
(8/9, 6/7, 2/3), records `feet` in the report, and is diagnosed against that metre; headless and
broken-backed are pentameter patterns and are not applied to it. Its rhyme pairs follow its
scheme.

`# form: prose PART...` (Melibee, the Parson's Tale and the Retraction) keeps a part's rows,
one per numbered prose line of the edition, in the corpus file without scanning them: prose has
no metre for the validator to test. `parse_corpus` leaves them out, so no verse tool (report,
triage, reader, glossary, rhyme index, passage validation) sees them, and the report lists each
prose part under `prose` with its first and last ref, line and word counts and that reason. The
summary and pass rates count verse only.
The report's `parts` gives each part's first and last ref, form and pass rate, and for a stanzaic
part its stanza count and how many stanzas pass in every line. `validate-passage` reads a
stanzaic corpus (or passage) by each part's scheme, so a rhyme-royal stanza contributes its pairs
1-3, 2-4, 4-5 and 6-7, not the false couplets 1-2, 3-4, 5-6; a corpus with no form row is paired
in file order as before.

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
A report with more than one part, or a stanzaic part, gets a per-part table, and each stanza's
first line opens with a double rule and its stanza number (`corpus/chaucer_ml_skeat.report.html`).
A table gives the failing lines by cause, each failing line shows its cause and evidence, and a
headless or broken-backed line is badged *valid* with a note (the filter's "pass or valid" shows
it, "fail" hides it).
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

Twenty-five texts are committed, the whole of the Canterbury Tales in Skeat's text: his Group A
(Fragment I), the Man of Law's part of Group B (Fragment II), Groups D, E and F (Fragments III-V),
Group C (Fragment VI), the rest of Group B from the Shipman on (Fragment VII), and Groups G, H and
I (Fragments VIII-X), each with its report, triage, report page and practice sheet. Pass rates,
with the validator and lexicon unchanged across all 25 (Lines counts verse; the prose of
Melibee, the Parson's Tale and the Retraction is in the files but not scanned, see below):

| Text | Corpus | Refs | Lines | Pass | Rate |
|------|--------|------|-------|------|------|
| General Prologue | `chaucer_gp_skeat.txt` | `GP.1`-`GP.858`, `GP.252b/c` | 860 | 680 | 79.07% |
| Knight's Tale | `chaucer_knt_skeat.txt` | `KnT.859`-`KnT.3108` | 2250 | 1694 | 75.29% |
| Miller's Prologue and Tale | `chaucer_mil_skeat.txt` | `MilP.3109`-`MilP.3186`, `MilT.3187`-`MilT.3854` | 746 | 586 | 78.55% |
| Reeve's Prologue and Tale | `chaucer_rv_skeat.txt` | `RvP.3855`-`RvP.3920`, `RvT.3921`-`RvT.4324` | 470 | 354 | 75.32% |
| Cook's Prologue and Tale | `chaucer_ck_skeat.txt` | `CkP.4325`-`CkP.4364`, `CkT.4365`-`CkT.4422` | 98 | 73 | 74.49% |
| Man of Law's Introduction, Prologue, Tale and Epilogue | `chaucer_ml_skeat.txt` | `MLI.1`-`MLI.98`, `MLP.99`-`MLP.133`, `MLT.134`-`MLT.1162`, `MLE.1163`-`MLE.1190` | 1190 | 855 | 71.85% |
| Wife of Bath's Prologue and Tale | `chaucer_wb_skeat.txt` | `WBP.1`-`WBP.856`, `WBT.857`-`WBT.1264` | 1264 | 872 | 68.99% |
| Friar's Prologue and Tale | `chaucer_fr_skeat.txt` | `FrP.1265`-`FrP.1298`, `FrT.1299`-`FrT.1664` | 400 | 282 | 70.50% |
| Summoner's Prologue and Tale | `chaucer_sum_skeat.txt` | `SumP.1665`-`SumP.1708`, `SumT.1709`-`SumT.2294` | 630 | 465 | 73.81% |
| Clerk's Prologue, Tale and Envoy | `chaucer_cl_skeat.txt` | `ClP.1`-`ClP.56`, `ClT.57`-`ClT.1176`, `ClEnv.1177`-`ClEnv.1212` | 1212 | 1007 | 83.09% |
| Merchant's Prologue, Tale and Epilogue | `chaucer_mer_skeat.txt` | `MerP.1213`-`MerP.1244`, `MerT.1245`-`MerT.2418`, `MerE.2419`-`MerE.2440` | 1228 | 867 | 70.60% |
| Squire's Prologue and Tale | `chaucer_sq_skeat.txt` | `SqP.1`-`SqP.8`, `SqT.9`-`SqT.672` | 672 | 496 | 73.81% |
| Franklin's Words, Prologue and Tale | `chaucer_fkl_skeat.txt` | `FranW.673`-`FranW.708`, `FranP.709`-`FranP.728`, `FranT.729`-`FranT.1624` | 952 | 641 | 67.33% |
| Physician's Tale | `chaucer_phy_skeat.txt` | `PhyT.1`-`PhyT.286` | 286 | 232 | 81.12% |
| Pardoner's Words of the Host, Prologue and Tale | `chaucer_pard_skeat.txt` | `PardW.287`-`PardW.328`, `PardP.329`-`PardP.462`, `PardT.463`-`PardT.968` | 682 | 496 | 72.73% |
| Shipman's Tale | `chaucer_shp_skeat.txt` | `ShipT.1191`-`ShipT.1624` | 434 | 331 | 76.27% |
| Prioress's link, Prologue and Tale | `chaucer_pri_skeat.txt` | `PriW.1625`-`PriW.1642`, `PrP.1643`-`PrP.1677`, `PrT.1678`-`PrT.1880` | 256 | 209 | 81.64% |
| Prologue to Sir Thopas and Sir Thopas | `chaucer_th_skeat.txt` | `ThP.1881`-`ThP.1901`, `Thop.1902`-`Thop.2108` | 228 | 188 | 82.46% |
| Prologue to Melibee (verse) and Melibee (prose, not scanned) | `chaucer_mel_skeat.txt` | `MelP.2109`-`MelP.2156`; prose `Mel.2157`-`Mel.3078` | 48 | 41 | 85.42% |
| Monk's Prologue and Tale | `chaucer_mk_skeat.txt` | `MkP.3079`-`MkP.3180`, `MkT.3181`-`MkT.3956` | 878 | 682 | 77.68% |
| Nun's Priest's Prologue, Tale and Epilogue | `chaucer_npt_skeat.txt` | `NPP.3957`-`NPP.4010`, `NPT.4011`-`NPT.4636`, `NPE.4637`-`NPE.4652` | 696 | 498 | 71.55% |
| Second Nun's Prologue and Tale | `chaucer_sn_skeat.txt` | `SNP.1`-`SNP.119`, `SNT.120`-`SNT.553` | 553 | 404 | 73.06% |
| Canon's Yeoman's Prologue and Tale | `chaucer_cy_skeat.txt` | `CYP.554`-`CYP.719`, `CYT.720`-`CYT.1481` | 928 | 702 | 75.65% |
| Manciple's Prologue and Tale | `chaucer_mcp_skeat.txt` | `McP.1`-`McP.104`, `McT.105`-`McT.362` | 362 | 263 | 72.65% |
| Parson's Prologue (verse), Tale and Retraction (prose, not scanned) | `chaucer_pars_skeat.txt` | `ParsP.1`-`ParsP.74`; prose `ParsT.75`-`ParsT.1080`, `Ret.1081`-`Ret.1092` | 74 | 61 | 82.43% |

Per part (from each report's `parts`; a test pins every number):

| Part | Form | Lines | Pass | Rate |
|------|------|-------|------|------|
| Reeve's Prologue `RvP` | couplets | 66 | 50 | 75.76% |
| Reeve's Tale `RvT` | couplets | 404 | 304 | 75.25% |
| Cook's Prologue `CkP` | couplets | 40 | 26 | 65.00% |
| Cook's Tale `CkT` (unfinished) | couplets | 58 | 47 | 81.03% |
| Man of Law's Introduction `MLI` | couplets | 98 | 69 | 70.41% |
| Man of Law's Prologue `MLP` | rhyme royal, 5 stanzas | 35 | 22 | 62.86% |
| Man of Law's Tale `MLT` | rhyme royal, 147 stanzas | 1029 | 743 | 72.21% |
| Man of Law's Epilogue `MLE` | couplets | 28 | 21 | 75.00% |
| Wife of Bath's Prologue `WBP` | couplets | 856 | 583 | 68.11% |
| Wife of Bath's Tale `WBT` | couplets | 408 | 289 | 70.83% |
| Friar's Prologue `FrP` | couplets | 34 | 27 | 79.41% |
| Friar's Tale `FrT` | couplets | 366 | 255 | 69.67% |
| Summoner's Prologue `SumP` | couplets | 44 | 32 | 72.73% |
| Summoner's Tale `SumT` | couplets | 586 | 433 | 73.89% |
| Clerk's Prologue `ClP` | couplets | 56 | 50 | 89.29% |
| Clerk's Tale `ClT` | rhyme royal, 160 stanzas | 1120 | 928 | 82.86% |
| Clerk's Envoy (Lenvoy de Chaucer) `ClEnv` | sixains ababcb, 6 stanzas | 36 | 29 | 80.56% |
| Merchant's Prologue `MerP` | couplets | 32 | 27 | 84.38% |
| Merchant's Tale `MerT` | couplets | 1174 | 825 | 70.27% |
| Merchant's Epilogue `MerE` | couplets | 22 | 15 | 68.18% |
| Squire's Prologue `SqP` | couplets | 8 | 4 | 50.00% |
| Squire's Tale (unfinished) `SqT` | couplets | 664 | 492 | 74.10% |
| Words of the Franklin and the Host `FranW` | couplets | 36 | 27 | 75.00% |
| Franklin's Prologue `FranP` | couplets | 20 | 14 | 70.00% |
| Franklin's Tale `FranT` | couplets | 896 | 600 | 66.96% |
| Physician's Tale `PhyT` | couplets | 286 | 232 | 81.12% |
| Words of the Host to the Physician and Pardoner `PardW` | couplets | 42 | 29 | 69.05% |
| Pardoner's Prologue `PardP` | couplets | 134 | 107 | 79.85% |
| Pardoner's Tale `PardT` | couplets | 506 | 360 | 71.15% |
| Shipman's Tale `ShipT` | couplets | 434 | 331 | 76.27% |
| Host's words to the Shipman and Prioress `PriW` | couplets | 18 | 15 | 83.33% |
| Prioress's Prologue `PrP` | rhyme royal, 5 stanzas | 35 | 29 | 82.86% |
| Prioress's Tale `PrT` | rhyme royal, 29 stanzas | 203 | 165 | 81.28% |
| Prologue to Sir Thopas `ThP` | rhyme royal, 3 stanzas | 21 | 18 | 85.71% |
| Sir Thopas (broken off) `Thop` | tail-rhyme, 32 stanzas | 207 | 170 | 82.13% |
| Prologue to Melibee `MelP` | couplets | 48 | 41 | 85.42% |
| Monk's Prologue `MkP` | couplets | 102 | 80 | 78.43% |
| Monk's Tale `MkT` | Monk's stanza ababbcbc, 97 stanzas | 776 | 602 | 77.58% |
| Nun's Priest's Prologue `NPP` | couplets | 54 | 35 | 64.81% |
| Nun's Priest's Tale `NPT` | couplets | 626 | 450 | 71.88% |
| Nun's Priest's Epilogue `NPE` | couplets | 16 | 13 | 81.25% |
| Second Nun's Prologue `SNP` | rhyme royal, 17 stanzas | 119 | 83 | 69.75% |
| Second Nun's Tale `SNT` | rhyme royal, 62 stanzas | 434 | 321 | 73.96% |
| Canon's Yeoman's Prologue `CYP` | couplets | 166 | 130 | 78.31% |
| Canon's Yeoman's Tale `CYT` | couplets | 762 | 572 | 75.07% |
| Manciple's Prologue `McP` | couplets | 104 | 75 | 72.12% |
| Manciple's Tale `McT` | couplets | 258 | 188 | 72.87% |
| Parson's Prologue `ParsP` | couplets | 74 | 61 | 82.43% |

Fourteen of the Man of Law's Tale's 147 stanzas, and none of the Prologue's five, pass in all seven
lines; 40 of the Clerk's Tale's 160 stanzas do, and one of the six stanzas of his Envoy.
The Man of Law refs use Skeat's Group B numbers, which restart at 1. Skeat heads B.1163-1190 "The
Shipman's Prologue" (from Cp. and others; E. Hn. Cm. omit it); later editions call it the Man of
Law's Epilogue, the name used here. The spurious Shipman's prologue Skeat quotes from the Petworth
MS. in his apparatus is left out, and the Cook's Tale stops at A.4422 where Chaucer left it (the
*Tale of Gamelyn* in Skeat's Appendix is not included).

Groups D, E and F carry Skeat's group numbers, each restarting at 1 (D.1, E.1, F.1). The Clerk's
Tale is rhyme royal (`# form: rhyme_royal ClT`); his Envoy, *Lenvoy de Chaucer* (E.1177-1212), is
six six-line stanzas rhyming ababcb on the same three rhymes throughout, declared as
`# form: sixain ClEnv`, so its stanzas and rhyme pairs (1-3, 2-4, 4-6) are read by that scheme.
The stanza of the Host's merry words that Skeat's apparatus quotes after E.1162 ("genuine, but
rejected") is left out. Skeat prints E.2419-2440 as the Epilogue to the Merchant's Tale (E. heads
it "The Prologe of the Squieres Tale"). The Squire's Tale stops at F.672 where the manuscripts
fail; Skeat's row of points is not a line. The Words of the Franklin to the Squire and of the Host
to the Franklin (F.673-708), which Skeat prints under the Squire's Tale, open the Franklin's file
as `FranW`. Two margin numbers in the transcription are misprinted (E.260 printed 360, D.1920 printed
1930), a variant note under the Squire's Prologue opens "HEADING (_after_ l. 8)" rather than
"HEADING.", and E.995 carries the gloss *Auctor* at its head; the extractor records each and
aborts on any other disagreement with Skeat's numbers.

Fragments VI-X follow the same conventions: Group C (C.1-968), the rest of Group B (B.1191-4652),
G (G.1-1481), H (H.1-362) and I (I.1-1092) carry Skeat's group numbers. The Monk's Tale (B.3181-3956)
is 97 eight-line stanzas rhyming ababbcbc (`# form: monk_stanza MkT`); 12 pass in all eight
lines. Sir Thopas (B.1902-2108) is tail-rhyme: its 32 stanzas, as Skeat paragraphs them, are
declared one by one with their schemes and feet (six lines aabaab or aabccb in most, seven or ten
where a one-foot bob such as "In toune;" is added), and each line is scanned against its own
tetrameter, trimeter or monometer, not pentameter. The tale breaks off at "Til on a day----"
(B.2108), which is kept, rhymes with nothing and fails its tetrameter (four syllables); 7 of the 32
stanzas pass in every line. The Prioress's Prologue and Tale, the Second Nun's Prologue and Tale
and the Prologue to Sir Thopas are rhyme royal. Melibee (B.2157-3078, 922 prose lines) and the
Parson's Tale and Retraction (I.75-1092, 1,018 prose lines) are prose: each row is one of Skeat's
numbered prose lines (he ends each with "/" and prints the number after every fifth), checked
against his numbers, and declared `# form: prose`, so it is excluded from verse scansion with the
stated reason (a prose line has no metre to test). The transcription loses three of the Parson's
"/" marks (after I.339, I.951 and I.1066, where the printed numbers fall a line late); the
extractor restores each at the sentence end the count requires and aborts if any is not found.
Skeat's apparatus quoting the spurious Doctor's Prologue after the Nun's Priest's Epilogue, his
notes on numbering and on Tyrwhitt's placing of Nero, and the misprinted margin number C.365
("565") are handled the same way as before.

The newer texts score a little lower than
the General Prologue; the lexicon was built on the General Prologue and was not tuned to them.

Group A refs carry Skeat's continuous Group A line numbers. The Miller's Prologue passes 60 of 78 lines
and the Tale 517 of 668. Lexicon entries were chosen from the General Prologue triage, and then from
the Knight's Tale's (below); since the 2026-12-01 pass an entry is added only if it breaks no
passing line in any committed text. Each text's triage file ranks candidates for it.

`corpus/chaucer_gp_skeat.txt` is Skeat's General Prologue (860 lines). The committed report
records the validator's verdict per line (676/860 pass, 78.60%) and the manifest carries the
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
marks the difference) adds four more (GP.206, 334, 533, 634).

The 2026-12-01 pass worked down the triage list (652 -> 674 lines). Each entry is checked against
Skeat's metrical rules (*Notes*, Introduction §§ 19-21), his printed spellings and textual
footnotes, and a re-scan of every verse line of his volume 4; the citation is in the comment
above the entry in `middle_english/lexicon.py`.

| Entry | Reading | Evidence | GP lines fixed |
|-------|---------|----------|----------------|
| `lordinges` | 2 syllables (-es clipped) | § 19 rule 2; Skeat prints `Lordings` at C.329 | 761, 788, 828 |
| `lovede` | `lov-de`, -e elidable | weak-preterite syncope; § 19 rule 3 | 97, 444 |
| `everichon` | 3 syllables | notes to A.31 (`ever-ich oon`) and B.277 | 31, 747 |
| `bokeler` | 2 syllables | `bocler` at A.3266 and its footnote (Cp., Hl.) | 471, 558 |
| `thise`, `othere` | no final -e | § 19 rule 1 names both; note to B.59 | 701; 759, 794 |
| `hope`, `nose` | no final -e | § 21 names both (lines 88 and 152) | 88; 123, 152 |
| `yeve` | no final -e | § 19 rule 1 ("picked up by observation"): 19 lines of Skeat's text scan only with it clipped, none needs the -e | 223, 232 |
| `welcome` | 2 syllables | B.760, B.761, D.45 scan only so | 762, 854 |
| `caas`, `maad` | 1 syllable | doubled vowel; Ellesmere `caas` for Skeat's `cas` (A.585, A.2358) | 323; 668, 760 |

The same entries take the Knight's Tale from 1626 to 1643 and the Miller's Prologue and Tale from
571 to 577; no passing line in the three texts fails after them. Candidates left out, with the
reason, so the next pass need not repeat the check:

- `over` (Skeat, note to B.277, makes it "generally" one syllable) breaks KnT.2801 and MilT.3803;
  `sholde`, `love`, `come`, `contree`, `cristes`, `felawe`, `highte`, `redy` also break tale
  lines, and `many`, `hadde`, `have`, `wolde`, `caunterbury`, `everich` break General Prologue
  lines. These are readings Chaucer varies by context; one global entry cannot carry them.
- `studie`, `parisshe`, `sleves` would hide lines Skeat scans with a redundant syllable at the
  medial pause (§ 21: "Cf. _carie_ in l. 130; _studie_ in l. 184"): GP.184, 491, 494, 93. The
  validator has no rule for that pause.
- `viage` (syncope) would count GP.723 as ten when it is a feminine eleven, and GP.77 needs
  `y-come`, not `viage`, shortened; `herkneth` is two syllables once `lordinges` is in (GP.855
  confirms it); `thredbar` and `biginne` cannot lose a syllable; `maunciple`, `ryde` have no
  evidence beyond the count.
- The rules split every `aa` (`baar`, `debaat`, `estaat`, `laas`, `paas`, `shaar`) into two
  syllables. Only the two triage candidates were entered; the rule wants fixing instead.

The first candidate in the refreshed triage is still `many` (9 fixed, 2 broken); every later one
that fixes two or more lines and breaks none is in the list just given. Candidates that fix a
single line were not taken up: one line is not evidence for a reading.

Skeat's second general rule (*Works*, vol. VI, General Introduction, pp. lxiii-lxiv) is that
light syllables "are slurred over and nearly absorbed" before a vowel or certain words in h, and
that "the caesural pause prevents elision". The scanner takes it up only for the examples he
gives, each before the word he shows it before: *over* before *al*, *riden* before *in*, *geten*
before *him*, *somer* before *had*, *water* before *he*, with *overest* and *fithele* clipped
within the word. Punctuation stops the slur, and before a line's last word it needs a hyphen
(*over-al*), because SumT.2084 ("That wommen mighte wade it over al.") scans only with both
syllables of *over*. Together these mend 21 lines and break none (`tests/test_slurring.py`).

The third General Prologue pass (#253) entered four forms: *bretheren* and *fetheres* (the vowel
between th and r unsounded), *rekene* (rek'ne) and *wode* (clipped before a consonant). Each was
tried against every verse line of all 27 texts; each mends at least four lines (*bretheren* six,
*wode* five, *rekene* and *fetheres* four) and breaks none, and none stands at the end of a verse
line, so no rhyme loses its reading. The General Prologue rises from 694 to 698 of 860 passing
lines. The entries rest on the printed lines alone: Skeat's notes were not checked for these
forms (`tests/test_lexicon_gp_pass3.py`).

The fourth General Prologue pass (#256) entered *bisy*: two syllables before a consonant, one
before a vowel or weak h, as Skeat (*Works*, vol. VI, General Introduction, pp. lxiii-lxiv) says of
the light syllables, -y among them. It mends GP.321, CYT.1442, MerE.2422 and MerT.1560, breaks no
passing line and never stands at the end of a verse line. The General Prologue rises from 698 to
699 of 860 passing lines (`tests/test_lexicon_bisy.py`).

The fifth General Prologue pass (Skeat Notes) entered five forms backed by Skeat's *Notes to the
Canterbury Tales* (*Works*, vol. V, 2nd ed., 1900, pinned as `skeat-1900-vol5`) or extending an
existing spelling family in the lexicon: *deliver* (note to A.84, Old French *delivre*, two
syllables; GP.84 and ClT.134), *iustyce* (I-for-J variant of *iustice*; GP.314), *iulian* (note to
A.340, *St. Julian*; GP.340), *coverchiefs* (note to A.453, *keverchef*, matching *chief*; GP.453),
and *iuris* (note to A.646, *quid juris*; GP.646). None breaks a passing line, none stands at the
end of a verse line, and zero rhyme conflicts are added. The General Prologue rises from 699 to 704
of 860 passing lines (`tests/test_lexicon_gp_pass5.py`).

In GP.281 the unstressed vowel in *so* blends into the first vowel of *estatly* and
does not count separately, following [Skeat, *Works*, vol. VI, General Introduction,
§112](https://www.gutenberg.org/ebooks/43097). The rule applies only to this pairing.
The General Prologue rises from 704 to 705 of 860 passing lines. The corpus regression
test checks that all other occurrences of *so* keep their scansion (`tests/test_slurring.py`).

Skeat, *Works*, vol. VI, General Introduction, §113 also marks a weak vowel in
*amorously* at E.1680. The three-syllable reading mends MerT.1680; the Merchant’s
text rises from 909 to 910 of 1,228 passing lines and the existing rhyme remains intact.

Eleven General Prologue lines carry a reading of their own (`middle_english/readings.py`): the
three-syllable *specially* at A.15 (§113), the three-syllable *Caunterbury* at A.16 and A.22
(§114, which reads the name in full at A.27), monosyllabic *have* at A.35 (§114, with §112 on
*tym'*), enclitic monosyllabic *tyme* at A.102 (§114), dissyllabic *sëynt* at A.120 (vol. V, note
to A.120), monosyllabic *povre* (*povr'*) at A.260 (vol. V, note to A.260), emphatic dissyllabic
*hadde* (*had-dë he*) at A.386 (§114), slurred *many* before *a* at A.406 (§67, rule 2, leaving
*many a* full in GP.60 and all other lines), monosyllabic *hadde* with three-syllable
*J'rusalem* at A.463 (§114 and footnote), and contracted *I n' saugh* (§115 and vol. V, note to
A.764) with slurred *mery* before *a* (§67, rule 2) at A.764. A line reading applies only to a
line with exactly those words, so no other line changes. GP rises from 705 to 708 (#278), 712
(#279), 714 (#282), 715 (#284) and then to 716 of 860 passing lines (`tests/test_line_readings.py`).
The cited IPA was not checked against a pronouncing source. A sixth General Prologue lexicon pass
adds Skeat's consonantal I-for-J forms *iuge* (`ˈdʒyː.dʒə`, vol. VI, Glossarial Index, p. 138,
`Iuge (Jyjə)`) and *iame* (`ˈdʒaː.mə`, vol. V, note to A.466, and vol. VI, Index of Proper Names)
with full IPA, raising GP from 716 to 718 of 860 (GP.466 and GP.814), mending 23 lines across 11
committed texts, and resolving `Iuge` / `refuge` (KnT.1719–1720) to feminine rhyme (`ydʒə`)
(`tests/test_lexicon_gp_pass6.py`).

The Knight's Tale pass (#87) worked down `chaucer_knt_skeat.triage.json` and the same ranking
recomputed over every committed text (KnT 1643 -> 1687 of 2250; 137 lines across the 27 texts,
none lost). Each candidate was tried against every verse line of all 27 committed texts (the 25
Canterbury texts, Troilus Book I and the short poems) and entered only if it breaks no line that
passed without it; `tests/test_lexicon_knt_pass.py` repeats that check for each entry and for all
of them together. Every quotation was read from the pinned volumes 4 and 5 (SHA-256 as in
`variants.json`); the citation is in the comment above each entry.

| Entry | Reading | Evidence | KnT lines fixed |
|-------|---------|----------|-----------------|
| `statue`, `glorie` | 2 syllables, -e elidable | note to B.3349: "the second syllable is rapidly slurred over, like that in _glorie_ in l. 3340 ... (A. 975, 1955)" | 975, 2041, 2079, 2431; 870, 917, 2050, 2240, 2406, 2434 |
| `victorie` | `vic-tó-rie`, -e elidable | note to B.967: "Accent _victorie_ on the _o_"; B.967 scans only so | 872, 916, 1235, 2405, 2420, 2433 |
| the other -orie words (`storie`, `stories`, `memorie`, `oratorie`, `oratories`, `victories`, `offertorie`, `consistorie`, `purgatorie`, `paritorie`, `stillatorie`, `descensories`, `sublymatories`) | the same slurred -rie | analogy with `glorie` only; every -orie word in the texts mends lines and breaks none, and they rhyme only with each other | 859, 1464, 1905, 1906, 1911, 1917, 2039, 2049, 2155, 2698 |
| `nere` | no final -e | § 19 rule 1 names "_nere_ (were not)" | 875, 1129, 2211 |
| `gonne` | no final -e | note to Gamelyn 236: "_Gonne_ is a mere auxiliary verb"; § 19 rule 1 clips "_hadde_ (when a mere auxiliary)" | 1879, 2752, 2955 |
| `beautee` | 2 syllables | footnote to E.211: "_rest_ beautee, beute"; E.211 scans only so | 1114, 1118 |
| `ielousye`, `iupiter` | Skeat's I for J: 4 syllables with the -e, and 3 | note to A.1333 ("paurosa gelosia"); note to B.3917 (B.3934 *Iuppiter* beside Vincent's "Jupiter") | 1299, 1333, 1928, 2785, 3106; 2442, 2786, 2792, 3035, 3069 |

Before and after, every text (strict pass; prose not scanned):

| Text | Lines | Before | After | Change |
|------|------:|-------:|------:|-------:|
| General Prologue | 860 | 674 | 676 | +2 |
| Knight's Tale | 2250 | 1643 | 1687 | +44 |
| Miller | 746 | 577 | 579 | +2 |
| Reeve | 470 | 351 | 351 | 0 |
| Cook | 98 | 71 | 71 | 0 |
| Man of Law | 1190 | 841 | 847 | +6 |
| Wife of Bath | 1264 | 849 | 855 | +6 |
| Friar | 400 | 276 | 276 | 0 |
| Summoner | 630 | 456 | 458 | +2 |
| Clerk | 1212 | 985 | 991 | +6 |
| Merchant | 1228 | 843 | 854 | +11 |
| Squire | 672 | 494 | 496 | +2 |
| Franklin | 952 | 622 | 624 | +2 |
| Physician | 286 | 222 | 229 | +7 |
| Pardoner | 682 | 480 | 489 | +9 |
| Shipman | 434 | 323 | 326 | +3 |
| Prioress | 256 | 206 | 208 | +2 |
| Sir Thopas | 228 | 188 | 188 | 0 |
| Prologue to Melibee | 48 | 41 | 41 | 0 |
| Monk | 878 | 658 | 668 | +10 |
| Nun's Priest | 696 | 492 | 495 | +3 |
| Second Nun | 553 | 398 | 402 | +4 |
| Canon's Yeoman | 928 | 692 | 698 | +6 |
| Manciple | 362 | 258 | 261 | +3 |
| Parson's Prologue | 74 | 59 | 59 | 0 |
| Troilus Book I | 1092 | 886 | 889 | +3 |
| Short poems | 790 | 589 | 593 | +4 |

Candidates left out, with the reason:

- They break lines somewhere in the 27 texts: `have`, `love`, `many`, `never`, `more`, `wolde`,
  `sholde`, `alle`, `tyme`, `bothe`, `grete` (no final -e or syncope, each breaking 7 to 51
  lines); `everich` (GP.371, KnT.2127), `above` (CYT.1276, MerT.1376, WBP.207), `companye`,
  `namore`, `felawe`, `somme` (WBT.935, 945), `ioye` (KnT.3072, PhyT.222) and `iuge` (PhyT.154),
  though the last two are Skeat's I for J like `ielousye`; `contrarie` (NPT.4470, TC1.418), which
  is -arie, not -orie; and the names `emelye`, `arcite`, `palamon`, `theseus`, `athenes`, whose
  count Chaucer varies.
- They break nothing but the pinned volumes give no evidence beyond the count: `hevene` (26
  lines), `sorweful` (11), `loveres` (9), `ladies` (8), `lilie` (7), `perpetuelly`, `evene`,
  `wode` (5 each), `bataille` (no -e), `grove`, `stevene` (4), `heraudes`, `maladye`, `utterly`.
  Skeat's text prints both `heven` and `hevene`, but no footnote or note ties the shorter
  spelling to the metre, so it was not taken as evidence; none was found for the others.

The Franklin's Tale pass (#105) worked down `chaucer_fkl_skeat.triage.json` (the Franklin's Words,
Prologue and Tale had the lowest pass rate in the corpus, 624 of 952 after #87) and the same
ranking recomputed over every committed text (Franklin 624 -> 640 of 952; 48 lines across the 27
texts, none lost). As in the Knight's Tale pass, each candidate was tried against every verse line
of all 27 texts and entered only if it breaks no line that passed without it;
`tests/test_lexicon_fkl_pass.py` repeats that check for each entry and for all of them together,
and checks that the lines Skeat's notes cite scan only with the entry. Every quotation was read
from the pinned volumes 4 and 5 (SHA-256 as in `variants.json`); the citation is in the comment
above each entry.

| Entry | Reading | Evidence | Lines mended |
|-------|---------|----------|--------------|
| `sovereyn`, `soverein` | 2 syllables, `sov-reyn` | note to A.67: "_sovereyn prys_ (suv·rein priis)"; GP.67 scans only so | FranT.1072, 1310, 1325, 1552; GP.67 and eleven lines of other texts; KnT.2407 (`soverein`) |
| `aurelie` | `Au-re-lie`, -ie slurred, -e elidable | note to F.982: "The _-ie_ in _Aurelie_ is slurred over"; F.982 scans only so | FranT.982, 1007, 1037 |
| `everichoon`, `everichone` | 3 syllables (with the -e, 4) | note to A.31: "_everichon_, for _ever-ich oon_" (the entry `everichon`); the same word in Skeat's other spellings | FranT.829 and ten lines of other texts; MLT.429, 678, TC1.912 |
| `touchinge` | no final -e | Skeat's text prints the clipped form, "as touching daun Catoun" (B.4161), as it prints "Lordings" for `lordinges` | FranT.1130, 1413; SumT.1988, 2290 |
| `warisshed` | 2 syllables, `wa-risshed` | footnote to B.2172 (Melibee): "Hl. warischt be"; Skeat's note there cites "F. 856, 1138, 1162", which scan only so | FranT.856, 1138, 1162 |
| `ianus`, `iuste`, `iusten`, `iustes`, `iusteth`, `iusting` | Skeat's I for J, as `ielousye` | note to F.1252: "In the margin of E. is written--'Janus biceps'"; note to A.96: "'Joust (in a tournament) and dance'" | FranT.1098, 1198, 1252; GP.96; KnT.2486, 2604, 2720 |

Before and after, every text (strict pass; prose not scanned):

| Text | Lines | Before | After | Change |
|------|------:|-------:|------:|-------:|
| General Prologue | 860 | 676 | 678 | +2 |
| Knight's Tale | 2250 | 1687 | 1693 | +6 |
| Miller | 746 | 579 | 580 | +1 |
| Reeve | 470 | 351 | 351 | 0 |
| Cook | 98 | 71 | 71 | 0 |
| Man of Law | 1190 | 847 | 850 | +3 |
| Wife of Bath | 1264 | 855 | 856 | +1 |
| Friar | 400 | 276 | 276 | 0 |
| Summoner | 630 | 458 | 460 | +2 |
| Clerk | 1212 | 991 | 992 | +1 |
| Merchant | 1228 | 854 | 855 | +1 |
| Squire | 672 | 496 | 496 | 0 |
| Franklin | 952 | 624 | 640 | +16 |
| Physician | 286 | 229 | 231 | +2 |
| Pardoner | 682 | 489 | 489 | 0 |
| Shipman | 434 | 326 | 326 | 0 |
| Prioress | 256 | 208 | 208 | 0 |
| Sir Thopas | 228 | 188 | 188 | 0 |
| Prologue to Melibee | 48 | 41 | 41 | 0 |
| Monk | 878 | 668 | 673 | +5 |
| Nun's Priest | 696 | 495 | 496 | +1 |
| Second Nun | 553 | 402 | 402 | 0 |
| Canon's Yeoman | 928 | 698 | 700 | +2 |
| Manciple | 362 | 261 | 261 | 0 |
| Parson's Prologue | 74 | 59 | 60 | +1 |
| Troilus Book I | 1092 | 889 | 892 | +3 |
| Short poems | 790 | 593 | 594 | +1 |

Candidates left out, with the reason:

- Skeat's notes on the Franklin's Tale say something else: `madame` (the triage's best candidate,
  7 Franklin lines) is trisyllabic at F.974 and has a "very light" last syllable at F.967 (note to
  F.974), which the rules already give, so the triage's shorter reading contradicts the note;
  `hyeste` is "_read_ th' hy-est-e" (footnote to D.326), three syllables; `knowen` is read
  "_know'n_" at F.1049 (note there), but one global entry breaks 11 lines elsewhere (Fort.10,
  GP.730, KnT.2111 ...); `remoeve` at F.993 has "_Ye remoe-_" in the first foot with the -e
  sounded (note there), three syllables in one foot, which the validator does not count as valid,
  so no entry mends the line; `magicien` is accented "_mágicién_" (note to F.1241), four
  syllables, as the rules already read it.
- `sire` with no final -e mends 20 lines and breaks none, and Skeat prints "sir" beside "sire"
  (A.840, B.33, B.1166), but at line end "sire" rhymes with "shire" (A.355-356), whose -e is
  sounded: the entry would add a fourth rhyme conflict like `were`, so it was left out.
- They break lines somewhere in the 27 texts: `have`, `wolde`, `never`, `sholde`, `more`,
  `love`, `whiche`, `herte`, `hadde`, `many`, `swiche`, `mighte`, `lever`, `seye`, `knowe`,
  `save`, `dide`, `ioye`, `biheste`, `atte` (no final -e or syncope, each breaking 1 to 51 lines);
  the spelling `soverayn` (NPT.4537); and the name `aurelius`, which mends 8 Franklin lines and
  breaks 10, so Chaucer varies its count.
- They break nothing but the pinned volumes give no evidence beyond the count: `sorweful` (11
  lines), `aweye`, `biloved`, `britaigne`, `briteyne`, `floures`, `fyve`, `image`, `leden`,
  `maydenhede`, `riveres`, `guerdon`, `chief`, `iolyer`.

The General Prologue's second pass (#133) worked down `chaucer_gp_skeat.triage.json` (678 of
860 after the Franklin pass) with the same rule: each candidate was tried against every verse
line of all 27 texts and entered only if it breaks none and a pinned volume gives evidence for
the reading. One entry met both (General Prologue 678 -> 680 of 860; Wife of Bath 856 -> 857 of
1264; no line lost anywhere). `tests/test_lexicon_gp_pass.py` repeats the check, pins the mended
lines, and checks that Skeat's clipped spelling occurs in his text and scans.

| Entry | Reading | Evidence | Lines mended |
|-------|---------|----------|--------------|
| `parisshe` | 2 syllables, `pa-rish`, no final -e | Skeat's text prints the clipped form "parish" (A.3307, A.3312, A.3341, B.1166), as it prints "Lordings" for `lordinges` and "touching" for `touchinge` | GP.449, GP.494; WBP.532 |

Candidates left out, with the reason:

- Skeat's notes say something else: `studie` (the triage's syncope candidate, GP.184, 303,
  438) has its -e preserved as a redundant syllable at the medial pause of GP.184 (Notes,
  Introduction, § 21: "At this medial pause there is often a redundant syllable ... Cf. _carie_
  in l. 130; _studie_ in l. 184"); `highte` (GP.616, 719 with no -e) is a word whose -e Skeat
  "may fairly preserve ... from elision, for the greater emphasis" (note to F.30); `hadde` "is
  here emphatic, the final _e_ is not elided. So also in l. 386" (note to A.298), so no global
  clipped entry fits.
- Skeat's note to A.120 says "se-ynt seems to be dissyllabic" (also A.509, A.697), but one
  global two-syllable `seynt` mends GP.120 and breaks GP.697, the line the note cites, and three
  others (MilT.3771, TC1.910, WBP.604).
- They break lines somewhere in the 27 texts: `many`, `over`, `sholde` (mends 59, breaks 26),
  `love`, `come`, `contree`, `redy`, `viage`, `cristes`, `biginne`, `felawe`, `riden`, `ryde`,
  `bettre`, `cause`, `longe`, `made`, `make`, `mete`, `rome`, `sette`.
- They break nothing but the pinned volumes give no evidence beyond the count: `sleves` (GP.93,
  GP.193; Skeat prints only the singular "sleve"), `merye` (GP.782), `maunciple` (GP.567, 586,
  McP.56; the note to A.567 gives the modern spelling "manciple", not a syllable count), and
  `thredbar` (GP.260, 290), whose one-syllable reading is not the word's and mends the lines
  only by covering a miscount elsewhere in them.

### Why lines fail

Every ingest report now says why each failing line fails. `chaucer.failures` reads the cause
from evidence in the line itself and gives each failing line exactly one (`cause` on the line,
with its evidence, the repairs that would make it scan and any equally good alternative cause);
`causes` in the report counts and lists the lines under each, and the report page shows a table
of causes (with the refs) and the cause on every failing line. `chaucer failure-causes FILE...`
prints the counts per text (`--list` the lines, `--cause` one cause, `--format json`), and
`chaucer scan` prints the cause of a failing line.

| Cause | Evidence in the line |
|-------|----------------------|
| `final_e` | a medial -e the validator counts would, unsounded, make the line scan (GP.35 `have`); in a short line, an -e elided before *h* would, sounded (GP.386 `hadde he`) |
| `elision` | a vowel-final unstressed word before a vowel or weak *h* (GP.110 *the usage*, CkP.4346 *many a*), an i/y gliding into an unsounded final -e (CkT.4368 *berie*), or a syncopable inflectional or open medial e syllable (CkT.4365 *dwelled*) |
| `lexicon` | a word with no lexicon entry whose count the rules cannot settle: a vowel sequence they split (GP.77 *viage*; Skeat's I for J in CkP.4338 *Iape*; the `aa` words), a diaeresis they ignore (GP.120 *sëynt*), a Greek name's vowel pair they merge (KnT.860 *Theseus*), or a proper name of three or more syllables (GP.22 *Caunterbury*) |
| `headless` | nine syllables fitting /x/x/x/x/ (GP.294 *Twenty bokes*, GP.391 *In a gowne*): **valid** |
| `broken_backed` | nine syllables, an iambic half-line then a stressed syllable across the break after the second or third foot (KnT.1322, KnT.2091): **valid** |
| `variant` | Skeat's editorial brackets (MLT.882 `[eek]`, GP.252c), or a reading recorded in `variants.json` that scans (GP.84 E. Hn. *of greet*; GP.340 Riverside *Julian*) |
| `irregular` | none of the above: no set of up to three single-syllable repairs scans (GP.430) |

The order of tests: a cited variant first; then, for a short line, a lexicon gap or an -e
sounded before *h*; then the headless and broken-backed patterns for nine syllables; otherwise
the smallest set of single-syllable repairs that scans, ranked elision (and glide) above lexicon
above final -e above syncope, the line taking the category of its best repair. Stress comes from
the transcriber's marks for polysyllables and a function-word list for monosyllables, so the
patterns are evidence, not proof. Headless and broken-backed lines are legitimate Chaucerian
variants: the report counts them in `summary.recognised` and `summary.valid` (passed plus
recognised), leaves them out of `summary.failed_excluding_recognised`, and badges them *valid*
with a note on the page. `passed`, `failed` and `pass_rate` keep the validator's strict verdict,
so the pass rates above, the manifest totals and the passage-validation baseline are unchanged.

Counts per cause per text (a test pins every number):

| Text | Failed | final -e | elision | lexicon | headless | broken-backed | variant | irregular | Valid lines |
|------|--------|----------|---------|---------|----------|---------------|---------|-----------|-------------|
| General Prologue | 184 | 71 | 69 | 35 | 2 | 0 | 3 | 4 | 678 of 860 |
| Knight's Tale | 563 | 210 | 181 | 140 | 3 | 2 | 0 | 27 | 1692 of 2250 |
| Miller's Prologue and Tale | 167 | 81 | 42 | 39 | 0 | 0 | 0 | 5 | 579 of 746 |
| Reeve's Prologue and Tale | 119 | 44 | 30 | 39 | 0 | 0 | 0 | 6 | 351 of 470 |
| Cook's Prologue and Tale | 27 | 10 | 7 | 9 | 0 | 0 | 0 | 1 | 71 of 98 |
| Man of Law | 343 | 140 | 94 | 103 | 0 | 0 | 1 | 5 | 847 of 1190 |
| Wife of Bath | 409 | 212 | 101 | 77 | 1 | 1 | 0 | 17 | 857 of 1264 |
| Friar | 124 | 61 | 26 | 30 | 0 | 0 | 1 | 6 | 276 of 400 |
| Summoner | 172 | 89 | 48 | 28 | 1 | 0 | 0 | 6 | 459 of 630 |
| Clerk | 221 | 111 | 60 | 46 | 0 | 1 | 0 | 3 | 992 of 1212 |
| Merchant | 374 | 153 | 117 | 74 | 2 | 1 | 0 | 27 | 857 of 1228 |
| Squire | 176 | 74 | 60 | 35 | 0 | 0 | 0 | 7 | 496 of 672 |
| Franklin | 328 | 150 | 90 | 79 | 0 | 0 | 0 | 9 | 624 of 952 |

`variant` evidence exists only where it has been recorded: `variants.json` covers 39 General
Prologue units, so the tales' variants show up only through Skeat's brackets.

### Edition-linked apparatus

`chaucer apparatus` shows, for a disputed reading, which witnesses attest or omit it, what each
editor did, and where each statement comes from. One entry covers the Friar's two lines
`GP.252b` / `GP.252c` (Hengwrt has them; Skeat reports the other manuscripts omit them; the
black-letter editions and Tyrwhitt carry them; the Six-Text edition prints them uncounted). Every
report is Skeat's wording from the *Notes* volume, with a locator (the one inference is marked); no manuscript image or later
edition has been collated, and the entry says so. `--corpus corpus/chaucer_gp_skeat.txt` fails if a
disputed line is missing or reads differently. A second entry records Skeat's *aryve* and the
Riverside *armee* at GP.60, with Skeat's manuscript reports and each edition's line. A third records
Skeat's *as hethenesse* (Hengwrt and Harleian 7334) against the Riverside *as in hethenesse* (the
rest) at GP.49, from Skeat's footnote; his vol. 5 note to A. 49 is not consulted and the entry says
so. The committed pages are `corpus/chaucer_apparatus_gp252.html`,
`corpus/chaucer_apparatus_gp-60-aryve-armee.html` and
`corpus/chaucer_apparatus_gp-49-as-in-hethenesse.html` and
`corpus/chaucer_apparatus_gp-179-cloisterlees-recchelees.html`; tests verify all four against fresh renders.
Add witnesses only with a source and locator.

### Variant readings and passage validation

Methods, references, and what is and is not implemented: [`docs/validation-methods.md`](docs/validation-methods.md).

`chaucer variants` prints the variant readings recorded in `src/chaucer/data/variants.json`
(schema `chaucer.variants/1`): for 39 variation units in 36 General Prologue lines, the reading of
each manuscript as Skeat's textual footnote reports it (sigla `E`, `Hn` (alias `Hg`), `Cm`, `Cp`,
`Pt`, `Ln`, `Hl`, and Skeat's group `rest`), what Skeat prints (and, for the first 32 units, what the Riverside prints), whether Skeat
emends, a verbatim quote and locator for every claim, and a confidence level (35 `high`, 4
`medium`; each level is defined in the file). Filters: `--ref`, `--witness` (siglum or alias),
`--min-confidence`, `--editions-differ`. `--corpus FILE` fails (exit 2) if any entry's Skeat line
no longer equals the corpus line. Seven units after GP.803 quote both of Furnivall's pinned 1868
diplomatic witness prints directly by Six-Text line; the first 32 report Skeat's apparatus. No
unverified candidate was admitted, so the data's `uncertain` list is empty.
`scripts/build_gp_variants.py` rebuilds the file from the pinned, checksummed sources and aborts
if any quote is not found verbatim.

`chaucer validate-passage FILE` scores a Middle English verse passage (plain lines, or
`ref<TAB>text` rows; `-` reads stdin) against a reference corpus (default
`corpus/chaucer_gp_skeat.txt`, `--corpus` to change) on six criteria, each reported separately
with its score, counts, the same measurement on the corpus, and what it can and cannot show:

| Criterion | Score | Corpus baseline |
|-----------|-------|-----------------|
| `metre` | share of lines the existing scansion validator accepts | 0.786 |
| `final_e` | share of -e-relevant tokens spelt as the corpus spells them (with sounded or line-final -e per line) | 0.836 sounded or line-final -e per line |
| `rhyme` | share of couplet rhyme pairs attested as couplets in the corpus (with an IPA rhyme check) | IPA check agrees on 0.907 of the corpus couplets |
| `vocabulary` | share of word tokens attested in the corpus | 1,798 forms |
| `line_length` | 1 minus the total variation distance of syllables-per-line distributions | 10: 36%, 11: 50%, 12: 12% |
| `stress` | share of pentameter lines of 9-11 syllables whose word stress fits an allowed template | 0.6814 (509 of 747 aligned lines); 0.642 over the 25 Canterbury texts |

There is no combined score, and lines identical to corpus lines are flagged first. None of the
criteria measures authorship or quality; `--format json` gives the full report.

#### Validation: stress

`chaucer.stress` asks of each pentameter line what the syllable count cannot: can its word stress
sit on five alternating beats? It takes the validator's own scansion (the same syllables, the same
-e decisions) and marks every counted syllable from the stress the transcriber already assigns
(lexicon, then unstressed prefix, then Romance ending, else initial): the stressed syllable of a
polysyllable is stressed; a schwa syllable or one next to the stress is unstressed; a monosyllable
is free, and so is a full syllable two or more away from its word's stress (it may take a
secondary beat, as in *Caun-ter-bu-ry*). A line fits when one template puts no stressed syllable
on an off-beat and no unstressed one on a beat. The templates, each with its source:

| Allowance | Beats (from 0) | Example | Source |
|-----------|----------------|---------|--------|
| iambic | 1 3 5 7 9 | GP.3 *And bathed every veyne in swich licour* | Davis; ten Brink |
| initial inversion | 0 3 5 7 9 | GP.105 *Under his belt he bar ful thriftily* | Davis; ten Brink (the reversed first foot) |
| headless (9 syllables) | 0 2 4 6 8 | GP.294 *Twenty bokes, clad in blak or reed* | Davis; ten Brink; as `chaucer.failures` recognises it |
| broken-backed (9 syllables) | 1 3 4 6 8 or 1 3 5 6 8, the clash across a word boundary | KnT.1322, KnT.2091 | Davis; ten Brink; as `chaucer.failures` recognises it |
| feminine ending | any ten-syllable template plus an unstressed eleventh | GP.1 *Whan that Aprille with his shoures sote* | Davis; ten Brink |

Sources: Norman Davis, "Language and Versification", in *The Riverside Chaucer*, gen. ed. Larry D.
Benson, 3rd ed. (Boston: Houghton Mifflin, 1987); Bernhard ten Brink, *The Language and Metre of
Chaucer*, 2nd ed. rev. Friedrich Kluge, trans. M. Bentinck Smith (London: Macmillan, 1901), the
part on metre; and, for leaving syllables away from the main stress free, Morris Halle and Samuel
Jay Keyser, "Chaucer and the Study of Prosody", *College English* 28 (1966): 187-219.
**uncertain**: the page numbers in Davis, the section numbers in ten Brink and the page range of
Halle and Keyser were not checked against the printed volumes (`stress.UNCERTAIN` records this).

Lines the validator counts outside 9 to 11 syllables have no template to align to: they are
reported `unaligned` and left out of the score, so `stress` does not repeat what `metre` already
judges. Tail-rhyme and bob lines are not checked. The corpus baseline is the point of the score:
over the 25 Canterbury texts, 17,190 pentameter lines, 14,972 aligned, 9,993 fit (0.6674: 9,255
iambic, 640 initial inversion, 71 headless, 27 broken-backed); in the General Prologue 559 of 778
(0.7185). A third of Chaucer's own aligned lines misfit, mostly because the transcriber's stress
is a heuristic: it did not know *bi-* as a prefix (GP.44 *bigan*) and stressed *upon* and *namore* on
the first syllable until #238 fixed those three (the fit rose from 9,635 of 14,899, 0.6467, and
from 515 of 752, 0.6848), and still gives Romance words one stress where Chaucer uses both (*honour*,
*vertu*). A misfit is not a bad line and a fit is not a good one; judge a passage against the
baseline. `validate-passage` reports the criterion with each line's pattern (`/` stressed, `x`
unstressed, `.` free), its allowance or its conflicts; `check-reconstruction` reports the same per
line and in all, without gating on it.

### Hengwrt and Ellesmere: the General Prologue collated

`chaucer collate` sets the two earliest manuscripts of the Canterbury Tales side by side, line by
line, for the General Prologue, lists every substantive variant between them, says which reading
the corpus (Skeat 1900) prints, and shows what each variant does to the line's scansion and rhyme.
The reader has a variants view, `corpus/reader/gp-variants.html`, linked from the reader index and
from every varied line of `gp.html` (marked **E/Hg**).

**The transcriptions.** Both witnesses are F. J. Furnivall's diplomatic prints for the Chaucer
Society, *The Ellesmere MS.* and *The Hengwrt MS. of Chaucer's Canterbury Tales*, Part I (London:
N. Trübner, 1868), public domain (published 1868; Furnivall d. 1910). The scans are on the Internet
Archive; URLs and SHA-256 checksums are in each file's header and in `chaucer.collation.SOURCES`.
`src/chaucer/data/witnesses/gp_ellesmere.tsv` and `gp_hengwrt.tsv` were made from two OCRs of the
Ellesmere print and three of the Hengwrt, then proofed against every page image (25 pages each),
with doubtful readings checked at 300 dpi. They keep Furnivall's spelling, capitals, word division
and virgules, with his italic expansions in plain letters; his square brackets (a letter or word he
supplies) are kept and left out of the comparison. Lines carry Skeat's (= the Six-Text) numbers.
Ellesmere lacks the Friar's couplet `GP.252b`/`c`, and Hengwrt lacks `GP.637-638`; Furnivall prints a
gap for each and notes "no gap in the MS." A check made without the transcriptions in view: every
one of the 30 readings that Skeat's footnotes (`variants.json`) assign to E or Hn is found in them.
No manuscript was consulted directly.

**What counts as substantive.** Spelling, word division (`vn to` / `vnto`), an optional final -e or
-n, a `y-` prefix and numerals in figures (`xxix`) are accidentals. The spelling rules are listed in
`SPELLING_RULES`, and the pairs they do not reach in `SAME_WORD`, each with its reason; a test
fails if any listed pair stops mattering. Every other difference is a unit, classed as `lexical`,
`grammatical` (the same word in another form, each pair named in `GRAMMATICAL_PAIRS`: `were` /
`was`, `dwelleth` / `dwelte`), `addition`, `word_order` or `line`.

**The results** (a test pins them): 108 of 860 lines differ in substance, 115 units (39 lexical,
40 grammatical, 24 additions or omissions, 8 word-order, 4 whole lines). Skeat's text follows E in
70, Hg in 40 and neither in 5. For the effect on metre, Skeat's line is rebuilt with each
witness's substantive readings (and only those: where E and Hg agree against Skeat his words stay)
and scanned by the final -e validator; for the rhyme, the rebuilt last word is classified against the
partner line's as on the rhyme pages. The witnesses' readings get different pass/fail verdicts on 26 lines
(GP.49: E's `as in hethenesse` gives 12 syllables, Hg's `as hethenesse` 11), and change the rhyme on
two: GP.850, where Hengwrt as Furnivall prints it lacks the `so` that rhymes with `mo`, and GP.858,
where Hengwrt ends the Prologue `seyde as ye may heere` against Ellesmere's `seyde in this manere`
(the transcriber does not rhyme `heere` with `chere`; that is its vowel guess, not evidence).
`corpus/collation/gp_hengwrt_ellesmere.json` is the full report and `.txt` the summary; tests
check both, and the variants page, against a fresh build.

### Scholarly tale orders and filters

`src/chaucer/data/tale_orders.json` catalogues all 26 surviving *Canterbury Tales* works (General
Prologue, 24 tales, and Retraction), 10 unassigned General Prologue pilgrims, and 8 orders:
Ellesmere / Tyrwhitt / Riverside (`ellesmere`), Bradshaw / Chaucer Society / Skeat
(`bradshaw-skeat`), the Bradshaw shift applied alone to Ellesmere (`bradshaw-shift`, kind `derived`),
Hengwrt as bound (`hengwrt`), Manly & Rickert's reconstructed Hengwrt (`hengwrt-reconstructed`),
Harley MS 7334 (`harley-7334`), Caxton's first edition (`caxton-first`, about 1476-77) and British
Library Sloane MS 1686 (`sloane-1686`). Orders and sources carry an optional `uncertain` list: claims
that were not verified (page numbers, datings, attributions) are recorded there instead of
being stated as fact. The fourteen recorded for the first six orders and their sources were checked against pinned public-domain printed volumes (see
[Checked against the printed volumes](#checked-against-the-printed-volumes)): five were confirmed
or corrected and removed, and each of the nine left names the volume that would settle it.

`chaucer compare-orders` runs those orders in parallel, checks Kent roadside references
(`Southwark` → `Deptford / Greenwich` → `Rochester` → `Sittingbourne` → `Boughton-under-Blee` →
`Bobbe-up-and-doun`) for geographic monotonicity, computes Kendall tau and rank shifts between
every pair, and supports both linguistic filter-sets (`--form`, `--verse-form`, `--linguistic`) and
narrative filter-sets (`--kind`, `--genre`, `--completion`, `--theme`, `--roadside-only`).
`corpus/canterbury_tale_orders.html` is the self-contained comparison page for all eight orders; a
test verifies it matches a fresh render. The `--genre`, `--verse-form` and `--completion` values
of `compare-orders` are uncited tags in `tale_orders.json`; the cited filters of `tale-order`
(below) have their own vocabulary.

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

#### Filter an order by genre, verse form, estate, link evidence and completeness

`src/chaucer/data/tale_filters.json` classifies all 26 works on five dimensions, each assignment
with its evidence (a source id, and where the text settles it a reference and a verbatim
quotation):

| Flag | Values | Evidence |
|------|--------|----------|
| `--genre` | `romance`, `breton-lay`, `romance-parody`, `fabliau`, `saints-life`, `miracle-of-the-virgin`, `religious-tale`, `exemplum`, `sermon`, `penitential-treatise`, `moral-treatise`, `beast-fable`, `tragedy`, `satire`, `estates-satire`, `frame` | the tale's own words where it names its form (the Franklin's *layes*, F 709-710; the Monk's *Tragedie*, B 3163; *the lyf of seint Cecyle*, G 554; the Pardoner's preaching, C 329), otherwise Cooper's *Oxford Guide* (1996). A work may carry more than one genre; the first is its main one |
| `--verse-form` | `rhyming-couplets`, `rhyme-royal`, `eight-line-stanza`, `tail-rhyme`, `prose` | Benson's Riverside (1987), of the tale proper; notes record prologues in a different form |
| `--estate` | `nobility`, `clergy`, `commons`, `unstated` | the teller's General Prologue portrait line in the committed corpus (the Canon's Yeoman, who has none, from Skeat G 587); Mann (1973) for the scheme. Each teller also has a `detail` such as "learned profession (serjeant at law)", with a note where the three estates do not fit |
| `--completeness` | `finished`, `unfinished`, `interrupted` | for the four that are not finished, the line where the tale stops and Skeat's colophon or apparatus (Cook: *In Hn. only. Blank space in E.*; Squire: *Here the MSS. fail.*; Thopas, Monk: the Host and the Knight stop them) |
| `--link` | `joined`, `joined-before`, `joined-after`, `variant`, `floating` | see below |

Link evidence belongs to pairs of works, so it is worked out per order. The file lists 24 link
passages, each with Skeat's Group and line and its first line quoted: `explicit` (the passage
names or answers the previous tale), `variant` (the apparatus shows manuscripts disagreeing on
which tales it joins) or `spurious` (Skeat's judgement; it joins nothing). In an order, a work is
`joined` when an explicit link joins it to its neighbour before or after, `variant` when only a
variant link does, and `floating` otherwise. For the three orders that follow a manuscript
(`ellesmere` E, `hengwrt` Hn, `harley-7334` Hl), a variant link that the quoted apparatus places
in that manuscript counts as explicit there, and one it says the manuscript lacks counts as no
link. Example: the Host's words after the Merchant's Tale are headed *The Prologe of the Squieres
Tale* in Ellesmere and *Wordes ... to the Frankeleyn* in Hengwrt (E 2419), so the Squire is
joined in `ellesmere`, the Merchant is joined to the Franklin in `hengwrt`, and both stay
`variant` in Bradshaw's editorial order. Under these rules the Man of Law's Tale is the only
floating work in `ellesmere`; in `hengwrt` the Manciple, Man of Law, Second Nun, Clerk and
Parson float (the Parson's Prologue names the Manciple, who does not precede him there).

```sh
chaucer tale-order --list-filters                         # every value, its meaning, how many works
chaucer tale-order ellesmere --completeness interrupted   # Sir Thopas and the Monk, with evidence
chaucer tale-order ellesmere --genre fabliau --genre beast-fable --estate clergy
chaucer tale-order hengwrt --annotate                     # every work's classes and links, no filter
chaucer tale-order ellesmere hengwrt --genre fabliau --genre romance
chaucer tale-order ellesmere hengwrt --link floating --format json
chaucer tale-order ellesmere hengwrt --verse-form rhyme-royal --format html -o rr.html
```

Repeating a flag gives alternatives; different flags must all hold. With one order id the
output lists the works that pass, each with its rank in the full order, its classes and the link
(or none) to the work before and after it, then the sources cited with their `uncertain` notes.
With two ids each order is filtered on its own and the two filtered sequences are diffed as
above (positions are within the filtered sequences); works whose link state differs between the
orders are listed after. `--format json` gives every assignment's evidence. `--format html`
takes any number of ids (none means all eight) and writes a self-contained page with the orders in
parallel columns, each junction marked with its link and Skeat reference, a classification table
with the evidence, the link catalogue and the sources. `corpus/tale_order_filters.html` is that
page for all eight orders without a filter; a test checks it against a fresh render.

What was and was not verified: every quotation (74) was found in the pinned Skeat file
(`22120-8.txt`, SHA-256 in the data file) or, for `GP.` refs, in the committed corpus, by
`python scripts/check_tale_filters.py 22120-8.txt`. Line numbers were read from Skeat's margin
numbers. Assignments credited to Benson, Cooper and Mann were not checked against the printed
volumes; each of those sources carries an `uncertain` note saying so, and no page numbers are
given.

### Sources and analogues, and the pilgrims who tell no tale

`src/chaucer/data/sources_analogues.json` lists, for each of the 24 tales in the tale-order
catalogue, the texts it is known to draw on and the texts that tell the same story: 78 entries,
each with author, work, language, date, the part of the tale it bears on, and a relationship:

| Relationship | Meaning | Entries |
|--------------|---------|---------|
| `direct-source` | a text Chaucer worked from (Boccaccio's *Teseida* for the Knight, Petrarch and *Le Livre Griseldis* for the Clerk, Trevet for the Man of Law, Renaud de Louens for Melibee) | 25 |
| `analogue` | the same or a similar story that Chaucer is not shown to have used, earlier or later (every *Decameron* novella is listed here, with the caveat that whether Chaucer knew the *Decameron* is disputed; the Cook's one entry, the *Ayenbite of Inwyt* beside his rotten-apple proverb, bears on two lines only) | 40 |
| `disputed` | scholars disagree whether Chaucer used it, or whether it was only an ultimate source (Gower's Constance; Peraldus and Raymond of Peñafort for the Parson) | 13 |

Every entry and every tale-level note (for example, that no source of the Cook's Tale's story is
known) cites at least one scholarly source: the Riverside explanatory notes (Benson 1987) and Cooper's
*Oxford Guide* (1996) throughout, and Severs (1942), Petersen (1901), Loomis (1940) and Reames
(1978) where their studies make the case. Anything not verified (a date, an attribution, a
novella's number, whether Chaucer used the text at all) is written into the entry's `uncertain`
list; 41 entries carry one and are reported as uncertain. Skeat's *Account of the Sources* (vol. 3)
and *Notes* (vol. 5) and Macaulay's Gower (1900), read at pinned URLs, are cited with their section
or note; no page numbers are given for the modern studies, because those were not checked against
the printed volumes, and line numbers are given only for the committed corpus.
Where a committed text names its own source the line is quoted (`KnT.2294` *In Stace of Thebes*;
`MLP.99`, the poverty stanzas from Innocent III).

For the ten General Prologue pilgrims who tell no tale (the Knight's Yeoman, the second and third
priests, the five guildsmen, the Plowman and the Host) the same file quotes what the General
Prologue says about them and what the links in the committed corpus (Miller's, Reeve's and Cook's
Prologues, the Man of Law's Introduction and Epilogue) say: 101 quotations (106 with the five in the tale entries), each a corpus
reference and a verbatim part of that line. Only the Host speaks in those links; for every other
pilgrim the file records that the links do not name them, and a check confirms it (the Miller's
and the Reeve's carpenters are listed as mentions of someone else, not the guildsman).

```sh
chaucer sources                                  # all 24 tales, then the cited sources in full
chaucer sources clerk franklin                   # selected tales
chaucer sources --relationship disputed --language french
chaucer sources --certain-only --format json     # only entries with nothing unverified
chaucer sources --check                          # every quotation against the committed corpus
chaucer pilgrim-evidence                         # the ten pilgrims who tell no tale
chaucer pilgrim-evidence host --format json
```

`--relationship` and `--language` may be repeated (alternatives); a language matches when it is
part of the entry's language (`french` matches Old French, Middle French). `sources --check` exits
1 if any quotation is not on its line, a portrait bound is not a corpus line, or a pilgrim recorded
as absent from the links is named in one.

### Checked against the printed volumes

`src/chaucer/data/printed_checks.json` (schema `chaucer.printed-checks/1`) takes every recorded
uncertainty in `tale_orders.json` (the first six orders and their sources: 14) and in the entries and
notes of `sources_analogues.json` (46 entries and one note; the seven entries added later carry no uncertainty), and records what a public-domain
printed volume says about it. Nine volumes were fetched at a pinned URL, and each one's SHA-256 is
in the file:

| Volume | Pinned file |
|--------|-------------|
| Skeat, *Complete Works*, vol. 3 (1900): *An Account of the Sources of the Canterbury Tales* | Project Gutenberg #45027 via GITenberg, `45027-8.txt` |
| Skeat, vol. 4 (1900): Introduction and textual footnotes | #22120, `22120-8.txt` (the file the corpus already pins) |
| Skeat, vol. 5 (1900): *Notes to the Canterbury Tales* | #43016, `43016-8.txt` (the file `build_gp_variants.py` pins) |
| Furnivall, *A Temporary Preface to the Six-Text Edition* (1868) | Internet Archive OCR text, `temporarypreface00furnrich_djvu.txt` |
| Macaulay, *The English Works of John Gower*, vol. I (EETS e.s. 81, 1900) | Internet Archive OCR text, `englishworksjoh02macagoog_djvu.txt` |
| Kaluza (ed.), *Libeaus Desconus* (Altenglische Bibliothek 5, Leipzig, 1890) | Internet Archive OCR text, `libeausdesconusd00kaluuoft_djvu.txt` |
| Paris (ed.), *Le Livre du Voir-Dit* of Guillaume de Machaut (Société des bibliophiles françois, 1875) | Internet Archive OCR text, `lelivreduvoirdit00guil_djvu.txt` |
| Skeat, vol. 1 (1900): *The Romaunt of the Rose; Minor Poems* | Project Gutenberg #43089 via GITenberg, `43089-8.txt` |
| Furnivall, Brock and Clouston (eds.), *Originals and Analogues of some of Chaucer's Canterbury Tales* (Chaucer Society, 1872-1887): Clouston's essays | Internet Archive OCR text, `originalsanalogu00furnuoft_djvu.txt` |

Every piece of evidence is a verbatim quotation (whitespace squashed; Skeat's `_italic_`
underscores and the OCR's misreadings kept) with a locator and the line range of the pinned file it
is on. Each check has one outcome:

| Outcome | Meaning | Checks |
|---------|---------|--------|
| `confirmed` | the printed text confirms the claim; the uncertainty is removed and the entry cites the volume | 11 |
| `corrected` | the entry now says what the printed text says; the uncertainty is removed or narrowed | 5 |
| `kept` | no pinned volume settles it; `settle_with` names the volume that would (four are reworded to record what Skeat says against the entry; others are narrowed to what a pinned volume does say) | 47 |
| `added` | a pinned volume contradicts a claim that was not flagged; the disagreement is now an uncertainty | 4 |
| `new-entry` | an entry added from the printed text (the Cook's Tale had one; the Franklin, Pardoner, Man of Law, Manciple and Clerk gained seven more in the second pass) | 8 |

Cleared: Furnivall's pages 9-44 are exactly his § 3 on the order of the tales; Skeat lists
Tyrwhitt's order tale by tale, and it is the Ellesmere sequence; Furnivall reports Bradshaw's move
of the Shipman's fragment (p. 22) and proposes moving Group C before Group D himself (p. 25), so
both moves of the Chaucer Society order are attributed; Hengwrt's Parson's Tale is lost after I
550; Skeat's B-type of manuscript, whose best example is Harley 7334, puts the Second Nun and
Canon's Yeoman before the Doctor and Pardoner; Trivet's chronicle is "about A.D. 1334"; Macaulay
dates the first recension of the *Confessio Amantis* 1390 (against Skeat's 1382-5, after Pauli),
which clears the four Gower entries; Skeat reads B 77-89 as aimed at Gower; the four stanzas of the
Man of Law's Tale from the *De miseria* are B 421-7, 771-7, 925-31 and 1135-41; the Pardoner's
novella is no. lxxxiii (1525) or lxxxii (1572); Skeat names the two Latin versions of the Friar's
story; Paris dates Machaut's *Voir-Dit* 1363-1364 (p. xxxi). Recorded against the entries: Skeat numbers Masuccio's novella 49 (not 29), gives *Gombert*
to Jean de Boves, dates *Cléomadès* 1275-1283, gives the *Comoedia Lydiae* to Matthew of Vendôme
and the French *Melibee* to Jean de Meun, derives the Second Nun's second source from Simeon
Metaphrastes, denies that Chaucer took the Franklin's story from the Italian, and (before Petersen)
gives the Parson's source as Frère Lorens. The entries keep the modern attributions they cite and
say that the printed volume disagrees. The Cook's Tale has its first entry: Skeat's note to A 4406
sets the Cook's rotten-apple proverb beside the *Ayenbite of Inwyt* (1340); it bears on two lines,
and the tale's note still says no source of the story is known.

`corpus/printed/<volume>.txt` holds the quoted lines of each pinned file, numbered as in that file,
under a header with the file's URL and SHA-256. `chaucer sources --check` checks every quotation
against those excerpts, checks that the data files agree with every outcome (a confirmed
uncertainty must be gone, a kept one still recorded), and fails if any recorded uncertainty has no
check; `--printed-root` names the folder that holds `corpus/printed/` (default: the current one).
`scripts/check_printed_sources.py` does the same against the full pinned files.

### Missing tales: ledger, daily brief and reconstruction check

The Host's plan (GP.791-794) gives each pilgrim two tales on the way to Canterbury and two on the
way home. `chaucer reconstruct-plan` works out which of those slots have no surviving tale, from
the tale-order catalogue and the lines quoted in `src/chaucer/data/reconstruction.json`. It does
not assert one number. Counting every pilgrim the Prologue introduces (three priests as three)
plus the narrator, and leaving out the Host (GP.814, judge, not teller), gives 31 tellers, 124
slots, 23 filled and **101 missing**. Reading GP.164 as one priest gives 93; giving the Canon's
Yeoman, who joins at G.556, a full share gives 104; the one-tale-each plan the Parson's Prologue
implies (I.16) leaves 9. Every General Prologue quotation is checked against the corpus in the
tests. G.556 and I.16 are cited by group and line in Skeat 1900 (PG #22120, checksum in the data).

The missing slots run one a day from 2026-12-01: outbound before homeward, first tale before
second, tellers with a surviving tale in the chosen manuscript order (`--order`, default
`ellesmere`), the rest in General Prologue order. After the last missing slot (101 under the
default reading; each `--plan` / `--counting` choice has its own count) the cycle starts again.
`chaucer reconstruct-brief --date YYYY-MM-DD` prints that day's slot with the teller's portrait
quoted from the corpus, their surviving tales, the verse form to follow, the evidence, and the
header a reconstruction must begin with.

`chaucer check-reconstruction FILE` is the gate every reconstruction passes, whether
`reconstruct-tale` (below) made it or something else did: it refuses a file that is not labelled `machine reconstruction`, omits
its slot, plan or counting rule, names a slot that is filled or unknown, gives Chaucer or a
placeholder as its generator or no date for it, has an `author` line anywhere, cites a source
that does not resolve to a catalogue source id or a forward corpus range, is checked against a
corpus other than the one the data quotes, or copies a corpus line verbatim. Files that pass are
scanned line by line with the final -e validator (`--min-pass-rate` sets a floor) when the slot's
form is pentameter; prose and tail-rhyme slots are accepted without a meter gate. Analogue ids
(`analogue:<id>`, from `src/chaucer/data/composition.json`; `--composition` to replace it) resolve
as sources too. `corpus/missing_tales_ledger.html` is the ledger page; a test verifies it matches
a fresh render.

### Reconstructing a tale for a pilgrim who has none

Nine pilgrims under the default count have no surviving tale: the Knight's Yeoman, the second and
third priests, the five guildsmen and the Plowman. `chaucer reconstruct-tale --pilgrim KEY`
(teller keys as in `reconstruct-plan`; `--slot` picks one of the pilgrim's four slots, default the
first) or `--date YYYY-MM-DD` (the slot the schedule gives that day) runs four steps, subject to
the source-fidelity refusal described below:

1. **Evidence.** The pilgrim's portrait quoted from the corpus; the portrait lines the prologue
   draws on (each checked to contain the quoted word); every other corpus line naming the pilgrim;
   what the data records about links between tales (recorded, not computed: only the General
   Prologue is in the local corpus); and two public-domain analogues per pilgrim, each with its
   nineteenth-century edition, a paraphrased summary, and an `uncertain` list of what was not
   checked against the printed volume. The Plowman has *Piers Plowman* (B-text) and *Pierce the
   Ploughmans Crede*; the Yeoman the *Gest of Robyn Hode* and *Gamelyn*; the guildsmen the *Tale of
   Beryn* and the York *Building of the Ark*; the priests *Handlyng Synne* and the *Gesta Romanorum*.
2. **Plan.** The slot's analogue (the two alternate across the four slots) gives the beats; a
   prologue drawn from one portrait line comes first and a closing couplet last.
3. **Draft.** Each narrative beat requires a literal passage reviewed for that analogue, beat,
   gloss and verse form in `chaucer.fidelity`. Generic templates are available for introductions,
   morals and closes. An unreviewed beat stops the run with its number and description before
   any draft is written. The reviewed passage must also pass scansion and copying checks.
4. **Score.** The draft is written as a reconstruction file and put through
   `check-reconstruction`; the result is reported with every line's syllable count and verdict.
   It is also run through `validate-passage` against the General Prologue (metre, final -e,
   rhyme, vocabulary, line length, each scored on its own, no combined score).

Every line is labelled `machine reconstruction` with the sources of its beat: in the file, each
couplet sits under a `# beat N ... [machine reconstruction] after <sources>` row and the header
carries the label notice; in `--format json`/`text`, each line carries the label and its sources.
The generator is named `template composer chaucer.compose/1` with the SHA-256 of the composition
data and a date (the slot's first scheduled day unless `--date` is given); nothing is attributed
to Chaucer or to the owner. No complete story currently has reviewed passages for all its narrative
beats; all slots are refused. The two reviewed St Eustace passages cover only the captain's station
and his life before conversion. The first passage uses the existing MR.13–14 couplet of the
December 14 machine draft, keeping the hunt with the vision in the third narrative beat
(Caxton's *Golden Legend*, vol. 6, p. 40). The vision and later beats, including the family's
martyrdom, need reviewed verse.
The committed Plowman sample and daily folders through 2026-12-11 are unchanged historical
records, reproduced by a date-limited replay of the old composer, not by the live composer. They
have not thereby been established as faithful to their sources.

What this is not: a template engine writes formulaic verse, not Chaucer's; the validator checks
syllable count and final -e, and the stress check uses heuristic word stress, so a line that
passes is countable, not good; and the analogue summaries are paraphrase. Still open: the owner's ask that each original pass through
all ten filters at least once (one filter per cycle of the schedule; the brief already reports
the cycle, but the ten filters are not yet defined); and validating a reconstruction against
manuscript and editorial evidence beyond meter.

### Reconstructing the other tales of a teller who has one

The 22 tellers who have a surviving tale (21 General Prologue pilgrims and Chaucer the pilgrim)
own 65 of the 101 missing slots: their second outbound slot and both homeward slots (Chaucer's
two surviving tales fill his outbound pair, so only his homeward slots are missing).
`chaucer reconstruct-tale --pilgrim KEY [--slot SLOT]` serves them with the same four steps. The
Canon's Yeoman, who joins at G.556 and has no General Prologue portrait, is not served; under the
`portraits-and-canons-yeoman` counting rule his three slots are refused and the daily run skips
them.

1. **Evidence.** Besides the portrait, the portrait traits and the other General Prologue lines
   naming the teller, the dossier cites the teller's surviving tale by its range in the committed
   corpus text (`chaucer_cl_skeat:ClT.57-ClT.1176`; Chaucer's two tales, Sir Thopas and Melibee,
   both), with the tale's first and last lines; the other parts of that text (prologues, links,
   envoys) by range, computed from the file, not recorded by hand; and every entry for the tale in
   `src/chaucer/data/sources_analogues.json` (author, work, relationship, citations, and what is
   uncertain). The ranges are in `composition.json` under `tellers` and a test checks each is
   exactly the tale's part of its text.
2. **Plan.** Each teller has two cited models, chosen to keep the catalogue genre of the
   surviving tale (the reason is recorded as `choice` and reported as `analogue_choice`); they
   alternate over the teller's slots. Nine new public-domain analogues were added, each with its
   edition and an `uncertain` list (nothing was checked against a printed volume): *Sir Gawayne
   and the Grene Knight* (Morris, 1864), *Havelok the Dane* (Skeat, 1868), *Floriz and
   Blauncheflur* (Lumby, 1866), *Sir Orfeo* (Zielke, 1880), *Dame Sirith* (Wright, 1844), Caxton's
   *Reynard the Fox* (Arber, 1878), the Golden Legend's St Eustace and Theophilus (Ellis, 1900) and
   Lydgate's *Fall of Princes* (Pynson, 1494). Gower's Apollonius is deliberately not used: the
   Man of Law's Introduction names it (MLI.81) among the cursed stories he will not rehearse
   (MLI.89). The prologue beat
   cites the portrait line and the surviving tale's range, and its template says the teller has
   told a tale already (templates with `"scope": "told"` serve only these tellers, so the drafts
   for the nine taleless pilgrims are unchanged).
3. **Verse form.** The draft follows the form of the teller's surviving tale where the composer
   writes it, and the plan (`verse_form`, `model_verse_form`, `verse_form_reason`) and the file's
   `# model:` row say which:

| Surviving tale's form | Tellers | Draft written in | Why |
|-----------------------|---------|------------------|-----|
| `heroic_couplet` | 15 | heroic couplets | followed |
| `rhyme_royal` | the Prioress, the Second Nun, the Clerk, the Man of Law | rhyme royal (ababbcc), one stanza per beat, under a `# form: rhyme_royal MR` row | followed; validation reads the stanza's rhyme pairs |
| `monk_stanza` | the Monk | the Monk's stanza (ababbcbc), one stanza per beat, under a `# form: monk_stanza MR` row | followed; each template cites every rhyme pair from the committed rhyme index |
| `prose` | the Parson | heroic couplets | the composer writes verse only |
| `tail_rhyme` | Chaucer (Sir Thopas, then Melibee) | six-line tail-rhyme stanzas (aabccb), one sourced stanza per beat | followed; four-stress main lines and three-stress tails model Skeat’s Thop.2017–2022 |

   The choice for each form is data (`forms` in `composition.json`), with its reason.
   `check-reconstruction` keys its meter gate to the slot's recorded form, so it scans the Monk's
   drafts (his stanza is pentameter) but not the Parson's or Chaucer's; the composer scans every
   line of every draft regardless, and every line passes.

   **The Monk's stanza.** Twelve `monk_stanza` templates (`*-mk-1`, one for each beat function,
   `"scope": "told"`) serve the Monk's three missing slots (`monk.outbound-2`, `monk.homeward-1`,
   `monk.homeward-2`): 9 beats each, 72 lines, no template used twice in one draft. Each stanza
   rhymes ababbcbc, and its five rhyme pairs (lines 1-3, 2-4, 4-5, 5-7, 6-8, the pairs
   `chaucer.corpus.rhyme_pairs` reads in the Monk's Tale) are fixed words recorded under
   `rhymes`, each with the two corpus lines of a pair in `corpus/rhyme/rhyme_index.json` that
   rhymes the same two words (`richesse` / `worthinesse` at `PhyT.3`/`PhyT.4`, and so on); all are
   pairs the index classes as feminine or masculine rhymes. The loader refuses a Monk's-stanza
   template with a pair missing, out of order, on other words or ending in a field or a choice;
   `compose.verify_template_rhymes` checks every citation against the committed index (a test
   runs it). The b-rhyme runs through four words, so its three pairs chain (`richesse` /
   `worthinesse` / `gentilesse` / `bisinesse`). The rhyme words are attested; the lines are not
   Chaucer's and copy no corpus line. Twelve `tail_rhyme` templates likewise cite Skeat's
   *Sir Thopas* stanza Thop.2017–2022 in `corpus/chaucer_th_skeat.txt`, use its aabccb scheme
   and 443443 feet, and label every resulting stanza as machine reconstruction. Only the Parson's
   prose is still written as couplets.
4. **Score.** As above: `check-reconstruction` (the tale ranges resolve as sources, through the
   same table as the analogue ids) and `validate-passage` against the General Prologue.

All 101 missing slots under the default plan can be planned, but none currently has every
narrative beat reviewed and the composer refuses them. The 25 rhyme-royal stanza templates,
the 12 Monk's-stanza templates and six
`told` couplet prologues were written against the validator, with every `[a|b]` choice
grammatical whichever is taken.

### Full-length reconstructions

The historical daily composer filled one template couplet per beat, producing about twenty lines.
`chaucer reconstruct-full` (`chaucer.fulltale`, data in `src/chaucer/data/full_tales.json`)
makes one complete tale and writes it, with everything that supports and scores it, to a dated
folder under `corpus/reconstructions/full/`. `--tale ID` picks the tale (default the Knight's
Yeoman's); each tale names its folder in the data (`folder`, the date it was made, with a suffix
when more than one tale was made that day), and `--out-dir` overrides it. Six tales have been
made, each by the same pipeline and instruments:

| Tale | Pilgrim | Folder | Lines | Scan | Fail any criterion |
|------|---------|--------|-------|------|--------------------|
| `yeoman-knights-servant.outbound-1.full` | the Knight's Yeoman | `2026-12-01/` | 220 | 220 | 0 |
| `plowman.outbound-1.full` | the Plowman | `2026-12-01-plowman/` | 202 | 202 | 0 |
| `carpenter.outbound-1.full` | the Carpenter (a guildsman) | `2026-12-01-carpenter/` | 204 | 204 | 0 |
| `second-priest-with-prioress.outbound-1.full` | the second of the Prioress's three priests | `2026-12-02-second-priest/` | 200 | 200 | 0 |
| `haberdasher.outbound-1.full` | the Haberdasher (a guildsman) | `2026-12-02-haberdasher/` | 204 | 204 | 0 |
| `third-priest-with-prioress.outbound-1.full` | the third of the Prioress's three priests | `2026-12-14-third-priest/` | 266 | 266 | 0 |

No line in the six folders fails any criterion. The `stress` criterion (see "Validation:
stress") was added after the first three tales were written, and 189 of their lines misfit it
(Yeoman 65, Plowman 68, Carpenter 56). The 158 couplets that held those lines were rewritten
against it (#102), keeping each episode's plot, analogue and sources. The last three tales were
written against every criterion, stress included.

#### The Knight's Yeoman

**Pilgrim.** The Knight's Yeoman, slot `yeoman-knights-servant.outbound-1`. Of the nine
pilgrims with no surviving tale, he has the longest portrait of his own (GP.101-117, 17 lines;
the sources data quotes 10 details from it). The guildsmen's portrait (GP.361-378, 18 lines) is
shared by five men, the Plowman's has 13 lines, and the two priests share one. No link in the
committed corpus names any of the nine, so the portrait decides. `evidence.json` holds that
comparison, computed from the data, beside the reason.

**Tale.** It follows the *Gest of Robyn Hode* (a yeoman lends a knight in debt to an abbot the
money to redeem his land, and is repaid) and *Gamelyn* (a false sheriff, a rescue, a judgement).
The yeoman's gear and calling come from his portrait. There are 28 episodes and 220 lines of
heroic couplets: a link in which the Host asks for the tale, 26 episodes, and a closing link.
The couplets were written for this project by a machine. Every line is labelled `machine
reconstruction` and carries its episode's sources (analogue ids and General Prologue refs), and
nothing is attributed to Chaucer or to the owner. A line in the data may offer `[a|b]` readings;
the first one that scans and copies no line of any committed text is used. If none scans, the
first is kept and reported. Here every line scans with its first reading.

**Checks.** The draft as written passes `check-reconstruction`: label, provenance, sources
resolved and no verbatim General Prologue line, with 220 of 220 lines scanning. No line copies
any of the 25 committed texts. The draft is also put through `validate-passage` against all 25
texts (17,397 verse lines). The scores are metre 1.0000, final -e 1.0000, rhyme attestation
1.0000, vocabulary 1.0000, line length 0.8199 and stress 1.0000 (the corpus: 0.642), with no
combined score. `failures.json` lists no failing line:

| Criterion | A line fails when | Lines |
|-----------|-------------------|-------|
| `metre` | the final -e validator rejects it | 0 |
| `final_e` | a word is spelt with or without -e where the corpus has only the other spelling | 0 |
| `rhyme` | its couplet is not a rhyme pair anywhere in the corpus, or the transcriber's IPA does not rhyme the two words | 0 |
| `vocabulary` | it uses a word form the corpus never uses | 0 |
| `line_length` | its word count is outside the corpus mean plus or minus two standard deviations | 0 |
| `stress` | it has 9 to 11 syllables and its word stress fits no allowed template (see "Validation: stress") | 0 |

The first draft failed 118 lines (final -e 5, rhyme 94, vocabulary 54): rhyme pairs the
transcriber's IPA makes but Chaucer never uses as a couplet, and forms the corpus never has
(*Barnesdale*, *Hobbe*, *shillinges*, *payment*, *justice*). The 67 couplets with a failing line
were rewritten against the instruments, as the Plowman's and the Carpenter's were: every rhyme
pair is one Chaucer uses as a couplet in the 25 texts and that the transcriber's IPA also rhymes,
and every word form occurs in the corpus. The servant is now *Perkin* and the abbot's guest a
man of law, since *Hobbe* and *justice* are not corpus forms (and *iustice*, which is, the
transcriber reads with a vowel *i*), and the story, its 28 episodes, their sources and the
220-line length are unchanged. None of these criteria measures quality or authorship.

| File | Content |
|------|---------|
| `index.html` | Readable, self-contained page: label, the choice of pilgrim, evidence, plan, the tale with every line's syllable count and verdict, the scores, and every failing line with its reasons |
| `draft.txt` | The reconstruction file: required header, then every couplet under a `# beat N ... [machine reconstruction] after <sources>` row |
| `evidence.json` | The composer's dossier (portrait, traits, mentions, links, analogues), the sources data on the pilgrim, and the comparison of the nine pilgrims |
| `plan.json` | The episodes, each with its function, gloss, sources and line count |
| `scansion.json` | Every line with its label, sources, syllables, verdict and final -e decisions |
| `validation.json` | The `check-reconstruction` report and the passage validation against the whole corpus |
| `failures.json` | Every line that fails a criterion, with the criterion and the reason, and the counts |
| `README.md` | A summary that opens with the label |

The same data, corpus and lexicon give the same folder byte for byte. A test checks the
committed folder against a fresh build, and `chaucer status` lists the run.

#### The Plowman and the Carpenter

Two more pilgrims with no surviving tale went through the same pipeline: evidence dossier, plan,
draft, `check-reconstruction`, the verbatim check against all 25 texts, and `validate-passage`
against all 25 texts (17,397 verse lines). Each folder has the same eight files as the Yeoman's,
and the reason each pilgrim was chosen is in its `evidence.json` and on its page.

- **The Plowman** (`plowman.outbound-1`, folder `2026-12-01-plowman/`). After the Yeoman he has
  the longest portrait of his own (GP.529-541, 13 lines). The tale follows *Piers Plowman* B,
  Passus VI-VII (Piers will plough his half-acre before he guides the folk to Truth; the wasters;
  the knight; Hunger; Truth's pardon, which a priest scorns and Piers tears) and closes with
  *Pierce the Ploughmans Crede* (friars of each order slander the others and ask for money; a poor
  ploughman in the mire teaches the Creed). 25 episodes plus a closing couplet, 202 lines.
- **The Carpenter** (`carpenter.outbound-1`, folder `2026-12-01-carpenter/`), the first of the five
  guildsmen (GP.361-378). Of their two analogues, the York *Building of the Ark* is a craft pageant
  about a ship built of timber, so the Carpenter tells it: God sees the world's sin, calls the aged
  Noah, who protests that he has no craft, and teaches him to fell, hew, measure, rib, nail and
  pitch the ship; the neighbours mock; the household and the beasts go in as the rain begins. The
  frame comes from the portrait: the livery of a great fraternity, knives mounted in silver, the
  dais in the guildhall, the alderman's wife called madame. The mocking neighbours and Noah's
  household scene are the reconstruction's own and are labelled as such like every line. The
  *Tale of Beryn* (a trickster tale at law) is not used. 25 episodes plus a closing couplet,
  204 lines.

Every line of both scans (202/202 and 204/204), so both pass `check-reconstruction` with no line
copied from any committed text. The couplets were written against the instruments: each rhyme
pair is one that Chaucer uses as a couplet somewhere in the 25 texts and that the transcriber's
IPA also rhymes, and every word form occurs in the corpus. The scores:

| Criterion | Plowman | Lines failing | Carpenter | Lines failing |
|-----------|---------|---------------|-----------|---------------|
| `metre` | 1.0000 | 0 | 1.0000 | 0 |
| `final_e` | 1.0000 | 0 | 1.0000 | 0 |
| `rhyme` | 1.0000 | 0 | 1.0000 | 0 |
| `vocabulary` | 1.0000 | 0 | 1.0000 | 0 |
| `line_length` | 0.7692 | 0 | 0.8308 | 0 |
| `stress` | 1.0000 | 0 | 1.0000 | 0 |

The `line_length` score is one minus the distance between the passage's syllables-per-line
distribution and the corpus's, in which many lines fail the validator; a passage where every line
scans cannot match that spread, so the score is below 1. No line of either tale has a word count
outside the corpus mean plus or minus two standard deviations, which is what makes a line fail
the criterion. The couplets were first written before the `stress` criterion existed, and 68
Plowman lines (69 after the Knight's Tale lexicon pass, #87) and 56 Carpenter lines misfit it
(fit rates 0.6634 and 0.7255). Those couplets were
rewritten against it (#102): every line now fits, against the corpus's own 0.642. In five
couplets the Plowman's rhyme words changed (*mere* / *Millere*, *brother* / *other*, *corn* /
*biforn*, *man* / *bigan*, *y-bore* / *bifore*), and in five the Carpenter's did (*man* /
*bigan*, *wille* / *fulfille*, *mercy* / *stedfastly*, *anon* / *echon*, *deys* / *burgeys*).
The original line could not be made to fit with those words at the line end (the heuristic
stresses *Millere*, *biforn* and *bigan* on the first syllable, for example). The new pairs are attested couplets in the corpus that the IPA also
rhymes. Passing every
criterion would not make the verse good or Chaucerian: the stress check rests on the
transcriber's heuristic word stress, and attested rhymes and words are attested, not well used.
Adding these tales changed the SHA-256 of `full_tales.json`, which the Yeoman's draft header and
`validation.json` record, so those two files were regenerated; nothing else in that folder
changed.

#### The Second Priest and the Haberdasher

Two more tales (#103) went through the same pipeline, written this time against all six
`validate-passage` criteria, stress included: every line of both scans (200/200 and 204/204),
`check-reconstruction` accepts both drafts, no line copies a line of any committed text, and no
line fails any criterion (`failures.json` is empty in both folders; a test asserts all of this).

- **The Second Priest** (`second-priest-with-prioress.outbound-1`, folder
  `2026-12-02-second-priest/`), the first of the Prioress's three priests to have a tale. Their
  portrait is half a line ("and preestes thre", GP.163-164) and nothing tells the second from the
  third; the second is taken because his slot comes first in the default schedule, and the tale
  stands only under the default count of three priests (GP.164's reading is disputed). It follows
  the *Handlyng Synne* exemplum of the dancers of Colbek: on Christmas night young folk carol in the
  churchyard during mass, mock the priest who bids them come in, and are cursed by him to dance
  for a year; at the year's end they fall as dead, the bishop absolves them, some die, and the
  living shake all their lives; the priest repents of cursing in anger. It closes with a
  moralisation in the manner of the *Gesta Romanorum* (the dance is the world, the priest Christ,
  the year our life, the earth our grave) and the Host's answer. The details beyond the composition
  data's summary of the exemplum (the priest's daughter and her brother, the sinking to the knee and
  the waist, the bishop, the five who live) follow the compiler's recollection and were not checked
  against Furnivall's edition; the tale's `choice` says so. A prologue, 13 episodes and a close,
  200 lines.
- **The Haberdasher** (`haberdasher.outbound-1`, folder `2026-12-02-haberdasher/`), the second
  guildsman. The shared portrait (GP.361-378) individuates none of the five, so he is chosen from
  outside it: he is named first (GP.361), his slot is the next guildsman's in the schedule, and a
  seller of small wares suits the guildsmen's other analogue, *The Tale of Beryn*, now that the
  Carpenter has told the York *Building of the Ark*. A wasteful burgess's son of Rome repents and
  sails with wares; a storm brings him to a city of tricksters, who cheat him at law (a dice wager to
  drink the sea, a blind man's lent eyes, a false wife, a claim to his wares); a poor halt man wise
  in the town's law turns each claim back on its maker in court; his goods are restored, and at
  home he becomes a true merchant on the guildhall dais. The frame comes from the portrait (livery,
  silver knives, dais, the wives called madame). Beryn and Geffrey are not word forms of the
  corpus, so the vocabulary criterion leaves them unnamed (the young man, the halt man); the four
  tricks and their answers follow the compiler's recollection of *Beryn* and were not checked
  against Furnivall and Stone's edition. 10 episodes between a prologue and a close, 204 lines.

| Criterion | Second Priest | Lines failing | Haberdasher | Lines failing |
|-----------|---------------|---------------|-------------|---------------|
| `metre` | 1.0000 | 0 | 1.0000 | 0 |
| `final_e` | 1.0000 | 0 | 1.0000 | 0 |
| `rhyme` | 1.0000 | 0 | 1.0000 | 0 |
| `vocabulary` | 1.0000 | 0 | 1.0000 | 0 |
| `line_length` | 0.8308 | 0 | 0.8308 | 0 |
| `stress` | 1.0000 | 0 | 1.0000 | 0 |

As with the other tales, the `line_length` score is below 1 because every line scans and the
corpus's own spread includes its failing lines; no line's word count is outside the corpus mean
plus or minus two standard deviations. Writing to the stress criterion meant keeping every
polysyllable whose first syllable the transcriber stresses (*answerde*, *bigan*, *upon*,
*carolinge*, *felawes*) off the weak positions, which is a property of the heuristic, not of
Chaucer's verse. Adding the two tales changed the SHA-256 of `full_tales.json`, so the earlier
folders' draft headers and `validation.json` were regenerated, with nothing else in them changed.

#### The Third Priest

The tale of the third of the Prioress's three priests (#211; `third-priest-with-prioress.outbound-1`,
folder `2026-12-14-third-priest/`, 266 lines) is one exemplum of the *Gesta Romanorum*, "Jovinian
the Proud" (number XXIII, pages 75-87 of Herrtage's edition, Early English Text Society, Extra
Series 33, 1879), told as one story and then moralised. A proud emperor asks what god there is but
he; while he bathes, a stranger in his likeness takes his clothes and horse; his knight, his earl,
his hound and his palace reject him; a holy man hears his confession; the stranger, an angel, gives
him back his place. The number, pages and manuscripts were read in the machine text of an Internet
Archive scan and not checked against page images; the tale says so in its `choice` and in its own
`locator` and `uncertain` fields, which its evidence cites in place of the collection-wide note.
The analogue record in the composition data is unchanged (it records the collection, not one tale). A prologue,
18 episodes and a close; every line of both scans, no copied corpus line, and no line failing any
`validate-passage` criterion. The stress criterion and the attested rhymes are what they are for the
other tales: instruments, not a judgement of the verse.

### The daily run

`chaucer reconstruct --daily [--date YYYY-MM-DD] [--out-dir DIR]` (`--date` defaults to today,
`--out-dir` to `corpus/reconstructions/daily`) is the pipeline above run once for a date, with
nothing chosen by hand:

1. **Pick.** The missing slots the composer serves, in schedule order, form a cycle: under the
   default plan and counting rule that is the whole 101-slot schedule. Day *n* of the schedule
   (day 1 is the data's `start_date`, 2026-12-01) takes the slot at position *(n - 1) mod 101*,
   so each day is the next slot of `reconstruct-plan` and the cycle repeats every 101 days. The
   day's slot in the full schedule is recorded too, with whether the composer serves it; the two
   differ only under a counting rule that adds the Canon's Yeoman, whose slots are skipped. A
   date before `start_date` is refused. Until 2026-12-01 the cycle was the 36 slots of the nine
   pilgrims with no surviving tale; day 1 is the Knight's Yeoman's first slot under both, so the
   committed `daily/2026-12-01` folder keeps its draft lines, and was regenerated only because
   the composition data's SHA-256 (in the draft header and `evidence.json`) and the recorded
   cycle (101, not 36) changed.
2. **Run.** `reconstruct-tale` composes that slot only when every narrative beat has an approved
   literal passage; otherwise it reports the missing beat and writes no folder.
3. **Validate.** The draft is checked *as written*, not from the composer's memory:
   `check-reconstruction` (label, provenance, sources, no corpus line copied, final -e scansion
   per line) and `validate-passage` against the General Prologue (metre, final -e, rhyme
   attestation, vocabulary attestation, line length, stress; each reported alone, no combined
   score).
   A refusal exits 2; `--min-pass-rate` makes a meter shortfall exit 1.
4. **Write** `DIR/YYYY-MM-DD/`:

| File | Content |
|------|---------|
| `draft.txt` | The reconstruction file: required header with the label notice, every couplet under a `# beat N ... [machine reconstruction] after <sources>` row |
| `evidence.json` | How the slot was chosen from the date, the evidence dossier (portrait, traits, mentions, links, analogues), the tale plan, and every line with its label, sources and verdict |
| `validation.json` | The `check-reconstruction` report and the `validate-passage` report on the draft, with the draft's SHA-256 |
| `README.md` | A summary that opens with the label and states the text is neither Chaucer's nor the owner's |

On a day whose slot belongs to a teller with a surviving tale, `evidence.json` and `README.md`
also cite the tale's range and give the verse form and why. `--corpus-dir` (default: the folder
of `--corpus`) is where the tale texts are read. Every file says `machine reconstruction`; the
generator is the template composer, and nothing is attributed to Chaucer or to the owner. The same date, data and corpus give the same folder byte
for byte. `corpus/reconstructions/daily/2026-12-01/` is the first historical folder; a test checks
it against the explicitly limited historical replay.

`.github/workflows/daily-reconstruction.yml` runs it on manual dispatch, with an optional date.
The daily 05:23 UTC schedule is paused until the first fully reviewed story. A run installs the package, runs
`chaucer reconstruct --daily --date <UTC today> --min-pass-rate 1.0`, runs the gate (`ruff check`,
`ruff format --check`, `pytest`), then commits the new folder to `reconstruction/daily-<date>` and
opens a pull request against the default branch. It never merges: a person reviews the draft and
merges or closes it. If the folder is already on the branch it ran from, or the day's branch
already exists, it opens nothing. Two repository settings matter: *Settings → Actions → General →
Allow GitHub Actions to create and approve pull requests* must be on for `gh pr create` to work
with the workflow token, and pull requests opened with that token do not trigger the `ci`
workflow (GitHub's rule), which is why the run executes the gate itself before opening one.

### Reconstruction scoreboard

Every reconstruction in the repository is a modern machine reconstruction, not Chaucer's text
and not the owner's writing. `chaucer scoreboard -o docs/RECONSTRUCTION_SCOREBOARD.md`
(`chaucer.scoreboard`) finds every reconstruction file under `corpus/reconstructions/` (the
sample, the daily runs and the full-length tales) and re-runs the validation instrument on each
as written, with one corpus for all: `check-reconstruction` (a refused file has every line
failing as `refused`), a verbatim check against every committed text (`verbatim`), and
`validate-passage` against the 25 Canterbury texts with the full-tale line failures (`metre`,
`final_e`, `rhyme`, `vocabulary`, `line_length`, `stress`). A line passes when it fails none of them.
[`docs/RECONSTRUCTION_SCOREBOARD.md`](docs/RECONSTRUCTION_SCOREBOARD.md) is one page: per
pilgrim the lines in all, passing and failing by reason (a line failing two reasons counts under
both), the same per file, and the ten weakest lines (most distinct reasons first, then file and
line order) with their reasons, each quoted under the label `[modern machine reconstruction]`.
Plain `chaucer scoreboard` prints a summary; `--format json` gives every line with its reasons.
The same files, data and corpus give the same bytes. `tests/test_scoreboard.py` checks the
committed page against a fresh render, that the counts add up, that each full tale's re-score
equals its committed `failures.json`, and that refused and copied files get their reasons.

### Consistency: corpus, glossary, rhyme index and scansion agree

Each derived file has a test that it equals a fresh build. `chaucer consistency` (module
`chaucer.consistency`, tests in `tests/test_consistency.py`) checks instead that the committed
files agree with one another, reading them as committed, over all 27 texts (21,219 rows). It
prints how much each check covered and every problem at its ref, and exits 1 if there is any;
`--format json` gives the whole result. The checks:

| Check | What must hold |
|-------|----------------|
| `numbering` | Refs are `PART.N`; numbers run without a gap or repeat in each part, and a row Skeat inserts is lettered after its line (`GP.252b`, `GP.252c`); each part continues the one before it in its file; the texts of one of Skeat's Groups (A to I, read from each header) continue one another from line 1 (Group B: MLI.1 to NPE.4652 across seven files); Troilus and each short poem start at 1 |
| `headers` | Every `refs A.n-A.m` a header cites is the part's actual range, every part is cited, and the header's count of lines (or of verse and prose lines) is the count of numbered rows |
| `duplicates` | No ref twice anywhere; no line whose letters (case, punctuation, accents and italics ignored) occur on another line unless `src/chaucer/data/repeated_lines.json` lists it with its reason, and no listed repetition that is gone |
| `scansion` | Each text's committed report is for its exact bytes (SHA-256) and has one result per verse line, in order, with the same text, a verdict, a syllable count and a cause when it fails; every prose line is in a prose part the report lists with its reason |
| `glossary` | Every word form of every verse line has an entry with the same count, counts per text and lines; no entry for a form the corpus lacks; seeded entries have a gloss, unverified ones none; every seed form occurs in some text; every prose word form has an entry or is on `corpus/glossary/unglossed.json`, which must equal a fresh build |
| `rhyme` | Every indexed pair is a pair the form's scheme makes rhyme, at the cited refs, with the cited texts and rhyme words; every scheme pair is indexed; every ref cited by a rhyme sound, by word evidence or by the lexicon check is a line ending in the cited word |

Each text is read by exactly one glossary and one rhyme index (`corpus/glossary` and
`corpus/rhyme` for the Tales, `corpus/other/` for Troilus and the short poems).

What the suite found, and what cannot be fixed from the sources:

- The committed data passed every check: numbering, header ranges and counts, scansion reports,
  glossary entries and rhyme pairs agree with the corpus with no problem. Separately, every one
  of the 27 texts was re-extracted from the three checksummed Gutenberg files (#22120, #44833,
  #43089 at the pinned GITenberg commits) and its rows matched the committed file exactly, so the
  refs are Skeat's margin numbers as the extraction scripts read them.
- 29 sets of lines repeat, all of them Chaucer's as Skeat prints them, so none is removed: 20 are
  refrains (the ballades' refrains in Fortune, Rosemounde, Truth, Gentilesse, Lak of
  Stedfastnesse, Venus and Purse, and the roundel refrains of Merciles Beaute) and 9 are lines he
  uses twice (for example KnT.892 / SqT.670 *And ther I lefte, I wol ageyn biginne*, and the
  Pardoner's text at PardP.334 and PardP.426). Each is listed with its reason.
- The glossary reads verse lines only, so 1,641 forms (3,002 tokens) that occur only in the prose
  of Melibee and the Parson's Tale have no entry. They are listed in
  `corpus/glossary/unglossed.json` rather than glossed: the seed glosses only forms its compiler
  was sure of, and adding the prose to the glossary would change every glossary, reader and
  vocabulary file the other tools build.
- The prose rows (922 of Melibee, 1,018 of the Parson's Tale and the Retraction) have no
  scansion result, because prose has no metre to test; each report lists its prose parts with
  that reason, and the suite checks every prose row is in one.

## corpus/

Committed artefacts for every Group, A to I, of Skeat's Canterbury Tales (Skeat 1900 / Project Gutenberg #22120 via GITenberg).
Source URL, commit, checksum and retrieval date are in the packaged manifest under `corpora`, one
entry per text, with the pass totals of its report.

| File | Role |
|------|------|
| `chaucer_gp_skeat.txt` | Verse corpus: comment header, then `ref<TAB>text` rows (858 numbered lines plus Skeat's bracketed `GP.252b` / `GP.252c`) |
| `chaucer_gp_skeat.report.json` | Deterministic `ingest-corpus` report for that file, with the cause of every failing line |
| `chaucer_gp_skeat.report.html` | `render-report` page for the committed report |
| `chaucer_gp_skeat.triage.json` | Deterministic `triage-corpus` ranking for that file |
| `chaucer_gp_skeat.practice.html` | `practice-sheet` for GP.1–GP.12 |
| `collation/gp_hengwrt_ellesmere.json` / `.txt` | `chaucer collate`: Hengwrt against Ellesmere for the General Prologue, every substantive unit with the corpus reading and its effect on scansion and rhyme |
| `reader/gp-variants.html` | The reader's variants view of the same collation (built by `read-aloud`) |
| `chaucer_knt_skeat.txt` | Knight's Tale verse corpus (2250 lines, KnT.859–KnT.3108), same header and format |
| `chaucer_knt_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_knt_skeat.practice.html` | `practice-sheet` for KnT.859–KnT.870 |
| `chaucer_mil_skeat.txt` | Miller's Prologue and Tale verse corpus (746 lines, MilP.3109–MilT.3854) |
| `chaucer_mil_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_mil_skeat.practice.html` | `practice-sheet` for MilP.3109–MilP.3120 |
| `chaucer_rv_skeat.txt` | Reeve's Prologue and Tale verse corpus (470 lines, RvP.3855–RvT.4324) |
| `chaucer_rv_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_rv_skeat.practice.html` | `practice-sheet` for RvP.3855–RvP.3866 |
| `chaucer_ck_skeat.txt` | Cook's Prologue and Tale verse corpus (98 lines, CkP.4325–CkT.4422) |
| `chaucer_ck_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_ck_skeat.practice.html` | `practice-sheet` for CkP.4325–CkP.4336 |
| `chaucer_ml_skeat.txt` | Man of Law's Introduction, Prologue, Tale and Epilogue (1190 lines, MLI.1–MLE.1190, Group B numbers); a `# form: rhyme_royal MLP MLT` row marks the stanzaic parts |
| `chaucer_ml_skeat.report.json` / `.report.html` / `.triage.json` | Its report (with stanza numbers and per-part rates), report page (stanza rules) and triage |
| `chaucer_ml_skeat.practice.html` | `practice-sheet` for MLI.1–MLI.12 |
| `chaucer_wb_skeat.txt` | Wife of Bath's Prologue and Tale (1264 lines, WBP.1–WBT.1264, Group D numbers) |
| `chaucer_wb_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_wb_skeat.practice.html` | `practice-sheet` for WBP.1–WBP.12 |
| `chaucer_fr_skeat.txt` | Friar's Prologue and Tale (400 lines, FrP.1265–FrT.1664) |
| `chaucer_fr_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_fr_skeat.practice.html` | `practice-sheet` for FrP.1265–FrP.1276 |
| `chaucer_sum_skeat.txt` | Summoner's Prologue and Tale (630 lines, SumP.1665–SumT.2294) |
| `chaucer_sum_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_sum_skeat.practice.html` | `practice-sheet` for SumP.1665–SumP.1676 |
| `chaucer_cl_skeat.txt` | Clerk's Prologue, Tale and Envoy (1212 lines, ClP.1–ClEnv.1212, Group E numbers); `# form: rhyme_royal ClT` and `# form: sixain ClEnv` rows mark the stanzaic parts |
| `chaucer_cl_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_cl_skeat.practice.html` | `practice-sheet` for ClP.1–ClP.12 |
| `chaucer_mer_skeat.txt` | Merchant's Prologue, Tale and Epilogue (1228 lines, MerP.1213–MerE.2440) |
| `chaucer_mer_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_mer_skeat.practice.html` | `practice-sheet` for MerP.1213–MerP.1224 |
| `chaucer_sq_skeat.txt` | Squire's Prologue and Tale (672 lines, SqP.1–SqT.672, Group F numbers; unfinished) |
| `chaucer_sq_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_sq_skeat.practice.html` | `practice-sheet` for SqP.1–SqT.12 |
| `chaucer_fkl_skeat.txt` | Words of the Franklin and the Host, Franklin's Prologue and Tale (952 lines, FranW.673–FranT.1624) |
| `chaucer_fkl_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_fkl_skeat.practice.html` | `practice-sheet` for FranW.673–FranW.684 |
| `chaucer_phy_skeat.txt` | Physician's Tale (286 lines, PhyT.1–PhyT.286, Group C numbers) |
| `chaucer_phy_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_phy_skeat.practice.html` | `practice-sheet` for PhyT.1–PhyT.12 |
| `chaucer_pard_skeat.txt` | Words of the Host, Pardoner's Prologue and Tale (682 lines, PardW.287–PardT.968) |
| `chaucer_pard_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_pard_skeat.practice.html` | `practice-sheet` for PardW.287–PardW.298 |
| `chaucer_shp_skeat.txt` | Shipman's Tale (434 lines, ShipT.1191–ShipT.1624, Group B numbers) |
| `chaucer_shp_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_shp_skeat.practice.html` | `practice-sheet` for ShipT.1191–ShipT.1202 |
| `chaucer_pri_skeat.txt` | Host's words, Prioress's Prologue and Tale (256 lines, PriW.1625–PrT.1880); `# form: rhyme_royal PrP PrT` |
| `chaucer_pri_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_pri_skeat.practice.html` | `practice-sheet` for PriW.1625–PriW.1636 |
| `chaucer_th_skeat.txt` | Prologue to Sir Thopas and Sir Thopas (228 lines, ThP.1881–Thop.2108); `# form: rhyme_royal ThP`, `# form: tail_rhyme Thop` and a `# stanza:` row per Thopas stanza |
| `chaucer_th_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_th_skeat.practice.html` | `practice-sheet` for ThP.1881–ThP.1892 |
| `chaucer_mel_skeat.txt` | Prologue to Melibee (48 verse lines, MelP.2109–MelP.2156) and Melibee (922 prose lines, Mel.2157–Mel.3078, `# form: prose Mel`) |
| `chaucer_mel_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_mel_skeat.practice.html` | `practice-sheet` for MelP.2109–MelP.2120 |
| `chaucer_mk_skeat.txt` | Monk's Prologue and Tale (878 lines, MkP.3079–MkT.3956); `# form: monk_stanza MkT` |
| `chaucer_mk_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_mk_skeat.practice.html` | `practice-sheet` for MkP.3079–MkP.3090 |
| `chaucer_npt_skeat.txt` | Nun's Priest's Prologue, Tale and Epilogue (696 lines, NPP.3957–NPE.4652) |
| `chaucer_npt_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_npt_skeat.practice.html` | `practice-sheet` for NPP.3957–NPP.3968 |
| `chaucer_sn_skeat.txt` | Second Nun's Prologue and Tale (553 lines, SNP.1–SNT.553, Group G numbers); `# form: rhyme_royal SNP SNT` |
| `chaucer_sn_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_sn_skeat.practice.html` | `practice-sheet` for SNP.1–SNP.12 |
| `chaucer_cy_skeat.txt` | Canon's Yeoman's Prologue and Tale (928 lines, CYP.554–CYT.1481) |
| `chaucer_cy_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_cy_skeat.practice.html` | `practice-sheet` for CYP.554–CYP.565 |
| `chaucer_mcp_skeat.txt` | Manciple's Prologue and Tale (362 lines, McP.1–McT.362, Group H numbers) |
| `chaucer_mcp_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_mcp_skeat.practice.html` | `practice-sheet` for McP.1–McP.12 |
| `chaucer_pars_skeat.txt` | Parson's Prologue (74 verse lines, ParsP.1–ParsP.74), Tale and Retraction (1,018 prose lines, ParsT.75–Ret.1092, `# form: prose ParsT Ret`; Group I numbers) |
| `chaucer_pars_skeat.report.json` / `.report.html` / `.triage.json` | Its report, report page and triage |
| `chaucer_tc1_skeat.txt` | Troilus and Criseyde Book I (1,092 lines, TC1.1–TC1.1092, `# form: rhyme_royal TC1`), Skeat vol. 2; read by name, not by the Tales defaults |
| `chaucer_short_skeat.txt` | The short poems (790 lines in fifteen parts, `ABC.1`–`Prov.8`; rhyme royal, `monk_stanza` and `lyric` parts with `# stanza:` rows), Skeat vol. 1 |
| `chaucer_tc1_skeat.report.json`, `chaucer_short_skeat.report.json` | Their scansion reports |
| `chaucer_pars_skeat.practice.html` | `practice-sheet` for ParsP.1–ParsP.12 |
| `chaucer_apparatus_gp252.html` | Apparatus page for the disputed Friar lines GP.252b/c |
| `chaucer_apparatus_gp-60-aryve-armee.html` | Apparatus page for the disputed *aryve* / *armee* reading at GP.60 |
| `chaucer_apparatus_gp-49-as-in-hethenesse.html` | Apparatus page for the disputed *as* / *as in* hethenesse reading at GP.49 |
| `chaucer_apparatus_gp-179-cloisterlees-recchelees.html` | Apparatus page for the disputed *cloisterlees* / *recchelees* reading at GP.179 |
| `canterbury_tale_orders.html` | Self-contained parallel comparison of eight sourced tale orders |
| `printed/skeat-1900-vol3.txt`, `skeat-1900-vol4.txt`, `skeat-1900-vol5.txt`, `furnivall-1868.txt`, `macaulay-1900.txt`, `kaluza-1890.txt`, `paris-1875.txt`, `skeat-1900-vol1.txt`, `furnivall-1887-oa.txt` | The lines of each pinned printed volume that `src/chaucer/data/printed_checks.json` quotes, numbered as in the pinned file, under its URL and SHA-256 (`scripts/check_printed_sources.py --write`) |
| `tale_order_filters.html` | `tale-order --format html`: the eight orders in parallel with link evidence at every junction, and each work's cited genre, verse form, estate and completeness |
| `missing_tales_ledger.html` | `reconstruct-plan` page: missing slots under each plan and count, the evidence, and the daily schedule |
| `reconstructions/plowman.outbound-1.txt` | `reconstruct-tale --pilgrim plowman` sample: labelled machine reconstruction, not Chaucer's text |
| `reconstructions/plowman.outbound-1.json` | The same run with its evidence, plan, per-line sources and verdicts, and score |
| `reconstructions/daily/2026-12-01/` | `reconstruct --daily --date 2026-12-01`: draft, evidence, validation and summary for that day (machine reconstruction); daily pull requests add one folder each |
| `reconstructions/full/2026-12-01/` | `reconstruct-full`: the Knight's Yeoman's full reconstruction (220 lines), with evidence, plan, scansion, validation, every failing line, and `index.html` |
| `reconstructions/full/2026-12-01-plowman/`, `reconstructions/full/2026-12-01-carpenter/` | `reconstruct-full --tale ...`: the Plowman's (202 lines) and the Carpenter's (204 lines) full reconstructions, the same eight files each (machine reconstruction) |
| `reader/index.html`, `reader/gp.html`, `knt.html`, `mil.html`, `rv.html`, `ck.html`, `ml.html`, `wb.html`, `fr.html`, `sum.html`, `cl.html`, `mer.html`, `sq.html`, `fkl.html`, `phy.html`, `pard.html`, `shp.html`, `pri.html`, `th.html`, `mel.html`, `mk.html`, `npt.html`, `sn.html`, `cy.html`, `mcp.html`, `pars.html` | `read-aloud` pages: per-line IPA, final -e, syllable pattern, verdict, optional literal gloss line, playback, phoneme key, glosses on hover or tap |
| `glossary/glossary.json`, `glossary/gp.html`, `knt.html`, `mil.html`, `rv.html`, `ck.html`, `ml.html`, `wb.html`, `fr.html`, `sum.html`, `cl.html`, `mer.html`, `sq.html`, `fkl.html`, `phy.html`, `pard.html`, `shp.html`, `pri.html`, `th.html`, `mel.html`, `mk.html`, `npt.html`, `sn.html`, `cy.html`, `mcp.html`, `pars.html` | `chaucer glossary`: every form with its lines, glossed where sure, printable per text |
| `vocabulary/vocabulary.json`, `vocabulary/index.html`, `vocabulary/gp.html` / `gp.tsv` ... `pars.html` / `pars.tsv` (one pair per text) | `chaucer vocabulary`: a study list per text in the Ellesmere order, the forms new there by frequency, with gloss, first line and cumulative known share |
| `rhyme/rhyme_index.json`, `rhyme/index.html` | `chaucer rhyme-index`: every rhyme pair with its lines by rhyme sound, flagged -e-dependent pairs, and the lexicon's final -e decisions checked against the rhymes |
| `ipa/report.md`, `ipa/pronunciation_report.json`, `ipa/conflicts.tsv`, `ipa/gp.tsv` ... `ipa/pars.tsv` (one per text) | `chaucer pronounce`: a cited IPA line for every corpus line, the rules and their sources, every conflict, and the coverage per text |
| `glossary/unglossed.json` | `chaucer consistency --write-unglossed`: the prose-only word forms with no glossary entry, with counts and first lines |
| `other/rhyme/rhyme_index.json`, `other/rhyme/index.html`, `other/glossary/glossary.json`, `other/glossary/tc1.html`, `short.html` | `rhyme-index` and `glossary` over Troilus Book I and the short poems |
| `other/ipa/report.md`, `other/ipa/pronunciation_report.json`, `other/ipa/conflicts.tsv`, `other/ipa/tc1.tsv`, `short.tsv` | `chaucer pronounce` over Troilus Book I and the short poems |
| `other/vocabulary/vocabulary.json`, `other/vocabulary/index.html`, `other/vocabulary/tc1.html` / `tc1.tsv`, `short.html` / `short.tsv` | `chaucer vocabulary` over Troilus Book I and the short poems, read after the 25 Tales texts in the Ellesmere order |
| `forms/forms_profile.json`, `forms/index.html`, `forms/report.md` | `chaucer compare-forms`: the metrical profile by work and verse form, each group against the Tales' couplets |
| `course/index.html`, `course/lesson-01.html` ... `lesson-40.html`, `course/course.json` | `chaucer course`: the graded reading course through the General Prologue, printable |
| `course/knt/index.html`, `course/knt/lesson-01.html` ... `lesson-90.html`, `course/knt/course.json` | `chaucer course --text knt`: the course continued through the Knight's Tale, printable |
| `course/mil/index.html`, `course/mil/lesson-01.html` ... `lesson-29.html`, `course/mil/course.json` | `chaucer course --text mil`: the course continued through the Miller's Prologue and Tale, printable |

## scripts/

Five maintenance scripts live here.

### `scripts/extract_skeat_gp.py`

Rebuilds the verse rows of a section from Skeat's Project Gutenberg plain text
(`22120-8.txt`, ISO-8859-1): `gp` (General Prologue, the default), `knt` (Knight's Tale),
`mil` (Miller's Prologue and Tale), `rv` (Reeve's Prologue and Tale), `ck` (Cook's Prologue and
Tale), `ml` (Group B: Man of Law's Introduction, Prologue, Tale and Epilogue), `wb`, `fr`, `sum`
(Group D: Wife of Bath, Friar, Summoner), `cl`, `mer` (Group E: Clerk, Merchant), `sq`, `fkl`
(Group F: Squire; the Franklin's Words, Prologue and Tale), `phy`, `pard` (Group C: Physician;
the Words of the Host, Pardoner's Prologue and Tale), `shp`, `pri`, `th`, `mel`, `mk`, `npt`
(Group B from B.1191: Shipman, Prioress, Sir Thopas, Melibee, Monk, Nun's Priest), `sn`, `cy`
(Group G: Second Nun, Canon's Yeoman), `mcp` (Group H: Manciple) or `pars` (Group I: the Parson's
Prologue, Tale and the Retraction). It copies verse unchanged apart from stripping leading indent
and the right-margin line number; apparatus, rubrics, colophons and the Knight's Tale's Statius
epigraph are dropped. Printed numbers are checked against a sequential count (disagreement
aborts). Four margin numbers in the transcription disagree with the count and are recorded in the
script as (printed, actual) pairs, each accepted only on its own line: bare `690` and `700` in the
Knight's Tale (Tyrwhitt's numbers without brackets, lines 1548 and 1558) and `3353` and `3835` in
the Miller's Tale (for 3355 and 3825). Bracketed spurious lines keep refs like `GP.252b` and
sit outside the count. Headings are matched only at the start of a row, so the table of contents
cannot be mistaken for them. A line number that a margin gloss (`AUCTOR.` at B.925) pushes onto a
row of its own is read as that line's number. The `ml` section records the one indented quotation
that is not text (the Petworth Shipman's prologue in the apparatus) and aborts if it is missing.
For its rhyme-royal parts it prints a `# form: rhyme_royal MLP MLT` row first and checks each part
is a whole number of seven-line stanzas and, where Skeat breaks a part into stanza paragraphs (the
Tale; he prints the Prologue as one paragraph), that every paragraph opens exactly at a stanza;
otherwise it aborts. The `cl` section does the same for the Clerk's Tale (rhyme royal) and his
Envoy (`# form: sixain ClEnv`, six-line stanzas), drops the rejected Host stanza its apparatus
quotes and the gloss *Auctor* at the head of E.995, and records two misprints (`360` for E.260;
in `sum`, `1930` for D.1920). The `sq` section drops Skeat's row of points where the Squire's
Tale breaks off; the `fkl` section opens at the indented rubric of the Franklin's Words, the one
section that does not open at a flush heading.

For Fragments VI-X: `mk` declares the Monk's Tale `# form: monk_stanza MkT` and checks its 97
eight-line stanzas against Skeat's paragraphs as for rhyme royal. `th` reads Sir Thopas stanza by
stanza: the script holds each stanza's rhyme scheme (checked against the paragraph's length) and
takes each line's feet from Skeat's indent (tetrameter at the margin, the trimeter tail indented
four, the bob far in), printing a `# stanza: REF SCHEME FEET` row per stanza after
`# form: tail_rhyme Thop`. `mel` and `pars` read prose (`# form: prose Mel`, `# form: prose ParsT
Ret`): each paragraph flush with the margin is joined, its `§` number and Skeat's page numbers
set in the text (`[200]`) removed, and split at his line-end `/` marks; the count is checked
against every printed number. Three lost `/` marks in the Parson's Tale are recorded in the script
by the words either side and restored; one not found aborts. Recorded apparatus: Skeat's notes
"(Numbered in continuation of the preceding.)" and "(For T. 12903, see p. 165)" in `pard`, the
Nero note in `mk`, the spurious Doctor's Prologue in `npt`; paragraphs opening "HEADING:",
"HEADING;" or "NOTE." are apparatus like "HEADING."; and C.365, printed "565", is a recorded
misprint. Output is `ref<TAB>text` lines on stdout, after any `# form:` and `# stanza:` rows (no
provenance header).

Obtain the upstream file at the commit recorded in the manifest, then extract:

```sh
curl -fsSL -o 22120-8.txt \
  "https://raw.githubusercontent.com/GITenberg/Chaucer-s-Works-Volume-4--of-7----The-Canterbury-Tales_22120/1e7f4c2ef672531d0676159202f2f9e2520e174c/22120-8.txt"
python scripts/extract_skeat_gp.py 22120-8.txt > /tmp/chaucer_gp_skeat.verse.txt
python scripts/extract_skeat_gp.py 22120-8.txt knt > /tmp/chaucer_knt_skeat.verse.txt
python scripts/extract_skeat_gp.py 22120-8.txt mil > /tmp/chaucer_mil_skeat.verse.txt
python scripts/extract_skeat_gp.py 22120-8.txt rv > /tmp/chaucer_rv_skeat.verse.txt
python scripts/extract_skeat_gp.py 22120-8.txt ck > /tmp/chaucer_ck_skeat.verse.txt
python scripts/extract_skeat_gp.py 22120-8.txt ml > /tmp/chaucer_ml_skeat.verse.txt
for s in wb fr sum cl mer sq fkl phy pard shp pri th mel mk npt sn cy mcp pars; do
  python scripts/extract_skeat_gp.py 22120-8.txt "$s" > "/tmp/chaucer_${s}_skeat.verse.txt"
done
```

Each committed corpus file is those verse rows with a provenance comment
header above them. Replacing the committed file with the script output alone would drop that
header and change the corpus SHA-256 recorded in the ingest report; keep the header when
refreshing. `tests/test_group_a_corpora.py` checks every text's refs, header, manifest totals and
committed artefacts against fresh runs.

### `scripts/build_gp_variants.py`

Rebuilds `src/chaucer/data/variants.json` from the hand-chosen variation units it lists. It takes
Skeat's volumes 4 and 5 (Project Gutenberg #22120 and #43016, as downloaded or converted to
UTF-8), the archived Harvard Riverside page as downloaded, the corpus and an output path; the
pinned URLs and checksums are in its `sources` block, and each input is checked against its own
pin. The script renders the page to `<line number>  <text>` rows itself (block ends and line
breaks become rows, table cells are separated by two spaces). Every quoted footnote and note must
be found verbatim (whitespace squashed), and every Riverside reading in its row, or the script
aborts. The renderer is tested on synthetic markup only: the archive could not be reached when it
was written (2026-12-02), so it has not been run on the pinned page itself.

### `scripts/check_tale_filters.py`

Checks every quotation in `src/chaucer/data/tale_filters.json`: `GP.` refs against the committed
General Prologue corpus line and Skeat's Group A, every other ref against the Skeat Group it
names (italic underscores removed, whitespace squashed; ` / ` marks a verse-line break). It
takes the pinned `22120-8.txt` (as downloaded, or converted to UTF-8) and checks its SHA-256
first. Exits 1 on any miss.

```sh
python scripts/check_tale_filters.py 22120-8.txt
```

### `scripts/check_printed_sources.py`

Checks every quotation in `src/chaucer/data/printed_checks.json` against the full pinned files:
it takes a folder holding them, each named after the last segment of its URL and exactly as
downloaded, checks each file's SHA-256, checks that every quotation is on the lines its evidence
names, and checks that each committed excerpt in `corpus/printed/` equals the excerpt rebuilt from
the pinned file (`--write` rewrites them instead). It also checks the data files against every
outcome. Exits 1 on any problem.

```sh
python scripts/check_printed_sources.py pinned/          # 45027-8.txt, 22120-8.txt, 43016-8.txt, ...
python scripts/check_printed_sources.py pinned/ --write  # rebuild corpus/printed/
```

### `scripts/extract_skeat_minor.py`

Extracts *Troilus and Criseyde* Book I (`tc1`, from vol. 2, `44833-8.txt`) or the short poems
(`short`, from vol. 1, `43089-8.txt`) of Skeat's *Complete Works* in the corpus format, with
the `# form:` and `# stanza:` rows. It removes the indent, stanza numbers, right-margin line
numbers, headings, the French originals beside the ABC and Venus, and the apparatus. It checks
every printed line number against the running count, every Troilus stanza number, and each
poem's length against its declared stanzas, and aborts on any disagreement. The descriptive
header of each corpus file is written by hand above the output.

```sh
python scripts/extract_skeat_minor.py 44833-8.txt tc1
python scripts/extract_skeat_minor.py 43089-8.txt short
```

## Verification status

On 2026-12-24 a fourth apparatus entry was added for GP.179. Skeat’s note to A. 179 was read on
p. 22 of the Internet Archive scan `completeworksofg05chau`; the manuscript readings are his
footnote’s, and the Ellesmere and Hengwrt ones agree with the committed transcriptions.

On 2026-12-18 the first St Eustace passage was corrected after checking the opening and hunting
episodes of [Caxton’s *Golden Legend*, vol. 6, p. 40](https://sourcebooks.web.fordham.edu/basis/goldenlegend/GoldenLegend-Volume6.asp). The regression tests pin the refusal at the unreviewed hunting vision and verify that no output folder is written. Both Ruff checks and all 2,023 tests passed;
`chaucer regenerate --check` reported zero differing files.

On 2026-12-17 the source-fidelity gate passed `ruff check .` ("All checks passed!"),
`ruff format --check .` ("150 files already formatted"), `PYTHONPATH=src python3 -m pytest -q`
("2020 passed in 616.29s (0:10:16)") and `PYTHONPATH=src python3 -m chaucer regenerate --check`
("regenerate --check: 0 file(s) differ from a fresh build"). The committed daily folders and
Plowman sample reproduce through the explicitly limited historical replay. No complete new story
is served yet; the Eustace vision and later beats remain unreviewed and are refused.

On 2026-12-14 the reconstruction dossiers for pilgrims without a surviving tale were
updated to identify the passages covered by the separate link check. `chaucer regenerate`
updated 16 JSON evidence files, and the only change in each was its link-scope field.
Both Ruff checks and all 1,981 tests passed locally on Python 3.11.

On 2026-12-14 the Third Priest's full-length reconstruction (#211) was added: one *Gesta
Romanorum* exemplum, 266 lines. Ran `chaucer regenerate`, `ruff check .`,
`ruff format --check .` and `PYTHONPATH=src python3 -m pytest -q` (results in the pull request).

On 2026-12-14 full-tale loading began refusing more than two lines that differ only in their last
word (the Third Priest draft in #260 passed every metrical check with 66 distinct lines in 210); the
five committed tales load, and the gate was run (see the pull request).

On 2026-12-13 the *bisy* lexicon entry (#256) was added; `chaucer regenerate` rewrote the
artefacts, the pinned counts were updated, and the gate was run (see the pull request).

On 2026-12-13 the 2026-12-11 daily folder was regenerated. It was merged (#250) after the General
Prologue lexicon passes (#252, #253) with the older corpus baselines, so
`test_check_passes_on_the_committed_tree` failed on main. Only that folder's `README.md` and
`validation.json` changed; the draft itself did not.

On 2026-12-10 `chaucer check-couplets` was added (#241): the batch couplet checker described under `reconstruct-full`, with tests in `tests/test_couplets.py` and a fixture in `tests/fixtures/couplet_candidates.txt`. Ran the repository gate and `chaucer regenerate --check`.

On 2026-12-10 the daily-reconstruction rhyme score was raised (#240). The composer's drafts are
scored against the General Prologue only (394 couplet pairs); 55 of the 66 couplet templates ended
on a pair the General Prologue does not rhyme (*yore/store*, *day/say*, *lyf/stryf* and so on),
so `rhyme` scored 0.09 to 0.30 while metre scored 1.0 (stress varied by draft). Each of those templates now ends
on a General Prologue pair (*ale/tale*, *be/see*, *knight/wight*, *noon/oon*, ...); the sense of
some couplets changed with it, and every line remains a labelled machine reconstruction with no
verbatim corpus line. `rhyme` per slot, before then after: yeoman-knights-servant 0.0909 to 1.0,
second-priest-with-prioress 0.25 to 1.0, third-priest-with-prioress 0.2222 to 1.0, haberdasher
0.30 to 1.0, carpenter, weaver, dyer, tapestry-maker and plowman 0.20 to 1.0. An attested pair is
not a good rhyme (the score measures attestation, not quality). `tests/test_compose.py` now fails
on a couplet template whose end words are not a General Prologue pair; `chaucer regenerate`
rebuilt the daily folders, the Plowman sample and the two docs pages.

On 2026-12-10 the check of *studie* as a syncope candidate (#239) ran the one-syllable reading over
every verse line of all 27 committed texts: it fixes GP.184, GP.303, GP.438, FranT.1124 and
SumT.1819 and breaks KnT.1530 (*In-to a studie he fil sodeynly*), which passes without it. The
entry was therefore not added; `tests/test_studie_syncope.py` pins that finding, and a note in
`lexicon.py` records it. No corpus line changed. Skeat's printing of the five lines was not checked
beyond the committed extracts.

On 2026-12-10 the stress fix (#238) made *bi-* an unstressed prefix (`phonology.UNSTRESSED_PREFIXES`)
and entered *upon* and *namore* in the lexicon with stress on the last syllable, citing ten Brink on
word accent (page not checked). Stress fit over the 25 Tales: 9,635 of 14,899 (0.6467) before, 9,909
(0.6651) after; General Prologue 515 of 752 (0.6848) before, 533 (0.7088) after. Codex's review of #243 found that a bare `bi` prefix also moved the stress of *bisy*, *bisinesse*, *Bible*, *bishop* and *biden*; `bi-` is now a prefix only before the stems in `phonology.PREFIXED_BI`.

On 2026-12-09 the full-tale loader gained a duplicate-couplet check: the committed tales load
unchanged, and a copy of one tale under a new id is refused. No verse changed. Ran
`ruff check .`, `ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` and
`chaucer regenerate --check`.

On 2026-12-09 the second Hengwrt/Ellesmere variants set (#210) added seven substantive units on
six lines after GP.803. Every reading was checked in the two pinned Furnivall 1868 diplomatic
prints recorded under `src/chaucer/data/witnesses/` and cites its Six-Text line; no unverified
candidate was admitted (`uncertain` is empty). The reader variants page marks these cited units.
Ran `chaucer regenerate`, `ruff check .`, `ruff format --check .`,
`PYTHONPATH=src python3 -m pytest -q` and `chaucer regenerate --check`.

On 2026-12-09 the sourced tail-rhyme composer (#226) added six-line aabccb templates modelled on Skeat's *Sir Thopas* (Thop.2017–2022), with four-stress main lines, three-stress tails, explicit corpus citations and machine-reconstruction labels. Chaucer-pilgrim teller slots now follow tail rhyme; only prose remains unserved. Ran `chaucer regenerate`, `ruff check .`, `ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` and `PYTHONPATH=src python3 -m chaucer regenerate --check`.

On 2026-12-09 the Man of Law's and Wife of Bath's lexicon pass (#219) entered ten count-only
lexicon entries (shulde, fifthe, hise, none, are, yeveth, endeth, spareth, filled, eldres). Each was chosen from the per-text triage after a counterfactual run over every
verse line of all 27 committed texts: it mends at least one line and breaks none, and the form does not
end a verse line, so the rhyme pronunciation is untouched. Together they mend 22 lines (Man of Law's
871 to 877 of 1,190, Wife of Bath's 881 to 887 of 1,264). Skeat's notes were not checked for these forms;
the entries rest on the printed lines alone, and the IPA readings are the rules' transcription with the
clipped vowel dropped, not checked against a pronouncing source. The high-ranked forms (have, seye, alle,
dame, ioye, never, many, hadde, wolde, housbonde, custance, constable) were not entered: each breaks a line
elsewhere, ends a verse line or has a varying count. Ran `chaucer regenerate`, `ruff check .`,
`ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` and `chaucer regenerate --check`.

On 2026-12-08 a third apparatus entry (#221) was added: GP.49, *as hethenesse* (Skeat, after Hengwrt and
Harleian 7334) against *as in hethenesse* (Riverside and the remaining manuscripts), sourced to Skeat's
textual footnote to A 49 (already quoted in `variants.json`) and the Riverside line as read on
Harvard's site; Skeat's vol. 5 note to A. 49, manuscript images and the printed Riverside were not
consulted and the entry's `verification` says so. A test cross-checks it against the variants unit.
Ran `chaucer regenerate`, `ruff check .`, `ruff format --check .`,
`PYTHONPATH=src python3 -m pytest -q` and `chaucer regenerate --check`.

On 2026-12-08 the Cook's course (#220) was added: `chaucer course --text ck` writes
`corpus/course/ck/`, 5 lessons over the Cook's Prologue and Tale's 98 lines, continuing the General
Prologue, Knight's, Miller's and Reeve's courses and completing Fragment I; the artefact step in
`chaucer.regenerate` and the CLAUDE.md table row cover it. Nothing in it is new scholarship: the
glosses are the seed glossary's cited ones and the IPA, verdicts and causes come from the existing
rules and committed report. Ran `chaucer regenerate`, `ruff check .`, `ruff format --check .`,
`PYTHONPATH=src python3 -m pytest -q` and `chaucer regenerate --check`.

On 2026-12-09 the glossary citation pass (#225) went through the 326 unsourced seed glosses again against
the full pinned Skeat vol. 6 (SHA-256 5c7115aba3070f9fd24a199d3d61eb5ffb3b5d555a3bf37a846405e8aa44a773)
and cited 61 more (1,055 cited, 265 unsourced), each only where the printed entry (read on its line) states
every sense of the gloss; where the form itself is not the headword the citation names the entry that lists it
(`ageyn` under Again, `brighte` and `bright` under Bright). Entries that print only a part of speech and a
reference, a cross-reference or a different sense (manner "kind", gentil "noble", song "sang", hende "hand")
stay in `glossary_unsettled.tsv`; the 61 forms left it. The seed's part-of-speech label is still the compiler's.
`chaucer regenerate` rebuilt the glossary artefacts and `docs/STATUS.md`; `scripts/check_printed_sources.py --write`
rebuilt the excerpt (the other pinned volumes were not downloaded in this run, so the full script's check of
them was not run). Ran `ruff check .`, `ruff format --check .` and `PYTHONPATH=src python3 -m pytest -q`.

On 2026-12-07 the glossary citation pass (#209) checked the 385 unsourced seed glosses again against
the full pinned Skeat vol. 6 (SHA-256 5c7115aba3070f9fd24a199d3d61eb5ffb3b5d555a3bf37a846405e8aa44a773)
and cited 59 more (994 cited, 326 unsourced), only where the printed entry's senses agree with and cover
every sense of the gloss. The seed's part-of-speech label is the compiler's: where Skeat's entry prints no
part of speech (nor, bothe, two, tweye, thogh, often, whan, everich and others) the citation supports the
gloss, not the label. Entries that print only a reference, a cross-reference ("see Deep"), part of the
gloss or another part of speech stay in `glossary_unsettled.tsv`; armes (no armour sense) and couthe (the
participle at GP.14 is not settled by the entry) were returned there after review. The excerpt, the listed
pages, the glossary artefacts and `docs/STATUS.md` were regenerated
with `chaucer regenerate`; `scripts/check_printed_sources.py --write` rebuilt the excerpt from the pinned file.

On 2026-12-07 the pronunciation coverage pass (#208) classified the 3,253 Tales lines without IPA
by cause (2,646 `final_e_vs_metre`, 710 `rhyme_vs_vowel_rules`, 6 `no_rule`, with overlaps; the
report's "Why lines are not covered" tables) and took the largest cause that is certain: lexicon
entries whose count the printed verse lines settle. Of 512 candidate forms, a search tried every
alternative syllable count against all 27 texts; four entries (sorweful, loveres, someres,
somtyme) fix at least four failing lines each and break
no passing one, and coverage rises from 16,084 to 16,095 of 19,337 lines (83.18% to 83.23%), uncovered
3,253 to 3,242. Nine other candidates (adversitee, undertake, maydenhede, worthinesse, sevene, overal,
floures, remedie, evene), office, lilie, renoun, audience, cecilie and bretheren were tried and left out because, as verse-line-end forms, they
created new rhyme conflicts; forms that fix only some of their lines (namely, pertelote, therby,
citee, angel, corage, solas), forms that leave the syllable total unchanged (apayd, magestee), ialous
and common words whose reading varies (hevene, sire, mery, madame, degree) stay listed as uncertain.
The `final_e_vs_metre` class that remains (have, more, wolde, seye, alle, love and the like) is the
-e the metre alone would decide and is not guessed. The entries rest on Skeat's printed verse lines;
his notes were not checked and each IPA is the rules' transcription merged to the counted syllables.
Ran `chaucer regenerate`, `ruff check .`, `ruff format --check .`,
`PYTHONPATH=src python3 -m pytest -q` and `chaucer regenerate --check`.

On 2026-12-07 the Reeve's course (#207) was added: `chaucer course --text rv` writes
`corpus/course/rv/`, 20 lessons over the Reeve's Prologue and Tale's 470 lines, continuing the
General Prologue, Knight's and Miller's courses; the artefact step in `chaucer.regenerate` and the
CLAUDE.md table row cover it. Nothing in it is new scholarship: the glosses are the seed
glossary's cited ones and the IPA, verdicts and causes come from the existing rules and committed
report. Ran `chaucer regenerate`, `ruff check .`, `ruff format --check .`,
`PYTHONPATH=src python3 -m pytest -q` and `chaucer regenerate --check`.

On 2026-12-07 the Second Nun's and Squire's lexicon pass (#206) entered fourteen entries
(herien, lilies, question, moebles, Iangle, Iangling, Iewels, furial, novelryes, veluettes,
Mercurius, burying, Tiburce, Almache) giving the syllable count of forms whose vowel
pairs the rules split or whose I-for-J spelling they read as a vowel. The Second Nun's report
went from 409 to 417 of 553 (with the Reeve's and Shipman's pass merged first) passing lines (lexicon failures 40 to 32) and the Squire's from 500
to 507 of 672 (32 to 23); one more line mends in each of the Franklin's, Prioress's and Manciple's
Prologues and Tales, and in the Clerk's and Merchant's Tales' failure causes. Every entry was tried
against every verse line of all 27 committed texts and breaks no passing line. Forms that stand
at the end of a verse line (Cecilie, salvacioun, religioun, audience, diademe and others), forms
whose best count breaks a passing line (glorious, fruit, Iuge, Iason, Iohn, cruel, ladyes,
Valerian, Almachius, Salomon, Canacee) and forms whose count the printed line cannot settle
(leos, Cecile, Cristendom, Iory, Iogelours, Alocen, Tyburces, Cambalo) and Aristotle, whose IPA would need an elidable -e it does not have (the #215 review) were not entered and stay
listed. The entries rest on Skeat's printed verse lines; his notes to these forms were not
checked, so none is cited and the lexicon comment says so; each entry's IPA is the rules'
transcription merged to the counted syllables, not checked against a pronouncing source. Ran
`chaucer regenerate`, `ruff check .`, `ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q`
and `chaucer regenerate --check`.

On 2026-12-06 the pronunciation coverage audit (#172) was completed with explicit `prose`,
`unglossed_forms`, `missing_rule`, and `no_rule` buckets in both generated reports. The committed
Tales coverage is 16,070 of 19,337 lines (83.10%), up from the issue baseline of 16,044 (82.97%);
the remaining lines retain their conflict rather than receiving an uncited reading. The full gate
and a regenerate followed by `chaucer regenerate --check` passed locally on Python 3.11.

On 2026-12-06 the follow-up for #186 (unknown template `teller` refused in `compose.load_composition`, with a test) passed `ruff check .`, `ruff format --check .` and the full suite.

On 2026-12-06 the follow-up for #193 (a test-only change to `tests/test_compose.py`) passed `ruff check .`, `ruff format --check .` and the full suite.

On 2026-12-06 the follow-up for #190 (a test-only change to `tests/test_course.py`) passed `ruff check .`, `ruff format --check .` and the full suite: the Miller course test now matches the rendered `<li>` of MilP.3173 and checks that it joins both evidence items, and checks the spelling-variant note on MilT.3369; replacing the renderer's join with the first evidence item makes it fail. The same change covers the first point of #191.

On 2026-12-06 the reconstruction text and test follow-ups from the #184 review (#187) passed the
repository gate and `PYTHONPATH=src python3 -m chaucer regenerate --check`. The Plowman draft's
turn now says that the workers have no time to drink and closes before the reward; its moral has
no unmatched quotation mark. The Plowman regression test now composes the actual draft and checks
that its selected templates realize the planned beats in order, rather than freezing fragments of
the template source text.

On 2026-12-06 the round-6 review fixes for #170 (#184) passed `ruff check .`, `ruff format --check .`, the full suite and `chaucer regenerate`: every Piers Plowman couplet is now scoped to the Plowman (not only the close), so the Persoun's draft takes none of them; a test composes the Persoun slot and asserts it, and a scoreboard test now checks the ranking of the weakest lines on a board that has failing lines.

On 2026-12-05 the review fixes for the short Plowman reconstruction (#184) passed the repository
gate (`ruff check .`, `ruff format --check .`, and all 1746 tests with `PYTHONPATH=src python3 -m
pytest -q`) and `PYTHONPATH=src python3 -m chaucer regenerate --check` reported 0 files differing.
The sample now makes the Plowman speak before his tale, keeps the half-acre condition, gives the
knight's offer and Hunger's arrival their planned beats, shows Hunger driving the wasters to work,
and restricts the Plowman-specific close to that teller; the regression test checks each event and
that the close serves the Plowman but not the Persoun.

On 2026-12-05 the short reconstruction composer fix (#170, after review) passed `ruff check .`, `ruff format --check .`, the full suite with `PYTHONPATH=src python3 -m pytest -q`, and `PYTHONPATH=src python3 -m chaucer regenerate --check` after regeneration. The validated couplets are now scoped to the analogue or teller they were written for: the committed 2026-12-01 Yeoman draft (analogue `gest-robyn-hode`) passes 22/22 lines with its own couplets and the Plowman sample (`piers-plowman-b`) passes 20/20 across all six passage criteria. Slots of any other analogue (for example the Second Priest's `handlyng-synne`) have no validated couplets yet and compose from the ordinary templates, so the daily drafts of other dates still score below the full tales. `check-reconstruction` still rejects corpus copies and every line remains labelled a machine reconstruction.

On 2026-12-05 the Miller's Prologue and Tale course (#171) passed `ruff check .`, `ruff format --check .` and the full suite (1745 tests) with `PYTHONPATH=src python3 -m pytest -q`. Its 29 lessons cover all 746 lines once, in order, divided at MilT.3187 as in Skeat vol. 4; material introduced by the General Prologue and Knight's Tale courses counts as met. `chaucer regenerate` committed all generated pages, `chaucer regenerate --check` found 0 differing files, and `chaucer build-site` wrote 440 files and checked 8,563 links on 324 pages with 0 problems. The course shows a gloss only where the glossary seed row carries a printed citation: a form whose seed row has no source (385 rows, including `nicholas` and `absolon`) is marked as needing verification and shown with no gloss, in every course. The Iohn/John reading [dʒɔːn] is recorded as a model inference (uncertain), because the cited pages show the spellings and rhymes, not the initial consonant.
On 2026-12-05 the uncovered pronunciation lines were classified by cause (#172): of the 3,267 Tales
lines without IPA coverage, 2,552 are `final_e_vs_metre` only, 108 that and a rhyme conflict, 601
rhyme conflicts only, 6 `no_rule`. 2,595 of the 2,660 final -e conflicts are a sounded -e in a line
that is too long (216 involve `have`). Closing them needs a metre or a printed reading for each -e,
which the rules do not give, so no line was moved and coverage stays 16,070 of 19,337 (83.10%);
the rhyme classes were already audited. Added `uncovered_causes` and a report section; regenerated
`corpus/ipa` and `corpus/other/ipa`. Gate: ruff, format and the full pytest run, then
`chaucer regenerate --check`.

On 2026-12-05 a second sources-and-analogues check pass (#169) pinned two more public-domain volumes
(SHA-256 in `printed_checks.json`): Skeat's vol. 1 (Gutenberg #43089) and the volume of Furnivall's
*Originals and Analogues* that carries Clouston's essays (Internet Archive OCR). Fifteen checks were
added or extended. Skeat vol. 1 dates Jean de Meun's continuation later than the cited modern notes
(begun a little more than forty years after Guillaume de Lorris's death, finished about 1305, Jean dead
about 1318), so the four *Roman de la Rose* uncertainties (Wife of Bath, Physician, Pardoner, Monk) now
record that disagreement, with the modern range kept (outcome `kept`; no uncertainty cleared, so the
count stays 41 of 78). Clouston's text was added as evidence to the Franklin (*Filocolo*, *Decameron* X.5)
and Merchant (*Comedia Lydiae*, *Decameron* VII.9) checks; it shows the *Filocolo* / Breton-lai dispute
in print on both sides but settles neither it nor the author of the *Comedia*. Seven entries were added
from the printed text (outcome `new-entry`): the Vetala tales (Franklin), the *Vedabbha Jataka*
(Pardoner), the *Contes devots*, Vincent of Beauvais's *Speculum historiale* and the *Gesta Romanorum*
(Man of Law), *Li Romans des Sept Sages* (Manciple) and the early French fabliau of Griselda (Clerk);
none carries a guessed date or page. Excerpts rebuilt with `scripts/check_printed_sources.py --write`
against all nine pinned volumes and the glossary volume. Ran `chaucer regenerate`, `ruff check .`,
`ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` and `chaucer regenerate --check`.

On 2026-12-05 the sources-and-analogues check pass (#169) fetched two more public-domain volumes at
pinned URLs (SHA-256 in `printed_checks.json`): Kaluza's *Libeaus Desconus* (1890) and Paris's
*Voir-Dit* (1875), and read Skeat's vols. 3 and 5 again against the 42 uncertain entries. Five checks
changed: the *Voir-Dit* date (c. 1363-1365 → 1363-1364, Paris p. xxxi) is confirmed and its
uncertainty cleared (uncertain entries 42 → 41); Kaluza (p. clxiii) gives Chestre a revision of
*Libeaus Desconus*, not the whole poem, so the entry now says so; the Claudian and Paradiso XXXIII
uncertainties were narrowed (outcome `kept`, with the new evidence) to what Skeat's vol. 5 notes (E 2038, B 1664) and vol. 3 say; the
*Melibee* check gained Skeat's terminus ante quem (Ménagier de Paris, about 1393). The issue asked
for at least 15 more entries checked; only these five could be settled from public-domain volumes
that could be fetched: the Riverside, Manly-Rickert, Benson and Severs are in copyright, and the
fetched Furnivall *Originals and Analogues* OCR (`originalsanalogu00furnuoft`), Langlois's
*Origines et sources du Roman de la Rose* (1891) and the first volume of Strange's *Dialogus* give
no date or chapter for the entries still uncertain, so those stay `kept` with the volume that would
settle them named. Excerpts rebuilt with `scripts/check_printed_sources.py --write`. Ran `chaucer
regenerate`, `ruff check .`, `ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` and
`chaucer regenerate --check`.

On 2026-12-05 the glossary citation pass (#168) checked the 625 unsourced seed glosses against the
full pinned Skeat 1894 vol. 6 (SHA-256 matches) and cited 240 to the Glossarial Index entry whose
printed sense agrees with the gloss (935 cited, 385 unsourced). Forms whose printed entry gives a
different or narrower sense (for example *doth*, *hende*, *most*, *mo*, *save*, *wher*, *trouthe*, *chere*) were left
unsourced rather than guessed; no gloss was found wrong. The excerpt `corpus/printed/skeat-1894-vol6.txt`
and the listed pages were rebuilt with `scripts/check_printed_sources.py --write`; the glossary
citations check clean against the full file. Ran `chaucer regenerate`, `ruff check .`,
`ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` and `chaucer regenerate --check`.

On 2026-12-07 the Reeve's and Shipman's Tales lexicon pass (#205) entered eight count-only entries with IPA
readings (iay, outrageously, salutaciouns, continuelly, disioint, lumbardes,
surely, manciple); the Reeve's report went from 356 to 358 of 470 passing lines and the Shipman's from 335
to 340 of 434 (other texts mend lines where the same forms stand). Each candidate was tried with every
count against every verse line of all 27 committed texts and entered only if it breaks no passing line
(`tests/test_lexicon_rv_shp_pass.py`). Iohn (it breaks passing Reeve's lines), baar (it breaks a line of the committed 2026-12-01 reconstruction), frankes, grief and specially (verse-line-end forms whose rhymes then conflict with the vowel rules or lose their rhyme-stress reading), forms whose count the
printed line cannot settle (famulier, delivere, Cantebregge, graciously, naturelly, malvesye, tokenes) and
common words whose reading varies (sire, there, mery, hevene, neither) were not entered and stay listed.
The entries rest on Skeat's printed verse lines; his notes were not checked, so none is cited to a printed
volume beyond the line itself, and each IPA is the rules' transcription merged to the counted syllables, not
checked against a pronouncing source. The remaining failures are uncertain. Ran `chaucer regenerate`,
`ruff check .`, `ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` and `chaucer regenerate --check`.

On 2026-12-07 the Franklin's Tale second lexicon pass (#204) entered ten count-only entries with IPA
readings (considering, contrarien, illusion, illusiouns, mansions, Iolyer, Aries, superstitious, Porcia,
chief); the Franklin's report went from 644 to 653 of 952 passing lines and its lexicon failures from
70 to 60 (the Squire's and Prioress's Tales each mend one line). Each candidate was tried with every
count against every verse line of all 27 committed texts and entered only if it breaks no passing
line (`tests/test_lexicon_fkl_pass2.py`). Forms at the end of a verse line (curiously, convenients,
continuaunce, Penalopee, Galathee, Cithero), names and forms whose count the printed line cannot settle
(Britaigne, Armorik, Pamphilus, Neptunus, Protheselaus, Demociones, Lacedomie) and common words whose reading
varies (sire, madame, wole, toke, lete) were not entered and stay listed. The entries rest on Skeat's
printed verse lines; his notes were not checked, so none is cited, and each IPA is the rules'
transcription merged to the counted syllables, not checked against a pronouncing source. The
remaining Franklin's failures are uncertain. Ran `chaucer regenerate`, `ruff check .`,
`ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` and `chaucer regenerate --check`.

On 2026-12-04 the Nun's Priest's Prologue, Tale and Epilogue lexicon pass (#167) entered seven
entries with IPA readings (dyete, merier, Iust, casuelly, signified, Scariot, Iangleth); the
Nun's Priest's report went from 502 to 511 of 696 passing lines and its lexicon failures from 44
to 36 (the issue's figure of 46 was stale; 44 is the count at the merge base); two more lines
mend in the Summoner's and Merchant's Tales. Every entry was tried against every verse line of
all 27 committed texts and breaks no passing line. Forms that stand at the end of a verse line
(Pertelote, audience, pacience, ascencioun and others) were not entered, because a count-only
entry gives the rhyme-pronunciation correction no reading (the #173 review); forms whose count
the printed line cannot settle (Iohn, Ioye, Iakke, Kenulphus, Mercenrike, Priam, syen, Mulier)
stay listed; and Piers was dropped because a one-syllable count breaks the committed Plowman
reconstruction, which reads it as two. The entries rest on Skeat's printed verse lines; his notes
to these forms were not checked, so none is cited and the lexicon comment says so; each entry's
IPA is the rules' transcription merged to the counted syllables, not checked against a
pronouncing source. Ran `chaucer regenerate`, `ruff check .`, `ruff format --check .`,
`PYTHONPATH=src python3 -m pytest -q` and `chaucer regenerate --check`.

On 2026-12-04 the Monk's Prologue and Tale lexicon pass (#166) entered fifteen entries
with IPA readings (lief, tragedies, Iudicum, bodies, Centauros, Arpies, reaume, heriest, Leouns, Odenake,
Ioyned, guerdon, thorient, estaatly, Iuppiter); the Monk's report went from 691 to 707 of
878 passing lines and its lexicon failures from 49 to 30 (29 lines mended across all texts, 16 of
them in the Monk's Prologue and Tale). Every entry was tried against every verse line of all 27
committed texts and breaks no passing line. Forms that stand at the end of a verse line (precious,
champioun, glorious, Ierusalem, subieccioun and others) were not entered, because a count-only
entry gives the rhyme-pronunciation correction no reading (the #173 review), and forms whose count
varies (Iohn, Religious, Iuge, Ioye, Iewes, Eliachim) stay listed. The entries rest on Skeat's printed verse
lines; his notes to these forms were not checked, so none is cited and the lexicon comment says so; each entry's IPA is the rules' transcription merged to the counted syllables, not checked against a pronouncing source (Codex review on #175).
The regenerated rhyme index adds two "no rhyme evidence" entries (odenake, reaume) to the lexicon
check and moves two line references in one evidence list (MkT.3481 out, ShipT.1349 in) because the
lines now scan. Ran `chaucer regenerate`, `ruff check .`, `ruff format --check .`,
`PYTHONPATH=src python3 -m pytest -q` and `chaucer regenerate --check`.

On 2026-12-04 the Knight's Tale second lexicon pass (#165) entered 35 printed-line-based
entries (ladies, rubies, fiers, foryeve, vengeaunce, buried, caried, tarien, meschief, habergeoun,
-ioun and -ies forms, Egeus, Thebane, Ielous, Iournee and others); the Knight's Tale report went
from 1,697 to 1,744 of 2,250 passing lines and its lexicon failures from 131 to 86 (82 lines mended
across all texts). Every entry was tried against every verse line of all 27 committed texts and
breaks no passing line; Philostrate and Saturne were dropped because they changed a rhyme
classification, *meschief* and *iuwyse* because a count-only entry switches off the rhyme-pronunciation correction (Codex review), and Theseus, Arcite, Palamon, Athenes, Perotheus, Emelye and ioye stay listed
because their counts vary. The entries rest on Skeat's printed verse lines; his notes to these
forms were not checked against the pinned volumes, so none is cited and that is recorded in the
lexicon comment. Ran `chaucer regenerate`, `ruff check .`, `ruff format --check .`,
`PYTHONPATH=src python3 -m pytest -q` and `chaucer regenerate --check`.

On 2026-12-04 the remaining review findings on #155 were fixed: witnesses may carry a `reading`, so
the GP.60 stance column and JSON tally (`by_reading`) preserve each reported form, including the
separate Harleian *ariue* and Cambridge *aryue* readings; the status page pluralises "entries"; the
README site table names the GP.60 page; the branch was merged with main and `chaucer regenerate`
run. The repository gate passed.

On 2026-12-03 the review findings on the second apparatus entry (#155) were fixed: Skeat's GP.60
decision now cites the note to A. 60 and its checked line and retrieval date, rather than the
source scoped to A. 252-253; the static site copies the GP.60 apparatus and links it both from
the variants introduction and its GP.60 unit. Focused regression tests cover both findings.
The repository gate and `PYTHONPATH=src python3 -m chaucer regenerate --check` pass.

On 2026-12-03 the second edition-linked apparatus entry (#139) passed `ruff check .`,
`ruff format --check .`, the full suite with `PYTHONPATH=src python3 -m pytest -q`, and
`PYTHONPATH=src python3 -m chaucer regenerate --check`. The GP.60 line was checked verbatim
against the committed Skeat corpus; Skeat's *aryve*, Riverside's *armee*, the manuscript readings,
and every locator are carried over from the checked evidence in `variants.json`. The Riverside
reading was checked through the cited archived Harvard transcription, not the printed volume,
and no manuscript image was consulted.
On 2026-12-03 `tests/test_readme.py` was added. It checks only that backticked paths beginning
with the directory names .github or tests in this section name files that exist; a reference to a removed
`src/`, `scripts/` or other file is not detected. The earlier planning pass for #125 (pull request
#127) was closed unmerged, so this change removes nothing from main. The repository gate passed.

On 2026-12-03 the Man of Law's Tale lexicon pass (#138) entered fifteen I-for-J forms (Ianuarie,
Iesu, Iape, Iolitee and others), each checked to break no passing line in any committed text;
"ioye" and "iolynesse" were left out because it breaks KnT.3072 and PhyT.222. The Man of Law's report went from
855 to 862 of 1,190 passing lines (108 lines mended across all texts). Ran `chaucer regenerate`,
`ruff check .`, `ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` and
`chaucer regenerate --check`.

On 2026-12-03 issue #136 ran the complete local pre-tag checklist on the current main-derived
tree, stopping before the owner-only tag step. Version alignment passed: the `pyproject.toml`
project version, `chaucer.__version__` and the top changelog heading each printed `0.1.0`, and
`PYTHONPATH=src python3 -m pytest -q tests/test_release.py` passed (7 tests after adding the
release-environment regression). `PYTHONPATH=src python3 -m chaucer regenerate --check` passed
under `/Volumes/Archive4T/Runtime/tmp/heavy.lock` with `0 file(s) differ from a fresh build`.
The gate `ruff check . && ruff format --check . && PYTHONPATH=src python3 -m pytest -q` passed
under the lock for pytest: Ruff reported `All checks passed!` and `96 files already formatted`,
and pytest reported 1589 passed. `PYTHONPATH=src python3 -m chaucer build-site -o site` followed
by `PYTHONPATH=src python3 -m chaucer check-site site` passed under the lock; the explicit check's
last line was `site: 408 files, 293 pages, 7807 links checked, 0 problems`. In the fresh
worktree-local `.venv-rel`, `.venv-rel/bin/python -m pip install build` passed. The first
`.venv-rel/bin/python -m build --outdir dist .` correctly failed verification because the sdist
included `.venv-rel` and Python rejected its absolute interpreter symlink; `.venv-rel/` is now
excluded and a regression test protects that release requirement. The clean rerun passed,
building `chaucer-0.1.0.tar.gz` and `chaucer-0.1.0-py3-none-any.whl`; installing that wheel in
the venv passed, and `.venv-rel/bin/chaucer --version` printed `chaucer 0.1.0`. Nothing was
tagged, pushed or published; `site/`, `dist/` and `.venv-rel/` were not committed.

On 2026-12-03 the integration audit for #41 confirmed that glossary pull request #39 is in main
(commit `8325923`) together with both sides of its original conflict. Worker pull requests #130
and #132 have since merged into main (merge commits `57c4cd0d` and `7426ce8f`); their commits
(`809ba5d`, `fa24954`, `95fbeda` and `7cd6b37`) are now in main. Issue #41 therefore remains
open pending an issue comment recording what landed. At this commit,
`PYTHONPATH=src python3 -m chaucer regenerate --check` reported 0 differing committed artefacts;
`ruff check .`, `ruff format --check .` and `PYTHONPATH=src python3 -m pytest -q` (1636 passed)
also passed locally.

On 2026-12-03 all 24 tale-order link passages were checked by order and cited passage against
the committed corpus lines; the one spurious passage which corpus extraction intentionally omits
is recorded as such in the test fixture. Regenerated both tale-order HTML pages. Ran
`ruff check .`, `ruff format --check .`, the focused order tests,
`PYTHONPATH=src python3 -m pytest -q` and `PYTHONPATH=src python3 -m chaucer regenerate --check`.

On 2026-12-03 the remaining CodeRabbit test-coverage finding on #126 was fixed: the initial-I/J
regression now inspects the applicable vowel-split repair and asserts its zero line-level delta
when the preceding final -e is restored, while the internal-glide cases assert the glide repair's
-1 delta directly. The other findings were already fixed and covered at this branch's head. Ran
`ruff check .`, `ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` (1588 passed) and
`PYTHONPATH=src python3 -m chaucer regenerate --check` (0 files differed).

On 2026-12-03 main (through #150: the Wife of Bath lexicon pass, the pronunciation conflict
audit) was merged into PR #126's branch (#145). The only source conflict was the cause counts in
`tests/test_failures.py`; they were set from the regenerated reports, which combine #126's
failure-diagnosis fixes with main's lexicon entries. Main's `owene` entry (#135) makes MkT.3584
scan, so the glide-after-elided-final-e test now uses ClP.5 (`trowe` elided, `studie` a glide),
and the Cook's failed-line count is 25, as on main. The earlier merge of #142 into this branch
had dropped #126's CHANGELOG lines, README entries and `scripts/build_gp_variants.py` notes;
they are restored. CodeRabbit's review of 0ac42f3 asked that the validator's rate say it
includes line-final -e: the `final_e` text report now reads "sounded or line-final -e per line"
(GP baseline 0.8419), and `docs/validation-methods.md`, which still gave 0.8442, now says
0.8419; `test_documented_baselines_match_the_general_prologue_profile` checks both hand-written
figures against the computed profile. Generated files were rebuilt with
`chaucer regenerate`, not hand-merged. Ran `ruff check .`, `ruff format --check .`,
`PYTHONPATH=src python3 -m pytest -q` and `PYTHONPATH=src python3 -m chaucer regenerate --check`.

On 2026-12-03 a third round on #126 fixed the findings of CodeRabbit's review of #130 (a
duplicate of #126 opened for #128) that still applied to #126's head: a filtered collation
recounts each witness's line total (`summary.E`, `summary.Hg`) over the retained lines, so an
empty selection reports 0 and a selection of GP.252b/c counts no Ellesmere lines; and the site
check matches CSS `URL(` and `@IMPORT` in any letter case, still exempting `data:` URLs in any
case. The other #130 findings (Enter and Space on the panel's Close button, the initial-J
adjustment on the glide repair, the lowercase-only `data:` exemption, the served-teller test)
were already fixed or tested on #126. CodeRabbit's review of that commit found two more, also
fixed: a held (repeated) Enter or Space on the word panel's Close button no longer closes the panel
it has just opened, and a new test runs the page's own keydown handler under node against a DOM
stub (arrows from Close move between words; a fresh Enter or Space on Close is left to the
button; a held one is swallowed). Ran `ruff check .`, `ruff format --check .`,
`PYTHONPATH=src python3 -m pytest -q` and `PYTHONPATH=src python3 -m chaucer regenerate --check`.

On 2026-12-02 a Claude cloud worker fixed, on #126's branch (Codex's fix for #118), the
findings of Codex's and CodeRabbit's reviews of that PR: `profile_corpus` counts line-final -e in
the corpus baseline of sounded -e per line, as the passage measurement does (GP baseline 0.8442 then; 0.8419 after main's later lexicon passes);
the neighbouring-final-e adjustment for Skeat's initial I read as J moved from the internal-glide
repair (where it wrongly cancelled MkT.3584 `envye` and MkT.3593 `allye`) to the vowel-split
repair it concerns (MLT.409 `Ioye`, KnT.1060 `Ioynant`); a filtered collation recounts
`summary.corpus_agrees`, empty selections included; the site check no longer mistakes a `data:`
URL in a linked stylesheet for a network load; the reader's arrow keys work while focus is on
the open panel's Close button (checked in Chromium); and `scripts/build_gp_variants.py` checks
each source role against its own pin and decodes a pinned ISO-8859-1 original as such. Each has a
test; reports, reader pages, STATUS and the reconstruction validations were regenerated. Ran
`ruff check .`, `ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` and
`PYTHONPATH=src python3 -m chaucer regenerate --check`.

On 2026-12-02 a second round on #126 answered an independent Claude review of 920e935: the two
#118 findings left open are fixed (#63: a `--lexicon` pronunciation is used for a vowelless
token; #71: a corpus-to-witness replacement is split at spelt-alike words before a unit is
applied, so GP.603's Hengwrt line is `Ther nas baillif herde ne other hyne`, 11 syllables, and
GP.764's Hengwrt line keeps Skeat's `ne` as Ellesmere's already did);
`scripts/build_gp_variants.py` verifies the archived page the Riverside pin names and renders it
itself, and is import-safe; and `tests/test_findings_118.py` adds regression tests for every
#118 fix that had none. Ran `ruff check .`, `ruff format --check .`,
`PYTHONPATH=src python3 -m pytest -q` and `PYTHONPATH=src python3 -m chaucer regenerate --check`.

On 2026-12-02 all twenty-two Codex findings on merged PRs #26, #27, #31, #32, #45, #58, #63,
#70, #71 and #75 (#118) were checked against current main. Findings already resolved by later
reader, speech, pronunciation and collation work were retained and covered by their regression
tests; the remaining issues were fixed with tests for source hashes, selector and output
collisions, final-e and reconstruction measurements, failure diagnosis, short and prose corpora,
collation filters and excerpt rhyme alignment, keyboard focus, repository-root data loading, and
offline standalone assets. The branch passed `ruff check .`, `ruff format --check .`,
`PYTHONPATH=src python3 -m pytest -q`, and `PYTHONPATH=src python3 -m chaucer regenerate --check`.

On 2026-12-03 the pronunciation conflicts in `corpus/ipa/conflicts.tsv` were audited (#137).
Every `rhyme_vs_vowel_rules` class (146 before) was gone through pair by pair. One cited rule was
added, `rhyme_stress` (ten Brink, Kökeritz, Minkova: word accent of Romance words and derivative
suffixes, by topic; the locators were not checked against printed volumes and the rule's note
says so). It moves a rhyme word's stress to its last full syllable only where the partner then
rhymes and did not before. A schwa syllable is given full value on both sides of a pair only for
`-ent`/`-ment`, and never for an inflexion (`-en`, `-ed`, `-eth`, `-es`). That leaves 710 rhyme
lines (was 1425) in 93 classes, each given its causes (`CLASS_AUDIT`, 25 named causes such as
close/open ē and ō unmarked in spelling, ai/ei, ye "eye" read as the pronoun, composite rhymes
like Rome / to me, Latin names in -es and -us, French -er) in `corpus/ipa/report.md`. Their
lines stay listed as conflicts, and no value was guessed. The six `no_rule` tokens (`&c.` four
times, `xx`, `vs`) are explained and left unread. `final_e_vs_metre` (2707 lines) is unchanged.
Tales coverage is 79.68% -> 82.87%. Ran `chaucer regenerate`, then `ruff check .`,
`ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` and
`PYTHONPATH=src python3 -m chaucer regenerate --check`.

On 2026-12-03 the review findings on PR #146 (#134) were fixed: the seed rows `faire`, `ful`
and `hoste` now cite every sense they gloss (Fair adj. line 19859, Ful adv. line 22489, Ost line
34676 of the pinned vol. 6), checked against the full pinned file
(`completeworksofg06chauuoft_djvu.txt`, SHA-256 `5c7115aba3070f9fd24a199d3d61eb5ffb3b5d555a3bf37a846405e8aa44a773`) with
`scripts/check_printed_sources.py DIR --write` (838 citations found on their lines and pages); and
`docs/STATUS.md` counts only the 39 unsettled forms outside the seed among the unglossed forms.
Ran `chaucer regenerate` (30 files), then `ruff check .`, `ruff format --check .`,
`PYTHONPATH=src python3 -m pytest -q` and `PYTHONPATH=src python3 -m chaucer regenerate --check`.

On 2026-12-03 the Wife of Bath lexicon pass (#135) added six cited entries (`owene`, `iankin`,
`ioly`, `came`, `estaat`, `hateful`): Wife of Bath 857 -> 872 of 1264; 111 lines mended across
the 27 texts and none lost (each entry tried removed and in place over every verse line).
Quotations were read from the pinned Notes volume (`43016-8.txt`, its SHA-256 checked by
`scripts/check_printed_sources.py`) and the committed corpus. Left out, with tests saying why:
`housbondes` (two syllables) and a clipped `have` each break a passing line; `housbonde` clipped
(Skeat prints "housbond", E.698) and `mercurie` with a slurred -ie would each mend four Wife of
Bath lines and break none, but each contradicts its rhymes (`housbonde : bonde, honde, fonde,
understonde` sound the -e; `Mercurie : murye, murie, porphurie` keep the -ie a syllable), as
`sire` was left out of the Franklin's Tale pass. Ran `chaucer regenerate`, then `ruff check .`,
`ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` and
`PYTHONPATH=src python3 -m chaucer regenerate --check`.

On 2026-12-03 the General Prologue's second lexicon pass (#133) added one cited entry,
`parisshe` (Skeat's text prints "parish" at A.3307, A.3312, A.3341 and B.1166): GP 678 -> 680
of 860, Wife of Bath 856 -> 857 of 1264, no line lost in any of the 27 texts. Quotations were
read from the pinned Notes volume (`43016-8.txt`, SHA-256 `2469b5084c3026a8671b6406ba43f4540968cfc77def19aefe0395aa41746bab`) and the
committed corpus. Ran `chaucer regenerate` (48 files), then `ruff check .`,
`ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` and
`PYTHONPATH=src python3 -m chaucer regenerate --check`.

On 2026-12-02 the twelve unaddressed Codex findings on merged PRs #76, #77, #82, #98, #99, #115
and #116 (#119) were checked against main: eleven were fixed with tests (consistency, course,
scoreboard, daily workflow, reconstruction text loading, vocabulary paths, regenerate) and the
`lere` finding on #116 had already been fixed by #117. The branch passed `ruff check .`,
`ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` on Python 3.11 and
`PYTHONPATH=src python3 -m chaucer regenerate --check` (0 files differ; about 175 seconds here,
the same as main on this machine).

On 2026-12-02 the pronunciation conflict classification and `Iohn`/`John` spelling-variant rule
(#108) passed `ruff check .`, `ruff format --check .`, the full suite with `PYTHONPATH=src
python3 -m pytest -q` on Python 3.11, and `PYTHONPATH=src python3 -m chaucer regenerate --check`
after `chaucer regenerate`. The pinned Skeat volume 4 SHA-256 matched; its pp. 97, 102 and
117-125 were checked for the two spellings and the Reeve's-Tale rhymes. No formerly covered line
became a conflict; Tales coverage rose from 15,307 to 15,341 of 19,337 lines (79.33%).

On 2026-12-02 the review findings on #121 were fixed: the spelling variants now sit in the one
lexicon used for scansion, word traces and rhyme endings (below any caller-supplied entry), so
`Iohn` is one syllable in the metre verdict as in the IPA (RvT.4018 now passes; MilT.3501 no
longer elides *seyde* before /dʒ/); the conflict-class reasons are labelled heuristic. Tales
coverage is 15,352 of 19,337 lines (79.39%), 2,764 with a final -e left open; a new test checks
that every line covered without the variant (15,307) is still covered. It passed `ruff check .`,
`ruff format --check .`, `PYTHONPATH=src python3 -m pytest -q` on Python 3.11 and
`chaucer regenerate --check`.

On 2026-12-02 a follow-up to #107 glossed *lere* as a homograph ("learn; flesh, skin"): Thop.2047
"his whyte lere" is the noun Skeat enters as "Lere, s. flesh, skin, B 2047" (801 citations now).
It passed `ruff check .`, `ruff format --check .`, the full suite with
`PYTHONPATH=src python3 -m pytest -q` on Python 3.11, `PYTHONPATH=src python3 -m chaucer
regenerate --check` (0 files differing after `chaucer regenerate`), and
`python3 scripts/check_printed_sources.py DIR` (801 glossary citations on their lines and pages).

On 2026-12-02 the cited glossary extension (#107: 661 seed glosses checked against Skeat's
Glossarial Index, vol. 6, with 800 citations; token coverage 75.18% -> 85.92%) passed
`ruff check .`, `ruff format --check .`, the full suite with `PYTHONPATH=src python3 -m pytest -q`
on Python 3.11, and `PYTHONPATH=src python3 -m chaucer regenerate --check` (0 files differing
after `chaucer regenerate` rewrote the glossary, unglossed list, reader, vocabulary, course pages
and `docs/STATUS.md`). `python3 scripts/check_printed_sources.py DIR`, with the six pinned files
downloaded into DIR, reported every SHA-256 matching, 73 quotations and 68 checks as before, and
all 800 glossary citations on their lines and pages.

On 2026-12-02 pronunciation and vocabulary for Troilus Book I and the short poems (#106) passed
`ruff check .`, `ruff format --check .`, the full suite with `PYTHONPATH=src python3 -m pytest -q`
on Python 3.11, and `PYTHONPATH=src python3 -m chaucer regenerate --check` (0 files differing
after `chaucer regenerate` wrote `corpus/other/ipa/`, `corpus/other/vocabulary/`,
`corpus/ipa/report.md` (its table is now headed "Coverage per text") and `docs/STATUS.md`). The
Tales' `corpus/vocabulary/` and IPA tables came out byte-identical. `chaucer build-site` wrote 408
files and its link check reported 0 problems over 7,807 links; the home page links the new
lists, tables and report, and the Troilus and short-poem reader pages link each text's study list
and IPA table.

On 2026-12-02 the Franklin's Tale lexicon pass (#105: 13 entries; Franklin 624 -> 640 of 952, 48
lines across the 27 texts, none lost) passed `ruff check .`, `ruff format --check .` and the full
suite with `PYTHONPATH=src python3 -m pytest -q` locally on Python 3.11, and
`PYTHONPATH=src python3 -m chaucer regenerate --check` reported 0 files differing. Skeat's volumes
4 and 5 were fetched at the pinned GITenberg commits (SHA-256 matching `variants.json`) and every
quotation in the new lexicon comments was read from them. `chaucer regenerate` rewrote the
reports, triage files, report pages and practice sheets, the reader pages, `corpus/ipa/`, the
rhyme indexes, `corpus/metre/`, `corpus/forms/`, the courses, the reconstruction folders,
`docs/STATUS.md` and `docs/RECONSTRUCTION_SCOREBOARD.md`; the manifest totals and the pinned
figures in the tests, this README and `docs/validation-methods.md` were updated to match (among
them the stress baselines: GP 510 of 748, 0.6818; the 25 Canterbury texts 9,398 of 14,618,
0.6429). The branch was then merged with main (after #103) and `chaucer regenerate` run again, and once more after #104 and #102.

On 2026-12-02 the stress revision of the three full-length reconstructions (#102) passed
`ruff check .`, `ruff format --check .`, the full suite with `PYTHONPATH=src python3 -m pytest -q`
(Python 3.11; 1376 tests after merging main up to #97, and again after merging main up to #112) and `chaucer regenerate --check` (0 files differing). Each couplet was checked line by
line for metre, stress, vocabulary, line length, verbatim copying, rhyme-pair attestation and IPA
rhyme before `chaucer reconstruct-full --tale <id>` rebuilt the three folders. Each now reports 0
failing lines: Yeoman 220, Plowman 202 and Carpenter 204 lines, with stress fit 1.0000. Every
draft still passes `check-reconstruction`.

On 2026-12-02 the Monk's-stanza composer (#104) passed `ruff check .`, `ruff format --check .`,
the full suite with `PYTHONPATH=src python3 -m pytest -q` on Python 3.11, and
`PYTHONPATH=src python3 -m chaucer regenerate --check` (0 files differing after `chaucer
regenerate` wrote the daily folder, the Plowman sample, whose files carry the composition data's
SHA-256, and `docs/STATUS.md`). `chaucer reconstruct-tale --pilgrim monk` drafts each of the
Monk's three slots in 72 lines of eight-line stanzas, 72/72 scanning, accepted by
`check-reconstruction`; every one of the 60 rhyme citations was checked against
`corpus/rhyme/rhyme_index.json` by `compose.verify_template_rhymes`, and every stanza's line ends
were checked against ababbcbc with the transcriber's rhyme key. No rhyme citation was checked
against a printed volume beyond the committed corpus the index is built from.

On 2026-12-02 the Second Priest's and the Haberdasher's full reconstructions (#103) passed
`ruff check .`, `ruff format --check .`, the full suite (1387 tests) with
`PYTHONPATH=src python3 -m pytest -q -n 8` on Python 3.11, and `chaucer regenerate --check` (0 files
differing). `chaucer reconstruct-full --tale` built each folder: 200/200 and 204/204 lines scan,
`check-reconstruction` accepts both drafts, no line copies a corpus line, and no line fails any
`validate-passage` criterion. The analogue details beyond the composition data's summaries were
not checked against the printed editions; each tale's `choice` records that.

On 2026-12-01 the Knight's Tale lexicon pass (#87: 21 entries; KnT 1643 -> 1687 of 2250, 137
lines across the 27 texts, none lost) passed `ruff check .`, `ruff format --check .` and all
1375 tests (after merging main up to #91) locally on Python 3.11 with `PYTHONPATH=src python3 -m pytest -q`. Skeat's volumes 4
and 5 were fetched at the pinned GITenberg commits (SHA-256 matching `variants.json`) and every
quotation in the new lexicon comments was read from them. Every report, triage file, report page
and practice sheet (all 27 texts), the manifest totals, the reader pages, `corpus/ipa/`, the
glossaries, the rhyme indexes, `corpus/metre/`, `corpus/forms/`, both courses (`corpus/course/`, `corpus/course/knt/`), the collation, every
reconstruction folder and sample, `docs/STATUS.md` and `docs/RECONSTRUCTION_SCOREBOARD.md` were
regenerated (the glossaries came out unchanged), and the pinned figures in the tests, this README
and `docs/validation-methods.md` updated, among them the stress baselines (GP 509 of 747,
0.6814; the 25 Canterbury texts 9,372 of 14,597, 0.642). After the merge, `chaucer regenerate --check` reported 0 files differing
from a fresh build.

On 2026-12-01 `CLAUDE.md` and `chaucer regenerate` (#91) passed `ruff check .`,
`ruff format --check .` and the full suite with `PYTHONPATH=src python3 -m pytest -q` on Python
3.11.18 (1324 tests, after merging main). On a clean checkout `chaucer regenerate --check` reported 0 files
differing (about 98 seconds) and `chaucer regenerate` wrote nothing (about 102 seconds; `git
status` clean afterwards). Its 22 steps own 421 committed files; the other 35 committed files
under `corpus/` and `docs/` are the 27 extracted texts, the five printed-volume excerpts in
`corpus/printed/` (rebuilt only from the network by `scripts/check_printed_sources.py`) and three
hand-written notes.

On 2026-12-01 the Knight's Tale course (`chaucer course --text knt`) passed `ruff check .`,
`ruff format --check .` and all 1312 tests (after merging main) with `PYTHONPATH=src python3 -m pytest -q` (Python
3.11). The 90 lessons cover all 2,250 lines once, in order, within Skeat's four parts, whose
boundaries (A 1355, 1881, 2483) were read from the part rubrics in the pinned Project Gutenberg
#22120 file (SHA-256 matched). `chaucer course` rewrote the General Prologue course byte for byte.
`chaucer build-site` wrote 380 files and its link check found 7,842 links on 287 pages and 0
problems. In headless Chromium over `file://`, at the iPhone 13 size and at 1100 px,
`corpus/course/knt/index.html`, `lesson-01.html`, `lesson-23.html`, `lesson-67.html` and
`lesson-90.html`, and the site's home, course and Knight's course pages made no network request,
raised no script error and did not scroll sideways; `lesson-01.html` printed to PDF.

On 2026-12-01 the composer for the tellers who have a surviving tale (issue #85) passed
`ruff check .`, `ruff format --check .` and all 1290 tests (after rebasing on main) with
`PYTHONPATH=src python3 -m pytest -q` locally on Python 3.11. All 101 missing slots under the
default plan composed; every line scanned and none copied a line of any of the 27 committed texts.
The committed sample `plowman.outbound-1` and `daily/2026-12-01` were regenerated (their lines are
unchanged; only the composition data's SHA-256 and the daily cycle length changed), and so was
`docs/STATUS.md`; `docs/RECONSTRUCTION_SCOREBOARD.md` was regenerated and did not change. The nine new analogues' editions were
recorded from the compiler's knowledge and not checked against the printed volumes; each says so
under `uncertain`.

On 2026-12-01 the printed-volume checks (issue #89) passed `ruff check .`, `ruff format --check .`
and the whole suite with `PYTHONPATH=src python3 -m pytest -q` on Python 3.11 (1247 tests, after merging main). The five volumes
were fetched at their pinned URLs (the three GITenberg files at the pinned commits, the two
Internet Archive OCR texts as listed) and their SHA-256 recorded;
`python scripts/check_printed_sources.py <folder>` found all 73 quotations on their stated lines,
rebuilt the five `corpus/printed/` excerpts byte for byte, and found the data files in agreement
with all 68 checks. `chaucer sources --check` passes on the committed data. `docs/STATUS.md`,
`corpus/canterbury_tale_orders.html`, `corpus/missing_tales_ledger.html` and `corpus/vocabulary/`
were regenerated. Not checked: the modern studies (Benson, Cooper, Manly and Rickert, Severs,
Loomis, Reames, Mooney), which are in copyright, and the public-domain volumes each kept check names
but that were not fetched in this pass (the Six-Text Print, *Originals and Analogues*, Petersen,
Langlois's *Rose* and others).

On 2026-12-01 release readiness (#90: `chaucer --version`, `CHANGELOG.md`, `docs/RELEASING.md`,
the `release-bundle` workflow) passed `ruff check .`, `ruff format --check .` and the full suite
with `PYTHONPATH=src python3 -m pytest -q` on Python 3.11.18 (1191 tests). `actionlint`
1.7.12 reported no problem in any workflow. `chaucer build-site` wrote 246 files (66,313,154
bytes) and its link check reported 246 files, 155 pages, 4321 links checked, 0 problems.
`python3 -m build` (hatchling 1.33.0) built `chaucer-0.1.0-py3-none-any.whl` and
`chaucer-0.1.0.tar.gz`; the wheel installed into a fresh virtual environment printed
`chaucer 0.1.0` and scanned a line. The workflow itself has not run yet; its first run on this
pull request is the check that it works in CI.

On 2026-12-01 the revised Knight's Yeoman full reconstruction (#84) passed `ruff check .`,
`ruff format --check .` and all 1185 tests locally on Python 3.13 with `PYTHONPATH=src pytest -q`.
`chaucer reconstruct-full` reports 220 of 220 lines scanning and 0 failing any criterion; the
folder was built twice and matched byte for byte. The Plowman's and the Carpenter's draft headers
and `validation.json` were regenerated for the new `full_tales.json` SHA-256 (nothing else in
those folders changed), and `docs/RECONSTRUCTION_SCOREBOARD.md` was regenerated (`docs/STATUS.md`
is unchanged). In headless Chromium at 390 px the Yeoman's `index.html` showed no horizontal
scroll, no script errors and no network requests.

On 2026-12-01 the stress criterion (`chaucer.stress`, the sixth `validate-passage` criterion)
passed `ruff check .`, `ruff format --check .` and all 1206 tests with
`PYTHONPATH=src python3 -m pytest -q` (Python 3.11). The corpus baseline was computed over the 25
Canterbury texts (17,190 pentameter lines, 14,500 aligned, 9,303 fit: 0.6416) and the hand-picked
lines in `tests/test_stress.py` (GP.1, GP.3, GP.105, GP.294, GP.405, GP.532, KnT.1322, KnT.2091)
fit the templates their standard scansions give. Regenerated with the project's commands: the
sample (`reconstruct-tale --pilgrim plowman`), the 2026-12-01 daily folder, the three full-tale
folders (`reconstruct-full --tale ...`, after the revised Yeoman's tale of #84; their
`failures.json` now list stress misfits only: 65, 68 and 56 lines), `docs/RECONSTRUCTION_SCOREBOARD.md` and `docs/STATUS.md`. The page and section numbers
of Davis, ten Brink and Halle and Keyser were not checked against the printed volumes and are
recorded as uncertain.

On 2026-12-01 the Hengwrt / Ellesmere collation passed `ruff check .`, `ruff format --check .`
and all 1135 tests locally on Python 3.11 (`pytest`). Both transcriptions were proofed against all
50 page images; the reader pages were regenerated (only `gp.html` and `index.html` changed, and
`gp-variants.html` is new). In headless Chromium at 390 px and 1100 px the variants page showed no
horizontal scroll and no script errors.

On 2026-12-01 the consistency suite passed `ruff check .`, `ruff format --check .` and all 1093
tests with `pytest -q` (Python 3.13); `chaucer consistency` reports no problem in any of its six
checks. The three Gutenberg files were fetched at the pinned GITenberg commits, their SHA-256
matched the recorded ones, and `scripts/extract_skeat_gp.py` (25 sections) and
`scripts/extract_skeat_minor.py` (`tc1`, `short`) reproduced every committed text's rows exactly.

On 2026-12-01 the graded General Prologue course (`chaucer course`) passed `ruff check .`,
`ruff format --check .` and all 1111 tests locally on Python 3.11. The 40 lessons cover all 860
lines once, in order. In headless Chromium over `file://`, `corpus/course/index.html`,
`lesson-01.html` and `lesson-12.html` made no network request, raised no script error and did not
scroll sideways at the iPhone 13 size, and `lesson-03.html` printed to PDF.

On 2026-12-01 the static site (`chaucer build-site`) passed `ruff check .`, `ruff format --check .`
and all 1063 tests locally on Python 3.11. The build wrote 244 files (about 66 MB) and its link
check found 4,187 links on 154 pages and 0 problems. In headless Chromium over `file://`, the home,
sources, variants, status, pronunciation, glossary, orders, reconstructions and file-list pages
and both reader indexes made no network request and raised no script error; at the iPhone 13 size
none scrolled sideways; a click on a word opened the word panel in `reader/gp.html` and in the new
`other/reader/tc1.html`.

On 2026-12-01 the reader's word panel passed `ruff check .`, `ruff format --check .` and all
1027 tests locally on Python 3.11 with `PYTHONPATH=src python3 -m pytest -q`; its pure function
ran under Node 22 on the committed General Prologue page's data. In headless Chromium, on an
emulated iPhone 13 a tap on GP.2 *droghte* showed the not-glossed note, its elided -e and its
other lines, and a tap on GP.1 *sote* its rhyme with *rote* (GP.2); at desktop width Tab, the
arrow keys, End and Enter opened GP.2 *rote* with its two senses, and Escape closed the panel and
kept the focus on the word; no horizontal scroll, no script errors and no network requests.

On 2026-12-01 the vocabulary study lists passed `ruff check .`, `ruff format --check .` and all
1002 tests locally on Python 3.11 with `PYTHONPATH=src pytest -q`. Every committed list agrees
with a fresh glossary build; in headless Chromium at phone width (390 px) `corpus/vocabulary/`
`index.html` and `knt.html` showed no horizontal scroll and no script errors.

On 2026-12-01 Fragments VI-X (Skeat's Groups C, B from B.1191, G, H and I) passed `ruff check .`,
`ruff format --check .` and all 907 tests locally on Python 3.11 with
`PYTHONPATH=src python3 -m pytest -q`. The upstream file was fetched at the pinned GITenberg commit
and its SHA-256 matched the recorded one; the extractor's output for the 13 earlier sections was
byte-identical before and after its changes, and every earlier report, triage file, report page
and practice sheet was regenerated unchanged. The 12 new texts' reports, triage, report pages and
practice sheets, the reader pages and index, the glossary, the rhyme index, the full-length
reconstruction's validation (its corpus baseline now covers all 25 texts) and `docs/STATUS.md`
were regenerated; `chaucer manifest --check` passes.

On 2026-12-01 the Plowman's and the Carpenter's full reconstructions passed `ruff check .`,
`ruff format --check .` and all 1015 tests locally on Python 3.11 with `pytest`. Each folder
was built twice and matched byte for byte. In headless Chromium at phone width (390 px), both
`index.html` pages showed no horizontal scroll and no script errors. `docs/STATUS.md` was
regenerated.

On 2026-12-01 the full-length reconstruction passed `ruff check .`, `ruff format --check .` and
all 768 tests locally on Python 3.11.18 with `PYTHONPATH=src python3 -m pytest -q`. In headless
Chromium at phone width (390 px), `corpus/reconstructions/full/2026-12-01/index.html` showed no
horizontal scroll and no script errors. `docs/STATUS.md` was regenerated.

On 2026-12-01 Fragments III-V (Skeat's Groups D, E and F) passed `ruff check .`,
`ruff format --check .` and all 750 tests locally on Python 3.11.18 with
`PYTHONPATH=src python3 -m pytest -q`. The upstream file was fetched at the pinned GITenberg commit
and its SHA-256 matched the recorded one; the extractor's output for the six earlier sections was
byte-identical before and after its changes, and every earlier report, triage file and report page
was regenerated unchanged. The reader index, glossary, rhyme index and `docs/STATUS.md` were
regenerated; `chaucer manifest --check` and `chaucer sources --check` (106 quotations, 0 problems)
pass.

On 2026-12-01 `chaucer status` and `docs/STATUS.md` passed `ruff check .`, `ruff format --check .`
and all 674 tests (after merging the rhyme index) locally on Python 3.11 with
`PYTHONPATH=src python3 -m pytest -q`; the
committed page equals a fresh render, and every committed report matches its text's checksum.

On 2026-12-01 the rhyme index passed `ruff check .`, `ruff format --check .` and all 664 tests
locally on Python 3.11.18 with `PYTHONPATH=src python3 -m pytest -q`. No other committed artefact
changed (the lexicon is unchanged). In headless Chromium at phone width (390 px) the rhyme page
showed no horizontal scroll and no script errors.

On 2026-12-01 the failure-cause classifier passed `ruff check .`, `ruff format --check .` and all
612 tests locally on Python 3.11.18 with `PYTHONPATH=src python3 -m pytest -q`, after all six
reports and report pages were regenerated (strict pass totals unchanged). In headless Chromium at
phone width the General Prologue report page showed its cause table and the valid badge on
GP.294 with no script errors.

On 2026-12-01 the sources-and-analogues data passed `ruff check .`, `ruff format --check .` and
all 650 tests (after merging the failure-cause classifier) locally on Python 3.11 with
`PYTHONPATH=src python3 -m pytest -q`; `chaucer sources
--check` found all 106 corpus quotations verbatim on their lines and no silent pilgrim named in
the links. The scholarly claims were compiled from the cited works' standard accounts and were not
re-checked against the printed volumes; that is recorded in each source's `uncertain` note.

On 2026-12-01 the tale-order filters passed `ruff check .`, `ruff format --check .` and all 546
tests locally on Python 3.11.18 with `PYTHONPATH=src python3 -m pytest -q`;
`scripts/check_tale_filters.py` found all 74 quotations in the pinned Skeat file (SHA-256
matching the manifest) and the corpus.

On 2026-12-01 the Reeve's, Cook's and Man of Law's corpora and stanza handling passed
`ruff check .`, `ruff format --check .` and all 513 tests locally on Python 3.11.18 with
`PYTHONPATH=src python3 -m pytest -q`. The upstream file's SHA-256 matched the manifest; the
three new extractions equal the committed verse rows, and the `gp`, `knt` and `mil` extractions
still reproduce theirs unchanged. Every report, triage file, report page and reader page was
regenerated (the General Prologue, Knight's and Miller's verdicts and totals are unchanged).

On 2026-12-01 the General Prologue lexicon pass (twelve entries, 652 -> 674 lines) passed
`ruff check .`, `ruff format --check .` and all 439 tests locally on Python 3.11.18 with
`PYTHONPATH=src python3 -m pytest -q`, after every committed report, triage file, report page and
both reconstruction samples (`plowman.outbound-1`, `daily/2026-12-01`) were regenerated. The Skeat quotations in the lexicon comments were read
from the pinned volumes 4 and 5 (SHA-256 matching the checksums in `variants.json`).

On 2026-12-01 the Knight's Tale and Miller's Prologue and Tale corpora passed `ruff check .`,
`ruff format --check .` and all 294 tests locally on Python 3.11 with
`PYTHONPATH=src python3 -m pytest -q`. Both extractions reproduce the committed verse rows from
`22120-8.txt` (SHA-256 `2506000b…0db`), and re-running the General Prologue extraction gives the
committed rows unchanged.

On 2026-11-30 the `ever` entry passed lint, formatting and tests on Python 3.11, 3.12
and 3.13 in [CI run 46446020793](https://github.com/4444J99/chaucer/actions/runs/46446020793).
On 2026-12-01 the reconstruction pipeline with its second step (`reconstruct-tale`) passed both
Ruff checks and all 428 tests locally on Python 3.11.18 with `PYTHONPATH=src python3 -m pytest -q`.
On 2026-12-01 the read-aloud reader passed both Ruff checks and all 462 tests locally on Python
3.11.18. Its JavaScript player matched the Python renderer under Node 22, and in headless Chromium
the GP page played line GP.1 with no script errors and no network requests.
On 2026-12-01 the parallel literal modern gloss line on the read-aloud reader (all 25 texts,
1,170 of 17,397 lines glossed, 16,227 omitted for uncertain words, offline toggle, coverage
tables and explicit non-translation notice) passed `ruff check .`, `ruff format --check .` and
all 911 tests locally with `PYTHONPATH=src python3 -m pytest -q`.
On 2026-12-01 the glossary passed both Ruff checks and all 533 tests locally on Python 3.11.18.
In headless Chromium at phone width, hovering over GP.1 *Whan* showed its gloss and tapping
GP.2 *droghte* showed the needs-verification bar, with no script errors.

On 2026-12-01 the variants apparatus and passage validation passed both Ruff checks and all 312
tests locally on Python 3.11.18. The rebuild script reproduced `variants.json` byte for byte from
Skeat's volumes 4 and 5 (SHA-256 matching the recorded checksums); the Riverside page could not be
re-fetched that day, so the Riverside lines were checked only for internal consistency.

On 2026-12-01 the daily run (`reconstruct --daily`) passed both Ruff checks and all 439 tests
locally with `PYTHONPATH=src python3 -m pytest -q`. The scheduled workflow itself has not run yet:
it runs only from the default branch, so its first pull request is the check that it works.

On 2026-12-02 the site accessibility check (#109) passed both Ruff checks, `ruff format --check`,
the full suite (1497 tests) with `PYTHONPATH=src python3 -m pytest -q` on Python 3.11,
`PYTHONPATH=src python3 -m chaucer regenerate --check` (0 files differing) and
`chaucer build-site` (0 problems over 7,807 links). `chaucer.site.check` now reports, per page:
missing or empty `<html lang>` (Middle English passages marked `lang="enm"`), missing `<title>`,
duplicate `id`, `img` without `alt`, form controls and buttons without an accessible name, skipped
heading levels, links without text, and interactive elements that are not focusable; each counts a
named problem toward the `0 problems` total the release checklist requires. Every committed page
passes, fixes went in the reader and course renderers, and `tests/test_site.py` covers each rule
with a page that breaks it and a page that passes. It is not a full WCAG audit: contrast is not
measured.

On 2026-12-14 the fifth General Prologue lexicon pass (*deliver*, *iustyce*, *iulian*, *coverchiefs*,
*iuris*, backed by Skeat's pinned vol. V Notes, SHA-256 `2469b508…bab`: GP 699 -> 704 of 860; ClT
931 -> 932 of 1,120; 0 broken, 0 new rhyme conflicts) regenerated all committed artefacts via
`PYTHONPATH=src python3 -m chaucer regenerate` and passed `ruff check .`, `ruff format --check .`,
and all 1,994 tests via `PYTHONPATH=src python3 -m pytest -q` (including `tests/test_regenerate.py`
and `tests/test_lexicon_gp_pass5.py`).

On 2026-12-17 the reading at GP.281 was checked against Skeat, vol. VI, §112, and
the committed artefacts were rebuilt with `PYTHONPATH=src python3 -m chaucer regenerate`.
The verification commands were `ruff check .`, `ruff format --check .`, and
`PYTHONPATH=src python3.11 -m pytest -q`.

Later the same day, on main after #271, playback was made to drop the slurred vowel
of *so* (`tests/test_slurring.py`). The commands were `PYTHONPATH=src python3 -m chaucer
regenerate`, then `regenerate --check`, `ruff check .`, `ruff format --check .` and pytest
on the affected test files only.

On 2026-12-26 the reading at GP.764 (*I ne saugh this yeer so mery a companye*) was checked
against Skeat's pinned volumes 4, 5 and 6 (`skeat-1900-vol4`, `skeat-1900-vol5`,
`skeat-1894-vol6`, SHA-256 verified): vol. V note to A.764 and vol. VI §115 (*I n' saugh*),
paired with vol. VI §67 rule 2 (light *-y* slurred before a vowel in *mery a*). Direct witness
substitutions (*I saugh nat* in Ellesmere, *I seigh noght* in Hengwrt) were also checked and
fail at 13 syllables. All committed artefacts were regenerated via `PYTHONPATH=src python3 -m
chaucer regenerate` (GP 714 -> 715 of 860, stress fit 553/769 -> 554/770, feminine rhyme
preserved, zero regressions across all 27 texts) and verified locally with `ruff check .`,
`ruff format --check .`, and targeted `pytest` suites (415 passed across `test_line_readings`,
`test_failures`, `test_metrics`, `test_stress`, `test_collation`, `test_status`, `test_manifest`,
`test_release`, `test_group_a_corpora` plus 117 passed across `test_course`, `test_pronunciation`,
`test_consistency`).

On 2026-12-27 the reading at GP.406 (*With many a tempest hadde his berd been shake.*) was checked
against Skeat's pinned volumes 4 and 6 (`skeat-1900-vol4` line 1908, `skeat-1894-vol6` General
Introduction §67 rule 2 pp. lxiii–lxiv, SHA-256 verified), which explicitly cites slurred *many*
at A.406 before the vowel *a*. Both Ellesmere and Hengwrt agree word-for-word at GP.406, and
*many a* remains dissyllabic in GP.60 and all other lines. All committed artefacts were
regenerated via `PYTHONPATH=src python3 -m chaucer regenerate` (GP 715 -> 716 of 860, GP stress
fit 554/770 -> 555/771, 25-text stress aligned 14,933 -> 14,934 and fit 9,954 -> 9,955, feminine
rhyme `undertake` / `shake` preserved, zero regressions across all 27 texts) and verified locally
with `ruff check .`, `ruff format --check .`, and targeted `pytest` suites (326 passed across
`test_line_readings`, `test_failures`, `test_metrics`, `test_stress`, `test_collation`,
`test_status`, `test_manifest`, `test_release`, `test_readme`, `test_slurring`,
`test_scansion_gp`; 136 passed in `test_course`, `test_pronunciation`, `test_consistency`
filtered to GP; 33 passed in `test_group_a_corpora` filtered to GP/pass-rates/parts).

On 2026-12-27 a sixth General Prologue lexicon pass entered Skeat's consonantal I-for-J forms
*iuge* (`ˈdʒyː.dʒə`, pinned `skeat-1894-vol6` Glossarial Index p. 138 lines 27581–27591 `Iuge
(Jyjə)`) and *iame* (`ˈdʒaː.mə`, pinned `skeat-1900-vol5` note to A.466 and `skeat-1894-vol6`
Index of Proper Names lines 65172–65176, all three volumes SHA-256 verified) with full IPA.
All committed artefacts were regenerated via `PYTHONPATH=src python3 -m chaucer regenerate`
(GP 716 -> 718 of 860, 25-text Tales 13,345 -> 13,367 of 17,397 plus `ABC.134` = 23 mended lines
across 11 texts, GP stress fit 555/771 -> 556/772, 25-text stress aligned 14,934 -> 14,953 and
fit 9,955 -> 9,976, `Iuge` / `refuge` at KnT.1719–1720 resolved from `no_ipa_rhyme` to feminine
`ydʒə`, all four *Iame* feminine rhymes preserved, 7 `final_e_vs_metre` conflicts resolved, 0 new
`rhyme_vs_vowel_rules` conflicts, collation `metre_differs` unchanged at 25, zero regressions across
all 27 texts) and verified locally with `ruff check .`, `ruff format --check .`, and targeted
`pytest` suites.

On 2026-12-28 a seventh General Prologue lexicon pass entered six Skeat-evidenced forms with full
IPA: Anglo-Norman `ie` = close `ee` (`eː`) in *meschief* (`mɛs.ˈtʃeːf`) and *grief* (`greːf`,
pinned `skeat-1894-vol6` General Introduction §22 p. xxviii lines 1275–1276, Glossarial Index lines
31652–31658, 32028–32030, 5985–5988, 23974, and `skeat-1900-vol5` note to A.493); long `aa` before
`s` in *laas* (`laːs`) and *paas* (`paːs`, pinned `skeat-1894-vol6` §22 p. xxvi lines 1146–1147,
Glossarial Index lines 28475–28479 and 35237–35240, `skeat-1900-vol5` note to A.392, matching
*caas*); and GP.560 *ianglere* (`ˈdʒaŋ.glɛ.rə`, `skeat-1894-vol6` p. 137 lines 27359–27369
`Ianglere (Janglerə)`) with *goliardeys* (`gɔl.jar.ˈdɛis`, `skeat-1894-vol6` §113 p. xciv lines
4735–4743, Glossarial Index lines 23576–23577, `skeat-1900-vol5` note to A.560, Hengwrt
`Golyardeys`). All committed artefacts were regenerated via `PYTHONPATH=src python3 -m chaucer
regenerate` (GP 718 -> 720 of 860 at GP.493 and GP.560, 25-text Tales 13,367 -> 13,380 of 17,397
= 13 mended lines across 10 texts, 0 broken across all 27 texts; 5 `no_ipa_rhyme` pairs resolved
to masculine rhyme: 4 `grief`/`meschief` -> `ef` and `laas`/`paas` -> `as`; 2
`rhyme_vs_vowel_rules` conflicts resolved at WBP.247–248 `preef`/`meschief`, 710 -> 708; GP
collation `metre_differs` 25 -> 26 as Ellesmere GP.560 now scans 10 syllables against Hengwrt's
9 without `and`; 25-text stress aligned 14,953 -> 14,966 and fit 9,976 -> 9,986) and verified
locally with `chaucer consistency`, `ruff check .`, `ruff format --check .`, and targeted `pytest`
suites.

The eighth General Prologue pass (GP 720 -> 722 of 860; collation `metre_differs` 26 -> 28;
GP stress fit 557 -> 558 of 775) enters two readings, each from a pinned
Skeat passage (SHA-256 as in `printed_checks.json`). GP.148: the lexicon entry `she` is slurred
before "if" (`skeat-1900-vol5` note to A.148: "The syllable _she_ is here very light; _she if
oon_ constitutes the third foot in the line"); no other line of the 27 texts has "she if". GP.240:
*tavernes* is read `ˈtav.ərnz` in that line only (`skeat-1894-vol6` §67 rule 3, p. lxiv: "the second
e is dropped in tavernes (tavernz), when the accent is on the first syllable"); a global entry would
also clip the line-end *tavernes* of PardT.465, where §67 rule 1 keeps -es. Left deferred, with no
new evidence: the medial-pause lines Skeat names in §116 (A.84, 130, 184, 198, 224, 343, 491; the
validator has no rule for the redundant syllable), `everich` (GP.241), `semely` (GP.136, where Skeat
cites the medial e of A.136 but nothing on the slurred -y), and `havenes` (§67 rule 3 gives
`haavnez`, but GP.407 still fails on *alle* and clipped *were*, so no line is mended).

The ninth General Prologue lexicon pass (GP 722 -> 726 of 860 at GP.425, GP.426, GP.433, and
GP.805; 25-text Tales 13,382 -> 13,392 of 17,397; 0 broken across all 27 texts) enters six
Skeat-evidenced full-IPA forms (`skeat-1894-vol6`, SHA-256 `5c7115aba307`): *iugement*
(`dʒyː.dʒə.ˈmɛnt`) and *iugements* (`dʒyː.dʒə.ˈmɛnts`, Glossarial Index p. 138, lines 27594–27604:
`Iugement (Jyjəment) ... A 778, 805, 818 ... Iugements, pl. decisions, E 439`; supersedes pass 5's
count-only omission), *iustyse* (`dʒyːs.ˈtiː.zə`, Glossarial Index p. 139, lines 27652–27662:
`Iustyse (Jystiizə)` with voiced `z`; supersedes the count-only SN/Sq omission), *apothecaries*
(`a.pɔ.ðɛ.ˈkaːr.jəs`, Glossarial Index lines 7032–7034, A.425) and *letuaries* (`lɛ.tʊ.ˈaːr.jəs`,
Glossarial Index lines 29297–29302, A.426), and *damascien* (`da.mas.ˈjɛn`, Index of Proper Names
lines 64485–64487, A.433), the last three under Skeat §113 (p. xciv, lines 4735–4743, prevocalic
*i*-glide). Across the 25 Tales texts: `rhyme_index` feminine rhymes 4,286 -> 4,289 and
`no_ipa_rhyme` 709 -> 706 (`lexicon_check` agrees 21 -> 22); `final_e_vs_metre` conflicts
2,587 -> 2,586 with 0 new `rhyme_vs_vowel_rules` conflicts (708); Tales IPA coverage
16,140 -> 16,141 / 19,337 (83.47%); GP collation `metre_differs` 28 -> 29 (Ellesmere GP.426 now
scans 11 against Hengwrt's 12 with extra `his`); 25-text stress aligned 14,966 -> 14,972 and fit
9,987 -> 9,993 (GP 559 of 778, 0.7185).

## Owner decisions open

- **LICENSE**: not chosen. No license file is shipped and `pyproject.toml` declares
  "Proprietary - owner decision pending"; until the owner picks one, all rights are reserved.
- Whether the repository stays private.
