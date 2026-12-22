"""Listed joins of the Ṛgveda-Prātiśākhya (paṭalas 2, 4, 5), from joins.tsv.

Kinds: abs, noabs (अ absorbed or not); hiatus, hiatus~ (vowels stay apart; ~ nasalized);
contract (सः joined as स); unite (joined in spite of the rules for hiatus); hiatus-l (hiatus, the
left vowel lengthened); apart (a compound whose members do not join); word (letters of one word
changed, old>new); no-r, to-r, to-o, keep-H (irregular visarga); long
(first vowel of the right word lengthened); sib, nosib (visarga to s or ṣ before k and p); drop-n, n-r, n-s, keep-n, keep-n-s (final n); drop-m; s, keep-s, keep-s-c
(ṣatva, -c in compounds); t, keep-t (visarga to ṣ before t); n, keep-n-n (ṇatva).
"""
from collections import defaultdict
from pathlib import Path
import re

RULES = defaultdict(list)
for _line in Path(__file__).with_name("joins.tsv").read_text(encoding="utf-8").splitlines():
    if _line and not _line.startswith("#"):
        _sutra, _kind, _l, _r, _prev, _next, _place = _line.split("\t")
        RULES[_kind].append((_sutra, re.compile(_l or ".*"), re.compile(_r or ".*"), _prev, _next.split(), _place))


def rewrite(names, i, letters):
    """The letters of word i after the listed changes of single words, or None."""
    done = None
    for _, left, change, prev, following, _ in RULES["word"]:
        if not left.fullmatch(names[i]) or prev and names[max(0, i - 1) : i] != [prev]:
            continue
        if following and names[i + 1 : i + 1 + len(following)] != following:
            continue
        old, new = change.pattern.split(">")
        done, n = re.subn(old, new, done or letters, count=1)
        if not n:
            done = None
    return done


def listed(kind, before, after, start=False, left_start=False, right_end=False):
    """The sūtra of the first entry that fits, or "". before[-1] and after[0] are the words joined.

    start: a pāda begins at this join."""
    for sutra, left, right, prev, following, place in RULES[kind]:
        if not (left.fullmatch(before[-1]) and right.fullmatch(after[0])):
            continue
        if prev and before[-2:-1] != [prev] or following and after[1 : 1 + len(following)] != following:
            continue
        where = {
            "": True, "any": True, "in": not start, "start": start, "compound": False,
            "left-start": left_start, "right-end": right_end and not start,
            "start-or-end": left_start or right_end,
        }
        if where[place]:
            return sutra
    return ""
