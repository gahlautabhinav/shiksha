"""Lengthening of short vowels (sāmavaśa and pluti), Ṛgveda-Prātiśākhya paṭalas 7-9: RV-SK-LEN-01.

The word lists are in lengthening.tsv, each entry with its sūtra. This module holds the general
rules and the division of a half-verse into pādas, which the text does not mark.
"""
from collections import defaultdict
from functools import lru_cache
from itertools import product
from pathlib import Path
import re
from typing import NamedTuple

from .listed import listed

VOWELS = set("aAiIuUfFxeEoO")
LONG = {"a": "A", "i": "I", "u": "U", "f": "F"}


class Entry(NamedTuple):
    sutra: str
    kind: str
    word: str
    next: str
    prev: str
    extra: str
    hymns: str  # pattern of the mantra ids an entry is limited to


TABLE = defaultdict(list)  # (kind, word) -> entries
for _line in Path(__file__).with_name("lengthening.tsv").read_text(encoding="utf-8").splitlines():
    if _line and not _line.startswith("#"):
        _e = Entry(*_line.split("\t"))
        TABLE[_e.kind, _e.word].append(_e)
TABLE_P = [e for es in TABLE.values() for e in es if e.kind == "p"]
FIRST = [e.word for es in TABLE.values() for e in es if e.kind == "i"]
MEMBERS = defaultdict(set)
for _es in TABLE.values():
    for _e in _es:
        if _e.kind in ("c", "cx"):
            MEMBERS[_e.sutra].add(_e.word)


class Place(NamedTuple):
    """Where a word stands in its pāda."""

    start: bool
    end: bool
    size: int  # syllables the pāda should have
    last: tuple  # possible numbers of the word's last syllable (8.40)


def _fits(entry, before, after, mantra=""):
    """Do the neighbours of a word match the entry?"""
    if entry.hymns and not re.match(entry.hymns, mantra):
        return False
    follow, prev = entry.next.split(), entry.prev
    if entry.next == "su" and entry.sutra in ("7.14", "7.15"):  # सु that becomes स्व्, also as the first member of a compound
        return bool(after) and (re.match("su[aAiIeEoO]", after[0]) is not None or after[0] == "su" and _glide(after))
    if follow == ["!d"]:  # 9.47: the next word has no द
        if after and "d" in after[0]:
            return False
    elif follow and after[: len(follow)] != follow:
        return False
    if prev in ("1", "2"):  # 8.16, 8.42: after a word of one syllable, of two
        return bool(before) and sum(c in VOWELS for c in before[-1]) == int(prev)
    return not prev or before[-1:] == [prev]


def _glide(after):
    """7.10: a word of one syllable follows and its vowel becomes a semivowel."""
    return (
        len(after) > 1
        and after[0][-1] in "iIuU"
        and sum(c in VOWELS for c in after[0]) == 1
        and after[1][0] in VOWELS - set({"i": "iI", "u": "uU"}[after[0][-1].lower()])
    )


def _find(kinds, word, before, after, mantra=""):
    return [e for k in kinds for e in TABLE.get((k, word), ()) if _fits(e, before, after, mantra)]


def _needs_single(entry):
    """7.33: no lengthening before a conjunct, there and in the later sūtras, when the word that
    follows is not named; नु and एव are free of this."""
    if entry.next or entry.extra in ("any", "glide"):
        return False
    return tuple(map(int, entry.sutra.split("."))) >= (7, 33) and entry.word not in ("nu", "eva")


