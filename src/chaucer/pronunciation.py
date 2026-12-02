"""A cited, rule-traced IPA line for every corpus line (London English, c. 1400).

The word transcriber (:mod:`chaucer.middle_english.phonology`) already reads a Chaucerian
spelling into syllabified IPA by fixed rules. This module makes those rules explicit and cited,
applies them to whole lines with the scansion's final -e decisions, and lists the lines where the
rules disagree instead of choosing for them.

**Rules.** :data:`RULES` names every decision the transcriber makes: each consonant spelling
(``kn-`` [kn], ``wr-`` [wr], ``gh`` [ç] or [x], ``ng`` [ŋg], ...), each vowel spelling with its
value before the Great Vowel Shift (``ou`` [uː], not [au]; long ``i`` [iː], not [ai]; ``ee`` [eː],
not [iː]), vowel quantity from syllable shape, word stress, the unstressed inflexional schwa, and
the final -e as the scansion treats it (sounded, elided before a vowel or a weak or silent h, kept
at the line end). Every rule carries one or more :data:`SOURCES` with a locator naming the topic in
that work. :func:`trace_word` assigns a rule to every grapheme of a word and checks that the rule's
stated output is the piece the transcriber actually produced; a mismatch raises
:class:`PronunciationError`, so the catalogue cannot drift from the engine. A word with a lexicon
pronunciation is traced to the ``lexicon`` rule (the entry's own comment in
:mod:`chaucer.middle_english.lexicon` gives its authority).

One rule is applied here on top of the transcriber: the initial ``h`` of the French words the
scansion already treats as vowel-initial (``honour``, ``hostelrye``, ...) is silent in the line
IPA, so the transcription and the elision rule say the same thing.

**Lines.** :func:`transcribe_line` scans the line (:func:`chaucer.middle_english.scan_line`) and
writes each word as spoken there (:func:`chaucer.speech.spoken_ipa`): an elided final -e is
dropped and the word is joined to the next by ``‿``. Prose rows (Melibee, the Parson's Tale, the
Retraction) are transcribed by the same word rules and the same elision rules; they have no metre,
so nothing can test their final -e against a line length.

**Conflicts, not guesses.** A line is listed, with the reason, when the rules disagree:

``final_e_vs_metre``
    the elision rules and the metre disagree: the verse line fails its metre, and changing the
    status of a medial final -e would move its count towards the target (a sounded -e in a line
    that is too long, an elided one in a line that is too short). Those -e's are written ``(ə)``:
    the rules do not settle them, and the transcription does not pretend they do.
``rhyme_vs_vowel_rules``
    the two words of a rhyme pair end in different sounds under every reading of their final
    -e (:func:`chaucer.rhyme.classify` finds no rhyme): the rhyme says one sound and the spelling
    rules give two. Both lines are listed with their partner.
``no_rule``
    a token no rule can read (a word with no vowel letter, such as a numeral or an abbreviation);
    it is left in its spelling between angle brackets.

A line with none of these is *covered*: every token has its IPA from a cited rule or a lexicon
entry, and its final -e's are decided. A verse line that fails its metre for some other reason
(a headless line, a lexicon gap) keeps its transcription and is marked ``fail`` in the metre
column; its pronunciation is not in conflict.

Outputs are deterministic (sorted keys, no timestamps, SHA-256 of each input text): one TSV per
text, ``conflicts.tsv``, ``pronunciation_report.json`` and ``report.md`` with the coverage per tale.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from .corpus import PROSE, CorpusLine, rhyme_pairs
from .middle_english.lexicon import LexEntry, Lexicon, merge
from .middle_english.phonology import (
    ROMANCE_ENDING,
    UNSTRESSED_PREFIXES,
    VOWEL_DIGRAPHS,
    WORD_RE,
    Syllable,
    Unit,
    _consonant_ipa,
    _vowel_ipa,
    analyze,
    assign_stress,
    normalize,
    syllabify,
    tokenize,
)
from .middle_english.scansion import (
    ABSENT,
    ELIDED_H,
    ELIDED_VOWEL,
    LINE_END,
    PRONOUNCED,
    SILENT_H_WORDS,
    scan_line,
    validate,
)
from .rhyme import NO_IPA_RHYME, classify, ending
from .speech import is_elided, spoken_ipa

SCHEMA = "chaucer.pronunciation/1"

FINAL_E_VS_METRE = "final_e_vs_metre"
RHYME_VS_VOWEL_RULES = "rhyme_vs_vowel_rules"
NO_RULE = "no_rule"
CONFLICT_KINDS = (FINAL_E_VS_METRE, RHYME_VS_VOWEL_RULES, NO_RULE)
SPELLING_VARIANTS: Lexicon = {
    # Skeat uses both "Iohn" and "John" for the Miller's-Tale carpenter (vol. 4, pp. 97,
    # 102), and "Iohn" throughout the Reeve's Tale (pp. 117-125), where the name repeatedly
    # rhymes with anon/gon/on. Checked in the pinned 1900 volume 4 (SHA-256 2506000b...0db).
    "iohn": LexEntry(ipa="dʒɔːn", core=1, final_e=False),
    "john": LexEntry(ipa="dʒɔːn", core=1, final_e=False),
}
CONFLICT_DEFINITIONS = {
    FINAL_E_VS_METRE: "the verse line fails its metre and a medial final -e, read the other way, "
    "would move its syllable count towards the target: the elision rules and the metre disagree, "
    "so those -e's are written (ə)",
    RHYME_VS_VOWEL_RULES: "the line's rhyme word and its partner end in different sounds under "
    "every reading of their final -e: the rhyme says one sound, the spelling rules give two",
    NO_RULE: "a token with no vowel letter (a numeral or abbreviation): no rule reads it, and it "
    "is left in its spelling between angle brackets",
}

OK = "ok"
CONFLICT = "conflict"
PASS = "pass"
FAIL = "fail"


class PronunciationError(ValueError):
    """Raised when the rule catalogue and the transcriber disagree, or for unusable input."""


@dataclass(frozen=True)
class Source:
    """One scholarly work cited by the rules."""

    key: str
    citation: str


SOURCES: tuple[Source, ...] = (
    Source(
        "kokeritz",
        "Helge Kökeritz, A Guide to Chaucer's Pronunciation, Stockholm: Almqvist & Wiksell, 1954; "
        "repr. Toronto: University of Toronto Press for the Medieval Academy of America "
        "(Medieval Academy Reprints for Teaching 3), 1978.",
    ),
    Source(
        "davis",
        "Norman Davis, 'Language and Versification', in Larry D. Benson (gen. ed.), The Riverside "
        "Chaucer, 3rd ed., Boston: Houghton Mifflin, 1987, pp. xxv-xli.",
    ),
    Source(
        "skeat",
        "W. W. Skeat (ed.), The Complete Works of Geoffrey Chaucer, vol. 5, Notes to the "
        "Canterbury Tales, 2nd ed., Oxford: Clarendon Press, 1900.",
    ),
    Source(
        "skeat_text",
        "W. W. Skeat (ed.), The Complete Works of Geoffrey Chaucer, vol. 4, The "
        "Canterbury Tales, 2nd ed., Oxford: Clarendon Press, 1900.",
    ),
    Source(
        "tenbrink",
        "Bernhard ten Brink, The Language and Metre of Chaucer, 2nd ed. rev. Friedrich Kluge, "
        "trans. M. Bentinck Smith, London: Macmillan, 1901.",
    ),
    Source(
        "jordan",
        "Richard Jordan, Handbook of Middle English Grammar: Phonology, trans. and rev. Eugene "
        "Joseph Crook, The Hague: Mouton, 1974.",
    ),
    Source(
        "dobson",
        "E. J. Dobson, English Pronunciation 1500-1700, 2nd ed., 2 vols, Oxford: Clarendon "
        "Press, 1968.",
    ),
    Source(
        "minkova2014",
        "Donka Minkova, A Historical Phonology of English, Edinburgh: Edinburgh University "
        "Press, 2014.",
    ),
    Source(
        "minkova1991",
        "Donka Minkova, The History of Final Vowels in English: The Sound of Muting, Berlin: "
        "Mouton de Gruyter, 1991.",
    ),
    Source(
        "burnley",
        "J. D. Burnley, A Guide to Chaucer's Language, London: Macmillan, 1983.",
    ),
)
SOURCE_KEYS = frozenset(s.key for s in SOURCES)


@dataclass(frozen=True)
class Rule:
    """One explicit rule: what it reads, what it writes, and where the claim comes from.

    ``outputs`` is the set of IPA pieces the rule may produce for one grapheme (``None`` for a
    word- or line-level rule, or one whose output is the letter itself). ``cites`` pairs a
    :data:`SOURCES` key with a locator naming the topic in that work.
    """

    id: str
    category: str  # consonant, vowel, quantity, stress, final_e, word
    reads: str
    writes: str
    cites: tuple[tuple[str, str], ...]
    outputs: frozenset[str] | None = None
    note: str = ""


def _r(rid, category, reads, writes, cites, outputs=None, note=""):
    return Rule(
        rid,
        category,
        reads,
        writes,
        tuple(cites),
        frozenset(outputs) if outputs is not None else None,
        note,
    )


_PRE_GVS = "long vowels before the Great Vowel Shift"
_CONS = "consonants"

RULES: tuple[Rule, ...] = (
    # ------------------------------------------------------------- consonant clusters
    _r(
        "kn",
        "consonant",
        "word-initial kn",
        "[kn]: the k is pronounced",
        [
            ("kokeritz", _CONS + ": initial kn, gn, wr"),
            ("dobson", "loss of [k] in initial kn- (not before the seventeenth century)"),
            ("minkova2014", "simplification of initial clusters kn-, gn-, wr-"),
        ],
        {"kn"},
    ),
    _r(
        "gn",
        "consonant",
        "word-initial gn",
        "[gn]: the g is pronounced",
        [
            ("kokeritz", _CONS + ": initial kn, gn, wr"),
            ("dobson", "loss of [g] in initial gn-"),
        ],
        {"gn"},
    ),
    _r(
        "wr",
        "consonant",
        "word-initial wr",
        "[wr]: the w is pronounced",
        [
            ("kokeritz", _CONS + ": initial kn, gn, wr"),
            ("dobson", "loss of [w] in initial wr-"),
            ("minkova2014", "simplification of initial clusters kn-, gn-, wr-"),
        ],
        {"wr"},
    ),
    _r(
        "gh_palatal",
        "consonant",
        "gh after a front vowel (i, y, e, ei, ey, ee, ea)",
        "[ç], as in German ich",
        [
            ("kokeritz", _CONS + ": gh"),
            ("jordan", "ME [x] and its palatal variant [ç]"),
            ("davis", "pronunciation: consonants, gh"),
        ],
        {"ç"},
    ),
    _r(
        "gh_velar",
        "consonant",
        "gh after a back vowel or a diphthong ending in u",
        "[x], as in German Bach",
        [
            ("kokeritz", _CONS + ": gh"),
            ("jordan", "ME [x] and its palatal variant [ç]"),
            ("davis", "pronunciation: consonants, gh"),
        ],
        {"x"},
    ),
    _r(
        "ng",
        "consonant",
        "ng",
        "[ŋg]: the g is pronounced after the velar nasal",
        [
            ("kokeritz", _CONS + ": ng"),
            ("dobson", "loss of [g] after [ŋ]"),
            ("minkova2014", "post-nasal [g] in ME [ŋg]"),
        ],
        {"ŋg"},
    ),
    _r(
        "wh",
        "consonant",
        "wh",
        "[hw]",
        [("kokeritz", _CONS + ": wh"), ("jordan", "OE hw- in ME")],
        {"hw"},
    ),
    _r(
        "ch",
        "consonant",
        "ch, tch",
        "[tʃ]",
        [("kokeritz", _CONS + ": ch"), ("davis", "pronunciation: consonants")],
        {"tʃ"},
    ),
    _r(
        "sh",
        "consonant",
        "sh",
        "[ʃ]",
        [("kokeritz", _CONS + ": sh"), ("davis", "pronunciation: consonants")],
        {"ʃ"},
    ),
    _r(
        "th_voiced",
        "consonant",
        "th between vowels, or initial in a pronoun, article or particle (the, that, thou...)",
        "[ð]",
        [("kokeritz", _CONS + ": th"), ("jordan", "voicing of fricatives between voiced sounds")],
        {"ð"},
    ),
    _r(
        "th_voiceless",
        "consonant",
        "th elsewhere",
        "[θ]",
        [("kokeritz", _CONS + ": th"), ("jordan", "voicing of fricatives between voiced sounds")],
        {"θ"},
    ),
    _r(
        "s_voiced",
        "consonant",
        "single s between vowels",
        "[z]",
        [("kokeritz", _CONS + ": s"), ("jordan", "voicing of fricatives between voiced sounds")],
        {"z"},
    ),
    _r(
        "s_voiceless",
        "consonant",
        "s elsewhere",
        "[s]",
        [("kokeritz", _CONS + ": s")],
        {"s"},
    ),
    _r(
        "c_soft",
        "consonant",
        "c before e, i, y",
        "[s] (French c)",
        [("kokeritz", _CONS + ": c"), ("davis", "pronunciation: consonants")],
        {"s"},
    ),
    _r(
        "c_hard",
        "consonant",
        "c elsewhere",
        "[k]",
        [("kokeritz", _CONS + ": c"), ("davis", "pronunciation: consonants")],
        {"k"},
    ),
    _r(
        "g_soft",
        "consonant",
        "g before e, i, y",
        "[dʒ] (French and palatalised g)",
        [("kokeritz", _CONS + ": g"), ("davis", "pronunciation: consonants")],
        {"dʒ"},
        note="native words with [g] before e or i (gete, gilt) are read [dʒ] unless the "
        "lexicon enters them",
    ),
    _r(
        "g_hard",
        "consonant",
        "g elsewhere",
        "[g]",
        [("kokeritz", _CONS + ": g")],
        {"g"},
    ),
    _r(
        "geminate",
        "consonant",
        "a doubled consonant letter (sonne, alle)",
        "a long consonant, closing one syllable and opening the next",
        [
            ("kokeritz", _CONS + ": double consonants"),
            ("minkova2014", "ME geminates and degemination"),
        ],
    ),
    _r(
        "r",
        "consonant",
        "r in every position",
        "[r], trilled or tapped; never silent after a vowel",
        [("kokeritz", _CONS + ": r"), ("davis", "pronunciation: consonants")],
        {"r"},
    ),
    _r(
        "h",
        "consonant",
        "h in native words",
        "[h]",
        [("kokeritz", _CONS + ": h"), ("davis", "pronunciation: consonants")],
        {"h"},
        note="weak function words (he, him, hir, hath...) keep [h] in the transcription; "
        "their h is only weak enough to let a final -e elide (rule e_elided_h)",
    ),
    _r(
        "h_silent",
        "consonant",
        "initial h of French loans the scansion treats as vowel-initial (honour, hostelrye...)",
        "silent",
        [
            ("kokeritz", _CONS + ": h in French loans"),
            ("skeat", "Introduction § 19: elision before a silent h"),
        ],
        {"h"},
        note="the transcriber writes [h]; the line IPA drops it",
    ),
    _r(
        "other_digraph",
        "consonant",
        "qu, ph, ck",
        "[kw], [f], [k]",
        [("kokeritz", _CONS), ("davis", "pronunciation: consonants")],
        {"kw", "f", "k"},
    ),
    _r(
        "x",
        "consonant",
        "x",
        "[ks]",
        [("kokeritz", _CONS + ": x")],
        {"ks"},
    ),
    _r(
        "j",
        "consonant",
        "j",
        "[dʒ]",
        [("kokeritz", _CONS + ": j"), ("davis", "pronunciation: consonants")],
        {"dʒ"},
    ),
    _r(
        "y_glide",
        "consonant",
        "y (or ȝ) before a vowel at the start of a word",
        "[j]",
        [("kokeritz", _CONS + ": y, ȝ"), ("davis", "pronunciation: consonants")],
        {"j"},
    ),
    _r(
        "plain_consonant",
        "consonant",
        "b d f k l m n p t v w z",
        "the consonant the letter has in Modern English",
        [("kokeritz", _CONS), ("davis", "pronunciation: consonants")],
    ),
    # ------------------------------------------------------------------- vowels
    _r(
        "short_vowel",
        "vowel",
        "a, e, i/y, o, u in a closed or unstressed syllable",
        "[a] [ɛ] [ɪ] [ɔ] [ʊ]",
        [
            ("kokeritz", "short vowels"),
            ("davis", "pronunciation: short vowels"),
            ("burnley", "the vowel system of Chaucer's London English"),
        ],
        {"a", "ɛ", "ɪ", "ɔ", "ʊ"},
    ),
    _r(
        "minim_o",
        "vowel",
        "o before v or a doubled n or m (love, sonne, somme)",
        "[ʊ]: the scribal o written for u beside minim letters",
        [
            ("kokeritz", "short u spelled o"),
            ("jordan", "o for u next to minims"),
            ("burnley", "spelling: o for u"),
        ],
        {"ʊ"},
    ),
    _r(
        "open_syllable_lengthening",
        "quantity",
        "stressed a, e, i/y, o in an open syllable of a word of two or more syllables",
        "[aː] [ɛː] [iː] [ɔː]: long, at their values " + _PRE_GVS + " ([aː] not [eɪ], "
        "[iː] not [aɪ])",
        [
            ("jordan", "lengthening of short vowels in open syllables"),
            ("minkova2014", "Middle English open syllable lengthening"),
            ("kokeritz", "long vowels: ā, ę̄, ī, ǭ"),
        ],
        {"aː", "ɛː", "iː", "ɔː"},
        note="the spelling cannot show whether a lengthened e or o is open or close; the rule "
        "writes the open vowel, which is the regular outcome of lengthening",
    ),
    _r(
        "french_u",
        "vowel",
        "stressed u in an open syllable of a word of two or more syllables (nature, vertu)",
        "[yː], the French front rounded vowel",
        [("kokeritz", "French ü"), ("davis", "pronunciation: long vowels, French u")],
        {"yː"},
    ),
    _r(
        "open_monosyllable",
        "quantity",
        "a vowel letter ending a word of one syllable (so, ye, I)",
        "long: [aː] [eː] [iː] [oː] [uː]",
        [("kokeritz", "long vowels"), ("jordan", "lengthening in monosyllables")],
        {"aː", "eː", "iː", "oː", "uː"},
    ),
    _r(
        "ee",
        "vowel",
        "ee",
        "[eː], the close long e (not yet [iː])",
        [
            ("kokeritz", "long vowels: close ē and open ę̄"),
            ("davis", "pronunciation: long vowels"),
            ("minkova2014", "the Great Vowel Shift: ME [eː] > [iː] later"),
        ],
        {"eː"},
        note="Chaucer's ee also spells the open [ɛː] (heeth); the spelling cannot tell them "
        "apart, and the rule writes the close vowel",
    ),
    _r(
        "oo",
        "vowel",
        "oo",
        "[oː], the close long o (not yet [uː])",
        [
            ("kokeritz", "long vowels: close ō and open ǭ"),
            ("davis", "pronunciation: long vowels"),
            ("minkova2014", "the Great Vowel Shift: ME [oː] > [uː] later"),
        ],
        {"oː"},
        note="oo also spells the open [ɔː] (hooly); the spelling cannot tell them apart",
    ),
    _r(
        "ea",
        "vowel",
        "ea",
        "[ɛː]",
        [("kokeritz", "long vowels: open ę̄"), ("davis", "pronunciation: long vowels")],
        {"ɛː"},
    ),
    _r(
        "ou",
        "vowel",
        "ou (French spelling of the long u)",
        "[uː] (not yet [aʊ]: hous is [huːs])",
        [
            ("kokeritz", "long vowels: ū spelled ou, ow"),
            ("davis", "pronunciation: long vowels"),
            ("minkova2014", "the Great Vowel Shift: ME [uː] > [aʊ] later"),
        ],
        {"uː"},
    ),
    _r(
        "diphthong",
        "vowel",
        "ai/ay, ei/ey, au/aw, ow, eu/ew, oi/oy",
        "[ai] [ɛi] [au] [ou] [ɛu] [ɔi]",
        [
            ("kokeritz", "diphthongs"),
            ("davis", "pronunciation: diphthongs"),
            ("jordan", "the ME diphthongs"),
        ],
        {"ai", "ɛi", "au", "ou", "ɛu", "ɔi"},
        note="ow spells both [ou] (knowe) and the long [uː] (now, toun); the rule writes [ou]",
    ),
    _r(
        "unstressed_inflection",
        "vowel",
        "e in a final unstressed -es, -ed, -en, -eth, -er syllable",
        "[ə], always counted (never elided)",
        [
            ("tenbrink", "inflexional endings in the metre"),
            ("skeat", "Introduction § 19: -es, -ed, -en counted as syllables"),
            ("kokeritz", "unstressed vowels"),
        ],
        {"ə"},
    ),
    # ------------------------------------------------------------------- stress
    _r(
        "stress_initial",
        "stress",
        "a native word of two or more syllables",
        "stress on the first syllable",
        [("tenbrink", "word accent: Germanic words"), ("minkova2014", "Germanic stress rule")],
    ),
    _r(
        "stress_prefix",
        "stress",
        "a word beginning with an unstressed prefix (be-, y-, en-, in-, de-, re-, con-, ex-, a-)",
        "stress on the syllable after the prefix",
        [("tenbrink", "word accent: prefixes"), ("minkova2014", "prefixal stress")],
    ),
    _r(
        "stress_romance",
        "stress",
        "a Romance ending (-ure, -age, -ye, -ioun, -our, -ice, -tu...)",
        "stress on the last full (non-schwa) syllable, as in French",
        [
            ("tenbrink", "word accent: Romance words"),
            ("kokeritz", "stress of French loans"),
            ("minkova2014", "Romance stress in ME"),
        ],
    ),
    _r(
        "monosyllable",
        "stress",
        "a word of one syllable",
        "no word stress marked; its stress depends on its place in the line",
        [("tenbrink", "word accent: monosyllables in the verse")],
    ),
    # ------------------------------------------------------------------- final -e
    _r(
        "e_sounded",
        "final_e",
        "a medial final -e before a consonant (other than a weak or silent h)",
        "[ə], sounded and counted",
        [
            ("skeat", "Introduction § 19: final -e sounded before a consonant"),
            ("tenbrink", "final -e in the metre"),
            ("minkova1991", "final -e in Chaucer's verse"),
        ],
        {"ə"},
    ),
    _r(
        "e_elided_vowel",
        "final_e",
        "a final -e before a word beginning with a vowel",
        "elided: no [ə], the word joined to the next (‿)",
        [
            ("skeat", "Introduction § 19: final -e elided before a vowel"),
            ("tenbrink", "elision"),
            ("davis", "versification: elision of final -e"),
        ],
        {"ə"},
    ),
    _r(
        "e_elided_h",
        "final_e",
        "a final -e before a weak h (he, him, his, hir, hem, hath, have, hadde...) or a silent h",
        "elided: no [ə], the word joined to the next (‿)",
        [
            ("skeat", "Introduction § 19: final -e elided before h in weak words"),
            ("tenbrink", "elision before h"),
            ("davis", "versification: elision of final -e"),
        ],
        {"ə"},
    ),
    _r(
        "e_line_end",
        "final_e",
        "a final -e at the end of a verse line",
        "[ə], sounded: the feminine ending",
        [
            ("skeat", "Introduction § 19: final -e at the end of the line"),
            ("tenbrink", "feminine rhymes"),
            ("minkova1991", "final -e in rhyme"),
        ],
        {"ə"},
    ),
    _r(
        "e_prose",
        "final_e",
        "a final -e at the end of a prose row, or medial in prose before a consonant",
        "[ə], sounded: the elision rules apply in prose, but no metre tests the count",
        [("minkova1991", "final -e outside verse"), ("davis", "grammar: final -e")],
        {"ə"},
    ),
    # ------------------------------------------------------------------- word-level
    _r(
        "lexicon_spelling_variant",
        "word",
        "Iohn and John, Skeat's two spellings of the same name",
        "[dʒɔːn]: initial I is consonantal J and h is not a separate sound",
        [("skeat_text", "vol. 4, pp. 97, 102 and 117-125")],
        note="checked against the pinned 1900 volume 4; the entry is used in every position, "
        "not only in the rhymes with anon, gon and on",
    ),
    _r(
        "lexicon",
        "word",
        "a word with a pronunciation in the project lexicon",
        "the lexicon's IPA (syncope, French stress, homographs, clipped -e)",
        [("skeat", "Introduction §§ 19-21 and the notes cited at each lexicon entry")],
        note="each entry in middle_english/lexicon.py names its own authority",
    ),
    _r(
        "syncope",
        "word",
        "a word whose lexicon entry counts fewer syllables than the spelling shows (loved)",
        "the unstressed schwa not counted is not written",
        [
            ("skeat", "Introduction § 19: syncope of -ed, -es and medial e"),
            ("tenbrink", "slurring and syncope"),
        ],
    ),
)
RULE_BY_ID = {r.id: r for r in RULES}
if len(RULE_BY_ID) != len(RULES):  # pragma: no cover - guarded by a test as well
    raise PronunciationError("duplicate rule id")
for _rule in RULES:
    for _key, _ in _rule.cites:
        if _key not in SOURCE_KEYS:  # pragma: no cover
            raise PronunciationError(f"rule {_rule.id} cites unknown source {_key!r}")

_E_STATUS_RULE = {
    PRONOUNCED: "e_sounded",
    ELIDED_VOWEL: "e_elided_vowel",
    ELIDED_H: "e_elided_h",
    LINE_END: "e_line_end",
}
_FRONT = frozenset({"e", "i", "y", "ei", "ey", "ee", "ea"})
_DIPHTHONGS = frozenset({"ai", "ay", "ei", "ey", "au", "aw", "ow", "eu", "ew", "oi", "oy"})
_PLAIN = frozenset("bdfklmnptvwz")


# --------------------------------------------------------------------------- word tracing


@dataclass(frozen=True)
class Step:
    """One grapheme of a word, the rule that read it and the IPA piece it gave."""

    graph: str
    rule: str
    ipa: str


@dataclass(frozen=True)
class WordTrace:
    """A word's rules: one step per grapheme (none for a lexicon word) and its stress rule."""

    word: str
    ipa: str
    steps: tuple[Step, ...]
    stress: str | None  # a stress rule id, or None for a lexicon word / a word with no vowel
    from_lexicon: bool
    no_rule: bool  # no vowel letter: nothing reads the token
    variant: bool = False  # the entry is one of SPELLING_VARIANTS, not a caller's override

    @property
    def rules(self) -> list[str]:
        """The rule ids used, in first-use order."""
        out: list[str] = []
        ids = [s.rule for s in self.steps]
        if self.from_lexicon:
            ids.insert(0, "lexicon")
        if self.variant:
            ids.insert(0, "lexicon_spelling_variant")
        if self.stress:
            ids.append(self.stress)
        for rid in ids:
            if rid not in out:
                out.append(rid)
        return out


