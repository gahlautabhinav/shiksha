"""Test 4 of docs/preregistration.md: make the questions. Calls no model.

    py -3.10 ai_test/build.py <csv>      writes ai_test/questions.jsonl

The questions are fixed in git before the first call. ai_test/README.md is the protocol.
"""
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "tests")]

import test_print
from shiksha_vedanga.check import compare
from shiksha_vedanga.order import ITI
from shiksha_vedanga.recite import Reciter, _part
from shiksha_vedanga.text import load, pada_words, phonemes
from test_order import PASSAGES

SEED = 108
NAMES = {
    "krama": "krama-pāṭha (क्रमपाठ)",
    "jata": "jaṭā-pāṭha (जटापाठ)",
    "mala": "mālā-pāṭha, of the kind called krama-mālā (क्रममाला)",
    "pushpa-mala": "mālā-pāṭha, of the kind called puṣpa-mālā (पुष्पमाला)",
    "shikha": "śikhā-pāṭha (शिखापाठ)",
    "rekha": "rekhā-pāṭha (रेखापाठ)",
    "danda": "daṇḍa-pāṭha (दण्डपाठ)",
    "ghana-first": "ghana-pāṭha, the first of its two kinds (घनपाठ, प्रथमः प्रकारः)",
    "ghana": "ghana-pāṭha, the second of its two kinds, which is the usual one (घनपाठ, द्वितीयः प्रकारः)",
    "dhvaja": "dhvaja-pāṭha (ध्वजपाठ)",
    "ratha": "ratha-pāṭha with two wheels, the wheels being the two half-verses (द्विचक्ररथ)",
    "ratha-tricakra": "ratha-pāṭha with three wheels, the wheels being the three pādas (त्रिचक्ररथ)",
    "ratha-catushcakra": "ratha-pāṭha with four wheels, the wheels being the four pādas (चतुश्चक्ररथ)",
    "ratha-dvicakra-two-mantras": "ratha-pāṭha with two wheels, the wheels being two mantras; it is said half-verse by half-verse (द्विचक्ररथ)",
}
HALF = ["krama", "jata", "mala", "pushpa-mala", "shikha", "rekha", "danda", "ghana-first", "ghana"]
SVARA = "Write Devanagari with svara marks: ॒ under a low syllable (anudātta), ॑ over a svarita, no mark on an udātta."
PRODUCE = """This is a question about Vedic recitation: the Ṛgveda, Śākala śākhā.

{what}

Padapāṭha, with the words numbered:
{pada}

Saṃhitā:
{samhita}
{rules}
Write out the {name} of this text in full, with sandhi and svara.

{svara} Put । at every pause. Do not shorten or leave out anything, and do not write word numbers.
Answer from your own knowledge. Do not use any tool, file, command or web search.
Give the finished text once, between <answer> and </answer>, with nothing else between them."""
CORRECT = """This is a question about Vedic recitation: the Ṛgveda, Śākala śākhā.

{what}

Padapāṭha, with the words numbered:
{pada}

Saṃhitā:
{samhita}
{rules}
Below is the {name} of this text, one step on each line; there is a pause after every step. It holds either one mistake or none. A mistake can be in the order of the words, in the letters or in the svara.

{steps}

Find the mistake, if there is one. A final म् and a final ं are the same thing here, and so are ं and the nasal of the next consonant's class; neither is a mistake.
Answer from your own knowledge. Do not use any tool, file, command or web search.
If there is no mistake, write <answer>none</answer>.
If there is one, write <answer>line number | the wrong word or words, copied exactly from that line | the same words corrected</answer>. Use the second and third parts only for the words that change, or for the whole line."""


def say(numbers):
    if ITI in numbers:
        return "iti" if len(numbers) == 1 else f"{numbers[0]}={numbers[2]}"
    return "-".join(map(str, numbers))


class Item:
    """One printed pāṭha. parts: the engine's steps, equal to the page but for its slips."""

    def __init__(self, passage, half=None):
        patha, page, lengths, words, rows = passage
        self.patha, self.page = patha, page
        self.mantras = test_print.MANTRAS[words[0]]
        lines = [(id, text) for id, text in test_print.PADA if id in self.mantras]
        halves = [pada_words(text + " ॥")[0] for _, text in lines]
        self.reciter = Reciter(halves, self.mantras[0])
        units = self.reciter.say(patha, lengths)
        # the page, step by step
        typed = []
        for numbers, text in rows:
            steps = numbers.split(" · ")
            texts = [t for t in re.split("[।॥]| – ", text) if phonemes(t)] if len(steps) > 1 else [text]
            supplied = False
            for step, t in zip(steps, texts, strict=True):
                supplied |= "(" in t
                typed.append((step, "" if supplied else re.sub("[,;–]", "", t).strip(" ।॥")))
                supplied &= ")" not in t
        assert len(typed) == sum(map(len, units))
        typed = iter(typed)
        both = [[(p, *next(typed)) for p in u] for u in units]
        self.first, count = 1, sum(map(len, halves))
        if half is not None:
            self.first = 1 + sum(lengths[:half])
            count = lengths[half]
            lines, halves = lines[half : half + 1], halves[half : half + 1]
        inside = range(self.first, self.first + count)
        both = [u for u in both if u[0][0].numbers[0] in inside]
        self.units = [[p for p, _, _ in u] for u in both]
        flat = [x for u in both for x in u]
        self.absent = [k for k, (_, _, t) in enumerate(flat) if not t]
        self.slips = {k: t for k, (_, step, t) in enumerate(flat) if (page, patha, step) in test_print.SLIPS}
        self.words = [w.raw for h in halves for w in h]
        self.half = half
        self.id = f"{'+'.join(self.mantras)}{'' if half is None else 'ab'[half]}-{patha}"
        self.breaks = [len(h) for h in halves]

    def order(self):
        low = self.first - 1
        shift = lambda p: tuple(x if x == ITI else x - low for x in p.numbers)
        return "\n".join(" · ".join(say(shift(p)) for p in u) for u in self.units)