def lengthens_final(word, before, after, place, light_next, single, absolutive=False, mantra=""):
    """Is the final vowel of this word long here? `word`, `before`, `after`: padapāṭha letters.

    light_next: the next syllable is light. single: one consonant only stands before its vowel.
    """
    if not after or word[-1:] not in LONG or word[-1] == "f":
        return False
    at = {"any": True, "": not place.end, "in": not place.end, "end": place.end, "start": place.start,
          "glide": _glide(after) or re.match("su[aAiIeEoO]", after[0])}  # अधा स्वश्वाः
    if any(at[e.extra] for e in _find("x", word, before, after, mantra)):
        return False
    if word == "u" and _find("u", after[1] if len(after) > 1 else "", [], after[2:]):  # 8.2-3
        return False
    if any(at[e.extra] and (single or not _needs_single(e)) for e in _find("l", word, before, after, mantra)):
        return True
    if absolutive and not _find(("x",), word, before, after):  # 7.7-9, at any place
        return True
    if place.end or not single or not (light_next or after[0] == "naH"):
        return False
    if after[0] == "naH" and place.size == 8 and not light_next:  # 8.39 has no naḥ
        return False
    limit = {"": True, "8th": 8 in place.last, "12": place.size == 12}  # 8.41, 8.43
    if any(limit[e.extra] for e in _find("m", word, before, after)):  # 8.41-47
        return False
    wanted = (6,) if place.size == 8 else (8, 10)  # 8.36-39
    return any(n in wanted for n in place.last)


def is_absolutive(tokens):
    """7.7: the last member of a compound has two syllables, ends in ya but not in āya, and has its
    accent on the first: निऽसद्य."""
    if not any(t[0] == "+" for t in tokens):
        return False
    last = tokens[max(i for i, t in enumerate(tokens) if t[0] == "+") + 1 :]
    vowels = [t for t in last if t[0] in VOWELS]
    return (
        len(vowels) == 2
        and [t[0] for t in last[-2:]] == ["y", "a"]
        and last[-3][0] != "A"
        and (last[-3][0] != "s" or len(last) == 4)  # -sya is a genitive, but not अस्य in अवऽअस्य
        and vowels[0][1] == "U"
    )


def _long_first(part):
    i = next(i for i, t in enumerate(part) if t[0] in VOWELS)
    part[i][0] = LONG.get(part[i][0], part[i][0])


def lengthen_inside(tokens, before, after, place):
    """9.1-52: lengthening in compounds and inside words. Changes tokens; True if it did."""
    whole = "".join(t[0] for t in tokens if t[0] not in "+3")
    old = [t[0] for t in tokens]
    for e in _find("w", whole, before, after):
        letters = [t for t in tokens if t[0] not in "+3"]
        for t, new in zip(letters, e.extra):
            t[0] = new
        return True
    where = {"": True, "end": place.end, "end11": place.end and place.size == 11, "half": not after,
             "edge": not after or not before}
    for e in TABLE_P:  # all forms of a word (प्रवाद)
        new, _, at = e.extra.partition(" ")
        if whole.startswith(e.word) and _fits(e, before, after) and where[at] and not _find(("wx",), whole, before, after):
            # the noun सदन, not the verb सदन्तु
            if e.sutra == "9.39" and (any(t[0] == "+" for t in tokens) or whole.startswith("sadant")):
                continue
            for t, c in zip([t for t in tokens if t[0] not in "+3"], new):
                t[0] = c
            return True
    parts, part = [], []
    for t in tokens + [["+", None]]:
        if t[0] == "+":
            parts.append(part)
            part = []
        else:
            part.append(t)
    names = ["".join(t[0] for t in p) for p in parts]
    for i, p in enumerate(parts):
        if any(names[i].startswith(f) for f in FIRST) and not _find(("wx",), whole, before, after):
            _long_first(p)  # 9.26, 9.32
        if names[i].startswith("makzu") and whole != "makzu":
            p[4][0] = "U"  # 7.5: this उ even where it does not end the word
        if i + 1 == len(parts) or not p or p[-1][0] not in LONG:
            continue
        rest = "".join(names[i + 1 :])
        if any(e.extra != "end" or place.end for e in _find(("cwx",), whole, before, after)):
            continue
        if _find(("cw",), whole, before, after) or _member(names[i], rest):
            p[-1][0] = LONG[p[-1][0]]
    if len(parts) > 1 and re.match("sah(?!asr)", names[-1]) and not _find(("wx",), whole, before, after):
        first = "".join(names[:-1])
        if (
            sum(c in VOWELS for c in first) > 1
            and first not in ("carzaRi", "Danva")  # 9.27
            and not (place.end and place.size == 8)  # 9.28
            and not (place.end and place.size == 12 and first != "aBimAti")  # 9.29
        ):
            _long_first(parts[-1])
        elif first in ("nf", "aBimAti", "pftanA") and names[-1].startswith("sahy"):  # 9.30: at any place
            _long_first(parts[-1])
    return old != [t[0] for t in tokens]