def _consonant_rule(idx: int, units: list[Unit], word: str) -> str:
    u = units[idx]
    text = u.text
    prev = units[idx - 1] if idx > 0 else None
    if u.split is not None and text != "ng":
        return "geminate"
    if text in ("kn", "gn", "wr", "ng", "wh", "sh", "x", "j", "r"):
        return text
    if text in ("ch", "tch"):
        return "ch"
    if text == "gh":
        return "gh_palatal" if prev is not None and prev.text in _FRONT else "gh_velar"
    if text in ("qu", "ph", "ck"):
        return "other_digraph"
    if text == "y":
        return "y_glide"
    if text == "h":
        return "h_silent" if idx == 0 and word in SILENT_H_WORDS else "h"
    piece = _consonant_ipa(idx, units, word)
    if text == "th":
        return "th_voiced" if piece == "ð" else "th_voiceless"
    if text == "s":
        return "s_voiced" if piece == "z" else "s_voiceless"
    if text == "c":
        return "c_soft" if piece == "s" else "c_hard"
    if text == "g":
        return "g_soft" if piece == "dʒ" else "g_hard"
    if text in _PLAIN:
        return "plain_consonant"
    raise PronunciationError(f"no consonant rule for {text!r} in {word!r}")


def _vowel_rule(idx: int, units: list[Unit], syl: Syllable, multi: bool, piece: str) -> str:
    u = units[idx]
    if u.final_e:
        return "e_sounded"  # replaced by the scansion's decision at the line level
    if u.text in VOWEL_DIGRAPHS:
        if u.text in _DIPHTHONGS:
            return "diphthong"
        return u.text
    if syl.schwa:
        return "unstressed_inflection"
    if piece == "ʊ" and u.text == "o":
        return "minim_o"
    if syl.stressed and syl.is_open:
        if not multi:
            return "open_monosyllable"
        if u.text == "u":
            return "french_u"
        return "open_syllable_lengthening"
    return "short_vowel"


