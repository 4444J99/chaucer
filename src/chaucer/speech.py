"""A mechanical speech approximation: Middle English IPA to sound, standard library only.

This is not a model of how Chaucer sounded. It is a small additive formant synthesiser that turns
the transcriber's IPA into a waveform by fixed rules, so a reader can hear the shape of a line:
which syllables are counted, where a final -e is sounded or elided, long against short vowels.

* :func:`parse_ipa` splits an IPA word into phones (``ː`` lengthens, ``ˈ`` marks the stressed
  syllable, ``.`` is a syllable break; ``tʃ`` and ``dʒ`` are affricates).
* :func:`spoken_ipa` silences schwas the scansion does not count (an elided final -e, or a
  lexicon count such as ``buried`` as two syllables).
* :func:`plan_line` turns a scanned line into a *plan*: a flat list of integers, three per segment
  (phone code, duration in 10 ms units, stress flag). The plan is the whole interface between the
  rules and the sound.
* :func:`render_plan` renders a plan to samples. :data:`PLAYER_JS` is the same function in
  JavaScript for the reader pages; a test runs both and compares the samples.
* :func:`wav_bytes` writes 16-bit mono WAV with the :mod:`wave` module.

Every step is deterministic: no randomness (noise is a fixed 32-bit xorshift sequence reset for
each plan), no timestamps, no network.
"""

from __future__ import annotations

import io
import json
import math
import re
import wave
from dataclasses import dataclass

from .middle_english import Lexicon, scan_line
from .middle_english.scansion import ELIDED_H, ELIDED_VOWEL, WordScan

SAMPLE_RATE = 11025
NOTICE = (
    "Mechanical approximation: a fixed-rule formant synthesiser reading the transcriber's IPA. "
    "It is not a recording, not a reconstruction of any speaker, and makes no claim about "
    "intonation; it lets you hear syllable count, vowel length and final -e."
)


@dataclass(frozen=True)
class Phone:
    """One synthesiser phone: its sound class and acoustic targets."""

    symbol: str
    kind: str  # vowel, nasal, liquid, glide, fricative, vfricative, stop, vstop, aspirate, pause
    formants: tuple[int, int, int]  # Hz; for fricatives the first is the noise centre
    description: str