def _member(name, rest):
    """9.1-17: is the final vowel of this first member long before `rest`?"""
    inside = lambda sutra: name in MEMBERS[sutra]
    if re.match("vas[uUo]|vasav|maG", rest) and rest != "maGasya":
        return True
    if re.match("B(i|y)|su$", rest):  # a case ending, not a second member
        return False
    if name == "carzaRi" and rest.startswith("prA"):  # so written in 8.9 itself
        return False
    if inside("9.8") or (inside("9.2") and rest.startswith("rav")):
        return True
    if (inside("9.3") or inside("9.4")) and re.match("s[aA]h", rest):
        return True
    if inside("9.6") and re.match("vf|var", rest):
        return True
    if inside("9.9") and rest[0] == "m" or inside("9.10") and rest[0] in "nR":
        return True
    if rest[0] == "v" and (inside("9.11") or inside("9.17")):
        return True
    if rest[0] == "y" and (inside("9.14") or inside("9.16")):
        return not (inside("9.15") and sum(c in VOWELS for c in rest) == 1)
    return False


UNACCENTED = {("aDAyi", "stomaH"), ("sriDat", "ftayoH"), ("huve", "turARAm"), ("marutaH", "vAvaSAnAH")}
W_OPENING, W_METRE, W_VARIANT, W_RHYTHM, W_HYMN = 10, 1.5, 0.5, 0.5, 2.5
# RPr 16.16-77: the regular metres by the syllables of their pādas (8 as 8, 11 as 1, 12 as 2),
# first the usual form of each, then its named variants
METRES = "888 882 8888 8828 88888 1111 2222 888888 2828 11 22 88 111 222".split()
VARIANTS = (
    "288 828 228 282 2888 8882 8288 8282 8822 2288 8228 2882 88882 88288 28888 82888 88828 "
    "82 28 2222888 8882222"
).split()


def openings(names, unaccented):
    """17.27: no unaccented word but उ begins a pāda; 17.31-35: exceptions."""
    return [
        (not bare or name in ("u", "ftAvfDO") or (name, after) in UNACCENTED)
        # 2.61: this आ stands at the end of a pāda, अभ्र आँ अपः
        and not (name == "A" and after[:1] in VOWELS and listed("hiatus~", [before, "A"], [after], start=True))
        for name, bare, after, before in zip(names, unaccented, names[1:] + [""], [""] + names)
    ]


def _divisions(tokens, starts, opens):
    """The divisions of a half-verse into pādas of 8, 11 and 12: {sizes: (cost, [(first word, end, size)])}.

    17.39: the last syllable but one is light in pādas of 8 and 12, heavy in one of 11. 17.22-23,
    8.40: a missing syllable may come from a resolved semivowel or contraction. Sense, the second
    means of 17.25, is not used.
    """
    vowels = [i for i, t in enumerate(tokens) if t[0] in VOWELS]
    count = [*(sum(v < s for v in vowels) for s in starts), len(vowels)]
    heavy = []
    for i, v in enumerate(vowels):
        coda = [t[0] for t in tokens[v + 1 : vowels[i + 1] if i + 1 < len(vowels) else None]]
        heavy.append(tokens[v][0] not in "aiufx" or len(coda) > 1 or coda[:1] in (["M"], ["H"]))
    loose = _loose(tokens, starts)
    n = len(starts)
    best = [{"": (0, [])}] + [{} for _ in range(n)]
    for a in range(n):
        if not best[a]:
            continue
        for b in range(a + 1, n + 1):
            have = count[b] - count[a]
            if have > 14:
                break
            for sign, size in (("8", 8), ("1", 11), ("2", 12)):
                short = size - have
                if short > 4 or short < -2:
                    continue
                cost = short * (1 if loose[b] - loose[a] >= short else 2) if short >= 0 else -3 * short
                cost += W_OPENING * (not opens[a])
                if have > 1:
                    cost += W_RHYTHM * (heavy[count[b] - 2] != (size == 11))
                for sizes, (before, parts) in best[a].items():
                    old = best[b].get(sizes + sign)
                    if old is None or before + cost < old[0]:
                        best[b][sizes + sign] = before + cost, parts + [(a, b, size)]
    return best[n] or {"": (99, [(0, n, 0)])}