def _stress_rule(syllables: list[Syllable]) -> str:
    if len(syllables) == 1:
        return "monosyllable"
    spelling = "".join(s.spelling for s in syllables)
    if ROMANCE_ENDING.search(spelling):
        return "stress_romance"
    if syllables[0].spelling in UNSTRESSED_PREFIXES:
        return "stress_prefix"
    return "stress_initial"


def _check(rule: str, piece: str, graph: str, word: str) -> None:
    r = RULE_BY_ID[rule]
    if r.outputs is not None and piece not in r.outputs:
        raise PronunciationError(
            f"rule {rule} cannot write {piece!r} (for {graph!r} in {word!r}); "
            f"it writes {sorted(r.outputs)}"
        )
    if r.outputs is None and rule in ("geminate", "plain_consonant") and piece != graph[:1]:
        raise PronunciationError(f"rule {rule} wrote {piece!r} for {graph!r} in {word!r}")


def effective_lexicon(lexicon: Lexicon | None = None) -> Lexicon:
    """The lexicon every transcription uses: the default lexicon, then :data:`SPELLING_VARIANTS`,
    then the caller's entries, so a caller's entry overrides a built-in spelling variant.

    Scansion, word traces and rhyme endings all read this one lexicon, so a line's syllable
    count, its final -e decisions and its IPA describe the same pronunciation.
    """
    if isinstance(lexicon, _EffectiveLexicon):
        return lexicon
    out = _EffectiveLexicon(merge(None))
    out.update(SPELLING_VARIANTS)
    out.update({k.lower(): v for k, v in (lexicon or {}).items()})
    return out


