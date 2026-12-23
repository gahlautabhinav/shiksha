"""Make the sheet a Ṛgveda reciter marks: docs/reciter_sheet.html, and its key.

    py -3.10 tools/reciter_sheet.py <csv> <corpus folder>

Mantras are drawn at random with a fixed seed from the corpus, by kind of case. Where two readings are
shown, their order is random and the sheet does not say which one the engine uses; the key does.
"""
import csv
import gzip
import html
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shiksha_vedanga.recite import Reciter, _Voice
from shiksha_vedanga.text import load

SEED = 1108
OTHER = {"open:RV-SK-REV-10": "n_before_t", "open:RV-SK-REV-05": "keep_pragrhya"}  # questions with two readings
AVOID = {"samhita-differs", "source-corrected", "open:RPr-2.78"}
SEEN = {"10.97.22", "1.1.1", "1.20.1", "1.22.19", "1.10.1", "3.62.10"}  # printed examples we have read
KAMPA = re.compile("॒?[१३][॒॑]+")
LONE_ITI = "पुष्पमाला, the इति after each group"
NAMES = dict(krama="क्रम", jata="जटा", mala="माला", shikha="शिखा", rekha="रेखा", dhvaja="ध्वज", danda="दण्ड", ratha="रथ", ghana="घन")


def text(units):
    return " ॥ ".join(" । ".join(p.text for p in u) for u in units) + " ॥"


def pairs(r):
    """Every two neighbouring words of one half-verse, as numbers."""
    return [(n, n + 1) for n in range(1, len(r.where)) if r.where[n - 1][0] is r.where[n][0]]


def two_word(r, a):
    return a not in r.passed and a + 1 not in r.passed


def kampa(rule, turn=False):
    """A jaṭā unit with one svarita of this kind, where the two readings differ once."""

    def find(r):
        for a, b in pairs(r):
            part = r._part((a, a) if turn else (b, a))
            unit = r._part((a, b, b, a, a, b))
            if two_word(r, a) and part.other and rule in part.rules[0] and len(KAMPA.findall(unit.other)) == 1:
                return unit.text, unit.other
    return find


def own_svarita(r):
    for a, b in pairs(r):
        part, unit = r._part((b, a)), r._part((a, b, b, a, a, b))
        if two_word(r, a) and not unit.other and len(KAMPA.findall(unit.text)) == 1 and KAMPA.search(part.text):
            if not any(x.startswith("RV-SK-VOW") for x in part.rules[0]):
                return unit.text, KAMPA.sub("॑", unit.text)


def reversed_with(test):
    def find(r):
        for a, b in pairs(r):
            if two_word(r, a) and test(r, a, b):
                find.unit = lambda r: (r._part((a, b, b, a, a, b)).text,)
                return find.unit(r)
    return find


def name(r, n):
    half, i = r.where[n - 1]
    return half.names[i]


def begins_with_vowel(r, n):
    half, i = r.where[n - 1]
    return half.alone[i][0].tokens[0][0] in "aAiIuUfFeEoO"


def long_unit(size):
    def find(r):
        for u in r.say("jata"):
            if len(set(u[0].numbers)) == size and "iti" not in u[0].numbers:
                return (u[0].text,)
    return find


def any_unit(r):
    a, b = random.Random(f"{SEED} {r.where[0][0].mantra}").choice(pairs(r))
    return (r._part((a, b, b, a, a, b)).text,) if two_word(r, a) else None


