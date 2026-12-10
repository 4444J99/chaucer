# Validating Middle English verse: methods, what is implemented, what is not

The owner asked (Nov 2025): *"What academic methods can validate newly created Chaucer tales?"*
This document answers that question for this repository. It names the methods scholars use, says
which of them the code implements and how, and says plainly what the implemented checks can and
cannot establish. Nothing here generates verse, and no check here can show that a passage is by
Chaucer or "as good as" Chaucer. The checks can only show where a passage agrees or disagrees
with a reference corpus, under stated rules.

Two pieces of code serve that answer:

* `chaucer variants` (module `chaucer.variants`, data `src/chaucer/data/variants.json`): an
  apparatus of variant readings per corpus line, so that any claim about "what Chaucer wrote" in a
  given line can be checked against what the manuscripts and editions actually read.
* `chaucer validate-passage` (module `chaucer.validation`): six separate evidence checks on any
  Middle English verse passage against a reference corpus (by default Skeat's General Prologue).

## 1. Textual criticism: the variants apparatus

### Method

Editors of Chaucer establish a text by collating manuscripts, recording where they differ
(variation units), and choosing a reading at each unit; the rejected readings go into an
apparatus criticus with manuscript sigla. Skeat's edition prints such footnotes for seven
manuscripts (the six of the Chaucer Society's *Six-Text* edition plus Harley 7334); Manly and
Rickert collated every known manuscript. Any validation of "Chaucerian" language must first know
which forms are editorial choices and which are securely attested, because a modern edition's
spelling of a line is one witness's spelling (often Ellesmere's), not "Chaucer's".

### Implemented

`src/chaucer/data/variants.json` (schema `chaucer.variants/1`) records, per corpus line:

| Field | Meaning |
|-------|---------|
| `ref`, `lemma` | the corpus line and the word or phrase at issue, as Skeat (the corpus edition) prints it |
| `readings[]` | each reported reading (`kind` `reading` or `omission`) with the manuscript sigla that carry it |
| `editions[]` | what each edition prints there, its whole line quoted, and whether that is an editorial emendation |
| `evidence[]` | every claim's source id, locator and verbatim quote |
| `confidence` | `high`, `medium` or `low`; each level's meaning is defined in the file |
| `note` | what the entry says and what it infers |

Top-level blocks list the `sources` (full citation, URL of the exact copy read, and its SHA-256)
and the `witnesses` (sigla, aliases such as `Hg` for Skeat's `Hn`, kind, description and where
the identification comes from). Skeat's group siglum `rest` ("the other manuscripts he collated
for that line") is kept as a group, never expanded into named manuscripts.

The packaged set covers 32 variation units in 30 General Prologue lines (28 `high`, 4 `medium`,
0 `low`). Each was chosen because Skeat's footnote for the line is unambiguous about which word
it concerns; footnotes whose lemma occurs twice in the line are `medium`, with the inference
stated. Every footnote and note quote was checked verbatim against the checksummed Project
Gutenberg transcriptions of Skeat's volumes 4 and 5 by `scripts/build_gp_variants.py`, which
aborts on any miss; Riverside lines come from the archived Harvard Chaucer page, which states that
its text is the Riverside's, and were not collated against the printed volume.

The loader (`load_variants`) validates the schema, every cross-reference (sigla, source ids,
confidence levels), that every edition's reading occurs in that edition's quoted line, and that
the lemma is the corpus edition's reading. `verify_against_corpus` fails if the corpus line for an
entry no longer equals Skeat's line as recorded, so the apparatus cannot drift from the verse.

### Not implemented

* No manuscript images or diplomatic transcriptions were consulted; every manuscript reading is
  "as Skeat reports it". Manly and Rickert's corpus of variants is not used.
* Only seven manuscripts (through Skeat) and two editions are represented; the eighty or so
  other manuscripts and the early prints are not.
* Lines outside the General Prologue have no entries.
* No stemmatic or phylogenetic analysis (as in Barbrook et al. 1998) is attempted.

## 2. Evidence checks on a passage: `validate-passage`

Each check is a separate criterion with its own score, its own counts, the same measurement on
the reference corpus (`corpus_baseline`), and fixed `can_show` / `cannot_show` statements that
travel with every report. **There is no combined score**, and the report says so. Lines identical
to corpus lines are listed before anything else, since they score perfectly by construction.

Baselines below are for the default corpus, `corpus/chaucer_gp_skeat.txt` (860 lines, 430
couplets, 6,768 word tokens, 1,798 distinct forms), measured by the code in this repository.

### 2.1 Metre

*Method.* Chaucer's line is a decasyllable (eleven syllables with a feminine ending) in which a
historically pronounced final -e counts as a syllable except where it elides; the rules were set
out by Ten Brink (1884) and are the basis of Skeat's and later editors' scansion.

*Implemented.* The existing final -e scansion validator, unchanged: per line, syllable count,
masculine or feminine verdict, and reasons for failure. Score: share of lines accepted. Corpus
baseline: 676 of 860 lines (0.786).

*Cannot show.* Stress pattern, caesura, headless or broken-backed lines, or any authorial quality.
More than a fifth of Skeat's own text fails, so failure is not evidence of a bad line.

### 2.2 Final -e

*Method.* Final -e marks grammatical categories (weak and plural adjectives, the dative,
infinitives, weak preterites) and is metrically live; its correct use is one of the strongest
tests of a writer's command of Chaucer's English.

*Implemented.* (a) What the validator did with each final -e (sounded, elided before a vowel,
elided before weak h, kept at line end) and the sounded or line-final -e rate per line, counting an
-e sounded within the line or kept at line end, in the passage and in the corpus alike
(corpus: 0.8407).
(b) A spelling check: for each word whose -e matters (it has a final -e, or the corpus has the
same word with one), whether the passage's spelling is one the corpus uses; words the corpus
spells only the other way are listed. Score: share of such tokens consistent with the corpus.

*Cannot show.* It compares spellings, not grammatical functions, so it cannot say that an -e is
grammatically required in its position. It inherits Skeat's (largely Ellesmere's) spelling.