class _EffectiveLexicon(dict):
    """A lexicon already built by :func:`effective_lexicon` (passed down without a copy)."""


def trace_word(word: str, lexicon: Lexicon | None = None) -> WordTrace:
    """The rules that give ``word`` its transcription, one per grapheme.

    Each rule's stated output is checked against the transcriber's piece for that grapheme; a
    disagreement raises :class:`PronunciationError`.
    """
    lex = effective_lexicon(lexicon)
    norm = normalize(word)
    phon = analyze(norm, lex)
    entry = lex.get(norm)
    units = tokenize(norm)
    syllables = syllabify(units)
    # An explicit lexicon pronunciation wins even for a spelling with no vowel (a numeral or an
    # abbreviation), which the rules alone cannot read.
    if entry is not None and entry.ipa is not None:
        variant = entry is SPELLING_VARIANTS.get(norm)
        return WordTrace(norm, phon.ipa, (), None, True, False, variant)
    if not syllables:
        return WordTrace(norm, phon.ipa, (), None, phon.from_lexicon, True)
    assign_stress(syllables)
    multi = len(syllables) > 1
    syl_of: dict[int, Syllable] = {}
    for syl in syllables:
        assert syl.nucleus is not None
        syl_of[id(syl.nucleus)] = syl
    steps: list[Step] = []
    for idx, u in enumerate(units):
        if u.kind == "C":
            piece = _consonant_ipa(idx, units, norm)
            rule = _consonant_rule(idx, units, norm)
        else:
            syl = syl_of[id(u)]
            piece = _vowel_ipa(idx, units, syl, multi)
            rule = _vowel_rule(idx, units, syl, multi, piece)
        _check(rule, piece, u.text, norm)
        steps.append(Step(u.text, rule, piece))
    return WordTrace(
        norm, phon.ipa, tuple(steps), _stress_rule(syllables), phon.from_lexicon, False
    )


