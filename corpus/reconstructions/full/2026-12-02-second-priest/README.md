# The Seconde Preestes Tale (machine reconstruction)

**Machine reconstruction.** Machine reconstruction for study. It is not by Geoffrey Chaucer and it is not the project owner's writing. Every claim it makes about the poem must cite the sources listed in its header.

Every one of the 200 lines in `draft.txt` is machine reconstruction, written by `full-tale writer chaucer.fulltale/1 (machine-written couplets, validated by the project's instruments)` and checked by the project's instruments. None of it is Chaucer's text and none of it is the owner's writing.

- Pilgrim: Second Priest (with Prioress) (`second-priest-with-prioress`), slot `second-priest-with-prioress.outbound-1`
- Model: Handlyng Synne: the dancers of Colbek (exemplum), with 15 episodes in heroic_couplet
- check-reconstruction: accepted; 197/200 lines scan (98.50%)
- Lines copied from any committed corpus text: 0

Why this pilgrim: The fourth full reconstruction, and the first for one of the three priests who ride with the Prioress. Their whole portrait is half a line: the Prioress has with her another nun, her chaplain, "and preestes thre" (GP.163-164), and no link in the committed corpus names any of them (the Nun's Priest, who does tell a tale, is named only in the links). Nothing individuates the second priest from the third, so the second is taken because his outbound slot is the first of theirs in the default schedule (2 December 2026, after the Knight's Yeoman). The reading of GP.164 is disputed (the one-priest counting rule records it), so this tale stands only under the default count of three priests. The composition data gives the priests two analogues, both preachers' books: Robert Mannyng's Handlyng Synne, whose exemplum of the dancers of Colbek (carollers in a churchyard on Christmas Eve, cursed by the priest at his mass to dance for a year) is a priest's own story about the holy day, and the Gesta Romanorum, whose form (a tale, then a moralisation that reads it as allegory) shapes the close. The tale follows the Colbek exemplum as the composition data summarises it; the further details (the priest's daughter in the ring and her brother, the dancers sinking to the knee and the waist, the bishop's absolution, the five who live and shake) follow the compiler's recollection of the exemplum, were not checked against Furnivall's edition, and are offered as the reconstruction's own, not as Mannyng's.

Passage validation against the whole committed corpus (17397 lines; each criterion on its own, no combined score):

| Criterion | Score | Lines failing |
|-----------|-------|---------------|
| `metre` | 0.9850 | 3 |
| `final_e` | 1.0000 | 0 |
| `rhyme` | 1.0000 | 0 |
| `vocabulary` | 1.0000 | 0 |
| `line_length` | 0.8588 | 0 |
| `stress` | 0.9600 | 8 |

11 of 200 lines fail at least one criterion; `failures.json` lists each with its reasons. The validator checks syllable count and final -e; the stress criterion checks word stress against the allowed templates, by the transcriber's heuristic stress; rhyme and vocabulary scores measure attestation in the corpus, not quality; no criterion measures authorship.

Files: `index.html` (readable page), `draft.txt` (the labelled reconstruction), `evidence.json` (evidence and the choice of pilgrim), `plan.json` (episodes and sources), `scansion.json` (every line scanned), `validation.json` (check-reconstruction and passage validation), `failures.json` (every failing line with the reason).
