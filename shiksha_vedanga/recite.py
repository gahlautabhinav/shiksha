"""Recitation layer: the words of a mantra and the name of a pāṭha -> its text, with the rules used.

Joins in natural order are those of the saṃhitā (sandhi.py). Reversed joins (2-1) and turns (2-2)
are made from the separate words by the general rules (docs/rules.md, RV-SK-REV-*).
"""
import re
from typing import NamedTuple

from .join import decode, render
from .order import ITI, order
from .sandhi import PARTICLE_U, VOWELS, Form, Joined, lengthened, samhita_forms, word_forms

SAID_ITI = Form([["i", "U"], ["t", None], ["i", "A"]], False, False, "iti")


class Part(NamedTuple):
    numbers: tuple  # word numbers, as in order.py
    text: str
    rules: tuple  # for each join, the ids of its rules


class _Half:
    """One half-verse, prepared once."""

    def __init__(self, words, mantra, stanza, eights):
        self.words, self.mantra = words, mantra
        self.forward, self.starts, self.names, self.longer = samhita_forms(words, mantra, stanza, eights)
        self.alone = [word_forms(w) for w in words]


class _Voice(Joined):
    """A Joined that can also make the joins the saṃhitā does not have."""

    natural = True

    def _s(self, left, right, new):  # REV-02: no ṣatva from the neighbour
        return self.natural and super()._s(left, right, new)

    def _join(self, new, right, compound, rules):
        out = self.tokens
        # REV-10: print has राजंस्तम् for राजन् + तम्; the RPr has स् here only for listed words
        if not self.natural and not compound and out and new and out[-1][0] == "n" and new[0][0] == "t":
            out[-1:] = [["M", None], ["s", None]]
            rules.append("RV-SK-REV-10")
            return 0
        return super()._join(new, right, compound, rules)


def _add(out, forms, half=None, i=0):
    """Add one word. half and i: its place in the text, if it follows the word before it there."""
    out.natural = half is not None
    for k, form in enumerate(forms):
        first = half is not None and k == 0
        out.pada_end = out.absorb = first and i in half.starts if first else not k
        out.before, out.after = (half.names[:i], half.names[i:]) if first and i else ([], [])
        if first and i:
            out.mantra = half.mantra
            out.pada = out.before[max((s for s in half.starts if s < i), default=0) :]
            out.left_start = i - 1 in half.starts or i == 1
            out.right_end = i + 1 in half.starts or i + 1 == len(half.words)
        if half is None and k == 0:  # not the end of a pāda: only the general rules
            out.pada_end = False
        out.add(form)
        if k:
            out.joins.pop()


def _with_iti(half, i):
    """X इति X (RV-SK-ITI-03, 05). The second time the word is shown as in the padapāṭha, with ऽ."""
    word, forms = half.words[i], half.alone[i]
    out = _Voice()
    _add(out, forms)
    if word.iti and forms[-1].whole not in PARTICLE_U and forms[-1].whole != "u":  # so also शतक्रतो इति
        out.last = out.last._replace(pragrhya=out.last.pragrhya or out.last.whole[-1:] == "o")
    _add(out, [SAID_ITI])
    if "ऽ" not in word.raw:
        _add(out, forms)
        return out, {}
    shown = [t[:] for t in decode(word.raw)]
    out.natural = False
    start = len(out.tokens)
    plain = [t for t in shown if t[0] != "+"]
    _add(out, [Form(plain, False, False, forms[0].whole)])
    # where ऽ stands, counted from the end, since only the start of the word can change
    marks, left = {}, len(plain)
    for t in shown:
        if t[0] == "+":
            marks[len(out.tokens) - left] = "ऽ"
        else:
            left -= 1
    return out, {k: v for k, v in marks.items() if k > start - 1}


def _written(out, gaps):
    """Devanagari with spaces between words, and ऽ where अ was absorbed."""
    gaps = dict(gaps)
    for start, merged, rules in out.joins:
        if merged:
            if "RV-SK-VOW-06" in rules:
                gaps[start + 1] = "ऽ"
        elif out.tokens[start - 1][0] in VOWELS or out.tokens[start - 1][0] in "HM~":
            gaps.setdefault(start, " ")
    return render(out.tokens, gaps)


def recite(halves, patha, mantra="", eights=None, lengths=None, iti=True):
    """The units of a pāṭha, each a list of Parts.

    halves: the Words of each half-verse, as in Mantra.pada. lengths: the parts the order works on,
    if they are not the half-verses (pādas for some rathas). iti: also repeat compounds with इति.
    """
    ready = [_Half(tuple(h), mantra, halves, eights) for h in halves]
    where = [(half, i) for half in ready for i in range(len(half.words))]
    lengths = lengths or [len(h) for h in halves]
    if sum(lengths) != len(where):
        raise ValueError(f"lengths {lengths} do not add up to {len(where)} words")
    again = {n for n, (half, i) in enumerate(where, 1) if needs_iti(half.words[i])} if iti else set()
    return [[_part(p, where) for p in unit] for unit in order(patha, lengths, again)]


def needs_iti(word):
    """RV-SK-ITI-01: a compound, or a word shown with इति in the padapāṭha. उ is joined another way."""
    return word.letters not in PARTICLE_U and ("ऽ" in word.raw or word.iti)


def _part(numbers, where):
    if numbers == (ITI,):
        return Part(numbers, "इति", ())
    if len(numbers) == 3 and numbers[1] == ITI:
        word = where[numbers[0] - 1][0].words[where[numbers[0] - 1][1]]
        if word.iti and word.repeat:  # the padapāṭha already gives the whole step
            return Part(numbers, word.raw, (("RV-SK-ITI-05",),))
        out, gaps = _with_iti(*where[numbers[0] - 1])
        return Part(numbers, _written(out, gaps), tuple(tuple(j[2]) for j in out.joins))
    out = _Voice()
    for k, n in enumerate(numbers):
        half, i = where[n - 1]
        after = numbers[k + 1] == n + 1 if k + 1 < len(numbers) else False
        before = k > 0 and numbers[k - 1] == n - 1
        same = lambda m: where[m - 1][0] is half
        # KRM-04, REV-02: a change that a neighbour causes is made only beside that neighbour
        forms = half.forward[i] if before or after else half.alone[i]
        if after and same(n + 1) and i in half.longer:
            forms = lengthened(forms)
        if before and same(n - 1):
            _add(out, forms, half, i)
        else:
            _add(out, forms)
        if before and same(n - 1) and i - 1 in half.longer:
            out.joins[-1][2].append("RV-SK-LEN-01")
    return Part(numbers, _written(out, {}), tuple(tuple(j[2]) for j in out.joins))
