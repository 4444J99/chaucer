# The Carpenteres Tale (machine reconstruction)

**Machine reconstruction.** Machine reconstruction for study. It is not by Geoffrey Chaucer and it is not the project owner's writing. Every claim it makes about the poem must cite the sources listed in its header.

Every one of the 204 lines in `draft.txt` is machine reconstruction, written by `full-tale writer chaucer.fulltale/1 (machine-written couplets, validated by the project's instruments)` and checked by the project's instruments. None of it is Chaucer's text and none of it is the owner's writing.

- Pilgrim: Carpenter (`carpenter`), slot `carpenter.outbound-1`
- Model: York Plays: The Building of the Ark (craft pageant), with 26 episodes in heroic_couplet
- check-reconstruction: accepted; 204/204 lines scan (100.00%)
- Lines copied from any committed corpus text: 0

Why this pilgrim: The third full reconstruction, and the first for one of the five guildsmen (GP.361-378), whose shared portrait is the longest of the nine pilgrims with no surviving tale but individuates none of them. The composition data gives all five the same two analogues; of these, the York Building of the Ark is a craft pageant in which God teaches the aged Noah to build a ship of timber, and the Carpenter is the one guildsman whose trade it is about. The portrait supplies the frame: the common livery of a great fraternity (GP.363-364), knives mounted in silver and not brass (GP.366-367), each a fair burgess fit to sit on a dais in the guildhall and be an alderman (GP.369-372), and wives glad to be called madame and to have their mantles borne before them at vigils (GP.374-378). No link in the committed corpus names any guildsman. The Tale of Beryn, the other analogue, is a trickster tale at law and does not fit a carpenter; it is not used.

Passage validation against the whole committed corpus (17397 lines; each criterion on its own, no combined score):

| Criterion | Score | Lines failing |
|-----------|-------|---------------|
| `metre` | 1.0000 | 0 |
| `final_e` | 1.0000 | 0 |
| `rhyme` | 1.0000 | 0 |
| `vocabulary` | 1.0000 | 0 |
| `line_length` | 0.8108 | 0 |
| `stress` | 0.7255 | 56 |

56 of 204 lines fail at least one criterion; `failures.json` lists each with its reasons. The validator checks syllable count and final -e; the stress criterion checks word stress against the allowed templates, by the transcriber's heuristic stress; rhyme and vocabulary scores measure attestation in the corpus, not quality; no criterion measures authorship.

Files: `index.html` (readable page), `draft.txt` (the labelled reconstruction), `evidence.json` (evidence and the choice of pilgrim), `plan.json` (episodes and sources), `scansion.json` (every line scanned), `validation.json` (check-reconstruction and passage validation), `failures.json` (every failing line with the reason).
