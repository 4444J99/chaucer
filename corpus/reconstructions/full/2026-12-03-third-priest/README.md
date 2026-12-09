# The Thirde Preestes Tale (machine reconstruction)

**Machine reconstruction.** Machine reconstruction for study. It is not by Geoffrey Chaucer and it is not the project owner's writing. Every claim it makes about the poem must cite the sources listed in its header.

Every one of the 200 lines in `draft.txt` is machine reconstruction, written by `full-tale writer chaucer.fulltale/1 (machine-written couplets, validated by the project's instruments)` and checked by the project's instruments. None of it is Chaucer's text and none of it is the owner's writing.

- Pilgrim: Third Priest (with Prioress) (`third-priest-with-prioress`), slot `third-priest-with-prioress.outbound-1`
- Model: Gesta Romanorum (Middle English versions) (moralised tale), with 15 episodes in heroic_couplet
- check-reconstruction: accepted; 200/200 lines scan (100.00%)
- Lines copied from any committed corpus text: 0

Why this pilgrim: The sixth full reconstruction, for the third of the priests who ride with the Prioress. Their whole portrait is half a line: the Prioress has with her another nun, her chaplain, "and preestes thre" (GP.163-164), and no link in the committed corpus names any of them. Nothing individuates the third priest from the first or the second; the choice follows the General Prologue order of the three priests (gp_orders 6, 7, 8), after the Yeoman and the second priest. The tale is built after the public-domain analogue Gesta Romanorum, cited in the composition data; nothing is Chaucer's text and nothing is the project owner's writing. The claim that the three priests of GP.164 are textually debated, and that which is the Nun's Priest is not settled, is recorded as uncertain and not checked against a printed edition.

Passage validation against the whole committed corpus (17397 lines; each criterion on its own, no combined score):

| Criterion | Score | Lines failing |
|-----------|-------|---------------|
| `metre` | 1.0000 | 0 |
| `final_e` | 1.0000 | 0 |
| `rhyme` | 1.0000 | 0 |
| `vocabulary` | 1.0000 | 0 |
| `line_length` | 0.8474 | 0 |
| `stress` | 1.0000 | 0 |

0 of 200 lines fail at least one criterion; `failures.json` lists each with its reasons. The validator checks syllable count and final -e; the stress criterion checks word stress against the allowed templates, by the transcriber's heuristic stress; rhyme and vocabulary scores measure attestation in the corpus, not quality; no criterion measures authorship.

Files: `index.html` (readable page), `draft.txt` (the labelled reconstruction), `evidence.json` (evidence and the choice of pilgrim), `plan.json` (episodes and sources), `scansion.json` (every line scanned), `validation.json` (check-reconstruction and passage validation), `failures.json` (every failing line with the reason).