# Formant targets are textbook averages for an adult voice, rounded; they are an approximation
# chosen for audibility, not a measurement of Middle English.
PHONES: tuple[Phone, ...] = (
    Phone("_", "pause", (0, 0, 0), "pause (punctuation)"),
    Phone("a", "vowel", (730, 1090, 2440), "open front-central vowel, as in German Mann"),
    Phone("e", "vowel", (400, 2100, 2700), "close-mid front vowel, as in French été"),
    Phone("ɛ", "vowel", (550, 1770, 2490), "open-mid front vowel, as in English bet"),
    Phone("i", "vowel", (280, 2250, 2900), "close front vowel, as in English machine"),
    Phone("ɪ", "vowel", (390, 1990, 2550), "near-close front vowel, as in English bit"),
    Phone("o", "vowel", (450, 830, 2600), "close-mid back rounded vowel, as in French eau"),
    Phone("ɔ", "vowel", (570, 840, 2410), "open-mid back rounded vowel, as in British English hot"),
    Phone("u", "vowel", (300, 870, 2240), "close back rounded vowel, as in English food"),
    Phone("ʊ", "vowel", (440, 1020, 2240), "near-close back rounded vowel, as in English put"),
    Phone("y", "vowel", (280, 1650, 2200), "close front rounded vowel, as in French tu"),
    Phone("ə", "vowel", (500, 1500, 2500), "schwa, the unstressed final -e, as in English sofa"),
    Phone("m", "nasal", (250, 1100, 2300), "bilabial nasal"),
    Phone("n", "nasal", (250, 1700, 2600), "alveolar nasal"),
    Phone("ŋ", "nasal", (250, 2000, 2700), "velar nasal, as in English sing"),
    Phone("l", "liquid", (360, 1300, 2700), "alveolar lateral"),
    Phone("r", "liquid", (420, 1300, 1600), "alveolar r, trilled or tapped"),
    Phone("w", "glide", (300, 610, 2200), "labial-velar approximant"),
    Phone("j", "glide", (280, 2250, 2900), "palatal approximant, as in English yes"),
    Phone("f", "fricative", (3000, 0, 0), "voiceless labiodental fricative"),
    Phone("θ", "fricative", (3200, 0, 0), "voiceless dental fricative, as in English thin"),
    Phone("s", "fricative", (4200, 0, 0), "voiceless alveolar fricative"),
    Phone("ʃ", "fricative", (2600, 0, 0), "voiceless postalveolar fricative, as in English ship"),
    Phone("ç", "fricative", (3300, 0, 0), "voiceless palatal fricative, as in German ich"),
    Phone("x", "fricative", (1500, 0, 0), "voiceless velar fricative, as in German Bach"),
    Phone("h", "aspirate", (1500, 0, 0), "voiceless glottal fricative"),
    Phone("v", "vfricative", (3000, 0, 0), "voiced labiodental fricative"),
    Phone("ð", "vfricative", (3200, 0, 0), "voiced dental fricative, as in English this"),
    Phone("z", "vfricative", (4200, 0, 0), "voiced alveolar fricative"),
    Phone("ʒ", "vfricative", (2600, 0, 0), "voiced postalveolar fricative, as in English vision"),
    Phone("p", "stop", (800, 0, 0), "voiceless bilabial stop"),
    Phone("t", "stop", (3500, 0, 0), "voiceless alveolar stop"),
    Phone("k", "stop", (1800, 0, 0), "voiceless velar stop"),
    Phone("b", "vstop", (800, 0, 0), "voiced bilabial stop"),
    Phone("d", "vstop", (3500, 0, 0), "voiced alveolar stop"),
    Phone("g", "vstop", (1800, 0, 0), "voiced velar stop"),
)
CODE = {p.symbol: n for n, p in enumerate(PHONES)}
# Symbols the transcriber may emit that are rendered as another phone.
ALIASES = {"c": "k", "ɡ": "g"}
AFFRICATES = {"tʃ": ("t", "ʃ"), "dʒ": ("d", "ʒ")}
VOWELS = frozenset(p.symbol for p in PHONES if p.kind == "vowel")
_LONG_VOWEL = re.compile(f"[{''.join(sorted(VOWELS))}]+ː")

# Durations in 10 ms units.
_DURATION = {
    "pause": 15,
    "nasal": 6,
    "liquid": 6,
    "glide": 5,
    "fricative": 9,
    "vfricative": 7,
    "aspirate": 5,
    "stop": 8,
    "vstop": 7,
}
_SHORT, _LONG, _SCHWA, _STRESS_EXTRA = 9, 16, 6, 3
_PAUSE_PUNCT = re.compile(r"[,;:.!?]")


@dataclass(frozen=True)
class Segment:
    """One parsed phone of a word: symbol, long vowel flag, and whether its syllable is stressed."""

    symbol: str
    long: bool
    stressed: bool


def parse_ipa(ipa: str) -> list[Segment]:
    """Split one word's IPA into segments; unknown symbols raise :class:`ValueError`."""
    out: list[Segment] = []
    stressed = False
    multi = "." in ipa
    i = 0
    while i < len(ipa):
        ch = ipa[i]
        if ch == ".":
            stressed = False
            i += 1
            continue
        if ch == "ˈ":
            stressed = True
            i += 1
            continue
        pair = ipa[i : i + 2]
        if pair in AFFRICATES:
            for sym in AFFRICATES[pair]:
                out.append(Segment(sym, False, stressed))
            i += 2
            continue
        sym = ALIASES.get(ch, ch)
        if sym not in CODE:
            raise ValueError(f"no phone for {ch!r} in {ipa!r}")
        long = i + 1 < len(ipa) and ipa[i + 1] == "ː"
        # A monosyllable carries no stress mark; its vowel is given stress so it is not clipped.
        out.append(Segment(sym, long, stressed or (not multi and sym in VOWELS)))
        i += 2 if long else 1
    return out


