"""Rebuild exam (docs/preregistration.md, test 2): padapāṭha joined and compared with the saṃhitā."""
from difflib import SequenceMatcher
import re

from .join import render
from .sandhi import VOWELS, Joined, samhita, word_forms
from .text import _CONSONANTS, _OTHER, _SIGNS, _VOWELS

CLASS = dict(zip("kKgGcCjJwWqQtTdDpPbB", "NNNNYYYYRRRRnnnnmmmm"))
_FINAL = "MH~"


def units(text):
    """[letter, svara marks] for each letter; the marks stand with their vowel."""
    out, vowel = [], None
    for ch in text:
        if ch in _CONSONANTS:
            out += [[_CONSONANTS[ch], ""], ["a", ""]]
            vowel = out[-1]
        elif ch in _SIGNS:
            out[-1][0] = _SIGNS[ch]
        elif ch == "्":
            out.pop()
            vowel = next((u for u in reversed(out) if u[0] in VOWELS), None)
        elif ch in _VOWELS:
            out.append([_VOWELS[ch], ""])
            vowel = out[-1]
        elif ch in "॒॑१३" and vowel:
            vowel[1] += ch
        elif _OTHER.get(ch):
            out.append([_OTHER[ch], ""])
    for u, following in zip(out, out[1:]):  # difference 3: one sign for the nasal before a stop
        if u[0] in "NYRnm" and CLASS.get(following[0]) == u[0]:
            u[0] = "M"
    return out


def spans(units_, joins):
    """For each join, the slice from the last syllable before it to the first after it."""
    out = []
    vowels = [i for i, u in enumerate(units_) if u[0] in VOWELS]
    for start, merged, _ in joins:
        before = [i for i in vowels if i < start]
        lo = start if merged else (before[-1] if before else 0)
        after = [i for i in vowels if i >= start]
        hi = start if merged else (after[0] if after else len(units_) - 1)
        while lo and units_[lo - 1][0] not in VOWELS and units_[lo - 1][0] not in _FINAL:
            lo -= 1
        while hi + 1 < len(units_) and units_[hi + 1][0] in _FINAL:
            hi += 1
        out.append((lo, hi + 1))
    return out


def compare(joined, target):
    """Per half-verse: (whole letters, whole with svara, [(letters ok, svara ok)] per join)."""
    mine, theirs = units(render(joined.tokens)), units(target)
    a, b = [u[0] for u in mine], [u[0] for u in theirs]
    if a == b:
        blocks = [(0, 0, len(a))]
    else:
        blocks = SequenceMatcher(None, a, b, False).get_matching_blocks()
    result = []
    for lo, hi in spans(mine, joined.joins):
        block = next((k for k in blocks if k[0] <= lo and hi <= k[0] + k[2]), None)
        svara = block and mine[lo:hi] == theirs[block[1] + lo - block[0] : block[1] + hi - block[0]]
        result.append((bool(block), bool(svara)))
    return a == b, mine == theirs, result


def unchanged(words):
    """Baseline: the words written one after another."""
    out = Joined()
    out._join = lambda *_: 0
    for w in words:
        for k, form in enumerate(word_forms(w)):
            out.add(form)
            if k:
                out.joins.pop()
    return out


def score(halves):
    """halves: (id, words, saṃhitā half, padapāṭha of the mantra). Returns (counts, mismatches)."""
    n = dict.fromkeys(
        "halves half_letters half_svara joins join_letters join_svara base_letters base_svara "
        "changed changed_letters changed_svara".split(), 0)
    wrong = []
    for id, words, target, stanza in halves:
        joined = samhita(words, mantra=id, stanza=stanza)
        letters, svara, joins = compare(joined, target)
        base = compare(unchanged(words), target)[2]
        n["halves"] += 1
        n["half_letters"] += letters
        n["half_svara"] += svara
        for i, ((l, s), (bl, bs)) in enumerate(zip(joins, base)):
            n["joins"] += 1
            n["join_letters"] += l
            n["join_svara"] += s
            n["base_letters"] += bl
            n["base_svara"] += bs
            if not bs:
                n["changed"] += 1
                n["changed_letters"] += l
                n["changed_svara"] += s
            if not s:
                wrong.append((id, i, l, words[i].raw, words[i + 1].raw, joined.joins[i][2], render(joined.tokens), target))
        if not svara and all(s for _, s in joins):
            wrong.append((id, -1, letters, "", "", [], render(joined.tokens), target))
    return n, wrong


DEVELOPMENT, HOLDOUT = {1, 2, 3, 5, 6, 7, 9, 10}, {4, 8}


def halves(path, mandalas, svara_fixes=True):
    from .text import load

    for m in load(path, mandalas, svara_fixes):
        for i, (words, target) in enumerate(zip(m.pada, m.samhita)):
            yield f"{m.id}/{i + 1}", words, target, m.pada


def _score_mandala(job):
    path, mandala, svara_fixes = job
    return score(halves(path, {mandala}, svara_fixes))


def run(path, mandalas, svara_fixes=True):
    """score() for these maṇḍalas, one process for each, at most four at a time."""
    from concurrent.futures import ProcessPoolExecutor

    total, wrong = {}, []
    with ProcessPoolExecutor(4) as pool:
        for n, w in pool.map(_score_mandala, [(path, m, svara_fixes) for m in sorted(mandalas)]):
            total = {k: total.get(k, 0) + v for k, v in n.items()}
            wrong += w
    return total, wrong


def main(argv=None):
    import argparse
    import subprocess

    p = argparse.ArgumentParser(description="Rebuild exam on the development part.")
    p.add_argument("csv")
    p.add_argument("--mismatches", help="write every mismatch to this TSV file")
    p.add_argument("--holdout", action="store_true", help="only once, after the tag holdout-ready")
    p.add_argument("--as-typed", action="store_true", help="without the svara and letter corrections found through the saṃhitā")
    args = p.parse_args(argv)
    if args.holdout and not subprocess.run(
        ["git", "tag", "--list", "holdout-ready"], capture_output=True, text=True
    ).stdout.strip():
        p.error("the hold-out stays closed until the tag holdout-ready exists")
    n, wrong = run(args.csv, HOLDOUT if args.holdout else DEVELOPMENT, not args.as_typed)
    for name, total in (("half", "halves"), ("join", "joins"), ("base", "joins"), ("changed", "changed")):
        for kind in ("letters", "svara"):
            k = n[f"{name}_{kind}"]
            print(f"{name}_{kind:8} {k:7} / {n[total]}  {100 * k / n[total]:.2f}%")
    if args.mismatches:
        with open(args.mismatches, "w", encoding="utf-8", newline="\n") as f:
            f.write("half\tjoin\tletters_ok\tleft\tright\trules\tengine\tsamhita\n")
            for row in wrong:
                f.write("\t".join(" ".join(x) if isinstance(x, list) else str(x) for x in row) + "\n")


if __name__ == "__main__":
    main()