@lru_cache(maxsize=None)
def _metre(sizes):
    """How far these pādas are from a regular metre (RPr 16; 17.25: the metre goes before rhythm)."""
    near = [
        W_METRE * sum(a != b for a, b in zip(sizes, metre)) + cost
        for metres, cost in ((METRES, 0), (VARIANTS, W_VARIANT))
        for metre in metres
        if len(metre) == len(sizes)
    ]
    return min(near, default=W_METRE * (len(sizes) - max(map(sizes.count, "812"))))


@lru_cache(maxsize=512)  # asked for again with each half of a stanza, and for the hymn
def _options(half):
    return sorted(_divisions(*half).items(), key=lambda x: x[1][0])[:8]


@lru_cache(maxsize=512)
def _stanza(halves, eights=None):
    """The division of every half-verse, chosen together.

    eights: the share of pādas of 8 in the hymn. Uvaṭa on 17.25 takes प्राय, what prevails, so: among
    triṣṭubhs a pāda of 10 (1.61.12) is one of 11. Pādas of 8 and of 11-12 are kept apart by it.
    """
    other = {} if eights is None else {"8": 1 - eights, "1": eights, "2": eights}

    def cost(chosen):
        sizes = "".join(x[0] for x in chosen)
        total = sum(x[1][0] for x in chosen) + _metre(sizes) + W_HYMN * sum(other.get(s, 0) for s in sizes)
        return round(total, 6)  # equal divisions stay equal on every Python version; the first one is taken

    return [x[1][1] for x in min(product(*map(_options, halves)), key=cost)]


def _loose(tokens, starts):
    """For each word, how many syllables before it could come from resolving (17.22-23)."""
    return [
        sum(1 for v in range(1, s) if tokens[v][0] in "yv" and tokens[v - 1][0] not in VOWELS | set("~MH"))
        + sum(1 for s2 in starts[1:] if s2 < s and tokens[s2][0] in VOWELS)
        for s in [*starts, len(tokens)]
    ]


def places(tokens, starts, opens=None, stanza=(), eights=None):
    """A Place for each word. tokens: the half-verse joined without lengthening; starts: the index
    of each word's first token; opens: may the word begin a pāda? stanza: (tokens, starts, opens)
    of every half-verse of the mantra, which has one metre (17.25). eights: see _stanza."""
    opens = opens or [True] * len(starts)
    halves = [tuple((t[0],) for t in h[0]) for h in stanza] or [tuple((t[0],) for t in tokens)]
    rest = [(tuple(h[1]), tuple(h[2])) for h in stanza] or [(tuple(starts), tuple(opens))]
    halves = tuple((h, *r) for h, r in zip(halves, rest))
    own = halves.index((tuple((t[0],) for t in tokens), tuple(starts), tuple(opens)))
    vowels = [i for i, t in enumerate(tokens) if t[0] in VOWELS]
    count = [*(sum(v < s for v in vowels) for s in starts), len(vowels)]
    loose = _loose(tokens, starts)
    out = []
    for a, b, size in _stanza(halves, eights)[own]:
        missing = max(0, size - (count[b] - count[a]))
        for w in range(a, b):
            base = count[w + 1] - count[a]
            extra = min(missing, loose[w + 1] - loose[a])
            sure = missing - (loose[b] - loose[w + 1])  # resolutions that must lie before here
            out.append(Place(w == a, w == b - 1, size, tuple(range(base + max(0, min(sure, extra)), base + extra + 1))))
    return out