# --------------------------------------------------------------------------- lines


@dataclass(frozen=True)
class WordLine:
    """One word as spoken in its line: IPA, rule ids, and its final -e status."""

    word: str
    ipa: str
    rules: tuple[str, ...]
    final_e: str
    open_e: bool = False  # the final -e is undecided (written (ə))


@dataclass
class LineIPA:
    """One line's transcription: IPA, words, metre verdict and conflicts."""

    ref: str
    text: str
    form: str
    ipa: str
    words: list[WordLine]
    metre: str  # pass, fail, prose
    conflicts: list[tuple[str, str]] = field(default_factory=list)  # (kind, detail)

    @property
    def status(self) -> str:
        """``conflict`` when the line has a listed conflict, else ``ok``."""
        return CONFLICT if self.conflicts else OK


def _drop_silent_h(ipa: str) -> str:
    mark = "ˈ" if ipa.startswith("ˈ") else ""
    body = ipa[len(mark) :]
    return mark + body[1:] if body.startswith("h") else ipa


def _open_e(ipa: str) -> str:
    """Write the last schwa of ``ipa`` as ``(ə)``."""
    head, sep, tail = ipa.rpartition("ə")
    return f"{head}(ə){tail}" if sep else ipa


def transcribe_line(
    text: str,
    lexicon: Lexicon | None = None,
    *,
    ref: str = "",
    form: str = "heroic_couplet",
    feet: int = 5,
) -> LineIPA:
    """The IPA of one line by the cited rules, with the scansion's final -e decisions.

    ``form`` ``prose`` transcribes without a metre check (see the module notes).
    """
    lex = effective_lexicon(lexicon)
    scan = scan_line(text, lex)
    prose = form == PROSE
    verdict = None if prose else validate(scan, feet)
    raw = WORD_RE.findall(text)
    out: list[WordLine] = []
    conflicts: list[tuple[str, str]] = []
    for token, ws in zip(raw, scan.words, strict=True):
        tr = trace_word(token, lex)
        rules = tr.rules
        if tr.no_rule:
            conflicts.append((NO_RULE, f"{token}: no vowel letter, no rule reads it"))
            out.append(WordLine(tr.word, f"⟨{tr.word}⟩", (), ABSENT))
            continue
        spoken = spoken_ipa(ws.ipa, ws.syllables, is_elided(ws))
        if ws.final_e != ABSENT:
            rid = "e_prose" if prose and ws.final_e in (PRONOUNCED, LINE_END) else None
            rid = rid or _E_STATUS_RULE[ws.final_e]
            rules = [r if r != "e_sounded" else rid for r in rules]
            if rid not in rules:
                rules.append(rid)
        elif spoken.count(".") < ws.ipa.count("."):
            # the lexicon counts fewer syllables than the spelling shows
            rules = [r for r in rules if r != "e_sounded"]
            if "syncope" not in rules:
                rules.append("syncope")
        if tr.word in SILENT_H_WORDS and not any(r == "h_silent" for r in rules):
            rules.insert(0, "h_silent")
        if "h_silent" in rules:
            spoken = _drop_silent_h(spoken)
        out.append(WordLine(tr.word, spoken, tuple(rules), ws.final_e))
    metre = "prose"
    if verdict is not None:
        metre = PASS if verdict.ok else FAIL
        if not verdict.ok:
            conflicts += _final_e_conflict(out, scan.words, verdict.syllables, feet)
    for kind, _ in conflicts:
        if kind not in CONFLICT_KINDS:  # pragma: no cover
            raise PronunciationError(kind)
    return LineIPA(ref, text, form, _join(out), out, metre, conflicts)