VOCATIVE = lambda r, a, b: "RV-SK-VOW-04" in r._part((b, a)).rules[0] and name(r, b)[-1] == "o"
CASES = [  # (heading, what is asked, note the mantra's jaṭā row must have, finder, how many)
    ("क. कम्प / Kampa", "प्रश्लिष्ट (reversed)", "rule-choice", kampa("RV-SK-VOW-01"), 1),
    ("क. कम्प / Kampa", "क्षैप्र (reversed)", "rule-choice", kampa("RV-SK-VOW-02"), 1),
    ("क. कम्प / Kampa", "अभिनिहित (reversed)", "rule-choice", kampa("RV-SK-VOW-06"), 1),
    ("क. कम्प / Kampa", "a word meeting itself", "rule-choice", kampa("RV-SK-VOW-02", True), 1),
    ("क. कम्प / Kampa", "जात्य, a word's own svarita", "", own_svarita, 1),
    ("ख. उलटी सन्धि / Reversed joins", "न् + त्", "open:RV-SK-REV-10", reversed_with(lambda r, a, b: "RV-SK-REV-10" in r._part((b, a)).rules[0]), 2),
    ("ख. उलटी सन्धि / Reversed joins", "प्रगृह्य + स्वर", "open:RV-SK-REV-05", reversed_with(lambda r, a, b: "RV-SK-VOW-07" in r._part((b, a)).rules[0] and "RV-SK-REV-05" not in r._part((b, a)).rules[0]), 2),
    ("ख. उलटी सन्धि / Reversed joins", "सम्बोधन ओ + स्वर", "", reversed_with(VOCATIVE), 2),
    ("ग. लम्बे क्रम-पद / Units of three or more words", "three words", "", long_unit(3), 3),
    ("ग. लम्बे क्रम-पद / Units of three or more words", "four words", "open:RV-SK-KRM-03", long_unit(4), 1),
    ("घ. सामान्य जटा / Ordinary jaṭā, drawn at random", "random", "", any_unit, 8),
]


def draw(csv_path, folder):
    """[(heading, kind, mantra, padapāṭha, texts; the engine's own first)]"""
    with gzip.open(Path(folder) / "jata.tsv.gz", "rt", encoding="utf-8", newline="") as f:
        notes = {}
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            notes.setdefault(r["mantra"], set()).update(r["notes"].split())
    mantras = {m.id: m for m in load(csv_path)}
    fit = sorted(i for i in notes if not notes[i] & AVOID and i not in SEEN)
    rng, used, out = random.Random(SEED), set(), []
    take = lambda note: rng.sample([i for i in fit if not note or note in notes[i]], sum(not note or note in notes[i] for i in fit))
    reciter = lambda i: Reciter(mantras[i].pada, i)
    padas = lambda i: " । ".join(w.raw for h in mantras[i].pada for w in h)
    for heading, kind, note, find, many in CASES:
        found = 0
        for i in take(note):
            texts = i not in used and find(reciter(i))
            if texts and note in OTHER:  # the same unit by the other reading
                setattr(_Voice, OTHER[note], False)
                texts += find.unit(reciter(i))
                setattr(_Voice, OTHER[note], True)
            if texts:
                used.add(i)
                out.append((heading, kind, i, padas(i), texts))
                found += 1
                if found == many:
                    break
        assert found == many, (kind, found)
    heading = "ङ. एक-एक पाठ / One short example of each pāṭha"
    size = lambda i: [len(h) for h in mantras[i].pada]
    even = [i for i in take("") if size(i) in ([4, 4], [5, 5], [6, 6]) and i not in used]
    middle = lambda r: (r.again | r.passed) - {r.lengths[0], sum(r.lengths)}  # words that add इति steps or longer units
    simple = [i for i in even if not middle(reciter(i))]
    compound = next(i for i in even if len(middle(reciter(i)) & {2, 3}) == 1 == len(middle(reciter(i)) & set(range(1, size(i)[0]))) and not reciter(i).passed)
    chosen = [*zip(NAMES.items(), simple), (("mala", "माला, with a compound in the middle"), compound)]
    assert len(chosen) == len(NAMES) + 1
    for (patha, title), i in chosen:
        r = reciter(i)
        units = r.say(patha)
        if patha not in ("dhvaja", "ratha"):  # the first half-verse is enough
            units = [u for u in units if u[0].numbers[0] <= r.lengths[0]]
        out.append((heading, title, i, padas(i), (text(units),)))
    # the next one drawn, so that the items above stay as they are; not one that has इति as a word
    i = next(i for i in simple[len(NAMES) :] if "इति" not in padas(i))
    r = reciter(i)
    units = [u for u in r.say("pushpa-mala") if u[0].numbers[0] <= r.lengths[0]]
    out.append(("च. पुष्पमाला में अकेला इति / The इति that stands alone in puṣpa-mālā", LONE_ITI, i, padas(i), (text(units),)))
    return out


