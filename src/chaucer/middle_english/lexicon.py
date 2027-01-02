"""Exceptions lexicon for the rule-based Middle English engine.

The orthography-driven rules in :mod:`chaucer.middle_english.phonology`
cover the regular cases. Anything the spelling cannot determine (syncope,
French stress, borrowed consonant clusters, homographs) is recorded here as an
explicit, inspectable entry rather than hidden in the rules.

Entries are keyed by the normalised (lower-case) spelling used by Riverside-style
editions of Chaucer. Callers may pass their own entries to override these.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LexEntry:
    """One irregular word.

    ``core`` is the number of syllables *excluding* a final -e syllable and
    ``final_e`` says whether the word carries an elidable final -e syllable
    after those. ``None`` means "derive that part from the spelling rules".
    ``ipa`` is the full transcription with ``.`` syllable breaks and ``ˈ``
    stress, or ``None`` to derive it.
    """

    ipa: str | None = None
    core: int | None = None
    final_e: bool | None = None
    #: Next words before which a light syllable is slurred (counted one less). Each must
    #: begin with a vowel or weak h, and no punctuation pause may come between.
    slurred_before: tuple[str, ...] = ()


Lexicon = dict[str, LexEntry]

DEFAULT_LEXICON: Lexicon = {
    # Function words: the spelling alone cannot tell schwa from long vowel.
    "the": LexEntry(ipa="ðə"),
    "he": LexEntry(ipa="heː"),
    "me": LexEntry(ipa="meː"),
    "we": LexEntry(ipa="weː"),
    # Skeat, Notes to the Canterbury Tales, note to A.148 ("But sore weep she if oon of hem were
    # deed"): "The syllable she is here very light; she if oon constitutes the third foot in the
    # line." The light syllable is held to the word he shows it before, "if".
    "she": LexEntry(ipa="ʃeː", slurred_before=("if",)),
    "thee": LexEntry(ipa="ðeː"),
    # Skeat, Works, vol. VI, General Introduction, §112 (A.281): the unstressed
    # vowel of "so" blends into the following vowel without counting separately.
    "so": LexEntry(ipa="soː", slurred_before=("estatly",)),
    "to": LexEntry(ipa="toː"),
    "of": LexEntry(ipa="ɔv"),
    # Slurred light syllables. Skeat, Works, vol. VI, General Introduction, pp. lxiii-lxiv
    # (the volume pinned in glossary_sources.json): light syllables (chiefly -ed, -en, -er,
    # -es, -y) "are slurred over and nearly absorbed" before a vowel or certain words in h,
    # and "the caesural pause prevents elision". His examples include rid'n A.57, ov'ral
    # A.249, gef'n A.291, som'r A.394 and wat'r A.400. Each entry is held to the following
    # word he shows it before: slurring "over", "water" or "riden" before any vowel breaks
    # passing lines. His "many" (A.406) is a line reading in readings.py so "many a" stays
    # full in GP.60 and every other line.
    "over": LexEntry(slurred_before=("al",)),
    "riden": LexEntry(slurred_before=("in",)),
    "geten": LexEntry(slurred_before=("him",)),
    "somer": LexEntry(slurred_before=("had",)),
    "water": LexEntry(slurred_before=("he",)),
    # From the same list: ov'rest (A.290) and fith'l (A.296), slurred within the word.
    "overest": LexEntry(ipa="ˈɔːv.rəst", core=2, final_e=False),
    "fithele": LexEntry(ipa="ˈfɪðl", core=1, final_e=False),
    # Syncope: an unstressed medial vowel that the spelling keeps but the
    # verse does not count.
    "every": LexEntry(ipa="ˈɛv.rɪ", core=2, final_e=False),
    # Skeat, Notes to the Canterbury Tales, B.277: "ever" is usually monosyllabic.
    "ever": LexEntry(ipa="ˈɛvr", core=1, final_e=False),
    # Skeat's "were" scans as one syllable in 12 General Prologue lines (plural
    # and subjunctive; the plural "weren" is a separate spelling).
    "were": LexEntry(ipa="ˈwɛːr", core=1, final_e=False),
    # Skeat prints the disyllabic preterite as "lovede" (GP.97, 166, 444) and the
    # syncopated one as "loved"; the four lines GP.206, 334, 533 and 634 only
    # make ten syllables with "loved" as one.
    "loved": LexEntry(ipa="ˈlʊvd", core=1, final_e=False),
    # Syncope of the weak preterite: "lovede" is "lov-de", its -e elidable like
    # any final -e (Skeat, Notes, Introduction § 19, rule 3). GP.97 and GP.444
    # need two syllables; across Skeat's whole text the entry fixes 13 lines and
    # breaks one (D.545, which needs "ever" or "lovede" read in full).
    "lovede": LexEntry(ipa="ˈlʊv.də", core=1, final_e=True),
    # Syncope of -es: Skeat, Notes, Introduction § 19, rule 2, pronounces -es
    # "unless it is particularly convenient to clip them"; his text prints the
    # clipped spelling "Lordings" at C.329, and his footnote to C.573 reports
    # "lordyngs" in the MSS. All three General Prologue lines (761, 788, 828)
    # need two syllables.
    "lordinges": LexEntry(ipa="ˈlɔr.dɪŋgz", core=2, final_e=False),
    # Skeat's note to A.31: "everichon, for ever-ich oon"; with "ever" a
    # monosyllable (note to B.277) the word is three syllables (GP.31, GP.747).
    "everichon": LexEntry(ipa="ˈɛv.rɪ.tʃɔːn", core=3, final_e=False),
    # Medial e not sounded: Skeat's text prints "bocler" at A.3266, and his
    # footnote there gives "Cp. bocler; Hl. bocleer". GP.471 and GP.558 need two
    # syllables; GP.112 and GP.668 scan with two as well.
    "bokeler": LexEntry(ipa="ˈbɔk.lər", core=2, final_e=False),
    # Final -e clipped in common words. Skeat, Notes, Introduction § 19, rule 1:
    # "The commonest clipped words of this character are have, hadde (when a
    # mere auxiliary), were, nere (were not), wolde, nolde (would not), thise
    # (like mod. E. these), othere, and a few others, that are easily picked up
    # by observation." Only the words whose clipped form breaks no line of the
    # three committed corpora are entered ("have", "hadde", "wolde" and "sholde" do).
    # Skeat's note to B.59: "Thise is a monosyllable".
    "thise": LexEntry(ipa="ðiːz", core=1, final_e=False),
    "othere": LexEntry(ipa="ˈɔː.ðər", core=2, final_e=False),
    # Skeat, Notes, Introduction § 21: "The final e is ignored, before a
    # consonant, in were (59, 68, 74, 81); and even, which is not common, in
    # hope (88) and nose (152)."
    "hope": LexEntry(ipa="hɔːp", core=1, final_e=False),
    "nose": LexEntry(ipa="nɔːz", core=1, final_e=False),
    # Clipped by observation (rule 1 above): "yeve" scans as one syllable
    # before a consonant in GP.223 and GP.232 and in 17 further lines of Skeat's
    # text, and no line of it needs the -e sounded.
    "yeve": LexEntry(ipa="jɛːv", core=1, final_e=False),
    # "welcome" is two syllables in GP.762 and GP.854 and in Skeat's B.760,
    # B.761 and D.45 ("Welcome the sixte, whan that ever he shal"), which do not
    # scan with the -e sounded; no line of his text needs it.
    "welcome": LexEntry(ipa="ˈwɛl.kʊm", core=2, final_e=False),
    # A doubled vowel letter is one long vowel, as the rules already read "ee"
    # and "oo"; they split "aa" into two syllables. Skeat's footnotes to A.585
    # and A.2358 give the Ellesmere spelling "caas" where he prints "cas" (at
    # A.2358 in rime with "cas"). GP.323 needs "caas" as one syllable; GP.668 and
    # GP.760 need "maad" as one.
    "caas": LexEntry(ipa="kaːs", core=1, final_e=False),
    "maad": LexEntry(ipa="maːd", core=1, final_e=False),
    "foweles": LexEntry(ipa="ˈfuː.ləs", core=2, final_e=False),
    # Knight's Tale pass (#87). Each entry below was checked against every verse line of all
    # committed texts: it breaks no line that passed without it.
    #
    # Slurred -ie and -ue after a consonant. Skeat, Notes, note to B.3349: "In the word
    # _statue_ the second syllable is rapidly slurred over, like that in _glorie_ in l.
    # 3340. See the same effect in the Kn. Tale, ll. 117, 1097 (A. 975, 1955)." So
    # "sta-tue" and "glo-rie" are two syllables with an elidable -e; B.3340, B.3349 and
    # A.975 scan only so.
    "statue": LexEntry(ipa="ˈstaː.twə", core=1, final_e=True),
    "glorie": LexEntry(ipa="ˈglɔː.rjə", core=1, final_e=True),
    # The same -orie ending, by analogy with "glorie" (the note names only those two words):
    # Skeat's note to B.967 reads "Accent _victorie_ on the _o_", and B.967 ("This senatour
    # repaireth with victorie") scans only with "vic-tó-rie" as three syllables. The other
    # -orie and -ories words are entered on the analogy alone. Every one of them in the
    # committed texts was tried: each mends lines (storie KnT.1464, 2049; stories KnT.859;
    # memorie KnT.1906, 2698; oratorie KnT.1905, 1911; oratories KnT.1917) and none breaks a
    # line in any text. They are entered as a family so that rhymes such as GP.709-710
    # "storie : offertorie" keep one transcription.
    "victorie": LexEntry(ipa="vɪk.ˈtɔː.rjə", core=2, final_e=True),
    "victories": LexEntry(ipa="vɪk.ˈtɔː.rjəs", core=3, final_e=False),
    "storie": LexEntry(ipa="ˈstɔː.rjə", core=1, final_e=True),
    "stories": LexEntry(ipa="ˈstɔː.rjəs", core=2, final_e=False),
    "memorie": LexEntry(ipa="mɛ.ˈmɔː.rjə", core=2, final_e=True),
    "oratorie": LexEntry(ipa="ɔ.ra.ˈtɔː.rjə", core=3, final_e=True),
    "oratories": LexEntry(ipa="ɔ.ra.ˈtɔː.rjəs", core=4, final_e=False),
    "offertorie": LexEntry(ipa="ɔf.fɛr.ˈtɔː.rjə", core=3, final_e=True),
    "consistorie": LexEntry(ipa="kɔn.sɪs.ˈtɔː.rjə", core=3, final_e=True),
    "purgatorie": LexEntry(ipa="pʊr.ga.ˈtɔː.rjə", core=3, final_e=True),
    "paritorie": LexEntry(ipa="pa.rɪ.ˈtɔː.rjə", core=3, final_e=True),
    "stillatorie": LexEntry(ipa="stɪl.la.ˈtɔː.rjə", core=3, final_e=True),
    "descensories": LexEntry(ipa="dɛ.sɛn.ˈsɔː.rjəs", core=4, final_e=False),
    "sublymatories": LexEntry(ipa="sʊ.bliː.ma.ˈtɔː.rjəs", core=5, final_e=False),
    # Skeat, Notes, Introduction § 19, rule 1, names "_nere_ (were not)" among "the
    # commonest clipped words"; with "were" already clipped, "nere" one syllable mends
    # KnT.875, 1129 and 2211 and six lines of other tales, and breaks none.
    "nere": LexEntry(ipa="nɛːr", core=1, final_e=False),
    # Skeat's note to "_gonne goon_, did go" (Gamelyn 236): "_Gonne_ is a mere auxiliary
    # verb"; § 19, rule 1 clips "_hadde_ (when a mere auxiliary)". By that analogy "gonne"
    # is clipped: KnT.1879, 2752 and 2955 scan only so, and no line needs the -e.
    "gonne": LexEntry(ipa="gʊn", core=1, final_e=False),
    # Two syllables, "beau-tee": the rules split "eau". Skeat's footnote to E.211 ("But for to
    # speke of vertuous beautee") gives "E. bountee; _rest_ beautee, beute": the manuscripts'
    # "beute" writes the first syllable as one diphthong. E.211 scans only so.
    "beautee": LexEntry(ipa="bɛu.ˈteː", core=2, final_e=False),
    # Skeat prints I for the consonant J, which the rules read as a vowel syllable. His
    # note to A.1333 sets "Ielousye" beside "Cf. the phrase 'paurosa gelosia'; Tes. v. 2",
    # and his note to B.3917 sets B.3934 ("Ther Iuppiter him wesh") beside Vincent of
    # Beauvais's "Jupiter eum aqua perfunderet" and the Roman de la Rose's "Jupiter, ce
    # dist, le lavoit". "Ie-lou-sye" is four syllables with the -e, "Iu-pi-ter" three.
    "ielousye": LexEntry(ipa="dʒɛ.luː.ˈziː.ə", core=3, final_e=True),
    "iupiter": LexEntry(ipa="ˈdʒuː.pɪ.tər", core=3, final_e=False),
    # Franklin's Tale pass (#105). Each entry below was checked against every verse line of all
    # committed texts: it breaks no line that passed without it.
    #
    # Skeat, Notes, note to A.67: "_sovereyn prys_ (suv·rein priis), exceeding great renown."
    # Two syllables, "sov-reyn"; GP.67 scans only so, and with it FranT.1072, 1310, 1325 and
    # 1552. Skeat's text also prints "soverein" (A.2407), the same word. The spelling
    # "soverayn" is not entered: read as two syllables it breaks NPT.4537.
    "sovereyn": LexEntry(ipa="ˈsʊv.rɛin", core=2, final_e=False),
    "soverein": LexEntry(ipa="ˈsʊv.rɛin", core=2, final_e=False),
    # Skeat, Notes, note to F.982: "The _-ie_ in _Aurelie_ is slurred over; _know-e_ is
    # dissyllabic." So "Au-re-lie" is two syllables with an elidable -e, as "glorie" above;
    # F.982 scans only so, and with it F.1007 and F.1037.
    "aurelie": LexEntry(ipa="au.ˈreː.ljə", core=2, final_e=True),
    # Skeat's note to A.31, "_everichon_, for _ever-ich oon_" (entered above), covers his other
    # spellings of the same word: "everichoon" (F.829, "as ye knowen everichoon") and
    # "everichone" (B.429), three syllables before the -e.
    "everichoon": LexEntry(ipa="ˈɛv.rɪ.tʃoːn", core=3, final_e=False),
    "everichone": LexEntry(ipa="ˈɛv.rɪ.tʃɔː.nə", core=3, final_e=True),
    # Final -e clipped, the clipped form printed in Skeat's own text, as "Lordings" (C.329)
    # for "lordinges" above: Skeat prints "as touching daun Catoun" (B.4161) where the
    # Franklin's Tale has "touchinge"; with no -e it mends F.1130 and F.1413 (and D.1988,
    # D.2290).
    "touchinge": LexEntry(ipa="ˈtuː.tʃɪŋg", core=2, final_e=False),
    # Syncope of the participle -ed (§ 19, rule 2: "unless it is particularly convenient to
    # clip them"). Skeat's footnote to B.2172 (Melibee) gives the clipped spelling: "Cp. Ln. be
    # warisshed; Hl. warischt be."; his note there sends the reader to "F. 856, 1138, 1162",
    # the three Franklin's Tale lines, which scan only with "wa-risshed" as two syllables.
    "warisshed": LexEntry(ipa="ˈwa.rɪʃt", core=2, final_e=False),
    # More of Skeat's I for J (see "ielousye" above). His note to F.1252 ("Ianus sit by the
    # fyr"): "In the margin of E. is written--'Janus biceps'". His note to A.96 ("Iuste and
    # eek daunce") translates "'Joust (in a tournament) and dance'". So "Ia-nus" and "Ius-te"
    # begin with a consonant; each form mends the lines where it stands (A.96, 2486, 2604,
    # 2720; F.1098, 1198, 1252).
    "ianus": LexEntry(ipa="ˈdʒaː.nʊs", core=2, final_e=False),
    "iuste": LexEntry(ipa="ˈdʒʊs.tə", core=1, final_e=True),
    "iusten": LexEntry(ipa="ˈdʒʊs.tən", core=2, final_e=False),
    "iustes": LexEntry(ipa="ˈdʒʊs.təs", core=2, final_e=False),
    "iusteth": LexEntry(ipa="ˈdʒʊs.təθ", core=2, final_e=False),
    "iusting": LexEntry(ipa="ˈdʒʊs.tɪŋg", core=2, final_e=False),
    # General Prologue second pass (#133). Checked against every verse line of all committed
    # texts: it breaks no line that passed without it.
    #
    # Final -e clipped, the clipped form printed in Skeat's own text, as "Lordings" (C.329) for
    # "lordinges" and "touching" (B.4161) for "touchinge" above: beside "parisshe" (A.449, 491,
    # 494) Skeat prints "the parish-chirche" (A.3307), "a parish-clerk" (A.3312), "the wyves of
    # the parish faste" (A.3341) and "Sir parish prest" (B.1166). Read "pa-rish", two syllables
    # with no -e, it mends A.449 and A.494 and the Wife of Bath's D.532 ("Bet than our
    # parisshe-preest").
    "parisshe": LexEntry(ipa="ˈpa.rɪʃ", core=2, final_e=False),
    # Wife of Bath pass (#135). Each entry below was checked against every verse line of all
    # committed texts: it breaks no line that passed without it.
    #
    # Skeat, Notes, note to B.1058 ("Twyës she swowned in his owne sighte"): "Both _twyes_ and
    # _owne_ are dissyllabic." His other spelling "owene" is the same word, "ow-ne", one syllable
    # before an elidable -e: it mends D.233, 449, 487 and 1091.
    "owene": LexEntry(ipa="ˈou.nə", core=1, final_e=True),
    # More of Skeat's I for J (see "ielousye" above). His note to B.1172 ("O Iankin, be ye
    # there?"): "'O Johnny, you are there, are you?'". So "Ian-kin" is two syllables; B.1172
    # scans only so, and with it D.595 and D.713. His note to E.1516 ("Your herte hangeth on a
    # Ioly pin"): "'Your heart hangs on a jolly pin,' i. e. is in a merry state." So "Io-ly" is
    # two syllables; E.1516 scans only so, and with it D.456 and D.860 (and, with both entries,
    # D.628, "This Ioly clerk Iankin").
    "iankin": LexEntry(ipa="ˈdʒaŋ.kɪn", core=2, final_e=False),
    "ioly": LexEntry(ipa="ˈdʒɔː.lɪ", core=2, final_e=False),
    # Final -e clipped, the clipped form printed in Skeat's own text: beside "came" (D.971, 995)
    # he prints the preterite "cam" throughout ("The day of wedding cam", E.246; "Whan I first
    # cam to yow", E.655). Read "cam" it mends D.971 and D.995.
    "came": LexEntry(ipa="kam", core=1, final_e=False),
    # A doubled vowel letter is one long vowel, as "caas" and "maad" above: beside "estaat"
    # Skeat prints "estat" ("his hors in greet estat", A.203; "of heigh or lowe estat", A.522),
    # two syllables. "Es-taat" mends D.147 and D.821.
    "estaat": LexEntry(ipa="ˈɛː.staːt", core=2, final_e=False),
    # Medial e not sounded, as "bokeler" above. Skeat's note to D.1195 ("Povert is hateful
    # good") records Morris's proposal "to adopt the reading _hatel_ from MSS. Cp. Pt. Ln.
    # instead of _hateful_": those manuscripts fill the place with a word of two syllables.
    # Skeat keeps "hateful" for its sense, read "hate-ful", two syllables; it mends D.366 and
    # D.1195.
    "hateful": LexEntry(ipa="ˈhaːt.fʊl", core=2, final_e=False),
    # Not entered, because rhyme sounds what the entry would drop (as "sire", left out of the
    # Franklin's Tale pass): "housbonde" read "hous-bond" (Skeat prints "housbond", E.698) would
    # mend D.453, 525, 534 and 745, but at line end it rhymes on a sounded -e with "bonde",
    # "honde", "fonde" and "understonde" (D.29, 377, 451, 479; B.1357). "Mercurie" with a
    # slurred -ie, as "glorie" above, would mend D.697, 699, 703 and 705, but it rhymes with
    # "murye", "murie" and "porphurie" (A.1385, E.1733, G.774), which keep the -ie a syllable.
    # French loans with final stress, or clusters the rules would misread.
    "aprille": LexEntry(ipa="a.ˈprɪl.lə", core=2, final_e=True),
    # Stress pass (#238): upon and namore take the beat on their last syllable (up-ON, na-MORE),
    # where the rules read the u of upon as French u and stressed the first syllable. Source: ten
    # Brink, The Language and Metre of Chaucer, on word accent (page not checked against the
    # printed volume). Measured over the 25 Tales texts, the entries (with bi- as a prefix) raise
    # the stress fit from 9628 to 9876 of 14881 aligned lines.
    "upon": LexEntry(ipa="ʊ.ˈpɔn", core=2, final_e=False),
    "namore": LexEntry(ipa="na.ˈmɔː.rə", core=2, final_e=True),
    "vertu": LexEntry(ipa="vɛr.ˈtyː", core=2, final_e=False),
    "licour": LexEntry(ipa="lɪ.ˈkuːr", core=2, final_e=False),
    "engendred": LexEntry(ipa="ɛn.ˈdʒɛn.drəd", core=3, final_e=False),
    "melodye": LexEntry(ipa="mɛ.lɔ.ˈdiː.ə", core=3, final_e=True),
    "yonge": LexEntry(ipa="ˈjʊŋ.gə", core=1, final_e=True),
    "zephirus": LexEntry(ipa="ˈzɛ.fɪ.rʊs", core=3, final_e=False),
    # Man of Law's Tale pass (#138). Skeat prints I for the consonant J (see "ielousye" above and
    # his notes to A.96, B.1172, E.1516 and F.1252, cited in the passes before this), which the
    # rules read as a vowel syllable. Each form below begins with the consonant, as "ianus" and
    # "iuste" above. Every entry was checked against every verse line of all committed texts: it
    # breaks no line that passed without it, and each mends the lines where the name or word
    # stands (Ianuarie in the Merchant's Tale, Iesu in the Friar's, Iape in the Canon's Yeoman's).
    # Skeat's printed forms, not a reading of the manuscripts, are what is entered.
    "ianuarie": LexEntry(ipa="ˈdʒa.nʊ.ar.iə", core=3, final_e=True),
    "iesu": LexEntry(ipa="ˈdʒeː.zy", core=2, final_e=False),
    "iape": LexEntry(ipa="ˈdʒaː.pə", core=1, final_e=True),
    "iapes": LexEntry(ipa="ˈdʒaː.pəs", core=2, final_e=False),
    "iaped": LexEntry(ipa="ˈdʒaː.pəd", core=2, final_e=False),
    "iolitee": LexEntry(ipa="dʒɔ.lɪ.ˈteː", core=3, final_e=False),
    "iulius": LexEntry(ipa="ˈdʒuː.lɪ.ʊs", core=3, final_e=False),
    "ialousye": LexEntry(ipa="dʒa.lu.ˈziː.ə", core=3, final_e=True),
    "iolif": LexEntry(ipa="ˈdʒɔ.lɪf", core=2, final_e=False),
    "iudas": LexEntry(ipa="ˈdʒuː.das", core=2, final_e=False),
    "iudith": LexEntry(ipa="ˈdʒuː.dɪθ", core=2, final_e=False),
    "iacob": LexEntry(ipa="ˈdʒaː.kɔb", core=2, final_e=False),
    "iustice": LexEntry(ipa="ˈdʒʊs.tɪs", core=2, final_e=False),
    "ioseph": LexEntry(ipa="ˈdʒoː.zɛf", core=2, final_e=False),
    "iew": LexEntry(ipa="dʒyːw", core=1, final_e=False),
    # Not entered: "iolynesse" read with one syllable before the -e would mend two lines but is
    # not a count of the word, and its rhyme ending (-esse) would disagree with the lexicon's IPA.
    # Not entered, because it breaks a line that passes without it: "ioye" read "joy" (Skeat's
    # "Ioye", 85 times) mends 50 lines but breaks KnT.3072 ("O parfyt Ioye, lasting ever-mo")
    # and PhyT.222 ("my laste Ioye also"), which scan with the form as the rules now read it.
    # Knight's Tale second pass (#165). Each entry below sets only the syllable count (``core``
    # and ``final_e``) of a form Skeat prints in the Knight's Tale (and, for a few, elsewhere):
    # the rules split its vowel pair (-ie-, -io-, -eu-, -oe-, -uy-), read his I for J as a vowel,
    # or leave a proper name's -e sounded. The count is the one that makes the printed verse
    # lines in which the form stands scan; the evidence is Skeat's printed lines in the
    # committed corpus (Skeat vol. 5, Knight's Tale, A.859-3108; the glossary entries "Fruyt"
    # and "Meschief" in vol. 6 print the same spellings). Each entry was checked against every
    # verse line of all 27 committed texts: together they mend 82 lines (47 in the Knight's
    # Tale) and break no line that passed without them. Skeat's notes were not checked for these
    # forms; the entries rest on the printed lines alone (README, "Verification status").
    #
    # Not entered, because each breaks a line that passes without it, or changes how a rhyme pair
    # is classified, or stop the rhyme pronunciation correction (a count-only entry gives it no
    # reading: "meschief" against "grief", "iuwyse" against "wyse"):
    # "philostrate" and "saturne" (their -e is a rhyme -e: KnT.1727 gate /
    # Philostrate, KnT.1327 turne / Saturne), "theseus" (as three
    # syllables, 7 lines), "arcite" (5), "palamon" (19), "athenes" (4), "perotheus" (2), "emelye"
    # (1), "ioye" (KnT.3072, PhyT.222), "ladyes", "bodyes", "special", "cruel", "dyen", "diane",
    # "cryed", "pacience", "duetee", "iuno", "arcita", "questioun", "possessioun",
    # "conclusioun", "destruccioun", "habitacioun" and "disposicioun". Their counts vary in
    # Chaucer's verse and stay listed as lexicon failures. ("iuge", left out of this count-only
    # pass because it ends KnT.1719 against "refuge", is entered with Skeat's IPA below.)
    "egeus": LexEntry(core=3, final_e=False),
    "ladies": LexEntry(core=2, final_e=False),
    "rubies": LexEntry(core=2, final_e=False),
    "fiers": LexEntry(core=1, final_e=False),
    "fierse": LexEntry(core=1, final_e=True),
    "foryeve": LexEntry(core=2, final_e=True),
    "vengeaunce": LexEntry(core=2, final_e=True),
    "unyolden": LexEntry(core=3, final_e=False),
    "buried": LexEntry(core=2, final_e=False),
    "caried": LexEntry(core=2, final_e=False),
    "carieth": LexEntry(core=2, final_e=False),
    "haried": LexEntry(core=2, final_e=False),
    "carieden": LexEntry(core=3, final_e=False),
    "tarien": LexEntry(core=2, final_e=False),
    "chieftayn": LexEntry(core=2, final_e=False),
    "habergeoun": LexEntry(core=3, final_e=False),
    "diapred": LexEntry(core=2, final_e=False),
    "deduyt": LexEntry(core=2, final_e=False),
    "fruyt": LexEntry(core=1, final_e=False),
    "variacioun": LexEntry(core=4, final_e=False),
    "progressiouns": LexEntry(core=3, final_e=False),
    "opiniouns": LexEntry(core=3, final_e=False),
    "perpetuelly": LexEntry(core=4, final_e=False),
    "obsequies": LexEntry(core=3, final_e=False),
    "thebane": LexEntry(core=1, final_e=True),
    "moevere": LexEntry(core=2, final_e=True),
    "ielous": LexEntry(core=2, final_e=False),
    "iournee": LexEntry(core=2, final_e=False),
    "disioynt": LexEntry(core=2, final_e=False),
    "atthalante": LexEntry(core=3, final_e=False),
    "clemence": LexEntry(core=1, final_e=True),
    "galgopheye": LexEntry(core=2, final_e=True),
    "suyte": LexEntry(core=1, final_e=True),
    "foryeten": LexEntry(core=3, final_e=False),
    "foryet": LexEntry(core=2, final_e=False),
    # Monk's Prologue and Tale lexicon pass (#166). Each entry below sets the syllable count
    # (``core`` and ``final_e``) of a form Skeat prints in the Monk's Prologue or Tale whose vowel
    # pair the rules split, whose I-for-J spelling they read as a vowel, or whose proper name has
    # a count the rules cannot see. The count is the one that makes the printed verse lines in
    # which the form stands scan; the evidence is Skeat's printed lines in the committed corpus
    # (Skeat vol. 5, Monk's Tale, B. 3079-3942). Each entry was checked against every verse line
    # of all 27 committed texts and breaks no line that passed without it.
    # Skeat's notes were not checked for these forms; the entries rest on the printed lines alone
    # (README, "Verification status"). Each entry also carries an IPA reading with the declared
    # number of syllables, so that the spoken form agrees with the count (the Codex review of
    # #175): it is the rules' transcription with the syllables merged to the counted number, and
    # it was not checked against a pronouncing source.
    #
    # Not entered: a form that stands at the end of a verse line (precious, champioun, glorious,
    # Nabugodonosor, Ierusalem, elaat, dominacioun, Darius, maried, taried, corageous,
    # subieccioun, presumpcioun, cruelly, science, fantasyes, meschief), because a count-only
    # entry gives the rhyme pronunciation correction no reading (the #165 review); and forms
    # whose count varies or that need a final -e decision the printed line cannot settle
    # (Iohn, Religious, Iuge, Ioye, Iewes, Pompeius, Thymalaoe, twyes, Eliachim). They stay
    # listed as lexicon failures.
    "lief": LexEntry(ipa="ˈliːf", core=1, final_e=False),
    "tragedies": LexEntry(ipa="tra.dʒɛ.ˈdiːs", core=3, final_e=False),
    "iudicum": LexEntry(ipa="ˈjuː.dɪ.kʊm", core=3, final_e=False),
    "bodies": LexEntry(ipa="ˈbɔ.dɪs", core=2, final_e=False),
    "centauros": LexEntry(ipa="sɛn.ˈtaurs", core=2, final_e=False),
    "arpies": LexEntry(ipa="ar.ˈpiːs", core=2, final_e=False),
    "reaume": LexEntry(ipa="ˈrɛː.mə", core=1, final_e=True),
    "heriest": LexEntry(ipa="ˈhɛː.rɪst", core=2, final_e=False),
    "leouns": LexEntry(ipa="ˈlɛuns", core=1, final_e=False),
    "odenake": LexEntry(ipa="ˈɔː.dɛ.nak", core=3, final_e=False),
    "ioyned": LexEntry(ipa="ˈjɔi.nəd", core=2, final_e=False),
    "guerdon": LexEntry(ipa="ˈgɛr.dɔn", core=2, final_e=False),
    "thorient": LexEntry(ipa="θɔ.ˈrjɛnt", core=2, final_e=False),
    "estaatly": LexEntry(ipa="ɛ.ˈstaːt.lɪ", core=3, final_e=False),
    "iuppiter": LexEntry(ipa="ˈjuː.pɪ.tər", core=3, final_e=False),
    # Nun's Priest's Prologue, Tale and Epilogue lexicon pass (#167). Each entry below sets the
    # syllable count (``core`` and ``final_e``) of a form Skeat prints in the Nun's Priest's
    # Prologue or Tale whose vowel pair the rules split, or whose I-for-J spelling they read as a
    # vowel. The count is the one that makes the printed verse lines in which the form stands
    # scan; the evidence is Skeat's printed lines in the committed corpus (Skeat vol. 4, Nun's
    # Priest's Tale, B. 3961-4636). Each entry was checked against every verse line of all 27
    # committed texts and breaks no line that passed without it. Skeat's notes were not checked
    # for these forms; the entries rest on the printed lines alone (README, "Verification
    # status"). Each entry carries an IPA reading with the declared number of syllables; it is the
    # rules' transcription merged to the counted number and was not checked against a
    # pronouncing source.
    #
    # Not entered: a form that stands at the end of a verse line (Pertelote, audience, pacience,
    # ascencioun, replecciouns, compleccioun, superfluitee, terciane, beryis, principio, Ilioun,
    # Iade), because a count-only entry gives the rhyme pronunciation correction no reading (the
    # #165 review); and forms whose count the printed line cannot settle (Iohn, Ioye, Iakke,
    # Kenulphus, Mercenrike, Priam, syen, Mulier, Boece, cryen, Hasdrubales); and Piers, whose
    # one-syllable count would break the committed Plowman reconstruction, which reads it as two.
    # They stay listed as lexicon failures.
    "dyete": LexEntry(ipa="ˈdjɛ.tə", core=1, final_e=True),
    "merier": LexEntry(ipa="ˈmɛr.jər", core=2, final_e=False),
    "iust": LexEntry(ipa="ˈdʒʊst", core=1, final_e=False),
    "casuelly": LexEntry(ipa="ˈka.zjʊ.lɪ", core=3, final_e=False),
    "signified": LexEntry(ipa="ˈsɪg.nɪ.faɪd", core=3, final_e=False),
    "scariot": LexEntry(ipa="ˈskar.jɔt", core=2, final_e=False),
    "iangleth": LexEntry(ipa="ˈdʒaŋg.lɛθ", core=2, final_e=False),
    # Franklin's Prologue and Tale second lexicon pass (#204). Each entry below sets the syllable
    # count (``core`` and ``final_e``) of a form Skeat prints in the Franklin's Words, Prologue or
    # Tale whose vowel pair the rules split. The count is the one that makes the printed verse
    # lines in which the form stands scan; the evidence is Skeat's printed lines in the committed
    # corpus (Skeat vol. 5, Franklin's Tale, F. 673-1624). Each entry was checked against every
    # verse line of all 27 committed texts and breaks no line that passed without it. Skeat's notes
    # were not checked for these forms; the entries rest on the printed lines alone (README,
    # "Verification status"). Each IPA is the rules' transcription merged to the counted number of
    # syllables and was not checked against a pronouncing source.
    #
    # Not entered: a form at the end of a verse line (curiously, convenients, continuaunce,
    # penalopee, galathee, cithero), because a count-only entry gives the rhyme pronunciation
    # correction no reading; forms whose count the printed line cannot settle (the Breton and
    # classical names Britaigne, Armorik, Pamphilus, Neptunus, Protheselaus, Demociones, Lacedomie);
    # and common words (sire, madame, wole, toke, lete) whose reading varies from line to line.
    # They stay listed as lexicon failures.
    "considering": LexEntry(ipa="kɔn.ˈsɪ.drɪŋg", core=3, final_e=False),
    "contrarien": LexEntry(ipa="kɔn.ˈtra.rjɛn", core=3, final_e=False),
    "illusion": LexEntry(ipa="ɪ.ˈlyː.zjuːn", core=3, final_e=False),
    "illusiouns": LexEntry(ipa="ɪ.ˈlyː.zjuːns", core=3, final_e=False),
    "mansions": LexEntry(ipa="ˈman.sjʊns", core=2, final_e=False),
    "iolyer": LexEntry(ipa="ˈjɔl.jər", core=2, final_e=False),
    "aries": LexEntry(ipa="ˈa.rjɛs", core=2, final_e=False),
    "superstitious": LexEntry(ipa="sy.pər.ˈstɪ.tʃjʊs", core=4, final_e=False),
    "porcia": LexEntry(ipa="ˈpɔr.sjə", core=2, final_e=False),
    "chief": LexEntry(ipa="ˈtʃiːf", core=1, final_e=False),
    # Not entered: "studie" as a syncope (core=1). The General Prologue triage lists it for
    # GP.184, 303 and 438, and across all 27 texts it also fixes FranT.1124 and SumT.1819, but
    # it breaks KnT.1530 ("In-to a studie he fil sodeynly"), which scans with the full two
    # syllables (#239).
    # Man of Law's and Wife of Bath's lexicon pass (#219). Each entry below sets the syllable count
    # (``core`` and ``final_e``) of a form that Skeat prints in the Man of Law's Introduction,
    # Prologue, Tale or Epilogue or in the Wife of Bath's Prologue or Tale (Skeat vol. 4, Group B;
    # vol. 5, Group D), and whose spelling the rules count one syllable too long: a final -e
    # clipped before a consonant, as Skeat's Notes, Introduction § 19, rule 1 allows of "have",
    # "hadde", "wolde" and a few others "easily picked up by observation", or a medial vowel of
    # an -eth, -ed or -es ending not sounded. The count is the one that makes the printed verse
    # lines in which the form stands scan. Each entry was checked against every verse line of
    # all 27 committed texts (``chaucer triage`` counterfactual, run over the whole corpus rather
    # than the one text) and breaks no line that passed without it; none of these forms stands at
    # the end of a verse line. Skeat's notes were not checked for these forms; the entries rest on
    # the printed lines alone (README, "Verification status"). Each IPA reading has the declared
    # number of syllables; it is the rules' transcription with the clipped vowel dropped and was
    # not checked against a pronouncing source.
    #
    # Not entered: "have", "seye", "alle", "dame", "ioye", "never", "many", "hadde", "wolde",
    # "housbonde" and the other forms the per-text triage ranks highest, because each either
    # breaks a passing line in another text or stands at the end of a verse line, where a
    # count-only entry gives the rhyme pronunciation no reading (Reeve's and Shipman's pass
    # follow-up, #205); "custance" and "constable", whose count varies; and the one-line
    # syncopes ("peter", "bacon", "romain" and the like), which fix a single printed line
    # and rest on nothing else. They stay listed as lexicon failures.
    "shulde": LexEntry(ipa="ˈʃʊld", core=1, final_e=False),
    "fifthe": LexEntry(ipa="ˈfɪfθ", core=1, final_e=False),
    "hise": LexEntry(ipa="ˈhiːz", core=1, final_e=False),
    "none": LexEntry(ipa="ˈnɔːn", core=1, final_e=False),
    "are": LexEntry(ipa="ˈar", core=1, final_e=False),
    "yeveth": LexEntry(ipa="ˈjɛːvθ", core=1, final_e=False),
    "endeth": LexEntry(ipa="ˈɛndθ", core=1, final_e=False),
    "spareth": LexEntry(ipa="ˈspaːrθ", core=1, final_e=False),
    "filled": LexEntry(ipa="ˈfɪld", core=1, final_e=False),
    "eldres": LexEntry(ipa="ˈɛldrs", core=1, final_e=False),
    # Second Nun's and Squire's lexicon pass (#206). Each entry below sets the syllable count
    # (``core`` and ``final_e``) of a form Skeat prints in the Second Nun's Prologue or Tale or in
    # the Squire's Prologue or Tale whose vowel pair the rules split, or whose I-for-J spelling
    # they read as a vowel. The count is the one that makes the printed verse lines in which the
    # form stands scan; the evidence is Skeat's printed lines in the committed corpus (Skeat vol.
    # 5, Group G and Group F). Each entry was checked against every verse line of all 27
    # committed texts and breaks no line that passed without it. Skeat's notes were not checked
    # for these forms; the entries rest on the printed lines alone (README, "Verification
    # status"). Each IPA reading has the declared number of syllables; it is the rules'
    # transcription merged to the counted number and was not checked against a pronouncing source.
    #
    # Not entered: a form that stands at the end of a verse line (Cecilie, salvacioun, religioun,
    # audience, diademe, impressioun, deliciously, protecciouns, reflexiouns, Cambinskan,
    # conioininge, Iustyse, Iolynesse, taried), because a count-only entry gives the rhyme
    # pronunciation correction no reading; a form whose best count breaks a passing line
    # (glorious, fruit, Iuge, Iason, Iohn, Ioye, cruel, ladyes, Valerian, Almachius, Salomon,
    # Canacee); and forms whose count the printed line cannot settle (leos, Cecile, Cristendom,
    # Iory, Iogelours, Alocen, Tyburces, Cambalo, Aristotle, whose -e would have to be elidable
    # in a reading the printed lines do not give). They stay listed as lexicon failures.
    "herien": LexEntry(ipa="ˈhɛr.jən", core=2, final_e=False),
    "lilies": LexEntry(ipa="ˈlɪl.jəs", core=2, final_e=False),
    "question": LexEntry(ipa="ˈkwɛs.tjʊn", core=2, final_e=False),
    "moebles": LexEntry(ipa="ˈmoː.blɛs", core=2, final_e=False),
    "iangle": LexEntry(ipa="ˈdʒaŋ.glə", core=1, final_e=True),
    "iangling": LexEntry(ipa="ˈdʒaŋ.glɪŋg", core=2, final_e=False),
    "iewels": LexEntry(ipa="ˈdʒuː.ɛls", core=2, final_e=False),
    "furial": LexEntry(ipa="ˈfyr.jal", core=2, final_e=False),
    # Skeat, Works, vol. VI, §113 (E.1680): slurring the weak o in ámorously
    # gives three syllables. The IPA approximates that reading with the rules
    # and keeps the final unstressed vowel in the rhyme with attemprely.
    "amorously": LexEntry(ipa="ˈam.ruː.slɪ", core=3, final_e=False),
    "novelryes": LexEntry(ipa="ˈnɔ.vəl.rjəs", core=3, final_e=False),
    "veluettes": LexEntry(ipa="ˈvɛl.vɛ.təs", core=3, final_e=False),
    "mercurius": LexEntry(ipa="ˈmɛr.kyː.rjʊs", core=3, final_e=False),
    "burying": LexEntry(ipa="ˈbyr.jɪŋg", core=2, final_e=False),
    "tiburce": LexEntry(ipa="ˈtɪ.bʊrs", core=2, final_e=False),
    "almache": LexEntry(ipa="ˈal.matʃ", core=2, final_e=False),
    # Reeve's and Shipman's Tales lexicon pass (#205). Each entry below sets the syllable count
    # (``core`` and ``final_e``) of a form Skeat prints in the Reeve's Prologue and Tale or the
    # Shipman's Tale whose vowel pair the rules split. The count is the one that makes the printed
    # verse lines in which the form stands scan (Skeat vol. 5, Reeve's Tale, A. 3919-4324; Shipman's
    # Tale, B. 1190-1624); each entry was checked against every verse line of all 27 committed texts
    # and breaks no line that passed without it. Skeat's notes were not checked for these forms.
    # Each IPA is the rules' transcription merged to the counted number of syllables and was not
    # checked against a pronouncing source. The verse-line-end forms (iay, outrageously,
    # disioint) keep the rules' vowel and ending symbols so the rhyme index still matches them to
    # their rhyme partners.
    #
    # Not entered: Iohn (it breaks passing lines in the Reeve's Tale); frankes and grief (verse-line
    # end forms whose rhyme pairs then conflict with the vowel rules); specially (a verse-line end
    # form whose rhyme-stress reading an entry disables, MLT.1124-1125); baar (it breaks a committed
    # reconstruction line); forms whose count the printed line cannot settle (famulier, delivere,
    # cantebregge, graciously, naturelly, malvesye, tokenes); and common words whose reading varies
    # (sire, there, mery, hevene, neither). They stay listed.
    # Skeat's shorter "specially" at A.15 is a line reading (``readings.py``), not an entry.
    "iay": LexEntry(ipa="ˈdʒai", core=1, final_e=False),
    "outrageously": LexEntry(ipa="ˈuː.tra.dʒjʊs.lɪ", core=4, final_e=False),
    "salutaciouns": LexEntry(ipa="sa.lyː.ˈtaː.sjuːns", core=4, final_e=False),
    "continuelly": LexEntry(ipa="kɔn.ˈtɪ.nwɛl.liː", core=4, final_e=False),
    "disioint": LexEntry(ipa="dɪz.ˈɔint", core=2, final_e=False),
    "lumbardes": LexEntry(ipa="ˈlum.bards", core=2, final_e=False),
    "surely": LexEntry(ipa="ˈsyː.rliː", core=2, final_e=False),
    "manciple": LexEntry(ipa="ˈman.sɪ.plə", core=3, final_e=False),
    # Pronunciation coverage pass (#208). Each entry below sets the syllable count (``core`` and
    # ``final_e``) of a form Skeat prints whose vowel pair or medial vowel the rules count one
    # syllable too many (or whose final -e they miss). The count is the one that makes the printed
    # verse lines in which the form stands scan (Skeat vols. 4-5, the lines of the tale named in
    # each pass test); each entry was checked against every verse line of all 27 committed texts and
    # breaks no line that passed without it, and fixes at least four lines. Skeat's notes were not
    # checked for these forms. Each IPA is the rules' transcription merged to the counted number of
    # syllables and was not checked against a pronouncing source.
    #
    # Not entered: forms that fix only some of their failing lines (namely, pertelote, therby,
    # citee, angel, corage, solas), forms that leave the syllable total unchanged (apayd, magestee),
    # ialous (a count of one cannot be right for a two-syllable spelling and is not understood),
    # forms that end verse lines and whose rhyme pairs then conflict with the vowel rules
    # (adversitee, undertake, maydenhede, worthinesse, sevene, overal, floures, remedie, evene,
    # office), and common words whose reading varies (hevene, sire, mery, madame, degree).
    # They stay listed.
    "sorweful": LexEntry(ipa="ˈsɔrw.fʊl", core=2, final_e=False),
    "loveres": LexEntry(ipa="ˈlʊv.rəs", core=2, final_e=False),
    "someres": LexEntry(ipa="ˈsɔːm.rəs", core=2, final_e=False),
    "somtyme": LexEntry(ipa="ˈsɔm.tɪm", core=2, final_e=False),
    # General Prologue third pass (#253). Each entry below sets the syllable count (``core`` and
    # ``final_e``) of a form Skeat prints whose medial vowel or final -e the rules count one
    # syllable too long: "bretheren" and "fetheres" lose the vowel between th and r, "rekene" is
    # sounded rek'ne, and "wode" is clipped before a consonant. The count is the one that makes
    # the printed verse lines in which the form stands scan (GP.110, GP.252c, GP.107 and GP.401
    # among them). The corpus-wide triage over all 27 texts gives each entry at least four mended
    # lines (bretheren six, wode five, rekene and fetheres four) and no broken line, and none of
    # the four stands at the end of a verse line, so none leaves a rhyme without a reading.
    # Skeat's notes were not checked for these forms; the entries rest on the printed lines alone
    # (README, "Verification status"). Each IPA has the declared number of syllables; it is the
    # rules' transcription with the unsounded vowel dropped and was not checked against a
    # pronouncing source.
    #
    # Not entered: forms that mend fewer than four lines ("maunciple", "studie" without its
    # final -e, "sleves", "studieth", "pomely"), forms that stand at the end of verse lines
    # ("sire", "specially", "meschief", "corage", "swere", "bifalle"; "iame" is entered with
    # IPA below after checking its four rhyme pairs) and "many", "hadde"
    # and the other forms the triage ranks highest, which break passing lines (#205, #239).
    "bretheren": LexEntry(ipa="ˈbrɛːð.rən", core=2, final_e=False),
    "fetheres": LexEntry(ipa="ˈfɛð.rəs", core=2, final_e=False),
    "rekene": LexEntry(ipa="ˈrɛk.nə", core=1, final_e=True),
    "wode": LexEntry(ipa="ˈwɔːd", core=1, final_e=False),
    # General Prologue fourth pass (#256). "bisy" keeps two syllables before a consonant and is
    # slurred to one before a vowel or weak h, as Skeat, Works vol. VI, General Introduction
    # pp. lxiii-lxiv, says of the light syllables, -y among them. The entry mends GP.321,
    # CYT.1442, MerE.2422 and MerT.1560, breaks no passing line and never stands at the end of a
    # verse line. It uses `slurred_before`, not `final_e`, since the word has no final -e, so a
    # pause blocks the slur. Its IPA has two syllables and was not checked against a pronouncing
    # source.
    "bisy": LexEntry(ipa="ˈbɪ.zi", slurred_before=("a", "as", "him", "y")),
    # General Prologue fifth pass (Skeat Notes). Each entry below is backed by Skeat's
    # Notes to the Canterbury Tales (Works vol. 5, 2nd ed., 1900, pinned in
    # printed_checks.json as skeat-1900-vol5) or extends an already-documented spelling
    # family in this lexicon (I for consonant J, -chief as one syllable). Checked against
    # every verse line of all 27 committed texts: together they mend 6 lines (5 in the
    # General Prologue: GP.84, GP.314, GP.340, GP.453, GP.646; plus ClT.134), break none,
    # never stand at a verse-line end, and add zero rhyme-pronunciation conflicts. Each
    # IPA merges the rules' transcription to the counted syllables (not checked against a
    # pronouncing source).
    #
    # - deliver: Skeat vol. 5, note to A.84: "_deliver_, active. Cotgrave gives:
    #   '_delivre de sa personne_, an active, nimble wight.'" (two syllables; mends GP.84,
    #   ClT.134).
    # - iustyce: spelling variant of "iustice" above (Skeat's I for J; mends GP.314).
    # - iulian: Skeat vol. 5, note to A.340 ("_St. Julian_"; I for J; mends GP.340).
    # - coverchiefs: Skeat vol. 5, note to A.453 ("_coverchief_ (_keverchef_, or
    #   _kerchere_, _kerché_)"), matching "chief" above (mends GP.453).
    # - iuris: Skeat vol. 5, note to A.646 ("_Questio quid iuris_ ... _quid juris_";
    #   Latin consonantal i; mends GP.646).
    #
    # Not entered in this count-only pass: "iugement" (I for J; stood at verse-line ends
    # where an un-stressed entry disabled rhyme-stress; entered with full final-stressed IPA
    # in GP pass 9 below); "povre" (Skeat vol. 5, note to A.260: "povr'",
    # breaks 15 passing lines as a lexicon entry; recorded for A.260 in ``readings.py``);
    # "sëynt" (Skeat vol. 5, notes to A.120 and A.509: dissyllabic, breaks GP.509/697 as
    # a lexicon entry; recorded for A.120 in ``readings.py``).
    "deliver": LexEntry(ipa="dɛ.ˈlɪvr", core=2, final_e=False),
    "iustyce": LexEntry(ipa="ˈdʒʊs.tɪs", core=2, final_e=False),
    "iulian": LexEntry(ipa="ˈdʒyː.lɪ.an", core=3, final_e=False),
    "coverchiefs": LexEntry(ipa="ˈkʊv.ər.tʃiːfs", core=3, final_e=False),
    "iuris": LexEntry(ipa="ˈjuː.rɪs", core=2, final_e=False),
    # General Prologue sixth pass (Skeat I-for-J with full IPA). Both forms were omitted from
    # earlier count-only or non-line-end passes because they stand at verse-line ends, where a
    # lexicon entry must supply an IPA that agrees with every rhyme partner. Checked against
    # every verse line of all 27 committed texts: together they mend 23 lines (GP.466 and GP.814
    # in the General Prologue, raising GP 716 -> 718 / 860, plus 21 lines across KnT, MkT, PhyT,
    # SNT, SumT, ClT, FrT, RvT, ShipT, WBP, and ABC), break 0 passing lines, add 0
    # rhyme_vs_vowel_rules conflicts, and resolve 7 final_e_vs_metre conflicts.
    #
    # - iuge: Skeat, Works vol. 6 (skeat-1894-vol6), Glossarial Index, p. 138, lines 27581-27591:
    #   "Iuge (Jyjə), s. judge, ... A 814, B 814, 3266, C 123, G 462; umpire, A 1712, 1864".
    #   Mends 17 lines (GP.814, KnT.1712/1719/1864, MkT.3266, PhyT.123/125/142/147/171/256/258,
    #   ABC.134, SNT.389/462/463, SumT.2031) and resolves KnT.1719/1720 (Iuge / refuge) from
    #   no_ipa_rhyme to feminine (ydʒə).
    # - iame: Skeat, Works vol. 5 (skeat-1900-vol5), note to A.466 ("St. James of Compostella"),
    #   and vol. 6, Index of Proper Names, lines 65172-65176 ("Iame, St. James ... A 466, A 4264,
    #   B 1545, D 312, 1443, E 1154"). Mends all 6 occurrences (GP.466, ClT.1154, FrT.1443,
    #   RvT.4264, ShipT.1545, WBP.312) and preserves all four feminine rhymes (name, game, dame).
    "iuge": LexEntry(ipa="ˈdʒyː.dʒə", core=1, final_e=True),
    "iame": LexEntry(ipa="ˈdʒaː.mə", core=1, final_e=True),
    # General Prologue seventh pass (Skeat §22 ie/aa digraphs and GP.560 with full IPA).
    # Each entry supplies full IPA backed by Skeat's General Introduction (vol. VI,
    # skeat-1894-vol6), Glossarial Index (vol. VI), and Notes (vol. V, skeat-1900-vol5),
    # matching every rhyme partner across all 27 committed texts with zero broken passing
    # lines:
    #
    # - meschief & grief: Skeat vol. VI, General Introduction §22, p. xxviii, lines
    #   1275-1276: "ie (ee); the same as ee, long and close. Not common. Ex. mischief,
    #   also written mischeef (mischeef)." Glossarial Index lines 31652-31658 ("Meschief,
    #   s. misfortune, A 493 ... Mescheef ... See Mischeef"), 32028-32030, 5985-5988
    #   ("A-greef ... A-grief"), 23974 ("Greef, s. grievance, D 2174"); vol. V note to
    #   A.493 (line 3414). Close long eː agrees with all five line-end rhymes (grief 4x:
    #   CYP.712-713, NPT.4083-4084, ShipT.1317-1318, SumT.2189-2190; preef at WBP.247-248),
    #   resolving the two existing rhyme_vs_vowel_rules conflicts at WBP.247-248 and four
    #   no_ipa_rhyme pairs. Together they mend 9 lines (meschief: GP.493, CYT.1072,
    #   KnT.2551, MerT.1454, MkT.3513, MkT.3811; grief: ShipT.1346, SumT.2198, WBP.191)
    #   and break 0.
    # - laas & paas: Skeat vol. VI, General Introduction §22, p. xxvi, lines 1146-1147
    #   ("a long, or aa; (aa) ... before s or ce, as caas or cas (kaas)"), Glossarial
    #   Index lines 28475-28479 ("Las ... Laas, lace, i.e. thick string, A 392; band,
    #   G 574") and 35237-35240 ("Paas ... foot-pace, G 575 ... goon a paas ... C 866.
    #   See Pas"), vol. V note to A.392 (line 3037). Matching "caas" above, they rhyme
    #   cleanly at CYP.574-575 (masculine as), mend 3 lines (CYP.574, MilT.3760,
    #   PardT.866), remove laas from GP.392's lexicon failure, and break 0.
    # - ianglere & goliardeys: Skeat vol. VI, Glossarial Index p. 137 lines 27359-27369
    #   ("Ianglere (Janglerə), s. story-teller, jester, babbler, A 560") and lines
    #   23576-23577 ("Goliardeys, s. buffoon, scurrilous talker, A 560"), vol. V note to
    #   A.560 (lines 3571-3575), with Skeat vol. VI §113 p. xciv lines 4735-4743 (the
    #   vowel i blending with a following vowel; Hengwrt spells "Golyardeys"). Extending
    #   iangle/iangleth/iangling above, they rhyme goliardeys with forneys (masculine ɛis)
    #   at GP.559-560, mend GP.560, and break 0.
    "meschief": LexEntry(ipa="mɛs.ˈtʃeːf", core=2, final_e=False),
    "grief": LexEntry(ipa="greːf", core=1, final_e=False),
    "laas": LexEntry(ipa="laːs", core=1, final_e=False),
    "paas": LexEntry(ipa="paːs", core=1, final_e=False),
    "ianglere": LexEntry(ipa="ˈdʒaŋ.glɛ.rə", core=2, final_e=True),
    "goliardeys": LexEntry(ipa="gɔl.jar.ˈdɛis", core=3, final_e=False),
    # General Prologue ninth pass (Skeat I-for-J and §113 prevocalic i-glide with full IPA).
    # Each entry supplies full IPA backed by Skeat's General Introduction (vol. VI,
    # skeat-1894-vol6), Glossarial Index (vol. VI), and Index of Proper Names (vol. VI),
    # matching every rhyme partner across all 27 committed texts with zero broken passing
    # lines and zero new rhyme_vs_vowel_rules conflicts:
    #
    # - iugement & iugements: Skeat vol. VI (skeat-1894-vol6), Glossarial Index p. 138,
    #   lines 27594-27604 ("Iugement (Jyjəment), s. judgement, decision, A 778, 805, 818,
    #   B 36 ... B 688, C 198; opinion, B 1038, E 53 ... Iugements, pl. decisions, E 439").
    #   Omitted from pass 5 when count-only; final-stressed dʒyː.dʒə.ˈmɛnt matches spent
    #   (GP.833-834, masculine ɛnt) and every rhyme-stressed -ent/-ment partner (assent,
    #   impertinent, argument, comandement) with zero rhyme_vs_vowel_rules conflicts and
    #   resolves one final_e_vs_metre conflict. Mends GP.805, MLT.688, PhyT.198, and ClT.439.
    # - iustyse: Skeat vol. VI (skeat-1894-vol6), Glossarial Index p. 139, lines 27652-27662
    #   ("Iustyse (Jystiizə), s. judge, 1. 37; B 665, C 289, D 1028, G 497 ... (In the form
    #   Iustyse the s is pronounced as z.)"). Omitted from the count-only SN/Sq pass (#206);
    #   full IPA dʒyːs.ˈtiː.zə resolves devyse/wyse rhymes to feminine izə, adds 0 conflicts,
    #   and mends PardW.289, PardT.587, and WBT.1028.
    # - apothecaries & letuaries: Skeat vol. VI §113 p. xciv lines 4735-4743 (the vowel i
    #   blending with a following vowel) and Glossarial Index lines 7032-7034 ("Apothecaries,
    #   preparers of medicines, A 425") and 29297-29302 ("Letuaries, pl. electuaries, A 426").
    #   They rhyme directly at GP.425-426 (arjəs) and mend both lines.
    # - damascien: Skeat vol. VI §113 p. xciv lines 4735-4743 (i blending with following vowel)
    #   and Index of Proper Names lines 64485-64487 ("Damascien, Johannes Damascenus, A 433").
    #   Mends GP.433 and breaks 0 lines.
    "iugement": LexEntry(ipa="dʒyː.dʒə.ˈmɛnt", core=3, final_e=False),
    "iugements": LexEntry(ipa="dʒyː.dʒə.ˈmɛnts", core=3, final_e=False),
    "iustyse": LexEntry(ipa="dʒyːs.ˈtiː.zə", core=2, final_e=True),
    "apothecaries": LexEntry(ipa="a.pɔ.ðɛ.ˈkaːr.jəs", core=5, final_e=False),
    "letuaries": LexEntry(ipa="lɛ.tʊ.ˈaːr.jəs", core=4, final_e=False),
    "damascien": LexEntry(ipa="da.mas.ˈjɛn", core=3, final_e=False),
}


def merge(extra: Lexicon | None) -> Lexicon:
    """Return the default lexicon updated with caller-supplied entries."""
    if not extra:
        return DEFAULT_LEXICON
    merged = dict(DEFAULT_LEXICON)
    merged.update({k.lower(): v for k, v in extra.items()})
    return merged


def entries_from_json(data: dict[str, dict[str, object]]) -> Lexicon:
    """Build a lexicon from a JSON-style mapping (used by fixtures and the CLI)."""
    out: Lexicon = {}
    for word, spec in data.items():
        unknown = set(spec) - {"ipa", "core", "final_e"}
        if unknown:
            raise ValueError(f"lexicon entry {word!r} has unknown keys {sorted(unknown)}")
        ipa = spec.get("ipa")
        core = spec.get("core")
        final_e = spec.get("final_e")
        out[word.lower()] = LexEntry(
            ipa=None if ipa is None else str(ipa),
            core=None if core is None else int(core),  # type: ignore[call-overload]
            final_e=None if final_e is None else bool(final_e),
        )
    return out
