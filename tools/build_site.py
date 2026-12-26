"""Build the map of the Ṛgveda (site/) with its data from the published corpus.

    py -3.10 tools/build_site.py <corpus folder> <output folder>

Writes map.json (every hymn: its words per mantra, and which hymns share words), words.json (every
word form without svara, and its hymns), rules.json, and one file of text for each hymn. Nothing is generated again here: the text is copied from the corpus.
"""
import gzip
import json
import re
import shutil
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations, repeat
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from shiksha_vedanga.labels import NOTES, rule_texts
from shiksha_vedanga.order import ITI, order
from shiksha_vedanga.recite import Reciter
from shiksha_vedanga.text import pada_words

PATHAS = "samhita pada krama jata mala shikha rekha dhvaja danda ratha ghana".split()
NAMES = {  # the names and words at the middle of the wheel, and how their forms begin in the padapāṭha
    "Agni": "अग्नि अग्ने अग्नय अग्नौ अग्ना", "Indra": "इन्द्र", "Soma": "सोम", "Varuṇa": "वरुण", "Mitra": "मित्र", "Maruts": "मरुत", "Aśvins": "अश्विन",
    "Uṣas": "उषस उषः उषाः", "Savitṛ": "सवित", "Sūrya": "सूर्य", "Viṣṇu": "विष्णु विष्णो विष्णव", "Rudra": "रुद्र", "Pūṣan": "पूषा पूषन् पूषण पूष्ण",
    "Bṛhaspati": "बृहस्पति बृहस्पते", "Vāyu": "वायु वायो वायव", "Sarasvatī": "सरस्वती सरस्वति", "Parjanya": "पर्जन्य", "Aditi": "अदिति अदिते",
    "Ādityas": "आदित्य", "Tvaṣṭṛ": "त्वष्ट", "Ṛbhus": "ऋभु ऋभव", "Vṛtra": "वृत्र", "Dyāvāpṛthivī": "द्यावापृथिवी", "yajña": "यज्ञ",
    "ṛta": "ऋतम् ऋतस्य ऋतेन ऋताय ऋतात् ऋतवा ऋतवृध ऋतज्ञ", "vāc": "वाच वाक्", "ghṛta": "घृत",
}
RUN = 5  # hymns are linked by a whole half-verse, or this many words in a row


def table(path, mandala=""):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        head = next(f).rstrip("\n").split("\t")
        for line in f:
            if line.startswith(mandala):
                yield dict(zip(head, line.rstrip("\n").split("\t")))


def step(part):
    return f"{part[0]}={part[2]}" if len(part) == 3 and part[1] == ITI else "i" if part == (ITI,) else "-".join(map(str, part))


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")


def names(forms):
    """[name, first beginning, beginnings, its hymns] for each of NAMES. forms: word -> hymns."""
    out = []
    for name, starts in NAMES.items():
        starts = tuple(starts.split())
        out.append([name, starts[0], starts, sorted(set().union(*(h for w, h in forms.items() if w.startswith(starts))))])
    return out


def links(halves):
    """{(hymn, hymn): [(mantra, mantra), ...]} for hymns that share a half-verse or RUN words in a row."""
    where = defaultdict(dict)  # passage -> {hymn: its first mantra}
    for (mantra, _), words in halves.items():
        hymn = mantra.rsplit(".", 1)[0]
        passages = {tuple(words)} | {tuple(words[i : i + RUN]) for i in range(len(words) - RUN + 1)}
        for p in passages:
            if len(p) > 2:
                where[p].setdefault(hymn, mantra)
    out = defaultdict(set)
    for hymns in where.values():
        for a, b in combinations(hymns, 2):
            out[a, b].add((hymns[a], hymns[b]))
    return out


