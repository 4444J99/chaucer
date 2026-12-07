# The Haberdasshers Tale (machine reconstruction)

**Machine reconstruction.** Machine reconstruction for study. It is not by Geoffrey Chaucer and it is not the project owner's writing. Every claim it makes about the poem must cite the sources listed in its header.

Every one of the 204 lines in `draft.txt` is machine reconstruction, written by `full-tale writer chaucer.fulltale/1 (machine-written couplets, validated by the project's instruments)` and checked by the project's instruments. None of it is Chaucer's text and none of it is the owner's writing.

- Pilgrim: Haberdasher (`haberdasher`), slot `haberdasher.outbound-1`
- Model: The Tale of Beryn (trickster tale at law), with 12 episodes in heroic_couplet
- check-reconstruction: accepted; 204/204 lines scan (100.00%)
- Lines copied from any committed corpus text: 0

Why this pilgrim: The fifth full reconstruction, and the second for one of the five guildsmen. Their portrait (GP.361-378) is shared by all five and individuates none of them: one livery of a solemn and great fraternity (GP.363-364), knives mounted with silver and not brass (GP.366-367), each a fair burgess fit to sit on a dais in a guildhall and be an alderman (GP.369-372), and wives who like to be called madame and go first to the vigils (GP.376-377). Nothing in it distinguishes the Haberdasher from the Weaver, the Dyer or the Tapicer, so he is taken for reasons outside the portrait: he is the first of the five named (GP.361), his outbound slot is the next guildsman's slot in the default schedule (4 December 2026), and a seller of small wares fits the guildsmen's other analogue, The Tale of Beryn, a merchant's voyage and a lawsuit over his goods, now that the Carpenter has told the York Building of the Ark. The tale follows Beryn as the composition data summarises it (a wasteful burgess's son of Rome, a city of tricksters who cheat him with false claims at law, a cripple who out-argues them in court, the goods restored). The four tricks (a dice wager to drink the sea, a blind man's lent eyes, a false wife, a merchant's claim to the wares) and the cripple's answers follow the compiler's recollection of Beryn, were not checked against Furnivall and Stone's edition, and are offered as the reconstruction's own; the wares the hero carries are a haberdasher's by the reconstruction's choice, not by any source. Neither Beryn nor Geffrey is a word form of the committed corpus, so the vocabulary criterion keeps them unnamed: the young man and the halt man.

Passage validation against the whole committed corpus (17397 lines; each criterion on its own, no combined score):

| Criterion | Score | Lines failing |
|-----------|-------|---------------|
| `metre` | 1.0000 | 0 |
| `final_e` | 1.0000 | 0 |
| `rhyme` | 1.0000 | 0 |
| `vocabulary` | 1.0000 | 0 |
| `line_length` | 0.8474 | 0 |
| `stress` | 1.0000 | 0 |

0 of 204 lines fail at least one criterion; `failures.json` lists each with its reasons. The validator checks syllable count and final -e; the stress criterion checks word stress against the allowed templates, by the transcriber's heuristic stress; rhyme and vocabulary scores measure attestation in the corpus, not quality; no criterion measures authorship.

Files: `index.html` (readable page), `draft.txt` (the labelled reconstruction), `evidence.json` (evidence and the choice of pilgrim), `plan.json` (episodes and sources), `scansion.json` (every line scanned), `validation.json` (check-reconstruction and passage validation), `failures.json` (every failing line with the reason).
