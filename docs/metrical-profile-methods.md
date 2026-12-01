# Metrical profile: methods and limits

`chaucer metrical-profile` (module `chaucer.metrics`) takes the same measurements of every
committed corpus text and sets each text against the others. It writes
`corpus/metre/metrical_profile.json` and `corpus/metre/index.html`. It measures; it does not
interpret. Nothing on the page says why a text differs, and no figure is a judgement of the verse.

## Inputs

For each text: the corpus file (`corpus/chaucer_*_skeat.txt`), its committed `ingest-corpus`
report (`*.report.json`, whose SHA-256 must match the text, or the build is refused) and the
scansion engine with its default lexicon. Only verse lines count: the prose of Melibee, the
Parson's Tale and the Retraction is not scanned anywhere in the project and is left out here. Every
line is re-scanned and must give the syllable count its report records; a report made with an
extra `--lexicon` needs the same `--lexicon` here.

## Metrics

Each metric is a count over a count. The JSON gives the numerator (`count`), the denominator
(`of`), the value and a 95% Wilson score interval (`ci95`) for each.

| Key | Numerator | Denominator |
|-----|-----------|-------------|
| `regular` | lines the validator passes: 10 syllables or a feminine 11; a tail-rhyme line in its own metre (8/9, 6/7, 2/3), from the committed report | verse lines |
| `headless` | failing lines the committed report diagnoses as headless (`chaucer.failures`): nine syllables in the pattern `/x/x/x/x/` | verse lines |
| `broken_backed` | failing lines diagnosed as broken-backed: nine syllables, an iambic half-line then a stressed syllable across the caesura after the second or third foot | verse lines |
| `feminine` | lines whose last word is polysyllabic and ends on an unstressed schwa as transcribed (the scansion's feminine-ending flag), whether or not the line passes | verse lines |
| `enjambment` | run-on lines: no `, ; : . ! ?` or dash at the line end in Skeat's text, after stepping over closing quotes, brackets and the `_` of his italics | verse lines that are not the last line of their part |
| `elision` | medial final -e's the validator elides: before a vowel, or before `h` in a weak function word or a French silent-h word (the JSON splits the two) | medial final -e's: words with a final -e that are not the last word of their line |
| `final_e` | counted syllables that are a sounded final -e, medial or at the line end | counted syllables |
| `rhyme_repetition` | rhyme positions whose rhyme word (the line's last word, normalised) already stood at an earlier rhyme position of the same text | rhyme positions: lines in at least one rhyme pair of their form's scheme (`chaucer.corpus.rhyme_pairs`) |
| `rhyme_repetition_window` | one minus the mean share of distinct rhyme words over every run of 40 consecutive rhyme positions (a moving-average type-token ratio) | windows of 40 rhyme positions |
| `identical_rhyme` | rhyme pairs whose two rhyme words are the same normalised form | rhyme pairs |

The corpus row pools every text's counts. Repetition is counted inside a text, so the corpus
`rhyme_repetition` pools the texts' own counts, and the corpus `rhyme_repetition_window` is the
mean of the texts' values weighted by their number of windows.

## How each text differs

For each text and metric the JSON gives `minus_corpus` (the text's value less the pooled corpus
value) and `z` (the text's value less the mean of the 25 text values, over their population
standard deviation). `largest_deviations` names the three metrics with the largest |z|. On the
page, a cell with |z| of 1.5 or more is shaded. The z-score places a text among the other texts;
it is not a test of significance and not a comparison with any standard of Chaucer's practice.

## Limits

- The validator counts syllables and final -e; it does not test stress. `regular` means the
  right count, not the right rhythm, and a failing line is not a bad line: most failures are the
  rule set's (see the failure causes in the README).
- Headless and broken-backed are diagnosed only among failing lines, from a stress pattern
  inferred from lexical stress and a list of function words. Tail-rhyme lines are not tested for
  either, so Sir Thopas's two figures cover its rhyme-royal Prologue only.
- Every final -e decision is the rules' and the lexicon's, made once per spelling, not per
  manuscript or per line. `elision` and `final_e` measure that model run over Skeat's spelling, and
  change when the lexicon changes.
- Feminine endings are read off the transcription: a word whose -e the lexicon silences (`were`)
  gives a masculine ending, and an -e the spelling hides (`ye`, "eye") none.
- Enjambment is read from Skeat's punctuation, which is editorial (1900), not Chaucer's or a
  scribe's. A line with no mark counts as run-on even where the syntax pauses, and a comma counts
  as a stop even where the sense runs on. It is a measure of the edition's pointing.
- Rhyme words are compared as normalised spellings: two spellings of one word count as two,
  homographs as one. The plain repetition rate rises with text length (a longer text has used
  more words already); the windowed rate does not, but needs at least 40 rhyme positions, which
  every committed text has.
- The texts differ in length by a factor of about 47 (48 to 2,250 verse lines). The Wilson
  interval shows how far a short text's figure could move by chance; the Prologue to Melibee (48
  lines), the Parson's Prologue (74) and the Cook (98) have wide intervals.
- Headless and broken-backed lines are rare (0 to 3 in a text), so one line moves a text's
  z-score for them by a whole standard deviation or more.
- A text is a unit of the edition (a tale with its links), so its figures pool the forms in it:
  couplets, rhyme royal, the sixain, the Monk's stanza and tail-rhyme are not separated.

A test checks the committed JSON and page against a fresh build, so they are regenerated in any
change to a corpus text, its report or the lexicon.

## By form

`chaucer compare-forms` (`chaucer.forms`, written to `corpus/forms/`) takes the same measurements
with one work's lines in one verse form as the unit instead of a text. The groups are the Tales'
couplets, rhyme royal, eight-line ballade stanza (the Monk), sixain and tail-rhyme; Troilus and
Criseyde Book I; and the short poems' rhyme royal, ballade stanza and other lyric stanzas. A group
pools its lines from every text. Rhyme-word repetition is counted within each text and then
pooled, and the windowed rate runs over the group's rhyme words in file order. Each group also
has its difference from the Tales' couplets, with a flag where the two 95% Wilson intervals do
not overlap. The flag is descriptive, not a significance test. The z-scores compare the groups
with each other. The limits that differ from the per-text profile are listed in the JSON's
`method.limits`.