def items():
    main = {p[0]: p for p in PASSAGES if test_print.MANTRAS[p[3][0]] == ["10.97.22"]}
    other = {(p[0], p[1]): p for p in PASSAGES if test_print.MANTRAS[p[3][0]] != ["10.97.22"]}
    out = [Item(main[p], h) for h in (0, 1) for p in HALF]
    out += [Item(main[p]) for p in ("dhvaja", "ratha", "ratha-catushcakra")]
    out += [Item(other["ghana", 806], h) for h in (0, 1)]
    out += [Item(other["ratha-tricakra", 804]), Item(other["ratha-dvicakra-two-mantras", 803])]
    assert len(out) == 25 and len({i.id for i in out}) == 25
    return out


def plant(item, kind, rng):
    """(step counted from 0, wrong text): one mistake in a printed step, or None if none fits."""
    parts = [p for u in item.units for p in u]
    places = [k for k in range(len(parts)) if k not in item.absent and k not in item.slips and len(parts[k].numbers) > 1]
    for k in rng.sample(places, len(places)):
        p, wrong = parts[k], []
        if kind == "order" and ITI not in p.numbers:
            for i, (a, b) in enumerate(zip(p.numbers, p.numbers[1:])):
                if a != b:
                    wrong.append(_part((*p.numbers[:i], b, a, *p.numbers[i + 2 :]), item.reciter.where).text)
        elif kind == "svara":
            wrong = [p.text[:i] + p.text[i + 1 :] for i, c in enumerate(p.text) if c in "॒॑"]
        elif kind == "letters":
            for old, new in (("ः", ""), ("ो", "े"), ("ी", "ि"), ("ा", ""), ("न्", "म्"), ("स", "ष"), ("न", "ण")):
                wrong += [p.text[: m.start()] + new + p.text[m.end() :] for m in re.finditer(old, p.text)]
        for text in rng.sample(wrong, len(wrong)):
            found = compare([[p]], text).errors
            if found and (kind == "order" or len(found) == 1 and found[0].kind == kind):
                return k, text
    return None


def questions(csv):
    source = {}
    for id in ("1.1.1", "1.10.1", "1.20.1", "1.22.19", "10.97.22"):
        source.update({m.id: m for m in load(csv, hymn=id.rsplit(".", 1)[0]) if m.id == id})
    rules = (HERE / "rules.txt").read_text(encoding="utf-8")
    all_items, out = items(), []

    def add(task, item, template, answer, **more):
        texts = [source[m].samhita for m in item.mantras]
        lines = [h for t in texts for h in t] if item.half is None else [texts[0][item.half]]
        samhita = "\n".join(h.strip(" ।॥") + " ॥" for h in lines)
        what = " and ".join(f"RV {m}" for m in item.mantras) + (", whole." if item.half is None else f", {['first', 'second'][item.half]} half-verse.")
        start, pada = 0, []
        for n in item.breaks:
            pada.append(" । ".join(f"{i + 1} {item.words[i]}" for i in range(start, start + n)) + " ॥")
            start += n
        for condition in ("plain", "rules"):
            given = "" if condition == "plain" else f"\nThe order of the words in this pāṭha:\n{item.order()}\n\n{rules}"
            prompt = template.format(what="Text: " + what, pada="\n".join(pada), samhita=samhita, rules=given, name=NAMES[item.patha], svara=SVARA, **more)
            out.append({"id": f"{task}-{condition}-{item.id}", "task": task, "condition": condition, "item": item.id, "patha": item.patha,
                        "page": item.page, "prompt": prompt, "answer": answer})

    for item in all_items:
        parts = [[p.text for p in u] for u in item.units]
        add("produce", item, PRODUCE, {"units": parts, "printed": item.slips, "not_on_page": item.absent})
    rng = random.Random(SEED)
    drawn = rng.sample(all_items, 16)
    kinds = ["order"] * 4 + ["letters"] * 4 + ["svara"] * 4 + ["none"] * 4
    rng.shuffle(kinds)
    for item, kind in zip(drawn, kinds):
        steps = [p.text for u in item.units for p in u]
        answer = {"kind": kind}
        if kind != "none":
            k, wrong = plant(item, kind, rng)
            answer.update(line=k + 1, wrong=wrong, right=steps[k])
            steps[k] = wrong
        add("correct", item, CORRECT, answer, steps="\n".join(f"{n}. {s}" for n, s in enumerate(steps, 1)))
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    made = questions(sys.argv[1])
    with open(HERE / "questions.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for q in made:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
    print(len(made), "questions;", sum(len(q["prompt"]) for q in made), "characters")
