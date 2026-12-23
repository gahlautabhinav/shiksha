"""Rebuild exam (docs/preregistration.md, test 2): padapāṭha joined and compared with the saṃhitā."""
from difflib import SequenceMatcher
from itertools import groupby
from pathlib import Path
import platform
import re
import subprocess
import sys

from .join import render
from .sandhi import VOWELS, Joined, samhita, share_of_eights, word_forms
from .text import _CONSONANTS, _OTHER, _SIGNS, _VOWELS, load

CLASS = dict(zip("kKgGcCjJwWqQtTdDpPbB", "NNNNYYYYRRRRnnnnmmmm"))
_FINAL = "MH~"


def _split(text, at=None):
    """units(), each nasal as written. An unknown character stays, so that it cannot match.

    at: a list that gets the place of each unit in the text."""
    out, vowel = [], None
    at = [] if at is None else at
    for place, ch in enumerate(text):
        if ch in _CONSONANTS:
            out += [[_CONSONANTS[ch], ""], ["a", ""]]
            at += [place, place]
            vowel = out[-1]
        elif not out and (ch in _SIGNS or ch == "्"):  # a sign with no letter before it
            out.append([ch, ""])
            at.append(place)
        elif ch in _SIGNS:
            out[-1][0] = _SIGNS[ch]
        elif ch == "्":
            out.pop()
            at.pop()
            vowel = next((u for u in reversed(out) if u[0] in VOWELS), None)
        elif ch in _VOWELS:
            out.append([_VOWELS[ch], ""])
            at.append(place)
            vowel = out[-1]
        elif ch in "॒॑१३" and vowel:
            vowel[1] += ch
        elif _OTHER.get(ch):
            out.append([_OTHER[ch], ""])
            at.append(place)
        elif ch not in " ऽ।॥॒॑१३":
            out.append([ch, ""])
            at.append(place)
    return out


def units(text):
    """[letter, svara marks] for each letter; the marks stand with their vowel."""
    out = _split(text)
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
    # difference 3 holds only for a word-final म्; every other nasal must be written the same way
    raw, target_raw = _split(render(joined.tokens)), _split(target)
    final = {start - 1 for start, merged, _ in joined.joins if not merged}

    def same_nasals(lo, hi, shift):
        return all(
            raw[i][0] == target_raw[i + shift][0] or (i in final and raw[i][0] in "Mm") for i in range(lo, hi)
        )

    whole = a == b and same_nasals(0, len(a), 0)
    if a == b:
        blocks = [(0, 0, len(a))]
    else:
        blocks = SequenceMatcher(None, a, b, False).get_matching_blocks()
    result = []
    for lo, hi in spans(mine, joined.joins):
        block = next((k for k in blocks if k[0] <= lo and hi <= k[0] + k[2]), None)
        block = block if block and same_nasals(lo, hi, block[1] - block[0]) else None
        svara = block and mine[lo:hi] == theirs[block[1] + lo - block[0] : block[1] + hi - block[0]]
        result.append((bool(block), bool(svara)))
    return whole, whole and mine == theirs, result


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
    """halves: (id, words, saṃhitā half, padapāṭha of the mantra, share of pādas of 8 in the hymn). Returns (counts, mismatches)."""
    n = dict.fromkeys(
        "halves half_letters half_svara joins join_letters join_svara base_letters base_svara "
        "changed changed_letters changed_svara visarga visarga_letters visarga_svara".split(), 0)
    wrong = []
    for id, words, target, stanza, eights in halves:
        try:
            joined = samhita(words, mantra=id, stanza=stanza, eights=eights)
            letters, svara, joins = compare(joined, target)
            base = compare(unchanged(words), target)[2]
        except Exception as error:  # a half-verse the engine cannot handle counts as wrong throughout
            lost = max(len(words) - 1, 0)
            for name, k in (("halves", 1), ("joins", lost), ("changed", lost)):
                n[name] += k
            wrong.append((id, -2, False, "", "", [], f"{type(error).__name__}: {error}", target))
            continue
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
            right = words[i + 1].letters
            if words[i].letters[-1:] == "H" and right[:1] in "Szs" and right[1:2] in tuple("kKcCwWtTpP"):
                n["visarga"] += 1  # RPr 4.36, which the source text mostly does not follow
                n["visarga_letters"] += l
                n["visarga_svara"] += s
            if not s:
                wrong.append((id, i, l, words[i].raw, words[i + 1].raw, joined.joins[i][2], render(joined.tokens), target))
        if not svara and all(s for _, s in joins):
            wrong.append((id, -1, letters, "", "", [], render(joined.tokens), target))
    return n, wrong


