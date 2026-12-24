# CLAUDE.md

Instructions for anyone, person or agent, working in this repository. Read README.md as well:
it describes every component and its data; this file says how to work on them.

## Scope

Middle English scansion, transcription and reading of Chaucer's Canterbury Tales (with Troilus
and Criseyde Book I and fifteen short poems): the corpus extracted from Skeat's and Furnivall's
printed editions, the final -e scansion validator, glossary, rhyme index, pronunciation, reader,
tale orders, variants and collation, sources and analogues, labelled machine reconstructions of
the tales Chaucer planned and did not write, and the static site that gathers them.

It is **not** the owner's handwriting and script-learning project (`4444J99/hand-script`) and
**not** vers.forms, the owner's poetry studio (`4444J99/journal-handwritten-web`,
`4444J99/versforms`). Work for those does not belong here.

## The gate

Every change passes, locally, before it is pushed:

```sh
ruff check . && ruff format --check . && PYTHONPATH=src python3 -m pytest -q
```

CI (`.github/workflows/ci.yml`) runs the same on Python 3.11, 3.12 and 3.13; the
`release-bundle` workflow also builds the wheel and the site and fails on any link-check problem.
Never skip, disable or loosen a test to get green.

## Regenerate the committed artefacts

Most of `corpus/` and two pages in `docs/` are generated, and each has a test that fails when the
committed file differs from a fresh render. After any change to the corpus, the lexicon, a data
file in `src/chaucer/data/` or a renderer, run:

```sh
chaucer regenerate            # rebuild every artefact in dependency order; write what changed
chaucer regenerate --check    # write nothing; list what differs and exit 1 if anything does
chaucer regenerate --list     # print the table below
```

(`PYTHONPATH=src python3 -m chaucer regenerate` without an install.) The command builds everything
in a scratch copy of `corpus/`, `docs/` and `src/`, runs the steps below in order, and only then
writes the files that changed into the repository and deletes stale files in the directories it
owns; if any step fails, nothing is written. On the committed tree it takes about 100 seconds and
changes nothing. Commit what it writes in the same pull request as the change that caused it.

When integrating pull requests that conflict only in generated files, resolve the conflict in the
sources, then run `chaucer regenerate` and commit the result rather than hand-merging artefacts.

Every committed file under `corpus/` and `docs/` is either a source (the extracted texts
`corpus/chaucer_*_skeat.txt`, the printed-volume excerpts `corpus/printed/*.txt`, which
`scripts/check_printed_sources.py --write` rebuilds from the pinned volumes over the network, and the
hand-written `docs/metrical-profile-methods.md`,
`docs/validation-methods.md`, `docs/RELEASING.md`) or one of the artefacts below;
`tests/test_regenerate.py` fails on a committed file that is neither, and on a file a test reads
that is not regenerated. A new artefact needs a step in `chaucer.regenerate.steps` (and this table
pasted again from `chaucer regenerate --list`, which a test checks).

