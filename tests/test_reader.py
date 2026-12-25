"""Read-aloud reader: IPA parsing, elision, plans, synthesis parity, WAV, pages and CLI."""

from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import wave
from io import BytesIO
from pathlib import Path

import pytest

from chaucer import glossary, reader, speech
from chaucer.cli import main
from chaucer.corpus import parse_corpus
from chaucer.middle_english import scan_line, transcribe_text

ROOT = Path(__file__).parent.parent
STEMS = (
    "gp",
    "knt",
    "mil",
    "rv",
    "ck",
    "ml",
    "wb",
    "fr",
    "sum",
    "cl",
    "mer",
    "sq",
    "fkl",
    "phy",
    "pard",
    "shp",
    "pri",
    "th",
    "mel",
    "mk",
    "npt",
    "sn",
    "cy",
    "mcp",
    "pars",
)
TEXTS = [ROOT / "corpus" / f"chaucer_{s}_skeat.txt" for s in STEMS]
PAGES = ROOT / "corpus" / "reader"
GP1 = "Whan that Aprille with his shoures soote"


def _lines(path: Path):
    return parse_corpus(path.read_bytes(), path.stem)


def test_every_symbol_the_transcriber_emits_has_a_phone():
    for path in TEXTS:
        for line in _lines(path):
            for _, ipa in transcribe_text(line.text):
                assert speech.parse_ipa(ipa)


def test_parse_ipa_reads_length_stress_and_affricates():
    segs = speech.parse_ipa("ˈtʃɪr.tʃə")
    assert [s.symbol for s in segs] == ["t", "ʃ", "ɪ", "r", "t", "ʃ", "ə"]
    assert [s.stressed for s in segs] == [True] * 4 + [False] * 3
    soote = speech.parse_ipa("ˈsoː.tə")
    assert soote[1].symbol == "o" and soote[1].long and not soote[3].long
    assert speech.parse_ipa("ðat")[1].stressed  # a monosyllable's vowel is not clipped
    with pytest.raises(ValueError, match="no phone"):
        speech.parse_ipa("ʔa")


@pytest.mark.parametrize(
    ("ipa", "counted", "spoken"),
    [
        ("ˈdrɔx.tə", 1, "ˈdrɔxt"),  # elided final -e
        ("ˈdrɔx.tə", 2, "ˈdrɔx.tə"),
        ("ˈlʊ.vəd", 1, "ˈlʊvd"),  # lexicon count without a pronunciation
        ("ˈʃuː.rəs", 2, "ˈʃuː.rəs"),
        ("ˈɛvr", 1, "ˈɛvr"),
        ("a.ˈprɪl.lə", 2, "a.ˈprɪll"),
        ("ˈbaː.tʃə", 1, "ˈbaːtʃ"),
        ("rɛ.ˈvə", 2, "rɛ.ˈvə"),  # a stressed schwa is kept unless the scansion elided it
    ],
)
def test_spoken_ipa_silences_only_uncounted_unstressed_schwas(ipa, counted, spoken):
    assert speech.spoken_ipa(ipa, counted) == spoken


def test_an_elided_final_e_is_silent_even_when_marked_stressed():
    assert speech.spoken_ipa("rɛ.ˈvə", 1, elided=True) == "rɛv"
    line = "The Reve and the Millere"
    scan = scan_line(line)
    reve = scan.words[1]
    assert speech.is_elided(reve)
    assert "<s>ə</s>" in reader.spoken_ipa_html(scan).split()[1]
    codes = speech.plan_line(line)[0::3]
    assert sum(speech.PHONES[c].kind == "vowel" for c in codes) == scan.syllables == 7


def test_index_links_are_url_encoded(tmp_path):
    odd = tmp_path / "a#b.txt"
    odd.write_text("X.1\tWhan that Aprille with his shoures soote\n", "utf-8")
    pages = reader.build([odd], tmp_path / "out")
    assert 'href="a%23b.html"' in pages["index.html"] and (tmp_path / "out" / "a#b.html").exists()


def test_playback_follows_a_count_only_lexicon_entry():
    scan = scan_line("He buried him")
    assert [w.syllables for w in scan.words] == [1, 2, 1]
    vowels = [
        c for c in speech.plan_line("He buried him")[0::3] if speech.PHONES[c].kind == "vowel"
    ]
    assert len(vowels) == 4
    assert "ˈbyː.rɪ<s>ə</s>d" in reader.spoken_ipa_html(scan)