def exceptions_used():
    """How many entries without_exceptions() takes away."""
    from . import lengthen, listed, sandhi

    n = sum(map(len, listed.RULES.values())) + sum(map(len, lengthen.TABLE.values()))
    return n + len(sandhi.RHOTIC) + len(sandhi.WITH_U) + len(sandhi.KEEP_R) + len(lengthen.UNACCENTED)


def without_exceptions():
    """Empty the word lists, for the score without exceptions. Returns how many entries went.

    A few single words named inside the functions of sandhi.py stay (docs/rules.md)."""
    from . import lengthen, listed, sandhi

    n = exceptions_used()
    for table in (listed.RULES, lengthen.TABLE, lengthen.TABLE_P, lengthen.FIRST, lengthen.MEMBERS):
        table.clear()
    for words in (sandhi.RHOTIC, sandhi.WITH_U, sandhi.KEEP_R, lengthen.UNACCENTED):
        words.clear()
    sandhi._draft.cache_clear()
    return n


DEVELOPMENT, HOLDOUT = {1, 2, 3, 5, 6, 7, 9, 10}, {4, 8}


def halves(path, mandalas, svara_fixes=True):
    for _, hymn in groupby(load(path, mandalas, svara_fixes), key=lambda m: m.id.rsplit(".", 1)[0]):
        hymn = list(hymn)
        eights = share_of_eights(m.pada for m in hymn)
        for m in hymn:
            for i, (words, target) in enumerate(zip(m.pada, m.samhita)):
                yield f"{m.id}/{i + 1}", words, target, m.pada, eights


def _score_mandala(job):
    path, mandala, svara_fixes, exceptions, o_list = job
    if not exceptions:
        without_exceptions()  # in this worker process only
    if not o_list:
        from . import sandhi

        sandhi.WITH_U.clear()
        sandhi._draft.cache_clear()
    return score(halves(path, {mandala}, svara_fixes))


def run(path, mandalas, svara_fixes=True, exceptions=True, o_list=True):
    """score() for these maṇḍalas, one process for each, at most four at a time.

    o_list: use sandhi.WITH_U, the words in ओ that are not vocatives. The project chose them itself."""
    from concurrent.futures import ProcessPoolExecutor

    total, wrong = {}, []
    with ProcessPoolExecutor(4) as pool:
        for n, w in pool.map(_score_mandala, [(path, m, svara_fixes, exceptions, o_list) for m in sorted(mandalas)]):
            total = {k: total.get(k, 0) + v for k, v in n.items()}
            wrong += w
    return total, wrong


ROOT = Path(__file__).resolve().parent.parent
OPENED = ROOT / "docs" / "holdout.txt"  # written when the hold-out is opened; it is opened once
POST = ROOT / "docs" / "post_holdout.txt"  # the same maṇḍalas after later rule changes; never replaces OPENED


def _git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True).stdout.strip()


def holdout_closed():
    """Why the hold-out may not be opened now, or ""."""
    tag = _git("rev-parse", "--verify", "--quiet", "holdout-ready^{commit}")
    if not tag:
        return "the hold-out stays closed until the tag holdout-ready exists"
    if tag != _git("rev-parse", "HEAD") or _git("status", "--porcelain"):
        return "the code is not exactly the one tagged holdout-ready"
    if OPENED.exists():
        return f"the hold-out has been opened already: see {OPENED.name}"
    return ""