| # | Artefact | Written to | Rebuilt by | Compared by |
|---|----------|------------|------------|-------------|
| 1 | Scansion reports (27 texts) | `corpus/<stem>.report.json` for each of the 27 texts | `chaucer ingest-corpus corpus/<stem>.txt -o corpus/<stem>.report.json` | `tests/test_group_a_corpora.py::test_committed_report_is_current_and_carries_the_sha256`<br>`tests/test_troilus_short.py::test_committed_reports_match_a_fresh_ingest` |
| 2 | Lexicon triage (25 Tales texts) | `corpus/<stem>.triage.json` for each of the 25 Tales texts | `chaucer triage-corpus corpus/<stem>.txt -o corpus/<stem>.triage.json` | `tests/test_group_a_corpora.py::test_committed_triage_is_current` |
| 3 | Report pages (25 Tales texts) | `corpus/<stem>.report.html` for each of the 25 Tales texts | `chaucer render-report corpus/<stem>.report.json -o corpus/<stem>.report.html` | `tests/test_group_a_corpora.py::test_committed_report_page_is_current` |
| 4 | Practice sheets (25 Tales texts, first 12 lines) | `corpus/<stem>.practice.html` for each of the 25 Tales texts | `chaucer practice-sheet corpus/<stem>.txt -o corpus/<stem>.practice.html` | `tests/test_group_a_corpora.py::test_committed_practice_sheet_is_current` |
| 5 | Hengwrt / Ellesmere collation | `corpus/collation/` | `chaucer collate --format json -o corpus/collation/gp_hengwrt_ellesmere.json; chaucer collate -o corpus/collation/gp_hengwrt_ellesmere.txt` | `tests/test_collation.py::test_output_is_deterministic_and_committed` |
| 6 | Rhyme index (Tales; Troilus and the short poems) | `corpus/rhyme/`<br>`corpus/other/rhyme/` | `chaucer rhyme-index -o corpus/rhyme; chaucer rhyme-index corpus/chaucer_tc1_skeat.txt corpus/chaucer_short_skeat.txt -o corpus/other/rhyme` | `tests/test_rhyme.py::test_committed_files_equal_a_fresh_build`<br>`tests/test_troilus_short.py::test_committed_rhyme_index_and_glossary_match_a_fresh_build` |
| 7 | Glossary (Tales; Troilus and the short poems) | `corpus/glossary/glossary.json`, `corpus/glossary/<text>.html`<br>`corpus/other/glossary/` | `chaucer glossary -o corpus/glossary; chaucer glossary corpus/chaucer_tc1_skeat.txt corpus/chaucer_short_skeat.txt -o corpus/other/glossary` | `tests/test_glossary.py::test_committed_glossary_files_match_a_fresh_build`<br>`tests/test_troilus_short.py::test_committed_rhyme_index_and_glossary_match_a_fresh_build` |
| 8 | Unglossed prose forms | `corpus/glossary/unglossed.json` | `chaucer consistency --write-unglossed` | `tests/test_consistency.py::test_unglossed_list_is_committed_current_and_only_prose` |
| 9 | Reader pages (with the General Prologue variants view) | `corpus/reader/` | `chaucer read-aloud corpus/chaucer_{gp,knt,...,pars}_skeat.txt -o corpus/reader` | `tests/test_reader.py::test_committed_pages_match_a_fresh_build`<br>`tests/test_collation.py::test_committed_variants_page_matches_a_fresh_build` |
| 10 | Pronunciation (IPA) | `corpus/ipa/` | `chaucer pronounce` | `tests/test_pronunciation.py::test_committed_files_match_a_fresh_build` |
| 11 | Pronunciation (IPA) for Troilus and the short poems | `corpus/other/ipa/` | `chaucer pronounce corpus/chaucer_tc1_skeat.txt corpus/chaucer_short_skeat.txt -o corpus/other/ipa` | `tests/test_troilus_short.py::test_committed_ipa_files_match_a_fresh_build` |
| 12 | Vocabulary study lists | `corpus/vocabulary/` | `chaucer vocabulary` | `tests/test_vocabulary.py::test_committed_files_match_a_fresh_build` |
| 13 | Vocabulary study lists for Troilus and the short poems (after the Tales) | `corpus/other/vocabulary/` | `chaucer vocabulary corpus/chaucer_tc1_skeat.txt corpus/chaucer_short_skeat.txt -o corpus/other/vocabulary` | `tests/test_troilus_short.py::test_committed_vocabulary_files_match_a_fresh_build` |
| 14 | Metrical profile | `corpus/metre/` | `chaucer metrical-profile` | `tests/test_metrics.py::test_committed_files_equal_a_fresh_build` |
| 15 | Metrical profile by form | `corpus/forms/` | `chaucer compare-forms` | `tests/test_troilus_short.py::test_committed_forms_files_match_a_fresh_build` |
| 16 | Reading courses (General Prologue; Knight's Tale; Miller's, Reeve's and Cook's Prologues and Tales) | `corpus/course/` | `chaucer course; chaucer course --text knt; chaucer course --text mil; chaucer course --text rv; chaucer course --text ck` | `tests/test_course.py::test_committed_course_matches_a_fresh_build`<br>`tests/test_course.py::test_knt_committed_course_matches_a_fresh_build`<br>`tests/test_course.py::test_mil_committed_course_matches_a_fresh_build`<br>`tests/test_course.py::test_rv_committed_course_matches_a_fresh_build`<br>`tests/test_course.py::test_ck_committed_course_matches_a_fresh_build` |
| 17 | Tale-order comparison and filters pages | `corpus/canterbury_tale_orders.html`<br>`corpus/tale_order_filters.html` | `chaucer compare-orders --format html -o corpus/canterbury_tale_orders.html; chaucer tale-order --format html -o corpus/tale_order_filters.html` | `tests/test_orders.py::test_html_is_self_contained_escaped_and_committed_page_matches`<br>`tests/test_order_filters.py::test_html_is_self_contained_and_committed_page_matches` |
| 18 | Apparatus pages (GP.49, GP.60, GP.179 and GP.252b/c) | `corpus/chaucer_apparatus_gp252.html`<br>`corpus/chaucer_apparatus_gp-60-aryve-armee.html`<br>`corpus/chaucer_apparatus_gp-49-as-in-hethenesse.html`<br>`corpus/chaucer_apparatus_gp-179-cloisterlees-recchelees.html` | `chaucer apparatus --entry gp-252b-c-friar-ferme --format html -o corpus/chaucer_apparatus_gp252.html; chaucer apparatus --entry gp-60-aryve-armee --format html -o corpus/chaucer_apparatus_gp-60-aryve-armee.html; chaucer apparatus --entry gp-49-as-in-hethenesse --format html -o corpus/chaucer_apparatus_gp-49-as-in-hethenesse.html; chaucer apparatus --entry gp-179-cloisterlees-recchelees --format html -o corpus/chaucer_apparatus_gp-179-cloisterlees-recchelees.html` | `tests/test_apparatus.py::test_committed_page_matches_fresh_render`<br>`tests/test_apparatus.py::test_gp179_entry_matches_the_corpus_the_variants_unit_and_the_transcriptions` |
| 19 | Missing-tales ledger | `corpus/missing_tales_ledger.html` | `chaucer reconstruct-plan --format html -o corpus/missing_tales_ledger.html` | `tests/test_reconstruct.py::test_committed_page_matches_fresh_render` |
| 20 | Reconstruction sample (Plowman, outbound slot) | `corpus/reconstructions/plowman.outbound-1.txt`<br>`corpus/reconstructions/plowman.outbound-1.json` | `historical replay of the committed Plowman sample` | `tests/test_compose.py::test_the_draft_is_deterministic_and_the_committed_sample_matches` |
| 21 | Daily reconstruction folders (each committed date) | `corpus/reconstructions/daily/` | `historical replay of committed dates; chaucer reconstruct --daily --date <YYYY-MM-DD> for new dates` | `tests/test_daily.py::test_committed_sample_folder_equals_a_fresh_run` |
| 22 | Full-length reconstructions (each tale in full_tales.json) | `corpus/reconstructions/full/` | `chaucer reconstruct-full --tale <tale id>` | `tests/test_fulltale.py::test_committed_folder_equals_a_fresh_build`<br>`tests/test_fulltale.py::test_new_tale_folder_equals_a_fresh_build` |
| 23 | Reconstruction scoreboard | `docs/RECONSTRUCTION_SCOREBOARD.md` | `chaucer scoreboard -o docs/RECONSTRUCTION_SCOREBOARD.md` | `tests/test_scoreboard.py::test_committed_page_equals_a_fresh_render` |
| 24 | Project status page | `docs/STATUS.md` | `chaucer status -o docs/STATUS.md` | `tests/test_status.py::test_committed_page_matches_a_fresh_render` |

