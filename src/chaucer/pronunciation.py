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
import itertools
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from .corpus import PROSE, CorpusLine, rhyme_pairs
from .middle_english.lexicon import LexEntry, Lexicon, merge
from .middle_english.phonology import (
    ROMANCE_ENDING,
    VOWEL_DIGRAPHS,
    WORD_RE,
    Syllable,
    Unit,
    _consonant_ipa,
    _render,
    _vowel_ipa,
    analyze,
    assign_stress,
    has_unstressed_prefix,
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
from .rhyme import NO_IPA_RHYME, NONE, Ending, classify, ending
from .speech import is_elided, spoken_ipa
from .validation import ipa_rhyme_key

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

# --------------------------------------------------------------------------- the conflict audit

# Why each rhyme_vs_vowel_rules class stays open after the rules (issue #137, audit of
# 2026-12-03). The audit went through every class and the pairs in it; where a rule in the
# catalogue could settle a class it was added (``rhyme_stress``), and every class left is given
# here with the causes found in its pairs. No value is guessed: a cause names what the spelling
# rules cannot tell, and the lines stay listed as conflicts.
AUDIT_ISSUE = "#137"
CAUSES: dict[str, str] = {
    "open_close": "the spelling does not show whether a long e or o is close (ē, ō) or open "
    "(ę̄, ǭ): the rules write one value from the spelling pattern (ee and oo close, a lengthened "
    "vowel open, an open monosyllable close) and the rhyme shows the two words share one; which "
    "one depends on each word's etymon and needs a cited lexicon entry, not a spelling rule",
    "ai_ei": "ai/ay and ei/ey rhyme together (day / wey, fayn / seyn) while the rules write "
    "[ai] and [ɛi]; one diphthong for both is the usual account, but the value the cited works "
    "give was not checked against the printed volumes, so none is chosen",
    "soft_cg": "an e written after c or g to mark it soft (chaungeable, vengeance, geaunt, "
    "ligeaunce) is read with the next vowel as one digraph (ea, eau): a limit of the shared "
    "transcriber, whose fix would change the rhyme index and every artefact built on it, "
    "outside this audit",
    "aun_an": "Anglo-French a before a nasal is spelt both a and au (Custance / meschaunce, "
    "obeisaunces / observances); the rhyme shows one sound, but the spelling does not say "
    "whether it is [a] or [au]",
    "eye": "the noun eye, spelt ye, yen or eye, is read as the pronoun ye (initial y before a "
    "vowel is [j]) or as the diphthong [ɛi]; the rhymes show both [iː] (melodye / ye, dyen / "
    "yen) and [ɛi] (preye / ye), so neither one spelling rule nor one lexicon entry keyed by "
    "spelling can settle it",
    "composite": "the rhyme spans the last two words of a line (Rome / to me, sothe / to the, "
    "tyme / by me, blame / ba me); rhymes are compared word by word, so the pair cannot match",
    "amen": "the line closes with an Amen outside the rhyme (companye!--Amen); the rhyme word "
    "is the word before it, and the pair is compared on the Amen",
    "learned_final": "a learned or foreign word ends in a full vowel the final -e rule reads as "
    "schwa (benedicite, quantite, parde, Ptholome, Boece, Ierusalem); the spelling does not "
    "tell it from an inflexional -e, so it needs a lexicon entry per word",
    "diaeresis": "Skeat's diaeresis marks a separate syllable (Noë), but the folded spelling "
    "is read as a digraph",
    "latin_es": "a Latin or Greek name in -es (Hercules, Achilles, Socrates, Hermes, Circes, "
    "Pierides) rhymes on a full -es; the spelling is that of the plural inflexion -es, which "
    "rhyme_stress leaves alone",
    "latin_us": "a Latin name in -us (Iulius, Claudius, Venus) rhymes with -ous and thus/us; "
    "the rules give its unstressed u a short value, and the length the rhyme needs is "
    "word-specific",
    "digraph_split": "two vowel letters of separate syllables in a Latin or Greek name or a "
    "compound (Theseus, occean, Protheselaus, doinge) are read as one digraph",
    "ie_spelling": "French ie for one vowel (meschief) is read as i + e",
    "consonantal_i": "initial i before a vowel is the consonant [dʒ] in Skeat's spelling (iet "
    "'jet', walet / iet), but the rules read it as a vowel; a limit of the shared transcriber",
    "french_er": "a French suffix -er/-ier or -el in rhyme with a word in [eː] (pardoner / "
    "neer, squyer / yeer, pikerel / veel) or with another such word (carpenter / tapicer): "
    "rhyme_stress gives the e the short value of a closed syllable, the long [eː] the rhyme "
    "needs is word-specific, and the spelling does not tell the French suffix from the native "
    "unstressed -er, so two such words are not moved together",
    "both_moved": "both rhyme words would need a schwa syllable read as full (apert / desert, "
    "effect / infect, Cutberd / answerd); the rule allows that on both sides only for "
    "-ent/-ment, and widening it was not checked word by word",
    "en_final": "a final -en that is not an inflexion (Dorigen, Avicen, Galien, Arabien, "
    "Percien, wommen) is spelt like the inflexion -en, which rhyme_stress leaves alone",
    "inflexion_rhyme": "an unstressed inflexion rhymes with a stressed monosyllable (clerkes / "
    "is, wynes / is, wounded / hid); no rule in the catalogue says which of the two takes the "
    "other's value",
    "y_prefix": "word-initial y in yre, yle, yve, ydel, yren is the stem vowel ī, but the "
    "unstressed-prefix rule reads it as the participle prefix y-; a limit of the shared "
    "transcriber, whose fix would change the scansion and every artefact built on it",
    "o_u": "o and u both write short [ʊ] (bulle / wolle, curs / wors, tonge / yonge, come / "
    "somme); the minim rule reads o as [ʊ] only before m, n or v, and the value is "
    "word-specific",
    "ow_ou": "final ow is [uː] in now and how but [ou] elsewhere; the spelling does not tell "
    "them apart",
    "lexicon_syncope": "the lexicon gives ever one syllable for the metre (ˈɛvr), and a lexicon "
    "entry is used in every position, so it cannot keep its -er in rhyme with lever / never",
    "lexical_vowel": "the two words have dialect or variant vowels (werche / chirche, yeven / "
    "liven, textual / wel); the rhyme shows which form is meant, the spelling of one side does "
    "not",
    "french_spelling": "a French spelling read letter by letter (lymaille, huwe / retenue, "
    "servyce / devyse with c [s] against intervocalic s [z]); the sound the rhyme shows is "
    "word-specific",
    "inexact": "the rhyme is inexact as printed (saveth / significavit, advocats / allas, "
    "proporcioun / upon); no rule makes the two endings one sound",
}
CLASS_AUDIT: dict[tuple[str, str], tuple[str, ...]] = {
    ("o", "ɔ"): ("open_close",),
    ("a", "ɛ"): ("ai_ei", "soft_cg", "digraph_split", "lexical_vowel"),
    ("e", "iə"): ("eye", "french_er"),
    ("e", "ɪtə"): ("learned_final",),
    ("u", "ʊ"): ("latin_us",),
    ("iə", "ɛ"): ("eye",),
    ("au", "ʊ"): ("soft_cg", "digraph_split"),
    ("i", "ɪ"): ("y_prefix",),
    ("e", "ɔnə"): ("french_er",),
    ("e", "ɛ"): ("open_close",),
    ("ɔ", "ʊ"): ("o_u",),
    ("ɛu", "ʊ"): ("digraph_split", "latin_us"),
    ("e", "ɔmə"): ("composite", "learned_final"),
    ("e", "ʊlə"): ("french_er", "latin_es"),
    ("ə", "∅"): ("lexicon_syncope",),
    ("ɛ", "ɪə"): ("eye", "en_final"),
    ("ɛ", "∅"): ("eye", "digraph_split"),
    ("alə", "e"): ("learned_final",),
    ("amən", "iə"): ("amen",),
    ("ardə", "e"): ("learned_final",),
    ("e", "ɛiə"): ("eye",),
    ("e", "ɛrə"): ("french_er",),
    ("e", "ɪdə"): ("latin_es",),
    ("o", "∅"): ("ow_ou",),
    ("u", "∅"): ("aun_an",),
    ("ɛrkə", "ɪ"): ("inflexion_rhyme",),
    ("adə", "e"): ("latin_es",),
    ("ail", "ɔn"): ("french_er",),
    ("al", "i"): ("consonantal_i",),
    ("altə", "e"): ("french_er",),
    ("amə", "e"): ("composite",),
    ("amə", "ɛ"): ("amen",),
    ("amən", "ɛndə"): ("amen",),
    ("answ", "ʊtb"): ("both_moved",),
    ("ap", "ɛz"): ("both_moved",),
    ("artʃ", "ɪl"): ("french_er",),
    ("as", "ɔkl"): ("french_er",),
    ("at", "ʊl"): ("latin_es",),
    ("aur", "ɔpl"): ("french_er",),
    ("avəθ", "ɪt"): ("inexact",),
    ("e", "imə"): ("composite",),
    ("e", "ivə"): ("french_er",),
    ("e", "ouə"): ("french_er",),
    ("e", "ɔpə"): ("french_er",),
    ("e", "ɔə"): ("diaeresis",),
    ("e", "ɛlə"): ("french_er",),
    ("e", "ɛrmə"): ("latin_es",),
    ("e", "ɛrnə"): ("french_er",),
    ("e", "ɪllə"): ("latin_es",),
    ("e", "ɪə"): ("ie_spelling",),
    ("i", "ɔp"): ("french_er",),
    ("i", "ɔr"): ("french_er",),
    ("i", "ɛ"): ("lexical_vowel",),
    ("i", "ɛl"): ("french_er",),
    ("idə", "ɪ"): ("inflexion_rhyme",),
    ("il", "ɛnt"): ("french_er",),
    ("imə", "ɛ"): ("french_er",),
    ("inə", "ɪ"): ("inflexion_rhyme",),
    ("is", "ɛn"): ("french_er",),
    ("is", "ɪ"): ("en_final",),
    ("isə", "ɛ"): ("en_final",),
    ("iv", "ɛl"): ("french_er",),
    ("iz", "ɪ"): ("en_final",),
    ("iz", "ɪs"): ("french_spelling",),
    ("ið", "∅"): ("composite",),
    ("k", "∅"): ("french_er",),
    ("l", "∅"): ("french_spelling",),
    ("lə", "mən"): ("amen",),
    ("mən", "sə"): ("amen",),
    ("nt", "r"): ("french_er",),
    ("s", "∅"): ("learned_final",),
    ("t", "∅"): ("inexact",),
    ("u", "ɔ"): ("inexact",),
    ("undə", "ɪ"): ("inflexion_rhyme",),
    ("uð", "∅"): ("composite",),
    ("yw", "ʊ"): ("french_spelling",),
    ("ɔ", "ʊm"): ("o_u",),
    ("ɔi", "ɪ"): ("digraph_split",),
    ("ɔl", "ɛnt"): ("french_er",),
    ("ɔl", "ɛr"): ("french_er",),
    ("ɔl", "ʊp"): ("french_er",),
    ("ɔn", "ɛst"): ("french_er",),
    ("ɔnə", "ɪ"): ("inflexion_rhyme",),
    ("ɔð", "∅"): ("composite",),
    ("ɔŋg", "ɛkstr"): ("french_er",),
    ("ɛ", "ɪ"): ("lexical_vowel",),
    ("ɛ", "ɪdʒə"): ("en_final",),
    ("ɛ", "ʊmmə"): ("en_final",),
    ("ɛf", "ɪn"): ("both_moved",),
    ("ɛnt", "ɪs"): ("french_er",),
    ("ɛr", "ɪs"): ("french_er",),
    ("ɪl", "ʊ"): ("latin_es",),
    ("ɪrs", "ʊl"): ("latin_es",),
}
# The no_rule tokens: (text id, ref, token) -> why no rule reads it.
NO_RULE_AUDIT: dict[str, str] = {
    "c": "the c of the abbreviation &c. (et cetera) in a Latin or English citation: an "
    "abbreviation, not a word, and no reading of it is given by the text",
    "xx": "a roman numeral in a Latin citation (Exodi, capitulo xx): which Latin or English "
    "numeral word was read is not given by the text",
    "vs": "us written with v for u (bitwix vs two); the reading is not in doubt, but the "
    "spelling has not been checked against the pinned printed volume 4, as the Iohn/John "
    "spelling variant was, so no entry is added",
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
        "rhyme_stress",
        "stress",
        "the rhyme word of a verse line whose partner rhymes with it only with the stress "
        "moved: to its last full (non-schwa) syllable (trewely / I, Arcite / lyte, fortune / "
        "commune), or to a final syllable the inflexion rule reads as schwa, when that syllable "
        "is not an inflexion -en, -ed, -eth, -es (assent / Iugement, berd / aferd)",
        "stress on that syllable, whose vowel then takes its stressed value by the vowel rules "
        "(an open syllable is long: open_syllable_lengthening, french_u; the e of a promoted "
        "schwa syllable is [ɛ]); a schwa is promoted on both sides of a pair only when both are "
        "-ent / -ment",
        [
            (
                "tenbrink",
                "word accent: Romance words and derivative suffixes; accent in rhyme "
                "(topic only; not checked against the printed volume)",
            ),
            (
                "kokeritz",
                "stress of French loans (topic only; not checked against the printed volume)",
            ),
            (
                "minkova2014",
                "Romance stress in ME (topic only; not checked against the printed volume)",
            ),
        ],
        note="the rhyme is the evidence: the rule moves the stress only where the partner "
        "rhymes with the moved stress and not without it; the locators name topics and were "
        "not checked against the printed volumes, and none of them was checked for the "
        "promotion of a schwa syllable, which rests on the rhymes alone",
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
        "[dʒɔːn]: initial I is consonantal J and h is not a separate sound (a model inference: "
        "the pages show the spellings and the rhymes, not the initial consonant)",
        [("skeat_text", "vol. 4, pp. 97, 102 and 117-125: the spellings Iohn and John")],
        note="the pinned 1900 volume 4 shows the spellings Iohn and John and the rhymes with "
        "anon, gon and on; it does not state the initial consonant, so the consonantal reading "
        "is the project's inference (uncertain); the entry is used in every position, not only "
        "in the rhymes with anon, gon and on",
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
        "a word whose lexicon entry counts fewer syllables than the spelling shows (buried)",
        "the unstressed schwa, or the -i of a slurred -y, not counted is not written",
        [
            ("skeat", "Introduction § 19: syncope of -ed, -es and medial e"),
            ("tenbrink", "slurring and syncope"),
        ],
    ),
    _r(
        "line_reading",
        "word",
        "a reading Skeat cites for this line only (Caunterbury at A.16/A.22, sëynt at A.120)",
        "the line's own IPA and count; other lines keep the general reading",
        [("skeat", "Works vol. VI, General Introduction § 67, §§ 113-115; vol. V, Notes")],
        note="each reading in middle_english/readings.py names its line; the IPA "
        "approximates that reading and was not checked against a pronouncing source",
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
    if has_unstressed_prefix(syllables):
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
    rhyme_stress: str | None = None,
) -> LineIPA:
    """The IPA of one line by the cited rules, with the scansion's final -e decisions.

    ``form`` ``prose`` transcribes without a metre check (see the module notes).
    ``rhyme_stress`` is one of :func:`rhyme_stress_readings` of the line's rhyme word (its last
    word), used in place of the word's IPA; :func:`transcribe_text` sets it where the rhyme pair
    calls for it.
    """
    lex = effective_lexicon(lexicon)
    scan = scan_line(text, lex)
    prose = form == PROSE
    verdict = None if prose else validate(scan, feet)
    raw = WORD_RE.findall(text)
    out: list[WordLine] = []
    conflicts: list[tuple[str, str]] = []
    rhyme_index = max((n for n, token in enumerate(raw) if normalize(token)), default=None)
    for n, (token, ws) in enumerate(zip(raw, scan.words, strict=True)):
        tr = trace_word(token, lex)
        rules = tr.rules
        if tr.no_rule:
            conflicts.append((NO_RULE, f"{token}: no vowel letter, no rule reads it"))
            out.append(WordLine(tr.word, f"⟨{tr.word}⟩", (), ABSENT))
            continue
        ipa = ws.ipa
        if ws.line_reading:
            # the trace reads the spelling; drop what the cited reading contradicts
            dropped = set()
            if ws.final_e == ABSENT:
                dropped.add("e_sounded")
            # Slurred final y (mery at GP.764, many at GP.406) leaves the first syllable intact.
            if tr.steps and tr.steps[-1].graph == "y" and ws.syllables == 1:
                last = tr.steps[-1]
                if tr.ipa.replace(".", "").lstrip("ˈ") == ipa + last.ipa:
                    if tr.stress:
                        dropped.add(tr.stress)
                    if all(s.rule != last.rule for s in tr.steps[:-1]):
                        dropped.add(last.rule)
            if ws.syllables == 0:
                dropped.update(("monosyllable", "open_monosyllable"))
            if ws.syllables > 1 and "monosyllable" in rules:
                dropped.update(("monosyllable", "diphthong"))
            rules = [*(r for r in rules if r not in dropped), "line_reading"]
        if rhyme_stress is not None and n == rhyme_index:
            if rhyme_stress not in rhyme_stress_readings(token, lex):
                raise PronunciationError(f"rhyme_stress cannot read {token!r} as {rhyme_stress}")
            ipa = rhyme_stress
            rules = [*rules, "rhyme_stress"]
        spoken = spoken_ipa(ipa, ws.syllables, is_elided(ws))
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


# Inflexional endings (-en, -ed, -eth, -es): the rhyme_stress rule never gives their e full value.
_INFLEXION_CODAS = frozenset({"n", "d", "th", "s"})


def rhyme_stress_readings(word: str, lexicon: Lexicon | None = None) -> tuple[str, ...]:
    """``word``'s IPA readings under the ``rhyme_stress`` rule, in the order they are tried."""
    return tuple(ipa for ipa, _ in _rhyme_stress_readings(word, lexicon))


def _rhyme_stress_readings(word: str, lexicon: Lexicon | None) -> list[tuple[str, str | None]]:
    """``(ipa, coda)`` for each reading :func:`rhyme_stress_readings` gives.

    First the stress on the last full (non-schwa) syllable, when the word stress falls before
    it (``coda`` ``None``). Then, when the inflexion rule reads the ``e`` of the last syllable
    before any final -e as schwa and that syllable is not an inflexion (``-en``, ``-ed``,
    ``-eth``, ``-es``), the stress on that syllable with its ``e`` read as a stressed vowel
    (``-ment``, ``-ent``, ``-er``, ``-el``, ``-et``; ``coda`` is that syllable's coda spelling).
    None for a word with a lexicon pronunciation or syllable count, or of one syllable.
    """
    lex = effective_lexicon(lexicon)
    norm = normalize(word)
    entry = lex.get(norm)
    if entry is not None and (entry.ipa is not None or entry.core is not None):
        # a lexicon pronunciation, or a syllable count the spoken line may cut a schwa by
        return []
    out: list[tuple[str, str | None]] = []
    for full_e in (False, True):
        units = tokenize(norm)
        syllables = syllabify(units)
        if len(syllables) < 2:
            return []
        lexical = assign_stress(syllables)
        assert lexical is not None
        if full_e:
            target = max(
                (i for i, s in enumerate(syllables) if s.nucleus and not s.nucleus.final_e),
                default=None,
            )
            if target is None or not syllables[target].schwa:
                continue
            coda: str | None = "".join(u.text for u in syllables[target].coda)
            if coda in _INFLEXION_CODAS:
                continue
            syllables[target].schwa = False
        else:
            target = max((i for i, s in enumerate(syllables) if not s.schwa), default=None)
            if target is None or target <= lexical:
                continue
            coda = None
        syllables[lexical].stressed = False
        syllables[target].stressed = True
        ipa = _render(units, syllables, norm, target)
        if all(ipa != seen for seen, _ in out):
            out.append((ipa, coda))
    return out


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


def _moved_ending(plain: Ending, moved: str) -> Ending:
    """``plain`` with its rhyme read from the ``rhyme_stress`` reading ``moved``."""
    key = ipa_rhyme_key(moved)
    if plain.final_e == NONE:
        return Ending(plain.word, key, NONE, None, None)
    bare = key[:-1] if key.endswith("ə") else key
    transcribed = bare + "ə" if plain.transcribed.endswith("ə") else bare
    return Ending(plain.word, transcribed, plain.final_e, bare + "ə", bare)


def rhyme_analysis(
    lines: list[CorpusLine], lexicon: Lexicon | None = None
) -> tuple[dict[str, list[tuple[str, str]]], dict[str, str]]:
    """Rhyme conflicts and the lines whose rhyme word takes the ``rhyme_stress`` rule.

    Each line's rhyme word is read either as transcribed or by one of its
    :func:`rhyme_stress_readings`, the same reading in every pair the line is in. The lines
    linked by rhyme pairs (a couplet; a rhyme-royal stanza's b-rhyme, lines 2, 4 and 5) are read
    together: of all their combinations of readings the one with the most rhyming pairs is used,
    then the one moving the fewest stresses, then the earliest readings. A reading that gives a
    schwa syllable full value is allowed on both sides of a pair only when both are the Romance
    suffix ``-ent`` / ``-ment`` (``assent`` / ``iugement``); otherwise the partner must rhyme on
    a syllable of its own, so two native words in ``-el`` or ``-er`` cannot be made to rhyme by
    the rule alone. A pair that does not rhyme under the readings chosen is a
    ``rhyme_vs_vowel_rules`` conflict, given with those endings. Returns ``(ref -> [(kind,
    detail)], ref -> the rhyme word's rhyme_stress reading)``.
    """
    lex = effective_lexicon(lexicon)
    pairs = []
    words: dict[str, str] = {}
    for a, b in rhyme_pairs(lines):
        wa, wb = _last_word(a.text), _last_word(b.text)
        if wa is None or wb is None:
            continue
        words[a.ref], words[b.ref] = wa, wb
        pairs.append((a.ref, b.ref))
    # every reading of every rhyme word: (reading or None, ending, coda of a full-e reading)
    options: dict[str, list[tuple[str | None, Ending, str | None]]] = {}
    for ref, word in words.items():
        plain = ending(word, lex)
        readings = _rhyme_stress_readings(word, lex)
        options[ref] = [(None, plain, None)]
        options[ref] += [(ipa, _moved_ending(plain, ipa), coda) for ipa, coda in readings]

    def rhymes(x: tuple, y: tuple) -> bool:
        if x[2] is not None and y[2] is not None and not x[2] == y[2] == "nt":
            return False
        return classify(x[1], y[1])["kind"] != NO_IPA_RHYME

    parent = {ref: ref for ref in words}

    def root(ref: str) -> str:
        while parent[ref] != ref:
            ref = parent[ref]
        return ref

    for x, y in pairs:
        parent[root(y)] = root(x)
    groups: dict[str, list[str]] = {}
    for ref in words:
        groups.setdefault(root(ref), []).append(ref)
    chosen: dict[str, int] = {}
    for refs in groups.values():
        inner = [(x, y) for x, y in pairs if root(x) == root(refs[0])]
        best: tuple | None = None
        for combo in itertools.product(*(range(len(options[r])) for r in refs)):
            pick = dict(zip(refs, combo, strict=True))
            good = sum(rhymes(options[x][pick[x]], options[y][pick[y]]) for x, y in inner)
            score = (-good, sum(1 for c in combo if c), combo)
            if best is None or score < best[0]:
                best = (score, pick)
        assert best is not None
        chosen.update(best[1])
    out: dict[str, list[tuple[str, str]]] = {}
    for x, y in pairs:
        ox, oy = options[x][chosen[x]], options[y][chosen[y]]
        if rhymes(ox, oy):
            continue
        ea, eb = ox[1], oy[1]
        detail = f"{x} {ea.word} /{ea.transcribed}/ against {y} {eb.word} /{eb.transcribed}/"
        out.setdefault(x, []).append((RHYME_VS_VOWEL_RULES, detail))
        out.setdefault(y, []).append((RHYME_VS_VOWEL_RULES, detail))
    moved = {ref: options[ref][n][0] for ref, n in chosen.items() if n}
    return out, {ref: ipa for ref, ipa in moved.items() if ipa is not None}


def rhyme_conflicts(
    lines: list[CorpusLine], lexicon: Lexicon | None = None
) -> dict[str, list[tuple[str, str]]]:
    """``ref -> [(kind, detail)]`` for every line in a rhyme pair that does not rhyme in IPA
    under the spelling rules and the ``rhyme_stress`` rule (:func:`rhyme_analysis`)."""
    return rhyme_analysis(lines, lexicon)[0]


def _last_word(text: str) -> str | None:
    found = [n for n in (normalize(w) for w in WORD_RE.findall(text)) if n]
    return found[-1] if found else None


def transcribe_text(
    verse: list[CorpusLine], prose: list[CorpusLine], lexicon: Lexicon | None = None
) -> list[LineIPA]:
    """Every line of one text: the verse lines with their rhyme conflicts, then the prose lines,
    each in file order (in every committed text the prose parts follow the verse)."""
    lex = effective_lexicon(lexicon)
    rhymes, moved = rhyme_analysis(verse, lex)
    out: list[LineIPA] = []
    for line in verse:
        li = transcribe_line(
            line.text,
            lex,
            ref=line.ref,
            form=line.form,
            feet=line.feet,
            rhyme_stress=moved.get(line.ref),
        )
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


_METRE_DETAIL = re.compile(r"^(\d+) syllables, (\d+) needed: (sounded|elided) -e in (.+)$")
TOP_WORDS = 12


def uncovered_causes(lines: list[LineIPA]) -> dict[str, Any]:
    """Why the lines that are not covered are not: a count by cause, from the listed conflicts.

    ``lines`` counts each uncovered line once under the set of conflict kinds it has;
    ``final_e_vs_metre`` is split by direction (a sounded -e in a line that is too long, an
    elided one in a line that is too short), by the size of the miss in syllables, and by the
    words whose -e is left open.  Nothing here changes a line: it only explains the listing.
    """
    combos: Counter[str] = Counter()
    direction: Counter[str] = Counter()
    miss: Counter[str] = Counter()
    words: Counter[str] = Counter()
    for li in lines:
        if not li.conflicts:
            continue
        combos[" + ".join(sorted({k for k, _ in li.conflicts}))] += 1
        for kind, detail in li.conflicts:
            if kind != FINAL_E_VS_METRE:
                continue
            match = _METRE_DETAIL.match(detail)
            if match is None:  # pragma: no cover - detail is made by _final_e_conflict
                raise PronunciationError(f"cannot classify metre conflict: {detail}")
            got, target, how, names = match.groups()
            direction[how] += 1
            miss[f"{how} {abs(int(got) - int(target))}"] += 1
            words.update(set(names.split(", ")))
    top = sorted(words.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP_WORDS]
    # These are the four review buckets used by the workforce audit.  They are
    # deliberately additive: a no-rule token in prose is both prose and
    # no_rule, and a line can need both a lexical reading and a spelling rule.
    uncovered = [li for li in lines if li.conflicts]
    cause_lines = {
        "prose": sum(li.form == PROSE for li in uncovered),
        "unglossed_forms": sum(
            any(kind == FINAL_E_VS_METRE for kind, _ in li.conflicts) for li in uncovered
        ),
        "missing_rule": sum(
            any(kind == RHYME_VS_VOWEL_RULES for kind, _ in li.conflicts) for li in uncovered
        ),
        "no_rule": sum(any(kind == NO_RULE for kind, _ in li.conflicts) for li in uncovered),
    }
    return {
        "causes": cause_lines,
        "lines": dict(sorted(combos.items())),
        "final_e_direction": dict(sorted(direction.items())),
        "final_e_miss": dict(sorted(miss.items())),
        "final_e_words": [{"word": w, "lines": n} for w, n in top],
    }


_RHYME_DETAIL = re.compile(r"^(\S+) .+ /(.+)/ against (\S+) .+ /(.+)/$")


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


def conflict_classes(lines: list[LineIPA]) -> list[dict[str, Any]]:
    """Classify rhyme conflicts by their minimal disagreeing IPA spans, with the causes the
    audit (:data:`CLASS_AUDIT`) found in each class; a class the audit has not seen has none.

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
            "causes": list(CLASS_AUDIT.get(key, ())),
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
        "causes": dict(CAUSES),
        "uncovered": uncovered_causes(pooled),
        "no_rule": no_rule_lines(all_lines),
        "corpus": _coverage(pooled),
        "by_text": by_text,
    }
    return {"report": report, "lines": all_lines}


def no_rule_lines(lines: dict[str, list[LineIPA]]) -> list[dict[str, str]]:
    """Every ``no_rule`` token: text, ref, token and why no rule reads it (:data:`NO_RULE_AUDIT`;
    empty for a token the audit has not seen)."""
    out = []
    for text_id, text_lines in lines.items():
        for li in text_lines:
            for kind, detail in li.conflicts:
                if kind == NO_RULE:
                    token = detail.split(":", 1)[0]
                    reason = NO_RULE_AUDIT.get(normalize(token), "")
                    out.append({"text": text_id, "ref": li.ref, "token": token, "reason": reason})
    return out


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
        "rhyme pairs can occur in two classes. The example column gives references only. "
        f"The audit (issue {AUDIT_ISSUE}) went through every class of the Canterbury Tales "
        "(`corpus/ipa`): where a cited rule settles a pair it is in the rules below "
        "(`rhyme_stress`) and the pair is no longer a conflict; the classes left are those no "
        "rule settles, with the causes found in their pairs, explained under the table. A class "
        "marked *not audited* was not covered by that audit (a class of Troilus or the short "
        "poems, or one that has appeared since). No value is guessed: the lines of every class "
        "stay listed as conflicts.",
        "",
        "| Sound A | Sound B | Lines | Example | Causes |",
        "|---------|---------|------:|---------|--------|",
    ]
    for item in report["conflict_classes"]:
        causes = ", ".join(f"`{c}`" for c in item["causes"]) or "*not audited*"
        out.append(
            f"| /{item['sound_a']}/ | /{item['sound_b']}/ | {item['lines']} | "
            f"`{item['example']}` | {causes} |"
        )
    u = report["uncovered"]
    out += ["", "## Why lines are not covered", ""]
    out += [
        "The workforce review buckets are additive (one line can have more than one cause):",
        "",
        "| Review cause | Lines |",
        "|--------------|------:|",
    ]
    out += [f"| `{k}` | {n} |" for k, n in u["causes"].items()]
    out += [
        "",
        "`prose` means an uncovered prose row; `unglossed_forms` means that a final-e reading "
        "needs lexical evidence; `missing_rule` means the rhyme requires a reading not supplied "
        "by the cited rule table; `no_rule` means that no rule can read a token. Zero is reported "
        "rather than silently omitting a cause.",
        "",
    ]
    out += ["| Conflict kinds on the line | Lines |", "|----------------------------|------:|"]
    out += [f"| {k} | {n} |" for k, n in u["lines"].items()]
    out += [
        "",
        "`final_e_vs_metre`, by direction and by how many syllables the line misses its "
        "length (a sounded -e in a line that is too long, an elided one in a line that is "
        "too short):",
        "",
        "| Direction and miss | Lines |",
        "|--------------------|------:|",
    ]
    out += [f"| {k} | {n} |" for k, n in u["final_e_miss"].items()]
    out += [
        "",
        "Words whose final -e is left open most often: "
        + ", ".join(f"`{x['word']}` ({x['lines']})" for x in u["final_e_words"])
        + ". These are the -e's the metre would move; no rule decides them, so the lines "
        "stay listed.",
    ]
    out += ["", "### Causes", ""]
    for key, text in report["causes"].items():
        n = sum(1 for item in report["conflict_classes"] if key in item["causes"])
        out.append(f"- `{key}` ({n} class{'' if n == 1 else 'es'}): {text}.")
    out += [
        "",
        "## Tokens with no rule",
        "",
        "| Text | Line | Token | Why no rule reads it |",
        "|------|------|-------|----------------------|",
    ]
    for item in report["no_rule"]:
        out.append(
            f"| `{item['text']}` | `{item['ref']}` | `{item['token']}` | "
            f"{item['reason'] or '*not audited*'} |"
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
