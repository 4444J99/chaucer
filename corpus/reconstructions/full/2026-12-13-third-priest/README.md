# The Tale of the Third Priest (with the Prioress) (machine reconstruction)

**Machine reconstruction.** Machine reconstruction for study. It is not by Geoffrey Chaucer and it is not the project owner's writing. Every claim it makes about the poem must cite the sources listed in its header.

Every one of the 210 lines in `draft.txt` is machine reconstruction, written by `full-tale writer chaucer.fulltale/1 (machine-written couplets, validated by the project's instruments)` and checked by the project's instruments. None of it is Chaucer's text and none of it is the owner's writing.

- Pilgrim: Third Priest (with Prioress) (`third-priest-with-prioress`), slot `third-priest-with-prioress.outbound-1`
- Model: Gesta Romanorum (Middle English versions) (moral exemplum), with 105 episodes in heroic_couplet
- check-reconstruction: accepted; 210/210 lines scan (100.00%)
- Lines copied from any committed corpus text: 0

Why this pilgrim: Of the nine pilgrims with no surviving tale, the two priests ride with the Prioress and share one General Prologue line (GP.163-164), counted as three under the portraits counting rule. No link in the committed corpus names the third priest, so the portrait and the analogues decide. The public-domain analogue is the Gesta Romanorum, a collection of short tales set under an emperor of Rome, each followed by a moralisation read as an allegory for preaching.

Passage validation against the whole committed corpus (17397 lines; each criterion on its own, no combined score):

| Criterion | Score | Lines failing |
|-----------|-------|---------------|
| `metre` | 1.0000 | 0 |
| `final_e` | 1.0000 | 0 |
| `rhyme` | 1.0000 | 0 |
| `vocabulary` | 1.0000 | 0 |
| `line_length` | 0.8496 | 0 |
| `stress` | 1.0000 | 0 |

0 of 210 lines fail at least one criterion; `failures.json` lists each with its reasons. The validator checks syllable count and final -e; the stress criterion checks word stress against the allowed templates, by the transcriber's heuristic stress; rhyme and vocabulary scores measure attestation in the corpus, not quality; no criterion measures authorship.

Files: `index.html` (readable page), `draft.txt` (the labelled reconstruction), `evidence.json` (evidence and the choice of pilgrim), `plan.json` (episodes and sources), `scansion.json` (every line scanned), `validation.json` (check-reconstruction and passage validation), `failures.json` (every failing line with the reason).