### 2.3 Rhyme-pair attestation

*Method.* Chaucer's rhymes are a closed and well-studied system (Masui 1964); rhyme pairs that
Chaucer uses, and words he uses in rhyme, are positive evidence of conformity, and his avoidance
of certain rhymes (for example between close and open long e) is a classic dating and
attribution test.

*Implemented.* Consecutive lines are read as couplets. For each: whether the pair (unordered,
spelling-normalised) is a couplet rhyme in the corpus (394 distinct pairs), whether each word is
used in rhyme position there (649 words), whether the two words are the same word, and whether
they rhyme by the transcriber's IPA (last full vowel onward, length marks ignored). Score: share
of pairs attested. Corpus baseline for the IPA comparison: it agrees on 389 of Chaucer's 430
General Prologue couplets (0.9047); the rest fail on vowel-quality spellings (`aryse` / `servyse`)
and on Romance stress shift (`squyer` / `bacheler`).

*Cannot show.* That an unattested pair is wrong (the corpus holds a small fraction of Chaucer's
rhymes), or anything about the open/close distinctions the transcriber does not model. Rhyme
royal and other schemes are not detected.

### 2.4 Vocabulary attestation

*Method.* Lexical studies compare a text's vocabulary with an author's attested vocabulary
(Cannon 1998 on Chaucer's English) and with a period dictionary such as the *Middle English
Dictionary*.

*Implemented.* The share of word tokens whose spelling (case-folded) occurs in the corpus, and
the list of unattested forms with counts.

*Cannot show.* No lemmatisation, no dictionary and no dates: an unattested form may be a good
word, a spelling variant, or an inflected form of an attested word, and an attested form may be
used in a sense the corpus lacks.

### 2.5 Line-length distribution

*Implemented.* The distribution of syllables per line, as the validator counts them, against the
corpus distribution (9: 6, 10: 301, 11: 423, 12: 118, 13: 12 lines); the score is one minus the
total variation distance. Words per line (corpus mean 7.87) are reported alongside.

*Cannot show.* It is a coarse shape statistic, noisy for short passages, and inherits every limit
of the syllable count.

### 2.6 Stress

*Method.* Chaucer's line is an iambic pentameter with recognised variations: the reversed first
foot, the headless line lacking its first off-beat, the broken-backed line lacking the off-beat
at the caesura, and the feminine eleventh syllable (Davis, "Language and Versification", in the
*Riverside Chaucer*; ten Brink, *The Language and Metre of Chaucer*, the part on metre). Only a
word's main stress is fixed against the metre (Halle and Keyser 1966).

*Implemented* (module `chaucer.stress`). Each syllable the validator counts is marked from the
transcriber's word stress: stressed (a polysyllable's stressed syllable), unstressed (a schwa
syllable or a syllable next to the stress), or free (every monosyllable, and a full syllable two
or more away from its word's stress). A pentameter line of 9 to 11 syllables fits when one
template (iambic; initial inversion; headless; broken-backed, the clash across a word boundary;
any ten-syllable template plus an unstressed eleventh) puts no stressed syllable on an off-beat
and no unstressed one on a beat. Lines of other lengths are reported `unaligned` and not scored.
The score is the share of aligned lines that fit. Baseline: 529 of 752 aligned General Prologue
lines (0.7035); over the 25 Canterbury texts 9,882 of 14,899 (0.6633).

*Cannot show.* The word stress is the transcriber's heuristic (lexicon, prefix, Romance ending,
else initial): it misses *bi-* as a prefix and stresses Romance words one way where Chaucer uses
both, so a third of Chaucer's own aligned lines misfit. Free monosyllables make the check
permissive. **uncertain**: the page and section numbers of Davis, ten Brink and Halle and Keyser
were not checked against the printed volumes.

