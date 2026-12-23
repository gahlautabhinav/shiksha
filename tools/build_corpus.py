"""Build the corpus: the whole Ṛgveda in the 11 pāṭhas, with a trust level on every row.

    py -3.10 tools/build_corpus.py <csv> <folder> [--mandalas 1,2]

Writes one gzipped TSV for each pāṭha, and counts in docs/corpus.txt (whole text only).
A row is one half-verse, or one mantra where the pāṭha needs all of it. The levels are those of
docs/preregistration.md. A `generated` row is made by rules only.
"""
import argparse
import csv
import gzip
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]

from shiksha_vedanga.exam import compare
from shiksha_vedanga.labels import REPEATED, WHOLE, describe
from shiksha_vedanga.order import ITI, NotEstablished
from shiksha_vedanga.recite import Reciter
from shiksha_vedanga.sandhi import samhita, share_of_eights
from shiksha_vedanga.text import load

PATHAS = "samhita pada krama jata mala shikha rekha dhvaja danda ratha ghana".split()
COLUMNS = "mantra half patha text rules engine trust joins joins_matching_samhita notes".split()


def printed_parts():
    """{(mantra, pāṭha): {word numbers: every printed copy matches}} from the typed pages."""
    import test_print

    out = {}
    for page, patha, _, step, ok, mantras in test_print.compared(True):
        if len(mantras) == 1:
            steps = out.setdefault((mantras[0], patha), {})
            steps[step] = steps.get(step, True) and bool(ok)
    return out


def step(numbers):
    return f"{numbers[0]}={numbers[2]}" if ITI in numbers[1:] else "-".join(map(str, numbers))


def repeated(path):
    """Half-verses, as (mantra, number), holding three words in a row that were said before.

    Only a hint: which of these the tradition treats as a samaya is not settled (RV-SK-KRM-06)."""
    seen, out = set(), set()
    for m in load(path):
        mine = set()
        for h, words in enumerate(m.pada, 1):
            raw = [w.raw for w in words]
            threes = set(zip(raw, raw[1:], raw[2:]))
            if threes & seen:
                out.add((m.id, h))
            mine |= threes
        seen |= mine
    return out


def row(m, half, patha, units, reciter, good, whole_ok, printed, stretch, halves, ends, again):
    """One corpus row as a dict. ends: the last word of each half-verse. again: see repeated(). good: {word number: its join to the next word matches the saṃhitā}."""
    parts = [p for u in units for p in u]
    natural = [(a, b == a + 1) for p in parts if ITI not in p.numbers for a, b in zip(p.numbers, p.numbers[1:])]
    joins, matching = len(natural), sum(good.get(a, False) for a, ok in natural if ok)
    iti = any(ITI in p.numbers for p in parts)
    rules, notes = describe(parts, patha, reciter, stretch, halves, ends, m.id)
    if again and patha not in ("samhita", "pada"):
        notes.add("open:RV-SK-KRM-06")
    if patha != "pada" and not whole_ok:
        notes.add("samhita-differs")
    if any(i.startswith("corrected") for i in m.issues):
        notes.add("source-corrected")
    if all(printed.get(step(p.numbers)) for p in parts):
        trust = "printed"
    elif patha == "pada":
        trust = "source"  # copied from the padapāṭha, not made
    elif not iti and matching == joins and "samhita-differs" not in notes:
        trust = "rebuild-pass"
    else:
        trust = "generated"
    text = " ॥ ".join(" । ".join(p.text for p in u) for u in units)
    values = m.id, half, patha, text, " ".join(sorted(rules)), "", trust, joins, matching, " ".join(sorted(notes))
    return dict(zip(COLUMNS, values))


def rows(m, eights, printed, said_before=()):
    """Every row of one mantra; and the pāṭhas no source gives for it."""
    reciter = Reciter(m.pada, m.id, eights)
    good, whole, stretches, start = {}, [], [], 1
    for words, target in zip(m.pada, m.samhita):
        _, svara, joins = compare(samhita(words, mantra=m.id, stanza=m.pada, eights=eights), target)
        good.update({start + i: s for i, (_, s) in enumerate(joins)})
        whole.append(svara)
        stretches.append(range(start, start + len(words)))
        start += len(words)
    ends = {s[-1] for s in stretches}
    again = [(m.id, h) in said_before for h in range(1, len(stretches) + 1)]
    done, missing = [], []
    for patha in PATHAS:
        try:
            units = reciter.say(patha)
        except NotEstablished:
            missing.append(patha)
            continue
        pages = printed.get((m.id, patha), {})
        if patha in WHOLE:
            done.append(row(m, "", patha, units, reciter, good, all(whole), pages, range(1, start), len(stretches), ends, any(again)))
            continue
        for h, stretch in enumerate(stretches):
            mine = [u for u in units if u[0].numbers[0] in stretch]
            done.append(row(m, h + 1, patha, mine, reciter, good, whole[h], pages, stretch, len(stretches), ends, again[h]))
        assert sum(len(u) for u in units) == sum(
            len(u) for s in stretches for u in units if u[0].numbers[0] in s
        )
    return done, missing


