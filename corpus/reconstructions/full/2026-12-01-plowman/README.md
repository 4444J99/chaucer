# The Plowmannes Tale (machine reconstruction)

**Machine reconstruction.** Machine reconstruction for study. It is not by Geoffrey Chaucer and it is not the project owner's writing. Every claim it makes about the poem must cite the sources listed in its header.

Every one of the 202 lines in `draft.txt` is machine reconstruction, written by `full-tale writer chaucer.fulltale/1 (machine-written couplets, validated by the project's instruments)` and checked by the project's instruments. None of it is Chaucer's text and none of it is the owner's writing.

- Pilgrim: Plowman (`plowman`), slot `plowman.outbound-1`
- Model: The Vision of William concerning Piers the Plowman (B-text) (allegorical exemplum), with 26 episodes in heroic_couplet
- check-reconstruction: accepted; 202/202 lines scan (100.00%)
- Lines copied from any committed corpus text: 0

Why this pilgrim: The second full reconstruction after the Knight's Yeoman. Of the nine pilgrims with no surviving tale, the Plowman has the longest portrait of his own after the Yeoman's (GP.529-541, thirteen lines: the Parson's brother, a carter of dung, a true labourer living in peace and charity, who loves God and his neighbour, threshes and ditches for the poor without hire, pays his tithes, and rides in a tabard on a mare). The guildsmen's longer portrait (GP.361-378) is shared by five men and the two priests share one line. No link in the committed corpus names him. His two public-domain analogues are both ploughman poems: Piers Plowman B, Passus VI-VII (Piers ploughs his half-acre before the pilgrimage to Truth, the wasters, Hunger, and Truth's pardon) and Pierce the Ploughmans Crede (a man seeks his Creed from the four orders of friars and is taught it by a poor ploughman in the mire); the tale follows the first and closes with the second.

Passage validation against the whole committed corpus (17397 lines; each criterion on its own, no combined score):

| Criterion | Score | Lines failing |
|-----------|-------|---------------|
| `metre` | 1.0000 | 0 |
| `final_e` | 1.0000 | 0 |
| `rhyme` | 1.0000 | 0 |
| `vocabulary` | 1.0000 | 0 |
| `line_length` | 0.8253 | 0 |
| `stress` | 0.6634 | 68 |

68 of 202 lines fail at least one criterion; `failures.json` lists each with its reasons. The validator checks syllable count and final -e; the stress criterion checks word stress against the allowed templates, by the transcriber's heuristic stress; rhyme and vocabulary scores measure attestation in the corpus, not quality; no criterion measures authorship.

Files: `index.html` (readable page), `draft.txt` (the labelled reconstruction), `evidence.json` (evidence and the choice of pilgrim), `plan.json` (episodes and sources), `scansion.json` (every line scanned), `validation.json` (check-reconstruction and passage validation), `failures.json` (every failing line with the reason).
