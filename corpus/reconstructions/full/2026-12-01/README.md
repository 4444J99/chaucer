# The Yemannes Tale (machine reconstruction)

**Machine reconstruction.** Machine reconstruction for study. It is not by Geoffrey Chaucer and it is not the project owner's writing. Every claim it makes about the poem must cite the sources listed in its header.

Every one of the 220 lines in `draft.txt` is machine reconstruction, written by `full-tale writer chaucer.fulltale/1 (machine-written couplets, validated by the project's instruments)` and checked by the project's instruments. None of it is Chaucer's text and none of it is the owner's writing.

- Pilgrim: Yeoman (Knight's servant) (`yeoman-knights-servant`), slot `yeoman-knights-servant.outbound-1`
- Model: A Gest of Robyn Hode (outlaw romance), with 28 episodes in heroic_couplet
- check-reconstruction: accepted; 220/220 lines scan (100.00%)
- Lines copied from any committed corpus text: 0

Why this pilgrim: Of the nine pilgrims with no surviving tale, the Knight's Yeoman has the longest portrait of his own in the General Prologue (GP.101-117, seventeen lines, with ten quoted details: his green coat and hood, peacock arrows, bow, bracer, sword, buckler, dagger, Christopher medal, horn and baldric, and his calling as a forester). The guildsmen's portrait is one line longer (GP.361-378) but is shared by five men and individuates none of them; the Plowman's is thirteen lines; the two priests have one shared line. No link in the committed corpus names any of them (only the Host speaks in the links, and he is judge, not teller, under the default count), so the portrait decides. Two narrative analogues fit a yeoman forester: the Gest of Robyn Hode (a yeoman lends a knight in debt to an abbot the money to redeem his land, and is repaid) and the Tale of Gamelyn (a false sheriff, a rescue, and a judgement).

Passage validation against the whole committed corpus (17397 lines; each criterion on its own, no combined score):

| Criterion | Score | Lines failing |
|-----------|-------|---------------|
| `metre` | 1.0000 | 0 |
| `final_e` | 1.0000 | 0 |
| `rhyme` | 1.0000 | 0 |
| `vocabulary` | 1.0000 | 0 |
| `line_length` | 0.7761 | 0 |
| `stress` | 0.7045 | 65 |

65 of 220 lines fail at least one criterion; `failures.json` lists each with its reasons. The validator checks syllable count and final -e; the stress criterion checks word stress against the allowed templates, by the transcriber's heuristic stress; rhyme and vocabulary scores measure attestation in the corpus, not quality; no criterion measures authorship.

Files: `index.html` (readable page), `draft.txt` (the labelled reconstruction), `evidence.json` (evidence and the choice of pilgrim), `plan.json` (episodes and sources), `scansion.json` (every line scanned), `validation.json` (check-reconstruction and passage validation), `failures.json` (every failing line with the reason).
