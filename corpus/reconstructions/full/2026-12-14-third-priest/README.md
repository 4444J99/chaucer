# The Thridde Preestes Tale (machine reconstruction)

**Machine reconstruction.** Machine reconstruction for study. It is not by Geoffrey Chaucer and it is not the project owner's writing. Every claim it makes about the poem must cite the sources listed in its header.

Every one of the 266 lines in `draft.txt` is machine reconstruction, written by `full-tale writer chaucer.fulltale/1 (machine-written couplets, validated by the project's instruments)` and checked by the project's instruments. None of it is Chaucer's text and none of it is the owner's writing.

- Pilgrim: Third Priest (with Prioress) (`third-priest-with-prioress`), slot `third-priest-with-prioress.outbound-1`
- Model: Gesta Romanorum (Middle English versions) (exemplum), with 20 episodes in heroic_couplet
- check-reconstruction: accepted; 266/266 lines scan (100.00%)
- Lines copied from any committed corpus text: 0

Why this pilgrim: The sixth full reconstruction, and the second for one of the three priests who ride with the Prioress. Their whole portrait is half a line: the Prioress has with her another nun, her chaplain, "and preestes thre" (GP.163-164), and nothing individuates the third priest. The reading of GP.164 is disputed (the one-priest counting rule records it), so this tale stands only under the default count of three priests. The composition data gives the priests two analogues, both preachers' books; the second priest's tale takes Robert Mannyng's Handlyng Synne, so this one takes the Gesta Romanorum and its form, a tale and then a moralisation. The exemplum is "Jovinian the Proud", number XXIII, with its story and "moralite" at pages 75-87 of Sidney J. H. Herrtage (ed.), The Early English Versions of the Gesta Romanorum, Early English Text Society, Extra Series 33, London, 1879, where it is printed from MS Harley 7333 with a second version from MS Additional 9066. The number, pages and manuscripts were read in the machine text (OCR) of two Internet Archive scans of the volume (identifiers earlyenglishver00herrgoog and earlyenglishver02herrgoog) and were not checked against page images. The tale follows the plot and the main equations of the moralisation; its verse, its speeches, the priest's prologue and close and the smaller details are offered as the reconstruction's own, not as the Gesta's.

Passage validation against the whole committed corpus (17397 lines; each criterion on its own, no combined score):

| Criterion | Score | Lines failing |
|-----------|-------|---------------|
| `metre` | 1.0000 | 0 |
| `final_e` | 1.0000 | 0 |
| `rhyme` | 1.0000 | 0 |
| `vocabulary` | 1.0000 | 0 |
| `line_length` | 0.8497 | 0 |
| `stress` | 1.0000 | 0 |

0 of 266 lines fail at least one criterion; `failures.json` lists each with its reasons. The validator checks syllable count and final -e; the stress criterion checks word stress against the allowed templates, by the transcriber's heuristic stress; rhyme and vocabulary scores measure attestation in the corpus, not quality; no criterion measures authorship.

Files: `index.html` (readable page), `draft.txt` (the labelled reconstruction), `evidence.json` (evidence and the choice of pilgrim), `plan.json` (episodes and sources), `scansion.json` (every line scanned), `validation.json` (check-reconstruction and passage validation), `failures.json` (every failing line with the reason).