def spoken_pieces(ipa: str, counted: int, elided: bool = False) -> list[tuple[str, bool]]:
    """Split ``ipa`` into ``(text, silent)`` pieces so it has ``counted`` syllables.

    The scansion may count fewer syllables than the IPA shows: an elided final -e, or a lexicon
    entry that sets a count without a pronunciation (``buried`` as two syllables). Unstressed schwas
    are silenced from the end of the word until the counts agree; the consonants around a silenced
    schwa join the syllable before it. A word with no schwa to silence is left as it is. When the
    scansion ``elided`` the final -e, the final schwa is silenced even if the transcriber marked
    it stressed (``Reve`` as ``rɛ.ˈvə``). A one-syllable word counted as none (``so`` slurred into
    the next word's vowel) has its long vowel silenced.
    """
    sylls = ipa.split(".")
    excess = len(sylls) - counted
    silent: set[int] = set()
    marks: dict[int, str] = {}
    if elided and excess > 0 and sylls[-1].endswith("ə"):
        silent.add(len(sylls) - 1)
        excess -= 1
    for n in range(len(sylls) - 1, -1, -1):
        if excess <= 0:
            break
        if n not in silent and "ə" in sylls[n] and not sylls[n].startswith("ˈ"):
            silent.add(n)
            marks[n] = "ə"
            excess -= 1
    if excess > 0 and len(sylls) > 1 and sylls[-1].endswith("i") and not sylls[-1].startswith("ˈ"):
        # a light -y (``bisy``) slurred before a vowel: the final i is silenced like a schwa
        silent.add(len(sylls) - 1)
        marks[len(sylls) - 1] = "i"
        excess -= 1
    if excess > 0 and counted == 0 and len(sylls) == 1 and (long := _LONG_VOWEL.search(ipa)):
        # a monosyllable (``so``) blended into the next word's vowel: only its consonants remain
        silent.add(0)
        marks[0] = long.group()
        excess -= 1
    pieces: list[tuple[str, bool]] = []
    for n, syl in enumerate(sylls):
        if n and n not in silent:
            pieces.append((".", False))
        if n in silent:
            mark = marks.get(n, "ə")
            head, _, tail = syl.rpartition(mark)
            # the syllable is gone, so its stress mark goes with it
            pieces += [(head.replace("ˈ", ""), False), (mark, True), (tail, False)]
        else:
            pieces.append((syl, False))
    return [(t, quiet) for t, quiet in pieces if t]


def spoken_ipa(ipa: str, counted: int, elided: bool = False) -> str:
    """The IPA as spoken in the line, with ``counted`` syllables (see :func:`spoken_pieces`)."""
    return "".join(t for t, quiet in spoken_pieces(ipa, counted, elided) if not quiet)


def is_elided(word: WordScan) -> bool:
    """Whether the scansion elided this word's final -e."""
    return word.final_e in (ELIDED_VOWEL, ELIDED_H)


def plan_line(text: str, lexicon: Lexicon | None = None) -> list[int]:
    """Scan ``text`` and return its synthesis plan: ``[code, duration, stress, ...]``."""
    scan = scan_line(text, lexicon)
    gaps = _pauses_after_words(text, len(scan.words))
    plan: list[int] = []
    for n, word in enumerate(scan.words):
        spoken = spoken_ipa(word.ipa, word.syllables, is_elided(word))
        for seg in parse_ipa(spoken):
            phone = PHONES[CODE[seg.symbol]]
            if phone.kind == "vowel":
                dur = _SCHWA if seg.symbol == "ə" else (_LONG if seg.long else _SHORT)
                dur += _STRESS_EXTRA if seg.stressed and seg.symbol != "ə" else 0
            else:
                dur = _DURATION[phone.kind]
            plan += [CODE[seg.symbol], dur, 1 if seg.stressed else 0]
        if gaps[n]:
            plan += [CODE["_"], _DURATION["pause"], 0]
    return plan