def _final_e_conflict(
    out: list[WordLine], scanned: tuple, syllables: int, feet: int
) -> list[tuple[str, str]]:
    target = 2 * feet
    if syllables > target:
        want = PRONOUNCED
        idx = [i for i, w in enumerate(out) if w.final_e == want]
        how = f"{syllables} syllables, {target} needed: sounded"
    elif syllables < target:
        idx = [i for i, w in enumerate(out) if w.final_e in (ELIDED_VOWEL, ELIDED_H)]
        how = f"{syllables} syllables, {target} needed: elided"
    else:
        return []
    if not idx:
        return []
    for i in idx:
        w = out[i]
        full = scanned[i].ipa
        if "h_silent" in w.rules:
            full = _drop_silent_h(full)
        out[i] = WordLine(w.word, _open_e(full), w.rules, w.final_e, True)
    names = ", ".join(out[i].word for i in idx)
    return [(FINAL_E_VS_METRE, f"{how} -e in {names}")]


def _join(words: list[WordLine]) -> str:
    parts: list[str] = []
    for n, w in enumerate(words):
        parts.append(w.ipa)
        if n + 1 < len(words):
            elided = w.final_e in (ELIDED_VOWEL, ELIDED_H) and not w.open_e
            parts.append("‿" if elided else " ")
    return "".join(parts)


def rhyme_conflicts(
    lines: list[CorpusLine], lexicon: Lexicon | None = None
) -> dict[str, list[tuple[str, str]]]:
    """``ref -> [(kind, detail)]`` for every line in a rhyme pair that does not rhyme in IPA."""
    lex = effective_lexicon(lexicon)
    out: dict[str, list[tuple[str, str]]] = {}
    for a, b in rhyme_pairs(lines):
        wa, wb = _last_word(a.text), _last_word(b.text)
        if wa is None or wb is None:
            continue
        ea, eb = ending(wa, lex), ending(wb, lex)
        if classify(ea, eb)["kind"] != NO_IPA_RHYME:
            continue
        detail = (
            f"{a.ref} {ea.word} /{ea.transcribed}/ against {b.ref} {eb.word} /{eb.transcribed}/"
        )
        out.setdefault(a.ref, []).append((RHYME_VS_VOWEL_RULES, detail))
        out.setdefault(b.ref, []).append((RHYME_VS_VOWEL_RULES, detail))
    return out


