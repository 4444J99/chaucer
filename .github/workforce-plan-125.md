# Workforce queue prepared for issue #125

This is the durable copy of the issue bodies prepared for filing from issue #125. The
eight entries below were checked against every open issue and the titles of the last 60 merged
pull requests on 2026-12-02. Each heading is the exact title to file and each entry is the exact
body; all eight must be filed with the `workforce` label before #125 is closed.

## `[workforce] Glossary: cite the remaining pre-existing seed glosses`

### What to build

Check the 659 seed glosses that still have no printed citation against the already pinned Skeat
Glossarial Index and Index of Proper Names. Add a source locator only when the printed entry
supports the existing sense; split homographs where the corpus requires distinct senses, and
leave a form explicitly unsettled rather than guessing. Extend the printed-source checker and
tests so every new locator and quotation is reproducible.

### Why

`docs/STATUS.md` says: “659 seed glosses compiled before the pinned glossary cite no printed
source.” The reader already exposes these glosses, so finishing their provenance is release work,
not a request to translate new text.

### Done when

- Every currently uncited seed gloss is either cited to the pinned volume or recorded as checked
  and unsettled without a gloss.
- Homographs retain sense-specific entries and render correctly in the glossary, reader,
  vocabulary lists, and courses.
- `scripts/check_printed_sources.py` verifies every added citation against a checksummed download.
- Generated glossary, reader, vocabulary, course, status, and site artefacts are regenerated.
- Tests cover a cited form, an unsettled form, and a homograph.

### Rules and gate

Do not infer a gloss or locator; preserve `uncertain` when the printed evidence does not settle
the sense. Follow `CLAUDE.md`, including deterministic generation and the generated-artefact
rules. Run:

```sh
ruff check . && ruff format --check . && PYTHONPATH=src python3 -m pytest -q && PYTHONPATH=src python3 -m chaucer regenerate --check
```

Also run `python3 scripts/check_printed_sources.py DIR` with the pinned volumes in `DIR`.

## `[workforce] Wife of Bath lexicon pass: work through the highest-impact triage entries`

### What to build

Work through the Wife of Bath text's ranked triage list and add only high-confidence scansion
lexicon entries supported by Skeat's pinned text, notes, and glossary. Check every candidate over
all 27 texts, document rejected candidates so a later pass does not repeat them, and regenerate
every dependent artefact.

### Why

`docs/STATUS.md` reports 856 of 1,264 Wife of Bath verse lines passing (67.72%). The Franklin is
lower at 640 of 952 (67.23%), but has just had the lexicon pass recorded in README; the Wife is
therefore the next low-passing text that has not had that pass. The project describes triage as
the mechanism for choosing “the next lexicon entries.”

### Done when

- The highest-impact Wife of Bath candidates have a recorded accept/reject decision and evidence.
- Every accepted entry improves at least one failing line and breaks no line that currently passes
  in any committed text.
- Unit tests pin the entry's syllable behavior and regression-check every affected corpus line.
- Reports, triage, reader, IPA, metre, forms, courses, status, reconstructions, and other owned
  outputs changed by the lexicon are regenerated.
- README records before/after pass totals and exactly which pinned sources were checked.

### Rules and gate

Never add an entry merely to raise a score, and never guess a historical pronunciation. Follow
the citation, uncertainty, and regeneration rules in `CLAUDE.md`. Run:

```sh
ruff check . && ruff format --check . && PYTHONPATH=src python3 -m pytest -q && PYTHONPATH=src python3 -m chaucer regenerate --check
```

## `[workforce] Course: continue the graded reading path through the Miller`

### What to build

Extend `chaucer course` with a `--text mil` course over the Miller's Prologue and Tale. Partition
the text at its real section boundary, cover every line once and in order, and generate the same
offline lesson material, review prompts, pronunciation questions, glossary support, navigation,
JSON, and printable behavior as the General Prologue and Knight courses. Link it from the static
site and existing course indexes.

### Why

README says the Knight's Tale “follows the General Prologue in every recorded order”; that course
is now complete, so the learner's continuous Ellesmere-order path needs its next text rather than
a disconnected feature.

### Done when

- `chaucer course --text mil` deterministically writes a complete course with no duplicated or
  omitted corpus line and respects the prologue/tale boundary.
- Lesson sizing and cumulative review follow the existing progression rules.
- The course works from `file://`, links into glossary/reader material, and is present in the site.
- Tests cover boundaries, full ordered coverage, deterministic committed output, navigation, and
  invalid text keys.
- The generated course, site-facing indexes, status, README, and changelog are current.

### Rules and gate

Do not modernize or translate the text; use only existing corpus, gloss, and pronunciation data.
Keep output deterministic and accessible under the site check. Run:

```sh
ruff check . && ruff format --check . && PYTHONPATH=src python3 -m pytest -q && PYTHONPATH=src python3 -m chaucer regenerate --check && PYTHONPATH=src python3 -m chaucer build-site
```

The site command must end with `0 problems`.

## `[workforce] Reader: show both pronunciations when final-e is metrically unresolved`

### What to build

Expand the existing parenthesized-schwa notation for a line whose final-e cannot be decided by
metre or rhyme into explicit, playable pronunciation alternatives. Carry the alternatives through
the pronunciation JSON/HTML, reader display, phoneme key, and deterministic synthesiser controls;
label why the choice is unresolved and never silently select one reading.

### Why

README reports 2,764 Tales lines “have a final-e left open by the metre.” The current IPA already
marks an undecided final -e as `(ə)` (for example GP.35 `ˈhaː.v(ə)`), but its audio control does
not expose the two readings separately. The owner's “read aloud in the original” ask is better
served by playable, honest alternatives than by silently choosing whether to sound the schwa.

### Done when

- The pronunciation model can return one reading or a bounded set of alternatives with the exact
  unresolved decisions that distinguish them.
- Reader and pronunciation pages visibly label alternatives and let keyboard, touch, and mouse
  users play either reading offline.
- Existing single-reading output remains byte-for-byte stable where no ambiguity exists.
- Coverage reports distinguish resolved single readings, alternative readings, and true errors.
- Tests cover medial and line-final ambiguity, multiple ambiguous tokens without combinatorial
  explosion, rendering, playback data, accessibility, and deterministic generation.

### Rules and gate

Do not claim an alternative is Chaucer's pronunciation and do not hide uncertainty. Preserve the
fixed-rule, offline, no-network behavior. Run:

```sh
ruff check . && ruff format --check . && PYTHONPATH=src python3 -m pytest -q && PYTHONPATH=src python3 -m chaucer regenerate --check && PYTHONPATH=src python3 -m chaucer build-site
```

The site command must end with `0 problems`.

## `[workforce] Site: offline search across texts, glosses, and learning pages`

### What to build

Add a deterministic, compact search index to `chaucer build-site` and an accessible search page
that works from `file://` without a server or network. Search corpus references and normalized
word forms, glossary headwords and glosses, and page titles; results must identify their kind and
link to the exact reader line, glossary entry, course, or project page.

### Why

README describes a site that gathers hundreds of reader, glossary, rhyme, profile, course, and
variant pages into one offline tree. A learner cannot currently locate a form or line across that
tree without already knowing which subsystem contains it.

### Done when

- The index is generated from repository data in stable order with no absolute paths or timestamps.
- Search handles case, Middle English punctuation, reference lookup, and exact normalized forms;
  it clearly separates gloss text from source text.
- The page is keyboard usable, has an accessible label and status announcements, works on phone
  widths, and performs no network request.
- Tests exercise indexing, ranking/tie order, escaping, missing queries, exact deep links, and the
  site's accessibility/link checks.
- README and changelog document search and the built site reports `0 problems`.

### Rules and gate

Do not add a hosted service or third-party runtime dependency. Do not conflate a modern gloss with
corpus text. Follow the deterministic and accessibility rules in `CLAUDE.md`. Run:

```sh
ruff check . && ruff format --check . && PYTHONPATH=src python3 -m pytest -q && PYTHONPATH=src python3 -m chaucer regenerate --check && PYTHONPATH=src python3 -m chaucer build-site
```

The site command must end with `0 problems`.

## `[workforce] Courses: save offline progress and resume at the next lesson`

### What to build

Add an optional progress control to every generated course lesson: mark/unmark a lesson complete,
show course progress, and resume the first incomplete lesson. Store only course id and completed
lesson numbers in browser local storage, degrade cleanly when storage is unavailable, and provide
a reset action with confirmation. Keep print output free of controls.

### Why

The repository now has 130 lessons across two long courses, but README only describes navigation
between lesson files. A learner using the offline site needs to return to the next lesson without
manually remembering a lesson number.

### Done when

- Progress is isolated per course, survives reload, and never changes corpus or generated data.
- Controls work with keyboard, touch, and mouse, announce changes accessibly, and are hidden in
  print media.
- Corrupt, unavailable, or old local-storage values do not break a lesson; reset removes only this
  project's progress keys.
- Pure JavaScript behavior is tested under Node and renderer tests pin accessible markup and stable
  course ids.
- README and changelog document the local-only storage; regenerated courses and the site pass all
  checks.

### Rules and gate

No analytics, cookies, accounts, network calls, timestamps, or learner text may be stored. Follow
the offline and accessibility rules in `CLAUDE.md`. Run:

```sh
ruff check . && ruff format --check . && PYTHONPATH=src python3 -m pytest -q && PYTHONPATH=src python3 -m chaucer regenerate --check && PYTHONPATH=src python3 -m chaucer build-site
```