PAGE = """<!doctype html>
<html lang="hi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>ऋग्वेद पाठ: जाँच-पत्र</title>
<style>
body {{ font-family: "Noto Serif Devanagari", "Nirmala UI", "Kohinoor Devanagari", serif; max-width: 46rem; margin: 2rem auto; padding: 0 1rem; line-height: 1.6; color: #111; background: #fff }}
h1 {{ font-size: 1.5rem }} h2 {{ font-size: 1.15rem; margin-top: 2.2rem; border-bottom: 1px solid #999 }}
.item {{ break-inside: avoid; margin: 1.2rem 0; padding-bottom: .8rem; border-bottom: 1px dotted #aaa }}
.say {{ font-size: 1.45rem; line-height: 2.3; margin: .2rem 0 }} .long .say {{ font-size: 1.2rem; line-height: 2.1 }}
.pada {{ color: #444; font-size: 1rem; line-height: 1.9 }} .mark {{ margin-top: .3rem }} .long {{ break-inside: auto }}
@media print {{ body {{ margin: 0 }} }}
</style></head><body>
<h1>ऋग्वेद पाठ: जाँच-पत्र <br>A sheet for a Ṛgveda reciter to mark</h1>
<p>ये पाठ नियमों से कंप्यूटर ने बनाए हैं। इनमें भूल हो सकती है। कृपया अपनी परम्परा के अनुसार जाँचें: अक्षर, सन्धि और स्वर। जहाँ भूल हो, उस पर गोला लगाकर सही रूप लिखें।</p>
<p>These texts were made by a computer from written rules. They may be wrong. Please check letters, sandhi and svara by your own tradition. Circle any mistake and write the right form.</p>
<p>शाखा और गुरु-परम्परा / Śākhā and teacher's line: ______________________________<br>नाम (इच्छा हो तो) / Name (only if you wish): ______________ दिनांक / Date: __________</p>
{body}
</body></html>
"""


def main():
    items = draw(sys.argv[1], sys.argv[2])
    rng, body, last = random.Random(SEED), [], None
    key = ["item\tmantra\tkind\tengine_choice"]
    for n, (heading, kind, id, pada, texts) in enumerate(items, 1):
        e = html.escape
        if heading != last:
            body.append(f"<h2>{e(heading)}</h2>")
            if len(texts) == 2:
                body.append("<p>जहाँ (अ) और (आ) हों, वहाँ दो रूप दिए हैं। कौन-सा ठीक है? / Where (अ) and (आ) are given, which one is right?</p>")
            last = heading
        order = list(texts)
        rng.shuffle(order)
        long = " long" if heading[0] in "ङच" else ""
        label = f"{n}. ऋ. {id}" + (f" · {kind}" if long else "")
        lines = [f'<div class="item{long}"><b>{e(label)}</b>', f'<div class="pada">पद: {e(pada)}</div>']
        if len(texts) == 2:
            lines += [f'<div class="say">({c}) {e(t)}</div>' for c, t in zip("अआ", order)]
            lines.append('<div class="mark">☐ (अ) ठीक &nbsp; ☐ (आ) ठीक &nbsp; ☐ दोनों चलते हैं / both &nbsp; ☐ कोई नहीं / neither: ______________</div></div>')
        else:
            lines.append(f'<div class="say">{e(texts[0])}</div>')
            if kind == LONE_ITI:
                lines.append("<p>हर समूह के बाद अकेला इति लिखा है। क्या वह बोला जाता है? यदि हाँ, तो किस स्वर से? / "
                             "इति stands alone after each group. Is it recited? If so, with what svara?</p>")
                lines.append('<div class="mark">☐ नहीं बोला जाता / not recited &nbsp; ☐ बोला जाता है / recited; स्वर सहित लिखें / write it with its svara: ______________</div>')
            lines.append('<div class="mark">☐ ठीक / right &nbsp; ☐ भूल है / wrong: ____________________________</div></div>')
        body.append("\n".join(lines))
        key.append(f"{n}\t{id}\t{kind}\t{'अआ'[order.index(texts[0])] if len(texts) == 2 else 'written without svara' if kind == LONE_ITI else ''}")
    (ROOT / "docs/reciter_sheet.html").write_text(PAGE.format(body="\n".join(body)), encoding="utf-8", newline="\n")
    (ROOT / "docs/reciter_sheet_key.tsv").write_text(f"# seed {SEED}\n" + "\n".join(key) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