def _last_word(text: str) -> str | None:
    found = [n for n in (normalize(w) for w in WORD_RE.findall(text)) if n]
    return found[-1] if found else None


def transcribe_text(
    verse: list[CorpusLine], prose: list[CorpusLine], lexicon: Lexicon | None = None
) -> list[LineIPA]:
    """Every line of one text: the verse lines with their rhyme conflicts, then the prose lines,
    each in file order (in every committed text the prose parts follow the verse)."""
    lex = effective_lexicon(lexicon)
    rhymes = rhyme_conflicts(verse, lex)
    out: list[LineIPA] = []
    for line in verse:
        li = transcribe_line(line.text, lex, ref=line.ref, form=line.form, feet=line.feet)
        li.conflicts += rhymes.get(line.ref, [])
        out.append(li)
    for line in prose:
        out.append(transcribe_line(line.text, lex, ref=line.ref, form=PROSE))
    return out


# --------------------------------------------------------------------------- the build


def _coverage(lines: list[LineIPA]) -> dict[str, Any]:
    kinds: Counter[str] = Counter()
    rule_counts: Counter[str] = Counter()
    tokens = lexicon_tokens = no_rule = open_e = 0
    for li in lines:
        for kind in {k for k, _ in li.conflicts}:
            kinds[kind] += 1
        for w in li.words:
            tokens += 1
            rule_counts.update(w.rules)
            lexicon_tokens += "lexicon" in w.rules
            no_rule += not w.rules
            open_e += w.open_e
    verse = [li for li in lines if li.form != PROSE]
    covered = sum(1 for li in lines if not li.conflicts)
    return {
        "lines": len(lines),
        "verse_lines": len(verse),
        "prose_lines": len(lines) - len(verse),
        "covered": covered,
        "covered_share": round(covered / len(lines), 4) if lines else None,
        "conflict_lines": len(lines) - covered,
        "conflicts": {k: kinds.get(k, 0) for k in CONFLICT_KINDS},
        "metre_fail": sum(1 for li in verse if li.metre == FAIL),
        "tokens": tokens,
        "tokens_from_lexicon": lexicon_tokens,
        "tokens_no_rule": no_rule,
        "open_final_e": open_e,
        "rule_uses": {r.id: rule_counts.get(r.id, 0) for r in RULES},
    }


_RHYME_DETAIL = re.compile(r"^(\S+) .+ /(.+)/ against (\S+) .+ /(.+)/$")
_VOWELS = frozenset("aeiouyəɛɪɔʊɑæɒœɶ")


def _sound_difference(a: str, b: str) -> tuple[str, str]:
    """Return the smallest pair of IPA spans which differs in two rhyme endings."""
    start = 0
    while start < min(len(a), len(b)) and a[start] == b[start]:
        start += 1
    end = 0
    while (
        end < len(a) - start and end < len(b) - start and a[len(a) - end - 1] == b[len(b) - end - 1]
    ):
        end += 1
    left = a[start : len(a) - end if end else None] or "∅"
    right = b[start : len(b) - end if end else None] or "∅"
    return tuple(sorted((left, right)))


def _unsettled_reason(a: str, b: str) -> str:
    bare = (a + b).replace("ː", "").replace("∅", "")
    if bare and all(ch in _VOWELS for ch in bare):
        return "spelling rules do not identify which lexical vowel value applies"
    if len(a.replace("∅", "")) <= 1 and len(b.replace("∅", "")) <= 1:
        return "no checked printed rule identifies the consonant variant"
    return "the differing rime spans need word-specific evidence not supplied by a checked rule"


def conflict_classes(lines: list[LineIPA]) -> list[dict[str, Any]]:
    """Classify rhyme conflicts by their minimal disagreeing IPA spans.

    Counts are lines, not pairs.  A line participating in two independently conflicting rhyme
    pairs may therefore occur in two classes; the report says so explicitly.
    """
    grouped: dict[tuple[str, str], set[str]] = {}
    examples: dict[tuple[str, str], str] = {}
    for line in lines:
        for kind, detail in line.conflicts:
            if kind != RHYME_VS_VOWEL_RULES:
                continue
            match = _RHYME_DETAIL.match(detail)
            if match is None:  # pragma: no cover - detail is made by rhyme_conflicts
                raise PronunciationError(f"cannot classify rhyme conflict: {detail}")
            first_ref, first, _, second = match.groups()
            key = _sound_difference(first, second)
            grouped.setdefault(key, set()).add(line.ref)
            examples.setdefault(key, first_ref)
    ordered = sorted(grouped, key=lambda key: (-len(grouped[key]), key))
    return [
        {
            "sound_a": key[0],
            "sound_b": key[1],
            "lines": len(grouped[key]),
            "example": examples[key],
            "reason": _unsettled_reason(*key),
        }
        for key in ordered
    ]


def build(
    texts: list[tuple[str, str, list[CorpusLine], list[CorpusLine], bytes]],
    lexicon: Lexicon | None = None,
) -> dict[str, Any]:
    """Transcribe every text: ``(text id, title, verse lines, prose lines, file bytes)`` each.

    Returns ``{"report": ..., "lines": {text id: [LineIPA, ...]}}``.
    """
    if not texts:
        raise PronunciationError("no texts")
    ids = [t[0] for t in texts]
    if dupes := sorted({t for t in ids if ids.count(t) > 1}):
        raise PronunciationError(f"two inputs have the same text id: {dupes}")
    if "all" in ids:
        raise PronunciationError("text id 'all' is reserved for the corpus figures")
    lex = effective_lexicon(lexicon)
    by_text: dict[str, Any] = {}
    all_lines: dict[str, list[LineIPA]] = {}
    pooled: list[LineIPA] = []
    for text_id, title, verse, prose, data in texts:
        lines = transcribe_text(verse, prose, lex)
        all_lines[text_id] = lines
        pooled += lines
        by_text[text_id] = {
            "title": title,
            "sha256": hashlib.sha256(data).hexdigest(),
            **_coverage(lines),
        }
    report = {
        "schema": SCHEMA,
        "texts": ids,
        "method": {
            "dialect": "London English, c. 1400, as Chaucer's spelling in Skeat's text shows it",
            "conflicts": CONFLICT_DEFINITIONS,
            "covered": "every token is read by a cited rule or a lexicon entry, and every final "
            "-e is decided",
            "locators": "each citation names the topic in the work cited; page numbers are not "
            "given",
            "prose": "prose rows are read by the same word and elision rules; with no metre, "
            "no final_e_vs_metre conflict can be found in them",
        },
        "sources": {s.key: s.citation for s in SOURCES},
        "rules": [
            {
                "id": r.id,
                "category": r.category,
                "reads": r.reads,
                "writes": r.writes,
                "cites": [{"source": k, "locator": loc} for k, loc in r.cites],
                **({"note": r.note} if r.note else {}),
            }
            for r in RULES
        ],
        "conflict_classes": conflict_classes(pooled),
        "corpus": _coverage(pooled),
        "by_text": by_text,
    }
    return {"report": report, "lines": all_lines}