def _pauses_after_words(text: str, count: int) -> list[bool]:
    """Whether punctuation follows each word (a pause after the last word is dropped)."""
    from .middle_english.phonology import WORD_RE

    spans = [m.end() for m in WORD_RE.finditer(text)]
    starts = [m.start() for m in WORD_RE.finditer(text)] + [len(text)]
    gaps = [bool(_PAUSE_PUNCT.search(text[end : starts[k + 1]])) for k, end in enumerate(spans)]
    gaps = (gaps + [False] * count)[:count]
    if gaps:
        gaps[-1] = False
    return gaps


def phone_table() -> list[list[object]]:
    """The phone parameters as JSON-ready rows ``[symbol, kind, f1, f2, f3]`` for the player."""
    return [[p.symbol, p.kind, *p.formants] for p in PHONES]


# --------------------------------------------------------------------------- rendering

_BANDWIDTH = (90.0, 120.0, 160.0)
_WEIGHT = (1.0, 0.6, 0.3)
_VOICED_GAIN = {
    "vowel": 1.0,
    "nasal": 0.45,
    "liquid": 0.6,
    "glide": 0.55,
    "vfricative": 0.3,
    "vstop": 0.3,
}
# Obstruents are voiced with a low "voice bar", not with their noise centre as a formant.
_VOICE_BAR = (250, 0, 0)
_RESONANT = frozenset({"vowel", "nasal", "liquid", "glide"})
_NOISE_GAIN = {"fricative": 0.5, "vfricative": 0.3, "aspirate": 0.25, "stop": 0.6, "vstop": 0.45}