def mandala(job):
    path, number, folder, engine, said_before = job
    printed, count, failed = printed_parts(), Counter(), []
    files = {p: gzip.open(Path(folder) / f"{p}.{number:02}.part", "wt", encoding="utf-8", newline="", compresslevel=5) for p in PATHAS}
    out = {p: csv.DictWriter(f, COLUMNS, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None) for p, f in files.items()}
    for _, hymn in groupby(load(path, {number}), key=lambda m: m.id.rsplit(".", 1)[0]):
        hymn = list(hymn)
        eights = share_of_eights(m.pada for m in hymn)
        for m in hymn:
            count["mantras"] += 1
            if len(m.pada) != len(m.samhita):
                failed.append(f"{m.id}: {len(m.pada)} padapāṭha parts, {len(m.samhita)} saṃhitā parts")
                continue
            try:
                done, missing = rows(m, eights, printed, said_before)
            except Exception as error:  # the engine cannot say this mantra: no rows, and it is reported
                failed.append(f"{m.id}: {type(error).__name__}: {error}")
                continue
            for r in done:
                r["engine"] = engine
                out[r["patha"]].writerow(r)
                count[r["patha"], r["trust"]] += 1
                for note in r["notes"].split():
                    count["note", r["patha"], note] += 1
            for p in missing:
                count["not established", p] += 1
    for f in files.values():
        f.close()
    return number, count, failed


CREDIT = """The Ṛgveda (Śākala śākhā) in 11 pāṭhas, made by the Śikṣā engine (shiksha-vedanga).

Licence: Creative Commons Attribution 4.0 International (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/
Credit: source text (saṃhitā and padapāṭha) from वेद.com; pāṭhas generated by Śikṣā, Abhinav Gahlaut.
Say if you changed anything, and keep the trust and notes columns with the text.

NO RECITER HAS CHECKED THIS TEXT. The column "trust" says how far each row can be relied on. Rows marked
"generated" are made by the cited rules only. The column "notes" names open questions and choices.
"""


def report(count, failed, engine):
    lines = [f"Corpus built by tools/build_corpus.py, engine {engine}.", f"Mantras read: {count['mantras']}. Without rows: {len(failed)}.", ""]
    levels = ["source", "printed", "reviewed", "rebuild-pass", "generated"]
    lines.append("\t".join(["patha", *levels, "not established"]))
    for p in PATHAS:
        lines.append("\t".join([p, *(str(count[p, l]) for l in levels), str(count["not established", p])]))
    lines += ["", "Rows with each note:", ""]
    notes = sorted({k[2] for k in count if k[0] == "note"})
    lines.append("\t".join(["patha", *notes]))
    for p in PATHAS:
        lines.append("\t".join([p, *(str(count["note", p, n]) for n in notes)]))
    return "\n".join(lines + ["", "Mantras without rows:", *(failed or ["none"])]) + "\n"


def main():
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("csv")
    a.add_argument("folder")
    a.add_argument("--mandalas", default="1,2,3,4,5,6,7,8,9,10")
    a = a.parse_args()
    wanted = sorted({int(x) for x in a.mandalas.split(",")})
    folder = Path(a.folder)
    folder.mkdir(parents=True, exist_ok=True)
    git = lambda *x: subprocess.run(["git", "-C", str(ROOT), *x], capture_output=True, text=True).stdout.strip()
    engine = git("rev-parse", "--short", "HEAD") + ("-changed" if git("status", "--porcelain", "shiksha_vedanga", "tools", "tests") else "")
    total, failed = Counter(), []
    said_before = repeated(a.csv)
    key = lambda x: (*map(int, x[0].split(".")), x[1])
    REPEATED.write_text("".join(f"{id} {h}\n" for id, h in sorted(said_before, key=key)), encoding="utf-8", newline="\n")
    with ProcessPoolExecutor(6) as pool:
        for _, count, bad in pool.map(mandala, [(a.csv, n, str(folder), engine, said_before) for n in wanted]):
            total += count
            failed += bad
    for p in PATHAS:  # gzip files may simply be put one after another
        with open(folder / f"{p}.tsv.gz", "wb") as f:
            f.write(gzip.compress(("\t".join(COLUMNS) + "\n").encode("utf-8"), mtime=0))
            for n in wanted:
                part = folder / f"{p}.{n:02}.part"
                f.write(part.read_bytes())
                part.unlink()
    (folder / "README.txt").write_text(CREDIT, encoding="utf-8", newline="\n")
    text = report(total, failed, engine)
    if len(wanted) == 10:
        (ROOT / "docs" / "corpus.txt").write_text(text, encoding="utf-8", newline="\n")
    sys.stdout.reconfigure(encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
