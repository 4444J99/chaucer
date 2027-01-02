# Changelog

Every release of the `chaucer` package, newest first. The rule for keeping this file is in
README.md, "Changelog"; the release steps are in [`docs/RELEASING.md`](docs/RELEASING.md).
Nothing here has been published: a version is a tag in this repository and a bundle of workflow
artifacts, until the owner decides where (and under what license) to publish.

## 0.1.0

- Ninth General Prologue lexicon pass (Skeat I-for-J and §113 prevocalic *i*-glide with full IPA): enter *iugement* (`dʒyː.dʒə.ˈmɛnt`) and *iugements* (`dʒyː.dʒə.ˈmɛnts`, Skeat vol. VI Glossarial Index p. 138 `Iugement (Jyjəment)`), *iustyse* (`dʒyːs.ˈtiː.zə`, Skeat vol. VI Glossarial Index p. 139 `Iustyse (Jystiizə)`), *apothecaries* (`a.pɔ.ðɛ.ˈkaːr.jəs`) and *letuaries* (`lɛ.tʊ.ˈaːr.jəs`, Skeat vol. VI §113 and Glossarial Index, A.425–426), and *damascien* (`da.mas.ˈjɛn`, Skeat vol. VI §113 and Index of Proper Names, A.433). Together they mend 10 lines across 6 Canterbury Tales texts (GP 722 -> 726 of 860 at GP.425, GP.426, GP.433, and GP.805; 25-text Tales 13,382 -> 13,392 of 17,397), break 0 passing lines across all 27 texts, raise `rhyme_index` feminine rhymes 4,286 -> 4,289 (`no_ipa_rhyme` 709 -> 706, `lexicon_check` agrees 21 -> 22), resolve 1 `final_e_vs_metre` conflict (2,587 -> 2,586) with 0 new `rhyme_vs_vowel_rules` conflicts (708), raise GP collation `metre_differs` 28 -> 29 (Ellesmere GP.426 scans 11 vs. Hengwrt's 12 with extra *his*), and raise 25-text stress aligned 14,966 -> 14,972 and fit 9,987 -> 9,993.

- Eighth General Prologue pass (GP 720 -> 722 of 860): *she* slurred before *if* (Skeat, vol. V, note to A.148, GP.148) and *tavernes* read `ˈtav.ərnz` at GP.240 only (Skeat, vol. VI, §67 rule 3); the medial-pause lines of §116, *everich*, *semely* and *havenes* stay deferred for lack of evidence that mends a line.

- Seventh General Prologue lexicon pass (Skeat §22 `ie`/`aa` digraphs and GP.560 with full IPA): enter *meschief* (`mɛs.ˈtʃeːf`) and *grief* (`greːf`, Skeat vol. VI §22 p. xxviii `ie (ee)` and Glossarial Index; vol. V note to A.493), *laas* (`laːs`) and *paas* (`paːs`, Skeat vol. VI §22 p. xxvi `aa` before `s` and Glossarial Index; vol. V note to A.392), and *ianglere* (`ˈdʒaŋ.glɛ.rə`, Skeat vol. VI p. 137 `Ianglere (Janglerə)`) with *goliardeys* (`gɔl.jar.ˈdɛis`, Skeat vol. VI §113 and Glossarial Index; vol. V note to A.560). Together they mend 13 lines across 10 Tales texts (GP 718 -> 720 of 860 at GP.493 and GP.560, 25-text Tales 13,367 -> 13,380 of 17,397), break 0 passing lines across all 27 texts, resolve 5 `no_ipa_rhyme` pairs to masculine rhyme (4 `grief`/`meschief` -> `ef`, `laas`/`paas` -> `as`) and preserve `forneys`/`goliardeys` (`ɛis`), resolve both `rhyme_vs_vowel_rules` conflicts at WBP.247–248 (`preef`/`meschief`, 710 -> 708), and raise GP collation `metre_differs` 25 -> 26 (Ellesmere GP.560 scans 10 vs. Hengwrt's 9 without *and*).

- Sixth General Prologue lexicon pass (Skeat I-for-J with full IPA): enter *iuge* (`ˈdʒyː.dʒə`, backed by Skeat, *Works*, vol. VI, Glossarial Index, p. 138, `Iuge (Jyjə)`) and *iame* (`ˈdʒaː.mə`, backed by Skeat, *Works*, vol. V, note to A.466, and vol. VI, Index of Proper Names). Together they mend 23 lines across 11 committed texts (GP 716 -> 718 of 860 at GP.466 and GP.814, KnT +3, PhyT +7, SNT +3, plus ClT, FrT, MkT, RvT, ShipT, SumT, WBP, and ABC +1 each), break 0 passing lines, turn `Iuge` / `refuge` (KnT.1719–1720) from `no_ipa_rhyme` into feminine rhyme (`ydʒə`), preserve all four *Iame* feminine rhymes (`name`, `game`, `dame`), resolve 7 `final_e_vs_metre` conflicts, and add 0 `rhyme_vs_vowel_rules` conflicts.

- Read Skeat's slurred *many* before *a* (vol. VI, General Introduction, §67, rule 2, citing A.406) at GP.406 only (leaving *many a* full in GP.60 and all other lines); the General Prologue passes 716 of 860 lines with feminine rhyme (`undertake` / `shake`) and iambic stress preserved.

- Read Skeat's contracted *I n' saugh* (vol. VI, General Introduction, §115; vol. V, note to A.764) and slurred *mery* before *a* (vol. VI, §67, rule 2) at GP.764 only; the General Prologue passes 715 of 860 lines with feminine rhyme (`companye` / `lye`) and iambic stress preserved.

- `chaucer transcribe` and `transcribe_text` now drop the schwa a count-only lexicon entry leaves out (*buried* is `ˈbyː.rɪd`, two syllables), as the line transcription already does. Words with no schwa to drop (*fruyt*) or with a counted final -e are unchanged.

- Read Skeat's shorter forms at GP.35 (*have*) and GP.463 (*hadde*, *J'rusalem*), vol. VI, General Introduction, §112 and §114, each for its own line only; the General Prologue passes 714 of 860 lines.

- Give *loved* its one-syllable IPA pronunciation (`ˈlʊvd`) in `middle_english/lexicon.py` so standalone transcription matches its one-syllable count, update the count-only syncope test and doc examples to use *buried*, and regenerate the affected reader, IPA, and course outputs.

- Add an edition-linked apparatus page for GP.179, *cloisterlees* (Skeat, after Harley 7334) against *recchelees* (Riverside, with Ellesmere and Hengwrt), citing Skeat’s note, vol. 5, p. 22.

- Follow Skeat’s three-syllable reading of *amorously* at MerT.1680; the Merchant’s text gains one passing line.

- Correct the first St Eustace passage using an existing couplet from the December 14 machine draft. The hunt belongs with the vision in the third narrative beat; new daily compositions still refuse incomplete stories.

- The daily reconstruction workflow no longer runs on a schedule; it runs on manual dispatch only until the first fully reviewed story.
- Daily composition now refuses an analogue's narrative beat unless its exact passage is reviewed for that story, beat and form; the workflow reports the missing beat without pushing a branch. Two St Eustace passages are reviewed, but no complete story is currently served. Previously committed daily folders and the Plowman sample remain unchanged and are reproduced by a limited historical replay.
- Follow Skeat’s reading of *so* before *estatly* in GP.281. The General Prologue now passes 705 of 860 lines, and playback drops the slurred vowel.
- A fifth General Prologue lexicon pass (Skeat Notes) enters *deliver*, *iustyce*, *iulian*, *coverchiefs* and *iuris*, each backed by Skeat's *Notes to the Canterbury Tales* (*Works*, vol. V, pinned `skeat-1900-vol5`) or an existing lexicon family: the General Prologue rises from 699 to 704 of 860 passing lines (GP.84, GP.314, GP.340, GP.453, GP.646) and ClT.134 scans too; no passing line is lost and none stands at the end of a verse line.
- Reconstruction dossiers for pilgrims without a surviving tale identify the recorded link claim and the five passages covered by the separate source check.
- A sixth full-length machine reconstruction (#211): the third of the Prioress's three priests tells the *Gesta Romanorum* exemplum of the proud emperor Jovinian and its moralisation, 266 labelled lines in `corpus/reconstructions/full/2026-12-14-third-priest/`, none failing a `validate-passage` criterion.
- Full-tale data is rejected when more than two lines of one tale differ only in their last word. A 210-line draft built from four filled-in sentence templates (66 distinct lines) passed every metrical check (#260); loading it now fails.
- A fourth General Prologue lexicon entry (#256), *bisy* (slurred before a vowel or weak h, after Skeat, *Works*, vol. VI, pp. lxiii-lxiv): the General Prologue rises from 698 to 699 passing lines, and GP.321, CYT.1442, MerE.2422 and MerT.1560 scan; no passing line is lost.
- A third General Prologue lexicon pass (#253) enters *bretheren*, *fetheres*, *rekene* and *wode*: the General Prologue rises from 694 to 698 passing lines; each entry mends at least four lines across the 27 committed texts, none breaks a passing line, and none stands at the end of a verse line. Three machine-written lines that held *wode* are revised so the full-length reconstructions still scan.
- The scanner slurs one light syllable before the words Skeat shows it before (*Works*, vol. VI, pp. lxiii-lxiv: *over-al*, *riden*, *geten*, *somer*, *water*, with *overest* and *fithele* clipped within the word): the General Prologue rises from 685 to 694 passing lines, 21 lines pass across the committed texts and none is lost.
- `chaucer check-couplets` (#241) checks a file of candidate couplets, several variants per slot, against the full-tale gates (metre, final -e, attested rhyme pair, vocabulary, line length, stress, and not a corpus line copied whole) with the corpus profile built once, reports every failing criterion per variant, picks the first passing variant of each slot, and with `--partners WORD` lists the corpus's attested rhyme partners of a word. It checks verse and writes none; exit 1 when a slot has no passing variant.
- The composer's couplet templates end on rhyme pairs the General Prologue attests (#240), so the daily drafts' `rhyme` score rises from 0.09-0.30 to 1.0 per slot; the daily folders, the Plowman sample, the scoreboard and the status page are regenerated.
- *studie* is not entered as a syncope (#239): the one-syllable reading fixes five lines (GP.184, 303, 438, FranT.1124, SumT.1819) but breaks KnT.1530; the finding is recorded in the lexicon and pinned by a test.
- The stress pass (#238) reads *bi-* as an unstressed prefix (*bigan*, *biforn*) and stresses *upon* and *namore* on the last syllable: the stress fit over the 25 Tales rises from 9,635 to 9,909 of 14,899 aligned lines (0.6467 to 0.6651), the General Prologue's from 515 to 533 of 752 (0.6848 to 0.7088); *bi-* is a prefix only before a listed verbal stem, so *bisy*, *bishop* and *Bible* keep initial stress.
- Full-tale data is rejected when a couplet appears twice, within one tale or between two (case and punctuation ignored). Every check passed on a draft that copied the Second Priest's 200 lines under the Third Priest (#229); now loading it fails.
- Seven directly witnessed Hengwrt/Ellesmere variation units after GP.803 (#210), each quoting Furnivall's pinned 1868 diplomatic prints by Six-Text line; the reader's variants view marks the six affected lines as a cited second set.
- Tail-rhyme templates now cite their own *Sir Thopas* lines (each template's `source` is the span of the rhyme pairs it cites, checked at load), and `chaucer check-reconstruction` scans tail-rhyme drafts at 4-4-3-4-4-3 stresses instead of accepting them unscanned (follow-up to #226).
- Sourced six-line tail-rhyme (`aabccb`) composition templates (#226), modelled on Skeat’s *Sir Thopas* with four-stress main lines and three-stress tails, now serve Chaucer-pilgrim teller slots; each of the twelve narrative functions has its own stanza with the beat's fillers (hero, place, trouble, foe, deed, reward, virtue), so a draft no longer repeats one stanza for every beat; generated stanzas remain explicitly labelled machine reconstructions.
- The Man of Law's and Wife of Bath's lexicon pass (#219) enters ten count-only lexicon entries (shulde, fifthe, hise, none, are, yeveth, endeth, spareth, filled, eldres; none ends a verse line): 22 lines across the corpus now scan, 6 in the Man of Law's (871 to 877 of 1,190) and 6 in the Wife of Bath's (881 to 887 of 1,264), and none that passed breaks (#224).
- A third edition-linked apparatus entry (#221): GP.49, Skeat's *as hethenesse* (Hengwrt, Harleian 7334) against the Riverside *as in hethenesse*, with its page `corpus/chaucer_apparatus_gp-49-as-in-hethenesse.html`, linked from the variants page on the site; Skeat's vol. 5 note is recorded as not consulted.
- Sixty-one more seed glosses are cited to Skeat's Glossarial Index (vol. 6; #225): 1,055 glosses now carry a printed source, 265 stay unsourced.
- Fifty-nine more seed glosses are cited to Skeat's Glossarial Index (vol. 6; #209): 994 glosses now carry a printed source, 326 stay unsourced.
- The pronunciation coverage pass (#208) enters four count-only lexicon entries (sorweful, loveres, someres, somtyme; none ends a verse line in a rhyme the vowel rules then split): the Tales' IPA coverage rises from 16,084 to 16,095 of 19,337 lines (83.18% to 83.23%), uncovered lines from 3,253 to 3,242.
- A fifth reading course, `chaucer course --text ck` (`corpus/course/ck/`): 5 lessons through the Cook's Prologue and Tale (98 lines), completing Fragment I; the General Prologue, Knight's, Miller's and Reeve's courses count as met, so each lesson introduces only what is new, and the course index and site page list it.
- A fourth reading course, `chaucer course --text rv` (`corpus/course/rv/`): 20 lessons through the Reeve's Prologue and Tale, which answers the Miller's; the General Prologue, Knight's and Miller's courses count as met, so each lesson introduces only what is new, and the course index and site page list it.
- The Reeve's and Shipman's Tales lexicon pass enters eight count-only entries (Iay, outrageously, salutaciouns, continuelly, disioint, lumbardes, surely, manciple), each checked against every verse line of all 27 texts: the Reeve's report goes from 356 to 358 of 470 passing lines and the Shipman's from 335 to 340 of 434.
- The Franklin's Tale second lexicon pass enters ten cited-by-printed-line entries (considering, contrarien, illusion, illusiouns, mansions, Iolyer, Aries, superstitious, Porcia, chief): the Franklin's report goes from 644 to 653 of 952 passing lines and its lexicon failures from 70 to 60.
- The Miller's Tale course names the spelling variant that actually changes a failing line's syllable count, instead of always naming Iohn.

First version. It records what the repository holds today, as listed in README.md, "What is
here"; nothing in it is attributed to Chaucer beyond the corpus texts taken from Skeat's and
Furnivall's printed editions, and every reconstructed line is labelled a modern machine
reconstruction.

### Added

- A Second Nun's and Squire's lexicon pass (#206): fourteen entries (*herien*, *lilies*, *question*, *Iangle*, *Iewels*, *Mercurius*, *Tiburce* and others) giving the syllable count of forms the rules misread, each breaking no passing line in any of the 27 texts; the Second Nun's report passes 416 of 553 lines (it was 409) and the Squire's 507 of 672 (it was 500). Forms at the end of a verse line and forms whose count varies stay listed. Every other artefact regenerates.
- Pronunciation (#172): the generated uncovered-line audit now reports the requested `prose`,
  `unglossed_forms`, `missing_rule`, and `no_rule` review buckets explicitly, including zero
  counts, while retaining the detailed conflict breakdown and its cited-or-uncertain policy.
- Reconstruction composer (#186): `load_composition` now refuses a template whose `teller` names no known teller, as it already did for an unknown `analogue`.
- Tests (#193): the Parson Piers-couplet test now composes `parson.homeward-1`, a slot modelled on Piers Plowman, so it exercises the teller scoping.
- Reconstruction composer (#184 review, #187 follow-up): the short Plowman draft now makes the
  Plowman begin his tale, preserves the half-acre-before-pilgrimage condition, shows Hunger
  driving the wasters to work, and reserves its first-person Plowman close for that teller. Its
  turn now gives the workers no time **to** drink and ends the beat cleanly, and its moral no
  longer has an unmatched closing quotation mark.
- Reconstruction composer (#170): each fixed, criterion-validated couplet is now written for one analogue or one teller (new `analogue` and `teller` keys in `composition.json`), so the committed Yeoman daily draft follows its own analogue (the Gest of Robyn Hode) and the Plowman sample follows Piers Plowman; a preferred couplet that fails scansion falls back to the ordinary templates. Both committed drafts pass every criterion; slots whose analogue has no validated couplets still use ordinary templates and are scored as before.
- Graded Miller's course (#171): `chaucer course --text mil` adds 29 printable lessons covering all 746 lines of the Miller's Prologue and Tale, continuing the General Prologue and Knight's Tale courses; the static site links the committed, reproducible course.
- Miller's course review fixes (#183): glosses appear only where the seed row has a printed citation (unsourced forms are marked as needing verification, in every course); the feminine-ending definition follows the validator's phonological test; a failing line's diagnosis lists all its evidence, and notes when the Iohn/John spelling variant changes the count; rhyme notes show the keys the rhyme index compared; the Iohn consonantal reading is marked a model inference; the contents page names both earlier courses and says when a small cap splits a rhyme pair.
- Pronunciation (#172): `report.md` and `pronunciation_report.json` (both `corpus/ipa/` and
  `corpus/other/ipa/`) now say why each uncovered line is uncovered: conflict kinds per line, the
  final -e conflicts by direction and size of the miss, and the words whose -e is left open most
  often. Coverage is unchanged (16,070 of 19,337 Tales lines).
- Sources and analogues (#169, second pass): two more pinned public-domain volumes (Skeat vol. 1;
  Furnivall's *Originals and Analogues*, Clouston's essays). The four *Roman de la Rose* entries now
  record that Skeat dates Jean de Meun's continuation later (about 1305) than the modern range, and
  seven entries are added from the printed text (Vetala tales, *Vedabbha Jataka*, *Contes devots*,
  Vincent of Beauvais, *Gesta Romanorum*, *Romans des Sept Sages*, the Griselda fabliau): 78 entries,
  75 checks, 41 uncertain. STATUS and the printed excerpts regenerate.
- Sources and analogues (#169): two more pinned public-domain volumes (Kaluza's *Libeaus Desconus*,
  1890; Paris's *Voir-Dit*, 1875). The *Voir-Dit* date is confirmed as 1363-1364 and its uncertainty
  cleared (41 uncertain entries, down from 42); the *Libeaus Desconus* entry records Kaluza's view that
  Chestre revised the poem rather than wrote it; the Claudian, Paradiso XXXIII and *Melibee* checks
  cite Skeat's vol. 5 notes. STATUS and the printed excerpts regenerate.
- Glossary (#168): 240 more seed glosses (*age*, *berd*, *leoun*, *wyn* and others) now cite the
  printed entry in Skeat vol. 6 (935 cited, up from 695); 385 seed glosses stay unsourced and listed
  with their reason, none guessed. Glossary pages, reader, STATUS and the printed excerpt
  regenerate.
- A Nun's Priest's Prologue, Tale and Epilogue lexicon pass (#167): seven entries (*dyete*,
  *merier*, *Iust*, *casuelly*, *signified*, *Scariot*, *Iangleth*) giving the syllable count of
  forms the rules misread, each breaking no passing line in any of the 27 texts; the Nun's Priest's
  report passes 511 of 696 lines (it was 502) and its lexicon failures fall from 44 to 36. Forms
  at the end of a verse line and forms whose count varies stay listed. Every other artefact
  regenerates.
- A Monk's Prologue and Tale lexicon pass (#166): fifteen entries (*lief*, *bodies*, *guerdon*,
  *thorient*, *Iuppiter*, *Centauros*, *Arpies* and others) giving the syllable count of forms whose
  vowel pairs the rules split, each breaking no passing line in any of the 27 texts; the Monk's
  report passes 707 of 878 lines (it was 691), its lexicon failures fall from 49 to 30, and 29
  lines across the corpus are mended. Forms at the end of a verse line and forms whose count varies
  stay listed. Every other artefact regenerates.
- A Knight's Tale second lexicon pass: 35 entries for forms whose vowel pairs the rules split
  (-ie-, -io-, -eu-, -uy-) and for Skeat's I-for-J spellings, each breaking no passing line and
  leaving every rhyme classification unchanged; the Knight's Tale report passes 1,744 of 2,250
  lines (it was 1,697), its lexicon failures fall from 131 to 86, and every other artefact
  regenerates. Forms whose count varies (Theseus, Arcite, Palamon, Athenes, ioye) stay listed.
- A second edition-linked apparatus entry and committed page record Skeat's *aryve* and the
  Riverside *armee* at GP.60, alongside the manuscript readings reported by Skeat. Its source
  now cites Skeat's note to A. 60 specifically, and the static site's variants page links to it.
  Each GP.60 witness states its exact reported reading (including Harleian *ariue* and Cambridge
  *aryue* separately), the stance column shows it, and the JSON tally groups witnesses
  `by_reading` instead of implying all support Skeat's.
- A Man of Law's Tale lexicon pass: fifteen cited entries for Skeat's I-for-J spellings (Ianuarie,
  Iesu, Iape, Iolitee, Iulius and others) each breaking no passing line; the Man of Law's report
  passes 862 of 1,190 lines (it was 855), and every other text's report and page regenerates.
- The release-check virtual environment is excluded from source distributions, so a worktree-local
  `.venv-rel` cannot add absolute interpreter links that make a fresh sdist unsafe to extract.
- The tale-order integrity checks now verify all 24 recorded link-passage references against
  committed corpus lines, with the intentionally excluded spurious passage recorded explicitly.
- A daily reconstruction's `full_schedule.served_by_composer` now says whether the scheduled
  slot's teller is one the composer serves (it used to say whether the scheduled slot was the
  one picked), so saved output for some dates changes from `false` to `true`. Filtered collation
  reports recount each witness's line total, and the site check catches `URL(` and `@IMPORT`
  in any letter case. Holding Enter or Space on the reader's word-panel Close button no longer
  makes the panel flicker.
- The validator's corpus baseline for sounded -e per line now counts line-final -e as the
  passage measurement does (GP: 0.8419, was 0.3488), so the two figures are comparable; the
  report calls the rate "sounded or line-final -e per line".
- Failure diagnosis no longer credits reading Skeat's initial I as J (MLT.409 `Ioye`) with fixing
  a line when it restores the elided -e before it; filtered collation reports recount which
  witness the corpus follows.
- A `--lexicon` pronunciation is used for a word with no vowel letters, and the collation
  rebuilds GP.603's Hengwrt line from its own omission only (it now scans).
- The reader's arrow keys keep moving between words while the word panel is open, and the site
  check accepts `data:` URLs in linked stylesheets.
- Commands and generated pages now reject colliding outputs and conflicting selectors, preserve
  filtered and excerpted scholarly data, measure final -e and reconstruction support accurately,
  handle short/prose/custom inputs, and enforce the static site's offline guarantee in linked
  scripts and styles; the variants rebuild also verifies every pinned input checksum.
- The pronunciation conflict audit (#137) adds the cited rule `rhyme_stress`: a rhyme word
  whose partner rhymes only with the stress on its last full syllable (`trewely` / `I`, `Arcite`
  / `lyte`, `assent` / `Iugement`) is transcribed that way. Tales rhyme conflicts fall from 1425
  lines to 710 and coverage rises from 79.68% to 82.87%. `corpus/ipa/report.md` now gives each
  remaining conflict class the causes the audit found (25 named causes, replacing the heuristic
  label) and explains the six tokens with no rule.
- The Wife of Bath lexicon pass (#135) adds six cited entries (`owene`, `iankin`, `ioly`, `came`,
  `estaat`, `hateful`): the Wife of Bath scans 872 of 1264 lines (was 857), and 111 lines across
  the committed texts now pass, none lost.
- The General Prologue's second lexicon pass (#133) reads `parisshe` as two syllables, as Skeat
  prints "parish": the Prologue scans 680 of 860 lines (was 678) and the Wife of Bath 857 of
  1264 (was 856).
- Pronunciation reports classify the rhyme-versus-vowel-rule conflicts by their disagreeing IPA
  spans, with a heuristic label for each class; the cited `Iohn`/`John` spelling rule is used by
  the scansion as well as the IPA throughout the corpus and raises Tales coverage to 79.39%.
- Glossary seed extended to 85.92% of corpus tokens: 695 of 1,320 seed glosses now cite the entry
  of Skeat's Glossarial Index or Index of Proper Names (vol. 6, pinned by URL and SHA-256) they
  were checked against (34 added this release: alwey, child, clerk, counseil, crye, drinke, eek,
  fair, faire, fer, finde, flour, ful, hand, hond, hoste, lyf, myn, pleye, see, self, sende, seye,
  shal, sire, soule, swich, take, tale, ther, unto, wey, yeer, yeve); the remaining 625 unsourced
  seed rows are listed in `glossary_unsettled.tsv` with the reason the scan did not settle them.
  Where a form's senses come from several entries every sense is cited (`faire` also to Fair adj.,
  `ful` also to Ful adv., `hoste` also to Ost), and the status page counts only the 39 unsettled
  forms the seed does not gloss among the forms with no gloss yet.
  Glossary pages show a Source column, `chaucer gloss` a `source:` line, and the reader,
  vocabulary lists and courses show the new glosses.
- Full-length machine reconstructions for the second of the Prioress's priests (after *Handlyng
  Synne*) and the Haberdasher (after *The Tale of Beryn*), each failing no `validate-passage`
  criterion (`chaucer reconstruct-full --tale ...`).
- `chaucer --version`, printing the package version.
- `chaucer regenerate` (with `--check` and `--list`): every committed generated artefact rebuilt
  in dependency order; `CLAUDE.md`, the instructions for people and agents working here.
- Phonological transcriber, Chaucerian Middle English to syllabified IPA
  (`chaucer.middle_english.phonology`).
- Final -e scansion validator (`chaucer.middle_english.scansion`).
- Source-thread manifest (`chaucer.manifest`).
- Corpus ingestion of the whole of the Canterbury Tales from Skeat (Fragments I-X), each line
  scanned against its own metre (couplets, rhyme royal, sixain, the Monk's stanza, tail-rhyme),
  prose kept but not scanned (`chaucer.corpus`); Troilus and Criseyde Book I and fifteen short
  poems from Skeat's other volumes.
- Failure causes for every failing line and lexicon triage (`chaucer.failures`,
  `chaucer.triage`).
- Lexicon passes over the General Prologue, the Knight's Tale and the Franklin's Tale: each entry
  cited from Skeat's volumes 4 and 5 and checked to break no passing line in any committed text
  (`chaucer.middle_english.lexicon`).
- HTML scansion report and printable handwriting-practice sheet (`chaucer.render`,
  `chaucer.practice`).
- Sourced scholarly tale orders, their comparator and cited filters by genre, verse form,
  estate, link evidence and completeness (`chaucer.orders`, `chaucer.order_filters`).
- Edition-linked apparatus (one entry, GP.252b/c), variant readings for 32 General Prologue
  units, and passage validation by five separate criteria with no combined score
  (`chaucer.apparatus`, `chaucer.variants`, `chaucer.validation`).
- Hengwrt / Ellesmere collation of the General Prologue: 115 units on 108 lines
  (`chaucer.collation`).
- Reconstruction pipeline: missing-tale ledger, daily brief, evidence dossier, tale plan,
  composed and scored drafts, the daily reconstruction run and its workflow, full-length
  reconstructions and the reconstruction scoreboard (`chaucer.reconstruct`, `chaucer.compose`,
  `chaucer.daily`, `chaucer.fulltale`, `chaucer.scoreboard`). Every line is labelled machine
  reconstruction.
- `chaucer reconstruct-tale --pilgrim monk` drafts the Monk's missing slots in his own eight-line
  stanza (ababbcbc), each template's rhyme pairs cited from the committed rhyme index; the
  status page counts templates by form and no longer lists `monk_stanza` among forms not followed.
- Read-aloud reader with per-line IPA, final -e, syllable pattern, verdict, optional literal
  gloss line, synthesised playback and word panel (`chaucer.reader`, `chaucer.speech`).
- Glossary (seed covering 85.92% of tokens), vocabulary study lists per tale, rhyme index with
  the rhyme evidence for final -e (`chaucer.glossary`, `chaucer.vocabulary`, `chaucer.rhyme`).
- Pronunciation: a cited IPA line for every corpus line, 19,337 lines, 78.83% covered
  (`chaucer.pronunciation`).
- Pronunciation tables and vocabulary study lists for Troilus Book I and the short poems
  (`corpus/other/ipa/`, `corpus/other/vocabulary/`), their forms counted as new after the Tales
  in the Ellesmere order; linked from their reader pages and the site.
- Metrical profile by text and by form (`chaucer.metrics`, `chaucer.forms`).
- Sources and analogues of every tale (71 entries over 24 tales) and quoted evidence for the ten
  pilgrims who tell no tale (`chaucer.sources`).
- Every recorded uncertainty in the tale orders and the sources and analogues checked against
  five pinned public-domain printed volumes, with 73 verbatim quotations, and run by
  `chaucer sources --check` and `scripts/check_printed_sources.py` (`chaucer.printed`).
- Graded reading course through the General Prologue, 40 lessons, continued through the
  Knight's Tale, 90 lessons in Skeat's four parts (`chaucer.course`, `chaucer course --text knt`);
  the site carries both courses.
- Consistency suite: corpus, glossary, rhyme index and scansion reports agree
  (`chaucer.consistency`).
- Project status page, `docs/STATUS.md` (`chaucer.status`).
- One offline static site with its link checker (`chaucer.site`), built to `site/` and not
  committed.
- Release readiness: this changelog, `docs/RELEASING.md`, and the `release-bundle` workflow,
  which builds the wheel, the sdist and the site (with its link check) and uploads them as
  workflow artifacts without publishing anything.
- The three full-length machine reconstructions (Knight's Yeoman, Plowman, Carpenter) rewritten
  so that no line fails any `validate-passage` criterion, stress included; the scoreboard and
  status page show 0 failing lines for them.
- `chaucer build-site` now also runs an accessibility check over every page (`chaucer check-site`
  runs it alone): page language (`<html lang>`, Middle English passages marked `lang="enm"`),
  title, duplicate ids, image alt text, accessible names on form controls and buttons, heading
  levels, link text and focusable interactive elements, all counting toward the `0 problems`
  total that the release checklist requires.

### Fixed

- Findings of the automatic reviews of merged pull requests (#119): `chaucer consistency` checks
  the references of rhyme evidence that cannot decide a final -e, and checks seed forms against
  the current seed glossary; the scoreboard scores a file whose header is refused instead of
  stopping, and validates stanzaic reconstructions in their declared form; the daily
  reconstruction run regenerates the scoreboard; `reconstruct-tale` and `reconstruct --daily`
  read a surviving tale's text only for a teller who has one; `chaucer vocabulary` reads an
  explicitly given Tales file from where it was given; `chaucer course` refuses a scansion report
  made with another lexicon; `chaucer regenerate` builds with the selected root's own source,
  reports a retired output as stale and recreates a missing output folder.

### Not decided

- No license is granted (`pyproject.toml`: "Proprietary - owner decision pending"); see
  README.md, "Owner decisions open".