def render_plan(plan: list[int], rate: int = SAMPLE_RATE) -> list[float]:
    """Render a plan to samples in ``[-1, 1]``; the JavaScript player follows the same steps."""
    out: list[float] = []
    noise = 2463534242
    low = 0.0
    total = sum(plan[k + 1] for k in range(0, len(plan), 3)) or 1
    elapsed = 0
    for k in range(0, len(plan), 3):
        code, dur, stressed = plan[k], plan[k + 1], plan[k + 2]
        phone = PHONES[code]
        kind = phone.kind
        n = dur * rate // 100
        # Pitch: 110 Hz, 135 Hz on a stressed syllable, falling by 15% over the line.
        f0 = (135.0 if stressed else 110.0) * (1.0 - 0.15 * elapsed / total)
        elapsed += dur
        ramp = max(1, rate // 125)  # 8 ms fade in and out
        harmonics = []
        if kind in _VOICED_GAIN:
            formants = phone.formants if kind in _RESONANT else _VOICE_BAR
            h = 1
            while h * f0 < rate / 2 and h <= 40:
                f = h * f0
                amp = 0.0
                for j in range(3):
                    if formants[j]:
                        amp += _WEIGHT[j] * math.exp(-(((f - formants[j]) / _BANDWIDTH[j]) ** 2))
                harmonics.append((2.0 * math.pi * f / rate, amp / math.sqrt(h)))
                h += 1
        for i in range(n):
            if kind == "pause":
                out.append(0.0)
                continue
            env = min(1.0, (i + 1) / ramp, (n - i) / ramp)
            value = 0.0
            if harmonics and not (kind == "vstop" and i >= n * 3 // 4):
                gain = _VOICED_GAIN.get(kind, 0.15)
                value += gain * 0.25 * sum(a * math.sin(w * i) for w, a in harmonics)
            if kind in _NOISE_GAIN:
                noise ^= (noise << 13) & 0xFFFFFFFF
                noise ^= noise >> 17
                noise ^= (noise << 5) & 0xFFFFFFFF
                white = noise / 2147483648.0 - 1.0
                low += 0.35 * (white - low)
                carrier = math.sin(2.0 * math.pi * phone.formants[0] * i / rate)
                burst = kind in ("stop", "vstop")
                if not burst or i >= n * 3 // 4:  # a stop is closure, then a burst
                    value += _NOISE_GAIN[kind] * (low * carrier + 0.3 * white)
            out.append(max(-1.0, min(1.0, value * env)))
    return out


def wav_bytes(samples: list[float], rate: int = SAMPLE_RATE) -> bytes:
    """16-bit mono WAV bytes for ``samples``."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(
            b"".join(round(s * 32767).to_bytes(2, "little", signed=True) for s in samples)
        )
    return buf.getvalue()


def speak(text: str, lexicon: Lexicon | None = None) -> bytes:
    """WAV bytes for one line of verse."""
    return wav_bytes(render_plan(plan_line(text, lexicon)))


# The same renderer for the browser. PHONES is substituted with :func:`phone_table` as JSON.
PLAYER_JS = """
const SAMPLE_RATE = %(rate)d;
const PHONES = %(phones)s;
const BANDWIDTH = [90, 120, 160], WEIGHT = [1, 0.6, 0.3];
const VOICED = {vowel: 1, nasal: 0.45, liquid: 0.6, glide: 0.55, vfricative: 0.3, vstop: 0.3};
const RESONANT = {vowel: 1, nasal: 1, liquid: 1, glide: 1};
const VOICE_BAR = [250, 0, 0];
const NOISE = {fricative: 0.5, vfricative: 0.3, aspirate: 0.25, stop: 0.6, vstop: 0.45};
function renderPlan(plan, rate) {
  rate = rate || SAMPLE_RATE;
  const out = [];
  let noise = 2463534242, low = 0, elapsed = 0, total = 0;
  for (let k = 0; k < plan.length; k += 3) total += plan[k + 1];
  total = total || 1;
  for (let k = 0; k < plan.length; k += 3) {
    const code = plan[k], dur = plan[k + 1], stressed = plan[k + 2];
    const kind = PHONES[code][1], formants = PHONES[code].slice(2);
    const n = Math.floor(dur * rate / 100);
    const f0 = (stressed ? 135 : 110) * (1 - 0.15 * elapsed / total);
    elapsed += dur;
    const ramp = Math.max(1, Math.floor(rate / 125));
    const harmonics = [];
    if (kind in VOICED) {
      const vf = kind in RESONANT ? formants : VOICE_BAR;
      for (let h = 1; h * f0 < rate / 2 && h <= 40; h++) {
        const f = h * f0;
        let amp = 0;
        for (let j = 0; j < 3; j++) {
          if (vf[j]) {
            const x = (f - vf[j]) / BANDWIDTH[j];
            amp += WEIGHT[j] * Math.exp(-(x ** 2));
          }
        }
        harmonics.push([2 * Math.PI * f / rate, amp / Math.sqrt(h)]);
      }
    }
    for (let i = 0; i < n; i++) {
      if (kind === "pause") { out.push(0); continue; }
      const env = Math.min(1, (i + 1) / ramp, (n - i) / ramp);
      let value = 0;
      if (harmonics.length && !(kind === "vstop" && i >= Math.floor(n * 3 / 4))) {
        const gain = kind in VOICED ? VOICED[kind] : 0.15;
        let s = 0;
        for (const [w, a] of harmonics) s += a * Math.sin(w * i);
        value += gain * 0.25 * s;
      }
      if (kind in NOISE) {
        noise = (noise ^ (noise << 13)) >>> 0;
        noise = (noise ^ (noise >>> 17)) >>> 0;
        noise = (noise ^ (noise << 5)) >>> 0;
        const white = noise / 2147483648 - 1;
        low += 0.35 * (white - low);
        const carrier = Math.sin(2 * Math.PI * formants[0] * i / rate);
        const burst = kind === "stop" || kind === "vstop";
        if (!burst || i >= Math.floor(n * 3 / 4)) {
          value += NOISE[kind] * (low * carrier + 0.3 * white);
        }
      }
      out.push(Math.max(-1, Math.min(1, value * env)));
    }
  }
  return out;
}
"""


def player_js() -> str:
    """The JavaScript renderer with the phone table filled in."""
    phones = json.dumps(phone_table(), ensure_ascii=False, separators=(",", ":"))
    return PLAYER_JS % {"rate": SAMPLE_RATE, "phones": phones}