The `site/` directory and `dist/` are built, never committed (`chaucer build-site`,
`python3 -m build`; see `docs/RELEASING.md`).

## Machine reconstructions are labelled

- Every reconstructed line is a **modern machine reconstruction**: never Chaucer's text, never the
  owner's writing. Files begin with `# label: machine reconstruction`, say "not by Geoffrey
  Chaucer" and "not the project owner's writing", name their generator (never Chaucer, never a
  placeholder) and date, and have no `author` line anywhere. Pages and reports quote them under
  `[machine reconstruction]` or `[modern machine reconstruction]`.
- `chaucer check-reconstruction` is the gate for any reconstruction file: it refuses an unlabelled
  or unsourced file and one that copies a corpus line verbatim. Do not weaken it.
- Nothing is attributed to Chaucer or to the owner that they did not write.

## Citations and `uncertain`

- Every scholarly claim (a tale order, a source or analogue, a variant reading, a gloss, a rule of
  pronunciation or metre) cites its source: edition, manuscript, page or line as the data format
  asks.
- What was not checked against a printed volume is recorded in the entry's `uncertain` list (or
  the module's `UNCERTAIN` note) and reported as uncertain. Never guess a page number, a date or a
  reading; leave it out and say so.
- Glossary entries carry a gloss only where the compiler was sure; other forms are listed as
  needing verification, not glossed.

## Determinism

The same input gives the same bytes: no timestamps, no random order, no absolute paths, no
network access in any generated file. Dates in reconstructions come from the schedule or an
explicit `--date`, never from the clock, when the file is committed. The tests compare every
committed artefact with a fresh render, so any nondeterminism shows up as a failing test.

## Decisions workers never make

These are the owner's (README.md, "Owner decisions open"; `docs/RELEASING.md`):

- the **license**: do not add a `LICENSE` file or change `license` in `pyproject.toml`;
- whether the repository stays **private**;
- **publishing**: nothing is published to PyPI, Pages, a GitHub release or anywhere else, and no
  workflow gets write permission to do so; tags are made only as `docs/RELEASING.md` says;
- merging the daily reconstruction pull requests (a person reviews each one).

## Conventions

- Stay inside the issue you were given; record what you ran as a dated entry in README.md,
  "Verification status".
- Full implementations only: no stubs, no TODOs, no placeholder data, tests for everything added.
- Add a line to the top section of `CHANGELOG.md` for anything a user of the package or the site
  can see (the rule is in README.md, "Changelog").