def test_voiced_stops_are_voiced_during_closure():
    for voiced, voiceless in (("b", "p"), ("d", "t"), ("g", "k")):
        v = speech.render_plan([speech.CODE[voiced], 8, 0])
        u = speech.render_plan([speech.CODE[voiceless], 8, 0])
        closure = len(v) * 3 // 4
        assert max(abs(x) for x in v[:closure]) > 0.01
        assert max(abs(x) for x in u[:closure]) == 0.0


def test_build_refuses_colliding_page_names(tmp_path):
    index = tmp_path / "index.txt"
    index.write_text("X.1\tWhan that Aprille\n", "utf-8")
    with pytest.raises(ValueError, match="index page"):
        reader.build([index], tmp_path / "out")
    with pytest.raises(ValueError, match="same page"):
        reader.build([TEXTS[2], TEXTS[2]], tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_plan_sounds_a_counted_e_and_drops_an_elided_one():
    schwa = speech.CODE["ə"]
    counted = speech.plan_line("The droghte hath")  # -e before a weak h: elided
    sounded = speech.plan_line("The droghte made")  # before a consonant: counted
    assert counted[0::3].count(schwa) == 1  # only "The"
    assert sounded[0::3].count(schwa) == 3  # "The", "droghte" and line-final "made"
    assert speech.plan_line("soote, The")[0::3].count(speech.CODE["_"]) == 1  # comma pause
    assert speech.plan_line(GP1) == speech.plan_line(GP1)


def test_wav_is_deterministic_16_bit_mono():
    data = speech.speak(GP1)
    assert data == speech.speak(GP1)
    plan = speech.plan_line(GP1)
    with wave.open(BytesIO(data)) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 11025)
        expected = sum(d * speech.SAMPLE_RATE // 100 for d in plan[1::3])
        assert w.getnframes() == expected


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node to run the page's player")
def test_the_page_player_renders_the_same_samples(tmp_path):
    plan = speech.plan_line("The droghte of March hath perced to the roote, nyght chirche")
    script = tmp_path / "p.js"
    script.write_text(
        speech.player_js()
        + f"\nprocess.stdout.write(JSON.stringify(renderPlan({json.dumps(plan)})));",
        "utf-8",
    )
    out = subprocess.run(["node", str(script)], capture_output=True, text=True, check=True)
    js = json.loads(out.stdout)
    py = speech.render_plan(plan)
    assert len(js) == len(py) and max(abs(a - b) for a, b in zip(js, py, strict=True)) < 1e-9


def test_syllable_pattern_has_one_mark_per_counted_syllable():
    for line in _lines(TEXTS[0]):
        scan = scan_line(line.text)
        assert len(reader.syllable_pattern(scan).replace(" ", "")) == scan.syllables
    assert reader.syllable_pattern(scan_line(GP1)) == "· · x/x · · /x /x"


def test_spoken_ipa_html_strikes_the_elided_schwa():
    out = reader.spoken_ipa_html(scan_line("The droghte of March"))
    assert "ˈdrɔxt<s>ə</s>" in out and out.startswith("ðə ")


def test_committed_pages_match_a_fresh_build(tmp_path):
    pages = reader.build(TEXTS, tmp_path)
    variants = ["gp-variants.html"]  # the General Prologue's Hengwrt / Ellesmere view
    expected = [f"{s}.html" for s in STEMS] + ["index.html", "unglossed.tsv", *variants]
    assert sorted(pages) == sorted(expected)
    for name, page in pages.items():
        assert (PAGES / name).read_text("utf-8") == page, name


def test_pages_are_offline_and_complete():
    gp = (PAGES / "gp.html").read_text("utf-8")
    assert not re.search(r"""(src|href)=["']?(https?:)?//""", gp)
    assert gp.count('class="line ') == 860 and html.escape(speech.NOTICE) in gp
    assert 'id="key"' in gp and "renderPlan" in gp
    used = {
        s.symbol
        for line in _lines(TEXTS[0])
        for w in scan_line(line.text).words
        for s in speech.parse_ipa(w.ipa)
    }
    keyed = set(re.findall(r"</button></td><td>([^<]+)</td>", gp))
    assert used <= keyed
    index = (PAGES / "index.html").read_text("utf-8")
    for href in (f"{s}.html" for s in STEMS):
        assert f'href="{href}"' in index
    report = json.loads((ROOT / "corpus" / "chaucer_gp_skeat.report.json").read_text("utf-8"))
    passed, rate = report["summary"]["passed"], report["summary"]["pass_rate"]
    assert f"{passed} ({rate:.2%})" in index  # the same totals as the committed report


def test_gloss_panel_keyboard_preserves_controls_and_navigates_words():
    gp = (PAGES / "gp.html").read_text("utf-8")
    assert 'const targetWord = e.target.closest && e.target.closest(".w");' in gp
    navigation = '["ArrowRight", "ArrowLeft", "ArrowDown", "ArrowUp", "Home", "End"]'
    assert f"const navigation = {navigation}" in gp
    assert 'targetWord && (e.key === "Enter" || e.key === " ")' in gp
    assert "navigation && !tip.hidden && e.target.closest &&" in gp
    assert 'e.target.closest("#gloss") ? current : null' in gp


def test_rhyme_royal_stanzas_open_with_a_rule_on_the_reader_page():
    page = (PAGES / "ml.html").read_text("utf-8")
    # 5 stanzas in the Prologue and 147 in the Tale; the couplet parts get no stanza rule
    assert page.count('<div class="line ok st"') + page.count('<div class="line fail st"') == 152
    assert (
        '<div class="line ok st" id="MLT.134">' in page
        or 'class="line fail st" id="MLT.134"' in page
    )
    assert ' st" id="MLI.1"' not in page and ' st" id="MLT.135"' not in page


def test_clerks_tale_and_envoy_open_each_stanza_with_a_rule():
    page = (PAGES / "cl.html").read_text("utf-8")
    # 160 rhyme-royal stanzas in the Tale and 6 sixains in the Envoy; the Prologue is couplets
    assert page.count('<div class="line ok st"') + page.count('<div class="line fail st"') == 166
    for ref in ("ClT.57", "ClEnv.1177", "ClEnv.1207"):
        assert f' st" id="{ref}"' in page
    assert ' st" id="ClP.1"' not in page and ' st" id="ClEnv.1178"' not in page


def test_cli_read_aloud_and_speak(tmp_path, capsys):
    assert main(["read-aloud", str(TEXTS[2]), "-o", str(tmp_path)]) == 0
    assert (tmp_path / "mil.html").exists() and (tmp_path / "index.html").exists()
    capsys.readouterr()
    out = tmp_path / "gp1.wav"
    assert main(["speak", GP1, "-o", str(out)]) == 0
    assert out.read_bytes() == speech.speak(GP1)
    assert "Mechanical approximation" in capsys.readouterr().err
    assert main(["read-aloud", str(tmp_path / "missing.txt"), "-o", str(tmp_path)]) == 2
    assert main(["speak", GP1, "-o", str(tmp_path)]) == 2


def test_literal_line_gloss_and_coverage():
    word_glosses = glossary.literal_gloss_map(
        glossary.build(
            [("gp", _lines(TEXTS[0])), ("knt", _lines(TEXTS[1]))],
            glossary.load_seed(),
        )
    )
    assert reader.literal_line_gloss(GP1, word_glosses) is None  # 'shoures', 'soote' uncertain
    assert (
        reader.literal_line_gloss("To take our wey, ther as I yow devyse.", word_glosses)
        == "to take our way, there/where as/like I you devise/describe."
    )
    assert (
        reader.literal_line_gloss("Hir mouth ful smal, and ther-to softe and reed;", word_glosses)
        == "her/their mouth very/full small, and/if there/where-to soft and/if red/counsel;"
    )
    assert reader.literal_line_gloss("...", word_glosses) is None
    cov = reader.gloss_coverage(_lines(TEXTS[0]), word_glosses)
    assert cov == {
        "total_lines": 860,
        "glossed_lines": 184,
        "omitted_lines": 676,
        "line_share": 0.214,
    }


def test_reader_pages_carry_literal_gloss_toggle_notice_and_coverage():
    expected_glossed = {"gp": 184, "knt": 660, "mil": 223, "rv": 92, "ck": 14, "ml": 321}
    gp = (PAGES / "gp.html").read_text("utf-8")
    assert '<input id="show-gloss" type="checkbox" checked>' in gp
    assert '<label for="show-gloss">' in gp
    assert "#show-gloss:not(:checked) ~ .line .mgloss{display:none}" in gp
    assert html.escape(reader.GLOSS_NOTICE) in gp
    assert (
        "184 of 860 lines (21.40%) have every word glossed; 676 lines with an uncertain word" in gp
    )
    assert '<div class="line ok" id="GP.1" lang="enm">' in gp
    gp1_block = gp.split('id="GP.1"')[1].split("</div>")[0]
    assert 'class="mgloss"' not in gp1_block
    gp34_block = gp.split('id="GP.34"')[1].split("</div>")[0]
    assert (
        '</span><span class="mgloss">to take our way, there/where as/like I you devise/describe.'
        '</span><span class="ipa">'
    ) in gp34_block
    for stem, count in expected_glossed.items():
        page = (PAGES / f"{stem}.html").read_text("utf-8")
        assert page.count('<span class="mgloss">') == count, stem
    index = (PAGES / "index.html").read_text("utf-8")
    assert html.escape(reader.GLOSS_NOTICE) in index
    assert "<th>Literal gloss lines</th><th>No gloss (uncertain word)</th>" in index
    assert "<td>184 (21.40%)</td><td>676</td>" in index
    assert "4847 of 17397 lines (27.86%)" in index


def test_render_text_escapes_literal_gloss_and_handles_custom_seed(tmp_path, capsys):
    corpus_file = tmp_path / "sample.txt"
    corpus_file.write_text(
        "S.1\tWhan that Aprille\nS.2\tWhan that ye\n",
        "utf-8",
    )
    seed_file = tmp_path / "seed.tsv"
    seed_file.write_text(
        "whan\twhan\tconj\twhen\nthat\tthat\tconj\tthat & <which>\nye\tye\tpron\tyou\n",
        "utf-8",
    )
    assert (
        main(["read-aloud", str(corpus_file), "-o", str(tmp_path), "--seed", str(seed_file)]) == 0
    )
    err = capsys.readouterr().err
    assert "sample: 1/2 lines (50.00%) with literal gloss, 1 omitted (uncertain word)" in err
    page = (tmp_path / "sample.html").read_text("utf-8")
    assert page.count('<span class="mgloss">') == 1
    assert '<span class="mgloss">when that &amp; &lt;which&gt; you</span>' in page


def test_arrow_keys_navigate_from_the_open_panels_close_button():
    """Opening a word moves focus to Close; the arrow keys still move from the open word,
    while Enter and Space on Close are left to the button itself."""
    script = reader._SCRIPT
    assert 'tip.querySelector(".close").focus();' in script
    assert 'const onClose = e.target.closest && e.target.closest("#gloss .close");' in script
    assert 'if (onClose && (e.key === "Enter" || e.key === " ")) {' in script
    assert "const w = onClose ? current :" in script


_KEYDOWN_HARNESS = r"""
const handlers = {};
const document = { addEventListener: (type, fn) => { handlers[type] = fn; } };
const tip = { hidden: false };
const text = { querySelectorAll: () => WS };
const lineEl = { nextElementSibling: null, previousElementSibling: null };
function word(n) {
  const w = { n, closest: (sel) => (sel === ".w" ? w : sel === ".text" ? text
    : sel === ".line" ? lineEl : null) };
  return w;
}
const WS = [word(0), word(1), word(2)];
const AT = new Map(WS.map((w, n) => [w, n]));
const close = { closest: (sel) => (sel === "#gloss .close" || sel === "#gloss" ? close : null) };
let current = null;
const log = [];
function focusWord(w) { current = w; log.push(["focus", w.n]); }
function select(w) { log.push(["select", w.n]); }
function hide() { tip.hidden = true; log.push(["hide"]); }
__HANDLER__
function press(key, target, at, repeat = false) {
  current = WS[at];
  tip.hidden = false;
  log.length = 0;
  const e = { key, target, repeat, prevented: false, preventDefault() { this.prevented = true; } };
  handlers.keydown(e);
  return { prevented: e.prevented, log: log.slice(), current: current.n };
}
process.stdout.write(JSON.stringify({
  right: press("ArrowRight", close, 0),
  left: press("ArrowLeft", close, 1),
  enter: press("Enter", close, 1),
  space: press(" ", close, 1),
  heldEnter: press("Enter", close, 1, true),
  heldSpace: press(" ", close, 1, true),
  enterOnWord: press("Enter", WS[2], 0),
}));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node to run the page's script")
def test_keydown_handler_moves_from_close_and_leaves_its_activation_alone(tmp_path):
    """Run the page's own keydown handler: arrows on Close move from the open word; a fresh
    Enter or Space on Close is left to the button; a held (repeated) one is swallowed."""
    script = reader._SCRIPT
    start = script.index("function lineWord(")
    end = script.index("\n});\n", script.index('document.addEventListener("keydown"')) + 4
    js = tmp_path / "keys.js"
    js.write_text(_KEYDOWN_HARNESS.replace("__HANDLER__", script[start:end]), "utf-8")
    run = subprocess.run([shutil.which("node"), str(js)], capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    got = json.loads(run.stdout)
    assert got["right"] == {"prevented": True, "log": [["focus", 1]], "current": 1}
    assert got["left"] == {"prevented": True, "log": [["focus", 0]], "current": 0}
    for key in ("enter", "space"):
        assert got[key] == {"prevented": False, "log": [], "current": 1}, key
    for key in ("heldEnter", "heldSpace"):
        assert got[key] == {"prevented": True, "log": [], "current": 1}, key
    assert got["enterOnWord"] == {"prevented": True, "log": [["select", 2]], "current": 0}