NOTE = """Hold-out: maṇḍalas 4 and 8, opened once. This is the score to quote. The development scores are
optimistic, because rules and lists were improved by looking at the development mismatches.
The weight of the hymn's metre in dividing pādas (RPr 17.25) was chosen by testing on the
development part, where other weights of the metre were tried too; the sūtra gives the
principle, not the numbers. The visarga lines are the joins of RPr 4.36 (docs/rules.md, CON-10).
"""


POST_NOTE = """POST-HOLD-OUT. Not the hold-out score, and not a test on unseen text: the rules were changed after
the mismatches of maṇḍalas 4 and 8 had been read. The hold-out score is in docs/holdout.txt.
"""


def report(n):
    lines = ""
    for name, total in (("half", "halves"), ("join", "joins"), ("base", "joins"), ("changed", "changed"),
                        ("visarga", "visarga")):
        for kind in ("letters", "svara"):
            k = n[f"{name}_{kind}"]
            lines += f"{name}_{kind:8} {k:7} / {n[total]}  {100 * k / max(n[total], 1):.2f}%\n"
    return lines


def write_mismatches(path, wrong):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("half\tjoin\tletters_ok\tleft\tright\trules\tengine\tsamhita\n")
        for row in wrong:
            f.write("\t".join(" ".join(x) if isinstance(x, list) else str(x) for x in row) + "\n")


def main(argv=None):
    import argparse

    p = argparse.ArgumentParser(description="Rebuild exam on the development part.")
    p.add_argument("csv")
    p.add_argument("--mismatches", help="write every mismatch to this TSV file")
    p.add_argument("--holdout", action="store_true", help="only once, after the tag holdout-ready")
    p.add_argument("--post-holdout", action="store_true", help="maṇḍalas 4 and 8 after later rule changes, reported apart")
    p.add_argument("--as-typed", action="store_true", help="without the svara and letter corrections found through the saṃhitā")
    p.add_argument("--no-exceptions", action="store_true", help="without the word lists")
    p.add_argument("--no-o-list", action="store_true", help="without the project's own list of words in ओ (docs/rules.md)")
    args = p.parse_args(argv)
    if args.holdout:
        if holdout_closed():
            p.error(holdout_closed())
        if not args.mismatches or args.no_exceptions or args.no_o_list:
            p.error("--holdout needs --mismatches, and gives the scores without lists by itself")
        try:  # a wrong path or a text that cannot be read must not use up the one opening
            open(args.mismatches, "w", encoding="utf-8").close()
            for _ in load(args.csv, HOLDOUT):
                pass
        except Exception as error:
            p.error(f"the hold-out was not opened: {type(error).__name__}")
        OPENED.write_text("opened\n", encoding="utf-8", newline="\n")
    if args.post_holdout and (args.holdout or args.no_exceptions or args.no_o_list or not OPENED.exists()):
        p.error("--post-holdout stands alone, and only after the hold-out has been opened")
    mandalas = HOLDOUT if args.holdout or args.post_holdout else DEVELOPMENT
    n, wrong = run(args.csv, mandalas, not args.as_typed, not args.no_exceptions, not args.no_o_list)
    text = report(n)
    if args.mismatches:
        write_mismatches(args.mismatches, wrong)
    if args.holdout:
        text = NOTE + f"Python {platform.python_version()}\n" + text
        OPENED.write_text(text, encoding="utf-8", newline="\n")
        text += "without the list of words in ओ\n" + report(run(args.csv, mandalas, not args.as_typed, o_list=False)[0])
        text += f"without exceptions ({exceptions_used()} entries)\n" + report(run(args.csv, mandalas, not args.as_typed, False)[0])
        OPENED.write_text(text, encoding="utf-8", newline="\n")
    if args.post_holdout:
        text = POST_NOTE + f"Python {platform.python_version()}\n" + text
        POST.write_text(text, encoding="utf-8", newline="\n")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(text, end="")


if __name__ == "__main__":
    main()