def mandala(number, corpus, out, near, rules):
    """Write the hymn files of one maṇḍala. Returns how many rows got no word numbers."""
    where, says, text, unnumbered = f"{number}.", {}, defaultdict(lambda: defaultdict(list)), 0
    halves = defaultdict(list)
    for row in table(corpus / "pada.tsv.gz", where):
        halves[row["mantra"]].append(pada_words(row["text"])[0])
    for mantra, words in halves.items():
        r = Reciter(words, mantra)
        says[mantra] = [len(w) for w in words], r.again, r.passed, r.back
    for patha in PATHAS:
        for row in table(corpus / f"{patha}.tsv.gz", where):
            lengths, *marks = says[row["mantra"]]
            units = order(patha, lengths, *marks)
            if row["half"]:
                h = int(row["half"]) - 1
                mine = range(sum(lengths[:h]) + 1, sum(lengths[: h + 1]) + 1)
                units = [u for u in units if u[0][0] in mine]
            steps = [step(p) for u in units for p in u]
            if len(steps) != len(row["text"].replace("॥", "।").split(" । ")):
                steps, unnumbered = [], unnumbered + 1
            text[row["mantra"]][patha].append(
                [row["text"], " ".join(steps), row["trust"], [rules[x] for x in row["rules"].split()], row["notes"]]
            )
    hymns = defaultdict(list)
    for m in halves:
        hymns[m.rsplit(".", 1)[0]].append([m, text[m]])
    for h, mantras in hymns.items():
        dump(out / f"data/{h.replace('.', '/')}.json", {"mantras": mantras, "near": sorted(near.get(h, []), key=lambda n: -n[1])})
    return unnumbered


def main(corpus, out):
    corpus, out = Path(corpus), Path(out)
    rules = rule_texts()
    halves = {(r["mantra"], r["half"]): r["text"].split(" । ") for r in table(corpus / "pada.tsv.gz")}
    sizes, forms = defaultdict(dict), defaultdict(set)  # hymn -> mantra -> words; word form -> hymns
    for (mantra, _), words in halves.items():
        hymn = sizes[mantra.rsplit(".", 1)[0]]
        hymn[mantra] = hymn.get(mantra, 0) + len(words)
    index = {h: i for i, h in enumerate(sizes)}
    for (mantra, _), words in halves.items():
        for w in words:
            forms[re.sub("[\u0951-\u0954\u1cd0-\u1cff\ua8e0-\ua8f1ऽ\\s]", "", w)].add(index[mantra.rsplit(".", 1)[0]])

    shared, near = links(halves), defaultdict(list)
    for (a, b), pairs in shared.items():
        first = min(pairs)
        near[a].append([index[b], len(pairs), first[0], first[1]])
        near[b].append([index[a], len(pairs), first[1], first[0]])

    shutil.rmtree(out / "data", ignore_errors=True)
    shutil.copytree(ROOT / "site", out, dirs_exist_ok=True)
    dump(out / "data/map.json", {
        "hymns": [[h, list(ms.values())] for h, ms in sizes.items()],
        "links": [[index[a], index[b], len(p)] for (a, b), p in shared.items()],
        "names": names(forms),
    })
    dump(out / "data/words.json", {w: sorted(h) for w, h in forms.items()})
    dump(out / "data/rules.json", {"rules": [[r, *t] for r, t in rules.items()], "notes": NOTES})
    number = {r: i for i, r in enumerate(rules)}
    with ProcessPoolExecutor(5) as pool:
        unnumbered = sum(pool.map(mandala, [10, 1, 8, 9, 7, 6, 5, 4, 3, 2], *map(repeat, (corpus, out, dict(near), number))))
    mantras = sum(map(len, sizes.values()))
    print(f"{len(sizes)} hymns, {mantras} mantras, {sum(map(len, halves.values()))} words, {len(forms)} word forms, "
          f"{len(shared)} links, {unnumbered} rows without word numbers")
    assert (len(sizes), mantras) == (1028, 10552)
    assert all((out / f"data/{h.replace('.', '/')}.json").exists() for h in sizes)


if __name__ == "__main__":
    main(*sys.argv[1:])