## 3. Methods named but not implemented

| Method | What it would add | Why not here |
|--------|-------------------|--------------|
| Stylometry by function-word frequencies (Mosteller and Wallace 1964; Burrows's Delta, 2002) | an authorship-attribution distance against reference authors | needs comparison corpora of other Middle English poets (Gower, Lydgate, Hoccleve) that this repository does not hold, and a large sample; one prologue is too small a reference |
| Full collation and stemmatics (Manly and Rickert 1940; Barbrook et al. 1998) | which readings are archetypal rather than one scribe's | needs manuscript transcriptions beyond Skeat's seven-manuscript footnotes |
| Grammatical analysis of final -e | whether each -e is required by grammar, not merely by spelling or metre | needs a part-of-speech and case analysis of Middle English; the transcriber is phonological only |
| Dictionary attestation and dating (*Middle English Dictionary*) | whether a word or sense is attested before about 1400 | needs dictionary data under a licence the repository does not have |
| Stress from a full prosodic analysis | phrasal and secondary stress, stress shift in Romance words, the caesura's place | `chaucer.stress` (2.6) uses word stress only, from the transcriber's heuristic, and treats monosyllables as free |
| Rhyme-sound reconstruction (open/close e and o) | the dating and attribution tests based on Chaucer's rhyme avoidances | the transcriber does not distinguish these qualities from Skeat's spelling |
| Expert reading | judgement of sense, idiom, tone and narrative craft | not automatable; every number here is input to it, not a substitute |

## 4. How to use the results

Read each criterion on its own and against its corpus baseline. A high score on every criterion
says the passage keeps to the forms, rhymes and syllable counts of one Chaucer prologue in one
editor's spelling; it does not say the passage is Chaucerian in grammar, sense or art. A low score
points to specific lines and words to check by hand, starting with the listed forms.

## References

* Barbrook, Adrian C., Christopher J. Howe, Norman Blake and Peter Robinson. "The Phylogeny of
  *The Canterbury Tales*." *Nature* 394 (1998): 839.
* Benson, Larry D., gen. ed. *The Riverside Chaucer*. 3rd ed. Boston: Houghton Mifflin, 1987.
  (Norman Davis, "Language and Versification", is its introduction to the language and metre.)
* Burrows, John. "'Delta': A Measure of Stylistic Difference and a Guide to Likely Authorship."
  *Literary and Linguistic Computing* 17.3 (2002): 267-287.
* Cannon, Christopher. *The Making of Chaucer's English: A Study of Words*. Cambridge:
  Cambridge University Press, 1998.
* Halle, Morris, and Samuel Jay Keyser. "Chaucer and the Study of Prosody." *College English* 28
  (1966): 187-219. (Page range uncertain: not checked against the printed volume.)
* Manly, John Matthews, and Edith Rickert, eds. *The Text of the Canterbury Tales*. 8 vols.
  Chicago: University of Chicago Press, 1940.
* Masui, Michio. *The Structure of Chaucer's Rime Words*. Tokyo: Kenkyusha, 1964.
* Mosteller, Frederick, and David L. Wallace. *Inference and Disputed Authorship: The
  Federalist*. Reading, MA: Addison-Wesley, 1964.
* Skeat, Walter W., ed. *The Complete Works of Geoffrey Chaucer*. 2nd ed. Vol. 4, *The
  Canterbury Tales: Text*; vol. 5, *Notes to the Canterbury Tales*. Oxford: Clarendon Press,
  1900. (Read from Project Gutenberg #22120 and #43016; commits and checksums in
  `src/chaucer/data/variants.json`.)
* Ten Brink, Bernhard. *Chaucers Sprache und Verskunst*. Leipzig, 1884. English: *The Language
  and Metre of Chaucer*, 2nd ed. rev. Friedrich Kluge, trans. M. Bentinck Smith. London:
  Macmillan, 1901.