def dumps(report: dict[str, Any]) -> str:
    """The report as JSON: sorted keys, two-space indent, trailing newline."""
    return json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def _cell(text: str) -> str:
    return text.replace("\t", " ").replace("\n", " ")


def text_tsv(text_id: str, lines: list[LineIPA]) -> str:
    """One text's lines: ``ref, status, metre, ipa, text``, with a header row."""
    rows = [
        f"# {text_id}: IPA by the rules in pronunciation_report.json",
        "ref\tstatus\tmetre\tipa\ttext",
    ]
    for li in lines:
        rows.append("\t".join([li.ref, li.status, li.metre, _cell(li.ipa), _cell(li.text)]))
    return "\n".join(rows) + "\n"


def conflicts_tsv(lines: dict[str, list[LineIPA]]) -> str:
    """Every conflict in the corpus: ``text, ref, kind, detail``."""
    rows = ["text\tref\tkind\tdetail"]
    for text_id, text_lines in lines.items():
        for li in text_lines:
            for kind, detail in li.conflicts:
                rows.append("\t".join([text_id, li.ref, kind, _cell(detail)]))
    return "\n".join(rows) + "\n"


def _pct(x: float | None) -> str:
    return "n/a" if x is None else f"{100 * x:.2f}%"


def render_markdown(report: dict[str, Any]) -> str:
    """The coverage per tale, the conflict counts and the rules with their sources."""
    c = report["corpus"]
    out = [
        "# Pronunciation: a rule-based IPA line for every corpus line",
        "",
        "Generated by `chaucer pronounce`; do not edit by hand. Middle English of London, "
        "c. 1400, before the Great Vowel Shift, read from Skeat's spelling by the rules below. "
        "Each text's lines are in `<text>.tsv` beside this file (`ref`, `status`, `metre`, "
        "`ipa`, `text`); every conflict is in `conflicts.tsv`.",
        "",
        f"**Corpus:** {c['lines']} lines ({c['verse_lines']} verse, {c['prose_lines']} prose), "
        f"{c['tokens']} tokens; {c['covered']} lines covered ({_pct(c['covered_share'])}); "
        f"{c['tokens_from_lexicon']} tokens from the lexicon, {c['tokens_no_rule']} with no rule; "
        f"{c['open_final_e']} final -e's left open as (ə).",
        "",
        "A line is *covered* when it has no listed conflict: "
        + report["method"]["covered"]
        + ". Conflicts are listed, not guessed:",
        "",
    ]
    for kind in CONFLICT_KINDS:
        out.append(f"- `{kind}` ({c['conflicts'][kind]} lines): {CONFLICT_DEFINITIONS[kind]}.")
    out += [
        "",
        "## Rhyme-versus-vowel-rule conflict classes",
        "",
        "The table compares the smallest IPA spans that differ after their shared beginning "
        "and ending are removed. Counts are lines; a line in two independently conflicting "
        "rhyme pairs can occur in two classes. The example column gives references only. The last "
        "column is a heuristic label chosen from the shape of the differing spans (vowels only, "
        "single consonants, or longer spans); it is not a checked finding about the class. "
        "Each class is listed because the current transcriber still reports its lines as "
        "conflicts; the table makes no claim about what the cited sources would settle.",
        "",
        "| Sound A | Sound B | Lines | Example | Heuristic label |",
        "|---------|---------|------:|---------|---------------------|",
    ]
    for item in report["conflict_classes"]:
        out.append(
            f"| /{item['sound_a']}/ | /{item['sound_b']}/ | {item['lines']} | "
            f"`{item['example']}` | {item['reason']} |"
        )
    out += [
        "",
        "## Coverage per text",
        "",
        "| Text | Lines | Verse | Prose | Covered | Share | final -e vs metre | "
        "rhyme vs vowel rules | no rule | Metre fails |",
        "|------|------:|------:|------:|--------:|------:|------:|------:|------:|------:|",
    ]
    for text_id in report["texts"]:
        t = report["by_text"][text_id]
        k = t["conflicts"]
        out.append(
            f"| {t['title']} (`{text_id}`) | {t['lines']} | {t['verse_lines']} | "
            f"{t['prose_lines']} | {t['covered']} | {_pct(t['covered_share'])} | "
            f"{k[FINAL_E_VS_METRE]} | {k[RHYME_VS_VOWEL_RULES]} | {k[NO_RULE]} | "
            f"{t['metre_fail']} |"
        )
    out.append(
        f"| **All** | {c['lines']} | {c['verse_lines']} | {c['prose_lines']} | {c['covered']} | "
        f"{_pct(c['covered_share'])} | {c['conflicts'][FINAL_E_VS_METRE]} | "
        f"{c['conflicts'][RHYME_VS_VOWEL_RULES]} | {c['conflicts'][NO_RULE]} | "
        f"{c['metre_fail']} |"
    )
    out += [
        "",
        "A metre failure with no final -e at stake is not a pronunciation conflict; the line keeps "
        "its transcription and is marked `fail` in the metre column.",
        "",
        "## Rules",
        "",
        "| Rule | Reads | Writes | Uses | Sources |",
        "|------|-------|--------|-----:|---------|",
    ]
    for r in report["rules"]:
        cites = "; ".join(f"{x['source']}: {x['locator']}" for x in r["cites"])
        writes = r["writes"] + (f" ({r['note']})" if "note" in r else "")
        out.append(
            f"| `{r['id']}` | {r['reads']} | {writes} | {c['rule_uses'][r['id']]} | {cites} |"
        )
    out += ["", "## Sources", ""]
    for key, citation in sorted(report["sources"].items()):
        out.append(f"- **{key}**: {citation}")
    out += ["", report["method"]["locators"].capitalize() + ".", ""]
    return "\n".join(out)