The site command must end with `0 problems`.

## `[workforce] Full reconstructions: add the Dyer and Weaver with zero validation failures`

### What to build

Add deterministic full-length reconstruction specifications and committed runs for the Dyer and
Weaver, using their existing guildsman evidence and alternating analogue choices. Each draft must
be a complete narrative of roughly the established full-tale length and pass every separate
validation criterion, including stress. Regenerate the scoreboard and status page.

### Why

`docs/STATUS.md` says the plan has 101 missing slots but only seven reconstruction runs. The
Carpenter and Haberdasher are the two guildsmen with full runs; the Dyer and Weaver extend that
existing sequence while alternating the two guildsman analogues already in the composition data.
This advances the owner's reconstruction ask without inventing a new design choice.

### Done when

- `chaucer reconstruct-full --tale dyer.outbound-1.full` and `--tale
  weaver.outbound-1.full` reproduce the committed folders byte for byte.
- Every line scans, passes stress, rhyme, vocabulary, final-e, and line-length checks, and copies no
  corpus line.
- Headers, page labels, evidence, provenance, dates, and source hashes satisfy
  `check-reconstruction` and the machine-reconstruction rules.
- Tests build both folders afresh, test repeatability, and assert zero failures by criterion.
- Scoreboard, status, README verification entry, and changelog are regenerated/current.

### Rules and gate

Every generated line must be labelled a modern machine reconstruction, not by Chaucer and not the
owner's writing. Do not quote any draft in the issue or changelog. Follow all reconstruction and
determinism rules in `CLAUDE.md`. Run:

```sh
ruff check . && ruff format --check . && PYTHONPATH=src python3 -m pytest -q && PYTHONPATH=src python3 -m chaucer regenerate --check
```

## `[workforce] Variants: extend the apparatus into the Knight's Tale`

### What to build

Add a bounded first set of 25 unambiguous Knight's Tale variation units from Skeat's footnotes to
the variants data and its reproducible builder/checker. Show them in the reader's variants view
with witness readings, edition choice, confidence, locator, quotation, and uncertainty under the
existing schema. Do not broaden the set merely to hit 25: if fewer than 25 footnotes are
unambiguous, include all that are and record why each rejected candidate is ambiguous.

### Why

`docs/validation-methods.md` says “Lines outside the General Prologue have no entries,” and README
calls “validating a reconstruction against manuscript and editorial evidence beyond meter” still
open. The Knight's Tale is already the second reading course and the largest verse text, so it is
the next useful, reviewable slice of apparatus work.

### Done when

- Every unit is rebuilt from checksummed pinned public-domain sources and verified against the
  committed Knight's Tale line.
- Witness sigla are not expanded beyond what the source states; ambiguous placement has lower
  confidence or is excluded with a recorded reason.
- CLI JSON/text output and an accessible Knight's Tale variants page expose the new units, and the
  reader/site link to it.
- Tests cover schema/cross-reference validation, source quotation checks, corpus drift, escaping,
  deterministic output, and preservation of all General Prologue units.
- Generated reader/site/status artefacts, README, and changelog are current.

### Rules and gate

Never infer a manuscript reading, page, or witness. Cite every scholarly claim and record what was
not checked as uncertain. Follow `CLAUDE.md` and do not attribute an editorial reading directly to
Chaucer. Run:

```sh
ruff check . && ruff format --check . && PYTHONPATH=src python3 -m pytest -q && PYTHONPATH=src python3 -m chaucer regenerate --check && PYTHONPATH=src python3 -m chaucer build-site
```

Also run the variants source builder/checker against the pinned volumes. The site command must end
with `0 problems`.

## Closure comment for #125

Filed eight `workforce` issues, each with a concrete deliverable, record-based reason,
acceptance criteria, repository rules, and gate. They were checked against all open issue titles
and the last 60 merged pull-request titles:

1. Glossary: cite the remaining pre-existing seed glosses.
2. Wife of Bath lexicon pass: work through the highest-impact triage entries.
3. Course: continue the graded reading path through the Miller.
4. Reader: show both pronunciations when final-e is metrically unresolved.
5. Site: offline search across texts, glosses, and learning pages.
6. Courses: save offline progress and resume at the next lesson.
7. Full reconstructions: add the Dyer and Weaver with zero validation failures.
8. Variants: extend the apparatus into the Knight's Tale.

The three most important next actions that remain the owner's alone are:

1. Choose the license and decide whether the repository remains private.
2. Decide where, if anywhere, to publish the package and static site, then tag/review the first
   release bundle.
3. Define the ten reconstruction filters, enable Actions to create pull requests, and personally
   review rather than auto-merge each daily reconstruction.
